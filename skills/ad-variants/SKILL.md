---
name: ad-variants
description: Produces static ad creatives as a 9:16 and 4:5 pair from one HTML template and one copy file, renders them with a real browser, checks the font actually loaded, checks every text box against platform safe zones and crop lines, catches overlapping text, and builds a contact sheet for approval. Also gives the rules for video variants in both formats. Use when someone asks to "make the ad images", "render statics", "make a 9:16 and 4:5 version", "resize this ad for reels and feed", "check safe zones", "creative variants", or "contact sheet".
---

# Ad Variants

Most broken statics fail the same way: a headline under the reels caption, a fallback font nobody noticed, a fact line wrapped into the headline, a 9:16 file cropped to 4:5 that cuts the price. This skill renders both formats from one source and measures every box, so the check is a number, not a glance.

## Inputs

- A concept from `creative-brainstorm` with the hook, the fact line and the CTA.
- A copy file in JSON. Example: `examples/acme-coffee/creative/AC-C01.copy.json` with `fact`, `headline`, `sub`, `cta`, `product_img`, `font`, `bg`, `ink`, `accent`.
- A real product cutout (PNG with transparency). Never a generated product. In the shipped 4:5 layout the product box is 560 px high from x 640, so an image wider than 7:10 (width to height) runs past the right edge and the feed check fails; crop it or lower `--product-left-4x5` in the template. For scenes see `product-photoshoot-prompts`.

## Procedure

1. **Copy rules first.** One hard fact per creative, from the claims ledger. Headline under about 8 words. One CTA. Details in `references/copy-rules.md`.

   The shipped copy rules and the layout in `assets/template.html` are one example look. The whole look is the `:root` token block at the top of the template; how to fill it from a reference ad or a URL, and how to write your own copy rules: see `docs/build-your-own-canon.md` in the pack repo.
2. **Render the pair:**
   ```bash
   python3 scripts/render_pair.py assets/template.html examples/acme-coffee/creative/AC-C01.copy.json --out renders --name AC-C01
   ```
   It writes `AC-C01-9x16.png` (1080 x 1920), `AC-C01-4x5.png` (1080 x 1350) and a JSON manifest per file with every text box. It exits 1 if a placeholder stayed unfilled or the font fell back to a default (it compares the measured text width against a monospace fallback). Needs Playwright with Chromium.
3. **Check safe zones and overlaps:**
   ```bash
   python3 scripts/safe_zone_check.py renders/AC-C01-9x16.json --preset reels-9x16 --overlay
   python3 scripts/safe_zone_check.py renders/AC-C01-9x16.json --preset crop-4x5-from-9x16
   python3 scripts/safe_zone_check.py renders/AC-C01-4x5.json --preset feed-4x5
   ```
   Exit 1 means a box sits in a reserved band or two boxes overlap by more than 2 px. `--overlay` saves a copy with the bands in red for a human look. Presets and their sources: `references/formats-safe-zones.md`.
4. **Fix and re-render** until every check exits 0. Shorten copy before shrinking type.
5. **Contact sheet for approval:**
   ```bash
   python3 scripts/contact_sheet.py renders/*.png --out renders/contact-sheet.jpg
   ```
   The owner approves from the sheet. Overlay files are skipped unless `--include-zones`.
6. **Name files by cell ID:** `AC-C01-static-9x16.png`. The same ID goes into the ad name and `utm_content`.

## Video variants

- Shoot or edit for 9:16 first, with the subject and all text inside the tight zone (`tight-9x16` preset: 250 px top, 420 px bottom, 40 px left, 120 px right). Then a 4:5 cut loses only background.
- The product appears in the first 2 seconds. Burned-in captions for sound-off viewing.
- Export both formats; never let the platform auto-crop a 9:16 into feed.
- One idea per video; if the hook changes, it is a new cell.

## Rules

- AI may build the background or scene. It never redraws the product.
- Every number on the image is in the claims ledger as `verified`.
- Check the render, not the template. Fonts fail silently.

## Output

The PNG pair per concept, manifests, overlay previews, the contact sheet, and a list of check results with exit codes.
