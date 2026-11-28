# Omega Browser & Sovereign Video — 2-Repo / 4-Milestone Architecture Plan

> **Zero-Ask / Zero-Telemetry Pledge:** No accounts, no login, no cookies, no analytics, no crash SDKs, no telemetry. All runtime code is pure seeded Omega (`.om`) with SHA-256 verification across airlock boundaries.

## Plain-English Summary: What This Unlocks

Instead of running heavyweight Chromium/WebKit engines or shipping local Omega tools as fragile web pages stuffed with JavaScript:

1. **Omega Browser becomes an everyday Mac desktop browser** (`omega-browser`): clickable from `/Applications/Omega Browser.app`, with a background local `omega-webgate` daemon on `127.0.0.1:18771` speaking pure-Omega TLS 1.3 directly from macOS — no DGX Spark required when traveling, tabs, Forward + Back history, `Cmd+F` find-in-page, zoom, non-blocking fetches, and smart search fallback.
2. **Sovereign Omega apps (`om://studio`, `om://photos`, ...) run interactively inside the browser** via a pure-Omega binary UI & canvas protocol (**OMUI1** over **OMNET1**) discovered through a local MacBook App Hub (`apps.tsv` + encrypted link to Spark) — zero JavaScript, zero HTML, zero browser heap bloat.
3. **Human-created pre-AI video archives & personal media libraries** get their own dedicated pure-Omega repository (**`omega-video`**) defining a clean container/codec (**`OMVID01`**) with a pluggable slot for a future native Omega visual-token sub-language, plus personal offline vaults and open-license creator commons.

## Approved Design Decisions (Q1–Q7)

| Question | Approved Choice | Architectural Consequence |
|---|---|---|
| **Q1** | Pure-Omega Native UI protocol (**`OMUI1`**) over `OMNET1` | Apps send verified widget trees + raw pixel/canvas surfaces over binary `OMNET1`/`OMUI1`; zero JS/HTML/CSS VM anywhere. |
| **Q2** | Local MacBook App Hub (`apps.tsv` + on-demand start + encrypted link to Spark) | Local native `.om` apps launch on demand cleanly; remote Spark apps stream over verified encrypted link without exposing raw LAN ports. |
| **Q3** | Anchor `OMUI1` v1 with **`om://studio`** (Omega Studio) + **`om://photos`** (`OMIMG01`) | Exercises live telemetry streams, parameter controls, and high-throughput native pixel canvases before generalizing further. |
| **Q4** | Pure-Omega codec first (**`OMVID01` v1**: YCbCr + block motion + transform + audio) with pluggable slot for future visual-token sub-language | Delivers deterministic, patent-clean software decode immediately while reserving `OMVID01` block-mode IDs for learned/linguistic visual tokens later. |
| **Q5** | Personal offline vault + open-license public commons | Cryptographically signed `.omvid` capsules for CC / public-domain / opt-in creator archives; curated signed index playlists for everything else (strict ToS compliance, zero unauthorized scraping). |
| **Q6** | Port pure-Omega TLS 1.3 (`om/tls`) to macOS standalone **first** | `https://` works directly on MacBook via Apple Silicon `@ng a64 macho` + Darwin `libSystem` PAL even completely disconnected from Spark. |
| **Q7** | **Two-repo split**: `omega-browser` (M1–M2) + `omega-video` (M3–M4) | Keeps `omega-browser` slim, fast, and auditable while letting `omega-video` develop its codec/container/commons cleanly. |

---

## Repository Split & Milestone Roadmap

### Repo 1: `omega-browser` (`mac/`, `gate/`, `hub/`)

#### Milestone 1 — Standalone macOS TLS 1.3 + Everyday Desktop Browser + `.app` Packaging *(Current Target)*
- **Pure-Omega Darwin PAL (`gate/om/pal_darwin.om`) & macOS `om/tls` Port:**
  - Compiles canonical `omega-mv/om/tls/` (`sha2`, `hkdf`, `drbg`, `x25519`, `sha3`, `mlkem`, `chacha`, `aesgcm`, `ec`, `ecdh`, `rsa`, `x509`, `rev`, `fips`, `tls`) natively to Apple Silicon Mach-O via `@ng front-ir` -> `@ng opt` -> `@ng a64 macho` (`seed/ng/`) without touching `omega-mv` or breaking DGX Spark ELF builds.
  - Uses Darwin `libSystem.B.dylib` exclusively via `@ng` `libfn`/`libptr`/`libcall`: `socket`/`connect`/`poll`/`recv`/`send`/`setsockopt(SO_NOSIGPIPE)`/`fcntl(O_NONBLOCK)`, `getaddrinfo`/`freeaddrinfo` (with strict post-DNS RFC 1918 / loopback / `169.254.169.254` SSRF block), `arc4random_buf`, `clock_gettime`, `open`/`read`/`pread`/`write`/`pwrite`/`close`/`fstat`, `_NSGetArgc`/`_NSGetArgv`/`getenv`, `_NSGetExecutablePath` + `/etc/ssl/cert.pem`.
  - Preserves FIPS-140-3-style HMAC-SHA-256 binary integrity self-check (`fips_integ` / `fips_itool`) on ad-hoc signed Mach-O by hashing `[0 .. LC_CODE_SIGNATURE.dataoff)` before Pass-2 `codesign -s - -f`.
  - Concurrent non-blocking `omega-webgate-mac serve` on dedicated loopback `127.0.0.1:18771` (`0.0.0.0` refused exit `12`; `OMEGA_WEBGATE_PORT` supported; preserves `18770` untouched for external preview processes). Fast `om://` routes & `OMEGA-MEMO` hits serve synchronously in microseconds; slow cache-miss `https://` TLS fetches fork worker processes piped back into parent `OMEGA-MEMO` so slow websites never block other tabs.
- **Everyday Desktop Usability (`mac/om/omega_browser.om`):**
  - Multi-tab state + Neo-Hellenic tab strip (`Cmd+T`, `Cmd+W`, clickable tab pills, loading badges).
  - Non-blocking `OMNET1` TCP client on the AppKit main runloop (`O_NONBLOCK` + 60 Hz `NSTimer` polling) so the UI never freezes during network fetches.
  - Per-tab Forward + Back history (`<-`, `->`, `Cmd+[`, `Cmd+]`).
  - Smart address bar: recognizes `om://`, `https://`, `http://` (sent to airlock fail-closed policy), host-like `<host>/<path>` -> `https://<host>/<path>`, and natural-language queries -> HTTPS search fallback (verifiable via airlock).
  - In-window `Cmd+F` Find-in-Page bar with match highlight/navigation & count, plus `Cmd++` / `Cmd+-` / `Cmd+0` typography zoom.
  - Single-slot Objective-C selector dispatch via `_cmd` / `[sender tag]` inside `@ng`'s 16 `libback` slots (`libfn 2..17`).
- **Clickable Bundle & LaunchAgent:**
  - `/Applications/Omega Browser.app` (signed ad-hoc bundle launching/ensuring standalone `omega-webgate` on `127.0.0.1:18771`).
  - `~/Library/LaunchAgents/dev.aien.omega-webgate.plist` auto-starting standalone `omega-webgate` on `127.0.0.1:18771` (with `start-webgate.sh --spark` retained as explicit optional Spark offload mode).

#### Milestone 2 — Local App Hub & Interactive `OMUI1` Native Omega Apps *(Planned Next)*
- **Wire Protocol `OMUI1` (over `OMNET1`):**
  - Frame extension for interactive views: retained widget tree nodes (sliders, toggles, buttons, meters, tables, prompt boxes), input events (`OMUI_EVT`: click, value change, key, canvas pointer), incremental state deltas, and `RGBA8` / `OMIMG01` raw canvas blits backed by `NSImageView` / CoreGraphics without HTML/JS.
- **Local App Hub (`hub/`):**
  - Plain-text manifest `~/.config/omega-browser/apps.tsv` (`route`, `title`, `exec_or_endpoint`, `transport`, `sha256_pin`, `auto_start`).
  - On-demand local process spawn with idle timeout + Ed25519 encrypted `OMTN01`/`omega-link` tunnel for remote DGX Spark apps.
- **Anchor Apps:**
  - `om://studio`: live telemetry streams, model/run controls, status tables.
  - `om://photos`: native `OMIMG01` lossless hash-chained image gallery & EXIF inspector over high-speed canvas surfaces.

---

### Repo 2: `omega-video` *(Planned Subsequent Repository)*

#### Milestone 3 — Pure-Omega `OMVID01` Container, Codec & Visual-Token Slot *(Planned)*
- Pure seeded `.om` container `OMVID01` (seekable index, FIPS 180-4 SHA-256 segment hashes, creator provenance headers, zero trackers).
- Deterministic intra + block-motion + integer block transform (`4x4`/`8x8` YCbCr 4:2:0) + entropy-coded bitstream + synced PCM/block audio codec.
- Pluggable block-mode ID table (`0x00` classical residual, `0x01` copy/MV, `0x02..0x0F` reserved for future Omega visual-token sub-language dictionary decoding).
- Native `OMUI1` video surface integration (`om://video`) streaming decoded frames directly to `omega-browser`.

#### Milestone 4 — Offline Personal Vault & Open-License Commons *(Planned)*
- Local offline vault indexing signed `.omvid` capsules (`SHA-256` + optional creator Ed25519 signatures) imported from local files or authorized creator archives.
- Curated, verified signed playlists + open-license CC / public-domain / pre-AI creator video commons (strictly respecting creator licensing and platform ToS; never scraping closed undocumented endpoints).

---

## Status Honesty (2026-11-28)
- **What IS built & verified once M1 lands:** see `gate/docs/evidence/RECEIPT.md`, `gate/docs/evidence/SECURITY-QA-RECEIPT.md`, and `mac/docs/evidence/RECEIPT.md`.
- **What is NOT built yet until M2–M4 land:** `OMUI1` interactive widget protocol, Local App Hub `apps.tsv`, `om://studio` / `om://photos` app bindings, `omega-video` repo, and `OMVID01` codec/commons.
