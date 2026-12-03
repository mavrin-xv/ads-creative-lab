---
name: product-photoshoot-prompts
description: Writes model-agnostic image prompts for product photoshoots from a short shot spec, across ten modes (packshot, lifestyle, in-hand, flat-lay, hero banner, UGC selfie, macro detail, seasonal, model wearing, concept). Every prompt states the real size with a scale reference, keeps the product exactly as photographed, lists what must not be invented and reserves empty space for text. Outputs plain text, JSON or a Midjourney-style line. Use when someone asks for "product photos", "photoshoot prompts", "lifestyle shots for ads", "AI product images", "a scene for our product", "packshot", or "image prompts for my store".
---

# Product Photoshoot Prompts

Generated product images go wrong in three ways: the product changes (new label, bigger portion, extra buttons), the scale is off (a mug the size of a bucket), and there is no room left for the headline. Image models follow a spec better than a vibe. This skill turns a short JSON spec into a prompt that pins those three things, for any image model.

## Procedure

1. **Pick a mode.** `python3 scripts/shot_prompt.py --list-modes` prints all ten with their use. Mode details and when each one fits: `references/modes.md`.

   The ten modes are a shipped example set. To replace them with modes from your own best product shots, put them under `shot_modes` in a JSON config (copy `templates/ads-config.example.json`) and pass `--config`; see `docs/build-your-own-canon.md` in the pack repo.
2. **Write the spec** as JSON, one object per shot. Copy `examples/acme-coffee/shot-specs.json`. Required: `mode`, `aspect`, `product.name`, `product.description`, `product.size`, `product.scale_reference`. Strongly advised: `reference_photo: true` when you will attach a real product photo, `do_not_invent`, `keep_clear` for text space.
3. **Generate the prompts:**
   ```bash
   python3 scripts/shot_prompt.py shot-specs.json
   python3 scripts/shot_prompt.py shot-specs.json --format json
   python3 scripts/shot_prompt.py shot-specs.json --format midjourney
   ```
   Sample output: `examples/acme-coffee/outputs/shot-prompts.md`.
4. **Attach the real product photo** in the image tool whenever it accepts a reference. With a reference, the prompt tells the model to keep the product exactly as photographed; without one, it marks the result as an illustration that cannot be shown as the real product.
5. **Review every result against the product:** label text, colour, shape, size relative to the scale reference, count. Reject anything that changed. Close-ups (`macro-detail`) are real photos when they will sell texture or portion.
6. **Composite when in doubt:** generate the scene empty, then place the real cutout in `ad-variants`.

## Rules

- The scene may be invented. The product may not.
- No other brands, logos or readable text besides the product label.
- People shown are clearly generic. Never a look-alike of a real person.
- Label any image that is an illustration, not a photo of the real product, before it goes into an ad.
- Prompts carry no model-specific magic words by default; the Midjourney format only adds the aspect flag.

## Output

One prompt per shot, the review checklist, and a note per shot: `real-product composite`, `reference-based` or `illustration`.

## Credit

The mode taxonomy is inspired by product-photoshoot workflows in commercial image tools. No text was copied.
