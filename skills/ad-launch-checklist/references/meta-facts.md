---
last_verified: 2026-11-20
ttl_days: 90
---

# Meta platform facts

Facts that change. Each was checked on `last_verified`. After `ttl_days`, re-check before relying on it, and update the date.

| Fact | Value | Source |
|---|---|---|
| Graph API version used by the scripts | v25.0. Versions retire about two years after release; v24 was listed as expiring 2026-11-10 and v25.0 as expiring 2027-02-23 in third-party trackers | developers.facebook.com/docs/graph-api/changelog |
| CAPI dedup | Browser and server events dedupe when they share `event_name` and `event_id`, received within 48 hours | developers.facebook.com/docs/marketing-api/conversions-api/deduplicate-pixel-and-server-events |
| CAPI `event_time` | Unix seconds; events older than 7 days are rejected | developers.facebook.com/docs/marketing-api/conversions-api/using-the-api |
| Hashed fields | em, ph, fn, ln, ct, st, zp, country, external_id: SHA-256 of the normalised value | developers.facebook.com/docs/marketing-api/conversions-api/parameters/customer-information-parameters |
| Not hashed | client_ip_address, client_user_agent, fbc, fbp | Same page |
| Event Match Quality | Scored 0 to 10 per event in Events Manager | facebook.com/business/help/765081237991954 |
| Test events | `test_event_code` from Events Manager Test Events shows events there without counting them | developers.facebook.com/docs/marketing-api/conversions-api/using-the-api |
| Placement customisation | One ad can carry different media per placement group | Ads Manager help |
| Review | New and edited ads go through review; editing during review restarts it | facebook.com/business/help/980593475366490 |

Safe-zone percentages in `ad-variants` come from third-party guides, not from the platform. Treat them as working defaults.
