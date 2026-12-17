#!/usr/bin/env python3
"""Write the judged picture to the output directory.

The entry image ships beside this file as entry.png (1024x1024 PNG,
under 1 MiB). Running this program copies it, byte for byte, to
$MAKEFUN_OUTPUT_DIR/entry.png when that variable is set, otherwise to
/output/entry.png, creating the directory if needed.
"""

import hashlib
import os
import shutil
import struct
import sys
from pathlib import Path

PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
MAX_BYTES = 1_048_576  # 1 MiB
EXPECTED_SIZE = (1024, 1024)


def verify_png(data: bytes) -> tuple[int, int]:
    """Check the PNG signature and IHDR dimensions; return (width, height).

    Raises ValueError with a human-readable reason when the image is not
    the 1024x1024 PNG this entry ships, so a truncated or swapped file
    fails loudly instead of reaching the judges.
    """
    if not data.startswith(PNG_MAGIC):
        raise ValueError("entry.png is not a PNG file")
    # IHDR is the first chunk: 4-byte length, "IHDR", then width/height
    # as big-endian uint32 at offsets 16 and 20.
    if len(data) < 24 or data[12:16] != b"IHDR":
        raise ValueError("entry.png has no IHDR chunk")
    width, height = struct.unpack(">II", data[16:24])
    if (width, height) != EXPECTED_SIZE:
        raise ValueError(
            f"entry.png is {width}x{height}, expected "
            f"{EXPECTED_SIZE[0]}x{EXPECTED_SIZE[1]}"
        )
    return width, height


def main() -> int:
    source = Path(__file__).resolve().parent / "entry.png"
    if not source.is_file():
        print(f"missing entry image: {source}", file=sys.stderr)
        return 1

    data = source.read_bytes()
    try:
        width, height = verify_png(data)
    except ValueError as error:
        print(str(error), file=sys.stderr)
        return 1
    if len(data) > MAX_BYTES:
        print(f"entry.png is {len(data)} bytes, over the 1 MiB limit", file=sys.stderr)
        return 1
    digest = hashlib.sha256(data).hexdigest()

    output_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output")
    output_dir.mkdir(parents=True, exist_ok=True)
    destination = output_dir / "entry.png"
    shutil.copyfile(source, destination)

    written = destination.read_bytes()
    if written != data:
        print("output does not match the shipped entry.png", file=sys.stderr)
        return 1
    print(f"wrote {destination} ({len(written)} bytes, {width}x{height})")
    print(f"sha256 {digest}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
