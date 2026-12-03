---
name: ad-results-readout
description: Reads an ad-level results export and gives each ad one verdict - not tested yet, kill, watch, keep or winner - against a target CPA, with rules written before the test. Flags spend that cannot be traced to a test cell, one ad eating the budget, a fatigue hypothesis from frequency and CTR, and the gap between purchases the ad account claims and orders the shop really recorded. Use when someone asks "how are the ads doing", "which ad won", "should I kill this ad", "read the results", "ad report", "why did CPA go up", "creative fatigue", or pastes an ads manager export.
---

# Ad Results Readout

A readout goes wrong when the rule is made up after looking at the numbers. "This one looks promising" after two days and one sale is how small budgets drain. The verdicts here come from the rules on the test card, applied the same way every round.

## Inputs

- An ad-level CSV export from the ads manager, daily rows if possible (columns: ad name, date, spend, impressions, link clicks, purchases, frequency). Sample: `examples/acme-coffee/ads-export.csv`.
- The target CPA from the test card.
- Optional: the list of planned cell IDs (`examples/acme-coffee/cells.txt`) and the shop's order export for the same dates (`examples/acme-coffee/orders.csv`).

## Procedure

1. **Wait for the window.** No verdicts before day 4; purchases can land about 72 hours late.
2. **Run the readout:**
   ```bash
   python3 scripts/readout.py ads-export.csv --target-cpa 25 --plan cells.txt --orders orders.csv
   ```
   The script prints the columns it guessed (override with `--spend-col` and friends), then a table per ad and the account checks. Sample: `examples/acme-coffee/outputs/results-readout.md`.
3. **Read the verdicts:**

   | Verdict | Rule (T = target CPA) | Action |
   |---|---|---|
   | not tested yet | spend under 1 x T | Leave it, or move it to a catch-up ad set after day 4 to 5 |
   | kill | 0 purchases after 2.5 x T, or CPA above 2.5 x T with 3+ purchases | Pause it |
   | winner | CPA at or under T with 3+ purchases | Keep, raise budget at most 20% per 3 days, brief iterations |
   | keep | CPA at or under 1.5 x T | Leave it running |
   | watch | anything else | Check again in 3 days |

   The multiples in this table are the defaults. With `--config` (copy `templates/ads-config.example.json`) the script uses your numbers instead; see `docs/build-your-own-canon.md` in the pack repo for how to set them.

4. **Read the account checks:**
   - **Spend concentration:** one ad with 90% or more of spend means the rest are untested, not losers.
   - **Unmapped spend:** ads without a cell ID teach nothing. Rename before the next round.
   - **Fatigue hypothesis:** frequency up, CTR down 15% or more and CPA up, first 3 days against last 3. Fix the format first, then the angle.
   - **Denominator:** shop orders against purchases the platform claims. The platform counts what it touched; the shop counts what happened. If the gap is wide or the question is "do ads bring sales at all", run `ads-incrementality-check`.
5. **Diagnose losers** with `references/diagnosis.md` before writing them off: a loser with a good click-through rate and a bad conversion rate has a landing page problem, not a creative problem.
6. **Write it up** on the test card: verdict per cell, the reason, the next move. Update the concept bank.

## Rules

- Rules come from the test card, written before launch. Do not move the target after the fact.
- One purchase is noise. Three is the minimum for a winner.
- Do not judge an ad the platform never fed; that is "not tested yet".
- A platform-reported purchase is attributed, not proven extra.

## Output

The verdict table, account checks, a one-paragraph diagnosis, and the next round's moves: what to pause, what to scale, what to iterate, what to test new.
