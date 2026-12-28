# Product proposal: the daily problem list (S40, 2026-12-26)

For GG to decide. Nothing here is built. Evidence: `docs/research/s39-feature-opportunities.md`. VERIFIED = measured or read on the source;
BELIEVED = inference. **All quality figures here are measured against labels made by a panel of LLM judges ("silver"), not by people.**

> **Update, 2026-12-26.** GG chose the demo only. The first gate, a stricter list threshold, then **failed**: at the chosen setting the list
> is right 94 percent of the time overall and 86 percent on 4-5 star reviews, but it finds only 52 and 28 percent of the problems. No
> threshold on this model alone passes on 4-5 star reviews. The demo was not built.
> See `docs/reports/s40-daily-list-precision-results.md`. This page was also corrected after an independent check; the list is at the end.

**Target user:** the founder or support lead of an online brand that gets more than 1,000 reviews a month across its products.
**Pain point:** product problems sit among praise and delivery complaints. That they are noticed late is our hypothesis, not a finding.
**Success metric:** pilot brands act on at least one listed problem a week in week 4.
**Who pays:** the brand, at the published Starter price ($29 / INR 1,499 a month). **Our free plan covers 1,000 reviews a month, so smaller
brands would pay nothing** unless GG makes the list a paid feature.

## Recommendation in three lines (as written before the gate failed)

1. Build the smallest **daily problem list**: the few reviews that need action today, plus one alert when the same product keeps failing.
2. Build only the demo first, then show it to 5 brands. **The evidence for demand is weak, and more building will not fix that.**
3. Stop if fewer than 2 of those 5 will hand over a real review export.

## 1. The problem

> A brand cannot read every review, so a real product problem can sit unnoticed while more units ship. (The lateness is a hypothesis; we have no evidence for it.)

| Question | Answer | Strength |
|---|---|---|
| Who | Sellers with too many reviews to read. Three first-person quotes, two of them from Indian forums | Weak: 1,512 Reddit posts were scanned by keyword, about 24 read in full |
| How often | **Unknown for a real brand.** In our test sets 260 of 1,800 reviews and 301 of 7,974 4-5 star reviews needed action, but those sets were balanced by category, so they are not real-world rates | Weak: a real export would answer it in a day |
| What it costs | One Indian founder on Amazon: the rating "eventually dropped to 3.6, and because of that, we decided not to manufacture the next batch". A commenter on fake 1-star reviews: "By the time you notice sales dropped 40%, the reviews have been up for days" | Weak: two stories, no averages; the second is about fake reviews, not product faults |
| In their words | "tiered of reading reviews manually"; "90% of them are about 'late delivery'... Actual product feedback kaise filter karu?" | Real, but few |

Links for each quote are in `docs/research/n5-research-gaps.md`.

**Evidence against:** none of 118 reviews of review, support and returns apps (108 of them 1-2 stars) asks for this. The closest app to this idea, Product Pulse, has left
the App Store, and so has ReasonWhy. Two neighbours, ReturnIQ (return analytics) and ReturnGuardian (product-page audit), have 0 and 2 reviews. Others (Yotpo, Okendo,
Return Prime) sell insight features on top of reviews or returns. The top reply to the "tiered of reading" post was to paste the reviews into ChatGPT or Claude.

## 2. The solution

One page and one email.

- **Today's problems.** New reviews that need action, worst first, each with the customer's words, the product, and "done" or "not a problem"
  buttons. It includes complaints hidden in 4-5 star reviews, which a star filter misses.
- **Repeat problem.** One card when a product collects several complaints in 10 days, far above its own normal rate, with the reviews as proof.
- **An email only when there is something new.**

### Why this fits what we have measured

| Measured strength | Number | What it means here |
|---|---|---|
| Spots reviews that need action | F1 0.877 [0.824, 0.917]; 111 positives in 717 sealed reviews | A balanced score on a category-balanced test set that has been scored several times. It is not the list's precision (`reports/intent/eval_run2_onnx_static_int8_x64.json`) |
| Catches complaints in 4-5 star reviews | 94.4 percent [91.1, 96.4], against 86.1 for gpt-oss-20b (paired +8.3 points [4.0, 12.6]). **Loose setting only, and 25.8 percent precision (strict 23.5) against 60.9 (strict 54.4) for gpt-oss-20b** | Feeds the "maybe" fold. Not shown against gpt-oss-120b (test incomplete, n = 45) |
| Can say "not sure" | abstention is built in | Unsure items go under a "maybe" fold |
| Cost | $0.000534 per full analysis (measured on 106 Hindi and Hinglish reviews); $2.67 a month for a full Starter plan (model cost only) | 9.2 percent of the $29 price, 17 percent of INR 1,499 |

### The weakness to fix first

**In its high-recall setting, only about 1 in 4 flagged 4-5 star reviews is a real problem** (284 of 1,102, 25.8 percent; strict 23.5). A list that is
75 percent false alarms will not be opened twice. Adding a gpt-oss-20b second check lifts that to 60 percent or better (249 real out of at most 415) but lowers the
catch rate to 82.7 percent. **gpt-oss-20b alone does as well: 60.9 percent precision (strict 54.4) and an 86.1 percent catch rate.** So the main list must use the stricter setting, and its precision must be measured before any brand
sees it. **That was measured on 2026-12-26 and failed on the catch rate.** These combined figures are derived from the committed Amendment 18 counts, not from a new run, and leave out
the reviews the label panel could not agree on (126 in all, 104 of them flagged).

Two more limits: the model has no defect-only label. Its nearest is "product issue" (F1 0.889, n = 115), which also covers "not as described"
and disappointing results, so the page must not say "defect". The repeat-problem detector has only been tested on planted, synthetic spikes, and it stays silent if the product has more
than 3 other complaints on that topic in its history.

## 3. Why the others lost

| Option | Why it lost | When to revisit |
|---|---|---|
| **Runner-up 1: gap-filling review requests** (ask buyers what the reviews do not answer) | Judge.me already sells custom questions. Reading answers through its API was not found, and requests we send ourselves lose the "verified" badge. We found no merchant asking for it, in a small sample | If the test store shows the API returns answers |
| **Runner-up 2: review-verified product facts for AI assistants** | ChatGPT's feed takes only a review count and average. The only route is rewriting descriptions. The interest we found came from tool vendors, not merchants | If a 10-product test shows an assistant's answer changes |
| AI claim audit | OpenAI's terms bar automated extraction and Gemini's bar analysing search-grounded answers, the two obvious routes | Only if terms change |
| Defect warning across reviews, returns and tickets | This proposal is its first step. Returns and tickets need connectors we do not have | After 2 brands use the list weekly |

## 4. Smallest version worth building

| Piece | In the repo today | Missing |
|---|---|---|
| Getting reviews in | CSV upload, live, at most 500 rows a file. New accounts do not store reviews: the API refuses their CSV, and from reading the code the web upload keeps nothing to list | A way to switch an account to storing reviews; a higher row limit; a check on one real Judge.me export file |
| Finding problems | Classifier service, deployed and private | A call at upload that **adds** a label. Every review is still analysed, so the router stays off. Free Groq covers about 4,200 reviews a month for all customers together, so a few pilot brands would use it up |
| Storing the label | - | One database column or table (migration, GG merges) |
| Today's problems page | Review list and detail pages | The page, with loading, empty and error states |
| "Done" / "Not a problem" | Corrections API, for other fields only | A new "needs action" field and a "done" state in the database and API, then two buttons. Each "not a problem" click would also be a free human label |
| Repeat problem | Batch-defect detector, off. It counts complaints per topic and needs near silence outside the spike | A changed rule, not just a new trigger: these three demo products have 19 to 35 other low-star reviews, so it would probably not fire on them (BELIEVED). Then a test on real dated data |
| Email | Daily digest code, paused | Include the list; stays off until a pilot |

**Not included:** returns, tickets, Shopify sign-in, reply drafting, the router, payments.

**Effort (BELIEVED):** if I build it, about half a day of session time for the demo and one more day for the pilot version. Most of that is test
runs and CI, not writing. **The gaps added to the table above make the pilot figure too low; it has not been re-estimated.** Waiting on GG's merges and on brands comes on top and will take longer than the build.

**From GG (if this is ever built):** one migration merge for the pilot; 5 brands to show it to.

## 5. How success is measured

1. **Before any brand sees it:** list precision of at least 0.80, on about 300 listed reviews checked by a person, with the rule written down first.
2. **Repeat-problem alert:** at most 1 false alarm per 50 quiet products on the dated food data.
3. **Pilot, week 4:** at least 2 of 5 brands open the list weekly and mark one or more problems "done" each week.
4. **Money:** at least 1 of 5 pays the Starter price by week 8.

## 6. What would kill it

- Fewer than 2 of 5 brands give us an export. This is the cheapest test, so it comes first.
- Precision stays under 0.80 even with the strict setting, or reaching it leaves the catch rate too low. **The second has happened.**
- Brands say pasting reviews into ChatGPT once a month is enough.
- Too few brands exceed 1,000 reviews a month, or those that do have too few real problems to make a daily list worth opening.
- Judge.me or Yotpo ships the same list for free. Yotpo already has "AI Insights" on its top plan.

## 7. Demo plan: no customer needed

**Data:** Amazon Fine Food Reviews, CC0, 1999 to 2012, with real dates and product ids. It is already on disk. The bursts below were found with a
30-day star-rating rule; the product's own 10-day rule on "needs action" has not been run on them, so that is the demo's first test.

| Product | What happened | 1-2 star reviews in 30 days | Normal 30 days |
|---|---|---|---|
| Canidae dog food (`B000084ETV`) | Customers say the formula changed, August 2008 | 12 of 13 | 0.3 |
| Protein cereal (`B001M08YZA`) | Customers say the recipe changed (more sugar, and most say worse taste), August 2012 | 21 of 22 | 0.8 |
| Baby formula (`B002FJM9SU`) | Arsenic news story, February 2012: customers followed the news | 15 of 26 | 0.6 |
| 50 quiet products, drawn at random | Nothing | - | - |

**Script, about 3 minutes, on a local or preview copy, never production:**
1. Upload the reviews as a CSV, in files of at most 500 rows, to an account that has been switched to storing reviews.
2. Move a date slider day by day. The list fills with that day's problems.
3. With a changed rule (section 4), check whether the repeat-problem card appears on Canidae. If it does, show the date, and how many bad reviews came after it.
4. Open a 5-star review that hides a complaint, next to a star filter that misses it.
5. Show the 50 quiet products and how many false alarms they raised, whatever the number is.

**What we must say when showing it:** the three products were picked because we knew they had a spike; the data is old, American and food only;
reviews used in training must be left out; and it does not prove we beat the news. The baby formula burst and a fourth case (dog jerky)
both followed public warnings. The two recipe changes are the better examples, but we have only the customers' word for them.

## Decision

Approve the demo only, approve demo plus pilot build, or stop here. **I recommend the demo only, then the 5 brand conversations.**

**Decided 2026-12-26: demo only, no outreach. Then stopped at the precision gate (see the update at the top).**

## Corrections made on 2026-12-26 after the independent check

The numbers held. These statements did not: what the CSV upload, corrections API and repeat-problem detector can do today; the gpt-oss-20b comparison
without its precision; the free-tier capacity limit; customers' claims about recipes stated as fact; which apps left the App Store; "noticed late" stated as a
finding; the F1 score presented as if it said something about the list; and the missing note that labels come from LLM judges.
