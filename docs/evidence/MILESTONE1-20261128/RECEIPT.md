# Omega Browser — Milestone 1 Verification Receipt (2026-11-28)

> **What this unlocks:** Click `/Applications/Omega Browser.app` anywhere — even completely offline from DGX Spark — and browse `om://` or live `https://` pages over 100% pure seeded-Omega TLS 1.3 (`127.0.0.1:18771`) with 8 tabs, non-blocking fetches, Back/Forward history, `Cmd+F` Find-in-Page, typography zoom, smart host/search URL normalization, and mandatory FIPS 180-4 SHA-256 airlock verification.

## 1. Deliverables & Architecture
- **4-Milestone Blueprint:** `docs/ARCHITECTURE-PLAN.md` (2-repo split: `omega-browser` M1–M2 + `omega-video` M3–M4).
- **Standalone macOS TLS 1.3 Airlock (`gate/`):**
  - `gate/om/pal_darwin.om`, `gate/om/pal_linux.om`, `gate/om/main_serve.om`, `gate/om/state.om`, `gate/om/routes.om`, `gate/scripts/compose_mac_tls.py`, `gate/scripts/build.sh`, `gate/scripts/start-webgate.sh`.
  - Pure seeded OM-2 `@ng a64 macho` binary linking `/usr/lib/libSystem.B.dylib` only (`691,376 B`), compiling canonical `omega-mv/om/tls/` (RFC 8446 TLS 1.3 + X25519MLKEM768 + FIPS HMAC-SHA-256 Mach-O integrity boundary + `/etc/ssl/cert.pem`) with zero C/GCC/OpenSSL/libcurl.
  - Concurrent non-blocking `poll` + forked TLS workers on `127.0.0.1:18771` (`0.0.0.0` refused `rc=12`).
- **Everyday Desktop Browser (`mac/`):**
  - `mac/om/omega_browser.om` (`166,064 B` Mach-O arm64, `/usr/lib/libSystem.B.dylib` only, `11.4 MB` `phys_footprint`).
  - 5 consolidated `libback` slots (`onAction:`, `textView:clickedOnLink:atIndex:`, `tickFetch:`, `windowWillClose:`, `applicationShouldTerminateAfterLastWindowClosed:`).
  - 8-tab strip (`Cmd+T`, `Cmd+W`, `Cmd+1..8`, `+`/`×`), per-tab Back/Forward (`Cmd+[`, `Cmd+]`), 60 Hz `NSTimer` non-blocking `O_NONBLOCK` TCP fetcher, smart address bar (`om://`, `https://`, `http://`, host-like -> `https://`, search -> `lite.duckduckgo.com/lite/?q=<query>`), `Cmd+F` Find-in-Page bar, `Cmd+=`/`Cmd+-`/`Cmd+0` typography zoom.
- **macOS `.app` Bundle & LaunchAgent:**
  - `mac/scripts/install-app.sh` packages & ad-hoc signs `/Applications/Omega Browser.app` and installs `~/Library/LaunchAgents/dev.aien.omega-webgate.plist` auto-starting standalone `omega-webgate-mac serve 18771`.

## 2. Live Verification Outputs (Apple Silicon M2 macOS 26.6.2, Zero Spark)
- **`omega-webgate-mac selftest`:** `SELFTEST PASS checks=6/6` (`T1_NATIVE_OK`, `T2_XSS_DISTILL_OK scripts=5 trackers=4`, `T3_REDOS_100KB_OK`, `T4_SSRF_REFUSALS_OK blocked=9/9`, `T5_BAD_FRAMES_OK refused=5/5`, `T6_MEMO_AND_TAMPER_OK hit=1 resp_tamper_caught=1 slab_tamper_caught=1`).
- **`omega-webgate-mac check-bind`:** `127.0.0.1` -> `rc=0`; `0.0.0.0` -> `rc=12` (REFUSED).
- **Installed `/Applications/Omega Browser.app` Live Headless Check (`OMEGA_BROWSER_CHECK=1` against LaunchAgent `127.0.0.1:18771`):**
  - `FIPS 180-4 SHA-256 ("abc")`: `ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad` PASS
  - `om://home`: `status=0`, `sha256=f7843fe0...`, `rendered_chars=1147` PASS
  - `1-bit payload tamper`: `verify_rx_frame=2` (FAIL-CLOSED) PASS
  - `om://aienos.com` (live TLS 1.3): `status=0`, `scripts=6`, `body_bytes=35436`, `rendered_chars=34926` PASS
  - `om://interplane.io` (live TLS 1.3): `status=0`, `scripts=1`, `body_bytes=26451`, `rendered_chars=26216` PASS
  - `om://wall-of-shame`: `status=0`, `rendered_chars=2010` PASS
  - Clickable link callback (`om://shield`): `handled=1` PASS
  - SSRF refusal (IMDS `169.254.169.254/latest/meta-data`): `status=1` (BLOCKED_HOST) PASS
  - Milestone 1 UX gates: `tabs(open/switch/close), Back/Forward history, smart host+search URL, Zoom, Find-in-Page matches=2` PASS
  - `OMEGA_BROWSER_CHECK=PASS` (`binary_bytes=166064`, `phys_footprint_mb=11.4`, `resident_rss_mb=54.2`).
- **5-Way Concurrent Live OMNET1 + TLS 1.3 Verification (`127.0.0.1:18771`):**
  - `om://home` (`status=0`, `937 B`), `https://interplane.io` (`status=0`, `26451 B`, `scripts=1`), `https://www.aienos.com` (`status=0`, `35436 B`, `scripts=6`), DuckDuckGo Lite search (`lite.duckduckgo.com/lite/?q=omega`, `status=0`, `4380 B`), IMDS SSRF probe (`169.254.169.254/latest/meta-data`, `status=1` BLOCKED_HOST) — all 5 SHA-256 verified concurrently.

## 3. Scope & Honest Status
- **Verified:** Standalone Apple Silicon macOS TLS 1.3 airlock (`127.0.0.1:18771`), AppKit Milestone 1 browser UI, `/Applications/Omega Browser.app`, LaunchAgent auto-start.
- **Not Yet Built (Planned M2–M4):** `OMUI1` interactive widget protocol, Local App Hub `apps.tsv`, `om://studio` / `om://photos`, `omega-video` / `OMVID01`.
- **GPU Silicon:** `NOT_RUN` (CPU/AppKit desktop + TLS 1.3 airlock milestone; zero GPU writes).
