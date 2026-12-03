# Shot modes

> Shipped example. Replace with your own: see docs/build-your-own-canon.md in the pack repo.
> The goal and composition the script uses come from `shot_modes` in a JSON config passed with `--config` (`templates/ads-config.example.json`); the table below describes the defaults.

| Mode | Use it for | Composition default | Watch out for |
|---|---|---|---|
| `packshot` | Shop page, clean static ad | Product centred, plain or gradient background, soft shadow | Model "fixing" the label or the shape |
| `lifestyle` | Feed ads that sell the situation | Product in the real place of use, people partly in frame | Product too small to read |
| `in-hand` | Showing size and the moment of use | One hand, product at natural distance | Hands with wrong finger count; scale drift |
| `flat-lay` | Bundles, contents, "what you get" | Top-down, items on a grid with breathing room | Invented extra items |
| `hero-banner` | Website hero, wide ads | Product off-centre, large empty area for text | Text area too busy |
| `ugc-selfie` | Native-looking placements | Phone camera look, imperfect light, real home | Looking too polished to be native |
| `macro-detail` | Texture, material, one feature | Tight crop, shallow depth | Invented texture. Prefer a real photo |
| `seasonal` | Holidays and seasons | Product inside a seasonal set | Cliche props that hide the product |
| `model-wearing` | Apparel, accessories | Model wearing or using it, product in focus | Fit or fabric changed |
| `concept` | Scroll-stopping metaphors | Surreal scene that carries one idea | Idea needs explaining |

## Fields the script reads

`mode`, `aspect`, `placement`, `goal`, `situation`, `subject`, `light`, `setting`, `brand_cues`, `keep_clear`, `do_not_invent` (list), and `product` with `name`, `description`, `label_text`, `size`, `scale_reference`, `reference_photo`.

## The scale sentence

Every prompt says the real size and compares it to an everyday object: "The bag is 20 cm tall and 13 cm wide, about the size of a paperback book standing up." Models get scale wrong far less often with a comparison object than with numbers alone.
