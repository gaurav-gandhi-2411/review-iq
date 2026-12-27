# S41: corrected scores of the original sealed set, without the six copied reviews

**What was wrong.** Twelve of the 763 reviews in the original sealed test set are the same text as a training or pilot review once case and punctuation are ignored.
Six were already left out, so results used 757. The other six (`scale-vernacular-0021, 0024, 0028, 0031, 0087, 0101`; 1 training copy, 5 pilot copies) were still scored. The first draws compared the raw text, so "Pesa vasool, good item" and
"pesa vasool good item" counted as two different reviews. #738 fixes the cause.

**What this is.** The 37 published model, comparison, router and seed results on this set, computed again without the six by the code that produced them. The serving
benchmarks (`reports/serving/v2_classify_*.md`) also used the set; their latency and parity checks were not recomputed. No model was run. With the old exclusions
**all 37 results match the published files exactly**, so every difference below comes from removing the six reviews.
Data: `reports/intent/s41_rescore/rescore.json`. Code: `python -m engine.intent.s41_rescore`.

## Result

- **Scores barely move.** Across the 18 model variants, accuracy moves by at most 0.0036 and macro-F1 by at most 0.0057.
- **Run 3: still not promoted**, for the same reasons. The five-seed comparison is still inconclusive.
- **gpt-oss-20b comparisons:** no "separated / not separated" verdict changes. The matched comparisons on 300 reviews do not change at all: none of the six
  is among them (checked). The same holds for the paired few-shot and the Groq-against-Kaggle agreement results.
- **Simple baselines** (majority class, TF-IDF, single judges) were recomputed too; the TF-IDF and majority rows are below.
- **Amendment 14 router: one criterion (C3) changes, and it does not make the router ready.**
  - On the numbers it was judged on (laptop arithmetic, S27), criterion C3 now **passes**: 103/107 = 0.963, lower bound 0.908. Before: 106/111, lower bound 0.8989,
    a miss by 0.0011. C1 and C4 use other reviews and still pass, so on those decisions all the criteria would now hold.
  - With the arithmetic the live service uses, C3 still **fails**: 101/107 = 0.944 (0.95 needed), lower bound 0.883.
  - **The recorded verdict does not change.** The correction was made after seeing the result, and on the decisions served today the rule still reads "must not be enabled".
    The router stays OFF. Amendment 17, on a fresh set, also
    failed one of its criteria (4-5 star recall).

## Router, Amendment 14 (sealed-set part)

| | Reviews | Sent to the LLM | needs_action recall | 95 percent interval | C3 |
|---|---|---|---|---|---|
| Registered run (laptop arithmetic), old | 757 | 208 = 0.275 | 106/111 = 0.955 | 0.8989 to 0.9806 | FAIL |
| Registered run (laptop arithmetic), new | 751 | 205 = 0.273 | 103/107 = 0.963 | 0.9078 to 0.9854 | pass |
| Live-service arithmetic, old | 757 | 214 = 0.283 | 104/111 = 0.937 | 0.8755 to 0.9691 | FAIL |
| Live-service arithmetic, new | 751 | 211 = 0.281 | 101/107 = 0.944 | 0.8830 to 0.9740 | FAIL |

## Run 3 minus run 2 (macro-F1; the tolerance is -0.02)

| Task | Old | New | New 95 percent interval |
|---|---|---|---|
| needs_action | -0.0181 | -0.0187 | -0.0385 to +0.0019 |
| broad_intent | -0.0066 | -0.0078 | -0.0466 to +0.0311 |
| sentiment | -0.0059 | -0.0060 | -0.0285 to +0.0147 |
| urgency | -0.0084 | -0.0056 | -0.0360 to +0.0249 |

Verdict, old: NEGATIVE RESULT (not promoted). New: NEGATIVE RESULT (not promoted).

Five seeds, mean macro-F1 difference (needs_action, broad_intent, sentiment, urgency): old +0.0090, +0.0083, +0.0027, -0.0037; new +0.0104, +0.0089, +0.0040, -0.0031. Outcome, old: INCONCLUSIVE. New: INCONCLUSIVE.

## gpt-oss-20b beside our model (accuracy)

All sealed reviews, zero-shot, first registered prompt settings (`moat_compare_20b`). "Separated" means the interval of the paired difference excludes zero at both
operating points. Reviews the 20b gave no usable answer for count as wrong (5 to 9 per task).

| Task | Our model, old | new | 20b, old | new | Verdict, old | new |
|---|---|---|---|---|---|---|
| needs_action | 690/717 = 0.962 | 685/711 = 0.963 | 663/717 = 0.925 | 657/711 = 0.924 | our model higher, separated | our model higher, separated |
| broad_intent | 643/700 = 0.919 | 639/694 = 0.921 | 607/700 = 0.867 | 602/694 = 0.867 | our model higher, separated | our model higher, separated |
| sentiment | 638/673 = 0.948 | 633/667 = 0.949 | 641/673 = 0.952 | 635/667 = 0.952 | not separated | not separated |
| urgency | 671/703 = 0.954 | 667/699 = 0.954 | 613/703 = 0.872 | 610/699 = 0.873 | our model higher, separated | our model higher, separated |

Accuracy is not the whole story for the listing task: on 4-5 star reviews the 20b is much more precise than our model at its loose setting
(`docs/reports/a18-fresh18-results.md`).

## Baselines on the same reviews (accuracy)

| Task | Majority class, old | new | TF-IDF + logistic regression, old | new |
|---|---|---|---|---|
| needs_action | 0.845 | 0.850 | 0.913 | 0.916 |
| broad_intent | 0.736 | 0.739 | 0.856 | 0.859 |
| sentiment | 0.804 | 0.808 | 0.889 | 0.889 |
| urgency | 0.885 | 0.886 | 0.922 | 0.923 |

All 18 model variants, task by task: `reports/intent/s41_rescore/variants.md`.

## Limits

- An independent verifier recomputed the accuracy and macro-F1 of all 18 variants, the router, run 3 and 20b numbers with its own code. It did not recompute the
  TF-IDF baselines, the coverage and precision columns or the five-seed means.
- Labels are SILVER (a panel of four LLM judges), as before.
- The original files keep their published numbers and point here. The verdict texts in the spec are not edited.
- 24 validation reviews are also copies (2 main, 22 safety). Their effect on thresholds and early stopping is a separate report.
