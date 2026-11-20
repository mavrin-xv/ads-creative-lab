---
name: ads-incrementality-check
description: Answers "do these ads bring sales or calls that would not happen anyway?" with a pause test - one campaign off for a fixed window, a decision rule written before it starts, and a before and during comparison of real calls or real orders against the normal weekly swing. Works from a call log or a shop order log, gives one of four verdicts, and checks the money (cost per extra call or order against what one is worth). Use when someone asks "are my ads working at all", "would I get these customers anyway", "incrementality", "pause test", "lift test", "is branded search cannibalising", or "the platform says 50 sales but the shop has 20".
---

# Ads Incrementality Check

Ad platforms count conversions they touched. Many of those people would have bought or called anyway. The only cheap way for a small business to see the difference is to switch a campaign off for a while and watch the real log, not the dashboard.

## Hard rules

1. **The owner says yes before anything is paused.** Write down which campaign, from when, until when.
2. **Write the decision rule before the pause** and do not change it after: "If orders per day during the pause stay inside the normal weekly swing, the campaign is not bringing extra orders."
3. **Nothing else changes during the test:** no new campaigns, no price change, no promo, no site redesign.
4. **Customer data stays out of git.** Call and order exports hold phone numbers and emails. Keep them local.

## When to run it

| Situation | Run it? |
|---|---|
| Platform claims far more conversions than the shop or phone log shows | Yes |
| Branded search or retargeting takes a big share of spend | Yes, pause that one first |
| The business is seasonal and the season is turning | Not now. The swing will hide the effect |
| Fewer than about 5 calls or orders a day | Use a longer window, or accept "can't tell" |
| A launch or promo is planned in the window | Not now |

## Procedure

1. **Pick the campaign** and the window: at least 14 days of pause, and a before window of 4 to 6 weeks for the normal swing. Fill `references/pause-test-worksheet.md`.
2. **Get the log.** A call-tracking export (time, direction, status, duration, caller) or a shop order export (time, customer email or ID).
3. **Check the log quality** first, for call businesses:
   ```bash
   python3 scripts/event_log.py summary calls.csv --hours "Mon-Fri 09:00-18:00,Sat 10:00-14:00"
   ```
   It shows how many inbound calls are missed, when, and how many callers never got a call back. A business that misses a third of its calls should fix that before buying more. Sample: `examples/northwind-plumbing/call-summary.md`.
4. **Pause** with the owner's yes. Note the exact time.
5. **Run the readout** after the window:
   ```bash
   python3 scripts/event_log.py pause-test calls.csv --before 2026-03-02:2026-03-29 --during 2026-03-30:2026-04-12 --utc-offset 1 --exclude staff.txt
   python3 scripts/event_log.py pause-test orders.csv --orders --party-col customer_id --before 2026-02-01:2026-03-15 --during 2026-03-16:2026-03-29
   ```
   It prints four daily measures before and during (calls or orders, unique callers or customers, new ones, weekday and weekend split), the normal weekly range of the before window, and whether the pause window fell below it. Sample: `examples/acme-coffee/outputs/pause-test.md`.
6. **Give the verdict:**

   | Verdict | Means |
   |---|---|
   | Brings sales | The pause window sits below the normal weekly range on the main measure and on new customers |
   | Brings some | Below the range on new customers only, or a small drop at the edge of the range |
   | Does not | Inside the normal range on every measure |
   | Can't tell | Too few events, something else changed, or the log has gaps |

7. **Do the money check.** Extra orders per day = before minus during. Cost per extra order = the campaign's daily spend divided by that. Compare with the margin of one order (or the value of one call). A campaign can be incremental and still lose money.
8. **Turn it back on** or keep it off, on the owner's call, and run the "after" window (`--after`) to confirm the level returns.

## Weaker alternatives

When a pause is not possible: a geo split (ads on in some regions, off in similar ones), half budget for two weeks, a platform lift study if the account qualifies, or for branded search, a pause on brand terms only while watching organic clicks. Each is weaker than a clean pause; say so in the verdict.

## Output

The worksheet with the rule written before the pause, the readout, the verdict, the money check, and the decision.

## Credit

Adapted from the pause-test method in boringmarketer/boring-marketing-skills (MIT), with an order-log mode added for shops.
