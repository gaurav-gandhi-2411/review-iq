# Daily problem list, stricter threshold: FAIL (recall too low)

Rule: `docs/specs/s40-daily-list-precision.md`, pushed in `baa96367` before any number was computed. Measured once, 2026-12-26.
Artifacts: `reports/intent/daily_list/tau.json`, `reports/intent/daily_list/result.json`. Labels are SILVER (LLM judges). This is a **secondary
analysis**: both sets had already been used (fresh17 for Amendment 17 and the S32 check, fresh18 for Amendment 18 and its 120b secondary).

**Result.** The strict list is mostly right but misses too much. At the chosen threshold it finds about half of all problems and about a quarter
of those hidden in 4-5 star reviews. **No threshold on this model alone passes on 4-5 star reviews, so none passes the whole test. As
registered, the baseline comparison and the demo were not started.**

An independent verifier recomputed tau, every count and the verdict with its own code: they match. It also found one false statement
and six smaller faults in the first version of this report; all are corrected here.

## Numbers at tau = 0.95 (chosen on validation only)

| | Overall (fresh17 Block A) | 4-5 stars (fresh18) | 4-5 stars, replicate (fresh17) |
|---|---|---|---|
| Reviews | 1,800 | 8,100 | 3,819 |
| Need action (judges agree) | 260 | 301 | 133 |
| **Precision** (needed >= 0.80) | 134/142 = **0.944** [0.893, 0.971] | 84/98 = **0.857** [0.774, 0.913] | 37/43 = 0.860 [0.727, 0.934] |
| Precision if "judges disagree" counts as wrong | 134/148 = 0.905 [0.847, 0.943] | 84/106 = 0.792 [0.706, 0.859] | 37/47 = 0.787 [0.651, 0.880] |
| **Recall** (needed >= 0.60 / >= 0.50) | 134/260 = **0.515** [0.455, 0.575] | 84/301 = **0.279** [0.231, 0.332] | 37/133 = 0.278 [0.209, 0.360] |
| Listed per 1,000 reviews | 82.2 [70.4, 95.8] | 13.1 [10.8, 15.8] | 12.3 [9.3, 16.3] |
| Verdict | recall missed | recall missed | not gating |

Validation had warned of this: at tau = 0.95 its estimated recall was 0.29 overall and 0.16 on 4-5 stars.

## Was it just the wrong threshold? (hindsight, optimistic, not usable as a result)

- **Overall: yes, partly.** A threshold near 0.45 gives precision 0.80 at recall 0.87.
- **4-5 stars: no.** The best recall any threshold reaches at precision 0.80 is 0.342 on fresh18 and 0.383 on the replicate. At recall 0.50,
  fresh18 precision is 0.733.

The hidden complaints are what a star filter cannot find, so they are the reason for the list. That is the part that fails.

## By category, at tau = 0.95

| | Overall: precision (strict) | recall | 4-5 stars: precision (strict) | recall |
|---|---|---|---|---|
| Apparel | 68/74 = 0.919 (0.872) | 68/109 = 0.624 | 59/68 = 0.868 (0.797) | 59/170 = 0.347 |
| Beauty | 28/28 = 1.000 (0.966) | 28/68 = 0.412 | 6/8 = 0.750 (0.667) | 6/49 = 0.122 |
| Food | 38/40 = 0.950 (0.927) | 38/83 = 0.458 | 19/22 = 0.864 (0.826) | 19/82 = 0.232 |

## gpt-oss-20b, from stored rows

| | Precision | Strict precision | Recall |
|---|---|---|---|
| gpt-oss-20b alone, overall | 235/293 = 0.802 [0.753, 0.844] | 0.706 | 235/260 = 0.904 |
| gpt-oss-20b alone, 4-5 stars | 259/425 = 0.609 [0.562, 0.655] | 0.544 | 259/301 = 0.860 |
| tau 0.95 and gpt-oss-20b yes, overall | 127/130 = 0.977 [0.934, 0.992] | 0.948 | 127/260 = 0.488 |
| tau 0.95 and gpt-oss-20b yes, 4-5 stars | 82/85 = 0.965 [0.901, 0.988] | 0.901 | 82/301 = 0.272 |

## Exploratory, found after the result: both models must agree, at a lower threshold

**Not registered, and seen on sets that are now used up. It does not change the verdict.**

| Model p >= and gpt-oss-20b yes | 4-5 stars: precision (strict) | recall | per 1,000 | Overall: precision (strict) | recall |
|---|---|---|---|---|---|
| 0.3 | 211/263 = 0.802 [0.750, 0.846] (0.730) | 0.701 | 35.7 | 216/241 = 0.896 (0.797) | 0.831 |
| 0.5 | 187/226 = 0.827 [0.773, 0.871] (0.757) | 0.621 | 30.5 | 206/223 = 0.924 (0.827) | 0.792 |
| 0.7 | 162/184 = 0.880 [0.826, 0.920] (0.802) | 0.538 | 24.9 | 193/206 = 0.937 (0.862) | 0.742 |

Neither model clears both bars alone. Together they do here, **on point estimates only**. Reasons for caution:

- The rule was found after looking, and there is no replicate: gpt-oss-20b was never run on fresh17's extra 4-5 star reviews.
- If "judges disagree" counts as wrong, 4-5 star precision drops to 0.730 at 0.3 and 0.757 at 0.5, below the bar.
- gpt-oss-20b may share mistakes with the LLM judges that made the labels, which would flatter it.

A fair test needs a new set, the threshold fixed first, and ideally people checking about 300 listed reviews.

## Deviations

1. A hook refused the commit of `tau.json` (a shell variable in the push command), and the measurement ran in the same batch. So tau was
   computed from validation before the measurement, but was not committed before it. The rule and code that fix tau were already pushed.
2. After registration, the path of one private input file became a command argument. The rule did not change.
3. The scorer was re-run after the verifier's report, to search every threshold for the hindsight line (it had searched steps of 0.01) and to save
   the exploratory table. tau, the measured counts and the verdict are identical in both runs.
4. Not stated in the rule: the cell shares use the corpus's usual 40 to 1,000 character filter, and T items without judge agreement were left out.
   The verifier tried the other reading and other random samples: tau stays 0.95.
