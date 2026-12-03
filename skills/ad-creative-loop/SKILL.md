---
name: ad-creative-loop
description: Runs the whole paid-social creative loop for a small brand, in order, with a gate between stages - brief, competitor scan, concepts, statics and video in 9:16 and 4:5, launch built PAUSED, tracking check, first readout and the next batch. Routes each request to the right stage skill and keeps one brief, one claims ledger and one concept bank so nothing is lost between rounds. Use when someone says "run ads for my brand", "make a new batch of ads", "plan our Meta test", "creative loop", "what do we launch next week", or asks for ads end to end rather than one piece.
---

# Ad Creative Loop

Small brands lose money on paid social in the gaps between steps: concepts nobody checked against the claims, a 9:16 file that crops badly to 4:5, ads launched live by accident, a pixel that double counts, a winner called after two days. This skill is the spine. Every stage writes a file, and the next stage reads it.

## Files the loop keeps

| File | Written by | Read by |
|---|---|---|
| `brand-ads-playbook.md` (from `templates/brand-ads-playbook.md`) | You, once, updated after each round | Every stage |
| `creative-brief.md` (from `templates/creative-brief.md`) | Stage 1 | Stages 2 to 5 |
| `library-log.csv` | Stage 2 | Stage 3 |
| `concepts.json` and `concept-bank.json` | Stage 3 | Stages 4 to 8 |
| `renders/` with manifests | Stage 4 | Stage 6 |
| `test-card.md` (from `templates/test-card.md`) | Stage 6 | Stage 8 |
| Ads export CSV | Stage 8 | Stage 8 |

## Stages

| # | Stage | Skill | Gate to pass before the next stage |
|---|---|---|---|
| 1 | Brief | this skill | Objective, metric, offer, budget, target CPA, landing page written down |
| 2 | Competitor scan | `ad-library-scan` | At least 10 logged ads or a written reason there are fewer |
| 3 | Concepts | `creative-brainstorm` | Scorer passes hard gates; portfolio warnings fixed or accepted in writing |
| 4 | Statics and video | `ad-variants`, `product-photoshoot-prompts` | Both formats rendered; safe-zone check exits 0; font probe passed |
| 5 | Approval | owner | Owner says yes to the exact files and copy. Record the date |
| 6 | Launch build | `ad-launch-checklist` | Preflight green, everything PAUSED, previews checked, test card filled |
| 7 | Tracking | `meta-capi` | Test event seen; browser and server events dedupe |
| 8 | Readout | `ad-results-readout` | Hands-off window over; verdict per cell written |
| 9 | Proof of lift (when asked "do ads work at all?") | `ads-incrementality-check` | Owner yes to the pause; decision rule written before it starts |

Run stages in order. When the user asks for one piece ("just give me hooks"), run that stage and say which earlier gate is missing.

## Stage 1: the brief

Fill `templates/creative-brief.md` with the user. Required: what is sold, to whom by situation, the one action you want, the metric, the target CPA (what one purchase may cost and still pay), the daily budget, the landing page URL, and what ran before. If target CPA is unknown, compute it with the user from margin: target CPA = average order margin x share you will spend to acquire. Write "assumption" next to every number the user guessed.

## After launch: rules for the first two weeks

- **Hands off for 3 days.** No edits, no budget moves. Delivery is still learning.
- **Kill** a cell that spent about 2.5 x target CPA with zero purchases.
- **Winner** = CPA at or under target with at least 3 purchases. One purchase is noise.
- **Budget moves** at most 20% up or down per 3 days.
- **Under-spent ads:** after 4 to 5 days, if the platform starved some cells, move them into a separate catch-up ad set instead of judging them on zero spend.
- **Fatigue:** "creative limited" means too few ads; "creative fatigue" means people saw it too often. Fix the format first, then the angle.

`scripts` in `ad-results-readout` apply these rules to an export, so the call is the same every round.

The numbers above are shipped defaults, not laws. The kill multiple and the winner bar live in one JSON config (copy `templates/ads-config.example.json`) that `readout.py` and `test_budget.py` read with `--config`; when the config and this list disagree, the config wins. The hands-off days and the 20% budget step are not in the config: edit them in this list. How to derive them from your own exports and margin: see `docs/build-your-own-canon.md` in the pack repo.

## Closing a round

1. Write the verdict per cell into the test card.
2. Update the concept bank: `won`, `lost`, `inconclusive`, with the reason.
3. Move verified new facts into the claims ledger of the playbook.
4. Brief the next round: iterations of winners plus new bets.

## Hard rules

- Nothing goes live without the owner's explicit yes. Build PAUSED; activation is a separate, named step.
- No invented numbers on creatives. Every claim traces to the ledger.
- The AI never edits the product in an image. Product shots are real photos or real cutouts.
- Customer data (orders, phone numbers, emails) stays local and out of git.

## Output per round

A short round report: what launched (cell IDs), what it cost, verdicts, what changes next, and open risks. Keep it under one screen.
