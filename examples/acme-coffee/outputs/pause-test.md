<!-- order columns: time=created_at, party=customer_id -->
## Pause test readout

| Measure, per day | Before (42d) | During pause (14d) |
|---|---|---|
| Orders | 11.3 | 9.1 |
| Unique customers | 11.2 | 9.0 |
| New customers (not in the log before the window) | 11.2 | 1.4 |
| Orders, weekdays | 10.5 | 8.8 |
| Orders, weekends | 13.2 | 10.0 |

- Orders per day moved -19% before -> during.
- Normal weekly swing before the pause, orders: 10.4 to 12.6/day. Pause window 9.1 is BELOW that range.
- Normal weekly swing before the pause, unique customers: 10.3 to 12.6/day. Pause window 9.0 is BELOW that range.
- Log starts 2026-03-02, under 60 days before the test: 'new customers' overcounts returning customers.
