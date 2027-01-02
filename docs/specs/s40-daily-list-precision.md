# Daily problem list: a stricter needs-action threshold (S40, 2026-12-26)

**Registered before any number below was computed.** GG approved a demo only. The demo needs a list that is mostly right, so this spec picks a
threshold on validation data and measures it once on stored predictions. The commit that adds this file holds the rule and the code, and no result.

**Question:** is there a threshold on the served model's `p(needs_action = yes)` at which a listed review really needs action at least 80 percent
of the time, overall and among 4-5 star reviews, while still finding a useful share of the problems?

## What was already known when this was written

- fresh17 and fresh18 are **not fresh for this question**. Each was used once, for the router's recall (Amendments 17 and 18). This is a
  **secondary analysis**; a pass here is weaker evidence than a pass on a new set.
- Known results on them: at the loose router setting (R1+), recall on fresh18 is 284 of 301 and 818 of 7,673 gold-no reviews are flagged
  (precision 25.8 percent). gpt-oss-20b alone: 259 of 301 found, 166 gold-no flagged (precision 60.9 percent). fresh17 Block A: 250 of 260
  found, 534 of 1,800 routed.
- Not known: precision at any other threshold on fresh17 or fresh18. Nobody has looked.
- Label counts by star rating on the validation data were read, to check that the rule below can be computed. No validation prediction was read.
- Labels are SILVER (agreement of LLM judges), not human labels.

## Inputs (all stored; no new model run)

| Set | Use | Source |
|---|---|---|
| V | choose the threshold | scale validation split, natural mix, English only (451 of 460); committed `run2_cpu/onnx_static_int8_x64` probabilities |
| T | choose the threshold, 4-5 stars only | Amendment 16 `val16`; stored pinned logits |
| fresh17 Block A (1,800) | measure, **overall** | stored pinned logits |
| fresh18 (8,100, all 4-5 stars) | measure, **4-5 stars** | stored pinned logits |
| fresh17 4-5 stars (Blocks A and B) | replicate of the 4-5 star result, not gating | stored pinned logits |

The model is the served one (run 2, static int8, x64 thresholds) under the pinned numerics. The score is the calibrated `p(needs_action = yes)`.

## Rule for choosing the threshold (validation only)

A review is listed if `p(yes) >= tau`. Grid: 0.10, 0.11, ... 0.99.

- *Overall precision* is estimated on V.
- *4-5 star precision and recall* are estimated on V and T together. T was drawn from problem-word and long reviews, so its raw rate is far too
  high. Each 4-5 star review falls in one of four cells (problem word yes or no, by over 128 tokens yes or no). Within a cell, V and T items are
  uniform draws, so each item gets the weight (cell share in the corpora, averaged over the three categories) / (items in that cell). Cell shares
  come from 5,000 random 4-5 star reviews per category (seed 42), using text and stars only.
- **tau = the smallest grid value where both precisions are at least 0.80, at that value and at the next two grid values,** with at least 10
  listed reviews in each estimate at tau.
- If no value qualifies: tau = the grid value with the highest 4-5 star precision among those with estimated 4-5 star recall of at least 0.50.
  That is reported as "not reachable on validation" and still measured, so the failure has a size.

## Measurement, once

At tau, for each measuring set: precision, recall, and list size per 1,000 reviews, each with a Wilson 95 percent interval. Reviews the judges
could not agree on are left out of precision and recall, are counted in the list size, and are counted as wrong in a second, stricter precision.

**Useful recall** is fixed now: at least 0.60 overall and at least 0.50 among 4-5 star reviews. Below that the list misses about half of what it exists to find.

| Verdict | Condition (at tau) |
|---|---|
| **PASS** | point precision >= 0.80 and useful recall, on both fresh17 Block A and fresh18 |
| PASS, firm | PASS and both precision lower bounds >= 0.80 |
| **FAIL** | anything else. **Steps 3 (baseline comparison) and 4 (demo) are then not started** |

## Reported, never used to choose or to pass

- The full precision and recall curve on each measuring set, and the best recall at precision >= 0.80 that any threshold would give *in
  hindsight*. This separates "we picked the wrong threshold" from "no threshold works". It is optimistic by construction.
- gpt-oss-20b alone, and "listed by the model at tau AND gpt-oss-20b says yes", from stored rows.
- Precision by category.

## Limits

- The sets are balanced across three categories. Precision depends on how common problems are, so a real brand's precision will differ.
- "Needs action" is the judges' reading of the spec's definition, not a merchant's opinion.

**Note added 2026-12-26, after the result:** "each was used once" above is wrong. fresh17 was also used in the S32 check, and fresh18 in Amendment 18's
120b secondary. Neither looked at precision by threshold. The rule is unchanged.

Code: `engine/intent/daily_list.py`. Results: `reports/intent/daily_list/`. An independent verifier recomputes every reported number.
