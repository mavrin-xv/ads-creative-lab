# Claims ledger

Every number, comparison and promise on a creative is a claim. Ad platforms reject ads for unsupported claims, and customers stop trusting a brand that inflates them. Keep one ledger per brand, in the brand ads playbook.

## Statuses

| Status | Meaning | Can it ship? |
|---|---|---|
| `verified` | Source named: product page, lab sheet, order data, a dated review | Yes |
| `needs_verification` | Plausible, no source yet | Only as a marked hypothesis the owner confirms before launch |
| `do_not_use` | False, unprovable, legally risky or banned by the brand | No |

## Ledger row

```text
id: CL-07
claim: "Ships within 48 hours of roasting"
status: verified
source: fulfilment SLA page, checked 2026-04-02
allowed wording: "Roasted, then shipped within 48 hours"
not allowed: "Freshest coffee in the country"
used in: AC-C01, AC-C04
```

## Evidence ladder

Rank the proof behind a concept, strongest first. A concept's proof should sit as high as you can honestly get it.

1. Your own converting ad or landing test.
2. Your own customer data (orders, repeat rate, reviews with names and dates).
3. Direct customer words collected by you (interviews, support tickets).
4. Public customer words (reviews, forum threads) about you or the category.
5. A competitor's long-running ad (survives, not proven to convert).
6. A team hunch. Fine for a test, never stated as a fact.

## Rules

- Worked examples are labelled: "Example: 30 cups at home vs 30 at a cafe". Never "customers save $120".
- Superlatives (best, fastest, number one) need a source or get cut.
- Health, finance, before and after body claims follow the platform's special rules; check the current ad policy before writing them.
- When a number changes (new price, new shipping time), update the ledger first, then every creative that uses it.
- Ratings and review counts come from a live source on the day of launch.
