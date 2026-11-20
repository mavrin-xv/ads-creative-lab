---
name: meta-capi
description: Sets up and verifies Meta Conversions API (server-side) events next to the browser pixel so purchases are counted once and matched well - builds events from order data with correct normalising and SHA-256 hashing, lints them before sending, sends with a test event code (dry run by default), and compares browser and server logs to find events that will not deduplicate. Use when someone asks about "CAPI", "conversions API", "server-side tracking", "pixel double counting", "purchases counted twice", "event match quality", "dedup", "test events", or "the pixel is not firing".
---

# Meta CAPI

A pixel alone misses purchases (blockers, browsers that limit cookies). A server event alone loses the browser signals. Both together count each purchase twice unless they share an ID. Most setups break on one of five things: a different `event_id`, a different `event_name` case, a field hashed that must stay plain, an `event_time` in milliseconds, or an old rule in the platform that fires a second purchase. This skill checks each one with a script.

## Procedure

### 1. Map the purchase
Write down where the order is created (shop backend, checkout webhook) and where the browser pixel fires (thank-you page). Pick one `event_id` both can know: the order ID with a prefix, such as `order_AC1042`. The browser sends it as `eventID`; the server sends it as `event_id`. Same `event_name`, same case: `Purchase`.

### 2. Build a server event from an order
```bash
python3 scripts/capi_event.py build examples/acme-coffee/capi/order.json > event.json
```
It lowercases and trims emails, strips phone numbers to digits with country code, hashes the fields that must be hashed, and leaves IP, user agent, `fbc` and `fbp` plain. Rules and field list: `references/dedup-and-matching.md`.

### 3. Lint before sending
```bash
python3 scripts/capi_event.py check event.json
```
Exit 1 lists the problems: missing required fields, `event_time` older than 7 days or in milliseconds, a plain email, a hashed IP, a malformed `fbc`, no `event_id`.

### 4. Send to Test Events
Copy the test code from Events Manager, Test Events. Dry run first; it prints the URL and body with the token masked.
```bash
python3 scripts/capi_event.py send event.json --test-event-code TEST12345
META_PIXEL_ID=... META_CAPI_TOKEN=... python3 scripts/capi_event.py send event.json --test-event-code TEST12345 --live
```
`--live` is the only path that touches the network, and it needs the owner's yes. Keep the token in an environment variable, never in a file in the repo.

### 5. Check dedup on real traffic
Log the events each side sends for a day (JSON lines with `event_name`, `event_id`, `event_time`) and compare:
```bash
python3 scripts/capi_event.py dedup browser.jsonl server.jsonl
```
It reports pairs that dedupe, browser-only, server-only, same ID with a different name, pairs more than 48 hours apart, and the same ID sent twice from one side. Sample: `examples/acme-coffee/outputs/capi-dedup.md`.

### 6. Verify the browser side
Steps in `references/verify.md`: old codeless or rule-based purchase events turned off, the pixel really loaded (not just the stub), the content security policy allows the pixel host, and the network panel trap with `sendBeacon`.

## Rules

- The order never waits on CAPI. Send after the order is saved, in the background, and log the result on your side.
- Hash on your server, never in front-end code that ships the raw email.
- Do not send events for test orders to the live dataset without the test code.
- Keep customer data out of git: logs with emails or phones stay local.

## Output

The event map (who sends what, with which ID), the lint result, the test event screenshot or response, the dedup report, and a list of fixes.
