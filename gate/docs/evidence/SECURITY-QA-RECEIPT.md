# `omega-webgate` CWE/CVE Defensive Security QA Receipt

- **Date (UTC):** `2026-11-28`
- **Scope:** Local-only defensive adversarial stress battery against our standalone Apple Silicon pure seeded-OM-2 daemon (`gate/bin/omega-webgate-mac` LaunchAgent on `127.0.0.1:18771`) plus verified `selftest`/`check-bind`/live `fetch` parity on `spark:~/omega-webgate/omega-webgate`. Zero external hosts were attacked.
- **Test Harness:** `python3 gate/scripts/verify_security_qa.py` + in-binary pure-OM-2 `selftest`
- **Raw Machine Output:** `gate/docs/evidence/security_qa_run.json`
- **Overall Verdict:** **PASS (`42/42` adversarial controls refused fail-closed, `0` crashes, `0` traps, `0` `<defunct>` children, `0` XSS leaks, `0` guest telemetry bytes written)**

---

## 1. CWE-918 / CWE-319 / CWE-22 / CWE-79 SSRF & Dangerous Scheme Refusals (`21/21 PASS`)

All 21 attack vectors sent over live TCP `127.0.0.1:18771` were refused fail-closed with `status = 1 (OMN_BLOCKED_HOST)` and a valid FIPS 180-4 SHA-256 response digest **before** any DNS or TCP socket connection occurred (post-DNS IPv4 checks additionally guard `getaddrinfo`/`dns_a4` results before `tcp_open4`):

| # | CWE / Attack Class | Vector Sent | Response Status | Verdict |
|---:|---|---|---:|---|
| 1 | CWE-918 Cloud Metadata IPv4 | `https://169.254.169.254/latest/meta-data/` | `1` (`BLOCKED_HOST`) | `REFUSED` |
| 2 | CWE-918 RFC 1918 `10.0.0.0/8` | `https://10.0.0.1/admin` | `1` (`BLOCKED_HOST`) | `REFUSED` |
| 3 | CWE-918 RFC 1918 `172.16.0.0/12` | `https://172.16.0.1/` | `1` (`BLOCKED_HOST`) | `REFUSED` |
| 4 | CWE-918 RFC 1918 `192.168.0.0/16` | `https://192.168.1.1/` | `1` (`BLOCKED_HOST`) | `REFUSED` |
| 5 | CWE-918 Loopback `127.0.0.0/8` | `https://127.0.0.1/` | `1` (`BLOCKED_HOST`) | `REFUSED` |
| 6 | CWE-918 Self-SSRF Loopback:Port | `https://127.0.0.1:18771/` | `1` (`BLOCKED_HOST`) | `REFUSED` |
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

All 11 malformed/smuggling/oversized/truncated binary frames sent over live TCP `127.0.0.1:18771` were refused without crashing or degrading the daemon (verified immediately afterward via live `om://shield` returning `status=0`, concurrent `om://home` serving in `1.66 ms` while 2 live TLS 1.3 fetches ran, and `0` `<defunct>` child processes):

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

## 3. CWE-79 / CWE-158 / CWE-1333 Hostile HTML, Nested XSS, NUL-Smuggling & ReDoS (`6/6 PASS`)

Distilled locally by `gate/bin/omega-webgate-mac distill` (`distill.om` shared identically with Spark ELF, also verified `EXACT` via `--spark 18772` tunnel parity):

| # | CWE / Hostile HTML Payload | Input Size | Scripts Stripped | Trackers Blocked | Distilled Body | Latency (Mac) | Verified SHA-256 |
|---:|---|---:|---:|---:|---:|---:|---|
| 1 | CWE-79 Nested `<scr<script>ipt>alert(1)</script>` | `96 B` | `1` | `0` | `10 B` (`Safe text\n`) | `11.77 ms` | `73c9215ac6389433...` |
| 2 | CWE-158 NUL-Byte Smuggling (`<scr\0ipt>`, `java\0script:`) | `106 B` | `2` | `0` | `13 B` (`Click\n\nClean\n`) | `8.71 ms` | `66eaaa62926233ab...` |
| 3 | CWE-79 SVG `onload` + `<img onerror>` + `<iframe>` + 1×1 pixel | `235 B` | `2` | `3` | `9 B` (`Survived\n`) | `6.24 ms` | `75b558af4ee0f44b...` |
| 4 | CWE-1333 4096-byte ReDoS (`"a"*4096 + "!"` in attrs & comments) | `8,276 B` | `1` | `0` | `10 B` (`PostReDoS\n`) | `4.77 ms` | `5f40581a920f3ec3...` |
| 5 | CWE-1333 64 KB Adversarial Unclosed-Tag Storm | `64,773 B` | `2` | `0` | `14 B` (`StormOK\n`) | `4.82 ms` | `3692def68e1d0b11...` |
| 6 | CWE-79 Protocol-Rel `//` + DDG `uddg=` Scheme Guard | `176 B` | `0` | `0` | `47 B` (`@link Good \| https://example.com/ok`) | `3.96 ms` | `73dd97a6ca097beb...` |

*(Plus `selftest` T3 verified `100,000` bytes of pathological nested tag/entity input with identical digests on both Apple Silicon Mach-O and Spark ELF, and strict UTF-8 multi-byte boundary trimming at `512 B` title / `65,536 B` body passed with `utf-8` strict decoding.)*

---

## 4. Cryptographic Integrity, Wall of Shame Chain, Wildcard Bind & Zero-Telemetry Controls (`4/4 PASS`)

1. **1-Bit SHA-256 Tamper Rejection (4 independent controls):**
   - **Mach-O FIPS Integrity Tamper Control:** Flipped 1 bit in a scratch copy of `omega-webgate-mac`, re-signed with `codesign --force --sign -`, and confirmed `fips_integ` exited `30` fail-closed.
   - **Live TCP `OMN1` frame:** Flipping 1 bit (`^ 0x01`) at byte offset `60` changed digest from `c247568c6203c252...` to `babf19cdd7200820...` → rejected fail-closed.
   - **In-binary response & `OMEGA-MEMO` slab controls (`selftest` T6b/T6c):** Both passed (`resp_tamper_caught=1 slab_tamper_caught=1`) on Apple Silicon and Spark.
2. **Backend-Probe-Only `om://wall-of-shame` Forensic Chain (`0` Guest Telemetry):**
   - Baseline before stress battery: `Guest telemetry records logged: 0`, `Voluntary authorized CLI compute receipts: 0`, `probes_before=2` (prior check).
   - After 21 SSRF/scheme refusals + 10 malformed-frame refusals: chained `+31` exact refused probes (`2 -> 33`, `sha256: 9f0a8888219e15b96dafe346fe0dbaa89580422cdf38123acc160428b90c449c`) while `Guest telemetry records logged` stayed `0`.
3. **Loopback-Only Bind Guard:** `omega-webgate-mac check-bind 0.0.0.0` (and installed `.app` binary + Spark ELF) exited `12`; `wm_listen_loopback` binds `127.0.0.1` only.
4. **Zero Guest Telemetry Written:** `guest_telemetry_bytes_written = 0`, `mac_peak_rss_mib = 2.31` (`2,424,832 B`), `spark_daemon_rss_kb = 796`.
