#!/usr/bin/env python3
"""Measure, do not eyeball: test text and product boxes against a placement's safe zone.

Reads the manifests render_pair.py writes (<name>-9x16.json, <name>-4x5.json), or any JSON
with {"canvas": {"w", "h"}, "boxes": [{"name", "x", "y", "w", "h"}]}. A box fails when any
part of it sits inside a reserved band, and two
checked boxes fail when they overlap (a wrapped line running into the next block). With Pillow installed, --overlay writes a copy of the
image with the reserved bands painted red, so a reviewer sees the same thing the check sees.

Presets (fractions of the canvas, top / bottom / left / right reserved):
  reels-9x16       14% / 35% / 6% / 6%   Reels and Stories, conservative. These figures come
                                         from third-party guides citing Meta's ad specs; check
                                         Meta's current safe-zone article before relying on them.
  stories-9x16     14% / 20% / 6% / 6%   Stories only
  tight-9x16       250px / 420px / 40px / 120px  text band y 250 to 1500, wider right edge
                                         for the like / comment / share column
  feed-4x5         4% / 4% / 4% / 4%     feed has no UI overlay; this is a print-style margin
  crop-4x5-from-9x16   285px / 285px / 0 / 0   if a 9:16 asset is cropped to 4:5
  crop-1x1-from-9x16   420px / 420px / 0 / 0   if a 9:16 asset is cropped to 1:1

Usage:
  python3 safe_zone_check.py renders/AC-C01-9x16.json --preset reels-9x16 --overlay
  python3 safe_zone_check.py renders/AC-C01-4x5.json --preset feed-4x5
  python3 safe_zone_check.py renders/*.json            # picks a preset from the format
  python3 safe_zone_check.py m.json --zone 0.1,0.3,0.05,0.05 --ignore product

Exit code: 0 all boxes clear, 1 a box in a reserved band or two boxes overlapping, 2 bad input.
"""
import argparse
import json
import pathlib
import sys

PRESETS = {
    "reels-9x16": (0.14, 0.35, 0.06, 0.06),
    "stories-9x16": (0.14, 0.20, 0.06, 0.06),
    "tight-9x16": ("250", "420", "40", "120"),
    "feed-4x5": (0.04, 0.04, 0.04, 0.04),
    "crop-4x5-from-9x16": ("285", "285", "0", "0"),
    "crop-1x1-from-9x16": ("420", "420", "0", "0"),
}
DEFAULT_FOR = {"9x16": "reels-9x16", "4x5": "feed-4x5"}


def px(v, size):
    return int(v) if isinstance(v, str) else round(v * size)


def bands(zone, w, h):
    t, b, l, r = zone
    return {"top": px(t, h), "bottom": h - px(b, h), "left": px(l, w), "right": w - px(r, w)}


def check(manifest, zone, ignore):
    w, h = manifest["canvas"]["w"], manifest["canvas"]["h"]
    z = bands(zone, w, h)
    fails = []
    for bx in manifest.get("boxes", []):
        if bx["name"] in ignore or bx["w"] == 0 or bx["h"] == 0:
            continue
        why = []
        if bx["y"] < z["top"]:
            why.append(f"top edge y={bx['y']} above {z['top']}")
        if bx["y"] + bx["h"] > z["bottom"]:
            why.append(f"bottom edge y={bx['y'] + bx['h']} below {z['bottom']}")
        if bx["x"] < z["left"]:
            why.append(f"left edge x={bx['x']} left of {z['left']}")
        if bx["x"] + bx["w"] > z["right"]:
            why.append(f"right edge x={bx['x'] + bx['w']} right of {z['right']}")
        if why:
            fails.append((bx["name"], why))
    live = [b for b in manifest.get("boxes", []) if b["name"] not in ignore and b["w"] and b["h"]]
    for i, a in enumerate(live):
        for b in live[i + 1:]:
            ox = min(a["x"] + a["w"], b["x"] + b["w"]) - max(a["x"], b["x"])
            oy = min(a["y"] + a["h"], b["y"] + b["h"]) - max(a["y"], b["y"])
            if ox > 2 and oy > 2:
                fails.append((f"{a['name']} + {b['name']}", [f"boxes overlap by {ox}x{oy}px"]))
    return z, fails


def overlay(img_path, z, out_path):
    try:
        from PIL import Image, ImageDraw
    except ImportError:
        print("  (Pillow not installed, no overlay)")
        return
    im = Image.open(img_path).convert("RGBA")
    w, h = im.size
    layer = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    red = (255, 0, 0, 60)
    d.rectangle([0, 0, w, z["top"]], fill=red)
    d.rectangle([0, z["bottom"], w, h], fill=red)
    d.rectangle([0, z["top"], z["left"], z["bottom"]], fill=red)
    d.rectangle([z["right"], z["top"], w, z["bottom"]], fill=red)
    Image.alpha_composite(im, layer).convert("RGB").save(out_path)
    print(f"  overlay: {out_path}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("manifests", nargs="+")
    ap.add_argument("--preset", choices=list(PRESETS))
    ap.add_argument("--zone", help="custom top,bottom,left,right as fractions (0.14) or pixels (250px)")
    ap.add_argument("--ignore", default="", help="comma list of box names to skip, e.g. product")
    ap.add_argument("--overlay", action="store_true", help="write <image>-zones.png with red reserved bands")
    a = ap.parse_args()
    ignore = {x.strip() for x in a.ignore.split(",") if x.strip()}
    custom = None
    if a.zone:
        parts = a.zone.split(",")
        if len(parts) != 4:
            ap.error("--zone needs four values")
        custom = tuple(p[:-2] if p.endswith("px") else float(p) for p in parts)
    bad = 0
    for m in a.manifests:
        path = pathlib.Path(m)
        try:
            man = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as e:
            print(f"{m}: {e}", file=sys.stderr)
            sys.exit(2)
        name = a.preset or DEFAULT_FOR.get(man.get("format"), "feed-4x5")
        zone = custom or PRESETS[name]
        z, fails = check(man, zone, ignore)
        label = "custom" if custom else name
        print(f"{path.name} [{label}] text band y {z['top']}..{z['bottom']}, x {z['left']}..{z['right']}: "
              + ("ok" if not fails else f"{len(fails)} problem(s)"))
        for n, why in fails:
            print(f"  - {n}: " + "; ".join(why))
        if a.overlay and man.get("image"):
            img = path.parent / man["image"]
            if img.exists():
                overlay(img, z, img.with_name(img.stem + "-zones.png"))
        bad += bool(fails)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
