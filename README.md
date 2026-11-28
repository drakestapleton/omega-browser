# Ω Omega Browser (`omega-browser` + `omega-webgate`)

> **What this unlocks:** Click **`/Applications/Omega Browser.app`** on your MacBook anywhere — even completely offline from DGX Spark — to browse native `om://` routes and live `https://` sites with tabs, non-blocking loading, Back/Forward history, `Cmd+F` Find-in-Page, typography zoom, smart search fallback, zero JavaScript, zero cookies, and FIPS 180-4 SHA-256 verification on every page.

Think of traditional browsers like letting every stranger on the street walk into your living room carrying live tools (`2.2 GB` on disk, multi-GB RAM, millions of lines of C++/JS). **Omega Browser** puts a hardened steel airlock at the door: the native macOS window (`omega-browser`, `162 KB`) has **no HTTP stack, no HTML parser, no JS VM, and no cookies**, while a standalone local `omega-webgate-mac` daemon (`127.0.0.1:18771`) handles pure-Omega RFC 8446 TLS 1.3 (`om/tls`), strips active scripts/trackers in `O(N)` memory-bounded code, refuses private-network/SSRF targets fail-closed, and signs every frame with SHA-256 before a single character renders.

> **Zero-Ask Pledge:** Nothing for sale. No login, no email wall, no telemetry, no analytics, no cookies, and zero Apple signing fees. Every line of both the native macOS browser (`mac/om/omega_browser.om`) and the `OMNET1` TLS 1.3 airlock (`gate/om/`) is 100% pure seeded Omega (OM-2) you can inspect, compile, and verify yourself.

---

## Architecture: Zero HTTP Inside the Browser

```text
┌────────────────────────────────────────────────────────────────────┐
│  Omega Browser.app  (mac/om/omega_browser.om)                      │
│  Native Apple Silicon arm64 Mach-O · 162.2 KB · ~10.4 MB phys RAM  │
│  • Native AppKit UI (8 tabs, Back/Fwd, Cmd+F Find, Zoom, Bookmarks)│
│  • 60 Hz non-blocking O_NONBLOCK OMNET1 client over 127.0.0.1:18771│
│  • Embedded FIPS 180-4 SHA-256 verifier (fail-closed)              │
│  • ZERO HTTP · ZERO HTML · ZERO JS VM · ZERO Cookies               │
└─────────────────────────────────┬──────────────────────────────────┘
                                  │  Binary OMNET1 frames ONLY
                                  │  TCP 127.0.0.1:18771 (loopback)
┌─────────────────────────────────▼──────────────────────────────────┐
│  omega-webgate-mac  (gate/om/*.om + ~/workspace/omega-mv/om/tls/)  │
│  Standalone Apple Silicon Mach-O · 691.2 KB · ~2.31 MiB peak RSS   │
│  (Optional Spark Linux AArch64 ELF parity · 527.1 KB)              │
│  • Concurrent poll + up to 8 forked HTTPS workers (zero UI freeze) │
│  • Native om:// routes (ZERO HTTP):                                │
│    om://home · om://harmonia · om://shield ·                       │
│    om://wall-of-shame · om://spark                                 │
│  • Legacy WWW Airlock via pure-OM-2 RFC 8446 TLS 1.3 (X25519MLKEM) │
│  • FIPS HMAC-SHA-256 Mach-O integrity boundary + /etc/ssl/cert.pem │
│  • O(N) zero-alloc ReDoS-impossible HTML distiller + XSS/tracker   │
│  • Private-IP / loopback / IMDS SSRF refusal (0.0.0.0 bind refused)│
│  • OMEGA-MEMO content-addressed slab cache + SHA-256 attestation   │
└────────────────────────────────────────────────────────────────────┘
```

- **Protocol spec:** [gate/docs/OMNET1.md](gate/docs/OMNET1.md) (`OMN1` 8-byte request header, 56-byte SHA-256-signed response header, line-oriented sanitized UTF-8 semantic document).
- **Roadmap:** [docs/ARCHITECTURE-PLAN.md](docs/ARCHITECTURE-PLAN.md) (4-milestone plan splitting desktop browser & `OMUI1` native Omega app hub in `omega-browser` M1–M2, and pure-Omega `OMVID01` video vault/codec in `omega-video` M3–M4).
- **Fail-closed integrity:** Before rendering any byte, `omega-browser` computes FIPS 180-4 SHA-256 over `frame[56 .. 56 + title_len + body_len)` in pure `.om` and constant-time compares all 32 bytes against `frame[8..40]`. Any 1-bit mismatch refuses rendering. Inside `omega-webgate-mac`, `fips_integ` verifies its own Mach-O HMAC-SHA-256 integrity tag before `codesign` signatures, and `fips_selftest` checks all cryptographic primitives before serving TLS.
- **Everyday Native AppKit UX (Milestone 1):**
  - Up to **8 tabs** (`Cmd+T`, `Cmd+W`, `Cmd+1..8`, `+`/`×` buttons), per-tab **Back / Forward** history (`Cmd+[`, `Cmd+]`), and non-blocking `O_NONBLOCK` 60 Hz polling so slow websites never freeze tab switching or scrolling.
  - **Smart address bar (`Cmd+L`)**: routes `om://...` and `https://...`, blocks insecure schemes (`http://`, `file://`, `javascript:`), upgrades host-like input (`aienos.com` → `https://aienos.com`), and turns plain-English queries into `lite.duckduckgo.com/lite/?q=<query>` over TLS 1.3 with direct unwrapped `https://` `@link` search results.
  - **Inline Find-in-Page (`Cmd+F` / `Cmd+G` / `Cmd+Shift+G`)** highlighting matches above the reader view with hit counts, **Typography Zoom (`Cmd+=`, `Cmd+-`, `Cmd+0`)**, **Reload (`Cmd+R`)** with `REQ_NO_CACHE`, clickable `@link` callbacks via Objective-C `libback`, and 7 1-click bookmark pills.
  - **Background auto-start:** `sh mac/scripts/install-app.sh` installs `/Applications/Omega Browser.app` (with `AppIcon.icns`) and registers `~/Library/LaunchAgents/dev.aien.omega-webgate.plist` on `127.0.0.1:18771`.

---

## Measured Footprint vs. Google Chrome

Measured on Apple Silicon (`macOS 26.6.2`) and DGX Spark (`Linux aarch64`) in [docs/evidence/MILESTONE1-20261128/RECEIPT.md](docs/evidence/MILESTONE1-20261128/RECEIPT.md), [mac/docs/evidence/RECEIPT.md](mac/docs/evidence/RECEIPT.md), and [gate/docs/evidence/RECEIPT.md](gate/docs/evidence/RECEIPT.md):

| Component | On-Disk Binary Size | Private Physical RAM (`phys_footprint` / `VmRSS`) | Resident RSS (incl. macOS shared AppKit cache) | JS Engines / Cookies |
|---|---:|---:|---:|---:|
| **`omega-browser`** (Apple Silicon arm64 Mach-O) | **`178.2 KB`** (`182,512 B`) | **`~20.8–23.5 MB`** (8-tab AppKit + RunLoop + live pages) | `~89.4–89.6 MB` | **`0` / `0`** |
| **`omega-webgate-mac`** (Apple Silicon Mach-O + `om/tls`) | **`691.2 KB`** (`707,792 B`) | **`2.31 MiB`** (`2,424,832 B` peak RSS, live TLS + `OMEGA-MEMO`) | `2.31 MiB` | **`0` / `0`** |
| **Combined standalone macOS stack** | **`869.4 KB`** | **`~23.1–25.8 MB`** | `~91.7–91.9 MB` | **`0` / `0`** |
| **`omega-webgate`** (optional DGX Spark Linux ELF) | **`527.1 KB`** (`539,748 B`) | **`796 kB`** (`VmHWM` / `VmRSS` live daemon on `:18772`) | `796 kB` | **`0` / `0`** |
| **Google Chrome** (`/Applications/Google Chrome.app`) | `2.2 GB` (`~2,200,000 KB`) | `~1,000–10,240 MB` (multi-tab Blink + V8 + GPU helpers) | Multi-GB across helpers | Full V8 + third-party cookies |

---

## Verify It Yourself Today

### 1. Install `/Applications/Omega Browser.app` & Start `127.0.0.1:18771`

```sh
# Start standalone pure-OM-2 TLS 1.3 airlock on 127.0.0.1:18771 (or pass --spark for Spark tunnel):
sh gate/scripts/start-webgate.sh

# Package /Applications/Omega Browser.app + LaunchAgent auto-start:
sh mac/scripts/install-app.sh
```

### 2. Run the Full Verification Suites

```sh
# 1) Pure-OM-2 self-tests & loopback bind guard:
./gate/bin/omega-webgate-mac selftest
./gate/bin/omega-webgate-mac check-bind 127.0.0.1

# 2) Full CWE/CVE SSRF, malformed-frame, XSS/ReDoS, tamper & concurrency QA battery:
python3 gate/scripts/verify_security_qa.py

# 3) Live AppKit headless browser check (FIPS SHA-256, 4 live sites, tamper refusal, M1 UX gates):
/usr/bin/time -l env OMEGA_BROWSER_CHECK=1 ./bin/omega-browser

# 4) Verify SHA-256 checksum manifests from repo root:
shasum -a 256 -c docs/evidence/MILESTONE1-20261128/SHA256SUMS.txt
(cd mac/docs/evidence && shasum -a 256 -c SHA256SUMS.txt)
(cd gate/docs/evidence && shasum -a 256 -c SHA256SUMS.txt)
```

### 3. Rebuild Binaries from Pure `.om` Source

Requires `~/.local/bin/omc` (`target a64macos`) and read-only `~/workspace/omega-mv` (`seed/ng/` + `om/tls/`), or pass `--spark` to build via DGX Spark:

```sh
bash gate/scripts/build.sh mac   # or 'all' to build Mac + DGX Spark parity ELF
sh mac/scripts/build.sh          # local @ng a64 macho build (or --spark)
```

---

## What Is NOT Built Yet (Honest Scope)

- **Milestone 2 (`OMUI1` & Local App Hub):** Interactive native Omega app widgets (`om://studio`, `om://photos` pixel surfaces, `apps.tsv` local/Spark discovery) are designed in [docs/ARCHITECTURE-PLAN.md](docs/ARCHITECTURE-PLAN.md) and not built yet.
- **Milestones 3–4 (`omega-video` / `OMVID01`):** Offline open-license pure-Omega video capsule codec and player live in the planned companion `omega-video` repository and are not built yet.
- **Not a legacy Web-App / SPA runtime:** `omega-browser` intentionally excludes JavaScript VMs, arbitrary DOM mutation, WebAssembly, third-party cookies, and login/session storage; JS-only SPAs show server-rendered semantic text only.
- **No Apple Developer notarization:** Ad-hoc `codesign --force --sign -` only (`0` Apple signing fees). Build locally or verify `SHA256SUMS.txt`.

---

## Repository Layout

- `mac/om/omega_browser.om` — Pure seeded OM-2 Apple Silicon AppKit browser (8 tabs, async `OMNET1`, Back/Fwd, `Cmd+F` Find, Zoom, embedded SHA-256)
- `mac/scripts/{build.sh,install-app.sh,launch.sh,make_icns.py}` — Local `@ng` build, `.app` + `AppIcon.icns` + LaunchAgent installer, desktop launcher
- `gate/om/{pal_darwin,pal_linux,main_serve,state,ssrf,distill,memo,routes,selftest,tls_fetch}.om` — Shared pure-OM-2 airlock + thin Darwin/Linux PALs
- `gate/scripts/{compose_mac_tls.py,build.sh,start-webgate.sh,verify_security_qa.py}` — Composition against read-only `omega-mv/om/tls`, Mac/Spark builds, QA harness
- `docs/ARCHITECTURE-PLAN.md` & `docs/evidence/MILESTONE1-20261128/` — Full M1–M4 plan & Milestone 1 verification receipts
- `gate/docs/{OMNET1.md,evidence/}` & `mac/docs/evidence/` — Wire spec, CWE/CVE security QA receipts, and `SHA256SUMS.txt` manifests
