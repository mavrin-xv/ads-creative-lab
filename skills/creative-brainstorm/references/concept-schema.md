# Concept schema and scoring

> Shipped example. Replace with your own: see docs/build-your-own-canon.md in the pack repo.
> The weights the script uses come from `score_weights` in a JSON config passed with `--config` (`templates/ads-config.example.json`); the table below describes the defaults.

`scripts/score_concepts.py` reads a JSON list of concepts. A full example: `templates/concepts.example.json`.

## Fields

| Field | Required | Meaning |
|---|---|---|
| `id` | yes | Cell ID, lives in file names, ad names and `utm_content` (e.g. `AC-C03`). Never renamed after launch |
| `title` | yes | Short working name |
| `bucket` | yes | `iteration` (of a winner), `adjacent` (new format or angle), `new` (new bet) |
| `segment` | yes | Who, by situation |
| `situation` | yes | The moment the ad shows |
| `angle` | no | One label from the angle list, same vocabulary as the ad library log |
| `motive` | yes | Why they would act (save time, trust...) |
| `belief_shift` | yes | The belief the ad changes |
| `mechanism` | yes | The story mechanism (demo, micro drama, comparison...) |
| `proof` | yes | What proves the promise |
| `proof_status` | yes | `verified`, `needs_verification`, `do_not_use` |
| `format` | yes | One of: static, carousel, ugc, founder, demo, testimonial, native, meme, comparison, unboxing, street-interview, motion, slideshow, podcast-clip, before-after, listicle, review-screenshot, video |
| `product_role` | yes | `hero`, `supporting`, `none`. `none` fails the gate |
| `copied` | yes | true if it reuses a competitor's words, footage or marks. true fails |
| `producible` | yes | Can it be made with what you have this week? |
| `landing_match` | yes | Does the landing page keep the ad's promise? |
| `hook` | yes | The exact first line |
| `visual` | yes | First frame |
| `cta` | yes | The ask |
| `why_lose` | yes | One concrete way it fails, with the fix |
| `ratings` | yes | 0 to 5 for relevance, proof, clarity, distinct, brand_link, hook, feasible |

## Hard gates

A concept that fails any gate is out, whatever its score: no product role, claim marked `do_not_use`, no proof, copied, not producible, landing page does not match, no segment, unknown format.

## Weighted score (out of 100)

| Criterion | Weight | 5 means |
|---|---|---|
| Relevance | 20 | The segment sees its own situation in the first second |
| Proof | 20 | The promise is shown, not stated |
| Clarity | 15 | Understood with the sound off in 3 seconds |
| Distinct | 15 | Nothing in the bank or the batch is the same idea |
| Brand link | 10 | Could not be mistaken for a competitor |
| Hook | 10 | The first line stops the right person |
| Feasible | 10 | Can be made this week at the planned quality |

Score = sum of rating / 5 x weight. It ranks concepts for testing. It does not predict cost per result.

## Novelty

Four keys: motive, belief_shift, mechanism, proof. Four equal to another concept (in the batch or the bank) = duplicate. Three equal = iteration, which is fine when the bucket says `iteration`.

## Portfolio warnings

At least 4 formats and 3 motives, one native piece (native, ugc, meme, review-screenshot), one proof piece (demo, comparison, testimonial, before-after, review-screenshot), a bucket split near 40/40/20, no two hooks sharing their first three words, every `needs_verification` claim listed.
