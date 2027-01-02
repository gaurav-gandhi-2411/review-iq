# Does the Samidha alert beat star ratings? Rules, fixed before any computation (S41, 2026-12-28)

Follows the Amendment 19 PASS (`docs/reports/amendment19-results.md`) and GG's step 4 brief. Only review volumes per product and month were counted before this text; no rating, complaint
or model output was summarised. One known exception: `docs/plans/s40-product-proposal.md` already names three products with 1-2 star bursts (`B000084ETV`, `B001M08YZA`, `B002FJM9SU`). They get no special treatment, and results are also given without them.

## Question

On real dated reviews, does an alert built on our problem list catch complaint spikes that star-based alerts miss, or catch them earlier, without more false alarms? **If it adds nothing, the report says so and no demo is built.**

## Data

- Amazon Fine Food Reviews, published by the Stanford Network Analysis Project's own Kaggle account. Licence field, verbatim: `CC0-1.0`. On its face that permits a public demo. The reviews were written by Amazon
  customers and one third-party catalogue lists the set as non-commercial, so **GG decides before anything is public**; the demo stays a draft preview. No user names or ids are used or shown.
- Repeats are removed with `engine/labelling/textnorm.py` (Amazon shows one review on several product variants; the first product in file order keeps it). Every review the leakage ledger knows (training, validation, sealed) is removed.
- Products with at least 100 remaining reviews: 328 products, 66,357 reviews.

## Three alerts, one test

Each alert is replayed day by day and sees only reviews dated up to that day. Window: the last 30 days. History: everything before the window. An alert needs at least 30 history reviews and 5 window reviews.

| Alert | What it counts | Fires when |
|---|---|---|
| Samidha | Reviews the two-model rule lists (Amendment 19, unchanged) | at least 4 in the window, and a one-sided binomial p < 0.001 against the product's history share |
| 1-2 star count | Reviews with 1 or 2 stars | the same rule |
| Star-average drop | Star average | window average below history average, one-sided Welch t-test p < 0.001, and a drop of at least 0.5 stars |

The history share is (count + 1) / (reviews + 2), so a clean history never gives a share of zero. After an alert fires it stays quiet for that product until 30 days without the condition. The thresholds are fixed here and not tuned.
The product's existing repeat-problem detector (`app/core/detectors/batch_defect.py`, off) is a different rule that needs extracted topics. It is not tested here, and the report says so.

## What counts as a real spike

Neither stars nor our model decides. **The four-judge panel does** (same judges, prompt and pinned build as Amendment 19; at least 3 of 4 agree; SILVER, no human check).

- *Candidate product-months:* every calendar month in which any of the three alerts fires for a product, plus 30 random product-months with at least 10 reviews and no alert (seed 61).
- If there are more than 60 alert months, 60 are drawn at random (seed 62): 20 each from "Samidha only", "stars only" and "both", with any shortfall filled from the other groups. Rates and totals are then weighted
  back to all alert months; the counts in decision rule (a) are the unweighted ones actually labelled.
- The panel labels every review of each candidate month (at most 40, seed 63) and up to 25 random earlier reviews of that product (seed 64). That is at most 90 months x 65 = 5,850 reviews.
- **Event:** at least 4 confirmed problems in the month, and a one-sided Fisher exact p < 0.01 against the earlier sample.

## Measures, for each alert

1. Events caught: events with an alert dated from 30 days before the month starts to its last day, with a Wilson 95 percent interval.
2. False alerts per product per month: alerts in months that are not events, over all product-months that could have fired.
3. Days earlier or later than each star alert, on events both catch (median, and how many each way).
4. **What Samidha catches that both star alerts miss**, and how many confirmed problems in those events are in 4-5 star reviews. The reverse is reported beside it.

## Decision rule

**Supported** only if all three hold: (a) Samidha catches at least 5 events that both star alerts miss; (b) it catches at least as many events in total as the 1-2 star count alert; (c) its false-alert rate is at most 1.5 times that alert's.
Supported: build the demo (draft PR, preview only). Not supported: report it, build no demo, recommend maintenance only. Fewer than 20 events in all: report "too few events to tell", which counts as not supported.

## Known bias, stated now

- "Needs action" is the definition our list was trained on, so a panel using it leans towards Samidha over stars. gpt-oss-20b may also share mistakes with the judges.
- The random quiet months only estimate how many spikes all three alerts miss.
- Old, American, food only. Large products only. Nothing here shows that a merchant would act on an alert.

## Wording of the report and the demo (added 2026-12-28 on GG's instruction, before any alert was computed; changes no rule above)

- Consensus and strict precision always appear together: on 4-5 star reviews 87 percent / 74 percent.
- Recall stands beside precision: 55 percent on 4-5 star reviews, 42 percent for beauty and 48 percent for food.
- Never say the list beats the LLM. It is a cleaner, cheaper list that finds fewer problems.

## How open points are read (added 2027-01-02, before gpt-oss-20b finished and before any alert was computed; changes no rule above)

Fixed in `engine/intent/star_compare.py` and its tests:

- **Group of a month:** which alerts fired inside that calendar month. "Stars only" means either star alert fired and Samidha did not.
- **Shortfall:** if a group has fewer than 20 months, all are taken, and the free places are drawn at random from all months left over.
- **Confirmed problem:** at least 3 judges say "needs action: yes". A missing answer is not a yes. No earlier review means no event.
- **Decision rule (a)** and the 20-event minimum count labelled events, quiet months included. **Rule (b)** compares totals weighted back to all alert months; quiet months are left out of it, because each one
  stands for so many months that one event would swamp the total. **Rule (c)** compares weighted false alerts; all three alerts share one denominator, since whether an alert could fire depends only on review dates.
- **False alert:** an alert whose own calendar month is not an event, even if it came just before an event in the next month. This is strict on every alert alike.
- One long problem can make two neighbouring months events. They are counted as two, and the report says how many such pairs there are.

## Running it

Free compute only. Our model scores all 66,357 reviews on Kaggle CPU (about 4.5 hours). gpt-oss-20b reads only the reviews our model flags. The panel (at most 5,850 reviews, about 13 GPU-hours) runs after the free GPU quota
resets on 2027-01-02 00:00 UTC. Both GPU jobs together must fit one week's 30 hours; if they do not, the rest waits a week and no size changes. Computed once; an independent verifier recomputes it. No review text enters the repo.

## Report-only additions (added 2027-01-02 in S42, while the panel kernel was running and before any panel label existed; changes no rule above)

- **Strict:** the same score with a confirmed problem needing all four judges (4 of 4), shown beside the registered 3 of 4. It never enters the decision.
- **Intervals:** 95 percent percentile intervals from 2,000 resamples (seed 65) of the labelled months, with replacement inside each month group, for events caught (labelled and
  weighted), Samidha minus each star alert, false alerts per product-month, the median lead in days and the "only" counts. For both the registered and the strict score.
- The decision stays `main.SUPPORTED`, computed once as registered.
