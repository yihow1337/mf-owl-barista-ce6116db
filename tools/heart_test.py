#!/usr/bin/env python3
"""Throwaway: render crooked-heart variants at thumbnail scale to pick one."""

import os
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import render as R  # noqa: E402

KEYS = ("lobe", "sag", "tip", "wob", "notch", "squash")

VARIANTS = [
    dict(lobe=0.20, sag=1.2, tip=5.0, rot=16.0, wob=(0.25, 0.18), notch=2.0, squash=0.74, sc=3.2),
    dict(lobe=0.30, sag=1.4, tip=6.0, rot=22.0, wob=(0.25, 0.18), notch=2.5, squash=0.72, sc=3.3),
    dict(lobe=0.38, sag=1.5, tip=7.0, rot=26.0, wob=(0.28, 0.20), notch=3.0, squash=0.70, sc=3.3),
    dict(lobe=0.38, sag=1.0, tip=9.0, rot=30.0, wob=(0.28, 0.20), notch=3.0, squash=0.70, sc=3.4),
    dict(lobe=0.46, sag=1.2, tip=9.0, rot=34.0, wob=(0.30, 0.22), notch=3.5, squash=0.68, sc=3.4),
    dict(lobe=0.46, sag=1.8, tip=11.0, rot=20.0, wob=(0.30, 0.22), notch=3.5, squash=0.68, sc=3.5),
]


def main():
    cols = len(VARIANTS)
    cell = 340
    img = Image.new("RGB", (cell * cols, cell + cell // 3), (250, 230, 200))
    for i, v in enumerate(VARIANTS):
        tile = Image.new("RGB", (cell * R.S, cell * R.S), (250, 230, 200))
        d = ImageDraw.Draw(tile)
        sx, sy = cell / 2, cell / 2
        R.ellipse(d, sx, sy, R.MUG_RX, R.MUG_RY, fill=R.COFFEE, outline=R.INK, w=9)
        pts = R.crooked_heart(sx - 8, sy + 4, v["sc"], v["rot"],
                              **{k: v[k] for k in KEYS})
        R.poly(d, pts, fill=R.FOAM, outline=R.COFFEE_DK, w=5)
        d.text((16 * R.S, 16 * R.S), str(i), fill=(0, 0, 0))
        img.paste(tile.resize((cell, cell), Image.LANCZOS), (i * cell, 0))
        img.paste(tile.resize((cell // 3, cell // 3), Image.LANCZOS),
                  (i * cell, cell))
    img.save(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                          "..", "preview_hearts.png"))
    print("wrote preview_hearts.png")


if __name__ == "__main__":
    main()
