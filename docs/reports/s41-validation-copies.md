# S41: every choice made on validation, derived again without the copied reviews

**What was wrong.** 22 of the 87 safety-validation reviews and 2 of the 460 main validation reviews are the same text as a training or pilot review, once case and punctuation are
ignored. (An earlier message said 25 of 87. That counted pairs; it is 22 different reviews.) Validation chose the temperatures, the thresholds and the epoch to keep.

**What this is.** Report only. The served model and its threshold file are unchanged. Each old value was first reproduced exactly from the full validation set, then derived again
without the copies. Both columns use the corrected sealed set, so a difference is the effect of the validation copies alone.
Data: `reports/intent/s41_rescore/validation.json` and `validation_sets.json`. Code: `engine/intent/s41_validation.py`, `s41_validation_sets.py`.

## Result

- **No reported verdict changes** (Amendments 14 to 18, S40, run 3 against run 2, the five seeds), **for the models as they were trained.**
- **Served model:** no threshold moves by more than 0.0006. Nothing changes on the original sealed set, fresh15, fresh17's natural mix or the safety set; on fresh18 (A18) one more
  complaint is routed, 284/301 -> 285/301.
- **Largest change: run 4's urgency score on fresh16 (A16), 0.807 -> 0.731,** so its lead over run 2 falls from +0.085 to +0.009. One of the 8 "high" validation
  reviews was a copy; without it run 4's "high" threshold drops from 0.568 to 0.223. A16 had already failed on other criteria. A threshold fitted on 7 or 8 reviews is fragile;
  the served model's own "high" threshold rests on the same reviews, and did not move.
- **Served model's epoch:** epoch 7 stays the choice whatever the two copies were scored at the other epochs. This is a bound, not a guess.
- **Not settled: the kept epoch of 13 of 15 training runs**, including run 3, both run 4 arms and 9 of 10 seed runs. Their other epochs were never saved, so whether another epoch would have been
  kept cannot be computed. None of these models is served. Settling it needs new training runs.

## Served model: thresholds

| Task | Temperature, old | new | Abstain below, old | new | "High" threshold, old | new |
|---|---|---|---|---|---|---|
| needs_action | 1.4057 | 1.4072 | 0.8844 | 0.8842 | - | - |
| broad_intent | 1.1935 | 1.1955 | 0.8472 | 0.8466 | - | - |
| sentiment | 1.1801 | 1.1810 | 0.8003 | 0.8000 | - | - |
| urgency | 1.3057 | 1.3070 | 0.8801 | 0.8799 | 0.3780 | 0.3780 |

## Every choice, and the results that used it

| Choice | Old | New | Result that used it | Old | New | Verdict |
|---|---|---|---|---|---|---|
| Served thresholds | see above | see above | A14 C3, live-service arithmetic | 101/107 | 101/107 | same (FAIL) |
| | | | A14 C1, urgent reviews routed (reviews) | 142/142 | 142/142 | same |
| | | | A15, fresh15 reviews routed | 553/2000 | 553/2000 | same: 0 reviews routed differently |
| Laptop thresholds (A14 as registered), urgency "high" | 0.385 | 0.333 | A14 C3, laptop arithmetic | 103/107 | 103/107 | same (pass, corrected set) |
| Routing floor (A17) | 0.07 | 0.07 | A17, fresh17 | 1 of 4,200 reviews routed differently | | same |
| | | | A18 recall, fresh18 | 284/301 = 0.9435 | 285/301 = 0.9468 | same |
| Run 4 arm (A16) | H128 | H128 | A16, run 4 urgency macro-F1 on fresh16 | 0.807 | 0.731 | same (not met) |
| Listing threshold (S40) | 0.95 | 0.95 | S40 recall, natural mix | 134/260 | 133/260 | same (FAIL) |
| | | | S40 recall, 4-5 stars | 84/301 | 84/301 | same (FAIL) |

## Safety threshold (fitted on the 87 safety-validation reviews, the set with the most copies)

Labelled reviews used: 80 before, 60 after; "high" ones 17 -> 15. Recall and precision are on the safety TEST set.

| Model | Threshold, old | new | Recall, old | new | Precision, old | new |
|---|---|---|---|---|---|---|
| run2 | 0.1455 | 0.1457 | 0.865 | 0.865 | 0.643 | 0.643 |
| run2_local | 0.2133 | 0.2137 | 0.781 | 0.781 | 0.672 | 0.672 |
| run3 | 0.2810 | 0.2811 | 0.931 | 0.931 | 0.635 | 0.635 |
| run3_fp32_cpu | 0.2815 | 0.2815 | 0.931 | 0.931 | 0.635 | 0.635 |
| run3_int8_linear | 0.0691 | 0.0691 | 0.708 | 0.708 | 0.639 | 0.639 |
| run3_int8_full | 0.0670 | 0.0671 | 0.742 | 0.742 | 0.629 | 0.629 |
| run3_int8_perchannel | 0.0799 | 0.0795 | 0.650 | 0.650 | 0.713 | 0.713 |
| run3_int8_perchannel_full | 0.0655 | 0.0556 | 0.750 | 0.846 | 0.608 | 0.509 |
| run3_int8_ffn_full | 0.0708 | 0.0659 | 0.719 | 0.723 | 0.693 | 0.639 |

The fourth-decimal changes come from the refitted temperature (the 2 main copies), not from the 22 safety copies. Two compressed run 3 variants move visibly. Neither was ever served or chosen. The run 3 against run 2 comparison does not change.

Five seeds, safety training data in minus out: recall -0.030 (-0.207 to +0.147) -> +0.002 (-0.200 to +0.203); precision +0.135 (-0.072 to +0.342) -> +0.116 (-0.140 to +0.372). Outcome: INCONCLUSIVE -> INCONCLUSIVE.

## Early stopping

The kept epoch's validation answers are stored, so its score without the copies is exact. For the other epochs only the scores were logged, so the table uses the largest change that
removing two reviews can cause. "Certain" means no possible outcome picks another epoch.

| Run | Kept epoch | Score | Lead over next best | Certain? | Epochs that remain possible |
|---|---|---|---|---|---|
| run2 | 7 | 0.7267 | 0.0318 | yes | 7 |
| run2_local | 7 | 0.7367 | 0.0022 | NO | 7, 9 (or later) |
| run3 | 11 | 0.7680 | 0.0170 | NO | 5, 11 |
| seed_A42 | 8 | 0.7200 | 0.0025 | NO | 7, 8, 9, 10, 11 (or later) |
| seed_A43 | 10 | 0.7352 | 0.0100 | NO | 7, 10, 13 (or later) |
| seed_A44 | 10 | 0.7589 | 0.0145 | yes | 10 |
| seed_A45 | 9 | 0.7331 | 0.0028 | NO | 7, 9, 10, 11, 12 (or later) |
| seed_A46 | 7 | 0.7382 | 0.0043 | NO | 7, 8, 9, 10 (or later) |
| seed_B42 | 8 | 0.7463 | 0.0066 | NO | 8, 9, 11 (or later) |
| seed_B43 | 5 | 0.7431 | 0.0018 | NO | 5, 8 (or later) |
| seed_B44 | 9 | 0.7469 | 0.0029 | NO | 9, 10, 11 (or later) |
| seed_B45 | 9 | 0.7487 | 0.0285 | NO | 4, 9 |
| seed_B46 | 7 | 0.7067 | 0.0108 | NO | 4, 7 |
| run4_H128 | 10 | 0.7453 | 0.0083 | NO | 10, 11, 12, 13 (or later) |
| run4_HT128 | 6 | 0.7183 | 0.0123 | NO | 5, 6, 7, 8, 9 (or later) |

## All 18 model variants on the original sealed set

288 figures were recomputed (accuracy, macro-F1, coverage and precision, four tasks); 9 change, by at most 0.0045.

## Limits

- "No verdict changes" is about the trained models as they are. For runs marked NO, a different epoch could have been kept, and this report cannot say what that model would have scored.
- Runs without stored full-precision outputs were recomputed from probabilities stored to 6 decimals; the refitted temperatures agree with the published ones to 3e-06.
- fresh15 and the safety reviews were scored again on free Kaggle CPUs with the served model file (sha256 `33158169d014...`) and the production arithmetic.
- Run 1 has no epoch log, so its early stopping was not checked.
- An independent verifier recomputed the copies, the served temperatures, the A14, A15, A17 and A18 effects, run 4's urgency change, run 3's safety threshold and three early-stopping
  rows with its own code, and all matched. It did not recompute the S40 rows, the abstain thresholds, the other early-stopping rows or the five-seed safety numbers.
- Labels are SILVER.
