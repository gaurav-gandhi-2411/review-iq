# What a real brand would still need (S41, 2026-12-28)

Written because Amendment 19 passed its primary test. **Nothing here is approved or started.** Whether it is worth building depends on the star-baseline comparison (`docs/specs/s41-baseline-comparison.md`), which has no result yet.

"Today" is VERIFIED from the code on `main` at `68130821`. Days are ESTIMATES of Claude's own working time, including tests, review and CI. They leave out waiting for GG (migrations and UI are GG's to merge) and for brands.

## The four gaps in the brief

| Gap | Today | What is needed | Days |
|---|---|---|---|
| **Stored reviews for new accounts** | New accounts do not store review text, and the API refuses their CSV (`app/api/v2/ingest.py:118`). The database already has the setting and a retention period, but no code in `app/`, `web/` or `scripts/` changes it | An endpoint and a settings control where the brand chooses to store reviews and for how long, with plain consent wording. No migration. GG approves the wording | 0.25 |
| **500-row CSV cap** | `MAX_ROWS = 500`, 5 MB (`app/core/csv_ingest.py:17`) | Raising the number is trivial. The real limit is behind it: at about 2 Groq calls a minute, 500 rows take about 4 hours and 5,000 rows about 42 hours. Needs a progress display and a cap that matches the capacity | 0.25 |
| **"Done" / "Not a problem"** | The corrections API accepts 12 review fields; "needs action" and "done" are not among them (`app/core/corrections/schema.py`) | One migration (label, done state, who and when), the API, two buttons, and tenant-isolation tests | 0.5 |
| **Repeat-problem alert that fires on real data** | Off, and proven only on planted data. It needs near silence outside the spike: at most 3 other complaints on the topic (`app/core/detectors/batch_defect.py`), which a busy product will rarely meet (BELIEVED, not measured) | If the comparison supports it, the alert rule tested there replaces this one. It needs stored "needs action" labels and dates, plus the existing daily sweep | 0.5 |

## Gaps the brief does not list, found while checking

| Gap | Why it matters | Days |
|---|---|---|
| **The two-model rule is not in the product** | The list that passed exists only as an offline test. Production would have to call our private classifier, then gpt-oss-20b on what it flags, and store the answer. The test used a pinned gpt-oss-20b build; another host must be checked against it first | 0.5 |
| **Today's problems page** | Does not exist. Needs loading, empty and error states | 0.5 |
| **Free capacity** | About 4,200 analysed reviews a month for all customers together (from the S40 proposal, not re-measured). A few brands would use it up. More needs a paid plan, which is GG's decision | 0 |
| **One real export file** | No real Judge.me export has been tried. Needs a file from a brand | 0.1 |

**Total for the two tables: about 2.6 days of work**, more if the hosted gpt-oss-20b does not match the tested one. The two sections below come on top. The earlier estimate of one more day for a pilot (`docs/plans/s40-product-proposal.md`) was too low.

## Weak spot: 4-5 star beauty and food reviews (added on GG's instruction)

On 4-5 star reviews the list finds 24 of 57 beauty problems (0.42) and 38 of 79 food problems (0.48), against 112 of 180 in apparel (0.62).
Consensus / strict precision there: beauty 0.923 / 0.857, food 0.864 / 0.776, apparel 0.862 / 0.709.

**Where they get lost** (VERIFIED, `reports/intent/fresh19/shared_errors.json`):

| | Problems | Missed only by our model | Missed only by gpt-oss-20b | Missed by both |
|---|---|---|---|---|
| Beauty | 57 | 18 | 9 | 6 |
| Food | 79 | 19 | 6 | 16 |

Our model is the larger loss. Even if it missed nothing, the list could not pass gpt-oss-20b's own recall: 42 of 57 (0.74) in beauty and 57 of 79 (0.72) in food.

**Likely cause (BELIEVED):** few examples. Our model saw 25 beauty and 28 food problems in 4-5 star reviews during training, against 79 in apparel.

**But more data has been tried once, and it did not raise recall.** Run 4 added labels for up to 33 more beauty and 53 more food problems of this kind. On fresh16's 4-5 star reviews, our model alone at 0.5
(VERIFIED, `reports/intent/fresh19/weak_recall.json`; very small numbers, a direction only):

| | Served model found | Run 4 found | Flagged, served | Flagged, run 4 |
|---|---|---|---|---|
| Beauty | 13 of 17 | 11 of 17 | 19 | 14 |
| Food | 19 of 28 | 22 of 28 | 44 | 40 |
| All three | 91 of 126 | 87 of 126 | 151 | 126 |

It mostly made the model more careful. So more data is a bet, not a known fix.

| Option | Data | Free GPU time | Claude's work | Odds (BELIEVED) |
|---|---|---|---|---|
| **A. Ask gpt-oss-20b about more reviews** (lower our model's 0.5 to about 0.3) | No training data. On fresh18, found after looking: recall 0.62 to 0.70, consensus precision 0.827 to 0.802, **strict 0.757 to 0.730** | New sealed test: about 22 h | 0.5 days | Recall likely rises; precision likely slips under 0.80 |
| **B. Far more training examples** | About 300 more problems per category. Keyword search finds them in 6 percent of beauty and 11 percent of food reviews, so about 7,900 reviews to label | About 17 h labels, 1 h training, 22 h new test: two weekly quotas | 1 day, over 2 weeks | Uncertain: see run 4 |
| **C. Say it plainly** | None | None | 0 | Honest today: "the list is not complete, least of all for beauty and food" |

The new test needs about 8,800 reviews to get 100 problems per category (an interval of about 0.10 either way), because fresh19 is used up. **Options A and B change the rule. GG closed Amendment 19 to further changes, so either would need
GG's decision and its own registered test.** I recommend C now, and A or B only if a real beauty or food brand is interested.

## "Worth a look": a second tier for reviews the judges split on (added on GG's instruction)

The product cannot see the judges, so the tier needs a signal it does have. The two candidates, on fresh19 (VERIFIED counts, **found after looking, so not a tested rule**):

| 4-5 star reviews | Per 1,000 | Confirmed | Judges split | Wrong | Consensus / strict precision |
|---|---|---|---|---|---|
| Today's list | 27.0 | 174 | 35 | 26 | 0.870 / 0.740 |
| **"Act on this": both say yes, our model at 0.95 or more** | 8.3 | 62 | 7 | 3 | 0.954 / 0.861 |
| **"Worth a look": both say yes, our model from 0.5 to 0.95** | 18.7 | 112 | 28 | 23 | 0.830 / 0.687 |
| Rejected: our model says yes, gpt-oss-20b says no | 18.1 | 31 | 13 | 113 | 0.215 / 0.197 |

- **Splitting the list works better than adding to it.** 28 of the 35 disputed reviews fall in "worth a look" (27 of 31 on the natural mix), and "act on this" meets 0.80 on both scorings in both blocks
  (natural mix: 77 per 1,000 reviews, 158 confirmed, 4 split, 0 wrong).
- **The price:** "act on this" alone finds only 62 of 316 problems in 4-5 star reviews (0.20) and 158 of 332 on the natural mix (0.48). The two tiers together find what the list finds today: 0.55 and 0.85.
- It does not catch every disputed review: the judges split on 135 of the 4-5 star reviews, and 100 of them are not on the list at all.
- Extra cost per review: none, both signals already exist. Work: 0.25 days with the problems page. Before a brand relies on the tiers: a check on new reviews, best done on the 300 a person should read anyway.

## Order, if it is ever approved

1. One real export file. It is the cheapest way to find out that the rest is wrong.
2. Stored reviews, then the two-model rule, then the page and its two buttons.
3. The alert last: it needs weeks of stored, dated reviews before it can fire.
4. The two tiers go in with the page. The beauty and food work waits for a real brand in that category.

## What would still be unproven

- The strict version of Amendment 19 failed, and all labels come from LLM judges. The S40 plan asks for about 300 listed reviews checked by a person before any brand sees the list. That has not been done.
- Recall on 4-5 star beauty and food reviews is below one half: a brand must not be told that the list is complete.
- Wording for any brand: always consensus and strict precision together (4-5 stars: 87 / 74 percent) with recall (55 percent), and never that the list beats the LLM. It is a cleaner, cheaper list that finds fewer problems.
