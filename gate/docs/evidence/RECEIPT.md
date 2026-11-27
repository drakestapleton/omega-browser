# `omega-webgate` Hardware & Protocol Verification Receipt

- **Date (UTC):** `2026-11-27`
- **Status:** `HOST-VERIFIED` (Apple Silicon macOS ARM64 Mach-O + DGX Spark Linux AArch64 ELF)
- **Implementation:** 100% pure seeded OM-2 (`gate/om/{state,ssrf,distill,memo,routes,selftest,tls_fetch,main_spark,main_mac}.om`) + pure seeded-OM-2 `om/tls/` (RFC 8446 TLS 1.3, X25519MLKEM768 / X25519, ChaCha20-Poly1305 / AES-128-GCM, strict X.509 v3 verification, FIPS 180-4 SHA-256, HMAC-SHA-256 binary integrity self-test)
- **Protocol Specification:** `gate/docs/OMNET1.md` (`OMN1` binary frames over TCP loopback `127.0.0.1:18770`; wildcard `0.0.0.0` bind refused)

---

## 1. Compilers & Compiled Artifacts

| Target | Compiler | Compiler SHA-256 | Output Artifact | Binary Size | Artifact SHA-256 |
|---|---|---|---|---:|---|
| **Apple Silicon macOS (ARM64 Mach-O)** | `~/.local/bin/omc` (`target a64macos` + `om2`) | `68a590c37dfb1ec37a183f0032e02db1570db299266f574f65556edfc70feb9c` | `gate/bin/omega-webgate-mac` (ad-hoc codesigned, P0-hardened) | `149,648 B` (`146.1 KB`) | `b22b42af4727061c00efb516ab3e419e22f2be79043c1f9b3b4e61d1d49e91a8` |
| **DGX Spark Linux (AArch64 Static ELF)** | `git -C ~/git/omega-mv.git show main:seed/out/omc` (`om2` + `om/tls/build.sh`) | `85b84c6de85083e4d9d2368015c1ddcab3d863aada922be0e63d774dddf23134` | `spark:~/omega-webgate/omega-webgate` (P0-hardened live daemon) | `515,312 B` (`503.2 KB`) | `cfa35a0c6d4c7102e373c0657705a11a5ae799b051e94e7140a2c77945cae818` |

> **Platform Syscall Observation:** Empirically tested `target a64macos` with `socknew 2 1 0` on `~/.local/bin/omc`: refused cleanly with `omc: line 4: error 25` (exit `25`), because `target a64macos` exposes file/stdio/clock/argv/env Darwin syscalls only (no Linux `socknew`/`waitio`/`random` needed by `om/tls/`). Accordingly, `omega-webgate` runs its pure seeded-OM-2 `om/tls/` TLS 1.3 daemon natively on DGX Spark `127.0.0.1:18770` and exposes `127.0.0.1:18770` cleanly on MacBook via `gate/scripts/start-webgate.sh` (loopback SSH tunnel), while `gate/bin/omega-webgate-mac` runs the exact shared OM-2 core natively on Apple Silicon for bit-exact cross-platform parity.

---

## 2. Footprint & Memory Measurements vs Chrome

| Process | Binary Size | Peak Resident Memory (`RSS` / `VmHWM`) | Ratio vs Chrome (`~10 GB`) |
|---|---:|---:|---:|
| **`omega-webgate` (Spark live daemon, P0-hardened TLS 1.3 + 16-slot OMEGA-MEMO + Wall-of-Shame chain)** | **`503.2 KB`** | **`1.16 MiB` (`1,188 kB` `VmHWM`/`VmRSS`, `10,040 kB` `VmSize`)** | **`~8,826×` smaller RAM** |
| **`omega-webgate-mac` (Apple Silicon native Mach-O, P0-hardened)** | **`146.1 KB`** | **`1.47 MiB` (`1,540,096 B` via `/usr/bin/time -l`)** | **`~6,970×` smaller RAM** |
| Reference: Chromium / Chrome multi-tab footprint | `~500 MB` | `~10,240 MiB` (`10 GB`) | `1×` |

- **Guest telemetry bytes written to disk across 40+ live requests:** `0` bytes (`/tmp/omega-webgate.log` remained `87` bytes — the single startup `LISTEN` banner only).
- **Wildcard bind safety gate (`omega-webgate check-bind 0.0.0.0`):** Refused with exit code `12` (`REFUSED wildcard bind 0.0.0.0 (loopback 127.0.0.1 only)`).

---

## 3. Cross-Platform Bit-Exact Parity (`selftest` on Apple Silicon == DGX Spark)

Both `gate/bin/omega-webgate-mac selftest` and `ssh spark '~/omega-webgate/omega-webgate selftest'` produced byte-identical output and exit code `0`:

```text
T1_NATIVE_OK sha256_home=2e336ce3bf1bbb7e29db64b8e22a1f63a5644b654b37111e17b9a291b6d35a5c sha256_harmonia=69a421019bb50f806c6c3d16202c8e92727aa840e900123e2db4c11f53f6aa75
T2_XSS_DISTILL_OK scripts=5 trackers=4 sha256=32bf0b9405a01d416756c1ac7f182f3807ff17eb6e142b1680691df8373f54f3
T3_REDOS_100KB_OK raw_bytes=100000 body_bytes=5
T4_SSRF_REFUSALS_OK blocked=9/9
T5_BAD_FRAMES_OK refused=5/5
T6_MEMO_AND_TAMPER_OK hit=1 resp_tamper_caught=1 slab_tamper_caught=1
SELFTEST PASS checks=6/6
```

---

## 4. Live Pure-OM-2 TLS 1.3 Airlock Verification (`127.0.0.1:18770`)

Every frame below was fetched over live TCP `127.0.0.1:18770` and independently verified by Python `hashlib.sha256(title_bytes + body_bytes)` (`sha_ok=True`, `0` `<script` or `javascript:` surviving):

| Requested URI | Status | Flags | Title | Scripts Stripped | Trackers Blocked | Distilled Body | Latency | Verified FIPS 180-4 SHA-256 |
|---|---:|---:|---|---:|---:|---:|---:|---|
| `om://home` | `0` | `0x0001` (`NATIVE_OM`) | `Seeded Omega Network - Sovereign Start` | `0` | `0` | `936 B` | `30.39 ms` | `f7843fe0de66cebc65b03de5469335f67583de732c3738323752276141319007` |
| `om://harmonia` | `0` | `0x0001` (`NATIVE_OM`) | `Harmonia-DSL / Phi-Pi-E Bridge (Pure Seeded OM-2)` | `0` | `0` | `796 B` | `12.43 ms` | `69a421019bb50f806c6c3d16202c8e92727aa840e900123e2db4c11f53f6aa75` |
| `om://shield` | `0` | `0x0001` (`NATIVE_OM`) | `Omega Airlock Shield - Live Security Telemetry` | `0` | `0` | `941 B` | `12.37 ms` | `c625088031906f3033cf1d5a51507287543b079ac76764b66325fd2245fd675c` |
| `om://spark` | `0` | `0x0001` (`NATIVE_OM`) | `DGX Spark Airlock Node (om://spark)` | `0` | `0` | `723 B` | `12.13 ms` | `e6664fc3733fe8408eea19cb563637e0de7883cd87811573e5e9d32c0737d6b8` |
| `om://wall-of-shame` *(clean baseline)* | `0` | `0x0001` (`NATIVE_OM`) | `Wall of Shame - Public Defense Challenge & Zero-Tracking Proof` | `0` | `0` | `1,757 B` | `12.05 ms` | `3fcebd09870dcf2e6d6b9249ef2f1cc43de6762b56068d21d1f6244a0465bf30` |
| `om://wall-of-shame` *(post-31-probes)* | `0` | `0x0001` (`NATIVE_OM`) | `Wall of Shame - Public Defense Challenge & Zero-Tracking Proof` | `0` | `0` | `3,079 B` | `—` | `0d3bf906941aabc5fda9ccd51c128da00efa264e9ed9571ad20df7f971532a1f` |
| `om://aienos.com` | `0` | `0x0004` (`TLS13_VERIFIED`) | `Sovereign Intelligence™` | `6` | `0` | `35,045 B` | `899.23 ms` | `53285ea0c7721e659d9af3417d36ca4436bf1c4fa4871024497c4c3ddf378070` |
| `https://www.aienos.com/` | `0` | `0x0004` (`TLS13_VERIFIED`) | `Sovereign Intelligence™` | `6` | `0` | `35,045 B` | `29.23 ms` | `53285ea0c7721e659d9af3417d36ca4436bf1c4fa4871024497c4c3ddf378070` |
| `om://aienos.com` *(2nd req)* | `0` | `0x0006` (`TLS13 \| CACHE_HIT`) | `Sovereign Intelligence™` | `6` | `0` | `35,045 B` | **`11.88 ms`** | `53285ea0c7721e659d9af3417d36ca4436bf1c4fa4871024497c4c3ddf378070` |
| `om://interplane.io` | `0` | `0x0004` (`TLS13_VERIFIED`) | `Interplane: run AI models on your own hardware, straight to the metal` | `1` | `0` | `25,652 B` | `53.78 ms` | `b7bb5b8d408d0ee7d5d8488db20ad935b40be714124c92a2953216273a43dc2f` |
| `https://interplane.io/` | `0` | `0x0004` (`TLS13_VERIFIED`) | `Interplane: run AI models on your own hardware, straight to the metal` | `1` | `0` | `25,652 B` | `27.44 ms` | `b7bb5b8d408d0ee7d5d8488db20ad935b40be714124c92a2953216273a43dc2f` |
| `om://interplane.io` *(REQ_NO_CACHE)* | `0` | `0x0004` (`TLS13_VERIFIED`) | `Interplane: run AI models on your own hardware, straight to the metal` | `1` | `0` | `25,652 B` | `29.74 ms` | `b7bb5b8d408d0ee7d5d8488db20ad935b40be714124c92a2953216273a43dc2f` |

### End-to-End Native Browser Integration (`OMEGA_BROWSER_CHECK=1`)
`OMEGA_BROWSER_CHECK=1 ~/workspace/omega-browser/bin/omega-browser` against the live P0-hardened Spark `omega-webgate` (`127.0.0.1:18770`): **`OMEGA_BROWSER_CHECK=PASS`** (`om://home`, `om://aienos.com` `35,045 B`, `om://interplane.io` `25,652 B`, `om://wall-of-shame` `3,063 B`, 1-bit tamper `FAIL-CLOSED`, ObjC `libback` click `om://shield`, SSRF `169.254.169.254` `status=1`, browser `phys_footprint=10.2 MB`).

Full adversarial CWE/CVE verification vectors are documented in `gate/docs/evidence/SECURITY-QA-RECEIPT.md`, raw JSON output in `gate/docs/evidence/security_qa_run.json`, and checksums in `gate/docs/evidence/SHA256SUMS.txt`.
