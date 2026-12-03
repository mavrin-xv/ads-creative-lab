# Build your own canon: ads-creative-lab

The scripts, gates and stages in this pack are the skeleton, and they are meant to stay. The taste is not: the twenty angles and forty-five hook frames, the copy rules, the ten shot modes, the one ad layout, the score weights and the kill thresholds are a shipped example. They are a reasonable start for a brand with no ad history. As soon as you have your own ads and your own results, replace them with the recipes below.

## What is baked in

| File | What it holds | Slot that overrides it |
|---|---|---|
| `skills/creative-brainstorm/references/angles-hooks.md` | 20 angles, a motive matrix, 45 hook frames | Edit the file: your own frames, each with the ad it came from |
| `skills/creative-brainstorm/references/exercises-techniques.md` | Idea exercises | Edit the file; keep the ones that gave you concepts that passed the gates |
| `skills/creative-brainstorm/references/concept-schema.md` and `score_concepts.py` | Score weights, novelty keys, portfolio minimums | `--config`, keys `score_weights`, `novelty_keys`, `min_formats`, `min_motives` |
| `skills/ad-variants/assets/template.html` | One ad layout: type sizes, margins, CTA shape | The `:root` token block at the top of the file |
| `skills/ad-variants/references/copy-rules.md` | Word limits, banned phrases, primary text rules | Edit the file, and the Tone and Banned sections of `templates/brand-ads-playbook.md` |
| `skills/product-photoshoot-prompts/references/modes.md` and `MODES` in `shot_prompt.py` | 10 shoot modes with a goal and a default composition each | `--config`, key `shot_modes` (replaces the whole list); keep the `modes.md` table in step by hand |
| `readout.py`, `test_budget.py`, and the rules in `skills/ad-creative-loop/SKILL.md` | Kill at 2.5 x CPA, winner at 3 purchases, keep at 1.5 x CPA, 14-day window | `--config`, keys `kill_at`, `kill_cpa_multiple`, `winner_min_purchases`, `keep_cpa_multiple`, `fatigue_freq_up`, `fatigue_ctr_ratio`, `test_days`, `min_budget_cpas_per_cell` |

The config is one JSON file for all four scripts (`score_concepts.py`, `readout.py`, `test_budget.py`, `shot_prompt.py`). Copy `templates/ads-config.example.json`, change the numbers, and pass it with `--config PATH`. An explicit flag such as `--kill-at` still wins over the file.

## Recipe: a hook bank from your own top ads

**Inputs:** an ad-level export covering at least 20 ads that each spent 1 x target CPA or more, and the ads themselves (first line and first frame).

1. Run `python3 skills/ad-results-readout/scripts/readout.py export.csv --target-cpa T`. Take every ad with the verdict `winner` or `keep`, and every `kill`.
2. Set 5 winners and 5 kills aside. Do not look at them until the test.
3. For each remaining winner write the exact first line, then strip the product out of it until a frame is left ("the 6am queue" becomes "[daily annoyance], without [the annoying part]"). Tag it with the motive and the angle, using the same vocabulary as `library-log.csv`.
4. Do the same for the kills. A frame that shows up on both sides does not separate anything; drop it.
5. Replace the "Forty-five hook frames" section of `angles-hooks.md` with your frames. Next to each, write the ad ID it came from. Keep shipped frames only where you have no data yet, and mark them "untested".
6. Add the angles your winners used to the angle list and remove the ones you tested twice with no winner. Record both in "What we learned" in the brand ads playbook.

**Test:** take the 5 held-out winners. At least 4 should be an instance of one of your frames. Take the 5 held-out kills. If 3 or more of them also fit your frames, the frames describe your category, not your winners; go back to step 4.

## Recipe: from a screenshot or URL to this pack's theme

The look of a rendered ad is the `:root` block in `skills/ad-variants/assets/template.html`. Colours and the font name come from the copy JSON per ad (`bg`, `ink`, `accent`, `font`); everything else is a token in that block.

**Inputs:** 3 to 5 reference ads or brand pages as screenshots, or one URL you can open in a browser with developer tools.

1. Measure the reference. From a URL, read the computed styles of the headline, the body text and the button. From a screenshot at 1080 px width, measure in an image editor: headline cap height, left margin, gap between blocks, button corner radius.
2. Put the colours in the copy JSON: page background to `bg`, main text to `ink`, the one colour used for emphasis to `accent`.
3. Fill the tokens:

   | Token | What it sets |
   |---|---|
   | `--surface`, `--on-surface` | CTA fill and CTA text (default: accent on background) |
   | `--muted-opacity` | How much the sub line is dimmed |
   | `--border` | CTA outline, for example `2px solid var(--ink)` for an outlined button |
   | `--font`, `--font-fact` | Font stack for all text, and for the small fact line |
   | `--base-size`, `--fact-size`, `--cta-size` | Sub line, fact line and CTA text sizes |
   | `--headline-size-9x16`, `--headline-size-4x5`, `--headline-weight`, `--headline-leading` | Headline per format |
   | `--radius` | CTA corner: `999px` pill, `8px` soft, `0` square |
   | `--space` | The gap between text blocks |
   | `--margin-left`, `--margin-right-9x16`, `--margin-right-4x5`, `--stack-top-9x16`, `--stack-top-4x5` | Where the text column sits |
   | `--fact-weight`, `--fact-tracking`, `--fact-case` | Weight, letter spacing and case of the fact line |
   | `--cta-pad`, `--sub-max` | CTA padding, and the widest the sub line may run |
   | `--product-*` | The product image box per format |

4. Render and check: `python3 skills/ad-variants/scripts/render_pair.py skills/ad-variants/assets/template.html copy.json --out renders --name TEST`, then `safe_zone_check.py` on both manifests. The font check fails the render if your font did not load, so install it or load it in the template first.
5. Keep `--stack-top-9x16` and the 9:16 right margin inside the safe zone whatever the reference does. The reference was not necessarily built for Reels.

**Test:** render one ad you did not use as a reference, with its real copy, and put it next to the original. A person who knows the brand should not be able to say which one came from the template in under five seconds. If the headline wraps differently, fix `--headline-size-*` and the margins before anything else.

A second layout (image on top, text below, for example) is a second template file with the same token block and the same `data-check` attributes. `render_pair.py` takes the template path as its first argument.

## Recipe: thresholds from your own exports and margin

**Inputs:** your margin per order, and 4 or more weeks of ad-level daily exports with at least 30 ads.

1. Target CPA is not in the config; it comes from margin. Target CPA = average order margin x the share of it you agree to spend on acquisition. Pass it as `--target-cpa`.
2. `kill_at`: among your ads that ended as winners, find how much each had spent when its first purchase arrived, in CPAs. Set `kill_at` just above the slowest of them. `test_budget.py` prints the chance that an on-target ad shows zero purchases at that point; a lower `kill_at` saves money and kills more good ads.
3. `winner_min_purchases`: take ads that looked like winners at 3 purchases and check them at 10. If more than a third stopped being winners, raise the bar to 5.
4. `keep_cpa_multiple`: the highest CPA at which a repeat customer still pays back inside the period you can finance. With no repeat purchases, keep it close to 1.
5. `fatigue_freq_up` and `fatigue_ctr_ratio`: for ads you retired as tired, compare first 3 days with last 3 days and set the values near the smallest change that preceded a real CPA rise.
6. `test_days`: the longest window in which your offer and stock do not change.
7. Save the file, then run `readout.py` and `test_budget.py` with `--config`. Update the kill and winner lines in `templates/test-card.md` to the same numbers.

**Test:** hold out the most recent two weeks of exports. Run `readout.py --config` on the first two days of each ad and compare the verdicts with what the ad had become by day 14. Count ads killed that later became winners and ads kept that never did. Move one threshold at a time and rerun.

## Recipe: score weights

**Inputs:** 15 to 20 concepts you already ran, rated 0 to 5 on the seven criteria before you look up their results.

1. Put them in the `concepts.json` schema and run `score_concepts.py --json`.
2. Rank them by real CPA. Where the score order and the result order disagree, find the criterion that explains it, and move weight to it in `score_weights`. The weights should still sum to 100.
3. If two of your concepts count as "the same" on fields that did not matter for you, change `novelty_keys`.

**Test:** score 5 held-out concepts with the new weights. The top 2 by score should include the best one by result. The score ranks a batch; it stays a ranking and not a forecast.

## Recipe: copy rules and tone

The voice method lives in a sibling pack: `voice-extractor` in [anti-slop-kit](https://github.com/mavrin-xv/anti-slop-kit) builds a profile from 5 to 30 samples and tests it. Run it on the primary texts and headlines of your own best ads, then write the result into the Tone and Banned sections of `templates/brand-ads-playbook.md` and replace the limits in `copy-rules.md` (headline length, banned phrases) with yours. **Test:** two held-out ads from your account should pass your rules; two competitor ads should fail at least one.

## Recipe: shot modes

**Inputs:** 10 to 20 of your own product images that performed, plus 5 that did not.

1. Group the good ones by what the shot is for. Each group of 3 or more is a mode.
2. For each mode write the goal and the default composition as one sentence each, and put the pair under `shot_modes` in your copy of `templates/ads-config.example.json`. The key replaces the whole list, so delete the shipped modes you never use and keep the ones you do. Give each mode a row in `modes.md` too, so the agent reads the same list.
3. Check with `python3 skills/product-photoshoot-prompts/scripts/shot_prompt.py --list-modes --config ads-config.json`, and pass the same `--config` when you build prompts.

**Test:** write specs for 3 held-out images using only your modes. If a spec needs a long `composition` override to describe the image, the mode default is wrong.

## Process

The nine stages in `skills/ad-creative-loop/SKILL.md` and the hard gates in `score_concepts.py` are skeleton. Change the order only if a stage has nothing to read (no ad history means no readout yet). Do not remove a gate because a concept you like fails it.

## When to recalibrate

- After every 3 rounds, or 30 new ads with a verdict: rerun the hook bank recipe.
- When margin, price or shipping cost changes: recompute target CPA and rerun the threshold test.
- When the readout calls ads winners that lose money by day 14, or kills ads that would have paid: thresholds first.
- When the brand changes its identity, or a new placement changes the safe zones: the theme tokens.
- When the top-scored concepts stop being the ones that win: the score weights.

## The shared method

The loop behind every recipe here (collect, extract, write the slot, test on held-out samples, recalibrate) is described once for all packs: https://github.com/mavrin-xv/agent-skill-packs/blob/main/docs/build-your-own-canon.md
