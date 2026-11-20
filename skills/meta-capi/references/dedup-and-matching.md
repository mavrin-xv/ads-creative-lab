# Dedup and matching

Sources: Meta developer docs on deduplication, customer information parameters and best practices (URLs in `skills/ad-launch-checklist/references/meta-facts.md`).

## Dedup

An event from the browser and one from the server count once when:

- `event_name` is identical, case included (`Purchase` is not `purchase`), and
- the browser `eventID` equals the server `event_id`, and
- they arrive within 48 hours of each other.

Two events with the same ID from the same side are not merged. Fix the double send instead.

## Customer fields

| Field | Normalise | Hash |
|---|---|---|
| `em` email | trim, lowercase | SHA-256 |
| `ph` phone | digits only, with country code, no leading zeros or plus | SHA-256 |
| `fn`, `ln` names | lowercase, no punctuation, UTF-8 | SHA-256 |
| `ct` city | lowercase, no spaces or punctuation | SHA-256 |
| `st` state | two-letter code, lowercase | SHA-256 |
| `zp` postal code | lowercase, no spaces; first 5 digits for US | SHA-256 |
| `country` | two-letter ISO code, lowercase | SHA-256 |
| `external_id` | your customer ID, stable | SHA-256 advised |
| `client_ip_address` | as received | never |
| `client_user_agent` | as received | never |
| `fbc` | `fb.1.<ms timestamp>.<fbclid>` | never |
| `fbp` | the `_fbp` cookie value | never |

## Event fields

- `event_time` in Unix seconds, not milliseconds, and no older than 7 days.
- `action_source`: `website` for shop purchases.
- `event_source_url`: the page where it happened.
- `custom_data`: `value` and `currency` for purchases.

## Match quality

Events Manager scores matching from 0 to 10 per event. More of the fields above, correctly formatted, raise it. Email plus phone plus IP, user agent and `fbc` is the usual strong set.
