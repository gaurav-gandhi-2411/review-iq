# Samidha Reviews: where it stands, and what S37 should do

Written in S36 (2026-12-17 IST) after a six-week gap. VERIFIED = observed in S36 or by a committed artifact; BELIEVED = inferred.
Evidence for every S36 observation: `docs/autonomy/S36_PROGRESS.md`.

## 1. Where Samidha stands (one page)

**Live (VERIFIED, 2026-12-16 UTC).**
- API `api.samidhareviews.xyz` (Cloud Run `review-iq-00111-kfc`, unchanged since 2026-11-03): `/health` 200 in 0.4 s; 0 Groq 429s and 0
  failovers in six weeks; 1 DB connect timeout (12-12). Nightly failover probe 50/50 green. Backups nightly; restore test green (12-14).
- Web app `app.samidhareviews.xyz` (Vercel): magic-link sign-in, CSV upload, dashboard, review list and detail, API keys, a no-signup `/try`.
- Marketing site `samidhareviews.xyz` with public pricing (Starter $29 / INR 1,499, Growth $79, Scale $199). "Pricing" ends in a
  `mailto:`; **there is no payment integration**.
- Extraction: Groq gpt-oss-120b / 20b on a dedicated free org, failover to a second Groq org. Both models served and not deprecated.
- Private classifier service `review-iq-classify` (encoder, int8 ONNX): deployed, private (403 unauthenticated), **nothing calls it**.

**Measured (headline numbers, with intervals).**

| What | Number | Source |
|---|---|---|
| Extraction, held-out real reviews (70 unseen; scored where a 3-judge panel agreed) | 79.6 percent [76.2, 82.8]; overall probably lower (exploratory 73.7-78.0) | README held-out block, ADR 0032 |
| Extraction CI gate (43 fixtures) | 78.6 percent [73, 83], gate 76 percent | README extraction table |
| When it commits: sentiment / buy-again | 88.0 percent [78.0, 96.0] / 70.6 percent [47.1, 88.2], n = 70 | README committed-accuracy block |
| Router R1+ recall on complaints in 4-5 star reviews (A18, primary, silver labels) | 0.944 [0.911, 0.964] vs gpt-oss-20b 0.861; paired +0.083 [0.040, 0.126]: **P1 PASS** | `docs/reports/a18-fresh18-results.md` |
| Same vs gpt-oss-120b (A18 secondary) | **INCOMPLETE n = 45**: 44/45 vs 41/45, +0.067 [0.000, 0.156] | same, S36 section (#677) |
| A17 F2 (S4 recall bar 0.85) | **FAILED**: 0.895, lower bound 0.831 | `docs/reports/amendment17-results.md` |
| Served classifier vs offline reference | 5 of 3,028 decisions differ, all at the abstention boundary (accepted tolerance) | `reports/serving/classify_redeploy_s31.json` |
| Free-tier capacity, whole business | 4,217 extractions a month = 0.8 Starter customers; about 2.4 with the router | STATUS capacity section |
| Paid inference cost | $0.000534 per extraction; Starter at full quota $2.67 a month (9.2 percent of price) | `docs/cost-model.md` |

All review-intent numbers are against LLM-panel (silver) labels, never human truth.

**Built but OFF:** the encoder-first router (R1+ served behind `ENABLE_ENCODER_FIRST`), reply drafting (v2.2 prompt; full eval required
first), Judge.me connector (code merged; migration #355 not applied; never run against a real store), Shopify OAuth stack (#291-#293,
needs an app registration), campaign and batch-defect detectors, cost alerts (need `ORG_PLANS_JSON`), daily digest and detector sweep
(Schedulers PAUSED).

**Parked, and why:** the router chain #396 → #576 → #578 → #579 → #634 (gate 4; GG: wait for a paying customer); paid Groq (ADR 0041,
from the first payment); the DB region move (#499; Sydney pooler, Mumbai compute); gate-4 docs/ops PRs (#485, #499, #502, #508, #512,
#472); Tailwind 4 (#610, UI sign-off; no longer deadline-driven since the braces advisory was withdrawn); dateutil 4 (#664, major).

**Watch items found in S36:** the uptime failure-rate alert opened 13 times in six weeks with the app healthy: the failing layer is the
Firebase Hosting edge in front of Cloud Run (500s at about 7 s while Cloud Run served 200s). Four DB-touching workflows still pull
Postgres from Docker Hub, the same 429 that blocked the required check on 12-16 (#678 fixed only that one).

## 2. Options for the next phase

### (a) Ingestion: the Judge.me connector against a real test store

- **Delivers:** the first real (not fixture) evidence for the connector: completeness, idempotency, edit/delete reconciliation,
  freshness, on real Judge.me responses; and real review text for the "rare classes" (defect, delivery, refund) that public corpora lack.
  It turns "CODE MERGED OFF" into a connector a customer can switch on.
- **Effort:** 1 to 2 sessions. Apply #355 (gate 4), merge #356-#359, one recording session against the store, re-run every
  pre-registered metric on the recording, update the spec results.
- **Needs from GG (about 20 min):** create a free Shopify development store; install Judge.me (free plan); seed or import some reviews;
  give the private API token via Secret Manager (never in chat); read Judge.me's API terms; apply the #355 migration with `push.py`.
- **Risks:** Judge.me's free plan may not expose the endpoints the connector uses (BELIEVED available; unverified); a development store's
  reviews are synthetic, so the rare-class benefit is limited until a real brand connects; the recorder must redact reviewer PII (S31
  fixed one such leak; keep that control on).

### (b) Getting to a first customer: what is missing for one Shopify D2C brand, end to end

| # | Gap | State | Smallest fix |
|---|---|---|---|
| 1 | Getting their reviews in | CSV upload works today. Review apps export CSV (BELIEVED; whether Judge.me's export columns map onto `app/core/csv_ingest.py` without editing is NOT checked). Automatic sync: Judge.me code off and unvalidated; Shopify has no native review API | First customer: CSV, weekly by hand, after checking one real export file against the ingest. Then option (a) |
| 2 | Being told about problems | The value is alerts, but digest-daily and detector-sweep are PAUSED and the weekly digest was deferred | Re-enable the daily digest for that one org after a dry run on GG's own org; email path (Resend, domain set up) needs one end-to-end send |
| 3 | Capacity | Free tier = 0.8 Starter customers for the whole business | Paid Groq at the first payment (ADR 0041 runbook, #574 gate 4); record the real Developer-plan rate limits then. The router (about 2.4) only matters later |
| 4 | Taking money | No billing code; pricing is a mailto | First customer: a manual invoice or payment link (no code); per-org plan in `ORG_PLANS_JSON` to arm the cost alert. Self-serve billing only after 3-5 customers |
| 5 | Legal | ToS, privacy, DPA, sub-processors exist; #260 (copy corrections) open; Judge.me terms unread | GG reads and merges #260; a person reads Judge.me's terms before (a) |
| 6 | Onboarding | Magic-link signup works (BELIEVED: not exercised end to end in S36); session-gated pages have no screenshot or E2E coverage | One scripted end-to-end walkthrough (signup → upload → dashboard → email) on a fresh test account, with screenshots |
| 7 | Reliability promises | `/health` uptime monitored; no authenticated-path check; hosting-edge flaps; 8 s DB connect timeouts from Sydney | Add an authenticated synthetic check; decide the DB region (#499) before any SLA is offered |
| 8 | Honest claims | Accuracy is 79.6 percent where judges agreed, silver labels; reply drafting off | Sales copy says exactly that; no "rarely wrong" blended claim (ADR 0027) |

- **Effort:** gaps 2, 6, 7 (check) and 4 (manual) are about 2 sessions of mine plus GG's merges; gap 3 is GG's console work at the sale.
- **Needs from GG:** a target brand (the hardest part, and not code); the payment method decision; merge #574 and #260; the DB-region
  decision; permission to un-pause the digest for one org.
- **Risks:** building more before a named brand exists repeats the last six weeks (no usage: 19 orgs, all GG's or fixtures). Re-enabling
  email touches a live, customer-visible path (Tier C).

### (c) Router enablement readiness: what remains in #649 beyond "a paying customer exists"

1. Gate-4 merges and one production migration: #396 (rehearsal CI), #576 (apply `classified_reviews` as `review_iq_migrator`), #578,
   #579, then #634 (UI, needs design review and screenshots).
2. Monitoring that the plan lists but nothing implements yet: the `review_iq_encoder_first_total{outcome}` alerts (fail-open > 1 percent,
   skipped share outside [0.55, 0.85]) and the **weekly recall audit** (LLM pass on 200 skipped reviews; alert above 2 percent misses).
   These need code and alert policies (BELIEVED not written; check #578/#579 before writing).
3. Re-run the live routing check against the classifier revision live at enable time (`scripts/classify_live_parity.py`).
4. A shadow week on one internal org before all orgs.
5. Evidence limits to accept knowingly: A17's F2 failure stands (S4 recall lower bound 0.831 < 0.85); the 120b comparison is INCOMPLETE
   (n = 45); all labels silver; 17 of 301 S4 complaints (5.6 percent) wait in the skipped list until opened.
6. Value: about $1.74 per Starter customer per month on paid Groq (BELIEVED). It is capacity (0.8 → 2.4 customers on free inference),
   not accuracy.
- **Effort:** 2-3 sessions for items 2-4 after GG's merges. **Risk:** a missed complaint is silent; the recall audit is the only control.

### (d) Maintenance only

- Keep main mergeable (#675, #676, #678), Dependabot minors, the remaining Docker Hub pulls (backup, restore, schema-drift,
  pre-cutover) moved to a mirror, the hosting-edge alert noise diagnosed, daily health checks. About half a session a month.
- **Risk:** the product does not move; six weeks of exactly this produced no customer and no usage.

## 3. Recommendation

**Do (b), scoped to one named brand, and pull (a) in only as its gap 1. Keep (d) running underneath. Leave (c) parked.**

Reasoning, in GG's tie-breaker order. The measured product is good enough to put in front of one customer honestly (79.6 percent on
held-out real reviews, with its caveats stated), and nothing else that could be measured next (router, 120b, more amendments) changes
whether a brand gets value. The binding constraints are not model quality but a customer, a way to be told about problems (paused
digest), a way to be paid, and capacity at the first payment, and every one of them is cheap: mostly GG decisions plus about two
sessions of mine. The router (c) is worth $1.74 per customer per month and adds a silent-miss risk; it only pays once there are several
customers on paid inference. The Judge.me store (a) is the right second step, but a first brand can start on CSV the same day, and a real
brand's store beats a development store as evidence. If no brand is in view within the next month, (a) is the best use of the time,
because it is the one piece of the end-to-end path still validated only on fixtures.

**S37's first session, if GG agrees:** gaps 2, 6 and 7 of (b) (digest dry run on GG's org, a scripted end-to-end walkthrough with
screenshots, an authenticated synthetic check), each a separate PR, with customer-visible switches left for GG.
