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
| **Source file** | `mac/om/omega_browser.om` (`88,836 B`, pure seeded OM-2, sha256 `d27652c3c0179f54b388138f13c29b0e8d13732dbe3846bc0e01ee60481351a8`) |
| **Signed executable (`bin/omega-browser`)** | `166,096 B` (`162.2 KB`), `Mach-O 64-bit executable arm64`, `codesign --force --sign -` |
| **Signed binary SHA-256** | `9172406abaeeb3d1016499f6f59589dfac01265dd33ea0a73007c930978a9235` |
| **Installed `/Applications/Omega Browser.app`** | Packaged via `sh mac/scripts/install-app.sh` (`omega-browser` `-i dev.aien.omega-browser` `166,064 B`, `omega-webgate-mac` `691,376 B`, `AppIcon.icns` `50,893 B`, LaunchAgent `dev.aien.omega-webgate` on `:18771`) |

---

## 2. Measured Footprint vs. Google Chrome (Same MacBook)

| Metric | `omega-browser` (Native AppKit Mach-O) | `omega-webgate-mac` (Standalone Airlock Daemon) | Reference: Google Chrome (Same MacBook) |
|---|---:|---:|---:|
| **On-disk app/binary size** | **`162.2 KB`** (`166,096 B`) | **`675.2 KB`** (`691,376 B`) | **`2.2 GB`** (`/Applications/Google Chrome.app`) |
| **Private physical RAM (`phys_footprint` / `RSS`)** | **`10.4–11.2 MB`** (`10,994,504 B`, 8 tabs + live pages) | **`2.47 MiB`** (`2,588,672 B` peak RSS) | `~1,000–10,240 MB` (multi-tab Blink + V8 + GPU helpers) |
| **Total resident RSS (incl. macOS shared AppKit cache)** | `53.3 MB` (`55,967,744 B`) | `2.47 MiB` | Multi-GB across helper processes |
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
  [PASS] OMNET1 live round-trip om://home -> status=0 sha256=a74df9f10797b9c4e8c9713c4b77434311c6c552c61bde7153e8a918fceee5b8 scripts=0 trackers=0 body_bytes=939 rendered_chars=1150
  [PASS] 1-bit payload tamper refusal -> verify_rx_frame=2 (FAIL-CLOSED)
  [PASS] OMNET1 live round-trip om://aienos.com -> status=0 sha256=3b87c2e6b7c53160e79bdb9af315ef384adc202739f587deababc04481967bf1 scripts=6 trackers=0 body_bytes=35436 rendered_chars=34945
  [PASS] OMNET1 live round-trip om://interplane.io -> status=0 sha256=ff9fe01c8b60639c2654ead0b3eb5a480b12316d1ab17e2602ccbf9b3d5c03ce scripts=1 trackers=0 body_bytes=25173 rendered_chars=24877
  [PASS] OMNET1 live round-trip om://wall-of-shame -> status=0 sha256=841322e6ee4c0922d7083bb486f1a12c750fc00bc109acdc658ef589a8abef3f scripts=0 trackers=0 body_bytes=3111 rendered_chars=3364
  [PASS] ObjC -> libback callback dispatch (textView:clickedOnLink:atIndex: -> om://shield) -> handled=1
  [PASS] OMNET1 SSRF airlock refusal (169.254.169.254) -> status=1 sha256=f65ad5994619d9370518b610532bf1ea
  [PASS] Milestone 1 UX gates: tabs(open/switch/close), Back/Forward history, smart host+search URL, Zoom, Find-in-Page matches=2
  [METRIC] binary_bytes=166096 phys_footprint_bytes=10994504 phys_footprint_mb=10.4 resident_rss_bytes=55967744 resident_rss_mb=53.3
OMEGA_BROWSER_CHECK=PASS
```

## 4. Checks Verified

1. **`dlopen` + `objc_getClass` + AppKit Window:** Built `NSWindow`, Neo-Hellenic Aegean Cobalt + Attic Gold chrome, 8-tab strip, Back/Forward, inline Find bar, Zoom controls, 7 bookmarks, live security & RAM pill bar, `NSScrollView` + `NSTextView`, macOS menu bar, and `OmegaBrowserDelegate` using 5 consolidated `libback` slots (`onAction:`, `textView:clickedOnLink:atIndex:`, `tickFetch:`, `windowWillClose:`, `applicationShouldTerminateAfterLastWindowClosed:`).
2. **Embedded FIPS 180-4 SHA-256 & 1-bit tamper control:** `"abc"` matches standard test vector; 1-bit flip in `g_rx[56]` returns `verify_rx_frame=2` (fail-closed).
3. **Standalone TLS 1.3 Live Pages (`127.0.0.1:18771`) & Async Fetching:** `om://home`, `om://aienos.com`, `om://interplane.io`, `om://wall-of-shame`, and non-blocking `O_NONBLOCK` 60 Hz `NSTimer` round-trip.
4. **Milestone 1 Everyday UX Gates:** Tab open/switch/close (`Cmd+T`/`Cmd+W`/`Cmd+1..8`), per-tab Back/Forward (`Cmd+[`/`Cmd+]`), smart URL normalization (scheme guard + host upgrade + `lite.duckduckgo.com/lite/?q=` query fallback), typography zoom (`Cmd+=`/`Cmd+-`/`Cmd+0`), and `Cmd+F` Find-in-Page (`matches=2`).
5. **Installed `.app` Bundle + Offline Refusal Edge Case:**
   - `/Applications/Omega Browser.app/Contents/MacOS/launcher` (`OMEGA_BROWSER_CHECK=1`) exited `0` (`OMEGA_BROWSER_CHECK=PASS`, `binary_bytes=166064`, `phys_footprint_mb=11.2`).
   - `OMEGA_WEBGATE_PORT=19999 OMEGA_BROWSER_CHECK=1` against unreachable port exited cleanly with code `11` (offline refusal).
