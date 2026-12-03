---
name: ad-library-scan
description: Scans competitors' running ads in the public ad library before any brainstorm, logs each ad's format, angle, offer, hook and run length in one CSV, and summarises what survives longest, the format and angle mix, and the gaps your own concepts leave open. Prints ready search URLs. Use when someone asks "what are competitors running", "look at the ad library", "competitor ads", "what works in my category", "swipe file", or before planning a new ad batch.
---

# Ad Library Scan

Look first, then brainstorm. A competitor ad that has run for months is not proof it converts, but it is the cheapest signal you have that it pays for itself. The library shows no spend and no results, and API coverage outside political and EU ads is limited, so this skill works from a hand-kept log.

## Procedure

1. **Name 3 to 6 competitors** with the user: direct rivals plus one brand from a nearby category that sells to the same situation.
2. **Get the search URLs:**
   ```bash
   python3 scripts/scan_summary.py url "Bean Street" --country US
   python3 scripts/scan_summary.py url "Daily Grind" --country US
   ```
3. **Open each page and log every active ad** into `library-log.csv` with these columns: `advertiser, ad_id, format, angle, offer, hook, first_seen, active, product_in_2s, on_screen_text, notes`. Use the format names of `creative-brainstorm` (static, ugc, founder, demo, comparison...) and the angle labels from its angle list, so gaps match by exact label. Write the hook as said or shown, in your own short paraphrase.
4. **Summarise:**
   ```bash
   python3 scripts/scan_summary.py summary library-log.csv --ours concepts.json --today 2026-05-01
   ```
   It lists the longest runners, the format, angle and offer mix, how many show the product in the first 2 seconds and use on-screen text, and the formats and angles they run that you have no concept for. See `examples/acme-coffee/outputs/library-scan.md`.
5. **Write three findings** for the brief: what the category takes for granted (cliche to break or to match), the longest-running mechanism worth transferring, and one open gap.

## Rules

- Transfer the mechanism, never the asset. No copied footage, lines, music or marks.
- A long run says "survives", not "converts". Label it so in the brief.
- Log what you saw, not what you assume about targeting or spend.
- Re-scan every round; a run length is only as good as the date you checked.

## Output

`library-log.csv`, the summary markdown, and three findings handed to `creative-brainstorm`.
