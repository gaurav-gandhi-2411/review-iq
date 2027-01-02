# Do the models share mistakes with the judges? (S41, 2026-12-28, report only)

**No sign that gpt-oss-20b flatters the two-model rule.** It agrees with the four AI judges about as much as they agree with each other on the natural mix, and less than they do on 4-5 star reviews.
If there is inflation, the largest any comparison here supports is about 4 points on the natural mix and 2 on 4-5 stars (section 2).
This does not prove the labels are right: a mistake that all the models make is invisible here, and only people can measure it. The Amendment 19 verdict (primary PASS, strict FAIL) does not change.

Method: `engine/intent/shared_errors.py`, pushed in `19735cb2` before any agreement figure was looked at (the Amendment 19 precision and recall were already known). Stored outputs only, no GPU.
Data: `reports/intent/fresh19/shared_errors.json`. Brackets are 95 percent intervals from 10,000 resamples of reviews.

## 1. Agreement

Kappa is agreement beyond chance. "Yes" agreement is twice the reviews both flag, divided by all their flags together (Dice). Raw agreement is high for everyone because most reviews need no action.

<!-- METRICS:HISTORICAL -->

| Reviews | Pair | Raw | Kappa | "Yes" agreement |
|---|---|---|---|---|
| Natural mix (2,099) | Judges with each other (6 pairs) | 0.922 | 0.746 [0.718, 0.772] | 0.792 [0.767, 0.814] |
| | gpt-oss-20b with the judges (4 pairs) | 0.922 | 0.751 [0.722, 0.777] | 0.798 [0.774, 0.821] |
| | **Difference** | -0.000 | **+0.005 [-0.016, 0.026]** | +0.006 [-0.011, 0.023] |
| | Our model with the judges | 0.918 | 0.733 [0.704, 0.762] | 0.783 [0.758, 0.807] |
| 4-5 stars (8,694) | Judges with each other | 0.970 | 0.667 [0.639, 0.695] | 0.682 [0.655, 0.709] |
| | gpt-oss-20b with the judges | 0.961 | 0.604 [0.573, 0.634] | 0.624 [0.594, 0.653] |
| | **Difference** | -0.009 | **-0.063 [-0.090, -0.037]** | -0.058 [-0.084, -0.034] |
| | Our model with the judges | 0.960 | 0.541 [0.504, 0.576] | 0.562 [0.526, 0.596] |

**Kappa with each judge**

| Reviews | | llama3.1 | qwen3 | gemma2 | mistral |
|---|---|---|---|---|---|
| Natural mix | gpt-oss-20b | 0.777 | 0.740 | 0.721 | 0.766 |
| | The other three judges, on average | 0.768 | 0.752 | 0.738 | 0.725 |
| | Our model | 0.777 | 0.702 | 0.696 | 0.757 |
| 4-5 stars | gpt-oss-20b | 0.619 | 0.550 | 0.631 | 0.618 |
| | The other three judges, on average | 0.700 | 0.644 | 0.671 | 0.654 |
| | Our model | 0.576 | 0.540 | 0.492 | 0.557 |

<!-- /METRICS:HISTORICAL -->

On the natural mix gpt-oss-20b is slightly closer to llama3.1 and mistral than the other judges are. On 4-5 star reviews it is further from every judge.

## 2. How much could it inflate the precision?

The precision in question (consensus / strict, with recall): natural mix 0.921 / 0.836, recall 0.846; 4-5 stars 0.870 / 0.740, recall 0.551. The 4-5 star strict figure is already under 0.80.

The test: hold one judge out, let the other three decide what is true (at least 2 of 3), and use either gpt-oss-20b or the held-out judge as the second reader after our model. A judge belongs to the group whose shared
mistakes we worry about, so gpt-oss-20b scoring above a judge could be a sign of extra flattery. It could also just mean that the judge is less strict: a reader that flags less is usually right more often.

| Held-out judge (reviews listed with it; with gpt-oss-20b: 336 and 235) | Natural mix: precision with 20b minus with the judge | 4-5 stars |
|---|---|---|
| llama3.1 (351; 255), **closest in strictness** | +0.002 [-0.030, 0.033] | -0.026 [-0.066, 0.016] |
| mistral (371; 273), least strict | **+0.039 [0.010, 0.070]** | +0.022 [-0.020, 0.065] |
| qwen3 (274; 186), stricter | -0.066 [-0.094, -0.041] | -0.089 [-0.134, -0.047] |
| gemma2 (273; 194), stricter | -0.062 [-0.092, -0.034] | -0.079 [-0.121, -0.038] |
| Mean of the four | -0.022 [-0.046, 0.002] | -0.043 [-0.078, -0.009] |

- **Best single comparison (llama3.1): no inflation seen.** The interval still allows about 3 points on the natural mix and 2 on 4-5 stars.
- **Least favourable (mistral):** 3.9 points on the natural mix, clearly above zero, and 2.2 points on 4-5 stars, not clearly above zero. Mistral lists more reviews, which may explain it.
- The mean hides these differences, so it should not be read as a limit.
- Rough worst case, using the top of mistral's intervals (7.0 and 6.5 points): consensus precision would be about 0.85 on the natural mix and just above 0.80 on 4-5 stars. The strict natural-mix figure would fall
  to about 0.77, under its mark. This only illustrates the size: the test uses a slightly different truth (2 of 3 judges, not 3 of 4).

The per-judge intervals were added after the first run, on the verifier's advice; every other number stayed the same.

**What it would take to lose the primary pass.** Consensus precision falls below 0.80 only if this many confirmed reviews are really mistakes:

- 4-5 stars: 15 of 174 (8.6 percent). **This is a thin margin.**
- Natural mix: 38 of 281 (13.5 percent).

## 3. The other possible source: our own model

**Our model learned from labels made by these same judges**: llama3.1 and qwen3, with mistral breaking ties (Amendment 5). Gemma2 did not label its training data. If it had picked up its teachers' habits, it should agree
least with gemma2. On 4-5 stars it does (0.492 against 0.540 to 0.576), while gpt-oss-20b, which learned from none of them, agrees with gemma2 most (0.631).
On the natural mix there is no such sign: gemma2 and qwen3 are level for our model, and gpt-oss-20b also agrees least with gemma2 there.

So 4-5 star reviews give a hint that our model shares some mistakes with its teachers. It is not proof, and the size has not been measured. Overall our model agrees with the judges less than they agree with each other on
4-5 stars; on the natural mix the difference is not clear (-0.013 [-0.036, 0.010]).

## What this check cannot show

- Mistakes common to all six models. The next check that could show them is people reading listed reviews: the S40 plan asks for about 300 before any brand sees the list.
- Agreement mixes accuracy with shared mistakes. Lower agreement argues against extra flattery; it does not prove that the errors are independent.
- gpt-oss-20b used a different prompt from the judges and read only the first 1,500 characters. Both could lower its agreement.

## Independent check

A verifier recomputed 900 numbers with its own code from the raw judge and model files: 0 mismatches. It found the first version's wording too strong ("at most about 0.2 points"), a wrong definition of "yes" agreement, and a
missing caution in section 3. All three are corrected above. It could not check what was looked at before the method was pushed. The per-judge intervals were added after its check; it had computed two of the eight itself,
and they match.
