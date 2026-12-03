#!/usr/bin/env python3
"""Check that a creative test can afford to give an answer before you launch it.

Standard library only, no network. All money in one currency, any currency.

Rules used (credited in the repo README):
  - Minimum test budget = cells x 2 x target CPA. Below that, most cells never get
    enough purchases to tell anything.
  - Expected purchases per cell = spend per cell / CPA.
  - If a cell's true CPA were on target, the chance of seeing zero purchases after
    spending k x CPA is about exp(-k) (Poisson). Zero purchases at 1 CPA is normal (37%),
    at 2.5 CPA it is rare (8%), at 3 CPA it is about 5%.
  - Live ads per ad set by daily budget: under 50 -> 3 to 6 live, 2 to 3 new concepts every
    two weeks; 50 to 150 -> 6 to 10 live, 3 to 5 new a week; above 150 -> weekly launches.
  - Purchases can show up in the ad account about 72 hours late. Do not judge a day-1 cell.

Usage:
  python3 test_budget.py --cells 4 --cpa 25 --daily 60
  python3 test_budget.py --cells 6 --cpa 40 --daily 80 --days 10 --kill-at 2.5
  python3 test_budget.py --cells 4 --cpa 25 --daily 60 --json
  python3 test_budget.py --cells 4 --cpa 25 --daily 60 --config ads-config.json

--config reads a JSON file (see templates/ads-config.example.json) with your own kill_at,
test_days, winner_min_purchases and min_budget_cpas_per_cell. An explicit --days or
--kill-at wins over the config; the config wins over the defaults named above.

Exit code: 0 when the plan can reach the minimum budget inside --days, 1 when it cannot.
"""
import argparse
import json
import math
import sys

DEFAULTS = {"kill_at": 2.5, "test_days": 14, "winner_min_purchases": 3, "min_budget_cpas_per_cell": 2}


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


def band(daily):
    if daily < 50:
        return "3 to 6 live ads per ad set; add 2 to 3 new concepts every two weeks"
    if daily <= 150:
        return "6 to 10 live ads per ad set; add 3 to 5 new concepts a week"
    return "weekly launches, 20 or more live ads across the account"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--cells", type=int, required=True, help="number of test cells (concepts or variants)")
    ap.add_argument("--cpa", type=float, required=True, help="target cost per purchase")
    ap.add_argument("--daily", type=float, required=True, help="daily budget for the whole test")
    ap.add_argument("--days", type=int, default=None, help="longest you are willing to run the test (14)")
    ap.add_argument("--kill-at", type=float, default=None, help="kill a cell at this many CPAs with 0 purchases (2.5)")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--config", help="JSON config with your own thresholds")
    a = ap.parse_args()
    cfg = load_config(a.config)
    rules = dict(DEFAULTS)
    for k in DEFAULTS:
        v = cfg.get(k)
        if isinstance(v, (int, float)) and not isinstance(v, bool) and v > 0:
            rules[k] = v
    if a.days is None:
        a.days = int(rules["test_days"])
    if a.kill_at is None:
        a.kill_at = rules["kill_at"]
    per = rules["min_budget_cpas_per_cell"]
    min_p = rules["winner_min_purchases"]
    if a.cells < 1 or a.cpa <= 0 or a.daily <= 0:
        ap.error("cells, cpa and daily must be positive")

    min_budget = a.cells * per * a.cpa
    days_needed = math.ceil(min_budget / a.daily)
    spend_in_window = a.daily * a.days
    per_cell = spend_in_window / a.cells
    expected = per_cell / a.cpa
    p_zero_kill = math.exp(-a.kill_at)
    p_zero_cell = math.exp(-expected)
    ok = days_needed <= a.days
    out = {
        "min_budget": round(min_budget, 2), "days_needed": days_needed, "window_days": a.days,
        "spend_in_window": round(spend_in_window, 2), "spend_per_cell": round(per_cell, 2),
        "expected_purchases_per_cell": round(expected, 1),
        "p_zero_if_on_target_at_kill_point": round(p_zero_kill, 3),
        "p_zero_if_on_target_whole_window": round(p_zero_cell, 3),
        "kill_rule": f"0 purchases after {a.kill_at:g} x CPA = {a.kill_at * a.cpa:.2f} spent",
        "winner_rule": f"CPA at or under {a.cpa:g} with {min_p:g} or more purchases",
        "live_ads": band(a.daily), "fits_window": ok,
    }
    if a.json:
        print(json.dumps(out, indent=2))
        sys.exit(0 if ok else 1)

    print("## Test budget check\n")
    print(f"- Minimum test budget: {a.cells} cells x {per:g} x {a.cpa:g} CPA = **{min_budget:.2f}**")
    print(f"- At {a.daily:g}/day that takes **{days_needed} days**; your window is {a.days} days.")
    print(f"- Spend per cell over the window: {per_cell:.2f}, about **{expected:.1f} purchases per cell** at target CPA.")
    print(f"- Kill rule: {out['kill_rule']}. If the cell were really on target, zero purchases by then "
          f"happens about {100 * p_zero_kill:.0f}% of the time.")
    print(f"- Winner rule: {out['winner_rule']}.")
    print(f"- Live ads for this budget: {out['live_ads']}.")
    print("- Purchases can land about 72 hours late. Judge cells on day 4 or later, never on day 1.")
    if not ok:
        fewer = max(1, int(a.daily * a.days // (per * a.cpa)))
        print(f"\n**Does not fit.** Cut to {fewer} cells, raise the daily budget to "
              f"{min_budget / a.days:.2f}, or accept a {days_needed}-day test.")
    elif expected < 2:
        print("\n**Fits, but thin.** Under 2 expected purchases per cell, most cells end in 'not tested yet'.")
    else:
        print("\n**Fits.**")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
