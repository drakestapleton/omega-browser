# OMNET1 — Seeded Omega Network Binary Protocol Specification

Version: `1` (`OMN1`)
Default Local Endpoint: `127.0.0.1:18771` (TCP loopback ONLY; configurable via `OMEGA_WEBGATE_PORT`; wildcard `0.0.0.0` bind is strictly refused)
Airlock Rule: **Zero HTTP inside the browser.** `omega-browser` speaks ONLY `OMNET1` binary frames over TCP `127.0.0.1:18771` to `omega-webgate-mac` (standalone Apple Silicon Mach-O) or `omega-webgate` (optional Spark `--spark` tunnel). All legacy WWW TLS 1.3 fetching, SSRF IP filtering, HTML distillation, script/tracker stripping, FIPS 180-4 SHA-256 attestation, and `OMEGA-MEMO` caching occur inside `omega-webgate`.

---

## 1. Transport Framing

- **Connection model:** One request frame followed by one response frame per TCP connection. After writing the complete response frame, `omega-webgate` closes the connection.
- **Byte order:** All multi-byte integers are **little-endian** (`u16le`, `u32le`).
- **Fail-closed:** Truncated, oversized, or malformed requests receive a valid signed `OMN1` response with `status = 3 (BAD_REQ)` (or immediate disconnect if EOF occurs before any bytes arrive).

---

## 2. Request Frame (Client → `omega-webgate`)

Fixed 8-byte header followed by `url_len` UTF-8 bytes (max total frame size `1032` bytes):

| Offset | Size | Type | Field | Semantics |
|---:|---:|---|---|---|
| `0` | `4` | `bytes` | `magic` | Exact ASCII `"OMN1"` (`0x4F 0x4D 0x4E 0x31`) |
| `4` | `2` | `u16le` | `flags` | Bit 0 (`0x0001`): `REQ_NO_CACHE` (bypass `OMEGA-MEMO` cache). Bits 1..15 MUST be `0` (else `BAD_REQ`). |
| `6` | `2` | `u16le` | `url_len` | Byte length of `url_bytes`; MUST satisfy `1 <= url_len <= 1024` (else `BAD_REQ`). |
| `8` | `url_len` | `utf8` | `url_bytes` | Requested URI. Must contain only printable ASCII `0x21..0x7E` (no NUL, CR, LF, or whitespace). |

### Supported URI Schemes

1. **Native `om://` sovereign routes (ZERO HTTP, ZERO external I/O):**
   - `om://home` — Seeded Omega Network start page with native bookmarks and live `OMEGA-MEMO` cache stats.
   - `om://harmonia` — Live bridge note for Andrew Kadziolka's Harmonia-DSL / Φπε (`Φ 5.0 / Ψ 3.0 / ε 0.2 / Σ = 6.4`, Theorem 3.2 `Ω` categorical boundary).
   - `om://shield` — Live airlock security telemetry (total requests, cache hits, scripts stripped, trackers blocked, SSRF blocks, 0 JS VMs, 0 cookies).
   - `om://spark` — Live DGX Spark & airlock node status (TLS 1.3 cipher/KEX posture, FIPS 180-4 SHA-256 attestation, binary footprint).
   - `om://wall-of-shame` — Public Defense Challenge & Zero-Tracking Proof: proves zero guest telemetry (0 records written for public browsing), honest measured voluntary CLI compute receipts (`0` unless real CLI receipts exist), and a live backend-probe-only FIPS 180-4 SHA-256 forensic chain of refused SSRF/malformed-frame probes (payload signature, monotonic timestamp, refusal code, chain hash — zero PII doxxing, zero hack-back).
2. **Airlocked Legacy WWW routes (via pure seeded-OM-2 TLS 1.3):**
   - `om://<host>` or `om://<host>/<path>` — Resolves via the airlock to `https://<host>/<path>` (with `om://aienos.com` cleanly normalizing host to `www.aienos.com`).
   - `https://<host>` or `https://<host>/<path>` — Fetches via pure seeded-OM-2 TLS 1.3 (`om/tls/`, RFC 8446, mandatory X.509 certificate verification), strips all active code/trackers in a linear-time `O(N)` zero-allocation finite-state HTML distiller, and returns a clean semantic document.
3. **Refused schemes & hosts (`status = 1 BLOCKED_HOST`):**
   - Plaintext `http://...` (no downgrade allowed).
   - Any private, loopback, link-local, multicast, CGNAT, or reserved IPv4 target (both literal and post-DNS resolution): `0.0.0.0/8`, `10.0.0.0/8`, `100.64.0.0/10`, `127.0.0.0/8`, `169.254.0.0/16` (cloud metadata SSRF), `172.16.0.0/12`, `192.168.0.0/16`, `224.0.0.0/4`, `240.0.0.0/4`.
   - `localhost`, `*.localhost`, `*.local`, `*.internal`, or IPv6 bracket literals `[::1]`.

---

## 3. Response Frame (`omega-webgate` → Client)

Fixed **56-byte** header followed by `title_len` bytes of UTF-8 title and `body_len` bytes of UTF-8 semantic document:

| Offset | Size | Type | Field | Semantics |
|---:|---:|---|---|---|
| `0` | `4` | `bytes` | `magic` | Exact ASCII `"OMN1"` (`0x4F 0x4D 0x4E 0x31`) |
| `4` | `2` | `u16le` | `status` | `0 = OK`, `1 = BLOCKED_HOST`, `2 = TLS_ERR`, `3 = BAD_REQ` |
| `6` | `2` | `u16le` | `flags` | Bitmask (see below) |
| `8` | `32` | `bytes` | `payload_sha256` | FIPS 180-4 SHA-256 over exact byte slice `frame[56 .. 56 + title_len + body_len)` (`title_bytes \|\| body_bytes`) |
| `40` | `4` | `u32le` | `blocked_trackers_count` | Count of tracking pixels, `<iframe>`, `<object>`, `<embed>`, and known tracker domains/attributes stripped |
| `44` | `4` | `u32le` | `stripped_scripts_count` | Count of `<script>`, `<style>`, `<noscript>`, and `on*=` / `javascript:` handlers stripped |
| `48` | `4` | `u32le` | `title_len` | Byte length of `title_bytes` (`0 <= title_len <= 512`) |
| `52` | `4` | `u32le` | `body_len` | Byte length of `body_bytes` (`0 <= body_len <= 65536`) |
| `56` | `title_len` | `utf8` | `title_bytes` | Clean UTF-8 page title (zero HTML/control bytes) |
| `56 + title_len` | `body_len` | `utf8` | `body_bytes` | Clean UTF-8 semantic document (zero HTML, zero JS, zero cookies) |

### Response Status Codes (`u16le` at offset 4)

| Value | Name | Meaning |
|---:|---|---|
| `0` | `OMN_OK` | Request succeeded; verified semantic payload attached |
| `1` | `OMN_BLOCKED_HOST` | Host/IP/scheme refused by airlock SSRF / plaintext policy |
| `2` | `OMN_TLS_ERR` | DNS, TCP connect, TLS 1.3 handshake, X.509 cert, or upstream fetch error |
| `3` | `OMN_BAD_REQ` | Malformed request frame (bad magic, invalid flags, invalid `url_len`, invalid URI bytes) |

### Response Flags (`u16le` at offset 6)

| Bit | Mask | Name | Meaning |
|---:|---:|---|---|
| 0 | `0x0001` | `RSP_NATIVE_OM` | Served natively by `om://` route (zero HTTP/TLS) |
| 1 | `0x0002` | `RSP_CACHE_HIT` | Served from verified `OMEGA-MEMO` fixed-slab cache |
| 2 | `0x0004` | `RSP_TLS13_VERIFIED` | Fetched over pure seeded-OM-2 TLS 1.3 (`om/tls`) |
| 3 | `0x0008` | `RSP_TRUNCATED` | Distilled body reached `65536`-byte cap and was cleanly truncated |

### Mandatory Client SHA-256 Verification Rule

1. Verify `frame[0..4] == "OMN1"`.
2. Read `title_len` (offset 48) and `body_len` (offset 52); verify `title_len <= 512` and `body_len <= 65536`.
3. Compute FIPS 180-4 `SHA-256` over `frame[56 .. 56 + title_len + body_len)`.
4. Compare all 32 bytes against `frame[8..40]` (constant-time OR-accumulate).
5. **Fail closed:** On any 1-bit mismatch, refuse to render `title_bytes`/`body_bytes` and display an integrity alarm.
6. Note: Even for `status != 0` (`BLOCKED_HOST`, `TLS_ERR`, `BAD_REQ`), `omega-webgate` sets `payload_sha256` to the valid SHA-256 of its explanatory `title_bytes || body_bytes`, so clients run the exact same verification path unconditionally.

---

## 4. Structured Semantic Body Grammar (`body_bytes`)

`body_bytes` is a line-oriented UTF-8 document using `\n` (`0x0A`) line endings (never `\r`, never NUL, never raw HTML):

| Line Prefix | Semantic Role |
|---|---|
| `# ` | Level-1 heading (`<h1>`) |
| `## ` | Level-2 / Level-3 heading (`<h2>`–`<h6>`) |
| `> ` | Quote, security receipt, or callout banner |
| `` ` `` (backtick + space) | Code / CLI / monospace snippet |
| `@link <label> \| <url>` | Verified navigable link (label and target URI separated by literal ` \| `) |
| *(empty line)* | Paragraph break |
| *(any other text)* | Plain sanitized prose paragraph |

HTML entities (`&amp;`, `&lt;`, `&gt;`, `&quot;`, `&#39;`, `&apos;`, `&nbsp;`, `&mdash;`, `&ndash;`, `&#x...;`, `&#...;`) are decoded safely inside `omega-webgate` AFTER tag stripping (single pass, never re-parsed as HTML).
