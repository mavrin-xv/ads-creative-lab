#!/usr/bin/env python3
"""Put every rendered variant on one contact sheet, so a reviewer approves the batch at a glance.

Each image is scaled to the same height, labelled with its file name, and laid out in a
grid. 9:16 and 4:5 versions of one concept sit side by side when their names sort together
(AC-C01-9x16.png next to AC-C01-4x5.png).

Needs Pillow:  pip install pillow

Usage:
  python3 contact_sheet.py renders/*.png --out renders/contact-sheet.jpg
  python3 contact_sheet.py renders/*.png --out sheet.jpg --height 640 --cols 4

Files ending in -zones.png are skipped unless --include-zones is given.
Exit code 0 on success, 2 when Pillow is missing or no images were given.
"""
import argparse
import pathlib
import sys


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("images", nargs="+")
    ap.add_argument("--out", default="contact-sheet.jpg")
    ap.add_argument("--height", type=int, default=560, help="thumbnail height in px (560)")
    ap.add_argument("--cols", type=int, default=4)
    ap.add_argument("--include-zones", action="store_true")
    a = ap.parse_args()
    try:
        from PIL import Image, ImageDraw
    except ImportError:
        print("Pillow is missing: pip install pillow", file=sys.stderr)
        sys.exit(2)
    files = sorted(p for p in map(pathlib.Path, a.images)
                   if p.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp")
                   and (a.include_zones or not p.stem.endswith("-zones")))
    if not files:
        print("no images", file=sys.stderr)
        sys.exit(2)
    thumbs = []
    for f in files:
        im = Image.open(f).convert("RGB")
        w = round(im.width * a.height / im.height)
        thumbs.append((f.name, im.resize((w, a.height))))
    pad, label_h = 24, 34
    cell_w = max(t.width for _, t in thumbs)
    cols = min(a.cols, len(thumbs))
    rows = -(-len(thumbs) // cols)
    sheet = Image.new("RGB", (pad + cols * (cell_w + pad), pad + rows * (a.height + label_h + pad)), (238, 238, 238))
    d = ImageDraw.Draw(sheet)
    for i, (name, t) in enumerate(thumbs):
        r, c = divmod(i, cols)
        x = pad + c * (cell_w + pad) + (cell_w - t.width) // 2
        y = pad + r * (a.height + label_h + pad)
        sheet.paste(t, (x, y))
        d.text((x, y + a.height + 8), name, fill=(30, 30, 30))
    sheet.save(a.out, quality=88)
    print(f"{a.out}: {len(thumbs)} images, {cols} columns")


if __name__ == "__main__":
    main()
