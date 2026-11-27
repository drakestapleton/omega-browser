# Ω Omega Browser (`omega-browser` + `omega-webgate`)

**A 130 KB native Apple Silicon macOS AppKit browser written in 100% pure seeded Omega (OM-2) — zero HTTP inside the browser, zero HTML parser, zero JavaScript VM, zero cookies, and ~10.3 MB private RAM.**

> **Zero-Ask Pledge:** Nothing for sale. No login, no email wall, no telemetry, no analytics, no cookies. Every single line of both the native macOS browser (`mac/om/omega_browser.om`) and the `OMNET1` TLS 1.3 airlock (`gate/om/`) is plain, auditable seeded OM-2 you can compile and verify yourself.

---

## Architecture: Zero HTTP Inside the Browser

Traditional browsers ship tens of millions of lines of C++/JavaScript (`2.2 GB` on disk, multi-GB RAM) directly exposed to untrusted web payloads. `omega-browser` splits the trust boundary cleanly in two pure seeded-OM-2 binaries:

```text
┌──────────────────────────────────────────────────────────┐
│  omega-browser  (mac/om/omega_browser.om)                │
│  Native Apple Silicon arm64 Mach-O · 130 KB · 10.3 MB    │
│  • Native AppKit UI (NSWindow, NSTextView, NSButton)     │
│  • Neo-Hellenic Sovereign Silicon theme (Aegean + Gold)  │
│  • Pure binary OMNET1 client over TCP 127.0.0.1:18770    │
│  • Embedded FIPS 180-4 SHA-256 verifier (fail-closed)    │
│  • ZERO HTTP · ZERO HTML · ZERO JS VM · ZERO Cookies     │
└───────────────────────────┬──────────────────────────────┘
                            │  Binary OMNET1 frames ONLY
                            │  TCP 127.0.0.1:18770
┌───────────────────────────▼──────────────────────────────┐
│  omega-webgate  (gate/om/*.om)                           │
│  Pure Seeded-OM-2 Airlock · 498.5 KB · 1.15 MiB RAM      │
│  • Native om:// routes (ZERO HTTP):                      │
│    om://home · om://harmonia · om://shield ·             │
│    om://wall-of-shame · om://spark                       │
│  • Legacy WWW Airlock via pure-OM-2 RFC 8446 TLS 1.3     │
│  • O(N) zero-alloc ReDoS-impossible HTML distiller       │
│  • Strips <script>, <style>, <iframe>, trackers, on*=    │
│  • Private-IP / loopback / metadata SSRF refusal         │
│  • OMEGA-MEMO fixed-slab content-addressed cache         │
│  • Signs every frame with FIPS 180-4 SHA-256             │
└──────────────────────────────────────────────────────────┘
```

- **Protocol spec:** [gate/docs/OMNET1.md](gate/docs/OMNET1.md) (`OMN1` 8-byte request header, 56-byte SHA-256-signed response header, line-oriented sanitized UTF-8 semantic document).
- **Fail-closed integrity:** Before rendering a single byte of any response, `omega-browser` computes FIPS 180-4 SHA-256 over `frame[56 .. 56 + title_len + body_len)` in pure `.om` and constant-time compares all 32 bytes against `frame[8..40]`. Any 1-bit mismatch refuses rendering and raises an integrity alarm.
- **Native Neo-Hellenic AppKit UI:**
  - Deep Aegean Cobalt (`#07142C`) & Mediterranean Sapphire (`#0B1E3D`) surfaces with Burnished Attic Gold (`#C89B3C` / `#F5B731`) architectural hairlines, 4-strand spectrum entablature bar, and classical serif typography (`Baskerville`, `Palatino`, `Georgia`) paired with monospace SHA-256 receipts.
  - Editable golden-rimmed address bar (Enter or **Go**, **←** 16-page history stack, **Reload** with `REQ_NO_CACHE`, `Cmd+L` / `Cmd+R` / `Cmd+[` / `Cmd+1..6` shortcuts).
  - 7 color-coded 1-click Sovereign bookmark pills: **Ω Home**, **AienOS**, **Interplane**, **Harmonia**, **Shield**, **Wall of Shame**, and **Spark**.
  - Live cryptographic & security pill bar displaying verified **SHA-256** prefix, **Scripts Stripped**, **Trackers Blocked**, **0 JS Engine • 0 Cookies**, and live **Binary Size + Activity Monitor `phys_footprint` RAM** via Mach `task_info`.
  - Clickable `@link` navigation inside `NSTextView` dispatched natively through Objective-C `textView:clickedOnLink:atIndex:` → Omega `libback`.

---

## Measured Footprint vs. Google Chrome

Measured on the same Apple Silicon MacBook (`2026-11-27`) and DGX Spark GB10 host (`HOST-VERIFIED` receipts in [mac/docs/evidence/RECEIPT.md](mac/docs/evidence/RECEIPT.md) and [gate/docs/evidence/RECEIPT.md](gate/docs/evidence/RECEIPT.md)):

| Component | On-Disk Binary Size | Private Physical RAM (`phys_footprint` / `VmRSS`) | Total Resident RSS (incl. macOS shared AppKit cache) | JS Engines / Cookies |
|---|---:|---:|---:|---:|
| **`omega-browser`** (Apple Silicon arm64 Mach-O) | **`130.1 KB`** (`133,264 B`) | **`10.3 MB`** (`10,863,432 B`, full AppKit window + 5 live rendered pages) | `46.7 MB` (`49,070,080 B`) | **`0` / `0`** |
| **`omega-webgate`** (Spark AArch64 static ELF) | **`498.5 KB`** (`510,448 B`) | **`1.15 MiB`** (`1,180 kB` `VmHWM`/`VmRSS`) | `1.15 MiB` | **`0` / `0`** |
| **Combined `omega-browser` + `omega-webgate`** | **`628.6 KB`** | **`~11.5 MB`** | `~47.9 MB` | **`0` / `0`** |
| **Google Chrome** (`/Applications/Google Chrome.app`) | `2.2 GB` (`~2,200,000 KB`) | `~1,000–10,240 MB` (multi-tab Blink + V8 + GPU helpers) | Multi-GB across helpers | Full V8 + third-party cookies |

- On disk, `omega-browser` (`130.1 KB`) is **~16,900× smaller** than `/Applications/Google Chrome.app` (`2.2 GB`).
- In private physical RAM (`TASK_VM_INFO.phys_footprint`, matching `/usr/bin/time -l` `peak memory footprint` byte-for-byte), `omega-browser` uses **`10.3 MB`** while holding a full styled macOS AppKit window and five live SHA-256-verified pages.

---

## Verify It Yourself Today

### 1. Start the `omega-webgate` airlock on `127.0.0.1:18770`

```sh
sh gate/scripts/start-webgate.sh 18770
```

### 2. Run the headless verification suite (`OMEGA_BROWSER_CHECK=1`)

Verifies `dlopen` of `AppKit`/`Foundation`, all 23 `objc_getClass` lookups, offscreen native AppKit window + 14 `libback` Objective-C methods, embedded FIPS 180-4 SHA-256 self-test (`"abc"`), live `OMNET1` fetches (`om://home`, `om://aienos.com`, `om://interplane.io`, `om://wall-of-shame`), 1-bit tamper refusal (`verify_rx_frame=2`), live Objective-C → `libback` link-click callback (`om://shield`), SSRF refusal (`169.254.169.254` → `status=1`), and exact binary size + RAM metrics:

```sh
/usr/bin/time -l env OMEGA_BROWSER_CHECK=1 ./bin/omega-browser
```

### 3. Verify SHA-256 checksums

```sh
(cd mac/docs/evidence && shasum -a 256 -c SHA256SUMS.txt)
(cd gate/docs/evidence && shasum -a 256 -c SHA256SUMS.txt)
```

### 4. Rebuild `omega-browser` from pure `.om` source

Requires SSH access to DGX Spark with the canonical `omega-mv` store (`seed/out/omc` SHA-256 `85b84c6de85083e4d9d2368015c1ddcab3d863aada922be0e63d774dddf23134`):

```sh
sh mac/scripts/build.sh
```

### 5. Launch the native macOS browser live

```sh
sh mac/scripts/launch.sh
# or directly:
./bin/omega-browser
```

---

## What Is NOT Built Yet

We keep the boundary explicit and honest:

- **Not a legacy Web-App / SPA runtime:** `omega-browser` intentionally has **no JavaScript engine, no DOM mutation engine, no WebAssembly, no CSS layout engine, no cookies, and no third-party login/session state**. Sites that require client-side JavaScript to render content will show only their server-rendered semantic text or an empty body.
- **No inline image/video decoder yet:** `OMNET1` v1 carries clean UTF-8 semantic text (`# `, `## `, `> `, `` ` ``, `@link`), not binary image blobs or media streams.
- **macOS `om/tls` syscall gap:** `target a64macos` does not yet expose Linux `socknew`/`waitio`/`random` syscalls required by `om/tls/`, so live upstream TLS 1.3 fetching runs inside pure seeded-OM-2 `omega-webgate` on DGX Spark Linux AArch64 tunneled to loopback `127.0.0.1:18770`, while `omega-browser` runs natively on Apple Silicon macOS using Darwin TCP sockets via `dlsym`.
- **No Apple Developer notarization:** `bin/omega-browser` is ad-hoc signed (`codesign --force --sign -`) with zero Apple signing fees. Build locally or clear quarantine only after verifying `SHA256SUMS.txt`.

---

## Repository Layout

- `mac/om/omega_browser.om` — Pure seeded OM-2 Apple Silicon AppKit browser + embedded SHA-256 + `OMNET1` client
- `mac/scripts/build.sh` — Spark `@ng a64 macho` cross-compile + macOS ad-hoc `codesign` script
- `mac/scripts/launch.sh` — Clean desktop launcher checking `127.0.0.1:18770`
- `mac/docs/evidence/{RECEIPT.md,SHA256SUMS.txt}` — Verified Apple Silicon receipts & checksums
- `bin/omega-browser` — Signed arm64 Mach-O executable (`130.1 KB`)
- `gate/` — Pure seeded OM-2 `omega-webgate` airlock daemon, `OMNET1.md` spec, and security QA receipts
