# `omega-browser` Apple Silicon Hardware Verification Receipt

- **Date (UTC):** `2026-11-28`
- **Status:** `HOST-VERIFIED` (Apple Silicon macOS ARM64 Mach-O, ad-hoc codesigned, standalone `127.0.0.1:18771` `OMNET1` + `om/tls` airlock verified)
- **Implementation:** 100% pure seeded OM-2 (`mac/om/omega_browser.om`, `target macos` + `om2`), compiled locally via native Apple Silicon `ng` (`@ng front-ir` → `@ng opt` → `@ng a64 macho`; optional `--spark` remote compile supported)
- **Zero-HTTP Guarantee:** Zero HTTP client, zero HTML parser, zero JavaScript VM, zero cookies, zero external libraries beyond macOS system `AppKit.framework`, `Foundation.framework`, and `/usr/lib/libSystem.B.dylib`. Every incoming `OMNET1` frame is verified against an embedded pure-OM-2 FIPS 180-4 SHA-256 digest before rendering.

---

## 1. Compiler Pin & Binary Artifact

| Field | Value |
|---|---|
| **Local Apple Silicon `omc` SHA-256 (default)** | `68a590c37dfb1ec37a183f0032e02db1570db299266f574f65556edfc70feb9c` (bootstraps native `ng` from `~/workspace/omega-mv/seed/ng/ng.units`) |
| **Compiler pipeline** | `ng` (`@ng front-ir` → `@ng opt` → `@ng a64 macho`) via `sh mac/scripts/build.sh` (or `--spark`) |
| **Source file** | `mac/om/omega_browser.om` (`96,537 B`, pure seeded OM-2, sha256 `37b24d5761b11417dba5e7069ba50a78614784d7b5ea86b39466728774fcf871`) |
| **Signed executable (`bin/omega-browser`)** | `182,512 B` (`178.2 KB`), `Mach-O 64-bit executable arm64`, `codesign --force --sign -` |
| **Signed binary SHA-256** | `db6ece93fb77816564daf60cc512fd2948f5f1d5ca88788e08eb416c851ebf99` |
| **Installed `/Applications/Omega Browser.app`** | Packaged via `sh mac/scripts/install-app.sh` (`omega-browser` `-i dev.aien.omega-browser` `182,480 B`, `omega-webgate-mac` `707,792 B`, `AppIcon.icns` `50,893 B`, LaunchAgent `dev.aien.omega-webgate` on `:18771`) |

---

## 2. Measured Footprint vs. Google Chrome (Same MacBook)

| Metric | `omega-browser` (Native AppKit Mach-O) | `omega-webgate-mac` (Standalone Airlock Daemon) | Reference: Google Chrome (Same MacBook) |
|---|---:|---:|---:|
| **On-disk app/binary size** | **`178.2 KB`** (`182,512 B`) | **`691.2 KB`** (`707,792 B`) | **`2.2 GB`** (`/Applications/Google Chrome.app`) |
| **Private physical RAM (`phys_footprint` / `RSS`)** | **`20.8–23.5 MB`** (`21,873,432 B`, 8 tabs + RunLoop + live pages) | **`2.31 MiB`** (`2,424,832 B` peak RSS) | `~1,000–10,240 MB` (multi-tab Blink + V8 + GPU helpers) |
| **Total resident RSS (incl. macOS shared AppKit cache)** | `89.4–89.6 MB` (`93,814,784 B`) | `2.31 MiB` | Multi-GB across helper processes |
| **JavaScript engines / Cookies / Trackers** | **`0` / `0` / `0`** | **`0` / `0` / `0`** | Full V8 + third-party cookies/beacons |

---

## 3. Verbatim Live Verification Run (`OMEGA_BROWSER_CHECK=1`)

Command run on Apple Silicon MacBook against live standalone `omega-webgate-mac` LaunchAgent on `127.0.0.1:18771`:

```text
$ OMEGA_BROWSER_CHECK=1 sh mac/scripts/launch.sh
OMEGA-BROWSER HEADLESS CHECK (Apple Silicon arm64 Mach-O)
  [PASS] dlopen AppKit + Foundation & objc_getClass (NSApplication, NSWindow, NSTextField, NSScrollView, NSTextView, NSButton, NSColor, NSFont, NSTimer)
  [PASS] Native AppKit window, delegate (5 consolidated libback slots), tab strip (8 tabs), Back/Forward, Find bar, Zoom, 7 bookmarks, status pill bar built cleanly
  [PASS] FIPS 180-4 SHA-256 self-test ("abc"): ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad
  [PASS] OMNET1 live round-trip om://home -> status=0 sha256=f7843fe0de66cebc65b03de5469335f67583de732c3738323752276141319007 scripts=0 trackers=0 body_bytes=936 rendered_chars=1105
  [PASS] 1-bit payload tamper refusal -> verify_rx_frame=2 (FAIL-CLOSED)
  [PASS] OMNET1 live round-trip om://aienos.com -> status=0 sha256=c5b9ca49cf4024c6c8f8b1eb0be782b29cffb5428e0534ef61f76fd662c43bbb scripts=6 trackers=0 body_bytes=27815 rendered_chars=27225
  [PASS] OMNET1 live round-trip om://interplane.io -> status=0 sha256=ff9fe01c8b60639c2654ead0b3eb5a480b12316d1ab17e2602ccbf9b3d5c03ce scripts=1 trackers=0 body_bytes=25173 rendered_chars=24819
  [PASS] OMNET1 live round-trip om://wall-of-shame -> status=0 sha256=3fcebd09870dcf2e6d6b9249ef2f1cc43de6762b56068d21d1f6244a0465bf30 scripts=0 trackers=0 body_bytes=1757 rendered_chars=1968
  [PASS] ObjC -> libback callback dispatch (textView:clickedOnLink:atIndex: -> om://shield) -> handled=1
  [PASS] OMNET1 SSRF airlock refusal (169.254.169.254) -> status=1 sha256=f65ad5994619d9370518b610532bf1ea
  [PASS] Milestone 1 UX gates: tabs(open/switch/close), Back/Forward history, smart host+search URL, Zoom, Find-in-Page matches=1
  [METRIC] binary_bytes=182512 phys_footprint_bytes=21873432 phys_footprint_mb=20.8 resident_rss_bytes=93814784 resident_rss_mb=89.4
OMEGA_BROWSER_CHECK=PASS
```

## 4. Checks Verified

1. **`dlopen` + `objc_getClass` + AppKit Window + Live GUI Launch:** Built `NSWindow`, Astral Void zero-chrome + companion intent surfaces, 8-tab strip, Back/Forward, inline Find bar (`idx_fb > idx_sv`, front-most above `NSScrollView`), Zoom controls, 7 bookmarks, live security & RAM pill bar, `NSScrollView` + `NSTextView`, macOS menu bar (`Cmd+F` / `Cmd+G` / `Cmd+Shift+G`), and `OmegaBrowserDelegate` using 5 consolidated `libback` slots (`onAction:`, `textView:clickedOnLink:atIndex:`, `tickFetch:`, `windowWillClose:`, `applicationShouldTerminateAfterLastWindowClosed:`) with demand-only `d0..d3` clobber-safe `0.016s` `NSTimer` firing cleanly (`open -n "/Applications/Omega Browser.app"` -> `kCGWindowIsOnscreen = 1`, `Omega Browser`).
2. **Embedded FIPS 180-4 SHA-256 & 1-bit tamper control:** `"abc"` matches standard test vector; 1-bit flip in `g_rx[56]` returns `verify_rx_frame=2` (fail-closed).
3. **Standalone TLS 1.3 Live Pages (`127.0.0.1:18771`) & Async Fetching:** `om://home`, `om://aienos.com`, `om://interplane.io`, `om://wall-of-shame`, and non-blocking `O_NONBLOCK` (`POLLERR|POLLHUP|POLLNVAL`) demand-only 60 Hz `NSTimer` round-trip.
4. **Milestone 1 Everyday UX Gates:** Tab open/switch/close (`Cmd+T`/`Cmd+W`/`Cmd+1..8`, UTF-8 safe title truncation), per-tab Back/Forward (`Cmd+[`/`Cmd+]`), smart URL normalization (scheme guard + colon-space query detection + host upgrade + `lite.duckduckgo.com/lite/?q=` fallback), typography zoom (`Cmd+=`/`Cmd+-`/`Cmd+0`), and `Cmd+F` Find-in-Page (`matches=1`, re-applied/cleared safely across tab switches and navigations).
5. **Installed `.app` Bundle + Offline Refusal Edge Case:**
   - `/Applications/Omega Browser.app/Contents/MacOS/launcher` (`OMEGA_BROWSER_CHECK=1`) exited `0` (`OMEGA_BROWSER_CHECK=PASS`, `binary_bytes=182480`, `phys_footprint_mb=23.5`, `resident_rss_mb=89.6`).
   - `OMEGA_WEBGATE_PORT=19999 OMEGA_BROWSER_CHECK=1` against unreachable port exited cleanly with code `11` (offline refusal).
