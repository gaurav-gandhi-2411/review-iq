# Do the models share mistakes with the judges? (S41, 2026-12-28, report only)

**No sign that gpt-oss-20b flatters the two-model rule.** It agrees with the four AI judges about as much as they agree with each other on the natural mix, and less than they do on 4-5 star reviews.
This does not prove the labels are right: a mistake that all the models make is invisible here, and only people can measure it. The Amendment 19 verdict (primary PASS, strict FAIL) does not change.

Method: `engine/intent/shared_errors.py`, pushed in `19735cb2` before any agreement figure was looked at (the Amendment 19 precision and recall were already known). Stored outputs only, no GPU.
Data: `reports/intent/fresh19/shared_errors.json`. Brackets are 95 percent intervals from 10,000 resamples of reviews.

## 1. Agreement

Kappa is agreement beyond chance. "Yes" agreement looks only at reviews that at least one of the pair flags. Raw agreement is high for everyone because most reviews need no action.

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

A like-for-like swap: hold one judge out, let the other three decide what is true, and use either gpt-oss-20b or the held-out judge as the second reader after our model. A judge belongs to the group whose shared
mistakes we worry about. If gpt-oss-20b scored higher than a judge does, the gap would be the extra flattery.

| Reviews | Precision with 20b minus precision with a judge (mean of 4) | Reading |
|---|---|---|
| Natural mix | -0.022 [-0.046, 0.002] | No inflation seen; at most about 0.2 points |
| 4-5 stars | -0.043 [-0.078, -0.009] | None: gpt-oss-20b scores lower than a judge would |

It varies by judge: gpt-oss-20b scores a little higher than mistral (by 0.039 on the natural mix and 0.022 on 4-5 stars), about the same as llama3.1 or lower, and clearly lower than qwen3 and gemma2, which are stricter.

**What it would take to lose the pass.** Precision falls below 0.80 only if this many confirmed reviews are really mistakes:

- 4-5 stars: 15 of 174 (8.6 percent). **This is a thin margin.**
- Natural mix: 38 of 281 (13.5 percent).

## 3. The other possible source: our own model

**Our model learned from labels made by these same judges**: llama3.1 and qwen3, with mistral breaking ties (Amendment 5). Gemma2 did not label its training data. If it had picked up its teachers' habits, it should agree
least with gemma2. It does, clearly on 4-5 stars (0.492 against 0.540 to 0.576) and barely on the natural mix. gpt-oss-20b, which learned from none of them, agrees with gemma2 most on 4-5 stars (0.631).

That fits our model sharing some mistakes with its teachers. It does not prove it, and the size has not been measured. In total our model still agrees with the judges less than they agree with each other.

## What this check cannot show

- Mistakes common to all six models. The next check that could show them is people reading listed reviews: the S40 plan asks for about 300 before any brand sees the list.
- Agreement mixes accuracy with shared mistakes. Lower agreement makes extra flattery unlikely; it does not prove that the errors are independent.
- gpt-oss-20b used a different prompt from the judges and read only the first 1,500 characters. Both could lower its agreement.
