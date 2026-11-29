#!/usr/bin/env python3
"""news-image-20261128: write the 28 November 2026 front page to entry.png.

The entry image is front-page.png, drawn in-session for this competition:
a one-page newspaper front page summing up Saturday 28 November 2026
(Kunar school blast, Victoria landslide, Moscow drone claims, Taiwan vote,
Riyadh missile intercept, Gukesh-Sindarov Game 4 draw).

This program only validates that image and copies it byte-for-byte to
$MAKEFUN_OUTPUT_DIR/entry.png. Standard library only, no network.
"""

import os
import struct
import sys
import zlib

SOURCE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "front-page.png")
MAX_BYTES = 1048576
MAX_DIMENSION = 1024
PNG_MAGIC = b"\x89PNG\r\n\x1a\n"


def fail(message):
    print(f"main.py: {message}", file=sys.stderr)
    raise SystemExit(1)


def validate_png(data):
    """Check the PNG is whole: magic, size, dimensions, chunk CRCs, IEND."""
    if len(data) > MAX_BYTES:
        fail(f"front-page.png is {len(data)} bytes, over the 1 MiB limit")
    if len(data) < 8 or data[:8] != PNG_MAGIC:
        fail("front-page.png does not start with the PNG magic bytes")
    pos = 8
    seen_ihdr = False
    seen_idat = False
    seen_iend = False
    width = height = None
    first_chunk = True
    while pos < len(data):
        if pos + 8 > len(data):
            fail("front-page.png ends mid-chunk header")
        (length,) = struct.unpack(">I", data[pos:pos + 4])
        chunk_type = data[pos + 4:pos + 8]
        if first_chunk and chunk_type != b"IHDR":
            fail(f"front-page.png first chunk is {chunk_type!r}, not IHDR")
        first_chunk = False
        end = pos + 8 + length + 4
        if end > len(data):
            fail(f"front-page.png chunk {chunk_type!r} runs past the end of the file")
        chunk_data = data[pos + 8:pos + 8 + length]
        (stored_crc,) = struct.unpack(">I", data[pos + 8 + length:end])
        actual_crc = zlib.crc32(chunk_type + chunk_data) & 0xFFFFFFFF
        if stored_crc != actual_crc:
            fail(f"front-page.png chunk {chunk_type!r} has a bad CRC")
        if chunk_type == b"IHDR":
            if seen_ihdr:
                fail("front-page.png has more than one IHDR chunk")
            if length != 13:
                fail("front-page.png IHDR chunk is not 13 bytes")
            seen_ihdr = True
            width, height = struct.unpack(">II", chunk_data[:8])
            if width > MAX_DIMENSION or height > MAX_DIMENSION:
                fail(f"front-page.png is {width}x{height}, over 1024x1024")
        elif chunk_type == b"IDAT":
            seen_idat = True
        elif chunk_type == b"IEND":
            if length != 0:
                fail("front-page.png IEND chunk is not empty")
            seen_iend = True
            if end != len(data):
                fail("front-page.png has trailing bytes after IEND")
            break
        pos = end
    if not seen_ihdr:
        fail("front-page.png has no IHDR chunk")
    if not seen_idat:
        fail("front-page.png has no IDAT chunk")
    if not seen_iend:
        fail("front-page.png has no IEND chunk")
    return width, height


def main():
    with open(SOURCE, "rb") as handle:
        data = handle.read()
    width, height = validate_png(data)
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "out")
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, "entry.png")
    with open(out_path, "wb") as handle:
        handle.write(data)
    with open(out_path, "rb") as handle:
        written = handle.read()
    if written != data:
        fail("entry.png written out does not match front-page.png")
    print(f"wrote {out_path} ({len(data)} bytes, {width}x{height})")


if __name__ == "__main__":
    main()
