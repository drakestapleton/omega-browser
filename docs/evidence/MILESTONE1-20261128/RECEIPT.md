# Omega Browser — Milestone 1 Verification Receipt (2026-11-28)

> **What this unlocks:** Click `/Applications/Omega Browser.app` anywhere — even completely offline from DGX Spark — and browse `om://` or live `https://` pages over 100% pure seeded-Omega TLS 1.3 (`127.0.0.1:18771`) with 8 tabs, non-blocking fetches, Back/Forward history, `Cmd+F` Find-in-Page, typography zoom, smart host/search URL normalization, and mandatory FIPS 180-4 SHA-256 airlock verification.

## 1. Deliverables & Architecture
- **4-Milestone Blueprint:** `docs/ARCHITECTURE-PLAN.md` (2-repo split: `omega-browser` M1–M2 + `omega-video` M3–M4).
- **Standalone macOS TLS 1.3 Airlock (`gate/`):**
  - `gate/om/{pal_darwin,pal_linux,main_serve,state,routes,ssrf,distill,memo,selftest,tls_fetch}.om`, `gate/scripts/{compose_mac_tls.py,build.sh,start-webgate.sh,verify_security_qa.py}`.
  - Pure seeded OM-2 `@ng a64 macho` binary (`gate/bin/omega-webgate-mac`, `691,376 B`, sha256 `f1b922d6200b5cf2fabaa3a4d1e7f509e675a627536a2b179c05f3020d6be9d1`) linking `/usr/lib/libSystem.B.dylib` only, compiling canonical `omega-mv/om/tls/` (RFC 8446 TLS 1.3 + X25519MLKEM768 + FIPS HMAC-SHA-256 Mach-O integrity boundary + `/etc/ssl/cert.pem`) with zero C/GCC/OpenSSL/libcurl.
  - Concurrent non-blocking `poll` + up to 8 forked HTTPS workers on `127.0.0.1:18771` (`0.0.0.0` refused `rc=12`).
  - DGX Spark Linux AArch64 ELF parity built from the exact shared `main_serve.om` source (`spark:~/omega-webgate/omega-webgate`, `535,528 B`, sha256 `5fbcc8628f44de2307b568f5511032fbc4354bf2a04c0c834737917bed6150a4`).
- **Everyday Desktop Browser (`mac/`):**
  - `mac/om/omega_browser.om` -> `bin/omega-browser` (`166,096 B` Mach-O arm64, sha256 `9172406abaeeb3d1016499f6f59589dfac01265dd33ea0a73007c930978a9235`, `/usr/lib/libSystem.B.dylib` only, `10.4–11.2 MB` `phys_footprint`).
  - 5 consolidated `libback` slots (`onAction:`, `textView:clickedOnLink:atIndex:`, `tickFetch:`, `windowWillClose:`, `applicationShouldTerminateAfterLastWindowClosed:`).
  - 8-tab strip (`Cmd+T`, `Cmd+W`, `Cmd+1..8`, `+`/`×`), per-tab Back/Forward (`Cmd+[`, `Cmd+]`), 60 Hz `NSTimer` non-blocking `O_NONBLOCK` TCP fetcher, smart address bar (`om://`, `https://`, `http://` blocked, host-like -> `https://`, search -> `lite.duckduckgo.com/lite/?q=<query>`), `Cmd+F` Find-in-Page bar, `Cmd+=`/`Cmd+-`/`Cmd+0` typography zoom.
- **macOS `.app` Bundle & LaunchAgent:**
  - `mac/scripts/install-app.sh` + `mac/scripts/make_icns.py` package & ad-hoc sign `/Applications/Omega Browser.app` (`AppIcon.icns` `50,893 B`) and install `~/Library/LaunchAgents/dev.aien.omega-webgate.plist` auto-starting standalone `omega-webgate-mac serve 18771`.

## 2. Live Verification Outputs (Apple Silicon macOS 26.6.2 + Spark ELF Parity)
- **`/Applications/Omega Browser.app/Contents/MacOS/omega-webgate-mac selftest` & Spark ELF `selftest`:** Bit-exact `SELFTEST PASS checks=6/6` on both hosts (`T1_NATIVE_OK`, `T2_XSS_DISTILL_OK scripts=5 trackers=4`, `T3_REDOS_100KB_OK`, `T4_SSRF_REFUSALS_OK blocked=9/9`, `T5_BAD_FRAMES_OK refused=5/5`, `T6_MEMO_AND_TAMPER_OK hit=1 resp_tamper_caught=1 slab_tamper_caught=1`).
- **`check-bind 0.0.0.0`:** Refused `rc=12` inside `.app` bundle and on Spark ELF; `127.0.0.1` -> `rc=0`.
- **Spark ELF Live Fetch Parity (`fetch https://www.aienos.com/`):** `status=0 scripts_stripped=6 body_bytes=35436 sha256=3b87c2e6b7c53160e79bdb9af315ef384adc202739f587deababc04481967bf1` (matches MacBook `omega-webgate-mac` bit-for-bit).
- **Adversarial QA Battery (`python3 gate/scripts/verify_security_qa.py` -> `security_qa_run.json`):** `ALL CHECKS PASSED` (`5/5` native routes, `4/4` live TLS 1.3 fetches, `OMEGA-MEMO` `2.1 ms` hit + `REQ_NO_CACHE` `156.03 ms` bypass, `21/21` SSRF/scheme refusals, `11/11` malformed frames with `+31` probes chained in `om://wall-of-shame` & `0` guest telemetry, `5/5` XSS/NUL/ReDoS, 1-bit tamper caught, concurrent `om://home` `2.07 ms` while 2 live TLS fetches ran, peak RSS `2.47 MiB`).
- **Installed `/Applications/Omega Browser.app` & `launch.sh` Live Checks (`OMEGA_BROWSER_CHECK=1`):**
  - `launch.sh` (`bin/omega-browser`): `OMEGA_BROWSER_CHECK=PASS` (`binary_bytes=166096`, `phys_footprint_mb=10.4`, `resident_rss_mb=53.3`, `matches=2`).
  - `.app/Contents/MacOS/launcher`: `OMEGA_BROWSER_CHECK=PASS` (`binary_bytes=166064`, `phys_footprint_mb=11.2`).
  - Offline port check (`OMEGA_WEBGATE_PORT=19999`): fail-closed nonzero exit `rc=11`.

## 3. Scope & Honest Status
- **Verified:** Standalone Apple Silicon macOS TLS 1.3 airlock (`127.0.0.1:18771`), DGX Spark ELF cross-build/`selftest`/`check-bind`/`fetch` parity, AppKit Milestone 1 browser UI, `/Applications/Omega Browser.app`, LaunchAgent auto-start.
- **Not Yet Built (Planned M2–M4):** `OMUI1` interactive widget protocol, Local App Hub `apps.tsv`, `om://studio` / `om://photos`, `omega-video` / `OMVID01`.
- **GPU Silicon:** `NOT_RUN` (CPU/AppKit desktop + TLS 1.3 airlock milestone; zero GPU writes).
