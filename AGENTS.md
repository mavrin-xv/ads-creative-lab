# AGENTS.md

Notes for coding agents (Claude Code, Codex, Cursor, others) working on this repository.

If you were asked to install this pack or run it for someone's own brand, this file is not your entry point: follow `## For agents: start here` in [README.md](README.md).

## What this is

Nine Agent Skills for a paid-social creative loop. The product is the `SKILL.md` text plus small Python scripts. No server, no database. The only network call is `capi_event.py send --live`.

## Layout

- `skills/<name>/SKILL.md`: what the agent does and when. Frontmatter has `name` (same as the folder) and `description` only. Under 500 lines; long material goes in `references/`.
- `skills/<name>/scripts/*.py`: Python 3.8+, each with `--help` and documented exit codes. Standard library, except `render_pair.py` (Playwright) and `contact_sheet.py` plus `safe_zone_check.py --overlay` (Pillow). `ad-creative-loop` is a router and has no script.
- `templates/ads-config.example.json`: the built-in thresholds, score weights and shot modes as an optional `--config` file. Keep it equal to the defaults in the scripts.
- `skills/ad-variants/assets/template.html`: the static template. The look is the single `:root` token block; layout rules only reference tokens. Placeholders sit in double braces; never put placeholder text inside HTML comments, because the render check reads them.
- `templates/`: playbook, brief, test card, concept JSON.
- `examples/`: Acme Coffee (invented roaster) and Northwind Plumbing (invented local service). Some data is broken on purpose: the CAPI logs hold a case mismatch, a missing ID and a double send; the ads export holds unmapped ads and a fatiguing one. Do not fix them.

## Rules

- No real companies, people, phone numbers or emails in examples.
- Nothing goes live: no script may activate ads, and `send` stays a dry run without `--live`.
- Thresholds are defaults; if you change one, change the script help and the README Configure table.
- Platform facts go in `skills/ad-launch-checklist/references/meta-facts.md` with a check date.

## Checks before you finish

```bash
S=skills; E=examples/acme-coffee
for f in $S/*/scripts/*.py; do python3 "$f" --help >/dev/null || echo "FAIL $f"; done
python3 $S/creative-brainstorm/scripts/score_concepts.py $E/concepts.json                     # 6 pass, 1 fail
python3 $S/ad-launch-checklist/scripts/test_budget.py --cells 6 --cpa 25 --daily 80 --days 7  # 300.00, fits
python3 $S/ad-variants/scripts/safe_zone_check.py $E/renders/AC-C01-9x16.json --preset reels-9x16; echo $?          # 0
python3 $S/ad-variants/scripts/safe_zone_check.py $E/renders/AC-C01-9x16.json --preset crop-1x1-from-9x16; echo $?  # 1
python3 $S/meta-capi/scripts/capi_event.py dedup $E/capi/browser.jsonl $E/capi/server.jsonl; echo $?                # 2 dedupe, 1
python3 $S/ad-results-readout/scripts/readout.py $E/ads-export.csv --target-cpa 25 --plan $E/cells.txt --orders $E/orders.csv  # 2 winners, 1 kill
python3 $S/ads-incrementality-check/scripts/event_log.py summary examples/northwind-plumbing/calls.csv              # 251 inbound, 31% missed
```
