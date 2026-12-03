#!/usr/bin/env python3
"""Read an ad-level results export and say, per ad: not tested yet, kill, watch, keep or winner.

Input: a CSV exported from the ads manager at ad level. Daily rows (a date column) are
best, because they allow the fatigue check; one row per ad also works. Columns are
guessed from the header (ad name, spend, impressions, clicks, purchases, frequency, date)
and printed so you can check them; override with --<role>-col.

Standard library only, no network.

Verdict per ad, with T = --target-cpa:
  not tested yet  spend under 1 x T. Too early to say anything.
  kill            0 purchases after --kill-at x T spend (default 2.5), or CPA above 2.5 x T
                  with 3 or more purchases.
  winner          CPA at or under T with 3 or more purchases. Iterate on it.
  keep            CPA at or under 1.5 x T.
  watch           everything else.

Account checks:
  - spend concentration: if one ad takes 90% or more of the spend, the others are untested,
    not losers.
  - unmapped spend: ads whose name has no cell ID (pattern --cell-pattern), or a cell ID that
    is not in --plan. Spend you cannot map to a test cell teaches nothing.
  - fatigue hypothesis: frequency up 0.2 or more, CTR down 15% or more and CPA up, first 3 days
    against last 3 days.
    A hypothesis to check, not a verdict.
  - denominator: real orders from your shop export (--orders) against purchases the ad
    account claims over the same dates. Ad platforms count conversions they touched,
    the shop counts orders. The gap is what attribution cannot see.

Usage:
  python3 readout.py ads-export.csv --target-cpa 25
  python3 readout.py ads-export.csv --target-cpa 25 --plan cells.txt --orders orders.csv
  python3 readout.py ads-export.csv --target-cpa 25 --json
  python3 readout.py ads-export.csv --target-cpa 25 --config ads-config.json

--config reads a JSON file (see templates/ads-config.example.json) with your own kill_at,
kill_cpa_multiple, winner_min_purchases, keep_cpa_multiple, fatigue_freq_up and
fatigue_ctr_ratio. An explicit --kill-at wins over the config; the config wins over the
defaults named above.

Exit code 0 on success, 2 on unreadable input.
"""
import argparse
import csv
import json
import re
import sys
from collections import defaultdict
from datetime import datetime

ROLES = {
    "ad": ["adname", "ad", "name", "creativename"],
    "date": ["date", "day", "reportingstarts", "datestart", "reportingstart"],
    "spend": ["spend", "amountspent", "amountspentusd", "amountspenteur", "cost"],
    "impressions": ["impressions", "imps"],
    "clicks": ["linkclicks", "clicks", "outboundclicks", "clicksall"],
    "purchases": ["purchases", "results", "websitepurchases", "conversions", "purchase"],
    "frequency": ["frequency", "freq"],
}
ORDER_TIME = ["createdat", "orderdate", "date", "processedat", "paidat", "created", "time"]
DEFAULTS = {"kill_at": 2.5, "kill_cpa_multiple": 2.5, "winner_min_purchases": 3,
            "keep_cpa_multiple": 1.5, "fatigue_freq_up": 0.2, "fatigue_ctr_ratio": 0.85}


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


def settings(cfg):
    out = dict(DEFAULTS)
    for k in DEFAULTS:
        v = cfg.get(k)
        if isinstance(v, (int, float)) and not isinstance(v, bool) and v > 0:
            out[k] = v
    return out


def squash(s):
    return re.sub(r"[^a-z0-9]", "", (s or "").lower())


def guess(header, names, forced=None):
    if forced:
        return forced
    sq = {squash(h): h for h in header}
    for n in names:
        if n in sq:
            return sq[n]
    for n in names:
        for k, h in sq.items():
            if k.startswith(n):
                return h
    return None


def num(v):
    v = (v or "").replace(",", "").replace("%", "").strip()
    try:
        return float(v)
    except ValueError:
        return 0.0


def day(v):
    v = (v or "").strip()[:10]
    for f in ("%Y-%m-%d", "%d.%m.%Y", "%m/%d/%Y", "%d/%m/%Y"):
        try:
            return datetime.strptime(v, f).date()
        except ValueError:
            pass
    return None


def verdict(spend, purch, t, kill_at, rules=DEFAULTS):
    cpa = spend / purch if purch else None
    min_p = rules["winner_min_purchases"]
    if spend < t:
        return "not tested yet"
    if purch == 0 and spend >= kill_at * t:
        return "kill"
    if purch >= min_p and cpa > rules["kill_cpa_multiple"] * t:
        return "kill"
    if purch >= min_p and cpa <= t:
        return "winner"
    if cpa is not None and cpa <= rules["keep_cpa_multiple"] * t:
        return "keep"
    return "watch"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("export", help="ad-level CSV export")
    ap.add_argument("--target-cpa", type=float, required=True)
    ap.add_argument("--kill-at", type=float, default=None, help="CPAs spent with 0 purchases before kill (2.5)")
    ap.add_argument("--config", help="JSON config with your own thresholds")
    ap.add_argument("--cell-pattern", default=r"[A-Za-z0-9]+-C\d+",
                    help=r"regex that finds the cell ID in an ad name (default [A-Za-z0-9]+-C\d+)")
    ap.add_argument("--plan", help="text file of planned cell IDs, one per line")
    ap.add_argument("--orders", help="shop order export CSV for the denominator check")
    ap.add_argument("--order-time-col", help="timestamp column in the order export")
    for r in ROLES:
        ap.add_argument(f"--{r}-col", dest=f"{r}_col")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    rules = settings(load_config(a.config))
    if a.kill_at is None:
        a.kill_at = rules["kill_at"]

    try:
        rows = list(csv.DictReader(open(a.export, newline="", encoding="utf-8-sig")))
    except OSError as e:
        print(e, file=sys.stderr)
        sys.exit(2)
    if not rows:
        print("export has no rows", file=sys.stderr)
        sys.exit(2)
    header = list(rows[0])
    cols = {r: guess(header, n, getattr(a, f"{r}_col")) for r, n in ROLES.items()}
    if not cols["ad"] or not cols["spend"]:
        print(f"need ad name and spend columns; header: {header}", file=sys.stderr)
        sys.exit(2)

    ads = defaultdict(lambda: {"spend": 0.0, "imps": 0.0, "clicks": 0.0, "purch": 0.0, "days": {}})
    dates = []
    for r in rows:
        name = (r.get(cols["ad"]) or "").strip()
        if not name:
            continue
        x = ads[name]
        s, i = num(r.get(cols["spend"])), num(r.get(cols["impressions"])) if cols["impressions"] else 0
        c = num(r.get(cols["clicks"])) if cols["clicks"] else 0
        p = num(r.get(cols["purchases"])) if cols["purchases"] else 0
        x["spend"] += s
        x["imps"] += i
        x["clicks"] += c
        x["purch"] += p
        d = day(r.get(cols["date"])) if cols["date"] else None
        if d:
            dates.append(d)
            f = num(r.get(cols["frequency"])) if cols["frequency"] else 0
            x["days"][d] = {"spend": s, "imps": i, "clicks": c, "purch": p, "freq": f}

    t = a.target_cpa
    total = sum(x["spend"] for x in ads.values()) or 1
    pat = re.compile(a.cell_pattern)
    planned = None
    if a.plan:
        planned = {l.strip() for l in open(a.plan, encoding="utf-8") if l.strip()}
    report, unmapped, fatigue = [], [], []
    for name, x in sorted(ads.items(), key=lambda kv: -kv[1]["spend"]):
        m = pat.search(name)
        cell = m.group(0) if m else None
        if not cell or (planned is not None and cell not in planned):
            unmapped.append((name, x["spend"]))
        cpa = x["spend"] / x["purch"] if x["purch"] else None
        ctr = 100 * x["clicks"] / x["imps"] if x["imps"] else None
        report.append({"ad": name, "cell": cell, "spend": round(x["spend"], 2),
                       "share": round(100 * x["spend"] / total, 1), "purchases": int(x["purch"]),
                       "cpa": round(cpa, 2) if cpa else None, "ctr": round(ctr, 2) if ctr else None,
                       "verdict": verdict(x["spend"], x["purch"], t, a.kill_at, rules)})
        ds = sorted(x["days"])
        if len(ds) >= 6:
            def agg(keys):
                s = sum(x["days"][k]["spend"] for k in keys)
                i = sum(x["days"][k]["imps"] for k in keys)
                c = sum(x["days"][k]["clicks"] for k in keys)
                p = sum(x["days"][k]["purch"] for k in keys)
                fr = sum(x["days"][k]["freq"] for k in keys) / len(keys)
                return {"ctr": c / i if i else 0, "cpa": s / p if p else float("inf"), "freq": fr}
            first, last = agg(ds[:3]), agg(ds[-3:])
            if (last["freq"] >= first["freq"] + rules["fatigue_freq_up"]
                    and last["ctr"] < rules["fatigue_ctr_ratio"] * first["ctr"]
                    and last["cpa"] > first["cpa"]):
                fatigue.append({"ad": name, "freq": (round(first["freq"], 2), round(last["freq"], 2)),
                                "ctr": (round(100 * first["ctr"], 2), round(100 * last["ctr"], 2))})

    top = report[0] if report else None
    concentration = top["share"] if top else 0
    denom = None
    if a.orders and dates:
        orows = list(csv.DictReader(open(a.orders, newline="", encoding="utf-8-sig")))
        oh = list(orows[0]) if orows else []
        oc = guess(oh, ORDER_TIME, a.order_time_col)
        lo, hi = min(dates), max(dates)
        n = sum(1 for r in orows if oc and (lambda d: d and lo <= d <= hi)(day(r.get(oc))))
        claimed = int(sum(x["purch"] for x in ads.values()))
        denom = {"from": str(lo), "to": str(hi), "shop_orders": n, "ad_account_purchases": claimed,
                 "claimed_share": round(100 * claimed / n, 1) if n else None}

    if a.json:
        print(json.dumps({"columns": cols, "ads": report, "unmapped": unmapped, "fatigue": fatigue,
                          "top_share": concentration, "denominator": denom}, indent=2, default=str))
        return

    print("<!-- columns: " + ", ".join(f"{k}={v}" for k, v in cols.items() if v) + " -->")
    print(f"## Results readout (target CPA {t:g})\n")
    print("| Ad | Spend | Share | Purchases | CPA | CTR % | Verdict |")
    print("|---|---|---|---|---|---|---|")
    for r in report:
        print(f"| {r['ad']} | {r['spend']:.2f} | {r['share']}% | {r['purchases']} | "
              f"{r['cpa'] if r['cpa'] else '-'} | {r['ctr'] if r['ctr'] else '-'} | **{r['verdict']}** |")
    print()
    if concentration >= 90:
        print(f"- {top['ad']} took {concentration}% of spend. The other ads are untested, not losers. "
              "Move them to their own ad set if they matter.")
    elif concentration >= 60:
        print(f"- {top['ad']} took {concentration}% of spend. Delivery picked a favourite early; "
              "read low-spend ads as 'not tested yet'.")
    um = sum(s for _, s in unmapped)
    if unmapped:
        print(f"- Unmapped spend {um:.2f} ({100 * um / total:.0f}%): " +
              ", ".join(n for n, _ in unmapped) + ". Name every ad with its cell ID before launch.")
    for f in fatigue:
        print(f"- Fatigue hypothesis, {f['ad']}: frequency {f['freq'][0]} -> {f['freq'][1]}, "
              f"CTR {f['ctr'][0]}% -> {f['ctr'][1]}%, CPA up. Fix order: new format first, then a new angle.")
    if denom:
        share = denom["claimed_share"]
        print(f"- Denominator {denom['from']} to {denom['to']}: shop recorded {denom['shop_orders']} orders, "
              f"the ad account claims {denom['ad_account_purchases']} purchases"
              + (f" ({share}% of all orders)." if share is not None else "."))
        if share is not None and share > 70:
            print("  The ad account claims most of your orders. Some of them would have happened anyway; "
                  "run a pause test (ads-incrementality-check) before scaling.")
    print("\nPurchases can arrive about 72 hours late. Rerun this on day 4 before acting on day-1 numbers.")


if __name__ == "__main__":
    main()
