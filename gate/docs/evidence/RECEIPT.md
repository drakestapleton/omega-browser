# `omega-webgate` Hardware & Protocol Verification Receipt

- **Date (UTC):** `2026-11-28`
- **Status:** `HOST-VERIFIED` (Standalone Apple Silicon macOS ARM64 Mach-O + DGX Spark Linux AArch64 ELF parity)
- **Implementation:** 100% pure seeded OM-2 (`gate/om/{pal_darwin,pal_linux,state,ssrf,distill,memo,routes,selftest,tls_fetch,main_serve}.om`) + unmodified pure seeded-OM-2 `omega-mv/om/tls/` (RFC 8446 TLS 1.3, X25519MLKEM768 / X25519, ChaCha20-Poly1305 / AES-128-GCM, strict X.509 v3 verification over `/etc/ssl/cert.pem`, FIPS 180-4 SHA-256, HMAC-SHA-256 binary integrity boundary)
- **Protocol Specification:** `gate/docs/OMNET1.md` (`OMN1` binary frames over TCP loopback `127.0.0.1:18771`; wildcard `0.0.0.0` bind refused `rc=12`)

---

## 1. Compilers & Compiled Artifacts

| Target | Compiler / Pipeline | Compiler SHA-256 | Output Artifact | Binary Size | Artifact SHA-256 |
|---|---|---|---|---:|---|
| **Apple Silicon macOS (Standalone ARM64 Mach-O + `om/tls`)** | `~/.local/bin/omc` (`target a64macos` bootstrapping `seed/ng` `@ng front-ir` -> `@ng opt` -> `@ng a64 macho`) + `compose_mac_tls.py` + Mach-O `itool` | `68a590c37dfb1ec37a183f0032e02db1570db299266f574f65556edfc70feb9c` | `gate/bin/omega-webgate-mac` (ad-hoc `-i dev.aien.omega-webgate`, `RunAtLoad` LaunchAgent `:18771`) | `707,792 B` (`691.2 KB`) | `e7b4d837708693b0df85274321cdd9f2e3f160a8974994ed2959e899c40e99f0` |
| **DGX Spark Linux (AArch64 Static ELF + `om/tls`)** | `spark:~/canon/omega-mv/seed/out/omc` (`om2` + `om/tls/build.sh`) | `28fca13d44054e26f78c33d1753fd5c005d08e9144d95985c90bd75b60885072` | `spark:~/omega-webgate/omega-webgate` | `539,748 B` (`527.1 KB`) | `b4266eff86b9620353913ecfe8792dcf2792be374c091822a07dee6f2f58d8d8` |

> **Milestone 1 Standalone Resolution:** `pal_darwin.om` maps `om/tls` primitives cleanly onto `/usr/lib/libSystem.B.dylib` (`getaddrinfo`, `arc4random_buf`, `clock_gettime`, `fcntl` `O_NONBLOCK`, `poll`, `fork`/`pipe`, `/etc/ssl/cert.pem`, signed->unsigned `pal_i64_u64` wrappers including `waitpid(-1, WNOHANG)` zombie reaping, and deterministic Mach-O `[0..LC_CODE_SIGNATURE.dataoff)` FIPS HMAC-SHA-256 boundary) without modifying `~/workspace/omega-mv`. Both Apple Silicon Mach-O and Spark Linux ELF build from the shared `main_serve.om` source (with `wm_listen_loopback` setting Linux `sin_family = AF_INET` and `pal_linux.om` adding `MSG_NOSIGNAL`).

---

## 2. Footprint & Memory Measurements vs Chrome

| Process | Binary Size | Peak Resident Memory (`RSS`) | Notes |
|---|---:|---:|---|
| **`omega-webgate-mac` (Standalone Apple Silicon LaunchAgent, `om/tls` + 8 workers + `OMEGA-MEMO`)** | **`691.2 KB`** (`707,792 B`) | **`2.31 MiB`** (`2,424,832 B` peak RSS, `0` `<defunct>` children) | Links `/usr/lib/libSystem.B.dylib` only (`0` OpenSSL/libcurl) |
| **`omega-webgate` (Spark AArch64 static ELF)** | **`527.1 KB`** (`539,748 B`) | **`796 kB`** (`VmHWM`/`VmRSS` live `:18772` tunnel QA; stopped cleanly after check) | Bit-exact `selftest`, `www.aienos.com` fetch, & `42/42` Spark QA parity |
| Reference: Chromium / Chrome multi-tab footprint | `~2.2 GB` bundle | `~1,000–10,240 MiB` | Multi-process Blink + V8 + GPU helpers |

- **Guest telemetry bytes written to disk:** `0` bytes (`om://wall-of-shame` records `Guest telemetry records logged: 0`).
- **Wildcard bind safety gate (`check-bind 0.0.0.0`):** Refused fail-closed with exit code `12` on both Apple Silicon (`omega-webgate-mac`) and DGX Spark (`~/omega-webgate/omega-webgate`).

---

## 3. Cross-Platform Bit-Exact Parity (`selftest` on Apple Silicon == DGX Spark)

Both `./gate/bin/omega-webgate-mac selftest` (including the installed `/Applications/Omega Browser.app/Contents/MacOS/omega-webgate-mac selftest`) and `ssh spark '~/omega-webgate/omega-webgate selftest'` exited `0` with identical output:

```text
T1_NATIVE_OK sha256_home=2e336ce3bf1bbb7e29db64b8e22a1f63a5644b654b37111e17b9a291b6d35a5c sha256_harmonia=69a421019bb50f806c6c3d16202c8e92727aa840e900123e2db4c11f53f6aa75
T2_XSS_DISTILL_OK scripts=5 trackers=4 sha256=32bf0b9405a01d416756c1ac7f182f3807ff17eb6e142b1680691df8373f54f3
T3_REDOS_100KB_OK raw_bytes=100000 body_bytes=5
T4_SSRF_REFUSALS_OK blocked=9/9
T5_BAD_FRAMES_OK refused=5/5
T6_MEMO_AND_TAMPER_OK hit=1 resp_tamper_caught=1 slab_tamper_caught=1
SELFTEST PASS checks=6/6
```

Live Spark CLI parity check (`ssh spark '~/omega-webgate/omega-webgate fetch https://www.aienos.com/'`) also produced `status=0 flags=4 scripts_stripped=6 trackers_stripped=0 title_bytes=25 body_bytes=27815 sha256=c5b9ca49cf4024c6c8f8b1eb0be782b29cffb5428e0534ef61f76fd662c43bbb` — matching Apple Silicon `omega-webgate-mac` bit-for-bit, and live Spark `:18772` tunnel QA (`verify_security_qa.py --spark`) passed with `MacBook == Spark parity = EXACT` across all 6 HTML/XSS/ReDoS cases (`VmHWM=796 kB`, `VmRSS=796 kB`).

---

## 4. Live Standalone Pure-OM-2 TLS 1.3 Airlock Verification (`127.0.0.1:18771`)

Recorded in `gate/docs/evidence/security_qa_run.json` against the running MacBook LaunchAgent (`127.0.0.1:18771`), every frame verified by independent Python `hashlib.sha256(title_bytes + body_bytes)`:

| Requested URI | Status | Flags | Scripts Stripped | Trackers Blocked | Distilled Body | Latency | Verified FIPS 180-4 SHA-256 |
|---|---:|---:|---:|---:|---:|---:|---|
| `om://home` | `0` | `0x0001` (`NATIVE_OM`) | `0` | `0` | `937 B` | `3.1 ms` | `2f81fdece1533968972526a2c18ba59b35f855c6e4d2ffddfbd53df81673e82a` |
| `om://harmonia` | `0` | `0x0001` (`NATIVE_OM`) | `0` | `0` | `796 B` | `0.34 ms` | `69a421019bb50f806c6c3d16202c8e92727aa840e900123e2db4c11f53f6aa75` |
| `om://shield` | `0` | `0x0001` (`NATIVE_OM`) | `0` | `0` | `943 B` | `0.32 ms` | `8f8aa6b23ee2b8dc4abd0aa6b7adaceecbc779028b3c37f9fbd07e2eb7706691` |
| `om://spark` | `0` | `0x0001` (`NATIVE_OM`) | `0` | `0` | `723 B` | `0.3 ms` | `d8b7e2d9c37f177fbf36f3d45cf068e6f7bd337cbc803720cc14332b42fa1edc` |
| `om://wall-of-shame` *(post-+31 probes)* | `0` | `0x0001` (`NATIVE_OM`) | `0` | `0` | `3,111 B` | `—` | `9f0a8888219e15b96dafe346fe0dbaa89580422cdf38123acc160428b90c449c` |
| `om://aienos.com` | `0` | `0x0006` (`TLS13 \| CACHE_HIT`) | `6` | `0` | `27,815 B` | `1.36 ms` | `c5b9ca49cf4024c6c8f8b1eb0be782b29cffb5428e0534ef61f76fd662c43bbb` |
| `https://www.aienos.com/` | `0` | `0x0004` (`TLS13_VERIFIED`) | `6` | `0` | `27,815 B` | `156.46 ms` | `c5b9ca49cf4024c6c8f8b1eb0be782b29cffb5428e0534ef61f76fd662c43bbb` |
| `om://interplane.io` *(cached + `REQ_NO_CACHE` bypass)* | `0` | `0x0006` / `0x0004` | `1` | `0` | `25,173 B` | `0.85 ms` / `102.55 ms` | `ff9fe01c8b60639c2654ead0b3eb5a480b12316d1ab17e2602ccbf9b3d5c03ce` |
| `https://interplane.io/` | `0` | `0x0004` (`TLS13_VERIFIED`) | `1` | `0` | `25,173 B` | `105.64 ms` | `ff9fe01c8b60639c2654ead0b3eb5a480b12316d1ab17e2602ccbf9b3d5c03ce` |

- **Concurrent worker isolation & clean reaping:** `om://home` completed in `1.66 ms` while 2 live TLS 1.3 fetches ran in forked child workers; post-burst `ps` showed `0` `<defunct>` children.
- **Full browser integration (`OMEGA_BROWSER_CHECK=1 sh mac/scripts/launch.sh`):** **`OMEGA_BROWSER_CHECK=PASS`** (`phys_footprint_mb=20.8`, `resident_rss_mb=89.4`).

Full adversarial CWE/CVE vectors are recorded in `gate/docs/evidence/SECURITY-QA-RECEIPT.md`, raw JSON output in `gate/docs/evidence/security_qa_run.json`, and checksums in `gate/docs/evidence/SHA256SUMS.txt`.
