# Examples

Both businesses are invented. All rows, names, numbers and phone numbers are made up so every script can run offline.

| Folder | What it shows |
|---|---|
| `acme-coffee/` | A small coffee roaster through the whole loop: brief, library log, concepts, shot specs, a static pair with manifests, CAPI events and logs, an ads export, an order log, and every script's output in `outputs/` |
| `northwind-plumbing/` | A local service business with a call log: the call summary that comes before a pause test |

## Rerun everything

```bash
S=skills; E=examples/acme-coffee
python3 $S/ad-library-scan/scripts/scan_summary.py summary $E/library-log.csv --ours $E/concepts.json --today 2026-04-20
python3 $S/creative-brainstorm/scripts/score_concepts.py $E/concepts.json
python3 $S/product-photoshoot-prompts/scripts/shot_prompt.py $E/shot-specs.json
python3 $S/ad-variants/scripts/render_pair.py $S/ad-variants/assets/template.html $E/creative/AC-C01.copy.json --out $E/renders --name AC-C01
python3 $S/ad-variants/scripts/safe_zone_check.py $E/renders/AC-C01-9x16.json --preset reels-9x16
python3 $S/ad-launch-checklist/scripts/test_budget.py --cells 6 --cpa 25 --daily 80 --days 7
python3 $S/meta-capi/scripts/capi_event.py build $E/capi/order.json
python3 $S/meta-capi/scripts/capi_event.py dedup $E/capi/browser.jsonl $E/capi/server.jsonl
python3 $S/ad-results-readout/scripts/readout.py $E/ads-export.csv --target-cpa 25 --plan $E/cells.txt --orders $E/orders.csv
python3 $S/ads-incrementality-check/scripts/event_log.py summary examples/northwind-plumbing/calls.csv
```

`render_pair.py` needs Playwright with Chromium; everything else is standard library Python (`contact_sheet.py` and `--overlay` need Pillow).
