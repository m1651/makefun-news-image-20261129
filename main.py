#!/usr/bin/env python3
"""Entrypoint for the news-image-20261129 make.fun entry.

Reads the pre-drawn entry.png sitting beside this script, validates it
against the competition gate (PNG signature, whole-file IEND chunk,
size at most 1 MiB, dimensions exactly 1024x1024 from the IHDR chunk),
then copies the exact bytes to $MAKEFUN_OUTPUT_DIR/entry.png
(default /output) and verifies the copy byte for byte.

Standard library only. No network, no randomness, no time dependence:
two runs write identical bytes.
"""

import os
import struct
import sys

MAX_BYTES = 1_048_576
EXPECTED_WIDTH = 1024
EXPECTED_HEIGHT = 1024
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def fail(message):
    print(f"error: {message}", file=sys.stderr)
    sys.exit(1)


def validate_png(data):
    """Validate the PNG bytes; exit non-zero with a clear message on failure."""
    if len(data) < 8 or data[:8] != PNG_SIGNATURE:
        fail("entry.png is not a PNG file (bad signature)")
    if len(data) > MAX_BYTES:
        fail(f"entry.png is {len(data)} bytes, over the 1048576-byte limit")
    # The IHDR chunk must be the first chunk: 8-byte signature, then
    # 4-byte length, 4-byte type, 13-byte data (width, height, ...).
    if len(data) < 8 + 4 + 4 + 13 + 4:
        fail("entry.png is too short to hold an IHDR chunk")
    length = struct.unpack(">I", data[8:12])[0]
    chunk_type = data[12:16]
    if chunk_type != b"IHDR" or length != 13:
        fail("entry.png has no valid IHDR chunk as its first chunk")
    width, height = struct.unpack(">II", data[16:24])
    if (width, height) != (EXPECTED_WIDTH, EXPECTED_HEIGHT):
        fail(f"entry.png is {width}x{height}, expected "
             f"{EXPECTED_WIDTH}x{EXPECTED_HEIGHT}")
    # A whole PNG ends with exactly the 12-byte IEND chunk: 4-byte length
    # (0), 4-byte type ("IEND"), 4-byte CRC. Anything after it, or a file
    # that does not end with it, is truncated or has trailing garbage.
    if len(data) < 12 or data[-12:-8] != b"\x00\x00\x00\x00" \
            or data[-8:-4] != b"IEND":
        fail("entry.png does not end with a complete IEND chunk")


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    source = os.path.join(here, "entry.png")
    try:
        with open(source, "rb") as f:
            data = f.read()
    except OSError as exc:
        fail(f"cannot read entry.png beside main.py: {exc}")

    validate_png(data)

    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    try:
        os.makedirs(out_dir, exist_ok=True)
    except OSError as exc:
        fail(f"cannot create output directory {out_dir!r}: {exc}")
    dest = os.path.join(out_dir, "entry.png")
    try:
        with open(dest, "wb") as f:
            f.write(data)
    except OSError as exc:
        fail(f"cannot write {dest!r}: {exc}")

    try:
        with open(dest, "rb") as f:
            copied = f.read()
    except OSError as exc:
        fail(f"cannot re-read {dest!r} for verification: {exc}")
    if copied != data:
        fail(f"copied bytes in {dest!r} do not match entry.png")

    print(f"wrote {dest} ({len(data)} bytes, "
          f"{EXPECTED_WIDTH}x{EXPECTED_HEIGHT})")


if __name__ == "__main__":
    main()
