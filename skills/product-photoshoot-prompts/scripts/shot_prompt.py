#!/usr/bin/env python3
"""Turn a product shot spec (JSON) into a prompt any image model can take.

The prompt is model-agnostic text in a fixed order (goal, product facts, subject and
action, composition, camera, light, brand cues, output, do-not-invent list). Three
renderings of the same content:
  plain       one paragraph block per field, for chat-style image models
  json        the same fields as a JSON object, for APIs and agents that want structure
  midjourney  one line plus an --ar flag

The spec always produces a scale sentence (real size against a reference object) and a
do-not-invent list, because image models resize products and redraw labels when they are
not told otherwise. If the spec says a reference photo exists, the prompt tells the model
to keep the product exactly as photographed.

Modes (pick with "mode" in the spec): packshot, lifestyle, in-hand, flat-lay,
hero-banner, ugc-selfie, macro-detail, seasonal, model-wearing, concept.

Usage:
  python3 shot_prompt.py spec.json
  python3 shot_prompt.py spec.json --format json
  python3 shot_prompt.py spec.json --format midjourney
  python3 shot_prompt.py --list-modes
  python3 shot_prompt.py spec.json --config ads-config.json

--config reads a JSON file (see templates/ads-config.example.json). Its shot_modes key,
{"mode-name": {"goal": "...", "composition": "..."}}, replaces the whole mode list above
with your own. Without it the ten modes above apply.

Standard library only, no network. Exit code 1 when a required field is missing.
"""
import argparse
import json
import sys

MODES = {
    "packshot": ("Clean product photo for a shop page or a static ad.",
                 "product alone, centred, seamless background, soft shadow under it"),
    "lifestyle": ("Product in the place and moment it is really used.",
                  "product in a real setting with signs of the use moment, product sharp, setting slightly soft"),
    "in-hand": ("Product held by a person, to show size and the use moment.",
                "one hand holding the product at a natural angle, face out of frame or out of focus"),
    "flat-lay": ("Top-down arrangement of the product with what goes with it.",
                 "overhead, product plus 3 to 5 related objects, generous negative space for text"),
    "hero-banner": ("Wide image with empty space for a headline.",
                    "product on one third of the frame, the other two thirds calm and empty for copy"),
    "ugc-selfie": ("Looks shot on a phone by a customer, for native-looking placements.",
                   "handheld phone framing, imperfect light, real home or street setting, no studio polish"),
    "macro-detail": ("Close-up of texture, material or one feature.",
                     "very close framing on one detail of the product, shallow depth of field"),
    "seasonal": ("Product inside a season or holiday scene.",
                 "seasonal props around the product, product still the clear subject"),
    "model-wearing": ("Product worn or used by a model.",
                      "one person wearing or using the product, product placement and fit visible"),
    "concept": ("Surreal or symbolic scene built around the product idea.",
                "a single clear visual metaphor, product recognisable and in its real proportions"),
}
ASPECTS = ["1:1", "4:5", "5:4", "3:4", "4:3", "2:3", "3:2", "9:16", "16:9"]
REQUIRED = ["product", "mode", "aspect"]


def load_modes(path):
    """Optional JSON config; shot_modes replaces MODES. Other keys are ignored."""
    try:
        with open(path, encoding="utf-8") as fh:
            cfg = json.load(fh)
    except (OSError, ValueError) as e:
        sys.exit(f"cannot read config {path}: {e}")
    if not isinstance(cfg, dict):
        sys.exit(f"cannot read config {path}: top level must be a JSON object")
    modes = cfg.get("shot_modes")
    if modes is None:
        return None
    if not isinstance(modes, dict) or not modes or not all(
            isinstance(m, dict) and isinstance(m.get("goal"), str) and isinstance(m.get("composition"), str)
            for m in modes.values()):
        sys.exit("config: shot_modes must map each mode name to {\"goal\": text, \"composition\": text}")
    return {k: (m["goal"], m["composition"]) for k, m in modes.items()}


def build(spec):
    missing = [k for k in REQUIRED if not spec.get(k)]
    if missing:
        sys.exit(f"spec is missing: {', '.join(missing)}")
    mode = spec["mode"]
    if mode not in MODES:
        sys.exit(f"unknown mode '{mode}'. Known: {', '.join(MODES)}")
    if spec["aspect"] not in ASPECTS:
        print(f"warning: aspect {spec['aspect']} is unusual; common ones are {', '.join(ASPECTS)}", file=sys.stderr)
    p = spec["product"]
    goal, default_comp = MODES[mode]
    size = p.get("size")
    ref_obj = p.get("scale_reference")
    scale = None
    if size:
        scale = f"The {p.get('name', 'product')} is {size} in real life"
        scale += f", about the size of {ref_obj}." if ref_obj else "."
        scale += " Keep that size relative to hands, furniture and other objects."
    dni = ["extra products or variants that do not exist", "changed label text, logo or colours",
           "new features, parts or packaging", "text or watermarks the spec did not ask for"]
    dni += spec.get("do_not_invent", [])
    if p.get("reference_photo"):
        product_line = (f"Use the attached reference photo of the {p.get('name', 'product')} as the exact product. "
                        "Do not redraw, restyle or 'improve' it; place it in the scene as photographed.")
    else:
        product_line = (f"{p.get('name', 'The product')}: {p.get('description', '')}".strip()
                        + (" Label text, exactly: \"" + p["label_text"] + "\"." if p.get("label_text") else ""))
    fields = {
        "goal": spec.get("goal") or goal,
        "audience_situation": spec.get("situation", ""),
        "product": product_line,
        "scale": scale or "",
        "subject_and_action": spec.get("subject", ""),
        "composition": spec.get("composition") or default_comp,
        "camera": spec.get("camera", "50mm look, eye level, sharp focus on the product"),
        "light_and_setting": spec.get("light", "soft natural window light") + (
            "; " + spec["setting"] if spec.get("setting") else ""),
        "brand_cues": spec.get("brand_cues", ""),
        "output": f"aspect ratio {spec['aspect']}" + (f", for {spec['placement']}" if spec.get("placement") else "")
                  + (f", keep the area {spec['keep_clear']} free of important detail" if spec.get("keep_clear") else ""),
        "do_not_invent": dni,
        "illustration_status": spec.get("illustration_status",
                                        "Mark as AI-generated scene if any claim depends on what the image shows."),
    }
    return fields


def render(fields, fmt, aspect):
    if fmt == "json":
        return json.dumps(fields, indent=2, ensure_ascii=False)
    if fmt == "midjourney":
        keep = [fields["subject_and_action"], fields["product"], fields["scale"], fields["composition"],
                fields["camera"], fields["light_and_setting"], fields["brand_cues"]]
        text = ", ".join(s.rstrip(".") for s in keep if s)
        return f"{text} --ar {aspect} --no {', '.join(fields['do_not_invent'][:4])}"
    out = []
    for k, v in fields.items():
        if not v:
            continue
        label = k.replace("_", " ").capitalize()
        if isinstance(v, list):
            out.append(f"{label}: " + "; ".join(v) + ".")
        else:
            out.append(f"{label}: {v}")
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("spec", nargs="?", help="shot spec JSON")
    ap.add_argument("--format", choices=["plain", "json", "midjourney"], default="plain")
    ap.add_argument("--list-modes", action="store_true")
    ap.add_argument("--config", help="JSON config; its shot_modes key replaces the built-in modes")
    a = ap.parse_args()
    if a.config:
        modes = load_modes(a.config)
        if modes:
            global MODES
            MODES = modes
    if a.list_modes:
        for k, (g, c) in MODES.items():
            print(f"{k:14} {g}")
        return
    if not a.spec:
        ap.error("spec is required")
    try:
        spec = json.load(open(a.spec, encoding="utf-8"))
    except (OSError, ValueError) as e:
        sys.exit(f"cannot read spec: {e}")
    shots = spec if isinstance(spec, list) else [spec]
    for i, s in enumerate(shots):
        if len(shots) > 1:
            print(f"### Shot {i + 1}: {s.get('mode')} {s.get('aspect')}\n")
        print(render(build(s), a.format, s.get("aspect")))
        print()


if __name__ == "__main__":
    main()
