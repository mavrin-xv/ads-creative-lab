# Launch structure and preflight, in detail

## Where to find each preflight value

| Check | Where in Ads Manager or Events Manager | Through the API (read only) |
|---|---|---|
| Account status | Account overview banner | `GET /act_<id>?fields=account_status,disable_reason,amount_spent,spend_cap` |
| Funding | Billing and payment methods | `funding_source_details` on the account |
| Page and Instagram | Business settings, accounts | `GET /act_<id>/promote_pages`, Instagram accounts on the page |
| Pixel last fired | Events Manager, data source overview | `GET /<pixel_id>?fields=last_fired_time,is_unavailable` |
| Domain | Business settings, brand safety, domains | Business domain list |

A `last_fired_time` older than 2 days on an active shop means the pixel broke. Stop and fix it with `meta-capi` before spending.

## Settings, with the reason

| Setting | Default | Why |
|---|---|---|
| Objective | Sales | You are buying purchases, not clicks |
| Budget level | Ad set | A test cell keeps its own money; campaign budget pours it into one early favourite |
| Attribution | 7-day click, 1-day view | Standard window; keep it the same across rounds so readouts compare |
| Optimisation | Purchase on your pixel | Optimising for clicks finds clickers |
| Audience | Broad or Advantage | Small budgets cannot afford narrow audiences; the creative does the targeting |
| Placements | Feeds, reels, stories | Only where you have a creative made for the shape |
| Bid | Highest volume (no cap) | Caps on a small test starve delivery |

## Budget bands

| Daily budget | Live ads per ad set | New concepts |
|---|---|---|
| Under 50 | 3 to 6 | 2 to 3 every two weeks |
| 50 to 150 | 6 to 10 | 3 to 5 a week |
| Above 150 | 8 to 10 or more | Weekly launches |

These are working defaults from practitioners, not platform rules.

## Click-by-click sheet (no API)

For each object write: name, every non-default setting, status PAUSED. For each ad: media per placement, primary text, headline, CTA button, URL with UTMs. The owner ticks each line as they build. Then previews, then the test card.
