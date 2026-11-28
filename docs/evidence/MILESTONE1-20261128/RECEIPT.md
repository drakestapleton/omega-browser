# Omega Browser — Milestone 1 Verification Receipt (2026-11-28)

> **What this unlocks:** Click `/Applications/Omega Browser.app` anywhere — even completely offline from DGX Spark — and browse `om://` or live `https://` pages over 100% pure seeded-Omega TLS 1.3 (`127.0.0.1:18771`) with 8 tabs, non-blocking fetches, Back/Forward history, `Cmd+F` Find-in-Page, typography zoom, smart host/search URL normalization, and mandatory FIPS 180-4 SHA-256 airlock verification.

## 1. Deliverables & Architecture
- **4-Milestone Blueprint:** `docs/ARCHITECTURE-PLAN.md` (2-repo split: `omega-browser` M1–M2 + `omega-video` M3–M4).
- **Standalone macOS TLS 1.3 Airlock (`gate/`):**
  - `gate/om/{pal_darwin,pal_linux,main_serve,state,routes,ssrf,distill,memo,selftest,tls_fetch}.om`, `gate/scripts/{compose_mac_tls.py,build.sh,start-webgate.sh,verify_security_qa.py}`.
  - Pure seeded OM-2 `@ng a64 macho` binary (`gate/bin/omega-webgate-mac`, `707,792 B`, sha256 `e7b4d837708693b0df85274321cdd9f2e3f160a8974994ed2959e899c40e99f0`) linking `/usr/lib/libSystem.B.dylib` only, compiling canonical `omega-mv/om/tls/` (RFC 8446 TLS 1.3 + X25519MLKEM768 + FIPS HMAC-SHA-256 Mach-O integrity boundary + `/etc/ssl/cert.pem`) with zero C/GCC/OpenSSL/libcurl.
  - Concurrent non-blocking `poll` + up to 8 forked HTTPS workers on `127.0.0.1:18771` (`0.0.0.0` refused `rc=12`), zombie child reaper (`pal_waitpid_wnohang` / `wm_sweep_zombies`, `0` `<defunct>` processes post-burst), DDG Lite `/l/?uddg=` `https://` unwrapper, and UTF-8 character-boundary safe truncation (`512 B` title / `65,536 B` body).
  - DGX Spark Linux AArch64 ELF parity built from the exact shared `main_serve.om` source (`spark:~/omega-webgate/omega-webgate`, `539,748 B`, sha256 `b4266eff86b9620353913ecfe8792dcf2792be374c091822a07dee6f2f58d8d8`, including Spark `AF_INET` loopback serve fix + `MSG_NOSIGNAL` send guard).
- **Everyday Desktop Browser (`mac/`):**
  - `mac/om/omega_browser.om` (`96,537 B`, sha256 `37b24d5761b11417dba5e7069ba50a78614784d7b5ea86b39466728774fcf871`) -> `bin/omega-browser` (`182,512 B` Mach-O arm64, sha256 `db6ece93fb77816564daf60cc512fd2948f5f1d5ca88788e08eb416c851ebf99`, `/usr/lib/libSystem.B.dylib` only, `20.8–23.5 MB` `phys_footprint`).
  - 5 consolidated `libback` slots (`onAction:`, `textView:clickedOnLink:atIndex:`, `tickFetch:`, `windowWillClose:`, `applicationShouldTerminateAfterLastWindowClosed:`) with demand-only `d0..d3` clobber-safe `NSTimer` (`0.016s`, active only during fetches) verified in live GUI launch (`kCGWindowIsOnscreen = 1`, `Omega Browser`) and headless `NSRunLoop`.
  - 8-tab strip (`Cmd+T`, `Cmd+W`, `Cmd+1..8`, `+`/`×`, UTF-8 safe title slicing), per-tab Back/Forward (`Cmd+[`, `Cmd+]`), 60 Hz demand-only `NSTimer` non-blocking `O_NONBLOCK` TCP fetcher (`POLLERR|POLLHUP|POLLNVAL`), smart address bar (`om://`, `https://`, `http://` blocked, host-like -> `https://`, query/colon-space text -> `lite.duckduckgo.com/lite/?q=<query>`), front-most `Cmd+F` / `Cmd+G` / `Cmd+Shift+G` Find-in-Page bar above `NSScrollView` (`showFindIndicatorForRange:`), `Cmd+=`/`Cmd+-`/`Cmd+0` typography zoom, zero-chrome zen + companion UI surfaces.
- **macOS `.app` Bundle & LaunchAgent:**
  - `mac/scripts/install-app.sh` + `mac/scripts/make_icns.py` package & ad-hoc sign `/Applications/Omega Browser.app` (`omega-browser` `182,480 B`, `omega-webgate-mac` `707,792 B`, `AppIcon.icns` `50,893 B`) and install `~/Library/LaunchAgents/dev.aien.omega-webgate.plist` auto-starting standalone `omega-webgate-mac serve 18771`.

## 2. Live Verification Outputs (Apple Silicon macOS 26.6.2 + Spark ELF Parity)
- **`/Applications/Omega Browser.app/Contents/MacOS/omega-webgate-mac selftest` & Spark ELF `selftest`:** Bit-exact `SELFTEST PASS checks=6/6` on both hosts (`T1_NATIVE_OK`, `T2_XSS_DISTILL_OK scripts=5 trackers=4`, `T3_REDOS_100KB_OK`, `T4_SSRF_REFUSALS_OK blocked=9/9`, `T5_BAD_FRAMES_OK refused=5/5`, `T6_MEMO_AND_TAMPER_OK hit=1 resp_tamper_caught=1 slab_tamper_caught=1`).
- **`check-bind 0.0.0.0`:** Refused `rc=12` inside `.app` bundle and on Spark ELF; `127.0.0.1` -> `rc=0`.
- **Spark ELF Live Fetch & `:18772` Server Parity:** `fetch https://www.aienos.com/` emitted `status=0 scripts_stripped=6 body_bytes=27815 sha256=c5b9ca49cf4024c6c8f8b1eb0be782b29cffb5428e0534ef61f76fd662c43bbb` (matches MacBook `omega-webgate-mac` bit-for-bit); `--spark 18772` live daemon QA passed `42/42` (`MacBook == Spark parity = EXACT`, `VmHWM=796 kB`, `VmRSS=796 kB`).
- **Adversarial QA Battery (`python3 gate/scripts/verify_security_qa.py` -> `security_qa_run.json`):** `ALL CHECKS PASSED` (`5/5` native routes, `4/4` live TLS 1.3 fetches, `OMEGA-MEMO` `0.81 ms` hit + `REQ_NO_CACHE` `102.55 ms` bypass, `21/21` SSRF/scheme refusals, `11/11` malformed frames with `+31` probes chained in `om://wall-of-shame` (`2->33`) & `0` guest telemetry, `6/6` XSS/NUL/ReDoS/DDG-protocol-rel, 1-bit tamper caught, concurrent `om://home` `1.66 ms` while 2 live TLS fetches ran, peak RSS `2.31 MiB`, `0` `<defunct>` children).
- **Installed `/Applications/Omega Browser.app` & `launch.sh` Live Checks (`OMEGA_BROWSER_CHECK=1`):**
  - `launch.sh` (`bin/omega-browser`): `OMEGA_BROWSER_CHECK=PASS` (`binary_bytes=182512`, `phys_footprint_mb=20.8`, `resident_rss_mb=89.4`, `matches=1`).
  - `.app/Contents/MacOS/launcher`: `OMEGA_BROWSER_CHECK=PASS` (`binary_bytes=182480`, `phys_footprint_mb=23.5`, `resident_rss_mb=89.6`).
  - Live GUI launch (`open -n "/Applications/Omega Browser.app"`): stayed running cleanly with onscreen CoreGraphics window (`kCGWindowIsOnscreen = 1`, `Omega Browser`).
  - Offline port check (`OMEGA_WEBGATE_PORT=19999`): fail-closed nonzero exit `rc=11`.

## 3. Scope & Honest Status
- **Verified:** Standalone Apple Silicon macOS TLS 1.3 airlock (`127.0.0.1:18771`), DGX Spark ELF cross-build/`selftest`/`check-bind`/`fetch` parity, AppKit Milestone 1 browser UI, `/Applications/Omega Browser.app`, LaunchAgent auto-start.
- **Not Yet Built (Planned M2–M4):** `OMUI1` interactive widget protocol, Local App Hub `apps.tsv`, `om://studio` / `om://photos`, `omega-video` / `OMVID01`.
- **GPU Silicon:** `NOT_RUN` (CPU/AppKit desktop + TLS 1.3 airlock milestone; zero GPU writes).
