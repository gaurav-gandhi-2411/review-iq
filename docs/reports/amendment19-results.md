# Amendment 19 results: the two-model listing rule passes the primary test and fails the strict one

**Only one of the two versions passes.** On the registered PRIMARY scoring the rule passes all four marks. On the STRICT scoring, where a review the judges could not agree on counts as a wrong listing,
it fails one: precision on 4-5 star reviews is 174/235 = 0.740, and 0.80 was needed. The registered decision uses the primary version, so the verdict is **PASS (firm)**.

Rule: list a review only if the served model gives p(needs action) >= 0.5 AND gpt-oss-20b also says it needs action. Registered in `docs/specs/review-intent.md` (Amendment 19, #736) before the draw
(#740); labels were committed (#746) before scoring; scored once. Labels are SILVER: at least 3 of 4 AI judges agree, with no human check. Data: `reports/intent/fresh19/result.json`.

## Pass marks

| Reviews | Measure | Needed | Primary | 95 percent interval | | Strict | |
|---|---|---|---|---|---|---|---|
| Natural mix (2,099) | Precision | 0.80 | 281/305 = 0.921 | 0.886 to 0.947 | met | 281/336 = 0.836 | met |
| | Recall | 0.60 | 281/332 = 0.846 | 0.804 to 0.881 | met | same | met |
| 4-5 stars (8,694) | Precision | 0.80 | 174/200 = 0.870 | 0.816 to 0.910 | met | 174/235 = 0.740 | **missed** |
| | Recall | 0.50 | 174/316 = 0.551 | 0.4955 to 0.6045 | met | same | met |

"Firm" means both primary precision lower bounds are at least 0.80. It says nothing about recall: the lower bound for 4-5 star recall is 0.4955, just under its 0.50 mark.

## All four ways of listing, on the same reviews

<!-- METRICS:HISTORICAL -->

| Reviews | Rule | Precision | Strict precision | Recall | Listed per 1,000 | Sent to the LLM |
|---|---|---|---|---|---|---|
| Natural mix | **Two-model** | 281/305 = 0.921 | 0.836 | 281/332 = 0.846 | 160 | 19.9% |
| | gpt-oss-20b alone | 305/370 = 0.824 | 0.716 | 305/332 = 0.919 | 203 | 100% |
| | Our model, 0.5 | 299/370 = 0.808 | 0.717 | 299/332 = 0.901 | 199 | 0% |
| | Our model, 0.95 | 159/167 = 0.952 | 0.914 | 159/332 = 0.479 | 83 | 0% |
| 4-5 stars | **Two-model** | 174/200 = 0.870 | 0.740 | 174/316 = 0.551 | 27 | 4.5% |
| | gpt-oss-20b alone | 251/422 = 0.595 | 0.511 | 251/316 = 0.794 | 56 | 100% |
| | Our model, 0.5 | 205/344 = 0.596 | 0.523 | 205/316 = 0.649 | 45 | 0% |
| | Our model, 0.95 | 70/79 = 0.886 | 0.795 | 70/316 = 0.222 | 10 | 0% |

<!-- /METRICS:HISTORICAL -->

gpt-oss-20b alone and our model at 0.5 also meet the marks on the natural mix on the primary scoring (both miss them on the strict one), but both miss precision on 4-5 stars. Our model at 0.95 misses recall on both.

## Two-model rule minus each other rule (paired, 95 percent interval)

| Reviews | Compared with | Precision | Recall |
|---|---|---|---|
| Natural mix | gpt-oss-20b alone | +0.097 [0.068, 0.128] | -0.072 [-0.102, -0.046] |
| | Our model, 0.5 | +0.113 [0.083, 0.146] | -0.054 [-0.080, -0.031] |
| | Our model, 0.95 | -0.031 [-0.073, 0.014] | +0.368 [0.315, 0.421] |
| 4-5 stars | gpt-oss-20b alone | +0.275 [0.226, 0.324] | -0.244 [-0.292, -0.196] |
| | Our model, 0.5 | +0.274 [0.227, 0.323] | -0.098 [-0.131, -0.067] |
| | Our model, 0.95 | -0.016 [-0.089, 0.058] | +0.329 [0.273, 0.389] |

The rule buys precision by giving up recall. It is not a better detector than gpt-oss-20b; it is a cleaner, cheaper list that finds fewer problems.

## By category

| Reviews | Category | Precision | Strict precision | Recall |
|---|---|---|---|---|
| Natural mix | Apparel | 154/166 = 0.928 | 154/183 = 0.842 | 154/175 = 0.880 |
| | Beauty | 62/64 = 0.969 | 62/72 = 0.861 | 62/76 = 0.816 |
| | Food | 65/75 = 0.867 | 65/81 = 0.802 | 65/81 = 0.802 |
| 4-5 stars | Apparel | 112/130 = 0.862 | 112/158 = 0.709 | 112/180 = 0.622 |
| | Beauty | 24/26 = 0.923 | 24/28 = 0.857 | 24/57 = **0.421** |
| | Food | 38/44 = 0.864 | 38/49 = 0.776 | 38/79 = **0.481** |

**On 4-5 star beauty and food reviews the rule finds fewer than half of the problems.** Apparel carries the overall 0.551, and also causes most of the strict miss: 28 of the 35 disputed reviews are apparel. The marks were registered for the total, not per category.

## Expected before the draw, and found

Natural mix: precision expected 0.88 to 0.94, found 0.921; recall expected 0.74 to 0.82, found 0.846. 4-5 stars: precision expected 0.77 to 0.86, found 0.870; recall expected 0.55 to 0.67, found 0.551,
the bottom of the range. The strict version was expected to fail on 4-5 stars, and it did.

## Independent check

A verifier recomputed the labels, all four rules, the categories, the paired differences and the verdicts from the raw judge and model files with its own code: 331 comparisons, 0 mismatches. It also confirmed
the pinned builds, that the amendment and scorer were committed before the draw and not changed since, and that the labels were committed before the result existed. It did not re-run any model or re-check the draw.

## Limits

- In the 4-5 star list, 174 of 235 reviews are confirmed problems, 26 are wrong and 35 are disputed by the judges. A merchant would see all 235.
- gpt-oss-20b may share mistakes with the four AI judges, which would flatter the rule. No merchant or other person has checked a label.
- The three categories have equal weight here, so a real brand's numbers will differ.
- By category, some precision lower bounds are under 0.80: food in the natural mix (0.772) and all three categories on 4-5 stars (0.733 to 0.792).
- **One registered detail was not in the code:** the spec says gpt-oss-20b gets one retry on an empty answer, but the runner has no such retry. There were 0 empty answers, so nothing changed.
- The run's status file does not record the 20b's effort and token cap. The script Kaggle ran was downloaded and shows the registered settings: effort low, 1,500 tokens.
- Seven of the 10,800 reviews are quoted in a tracked file and were left out, as registered (1 natural mix, 6 with 4-5 stars).
- The labelling jobs were started a few minutes before the sealed set was committed. All uploaded texts match the committed hashes, and no result had been read (#740).

## What happens next

As registered: the baseline comparison, then a demo as a draft PR. There is no further amendment on this rule. Nothing is enabled: the router and reply drafting stay OFF.
