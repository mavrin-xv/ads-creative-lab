---
name: creative-brainstorm
description: Turns an audience, a product truth and a competitor scan into distinct, defended paid-social ad concepts, each with a segment, situation, motive, belief shift, proof, hook, first frame, CTA and a reason it could lose. Scores them with hard gates and a weighted rubric, catches concepts that are the same idea in new clothes, and checks the batch covers enough formats and motives. Use when someone asks for ad ideas, creative concepts, hooks for paid ads, new angles for a winning ad, iterations of a winner, "brainstorm creatives", "what should we test next", or a campaign concept.
---

# Creative Brainstorm

Without a method, a model returns ten "clickbait" lines that are one idea in ten outfits: same motive, same proof, a different background. It also invents numbers ("saves $500 a month") and forgets what was tested last month. This skill makes the work run in order: buying situation, barrier, belief shift, proof, distinct concepts, critique, portfolio.

Scores rank ideas for testing. They do not predict results, and every delivery says so.

## Inputs

Ask for what is missing. Do not guess the claims.

1. Objective and metric (purchases, leads, calls) and the offer.
2. The brand ads playbook (`templates/brand-ads-playbook.md` filled in): tone, verified facts, banned angles, formats.
3. What ran before and what won, with the reason you think it won.
4. The concept bank: every concept already delivered, so nothing repeats.
5. Optional: a competitor scan from `ad-library-scan`.

## Procedure

### 1. Intake
Write the objective, the metric, the offer and the budget in four lines. If a winner exists, the run is two things at once: iterations of the winner (same argument, new execution) and genuinely new concepts. Decompose the winner first: which motive, which belief, which proof, which format, which hook carried it.

### 2. Segments by situation
Segment by the moment, not demographics. "Women 30 to 40" writes no ad. "A parent at 6pm, a hungry kid, nothing defrosted" writes one. For each segment fill one card:

| Field | Question |
|---|---|
| Situation | Where, when, what just happened? |
| Trigger | What makes them look for a fix now? |
| Current alternative | What do they do today (including "nothing")? |
| Barrier | Why have they not bought yet? |
| Belief now / belief after | What they think before the ad, what they should think after |
| Grounds | What evidence moves the belief? |

### 3. Claims ledger
List every fact the ads may use. Each gets one status: `verified` (source named), `needs_verification` or `do_not_use`. A `needs_verification` claim ships only as a marked hypothesis for the owner to confirm. A worked example ("a cup at home costs about $0.60 vs $4.50 at a cafe") is labelled as an illustration, never as a measured customer saving. Details: `references/claims-ledger.md`.

### 4. Territories
Pick up to three: product truth (what it really does), human truth (the situation), category challenge (a habit of the category worth breaking).

### 5. Generate without judging
Use at least 6 different exercises from `references/exercises-techniques.md`, plus techniques, angles and hook frames from `references/angles-hooks.md`. Produce 2 to 3 times the number of concepts requested. Tag each raw idea with segment, motive, belief shift, mechanism and proof. Do not score while generating.

The shipped angles, hook frames and exercises are an example bank. Once the brand has its own results, replace them with frames taken from its own winning ads: see `docs/build-your-own-canon.md` in the pack repo.

### 6. Write concepts as JSON
One object per concept in the schema of `templates/concepts.example.json` (fields explained in `references/concept-schema.md`). Every concept has `why_lose`: one concrete reason it could fail, with the fix.

### 7. Score and dedupe
Run the scorer:

```bash
python3 scripts/score_concepts.py concepts.json --bank concept-bank.json --top 10
```

The score weights and portfolio minimums are defaults. Pass your own with `--config` (copy `templates/ads-config.example.json`).

It applies the hard gates (product role, claim status, proof, not copied, producible, landing match, segment named, known format), the weighted score out of 100, the novelty test against each other and the bank (4 of motive, belief, mechanism, proof equal = duplicate; 3 equal = iteration), and the portfolio check. Fix or cut what fails. For a large run, give the JSON to a fresh reviewer agent with no access to your reasoning and ask it to score blind.

### 8. Build the portfolio
Keep a mix: at least 4 formats and 3 motives, one native-feeling piece, one proof piece, roughly 40% proven family, 40% adjacent, 20% new bet. No two hooks opening with the same three words. Cover every requested segment.

### 9. Package each pick
For each concept deliver: segment and situation, angle and technique (named), the exact hook line, first frame, proof, belief shift, CTA, why it should work (tied to evidence), why it could lose, and a test note. Video concepts get a script architecture; statics get the headline, sub and fact line ready for `ad-variants`.

### 10. Close
Add every delivered concept to the concept bank with status `proposed`. Run the copy through your slop or style check before anyone else reads it.

## Hard rules

- A new background or a new hero is not a new concept. Motive, belief, mechanism or proof must change.
- Numbers on a creative are claims. Unverified numbers do not ship as facts.
- AI imagery may build the scene; it never "improves" the product (bigger portion, richer texture, extra features). Close-ups of the product are real photos.
- Never copy a competitor's footage, words or marks. Transfer the mechanism only.
- Never say a score predicts performance.

## Output

A markdown brief: the portfolio table (id, segment, motive, format, hook, score), then one block per concept as in step 9, then open questions (claims to confirm, assets needed). Plus the updated `concepts.json`.

## Failure modes

| Symptom | Fix |
|---|---|
| All concepts share a motive | Re-run step 5 with the motive matrix in `references/angles-hooks.md` |
| Scorer flags many duplicates | Change belief or proof, not the visual |
| Hooks could sell any product | Rewrite with a product-specific detail from the ledger |
| No proof for the best idea | Mark `needs_verification` and ask, or cut |

## See also

`ad-library-scan` (input), `ad-variants` and `product-photoshoot-prompts` (production), `ad-launch-checklist` (test budget).
