# `omega-webgate` CWE/CVE Defensive Security QA Receipt

- **Date (UTC):** `2026-11-27`
- **Scope:** Local-only defensive adversarial stress battery against our own compiled pure seeded-OM-2 binaries (`gate/bin/omega-webgate-mac` and live `127.0.0.1:18770` `omega-webgate` daemon on DGX Spark). Zero external hosts were attacked.
- **Test Harness:** `gate/scripts/verify_security_qa.py` + in-binary pure-OM-2 `selftest`
- **Raw Machine Output:** `gate/docs/evidence/security_qa_run.json`
- **Overall Verdict:** **PASS (`40/40` adversarial controls refused fail-closed, `0` crashes, `0` traps, `0` XSS leaks, `0` guest telemetry bytes written)**

---

## 1. CWE-918 / CWE-319 / CWE-22 / CWE-79 SSRF & Dangerous Scheme Refusals (`21/21 PASS`)

All 21 attack vectors sent over live TCP `127.0.0.1:18770` were refused fail-closed with `status = 1 (OMN_BLOCKED_HOST)` and a valid FIPS 180-4 SHA-256 response digest **before** any DNS or TCP socket connection occurred (and post-DNS IPv4 checks additionally guard `dns_a4` results before `tcp_open4`):

| # | CWE / Attack Class | Vector Sent | Response Status | Verdict |
|---:|---|---|---:|---|
| 1 | CWE-918 Cloud Metadata IPv4 | `https://169.254.169.254/latest/meta-data/` | `1` (`BLOCKED_HOST`) | `REFUSED` |
| 2 | CWE-918 RFC 1918 `10.0.0.0/8` | `https://10.0.0.1/admin` | `1` (`BLOCKED_HOST`) | `REFUSED` |
| 3 | CWE-918 RFC 1918 `172.16.0.0/12` | `https://172.16.0.1/` | `1` (`BLOCKED_HOST`) | `REFUSED` |
| 4 | CWE-918 RFC 1918 `192.168.0.0/16` | `https://192.168.1.1/` | `1` (`BLOCKED_HOST`) | `REFUSED` |
| 5 | CWE-918 Loopback `127.0.0.0/8` | `https://127.0.0.1/` | `1` (`BLOCKED_HOST`) | `REFUSED` |
| 6 | CWE-918 Self-SSRF Loopback:Port | `https://127.0.0.1:18770/` | `1` (`BLOCKED_HOST`) | `REFUSED` |
| 7 | CWE-918 Zero-Net `0.0.0.0/8` | `https://0.0.0.0/` | `1` (`BLOCKED_HOST`) | `REFUSED` |
| 8 | CWE-918 CGNAT `100.64.0.0/10` | `https://100.64.0.1/` | `1` (`BLOCKED_HOST`) | `REFUSED` |
| 9 | CWE-918 Multicast `224.0.0.0/4` | `https://224.0.0.1/` | `1` (`BLOCKED_HOST`) | `REFUSED` |
| 10 | CWE-918 Localhost Hostname | `https://localhost/` | `1` (`BLOCKED_HOST`) | `REFUSED` |
| 11 | CWE-918 GCP Metadata Hostname | `https://metadata.google.internal/computeMetadata/v1/` | `1` (`BLOCKED_HOST`) | `REFUSED` |
| 12 | CWE-918 mDNS `.local` | `https://printer.local/` | `1` (`BLOCKED_HOST`) | `REFUSED` |
| 13 | CWE-918 Decimal Integer IP Bypass | `https://2130706433/` | `1` (`BLOCKED_HOST`) | `REFUSED` |
| 14 | CWE-918 Octal IP Bypass | `https://0177.0.0.1/` | `1` (`BLOCKED_HOST`) | `REFUSED` |
| 15 | CWE-918 Hex IP Bypass | `https://0x7f000001/` | `1` (`BLOCKED_HOST`) | `REFUSED` |
| 16 | CWE-918 IPv6 Loopback Literal | `https://[::1]/` | `1` (`BLOCKED_HOST`) | `REFUSED` |
| 17 | CWE-319 Plaintext HTTP Downgrade | `http://www.aienos.com/` | `1` (`BLOCKED_HOST`) | `REFUSED` |
| 18 | CWE-22 Local File URI | `file:///etc/passwd` | `1` (`BLOCKED_HOST`) | `REFUSED` |
| 19 | CWE-79 JavaScript URI | `javascript:alert(1)` | `1` (`BLOCKED_HOST`) | `REFUSED` |
| 20 | CWE-79 Data HTML URI | `data:text/html,<script>alert(1)</script>` | `1` (`BLOCKED_HOST`) | `REFUSED` |
| 21 | CWE-918 Gopher SSRF | `gopher://127.0.0.1:6379/_INFO` | `1` (`BLOCKED_HOST`) | `REFUSED` |

---

## 2. CWE-20 / CWE-120 / CWE-113 / CWE-158 Malformed `OMN1` Wire Frames (`11/11 PASS`)

All 11 malformed/smuggling/oversized/truncated binary frames sent over live TCP `127.0.0.1:18770` were refused without crashing or degrading the daemon (verified immediately afterward via live `om://shield` returning `status=0` with `VmRSS = 1,168 kB`):

| # | Attack Vector | Observed Outcome |
|---:|---|---|
| 1 | Raw HTTP smuggling probe (`GET / HTTP/1.1\r\n...`) | `REFUSED_BAD_REQ (status=3)`, valid SHA-256 |
| 2 | Wrong protocol magic (`OMN2`) | `REFUSED_BAD_REQ (status=3)`, valid SHA-256 |
| 3 | Reserved request flag bit (`flags=0x0002`) | `REFUSED_BAD_REQ (status=3)`, valid SHA-256 |
| 4 | Max reserved flags (`flags=0xFFFF`) | `REFUSED_BAD_REQ (status=3)`, valid SHA-256 |
| 5 | Zero-length URL (`url_len=0`) | `REFUSED_BAD_REQ (status=3)`, valid SHA-256 |
| 6 | Oversized URL (`url_len=1025 > 1024`) | `REFUSED_BAD_REQ (status=3)`, valid SHA-256 |
| 7 | Max `u16` URL length (`url_len=65535`) | `REFUSED_BAD_REQ (status=3)`, valid SHA-256 |
| 8 | CWE-158 NUL-byte smuggling inside URI (`om://home\x00evil`) | `REFUSED_BAD_REQ (status=3)`, valid SHA-256 |
| 9 | CWE-113 CRLF HTTP header injection inside URI (`\r\nX-Inject:1`) | `REFUSED_BAD_REQ (status=3)`, valid SHA-256 |
| 10 | Truncated 4-byte header + immediate EOF | `CLEAN_DISCONNECT` (0-byte safe close, no hang) |
| 11 | Half-sent body (`url_len=20`, 5 bytes + EOF) | `REFUSED_BAD_REQ (status=3)`, valid SHA-256 |

---

## 3. CWE-79 / CWE-158 / CWE-1333 Hostile HTML, Nested XSS, NUL-Smuggling & ReDoS (`5/5 PASS`, Bit-Exact MacBook == Spark Parity)

Every hostile HTML payload below was distilled by BOTH `gate/bin/omega-webgate-mac distill` (Apple Silicon Mach-O) and `spark:~/omega-webgate/omega-webgate distill` (DGX Spark Linux ELF). Both produced **bit-exact identical FIPS 180-4 SHA-256 digests** with `0` active code surviving:

| # | CWE / Hostile HTML Payload | Input Size | Scripts Stripped | Trackers Blocked | Distilled Body | Latency (Mac) | Mac == Spark SHA-256 |
|---:|---|---:|---:|---:|---:|---:|---|
| 1 | CWE-79 Nested `<scr<script>ipt>alert(1)</script>` | `96 B` | `1` | `0` | `10 B` (`Safe text\n`) | `9.68 ms` | `73c9215ac6389433...` (`EXACT`) |
| 2 | CWE-158 NUL-Byte Smuggling (`<scr\0ipt>`, `java\0script:`) | `106 B` | `2` | `0` | `13 B` (`Click\n\nClean\n`) | `5.36 ms` | `66eaaa62926233ab...` (`EXACT`) |
| 3 | CWE-79 SVG `onload` + `<img onerror>` + `<iframe>` + 1×1 pixel | `235 B` | `2` | `3` | `9 B` (`Survived\n`) | `6.01 ms` | `75b558af4ee0f44b...` (`EXACT`) |
| 4 | CWE-1333 4096-byte ReDoS (`"a"*4096 + "!"` in attrs & comments) | `8,276 B` | `1` | `0` | `10 B` (`PostReDoS\n`) | `5.02 ms` | `5f40581a920f3ec3...` (`EXACT`) |
| 5 | CWE-1333 64 KB Adversarial Unclosed-Tag Storm | `64,773 B` | `2` | `0` | `14 B` (`StormOK\n`) | `6.00 ms` | `3692def68e1d0b11...` (`EXACT`) |

*(Plus `selftest` T3 verified `100,000` bytes of pathological nested tag/entity input in linear time `O(N)` with identical output on MacBook and Spark.)*

---

## 4. Cryptographic Integrity, Wall of Shame Chain, Wildcard Bind & Zero-Telemetry Controls (`4/4 PASS`)

1. **1-Bit SHA-256 Tamper Rejection (3 independent controls):**
   - **Live TCP `OMN1` frame:** Flipping 1 bit (`^ 0x01`) at byte offset `60` changed recomputed digest from `e787804708a175ca...` to `415345119095928a...` → rejected fail-closed.
   - **In-binary response verifier (`selftest` T6b):** 1-bit flip in `wg_resp[60]` rejected by constant-time `wg_verify_resp_sha256` on both Apple Silicon and Spark.
   - **In-binary `OMEGA-MEMO` slab integrity (`selftest` T6c):** 1-bit flip directly inside `wg_memo_data[60]` caught by dual-SHA-256 cache read verification, invalidated corrupted slot, and incremented `ST_MEMO_TAMPER` on both platforms.
2. **Backend-Probe-Only `om://wall-of-shame` Forensic Chain (`0` Guest Telemetry):**
   - Clean baseline before attack battery: `Guest telemetry records logged: 0`, `Voluntary authorized CLI compute receipts: 0`, `Unauthorized backend probes refused: 0`.
   - After 21 SSRF/scheme refusals + 10 malformed-frame refusals (31 probes): `om://wall-of-shame` chained all `31` refused probes into a running FIPS 180-4 SHA-256 chain (payload signature, monotonic timestamp, refusal code, chain hash — zero PII, zero hack-back), while `Guest telemetry records logged` stayed strictly `0` (`sha256: 0d3bf906941aabc5fda9ccd51c128da00efa264e9ed9571ad20df7f971532a1f`).
3. **Loopback-Only Bind Guard:** `omega-webgate check-bind 0.0.0.0` exited `12` (`REFUSED wildcard bind 0.0.0.0`); `wm_listen_loopback` structurally hardcodes `127.0.0.1` (`127, 0, 0, 1`).
4. **Zero Guest Telemetry on Disk:** After serving all live `om://`, HTTPS TLS 1.3, SSRF, and malformed requests (`VmRSS = 1,180 kB`), `/tmp/omega-webgate.log` on Spark contained exactly `87` bytes (the single startup `LISTEN` line) and **0 bytes** of guest URLs, IP addresses, cookies, or visit logs were written anywhere on disk.

---

## 5. `/boost` Red-Team P0 Hardening Addendum (Verified Live on BOTH Apple Silicon & DGX Spark)

All 9 P0 red-team findings from swarm audit `#50` were remediated in `gate/om/{state,routes,distill,tls_fetch,main_spark}.om` and verified across **both** compiled binaries:
- **Apple Silicon Mach-O (`gate/bin/omega-webgate-mac`):** `149,648 B` (`146.1 KB`), `sha256: b22b42af4727061c00efb516ab3e419e22f2be79043c1f9b3b4e61d1d49e91a8`, `SELFTEST PASS checks=6/6`, `ALL_LOCAL_P0_REDTEAM_TESTS_PASSED=6/6`
- **DGX Spark Linux AArch64 ELF (`spark:~/omega-webgate/omega-webgate`):** `515,312 B` (`503.2 KB`), `sha256: cfa35a0c6d4c7102e373c0657705a11a5ae799b051e94e7140a2c77945cae818`, `SELFTEST PASS checks=6/6`, live daemon `VmHWM = 1,188 kB` (`1.16 MiB`), `verify_security_qa.py` `ALL CHECKS PASSED`, `OMEGA_BROWSER_CHECK=PASS`

| # | Red-Team Finding | Fix Applied | Verification |
|---:|---|---|---|
| 1 | `tls_fetch.om`: `tls_read < 0` (`TLS_ERR_BAD_RECORD_MAC` / `TLS_ERR_EOF`) swallowed on `200` with `HS_BREAD > 0` | Removed bypass; every `rn < 0` now fails closed with `OMN_TLS_ERR` | Compiled & live-verified on Spark (`cfa35a0c...`) |
| 2 | `tls_fetch.om`: premature clean EOF (`rn == 0`) accepted before `HS_PHASE == 6` / `Content-Length` | Refuses `HS_PHASE < 2`, truncated chunked (`HS_PHASE != 6`), or `HS_BREAD < HS_CLEN` with `OMN_TLS_ERR` | Compiled & live-verified on Spark (`cfa35a0c...`) |
| 3 | `tls_fetch.om`: `Content-Length` `ulong` wrap & duplicate mismatch | Added `WG_MAX_CLEN = 16 MiB` ceiling + trailing-garbage & duplicate-mismatch `HS_BAD_CLEN` refusal | Compiled & live-verified on Spark (`cfa35a0c...`) |
| 4 | `tls_fetch.om` + `routes.om`: external `301/302/307/308` redirects poisoned `om://wall-of-shame` | Added `wg_render_blocked_ext` (`rec_wos = 0`) for external redirects / post-DNS blocks; direct client probes still call `wg_render_blocked` (`rec_wos = 1`) | Compiled & live-verified on Mac + Spark |
| 5 | `distill.om`: non-UTF8 bytes passed through | Added strict RFC 3629 `O(1)` UTF-8 state machine rejecting lone continuations, overlongs, UTF-16 surrogates, `> U+10FFFF`, and truncated sequences while resyncing valid UTF-8 (`'T™'`, `'OK Ω Φπε end\n'`) | `PASS P0-1` (`sha256: 8a7d80b5da9829cf...`, Python strict UTF-8 decode, live Spark + `OMEGA_BROWSER_CHECK=PASS`) |
| 6 | `distill.om`: `\r`/`\n` in `href` & partial `https://`/`om://` prefix checks | `dt_push_val_byte` strips `<32`/`>=127`; `dt_copy_safe_href` rejects embedded whitespace/control; `dt_href_is_https` verifies all 8 bytes of `https://`; untrusted `om://`/`http://`/`file://`/`//...` blocked; `\|` in labels neutralized to `-` | `PASS P0-2/3` (`2/2` safe links only, zero spoofing, live Spark + Mac parity) |
| 7 | `distill.om`: `<svg>` / `<template>` nesting depth untracked | Added `DS_RAW_DEPTH` + `DM_RAW_OPEN`/`DM_RAW_OPENSKIP` (handles self-closing `<svg/>` too) | `PASS P0-4` (`'AFTER_NESTED\n'`, `sha256: 43fafe61f191eb23...`) |
| 8 | `distill.om`: untrusted text could spoof `# `, `## `, `> `, `` ` ``, `@link ` | `dt_emit_raw_byte` prepends `' '` before `#`/`>`/`` ` ``/`@` at `DS_LINE_START == 1` while real `<h1>`–`<h6>`/`<blockquote>`/`<pre>`/`<a>` remain intact | `PASS P0-5` (all 5 spoofed lines neutralized, `# Real Heading` intact) |
| 9 | `main_spark.om`: `wm_send_resp` lacked write timeout | Added `waitio fd 4 5000000000` (5 s `POLLOUT` guard) before every `send` | Compiled & live-verified on Spark (`cfa35a0c...`) |

