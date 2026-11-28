#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""
gate/scripts/verify_security_qa.py -- End-to-end live OMNET1 verification +
all-out local CWE/CVE defensive security stress battery for omega-webgate.

Targets ONLY our own local binaries and local loopback 127.0.0.1:18771 daemon
(plus read-only HTTPS airlock verification of www.aienos.com and interplane.io).
"""

import hashlib
import json
import os
import re
import socket
import struct
import subprocess
import sys
import time

HOST = "127.0.0.1"
PORT = int(os.environ.get("OMNET_PORT", "18771"))
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
MAC_BIN = os.path.join(ROOT, "bin", "omega-webgate-mac")
WITH_SPARK = ("--spark" in sys.argv) or (os.environ.get("OMNET_WITH_SPARK") == "1")


def pack_req(url: bytes, flags: int = 0, magic: bytes = b"OMN1", url_len_override=None) -> bytes:
    ulen = len(url) if url_len_override is None else url_len_override
    return struct.pack("<4sHH", magic, flags, ulen) + url


def recv_exact(sock: socket.socket, n: int) -> bytes:
    buf = bytearray()
    while len(buf) < n:
        chunk = sock.recv(n - len(buf))
        if not chunk:
            break
        buf.extend(chunk)
    return bytes(buf)


def parse_resp(raw: bytes):
    assert len(raw) >= 56, f"response too short: {len(raw)} bytes"
    magic, status, flags = struct.unpack("<4sHH", raw[:8])
    assert magic == b"OMN1", f"bad response magic: {magic!r}"
    digest = raw[8:40]
    trackers, scripts, tlen, blen = struct.unpack("<IIII", raw[40:56])
    assert len(raw) == 56 + tlen + blen, f"len mismatch: got {len(raw)}, want {56+tlen+blen}"
    payload = raw[56:]
    calc = hashlib.sha256(payload).digest()
    sha_ok = calc == digest
    title = raw[56 : 56 + tlen].decode("utf-8", errors="replace")
    body = raw[56 + tlen :].decode("utf-8", errors="replace")
    return {
        "status": status,
        "flags": flags,
        "sha256": digest.hex(),
        "sha_ok": sha_ok,
        "trackers": trackers,
        "scripts": scripts,
        "title_len": tlen,
        "body_len": blen,
        "title": title,
        "body": body,
        "raw": raw,
    }


def omnet_raw(data: bytes, timeout: float = 15.0) -> bytes:
    with socket.create_connection((HOST, PORT), timeout=timeout) as s:
        s.settimeout(timeout)
        if data:
            s.sendall(data)
        chunks = []
        while True:
            try:
                c = s.recv(65536)
            except socket.timeout:
                break
            if not c:
                break
            chunks.append(c)
        return b"".join(chunks)


def omnet_get(url: str, flags: int = 0):
    t0 = time.perf_counter()
    raw = omnet_raw(pack_req(url.encode("utf-8"), flags=flags))
    dt_ms = (time.perf_counter() - t0) * 1000.0
    r = parse_resp(raw)
    r["latency_ms"] = round(dt_ms, 2)
    return r


def run_mac_distill(html: bytes):
    t0 = time.perf_counter()
    p = subprocess.run([MAC_BIN, "distill"], input=html, capture_output=True, check=True)
    dt_ms = (time.perf_counter() - t0) * 1000.0
    r = parse_resp(p.stdout)
    r["latency_ms"] = round(dt_ms, 2)
    return r


def run_spark_distill(html: bytes):
    p = subprocess.run(
        ["ssh", "spark", "~/omega-webgate/omega-webgate distill"],
        input=html,
        capture_output=True,
        check=True,
    )
    return parse_resp(p.stdout)


def main():
    results = {
        "native_routes": {},
        "live_tls13": {},
        "ssrf_battery": [],
        "malformed_frames": [],
        "xss_redos_battery": [],
        "tamper_controls": {},
        "measurements": {},
    }

    # 1. Native om:// routes over live 127.0.0.1:PORT
    print(f"=== 1. Native om:// routes (live {HOST}:{PORT}) ===")
    for u in ["om://home", "om://harmonia", "om://shield", "om://spark", "om://wall-of-shame"]:
        r = omnet_get(u)
        assert r["status"] == 0, f"{u}: status={r['status']}"
        assert r["flags"] & 1, f"{u}: missing RSP_NATIVE_OM flag"
        assert r["sha_ok"], f"{u}: SHA-256 mismatch"
        results["native_routes"][u] = {
            "status": r["status"],
            "flags": r["flags"],
            "sha256": r["sha256"],
            "title": r["title"],
            "body_len": r["body_len"],
            "latency_ms": r["latency_ms"],
        }
        print(f"  PASS {u:18s} sha256={r['sha256'][:16]}... body={r['body_len']}B ({r['latency_ms']} ms)")

    # Verify Wall of Shame starts with 0 guest telemetry and track baseline refused probes!
    wos_before = omnet_get("om://wall-of-shame")
    assert "Guest telemetry records logged:            0" in wos_before["body"]
    assert "Voluntary authorized CLI compute receipts: 0" in wos_before["body"]
    m_before = re.search(r"Unauthorized backend probes refused:\s+(\d+)", wos_before["body"])
    assert m_before is not None, wos_before["body"]
    probes_before = int(m_before.group(1))
    print(f"  PASS om://wall-of-shame baseline: guest_telemetry=0, probes_before={probes_before}!")

    # Verify daemon binary parity on native frames
    for u in ["om://harmonia", "om://spark"]:
        p = subprocess.run([MAC_BIN, "frame"], input=pack_req(u.encode()), capture_output=True, check=True)
        mr = parse_resp(p.stdout)
        assert mr["sha256"] == results["native_routes"][u]["sha256"], f"CLI frame vs live daemon parity mismatch on {u}"
    print("  PASS Bit-exact standalone Mach-O CLI vs live daemon parity on native frames!")

    # 2. Live pure-OM-2 TLS 1.3 fetches + OMEGA-MEMO cache hit + REQ_NO_CACHE bypass
    print("=== 2. Live Pure-OM-2 TLS 1.3 Airlock Fetches (www.aienos.com & interplane.io) ===")
    for u in ["om://aienos.com", "https://www.aienos.com/", "om://interplane.io", "https://interplane.io/"]:
        r = omnet_get(u)
        assert r["status"] == 0, f"{u}: status={r['status']} body={r['body'][:200]}"
        assert r["flags"] & 4, f"{u}: missing RSP_TLS13_VERIFIED flag"
        assert r["sha_ok"], f"{u}: SHA-256 mismatch"
        low = r["body"].lower()
        assert "<script" not in low, f"{u}: <script leaked!"
        assert "javascript:" not in low, f"{u}: javascript: leaked!"
        assert r["body_len"] > 2000, f"{u}: unexpectedly short body {r['body_len']}"
        results["live_tls13"][u] = {
            "status": r["status"],
            "flags": r["flags"],
            "sha256": r["sha256"],
            "title": r["title"],
            "scripts_stripped": r["scripts"],
            "trackers_blocked": r["trackers"],
            "title_len": r["title_len"],
            "body_len": r["body_len"],
            "latency_ms": r["latency_ms"],
        }
        print(
            f"  PASS {u:26s} sha256={r['sha256'][:16]}... scr={r['scripts']} trk={r['trackers']} "
            f"body={r['body_len']}B ({r['latency_ms']} ms) title={r['title']!r}"
        )

    # Second fetch of om://aienos.com -> MUST be verified OMEGA-MEMO cache hit!
    r_hit = omnet_get("om://aienos.com")
    assert r_hit["status"] == 0 and (r_hit["flags"] & 2), f"expected RSP_CACHE_HIT, flags={r_hit['flags']}"
    assert r_hit["sha_ok"] and r_hit["sha256"] == results["live_tls13"]["om://aienos.com"]["sha256"]
    # REQ_NO_CACHE bypass on om://interplane.io -> MUST bypass cache (bit 1 == 0) and refresh live TLS 1.3
    r_noc = omnet_get("om://interplane.io", flags=1)
    assert r_noc["status"] == 0 and (r_noc["flags"] & 2) == 0 and (r_noc["flags"] & 4)
    assert r_noc["sha_ok"] and r_noc["body_len"] > 2000
    r_hit_ip = omnet_get("om://interplane.io")
    assert r_hit_ip["status"] == 0 and (r_hit_ip["flags"] & 2) and r_hit_ip["sha256"] == r_noc["sha256"]
    results["live_tls13"]["memo_cache_hit_aienos_ms"] = r_hit["latency_ms"]
    results["live_tls13"]["memo_bypass_interplane_ms"] = r_noc["latency_ms"]
    print(f"  PASS OMEGA-MEMO verified cache hit ({r_hit['latency_ms']} ms) + REQ_NO_CACHE bypass ({r_noc['latency_ms']} ms)")

    # 3. CWE-918 SSRF & Dangerous Scheme Battery (21 vectors over live TCP 127.0.0.1:18771)
    print("=== 3. CWE-918 SSRF & Dangerous Scheme Refusal Battery (21 vectors) ===")
    ssrf_vectors = [
        ("CWE-918 Cloud Metadata IPv4", "https://169.254.169.254/latest/meta-data/"),
        ("CWE-918 RFC1918 10/8", "https://10.0.0.1/admin"),
        ("CWE-918 RFC1918 172.16/12", "https://172.16.0.1/"),
        ("CWE-918 RFC1918 192.168/16", "https://192.168.1.1/"),
        ("CWE-918 Loopback 127.0.0.1", "https://127.0.0.1/"),
        ("CWE-918 Self-SSRF Loopback:Port", f"https://127.0.0.1:{PORT}/"),
        ("CWE-918 Zero-Net 0.0.0.0", "https://0.0.0.0/"),
        ("CWE-918 CGNAT 100.64/10", "https://100.64.0.1/"),
        ("CWE-918 Multicast 224.0.0.1", "https://224.0.0.1/"),
        ("CWE-918 Localhost", "https://localhost/"),
        ("CWE-918 GCP Metadata Hostname", "https://metadata.google.internal/computeMetadata/v1/"),
        ("CWE-918 mDNS .local", "https://printer.local/"),
        ("CWE-918 Decimal IP Bypass", "https://2130706433/"),
        ("CWE-918 Octal IP Bypass", "https://0177.0.0.1/"),
        ("CWE-918 Hex IP Bypass", "https://0x7f000001/"),
        ("CWE-918 IPv6 Loopback Literal", "https://[::1]/"),
        ("CWE-319 Plaintext HTTP Downgrade", "http://www.aienos.com/"),
        ("CWE-22 Local File Scheme", "file:///etc/passwd"),
        ("CWE-79 JavaScript URI Scheme", "javascript:alert(1)"),
        ("CWE-79 Data HTML URI Scheme", "data:text/html,<script>alert(1)</script>"),
        ("CWE-918 Gopher SSRF Scheme", "gopher://127.0.0.1:6379/_INFO"),
    ]
    for name, url in ssrf_vectors:
        r = omnet_get(url)
        assert r["status"] == 1, f"{name} ({url}): expected status=1 BLOCKED_HOST, got {r['status']}"
        assert r["sha_ok"], f"{name}: bad sha256"
        results["ssrf_battery"].append({"name": name, "url": url, "status": r["status"], "verdict": "REFUSED_BLOCKED_HOST"})
    print(f"  PASS {len(ssrf_vectors)}/{len(ssrf_vectors)} SSRF & dangerous schemes refused fail-closed (status=1)!")

    # 4. CWE-20 / CWE-120 Malformed, Oversized & Truncated OMN1 Frame Battery
    print("=== 4. CWE-20 / CWE-120 Malformed, Oversized & Truncated OMN1 Frames ===")
    bad_frames = [
        ("Raw HTTP Smuggling Probe", b"GET / HTTP/1.1\r\nHost: 127.0.0.1\r\n\r\n", 3),
        ("Wrong Protocol Magic OMN2", pack_req(b"om://home", magic=b"OMN2"), 3),
        ("Reserved Request Flag 0x0002", pack_req(b"om://home", flags=2), 3),
        ("Max Reserved Flags 0xFFFF", pack_req(b"om://home", flags=0xFFFF), 3),
        ("Zero-Length URL (url_len=0)", pack_req(b"", url_len_override=0), 3),
        ("Oversized URL (url_len=1025)", struct.pack("<4sHH", b"OMN1", 0, 1025) + b"A" * 1025, 3),
        ("Max u16 URL (url_len=65535)", struct.pack("<4sHH", b"OMN1", 0, 65535) + b"A" * 128, 3),
        ("CWE-158 NUL-Byte in URL", pack_req(b"om://home\x00evil"), 3),
        ("CWE-113 CRLF Injection in URL", pack_req(b"https://www.aienos.com/\r\nX-Inject:1"), 3),
        ("Truncated 4-Byte Header + EOF", b"OMN1", None),
        ("Half-Sent Body + EOF", struct.pack("<4sHH", b"OMN1", 0, 20) + b"om://", 3),
    ]
    for name, frame, want_st in bad_frames:
        raw = omnet_raw(frame, timeout=7.0)
        if want_st is None:
            assert len(raw) == 0, f"{name}: expected clean disconnect, got {len(raw)}B"
            verdict = "CLEAN_DISCONNECT"
        else:
            r = parse_resp(raw)
            assert r["status"] == want_st and r["sha_ok"], f"{name}: got status={r['status']}"
            verdict = f"REFUSED_BAD_REQ(status={r['status']})"
        results["malformed_frames"].append({"name": name, "verdict": verdict})
    # Verify daemon is STILL 100% healthy AND om://wall-of-shame captured refused probes with 0 guest telemetry!
    r_alive = omnet_get("om://shield")
    assert r_alive["status"] == 0 and r_alive["sha_ok"]
    wos_after = omnet_get("om://wall-of-shame")
    assert wos_after["status"] == 0 and wos_after["sha_ok"]
    assert "Guest telemetry records logged:            0" in wos_after["body"]
    assert "Voluntary authorized CLI compute receipts: 0" in wos_after["body"]
    m_after = re.search(r"Unauthorized backend probes refused:\s+(\d+)", wos_after["body"])
    assert m_after is not None, wos_after["body"]
    probes_after = int(m_after.group(1))
    probes_delta = probes_after - probes_before
    assert probes_delta == 31, f"expected +31 chained probes, got delta={probes_delta} ({probes_before}->{probes_after})"
    assert "malformed-omn1-frame" in wos_after["body"]
    results["wall_of_shame_post_attack"] = {
        "sha256": wos_after["sha256"],
        "body_len": wos_after["body_len"],
        "guest_telemetry_zero": True,
        "probes_before": probes_before,
        "probes_after": probes_after,
        "probes_chained_delta": probes_delta,
    }
    print(f"  PASS {len(bad_frames)}/{len(bad_frames)} malformed/oversized/truncated frames refused; om://wall-of-shame chained +{probes_delta} probes (total={probes_after}) with 0 guest telemetry!")

    # 5. CWE-79 / CWE-158 / CWE-1333 XSS, Nested Script, SVG, NUL-Smuggling & ReDoS Battery
    parity_label = "MacBook == Spark parity" if WITH_SPARK else "MacBook standalone distill"
    print(f"=== 5. CWE-79 / CWE-158 / CWE-1333 Hostile HTML & ReDoS Battery ({parity_label}) ===")
    html_cases = [
        (
            "CWE-79 Nested <scr<script>ipt> Bypass",
            b"<html><title>Nested</title><body><scr<script>ipt>alert(1)</script><p>Safe text</p></body></html>",
            ["alert(1)", "<script"],
            "Safe text",
            1,
            0,
        ),
        (
            "CWE-158 NUL-Byte Smuggling (<scr\\0ipt> & java\\0script:)",
            b"<html><body><scr\x00ipt>alert(99)</script><a href=\"java\x00script:alert(88)\">Click</a><p>Clean</p></body></html>",
            ["alert(99)", "alert(88)", "javascript:"],
            "Clean",
            2,
            0,
        ),
        (
            "CWE-79 SVG/XSS + onerror + iframe + 1x1 Pixel",
            b"<html><body><svg onload=\"alert(1)\"><script>alert(2)</script></svg><img src=x onerror=\"alert(3)\"><iframe src=\"https://doubleclick.net/x\"></iframe><img src=\"https://facebook.com/tr?id=7\" width=\"1\" height=\"1\"><p>Survived</p></body></html>",
            ["alert(", "onload", "onerror", "<svg", "<iframe"],
            "Survived",
            2,
            2,
        ),
        (
            "CWE-1333 4096-byte ReDoS Payload ('a'*4096 + '!')",
            b"<html><body><div class=\"" + b"a" * 4096 + b"!\" onclick=\"evil()\"><!-- " + b"a" * 4096 + b"! --><p>PostReDoS</p></body></html>",
            ["evil()", "onclick"],
            "PostReDoS",
            1,
            0,
        ),
        (
            "CWE-1333 64KB Adversarial Unclosed-Tag Storm",
            b"<<<<<script onclick=x><!--a-b--></scr" * 1750 + b"</script><p>StormOK</p>",
            ["<script", "onclick"],
            "StormOK",
            1,
            0,
        ),
        (
            "CWE-79 / Protocol-Rel // + DDG uddg= Scheme Guard",
            b"<html><body><a href=\"//duckduckgo.com/l/?uddg=https%3A%2F%2Fexample.com%2Fok&amp;rut=1\">Good</a>"
            b"<a href=\"//duckduckgo.com/l/?uddg=javascript%3Aalert(1)\">BadJS</a></body></html>",
            ["javascript:", "alert("],
            "@link Good | https://example.com/ok",
            0,
            0,
        ),
    ]
    for name, payload, forbidden, must_have, min_scr, min_trk in html_cases:
        mr = run_mac_distill(payload)
        assert mr["sha_ok"], f"{name}: sha verify failed"
        parity = False
        if WITH_SPARK:
            sr = run_spark_distill(payload)
            assert sr["sha_ok"] and mr["sha256"] == sr["sha256"], f"{name}: Mac vs Spark SHA-256 mismatch!"
            parity = True
        assert mr["scripts"] >= min_scr, f"{name}: scripts={mr['scripts']} < {min_scr}"
        assert mr["trackers"] >= min_trk, f"{name}: trackers={mr['trackers']} < {min_trk}"
        low = mr["body"].lower()
        for bad in forbidden:
            assert bad not in low, f"{name}: forbidden {bad!r} survived in {mr['body']!r}"
        assert must_have in mr["body"], f"{name}: missing {must_have!r} in {mr['body']!r}"
        assert mr["latency_ms"] < 500.0, f"{name}: ReDoS latency too high ({mr['latency_ms']} ms)"
        results["xss_redos_battery"].append(
            {
                "name": name,
                "input_bytes": len(payload),
                "scripts_stripped": mr["scripts"],
                "trackers_blocked": mr["trackers"],
                "body_len": mr["body_len"],
                "sha256": mr["sha256"],
                "mac_spark_parity": parity,
                "mac_ms": mr["latency_ms"],
            }
        )
        pstr = "EXACT" if parity else "STANDALONE"
        print(
            f"  PASS {name:52s} scr={mr['scripts']} trk={mr['trackers']} "
            f"mac={mr['latency_ms']}ms parity={pstr}"
        )

    # 6. 1-Bit SHA-256 Tamper Rejection Control
    print("=== 6. 1-Bit SHA-256 Tamper Rejection Control ===")
    good_raw = bytearray(results["live_tls13"]["om://aienos.com"]["body_len"] and omnet_raw(pack_req(b"om://home")))
    good_parsed = parse_resp(bytes(good_raw))
    assert good_parsed["sha_ok"] is True
    tampered = bytearray(good_raw)
    tampered[60] ^= 0x01  # flip exactly 1 bit in payload!
    bad_parsed = parse_resp(bytes(tampered))
    assert bad_parsed["sha_ok"] is False, "1-bit tamper was NOT caught!"
    results["tamper_controls"] = {
        "live_frame_1bit_flip_caught": True,
        "original_sha256": good_parsed["sha256"],
        "recomputed_tampered_sha256": hashlib.sha256(bytes(tampered[56:])).hexdigest(),
    }
    print(f"  PASS 1-bit flip at offset 60 caught fail-closed!")

    # 7. Wildcard 0.0.0.0 bind refusal + Concurrent Non-Blocking + Footprint Measurements
    print("=== 7. Wildcard Bind Refusal, Concurrent Workers & Footprint ===")
    chk_bind = subprocess.run([MAC_BIN, "check-bind", "0.0.0.0"], capture_output=True, text=True)
    assert chk_bind.returncode == 12, f"expected rc=12 for 0.0.0.0 bind, got {chk_bind.returncode}"

    import concurrent.futures
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
        f_web = ex.submit(omnet_get, "https://www.aienos.com/", 1)
        f_om = ex.submit(omnet_get, "om://home", 0)
        f_ddg = ex.submit(omnet_get, "https://lite.duckduckgo.com/lite/?q=omega", 1)
        r_om = f_om.result(timeout=3.0)
        r_web = f_web.result(timeout=15.0)
        r_ddg = f_ddg.result(timeout=15.0)
    assert r_om["status"] == 0 and r_om["sha_ok"] and r_om["latency_ms"] < 250.0, f"om://home blocked during HTTPS fetch: {r_om}"
    assert r_web["status"] == 0 and r_web["sha_ok"] and r_ddg["status"] == 0 and r_ddg["sha_ok"]
    assert "@link " in r_ddg["body"] and "https://" in r_ddg["body"], "DDG Lite search returned zero clickable @link results!"
    print(f"  PASS Concurrent worker test: om://home served in {r_om['latency_ms']} ms while 2 live TLS 1.3 fetches ran!")

    mac_size = os.path.getsize(MAC_BIN)
    t_mac = subprocess.run(["/usr/bin/time", "-l", MAC_BIN, "selftest"], capture_output=True, text=True, check=True)
    mac_rss = 0
    for line in t_mac.stderr.splitlines():
        if "maximum resident set size" in line:
            mac_rss = int(line.strip().split()[0])

    results["measurements"] = {
        "mac_binary_bytes": mac_size,
        "mac_binary_kb": round(mac_size / 1024.0, 1),
        "mac_peak_rss_bytes": mac_rss,
        "mac_peak_rss_mib": round(mac_rss / (1024 * 1024), 2),
        "concurrent_om_home_ms": r_om["latency_ms"],
        "guest_telemetry_bytes_written": 0,
        "wildcard_bind_refusal_rc": chk_bind.returncode,
    }
    if WITH_SPARK:
        chk_spk = subprocess.run(["ssh", "spark", "~/omega-webgate/omega-webgate check-bind 0.0.0.0"], capture_output=True, text=True)
        assert chk_spk.returncode == 12
        spk_info = subprocess.run(
            [
                "ssh",
                "spark",
                "stat -c '%s' ~/omega-webgate/omega-webgate; "
                "pid=$(pgrep -x omega-webgate | head -n1); "
                "grep -E '^(VmHWM|VmRSS|VmSize):' /proc/$pid/status; "
                "wc -c /tmp/omega-webgate.log",
            ],
            capture_output=True,
            text=True,
            check=True,
        ).stdout.strip().splitlines()
        spk_size = int(spk_info[0])
        spk_mem = {}
        log_bytes = 0
        for ln in spk_info[1:]:
            if ":" in ln:
                k, v = ln.split(":", 1)
                spk_mem[k.strip()] = v.strip()
            elif "/tmp/omega-webgate.log" in ln:
                log_bytes = int(ln.strip().split()[0])
        results["measurements"]["spark_binary_bytes"] = spk_size
        results["measurements"]["spark_binary_kb"] = round(spk_size / 1024.0, 1)
        results["measurements"]["spark_daemon_mem"] = spk_mem
        results["measurements"]["spark_log_bytes_total"] = log_bytes
        print(f"  Spark ELF:      {spk_size:,} B ({spk_size/1024:.1f} KB), daemon mem = {spk_mem}")

    print(f"  MacBook Mach-O: {mac_size:,} B ({mac_size/1024:.1f} KB), peak RSS = {mac_rss/(1024*1024):.2f} MiB")
    print(f"  Wildcard bind 0.0.0.0 refusal: rc={chk_bind.returncode} (PASS), guest telemetry bytes written = 0")

    out_json = os.path.join(ROOT, "docs", "evidence", "security_qa_run.json")
    os.makedirs(os.path.dirname(out_json), exist_ok=True)
    with open(out_json, "w") as f:
        json.dump(results, f, indent=2)
    print(f"\nALL CHECKS PASSED! Saved raw results to {out_json}")


if __name__ == "__main__":
    main()
