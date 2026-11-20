#!/usr/bin/env python3
"""Turn a hand-kept log of competitor ads into the patterns worth acting on.

The Meta Ad Library shows every active ad and its start date, but not spend or results.
The one honest performance signal it gives is time: an ad still running after weeks is
probably paying for itself. This script reads a CSV you fill while browsing the library
and reports:
  - the longest-running ads (the likely winners) and how long they have run
  - the mix of formats, angles and offers across all logged ads, and among the long runners
  - how many show the product in the first 2 seconds and carry on-screen text
  - gaps: angles and formats competitors run that your concept file has none of

Subcommands:
  summary   python3 scan_summary.py summary library-log.csv --today 2026-04-20 [--ours concepts.json] [--min-days 21]
  url       python3 scan_summary.py url "oat milk" --country US
            prints Ad Library search URLs to open in a browser (keyword and page search)

CSV columns (header row required, extra columns ignored):
  advertiser, ad_id, format, angle, offer, hook, first_seen, active (yes/no),
  product_in_2s (yes/no), on_screen_text (yes/no), notes
first_seen is the "Started running on" date shown in the library, as YYYY-MM-DD.

Why no API fetch: the Ad Library API returns political and issue ads everywhere, and
commercial ads only for some regions. For most small brands a 30 minute manual pass
logged in this CSV gives more reliable data. Standard library only, no network.
Exit code 0 on success, 2 on bad input.
"""
import argparse
import csv
import json
import sys
import urllib.parse
from collections import Counter
from datetime import date

YES = {"yes", "y", "true", "1"}


def load(path):
    try:
        with open(path, newline="", encoding="utf-8-sig") as f:
            rows = list(csv.DictReader(f))
    except OSError as e:
        print(f"cannot read {path}: {e}", file=sys.stderr)
        sys.exit(2)
    need = {"advertiser", "format", "angle", "first_seen"}
    if rows and not need <= set(rows[0]):
        print(f"missing columns: {', '.join(sorted(need - set(rows[0])))}", file=sys.stderr)
        sys.exit(2)
    return rows


def mix(rows, key, top=6):
    c = Counter((r.get(key) or "unknown").strip().lower() for r in rows)
    n = sum(c.values())
    return ", ".join(f"{k} {v} ({100 * v / n:.0f}%)" for k, v in c.most_common(top))


def summary(a):
    rows = load(a.log)
    today = date.fromisoformat(a.today) if a.today else date.today()
    for r in rows:
        try:
            r["_days"] = (today - date.fromisoformat(r["first_seen"].strip())).days
        except ValueError:
            r["_days"] = None
    live = [r for r in rows if (r.get("active") or "yes").strip().lower() in YES]
    dated = sorted((r for r in live if r["_days"] is not None), key=lambda r: -r["_days"])
    long = [r for r in dated if r["_days"] >= a.min_days]
    advertisers = Counter(r["advertiser"] for r in rows)
    print(f"## Ad library scan, {len(rows)} ads from {len(advertisers)} advertisers (as of {today})\n")
    print(f"Active: {len(live)}. Running {a.min_days}+ days: {len(long)}.\n")
    print("### Longest runners (likely paying for themselves)\n")
    print("| Days | Advertiser | Format | Angle | Offer | Hook |\n|---|---|---|---|---|---|")
    for r in dated[:a.top]:
        print(f"| {r['_days']} | {r['advertiser']} | {r['format']} | {r['angle']} | {r.get('offer', '')} | {r.get('hook', '')} |")
    print("\n### Mix\n")
    for key in ("format", "angle", "offer"):
        print(f"- **{key.capitalize()}, all ads:** {mix(rows, key)}")
        if long:
            print(f"- **{key.capitalize()}, {a.min_days}+ day runners:** {mix(long, key)}")
    for key, label in (("product_in_2s", "product visible in the first 2 seconds"),
                       ("on_screen_text", "on-screen text")):
        if rows and key in rows[0]:
            yes = sum(1 for r in rows if (r.get(key) or "").strip().lower() in YES)
            yes_l = sum(1 for r in long if (r.get(key) or "").strip().lower() in YES)
            print(f"- **{label.capitalize()}:** {yes} of {len(rows)} ads"
                  + (f", {yes_l} of {len(long)} long runners" if long else ""))
    if a.ours:
        try:
            ours = json.load(open(a.ours, encoding="utf-8"))
        except (OSError, ValueError) as e:
            print(f"cannot read {a.ours}: {e}", file=sys.stderr)
            sys.exit(2)
        ours = ours.get("concepts", ours) if isinstance(ours, dict) else ours
        our_fmt = {str(c.get("format", "")).lower() for c in ours}
        our_ang = {str(c.get("angle", "")).lower() for c in ours}
        theirs_fmt = Counter(r["format"].strip().lower() for r in long or rows)
        theirs_ang = Counter(r["angle"].strip().lower() for r in long or rows)
        print("\n### Gaps against your concepts\n")
        gf = [f"{k} ({v})" for k, v in theirs_fmt.most_common() if k not in our_fmt]
        ga = [f"{k} ({v})" for k, v in theirs_ang.most_common() if k not in our_ang]
        print("- **Formats they run (exact label match, so keep one vocabulary) that you have no concept for:** " + (", ".join(gf) or "none"))
        print("- **Angles they run that you have no concept for:** " + (", ".join(ga) or "none"))
        print("\nA gap is a question, not an order: an angle nobody else uses may be open ground, "
              "and an angle everyone uses may be the price of entry.")
    print("\nRead the long runners as evidence of what survives, not proof of what converts. "
          "The library shows no spend and no results.")


def url(a):
    base = "https://www.facebook.com/ads/library/"
    q = {"active_status": "active", "ad_type": "all", "country": a.country,
         "q": a.query, "search_type": "keyword_unordered", "media_type": "all"}
    print(base + "?" + urllib.parse.urlencode(q))
    q["search_type"] = "keyword_exact_phrase"
    print(base + "?" + urllib.parse.urlencode(q))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("summary")
    s.add_argument("log")
    s.add_argument("--today", help="YYYY-MM-DD, default: today")
    s.add_argument("--ours", help="your concepts.json, to find gaps")
    s.add_argument("--min-days", type=int, default=21)
    s.add_argument("--top", type=int, default=5)
    u = sub.add_parser("url")
    u.add_argument("query")
    u.add_argument("--country", default="US")
    a = ap.parse_args()
    summary(a) if a.cmd == "summary" else url(a)


if __name__ == "__main__":
    main()
