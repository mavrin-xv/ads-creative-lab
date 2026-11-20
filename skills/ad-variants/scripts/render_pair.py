#!/usr/bin/env python3
"""Render one HTML ad template into the 9:16 and 4:5 pair, plus a manifest of text boxes.

  9:16  1080x1920  Reels and Stories placements
  4:5   1080x1350  feed placements (the default asset)

The template body gets class f-9x16 or f-4x5, so one file holds both layouts. Every
element with a data-check attribute is measured (bounding box in pixels) and written to
<name>-<format>.json, which safe_zone_check.py reads.

Font check: the font named in <html data-font="..."> must really be in use. The script
measures a test string in that font against a monospace fallback; equal widths mean the
font did not load and the render is refused (exit 1). A silently swapped font is the most
common reason a "finished" static looks wrong in the ad preview.

Copy JSON: {"headline": "...", "sub": "...", "fact": "...", "cta": "...",
            "product_img": "bag.png", "font": "Georgia", "bg": "#F4EFE6", "ink": "#1E1A16",
            "accent": "#B4532A"}
Image paths are resolved relative to the copy file.

Needs Python Playwright with Chromium:  pip install playwright && python -m playwright install chromium

Usage:
  python3 render_pair.py template.html copy.json --out renders/ --name AC-C01
  python3 render_pair.py template.html copy.json --out renders/ --name AC-C01 --only 4x5

Exit code: 0 rendered, 1 font fallback or missing placeholder, 2 setup problem.
"""
import argparse
import os
import json
import pathlib
import re
import sys

SIZES = {"9x16": (1080, 1920), "4x5": (1080, 1350)}

FONT_PROBE = """(fam) => {
  const c = document.createElement('canvas').getContext('2d');
  const s = 'Hamburgefonstiv 0123456789';
  c.font = '48px monospace'; const base = c.measureText(s).width;
  c.font = `48px "${fam}", monospace`; const w = c.measureText(s).width;
  return {family: fam, loaded: Math.abs(w - base) > 0.5};
}"""
BOXES = """() => [...document.querySelectorAll('[data-check]')].map(e => {
  const r = e.getBoundingClientRect();
  return {name: e.dataset.check, x: Math.round(r.x), y: Math.round(r.y),
          w: Math.round(r.width), h: Math.round(r.height), text: (e.innerText || '').slice(0, 80)};
})"""


def fill(html, copy, base, out_dir):
    def sub(m):
        k = m.group(1)
        if k not in copy:
            return m.group(0)
        v = str(copy[k])
        if k.endswith("_img") and not re.match(r"^(https?|data|file):", v):
            # relative to the saved page, so the HTML holds no machine path
            v = os.path.relpath((base / v).resolve(), out_dir.resolve()).replace(os.sep, "/")
        return v
    out = re.sub(r"\{\{(\w+)\}\}", sub, html)
    left = sorted(set(re.findall(r"\{\{(\w+)\}\}", out)))
    return out, left


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("template")
    ap.add_argument("copy")
    ap.add_argument("--out", default="renders")
    ap.add_argument("--name", default="ad")
    ap.add_argument("--only", choices=list(SIZES))
    a = ap.parse_args()
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("Python Playwright is missing: pip install playwright && python -m playwright install chromium",
              file=sys.stderr)
        sys.exit(2)
    tpl = pathlib.Path(a.template)
    copy_path = pathlib.Path(a.copy)
    copy = json.loads(copy_path.read_text(encoding="utf-8"))
    out = pathlib.Path(a.out)
    html, left = fill(tpl.read_text(encoding="utf-8"), copy, copy_path.parent, out)
    if left:
        print(f"unfilled placeholders: {', '.join(left)}", file=sys.stderr)
        sys.exit(1)
    out.mkdir(parents=True, exist_ok=True)
    page_file = out / f"{a.name}.html"
    page_file.write_text(html, encoding="utf-8")
    status = 0
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for fmt, (w, h) in SIZES.items():
            if a.only and fmt != a.only:
                continue
            page = browser.new_page(viewport={"width": w, "height": h}, device_scale_factor=1)
            page.goto(page_file.resolve().as_uri())
            page.evaluate(f"document.body.classList.add('f-{fmt}')")
            page.evaluate("document.fonts.ready.then(() => true)")
            page.wait_for_load_state("networkidle")
            fam = page.evaluate("document.documentElement.dataset.font || ''")
            font = page.evaluate(FONT_PROBE, fam) if fam else {"family": None, "loaded": True}
            boxes = page.evaluate(BOXES)
            png = out / f"{a.name}-{fmt}.png"
            page.screenshot(path=str(png), clip={"x": 0, "y": 0, "width": w, "height": h})
            manifest = {"image": png.name, "format": fmt, "canvas": {"w": w, "h": h}, "font": font, "boxes": boxes}
            (out / f"{a.name}-{fmt}.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
            flag = "ok" if font["loaded"] else "FONT FELL BACK"
            print(f"{png}  {w}x{h}  font {font['family']}: {flag}  boxes: {len(boxes)}")
            if not font["loaded"]:
                status = 1
            page.close()
        browser.close()
    sys.exit(status)


if __name__ == "__main__":
    main()
