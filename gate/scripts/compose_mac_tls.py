#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Compose upstream pure-OM-2 om/tls units with gate/om/pal_darwin.om and gate/om/*
# into a single @ng a64 macho unit without modifying ~/workspace/omega-mv.
import os
import re
import sys

def strip_hdr(text: str) -> str:
    return "\n".join(
        l for l in text.splitlines()
        if l.strip() not in ("target a64linux", "target x86linux", "target macos", "om2")
    )

def patch_fips_for_macho(text: str) -> str:
    lines = text.splitlines()
    out = []
    i = 0
    while i < len(lines):
        l = lines[i]
        if l.startswith("fn fips_ifind "):
            while i < len(lines) and not lines[i].startswith("fn fips_imask "):
                i += 1
            out.append("""fn fips_ifind fd int b edit uchar * to long
pend = pal_macho_end int fd
s = neg long 2
pos = long 0
more = ulong 1
for k ulong FIMAX
if eq more 1
r = pread fd b 0 FICH pos
if lt r 0
ret neg long 1
end
n = ulong r
if lt n FICH
more = 0
end
if lt pos pend
rm = ulong sub pend pos
if gt n rm
n = rm
more = 0
end
else
n = 0
more = 0
end
if gt n 0
s = fips_iscan b n xor more 1 pos s
if eq s neg long 3
ret s
end
end
pos = add pos long FISTEP
end
end
if eq more 1
ret neg long 4
end
ret s
end
""")
            continue
        if l.startswith("fn fips_imac "):
            while i < len(lines) and not lines[i].startswith("fn fips_isum "):
                i += 1
            out.append("""fn fips_imac fd int b edit uchar * s long mac edit uchar * to long
pend = pal_macho_end int fd
c = new ulong 96 0
hmac_init 256 c FKIK
pos = long 0
more = ulong 1
t = ulong 0
for k ulong FIMAX
if eq more 1
r = pread fd b 0 FICH pos
if lt r 0
drbg_zx c
ret neg long 1
end
n = ulong r
if lt n FICH
more = 0
end
if lt pos pend
rm = ulong sub pend pos
if gt n rm
n = rm
more = 0
end
else
n = 0
more = 0
end
if gt n 0
t = add t fips_imask b n pos s
hmac_update c part b 0 n
pos = add pos long n
end
end
end
if ne t 64
drbg_zx c
ret neg long 3
end
n = hmac_final c mac
ret 0
end
""")
            continue
        if l.startswith("fn fips_integ "):
            while i < len(lines) and not lines[i].startswith("fn fips_put "):
                i += 1
            out.append("""fn fips_integ to ulong
ep = new uchar 4096 0
en = pal_exe_path ep 4096
if le en 0
ret 1
end
m = new uchar 32 0
fd = pal_open ep 0 ulong en 0 0
if lt fd 0
ret 1
end
s = fips_isum int fd m
r = pal_close int fd
if lt s 0
ret 1
end
ret fips_cmp m part FKIH FIMK 64
end
""")
            continue
        out.append(l)
        i += 1
    return "\n".join(out)

def patch_tls_dns_for_darwin(text: str) -> str:
    lines = text.splitlines()
    out = []
    i = 0
    while i < len(lines):
        l = lines[i]
        if l.startswith("fn dns_a4 "):
            while i < len(lines) and not lines[i].startswith("fn dns_try "):
                i += 1
            out.append("""fn dns_a4 hn view uchar * ip edit uchar * to ulong
if gt len hn 253
ret TLEDNS
end
ret pal_dns4 hn ip
end
""")
            continue
        out.append(l)
        i += 1
    return "\n".join(out)

def xform_tls_linux_ops(text: str) -> str:
    swaps = [
        ("monons", "pal_monons"),
        ("realns", "pal_realns"),
        ("random", "pal_random"),
        ("fopen", "pal_open"),
        ("pread", "pal_pread"),
        ("pwrite", "pal_pwrite"),
        ("read", "pal_read"),
        ("write", "pal_write"),
        ("fclose", "pal_close"),
        ("fstat", "pal_fstat"),
        ("socknew", "pal_socknew"),
        ("bind", "pal_bind"),
        ("listen", "pal_listen"),
        ("accept", "pal_accept"),
        ("connect", "pal_connect"),
        ("waitio", "pal_waitio"),
        ("pollfds", "pal_poll_fd"),
        ("recv", "pal_recv"),
        ("send", "pal_send"),
        ("argcnt", "pal_argcnt"),
        ("argread", "pal_argread"),
        ("dit", "pal_dit"),
        ("scrub", "pal_scrub"),
        ("bitcast long", "pal_u64_i64"),
    ]
    out = []
    for ln_raw in text.splitlines():
        s = ln_raw.strip()
        if s.startswith("note ") or s == "note":
            out.append(ln_raw)
            continue
        l = ln_raw.replace("/etc/ssl/certs/ca-certificates.crt", "/etc/ssl/cert.pem")
        l = re.sub(r"\bconst TLSTSZ ulong 262144\b", "const TLSTSZ ulong 524288", l)
        if "\"" not in l:
            l = l.replace("bitcast ulong shr bitcast long z 32", "pal_i64_u64 shr pal_u64_i64 z 32")
            l = re.sub(r"\bsockopt (\S+) (\S+) (\S+) (\S+) (\S+) (\S+)\b", r"pal_sockopt \1 \2 \3 part \4 \5 \6", l)
            for src_w, dst_w in swaps:
                l = re.sub(rf"(?<![A-Za-z0-9_]){src_w}(?![A-Za-z0-9_])", dst_w, l)
        out.append(l)
    return "\n".join(out)

def xform_gate_shared_ops(text: str) -> str:
    out = []
    for ln_raw in text.splitlines():
        s = ln_raw.strip()
        if s.startswith("note ") or s == "note" or "\"" in ln_raw:
            out.append(ln_raw)
            continue
        l = ln_raw
        for src_w, dst_w in [("monons", "pal_monons"), ("fclose", "pal_close")]:
            l = re.sub(rf"(?<![A-Za-z0-9_]){src_w}(?![A-Za-z0-9_])", dst_w, l)
        out.append(l)
    return "\n".join(out)

def main() -> int:
    if len(sys.argv) != 4 or sys.argv[1] not in ("itool", "webgate"):
        print("usage: compose_mac_tls.py <itool|webgate> <omega_mv_dir> <gate_om_dir>", file=sys.stderr)
        return 2
    mode, omega_mv, gate_om = sys.argv[1], sys.argv[2], sys.argv[3]
    tls_dir = os.path.join(omega_mv, "om", "tls")
    tls_order = ["sha2", "hkdf", "drbg", "x25519", "sha3", "mlkem", "chacha", "aesgcm", "ec", "ecdh", "rsa", "x509", "rev", "fips", "tls"]

    pal = strip_hdr(open(os.path.join(gate_om, "pal_darwin.om"), encoding="utf-8").read())
    tls_parts = []
    for u in tls_order:
        txt = strip_hdr(open(os.path.join(tls_dir, f"{u}.om"), encoding="utf-8").read())
        if u == "fips":
            txt = patch_fips_for_macho(txt)
        elif u == "tls":
            txt = patch_tls_dns_for_darwin(txt)
        tls_parts.append(xform_tls_linux_ops(txt))

    chunks = ["target macos", "om2", pal] + tls_parts
    if mode == "itool":
        chunks.append("fn main to int\npal_init\nret fips_itool\nend")
    else:
        gate_order = ["state.om", "ssrf.om", "memo.om", "distill.om", "routes.om", "tls_fetch.om", "selftest.om", "main_serve.om"]
        for gf in gate_order:
            gtxt = strip_hdr(open(os.path.join(gate_om, gf), encoding="utf-8").read())
            if gf in ("routes.om", "tls_fetch.om"):
                gtxt = xform_gate_shared_ops(gtxt)
            chunks.append(gtxt)
    sys.stdout.write("\n".join(chunks) + "\n")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
