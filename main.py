#!/usr/bin/env python3
"""Brewed to Perfection: A Sleepy Owl Barista's First Latte.

Entry point. Copies the repository's entry.png -- rendered by
tools/render.py -- to the output directory, byte for byte identical on
every run. Python 3.13 standard library only.

The grader runs this as `python3 -P -s main.py`, which leaves this file's
own folder off sys.path, so the image is located relative to __file__
rather than the working directory or the import path.
"""

import os
import struct
import sys

WIDTH = HEIGHT = 1024
MAX_BYTES = 1024 * 1024
PNG_MAGIC = b"\x89PNG\r\n\x1a\n"


def check(data):
    """Fail loudly here rather than silently at the gate."""
    if not data.startswith(PNG_MAGIC):
        raise SystemExit("entry.png is not a PNG")
    if len(data) > MAX_BYTES:
        raise SystemExit("entry.png is %d bytes, over the 1 MiB cap" % len(data))
    # IHDR is always the first chunk: 8 magic + 4 length + 4 type, then w/h
    width, height = struct.unpack(">II", data[16:24])
    if (width, height) != (WIDTH, HEIGHT):
        raise SystemExit("entry.png is %dx%d, expected %dx%d"
                         % (width, height, WIDTH, HEIGHT))
    return width, height


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, "entry.png"), "rb") as fh:
        data = fh.read()

    width, height = check(data)

    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, "entry.png")
    with open(out_path, "wb") as fh:
        fh.write(data)

    sys.stderr.write("wrote %s (%dx%d, %d bytes)\n"
                     % (out_path, width, height, len(data)))


if __name__ == "__main__":
    main()
