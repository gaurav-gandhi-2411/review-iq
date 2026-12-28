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

**Total: about 2.6 days of work**, more if the hosted gpt-oss-20b does not match the tested one. The earlier estimate of one more day for a pilot (`docs/plans/s40-product-proposal.md`) was too low.

## Order, if it is ever approved

1. One real export file. It is the cheapest way to find out that the rest is wrong.
2. Stored reviews, then the two-model rule, then the page and its two buttons.
3. The alert last: it needs weeks of stored, dated reviews before it can fire.

## What would still be unproven

- The strict version of Amendment 19 failed, and all labels come from LLM judges. The S40 plan asks for about 300 listed reviews checked by a person before any brand sees the list. That has not been done.
- Recall on 4-5 star beauty and food reviews is below one half: a brand must not be told that the list is complete.
