## CAPI dedup check

- Browser events: 5, server events: 5
- Will dedupe (same event_name + event_id within 48h): 2
- Same event_id, different event_name (counted twice): 1
    order_AC1043: browser 'purchase' vs server 'Purchase'
- More than 48h apart (counted twice): 0
- Browser only (no server copy, or no event_id): 2
    Purchase (no event_id)
    AddToCart atc_88
- Server only: 2 (normal for orders where the browser pixel was blocked)
- Same event_id sent twice from the server: order_AC1044. Duplicates from one source are not deduped.
