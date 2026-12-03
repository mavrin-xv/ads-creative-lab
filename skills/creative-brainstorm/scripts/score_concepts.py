#!/usr/bin/env python3
"""Gate, score and de-duplicate a batch of ad concepts before anyone renders them.

Input is a JSON file: a list of concept objects (see templates/concepts.example.json in
the repo, or examples/acme-coffee/concepts.json). Standard library only, no network.

What it does, in order:
  1. Hard gates. A concept that fails one is out, whatever its score:
     product has a role, the claim is provable (proof_status is not do_not_use),
     not copied from a competitor, the proof can be produced, the CTA matches the
     landing page, a segment is named, the format is a real placement format.
  2. Weighted score out of 100 from the 0-5 ratings the model (or you) filled in:
     relevance 20, proof 20, clarity 15, distinct 15, brand link 10, hook 10, feasible 10.
     The score ranks ideas inside one batch. It does not predict ROAS.
  3. Novelty. Two concepts with the same motive, belief shift, story mechanism and
     proof are one concept. Sharing three of the four makes it an iteration, not a new idea.
     With --bank, every concept is also compared against concepts you already ran.
  4. Portfolio warnings: at least 4 formats and 3 motives, one native-looking piece,
     one proof piece, the new / iteration / wildcard split near 40/40/20, and no two
     hooks that open with the same three words.

Usage:
  python3 score_concepts.py concepts.json
  python3 score_concepts.py concepts.json --bank concept-bank.json --top 6
  python3 score_concepts.py concepts.json --json > scored.json
  python3 score_concepts.py concepts.json --config ads-config.json

--config reads a JSON file (see templates/ads-config.example.json) with your own
score_weights, novelty_keys, min_formats and min_motives. Without it the numbers above apply.

Exit code: 0 when at least one concept passes the gates, 1 when none does, 2 on bad input.
"""
import argparse
import json
import re
import sys
from collections import Counter

WEIGHTS = {"relevance": 20, "proof": 20, "clarity": 15, "distinct": 15,
           "brand_link": 10, "hook": 10, "feasible": 10}
FORMATS = {"static", "carousel", "ugc", "founder", "demo", "testimonial", "native", "meme",
           "comparison", "unboxing", "street-interview", "motion", "slideshow", "podcast-clip",
           "before-after", "listicle", "review-screenshot", "video"}
NOVELTY_KEYS = ["motive", "belief_shift", "mechanism", "proof"]
MIN_FORMATS = 4
MIN_MOTIVES = 3


def load_config(path):
    """Optional JSON config (templates/ads-config.example.json). Unknown keys are ignored."""
    if not path:
        return {}
    try:
        with open(path, encoding="utf-8") as fh:
            cfg = json.load(fh)
    except (OSError, ValueError) as e:
        print(f"cannot read config {path}: {e}", file=sys.stderr)
        sys.exit(2)
    if not isinstance(cfg, dict):
        print(f"cannot read config {path}: top level must be a JSON object", file=sys.stderr)
        sys.exit(2)
    return cfg


def norm(s):
    return re.sub(r"[^a-z0-9 ]", "", str(s or "").lower()).strip()


def first_words(s, n=3):
    return " ".join(norm(s).split()[:n])


def gates(c):
    fails = []
    if str(c.get("product_role", "")).lower() in ("", "absent", "none"):
        fails.append("product has no role in the ad")
    if str(c.get("proof_status", "")).lower() == "do_not_use":
        fails.append("claim is marked do_not_use in the claims ledger")
    if not c.get("proof"):
        fails.append("no proof named")
    if c.get("copied"):
        fails.append("copies a competitor ad")
    if c.get("producible") is False:
        fails.append("the proof or shot cannot be produced with what you have")
    if c.get("landing_match") is False:
        fails.append("CTA promises something the landing page does not show")
    if not c.get("segment"):
        fails.append("no segment named")
    fmt = norm(c.get("format")).replace(" ", "-")
    if fmt not in FORMATS:
        fails.append(f"unknown format '{c.get('format')}'")
    return fails


def score(c):
    r = c.get("ratings") or {}
    total, missing = 0.0, []
    for k, w in WEIGHTS.items():
        v = r.get(k)
        if v is None:
            missing.append(k)
            continue
        v = max(0, min(5, float(v)))
        total += v / 5 * w
    return round(total, 1), missing


def overlap(a, b):
    return sum(1 for k in NOVELTY_KEYS if norm(a.get(k)) and norm(a.get(k)) == norm(b.get(k)))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("concepts", help="JSON list of concepts")
    ap.add_argument("--bank", help="JSON list of concepts already run (same fields)")
    ap.add_argument("--top", type=int, default=0, help="only print the best N that pass the gates")
    ap.add_argument("--json", action="store_true", help="print machine-readable results")
    ap.add_argument("--config", help="JSON config with your own weights and portfolio minimums")
    a = ap.parse_args()
    global WEIGHTS, NOVELTY_KEYS
    cfg = load_config(a.config)
    w = cfg.get("score_weights")
    if isinstance(w, dict) and w:
        if not all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in w.values()):
            print("config: score_weights must map rating names to numbers", file=sys.stderr)
            sys.exit(2)
        WEIGHTS = dict(w)
    nk = cfg.get("novelty_keys")
    if isinstance(nk, list) and len(nk) >= 2:
        NOVELTY_KEYS = [str(k) for k in nk]
    def minimum(key, default):
        v = cfg.get(key)
        return v if isinstance(v, (int, float)) and not isinstance(v, bool) else default
    min_formats = minimum("min_formats", MIN_FORMATS)
    min_motives = minimum("min_motives", MIN_MOTIVES)
    same, near = len(NOVELTY_KEYS), len(NOVELTY_KEYS) - 1
    try:
        concepts = json.load(open(a.concepts, encoding="utf-8"))
        bank = json.load(open(a.bank, encoding="utf-8")) if a.bank else []
    except (OSError, ValueError) as e:
        print(f"cannot read input: {e}", file=sys.stderr)
        sys.exit(2)
    if not isinstance(concepts, list) or not concepts:
        print("concepts file must be a non-empty JSON list", file=sys.stderr)
        sys.exit(2)

    results = []
    for i, c in enumerate(concepts):
        cid = c.get("id") or f"#{i + 1}"
        s, missing = score(c)
        dup_of, variant_of = [], []
        for j, o in enumerate(concepts):
            if j == i:
                continue
            ov = overlap(c, o)
            if ov == same:
                dup_of.append(o.get("id") or f"#{j + 1}")
            elif ov == near:
                variant_of.append(o.get("id") or f"#{j + 1}")
        bank_hits = [b.get("id", "?") for b in bank if overlap(c, b) >= near]
        results.append({"id": cid, "title": c.get("title", ""), "format": c.get("format", ""),
                        "motive": c.get("motive", ""), "bucket": c.get("bucket", ""),
                        "score": s, "missing_ratings": missing, "gate_fails": gates(c),
                        "duplicate_of": dup_of, "variant_of": variant_of, "already_ran": bank_hits,
                        "hook": c.get("hook", ""), "why_lose": c.get("why_lose", ""),
                        "proof_status": c.get("proof_status", "")})

    passed = sorted([r for r in results if not r["gate_fails"]], key=lambda r: -r["score"])
    failed = [r for r in results if r["gate_fails"]]

    warnings = []
    fmts = Counter(norm(r["format"]) for r in passed)
    motives = Counter(norm(r["motive"]) for r in passed)
    if len(fmts) < min_formats:
        warnings.append(f"only {len(fmts)} formats among passing concepts (want {min_formats} or more)")
    if len(motives) < min_motives:
        warnings.append(f"only {len(motives)} motives among passing concepts (want {min_motives} or more)")
    if not any(norm(r["format"]) in ("native", "meme", "ugc", "review-screenshot") for r in passed):
        warnings.append("no native-looking piece (ugc, native, meme or review screenshot)")
    if not any(norm(r["format"]) in ("testimonial", "demo", "before-after", "comparison", "review-screenshot")
               for r in passed):
        warnings.append("no proof piece (demo, testimonial, before-after, comparison)")
    buckets = Counter(norm(r["bucket"]) for r in passed if r["bucket"])
    if buckets:
        n = sum(buckets.values())
        split = {b: round(100 * buckets.get(b, 0) / n) for b in ("new", "iteration", "wildcard")}
        if abs(split["new"] - 40) > 20 or abs(split["iteration"] - 40) > 20 or split["wildcard"] > 40:
            warnings.append(f"bucket split new/iteration/wildcard = {split['new']}/{split['iteration']}/"
                            f"{split['wildcard']} (aim near 40/40/20)")
    openers = Counter(first_words(r["hook"]) for r in passed if r["hook"])
    for w, n in openers.items():
        if n > 1 and w:
            warnings.append(f"{n} hooks open with the same three words: '{w}'")
    for r in passed:
        if r["proof_status"] == "needs_verification":
            warnings.append(f"{r['id']}: claim still needs_verification; verify before render")
        if r["missing_ratings"]:
            warnings.append(f"{r['id']}: missing ratings {', '.join(r['missing_ratings'])} (scored as 0)")
        if not r["why_lose"]:
            warnings.append(f"{r['id']}: no 'why will it lose?' answer written")

    if a.json:
        json.dump({"passed": passed, "failed": failed, "warnings": warnings}, sys.stdout, indent=2)
        print()
        sys.exit(0 if passed else 1)

    show = passed[: a.top] if a.top else passed
    print(f"## Concept scorecard ({len(passed)} pass, {len(failed)} fail the gates)\n")
    print("| Rank | ID | Format | Motive | Score | Novelty |")
    print("|---|---|---|---|---|---|")
    for k, r in enumerate(show, 1):
        nov = []
        if r["duplicate_of"]:
            nov.append("same concept as " + ", ".join(r["duplicate_of"]))
        if r["variant_of"]:
            nov.append("iteration of " + ", ".join(r["variant_of"]))
        if r["already_ran"]:
            nov.append("already ran: " + ", ".join(r["already_ran"]))
        print(f"| {k} | {r['id']} | {r['format']} | {r['motive']} | {r['score']} | {'; '.join(nov) or 'new'} |")
    if failed:
        print("\n### Out at the gates\n")
        for r in failed:
            print(f"- **{r['id']}**: " + "; ".join(r["gate_fails"]))
    if warnings:
        print("\n### Portfolio warnings\n")
        for w in warnings:
            print(f"- {w}")
    print("\nScores rank this batch only. They are not a forecast of results.")
    sys.exit(0 if passed else 1)


if __name__ == "__main__":
    main()
