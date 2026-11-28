#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Generate a clean Neo-Hellenic Sapphire/Gold Omega Browser AppIcon.icns."""

import math
import os
import struct
import subprocess
import sys
import tempfile
import zlib


def write_png(path: str, width: int, height: int, rgba: bytes) -> None:
    def chunk(tag: bytes, data: bytes) -> bytes:
        crc = zlib.crc32(tag + data) & 0xFFFFFFFF
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", crc)

    raw = bytearray()
    stride = width * 4
    for y in range(height):
        raw.append(0)
        raw.extend(rgba[y * stride : (y + 1) * stride])
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    png = (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", ihdr)
        + chunk(b"IDAT", zlib.compress(bytes(raw), 6))
        + chunk(b"IEND", b"")
    )
    with open(path, "wb") as f:
        f.write(png)


def render_icon(size: int) -> bytes:
    buf = bytearray(size * size * 4)
    half = size * 0.5
    pad = size * 0.08
    box = size - 2.0 * pad
    rad = box * 0.225
    cx = half
    cy = size * 0.455
    r_outer = size * 0.285
    r_inner = size * 0.178
    foot_y_top = size * 0.655
    foot_y_bot = size * 0.745
    foot_x_in = size * 0.140
    foot_x_out = size * 0.345

    for y in range(size):
        fy = y + 0.5
        dy_box = max(0.0, abs(fy - half) - (box * 0.5 - rad))
        t_grad = y / max(1, size - 1)
        # Deep AienOS sapphire slate gradient
        bg_r = int(12 + 10 * (1.0 - t_grad))
        bg_g = int(20 + 18 * (1.0 - t_grad))
        bg_b = int(38 + 30 * (1.0 - t_grad))

        for x in range(size):
            fx = x + 0.5
            dx_box = max(0.0, abs(fx - half) - (box * 0.5 - rad))
            sd_box = math.hypot(dx_box, dy_box) - rad
            if sd_box > 1.0:
                continue
            alpha = max(0.0, min(1.0, 0.5 - sd_box))

            r, g, b = bg_r, bg_g, bg_b
            # Subtle sapphire-gold inner rim
            if -size * 0.022 < sd_box <= -size * 0.008:
                r = int(r * 0.55 + 214 * 0.45)
                g = int(g * 0.55 + 174 * 0.45)
                b = int(b * 0.55 + 92 * 0.45)

            # Classic geometric Omega (ring minus bottom opening + two serifed feet)
            dx = fx - cx
            dy = fy - cy
            dist = math.hypot(dx, dy)
            in_ring = (r_inner <= dist <= r_outer) and not (
                fy > cy + r_inner * 0.32 and abs(dx) < foot_x_in
            )
            in_feet = (
                foot_y_top <= fy <= foot_y_bot
                and foot_x_in <= abs(dx) <= foot_x_out
            )
            if in_ring or in_feet:
                # Warm Hellenic gold highlight
                hl = max(0.0, 1.0 - (fy / size))
                r = int(218 + 32 * hl)
                g = int(172 + 44 * hl)
                b = int(78 + 42 * hl)

            idx = (y * size + x) * 4
            buf[idx] = r
            buf[idx + 1] = g
            buf[idx + 2] = b
            buf[idx + 3] = int(alpha * 255)
    return bytes(buf)


def main() -> int:
    if len(sys.argv) != 2:
        print(f"usage: {sys.argv[0]} OUT.icns", file=sys.stderr)
        return 2
    out_icns = os.path.abspath(sys.argv[1])
    os.makedirs(os.path.dirname(out_icns), exist_ok=True)
    specs = [
        ("icon_16x16.png", 16),
        ("icon_16x16@2x.png", 32),
        ("icon_32x32.png", 32),
        ("icon_32x32@2x.png", 64),
        ("icon_128x128.png", 128),
        ("icon_128x128@2x.png", 256),
        ("icon_256x256.png", 256),
        ("icon_256x256@2x.png", 512),
        ("icon_512x512.png", 512),
    ]
    with tempfile.TemporaryDirectory(prefix="omega-icon.") as td:
        iconset = os.path.join(td, "AppIcon.iconset")
        os.makedirs(iconset, exist_ok=True)
        cache = {}
        for fname, sz in specs:
            if sz not in cache:
                cache[sz] = render_icon(sz)
            write_png(os.path.join(iconset, fname), sz, sz, cache[sz])
        subprocess.run(
            ["/usr/bin/iconutil", "-c", "icns", iconset, "-o", out_icns],
            check=True,
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
