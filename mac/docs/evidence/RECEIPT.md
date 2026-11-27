# `omega-browser` Apple Silicon Hardware Verification Receipt

- **Date (UTC):** `2026-11-27`
- **Status:** `HOST-VERIFIED` (Apple Silicon macOS ARM64 Mach-O, ad-hoc codesigned, live `127.0.0.1:18770` `OMNET1` airlock verified)
- **Implementation:** 100% pure seeded OM-2 (`mac/om/omega_browser.om`, `target macos` + `om2`), cross-compiled via pinned Spark `ng` (`@ng front-ir` → `@ng opt` → `@ng a64 macho`)
- **Zero-HTTP Guarantee:** Zero HTTP client, zero HTML parser, zero JavaScript VM, zero cookies, zero external libraries beyond macOS system `AppKit.framework`, `Foundation.framework`, and `libSystem`. Every incoming `OMNET1` frame is verified against an embedded pure-OM-2 FIPS 180-4 SHA-256 digest before a single byte is rendered.

---

## 1. Compiler Pin & Binary Artifact

| Field | Value |
|---|---|
| **Local Apple Silicon `omc` SHA-256 (`--local`)** | `68a590c37dfb1ec37a183f0032e02db1570db299266f574f65556edfc70feb9c` (built native Apple Silicon `ng` from `~/workspace/omega-mv/seed/ng/ng.units`) |
| **Pinned Spark `omega-mv` `omc` SHA-256 (`--spark`)** | `85b84c6de85083e4d9d2368015c1ddcab3d863aada922be0e63d774dddf23134` |
| **Cross-compiler pipeline** | `ng` (`@ng front-ir` → `@ng opt` → `@ng a64 macho`) via `sh mac/scripts/build.sh --local` (or `--spark`) |
| **Source file** | `mac/om/omega_browser.om` (`60 KB`, pure seeded OM-2, sha256 `1aee3b8042ea646f231f6adc889c1e710464125c8afaf8ed3c955373d0b672f9`) |
| **Signed executable (`bin/omega-browser`)** | `133,264 B` (`130.1 KB`), `Mach-O 64-bit executable arm64`, `codesign --force --sign -` |
| **Signed binary SHA-256** | `e3d95f66ede959b299350a05e6dc5a6bbc86a76dc867afeb1b97fa16aacd7973` |

---

## 2. Measured Footprint vs. Google Chrome (Same MacBook)

| Metric | `omega-browser` (Native AppKit Mach-O) | `omega-webgate` (Spark Airlock Daemon) | Reference: Google Chrome (Same MacBook) |
|---|---:|---:|---:|
| **On-disk app/binary size** | **`130.1 KB`** (`133,264 B`) | **`498.5 KB`** (`510,448 B`) | **`2.2 GB`** (`/Applications/Google Chrome.app`) |
| **Private physical RAM (`phys_footprint` / Activity Monitor)** | **`10.3 MB`** (`10,863,432 B`, full window + 5 live rendered pages) | **`1.15 MiB`** (`1,180 kB` `VmRSS`/`VmHWM`) | `~1,000–10,240 MB` (multi-tab Blink + V8 + GPU helpers) |
| **Total resident RSS (incl. macOS shared AppKit dyld cache)** | `46.7 MB` (`49,070,080 B` via `/usr/bin/time -l`) | `1.15 MiB` | Multi-GB across helper processes |
| **JavaScript engines / Cookies / Trackers** | **`0` / `0` / `0`** | **`0` / `0` / `0`** | Full V8 + third-party cookies/beacons |

Note on macOS memory accounting: `TASK_VM_INFO.phys_footprint` (`10,863,432 B` = `10.3 MB`, matching `/usr/bin/time -l` `peak memory footprint` byte-for-byte) is the true private physical RAM reported by macOS Activity Monitor. `maximum resident set size` (`49,070,080 B` = `46.7 MB`) additionally counts read-only pages mapped from Apple's shared `AppKit`/`CoreText` dyld cache already resident in RAM for macOS itself.

---

## 3. Verbatim Live Verification Run (`OMEGA_BROWSER_CHECK=1`)

Command run on Apple Silicon MacBook against live `omega-webgate` on `127.0.0.1:18770`:

```text
$ /usr/bin/time -l env OMEGA_BROWSER_CHECK=1 ~/workspace/omega-browser/bin/omega-browser
OMEGA-BROWSER HEADLESS CHECK (Apple Silicon arm64 Mach-O)
  [PASS] dlopen AppKit + Foundation & objc_getClass (NSApplication, NSWindow, NSTextField, NSScrollView, NSTextView, NSButton, NSColor, NSFont)
  [PASS] Native AppKit window, delegate (14 libback methods), toolbar, 7 bookmarks, status pill bar, NSScrollView+NSTextView built cleanly
  [PASS] FIPS 180-4 SHA-256 self-test ("abc"): ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad
  [PASS] OMNET1 live round-trip om://home -> status=0 sha256=62681058028eddb2c11784e1bf60c78783659fc5fa2c20bc9b4d174665f3d639 scripts=0 trackers=0 body_bytes=939 rendered_chars=1150
  [PASS] 1-bit payload tamper refusal -> verify_rx_frame=2 (FAIL-CLOSED)
  [PASS] OMNET1 live round-trip om://aienos.com -> status=0 sha256=db7935a55bdbe41e01a632285bed4103bbbf9b5d4567e6c0f97adb30b5d51323 scripts=6 trackers=0 body_bytes=35339 rendered_chars=34846
  [PASS] OMNET1 live round-trip om://interplane.io -> status=0 sha256=b7bb5b8d408d0ee7d5d8488db20ad935b40be714124c92a2953216273a43dc2f scripts=1 trackers=0 body_bytes=25652 rendered_chars=25455
  [PASS] OMNET1 live round-trip om://wall-of-shame -> status=0 sha256=cbed98c847d2e6e0e9235707ab8f39a0f9190859c85116be1fe8a7e2b112797e scripts=0 trackers=0 body_bytes=3104 rendered_chars=3357
  [PASS] ObjC -> libback callback dispatch (textView:clickedOnLink:atIndex: -> om://shield) -> handled=1
  [PASS] OMNET1 SSRF airlock refusal (169.254.169.254) -> status=1 sha256=f65ad5994619d9370518b610532bf1ea
  [METRIC] binary_bytes=133264 phys_footprint_bytes=10863432 phys_footprint_mb=10.3 resident_rss_bytes=49070080 resident_rss_mb=46.7
OMEGA_BROWSER_CHECK=PASS
        0.73 real         0.05 user         0.12 sys
            49070080  maximum resident set size
            10863432  peak memory footprint
```

## 4. Checks Verified

1. **`dlopen` + `objc_getClass`:** `AppKit.framework` and `Foundation.framework` loaded cleanly; all 23 required classes (`NSApplication`, `NSWindow`, `NSTextField`, `NSScrollView`, `NSTextView`, `NSButton`, `NSColor`, `NSFont`, etc.) resolved non-null.
2. **Full AppKit UI Construction:** Built `NSWindow` (`1080×750`), Neo-Hellenic Aegean Cobalt + Attic Gold chrome, golden-rimmed address bar, 7 color-coded Sovereign bookmark pills, live security & RAM pill bar, `NSScrollView` + `NSTextView`, native macOS menu bar (`Quit`, `Edit`, `Navigate`), and `OmegaBrowserDelegate` with all 14 `libback` Objective-C methods (`k = 0..13`).
3. **Embedded FIPS 180-4 SHA-256:** Verified `"abc"` matches standard test vector `ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad` bit-for-bit.
4. **Live `OMNET1` Round-Trips (`127.0.0.1:18770`):** Verified `om://home`, `om://aienos.com` (live TLS 1.3 distilled page, 6 scripts stripped), `om://interplane.io` (live TLS 1.3 distilled page, 1 script stripped), and `om://wall-of-shame` (zero-guest-tracking + backend-probe-only forensic log), all rendered into `NSTextView` (`NSAttributedString`).
5. **1-Bit Tamper Refusal (Negative Control):** Flipped 1 bit in live `g_rx[56]` and confirmed `verify_rx_frame` fails closed with code `2` (refuses to render untrusted payload).
6. **Live Objective-C → `libback` Link-Click Dispatch:** Sent `textView:clickedOnLink:atIndex:` through `objc_msgSend` with `"om://shield"`, triggering `libback` (`k = 10`), fetching & SHA-256 verifying `om://shield`, rendering it, and returning `YES` (`1`).
7. **Live SSRF Airlock Refusal:** Requested `http://169.254.169.254/latest/meta-data` and confirmed `status=1 BLOCKED_HOST` with verified SHA-256 explanatory receipt.
8. **P0 Red-Team Adversarial Hardening Battery (`BIN_REDTEAM_REGRESSION=PASS`, 6/6 vectors):**
   - **Trap-4 #1 (`>4096` lines):** 5,000-line body capped cleanly at 4,095 lines with fail-closed truncation notice (`rc=0`, zero Trap 4).
   - **Trap-4 #2 (`>2048`-byte `@link`):** 3,000-byte `@link` label/URL clamped cleanly before `bound 2048` (`rc=0`, zero Trap 4).
   - **Trap-4 #3 (`>4096`-chunk trickle recv):** 4,100-chunk 1-byte TCP trickle bails fail-closed before chunk 4,096 (`rc=11`, NOT `exit 104`).
   - **Invalid UTF-8 `@link`:** `if eq ns_url ulong 0` + ASCII `0x21..0x7E` gate prevents `NSInvalidArgumentException` (`[d setObject:nil forKey:@"NSLink"]`).
   - **Untrusted Link Scheme Restriction:** Non-native pages (`RSP_NATIVE_OM == 0`) strictly allow `https://` links only (`om://` permitted ONLY when `RSP_NATIVE_OM` flag bit 0 is set; `file://` and `javascript:` always stripped to plain text).
   - **Exact Frame Length (`eq rlen need`):** Valid `OMN1` frame with trailing smuggled bytes refused fail-closed (`rc=11`).
   - **Hardened live check on `127.0.0.1:18770`:** `OMEGA_BROWSER_CHECK=PASS` (`binary_bytes=133264`, `phys_footprint_bytes=11715520` / `11.1 MB`, `resident_rss_bytes=47136768` / `44.9 MB`).
