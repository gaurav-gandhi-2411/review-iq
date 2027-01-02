# Samidha Reviews: status

Updated at the end of every session. Last update: 2027-01-02 UTC (S42; S41 on 2026-12-27 UTC; S40 on 2026-12-26 UTC; S38 on 2026-12-18 to 20 UTC; S37 on 2026-12-17 UTC; S36 on 2026-12-17 IST; S35 on 2026-11-02; S34 on 2026-11-01; S33 on 2026-10-30/31; S32 on 2026-10-29; earlier: S31, autonomous, 2026-10-23 to 25; S29 on 2026-10-20; S28 on 2026-10-19; S27 on 2026-10-18; S26 and S25 the same day, S24 on 2026-10-17; S23 text below is kept where still true and corrected where S24 changed it). Labels: VERIFIED = observed this
session or by a committed artifact (command and output exist); BELIEVED = inferred or stated by someone else,
not observed. Synthetic = produced on generated data, never a statement about real customers.


## Session 42 (2027-01-02 UTC, autonomous): the star-baseline comparison has no result yet; production API down since 12-31

Record: `docs/autonomy/S42_PROGRESS.md`; handoff `docs/HANDOFF_S42.md`.

- **gpt-oss-20b ran on all 10,590 flagged reviews** (VERIFIED: 0 empty, 0 unparseable, 4.78 GPU-hours). Alerts and candidate months were committed before the panel was submitted (#758).
- **The panel stopped at its 8-hour budget, partial** (VERIFIED, `status.json`): 2,800 to 3,200 of 3,610 reviews per judge; build and model digests pinned and correct. The brief allowed two
  kernels, both used, so **nothing was scored, no demo was built, and no PASS or FAIL is claimed.** The top-up (about 2.3 GPU-hours) is staged and checked; it needs a third kernel.
- **Added before any label, report only:** a strict 4-of-4 score and bootstrap intervals (#761). Also an opt-in re-ask of empty answers in the local runner (#762; nothing re-run).
- **Production API 503 since 2026-12-31 09:47 UTC** (VERIFIED): the billing account the four prod projects use is closed. Tier C, parked for GG; a concurrent session works on billing (#760).
  Web app up; nightly Supabase backups ran. #759 fixed an alert check that reported the outage as a retired model.
- Dependabot: #744 merged; #745 held until billing is back; #743 parked (deploy config). 0 conflicted PRs. GPU-hours this week: 12.85 of 30.

## Session 41 (2026-12-27 UTC): six copied reviews in the original sealed set, corrected scores, Amendment 19

- **Twelve of the 763 original sealed reviews had a copy** in training or a pilot, because the first draws compared raw text (VERIFIED, #737). Six were already left
  out of scoring; the other six (1 training, 5 pilot) were not. Every draw,
  split and ledger check now uses one normaliser (#738).
- **Corrected scores published** (VERIFIED, `docs/reports/s41-corrected-scores.md`): 37 published results were first reproduced exactly, then scored without the six.
  Run 3 is still not promoted, and no verdict against gpt-oss-20b changes.
- **One criterion changes, not the recorded verdict:** the Amendment 14 router's C3 passes on the laptop decisions it was judged on (103/107, lower bound 0.908), and still fails on
  the live service's (101/107 = 0.944). The router stays OFF.
- **Validation copies removed, report only** (`docs/reports/s41-validation-copies.md`): 22 of 87 safety-validation and 2 of 460 main validation reviews were copies. The served
  thresholds move by at most 0.0006 and no reported verdict changes. Run 4's urgency macro-F1 on fresh16 falls from 0.807 to 0.731 (it had already failed). The kept epoch of 13 of
  15 training runs, none served, cannot be settled from what was stored.
- **Amendment 19 is registered** (#736): the one test of the two-model listing rule. The draw also drops reviews that quote, or are quoted by, an earlier one.
- **fresh19 is drawn, sealed (#740) and labelled (#746):** 10,800 reviews, no copy shared with any earlier set; seven quoted in a seed file are left out of scoring.
- **Amendment 19: PASS (firm) on the primary scoring, FAIL on the strict one** (VERIFIED, `docs/reports/amendment19-results.md`). Two-model rule, consensus / strict precision (strict
  counts judge disagreements as wrong; 0.80 needed). Natural mix: 281/305 = 0.921 / 281/336 = 0.836, recall 281/332 = 0.846. 4-5 stars: 174/200 = 0.870 / 174/235 = 0.740 (missed), recall 174/316 = 0.551.
  On 4-5 star beauty (24/57) and food (38/79) reviews it finds fewer than half of the problems. Silver labels, no human check. Nothing is enabled.
- **Shared mistakes, report only** (VERIFIED, `docs/reports/s41-shared-errors.md`, #751): gpt-oss-20b agrees with the four judges about as much as they agree with each other on the natural mix, and less on
  4-5 stars. Against the judge closest in strictness no inflation shows; against the least strict one it is 3.9 points on the natural mix and 2.2 on 4-5 stars. Mistakes that all models share stay invisible.
- **Wording rule and brand needs** (#750): strict precision and recall always beside consensus precision, checked by a test; `docs/plans/s41-real-brand-gaps.md` adds the weak beauty and food recall and a "worth a look" tier.
- **Next, as registered:** the baseline comparison (GPU steps after 2027-01-02 00:00 UTC), then a draft-only demo if that supports it.

## Session 40, part 2 (2026-12-26 UTC): GG chose "demo only"; the precision gate failed, so no demo

- **Daily problem list: FAIL on recall** (VERIFIED, `docs/reports/s40-daily-list-precision-results.md`; rule pushed before any number existed). At the
  threshold chosen on validation (0.95), consensus / strict precision is 134/142 = 0.944 / 134/148 = 0.905 overall and 84/98 = 0.857 / 84/106 = 0.792 on 4-5 star reviews, but recall is only 134/260 = 0.515
  and 84/301 = 0.279 (0.60 and 0.50 were required). Silver labels; secondary analysis of sets already used.
- **It is not just the threshold:** on 4-5 star reviews no threshold gives 0.80 precision with recall above 0.342 (fresh18) or 0.383 (fresh17).
- **As GG instructed, the baseline comparison and the demo were not started.**
- **Lead, not a result:** requiring gpt-oss-20b to agree at a lower threshold (0.5) gives 187/226 = 0.827 precision (strict 187/247 = 0.757) and 0.621 recall on 4-5 star reviews. Found
  after looking, so it needs a new set.
- **Proposal corrected:** the independent check failed the merged version. The numbers held; several claims did not, mainly what the repo can do today
  (new accounts do not store reviews, corrections has no "needs action" field, the repeat-problem detector would probably stay silent on the demo products).
- **Postgres image fallback now covers every workflow** (#731). On its first runs ECR Public refused 2 of 3 pulls, including the required
  `bypassrls-check`, and both passed through `mirror.gcr.io`.
- #725 (lucide-react) merged. **#726 (TypeScript 7) on hold:** `typescript-eslint` accepts only versions below 6.1 (`docs/plans/typescript-7-upgrade.md`).
- **Open gap:** `engine/labelling/leakage_ledger.py` does not list fresh18 as sealed, so its leakage check would miss fresh18 reviews. Fix it before the next draw.

## Session 40 (2026-12-26 UTC): six-day check, research sprint, product proposal

Record: `docs/autonomy/S40_PROGRESS.md`.

- **Production healthy since 12-20** (VERIFIED). `/health` 200; web and API commits match main; 0 `llm.rate_limited`, 0 `llm.failover`,
  0 `db_timeout`, 0 ERROR logs, 0 5xx (control query returned its 14 expected rows). Both 12-19 drill incidents closed on 12-22; none open.
  Failover probe and staleness check succeeded every night, 12-20 to 12-26.
- **One missed backup:** 12-24 failed because ECR Public refused the image pull ("Data limit exceeded"); 12-25 succeeded. #729 adds a second
  registry; ECR refused again on 12-26 and both jobs passed through it. The other three Postgres workflows followed in #731.
- **Dependabot after #698 works:** the 12-21 run succeeded for all three ecosystems and opened #725, #726, #727. #727 merged and deployed as
  `review-iq-00119-tdl`. #725 and #726: see part 2.
- **Still waiting on GG:** #691, #708 and #685 are open; `probe-api-key` and `judgeme-test-token` do not exist; Firebase Hosting logs do not
  reach Cloud Logging. So the live CSV date check, the Judge.me checks and the edge-failure measurement did not run.
- **Research sprint done** (it had never been started): `docs/research/s39-feature-opportunities.md`. 0 of 118 app reviews (108 low-star) ask for
  review insight or defect alerts. OpenAI's product feed takes only a review count and star average; an AI claim audit is blocked by terms.
- **Product proposal, not built:** `docs/plans/s40-product-proposal.md`. A daily problem list with a repeat-problem alert, demo first, then 5 brand
  conversations with a stop rule. Demand evidence is weak, and the free plan (1,000 reviews a month) covers most small brands. Known weakness: in high-recall mode only 25.8 percent of flagged 4-5 star reviews are
  real problems, so list precision must be measured first.
- Router OFF, reply drafting OFF, nothing sent externally, no spend.

## Session 38 (2026-12-18 UTC): deploy freshness, Dependabot, cryptography 51, probe credential

- **Deploy-freshness check** (VERIFIED). `scripts/check_live_freshness.py` + `live-freshness.yml` (#706, daily 05:15 UTC,
  one ci-alert issue) compare the live web (`/version.json`, #704) and API (`/version`, #705) commits with main and fail
  when either lags main's last change to its paths by more than 24h, or when the live commit cannot be read.
  - Proof against today's state: CI run 50252425046 on `57baa75b` failed on both surfaces (web returns index.html for
    `/version.json`, API 404). With the real live SHAs supplied, web is STALE (18 commits, oldest 1628.8h) and the API ok.
  - Goes green only after #700 (Vercel skip fix) and #705 (API SHA, gate 4: Dockerfile + cloudbuild.yaml) merge. Until
    then the scheduled run opens "Live web or API is behind main"; that is the intended signal.
- **Dependabot**: #687, #688, #689, #690 merged (#690 updated from main first). A manual DB backup after #687 succeeded
  (run 50245093174: upload-artifact v7.0.2, ECR Postgres, 63,233 bytes). #707 makes Dependabot ignore onnxruntime
  (pinned at the evaluated 1.31.0; lift with a classify parity re-run). VERIFIED: Dependabot closed #703 and opened
  #709 without onnxruntime. #709 is not merged: gate 3b fails (148 reviewable lines of hash-pinned
  `requirements-classify.txt`), and it still moves the classify stack's numpy 2.4.4 to 2.4.6.
- **cryptography 51 (#693)**: changelog read against every use. The app uses it only for Fernet/MultiFernet (Shopify and
  Google token encryption); PyJWT (via supabase-auth) imports it, but JWTs are verified by Supabase `get_user`, not
  locally. argon2 is argon2-cffi and backups use gpg, neither touches cryptography. 51.0.0 broke Fernet in two ways
  (generator input to MultiFernet; keys/tokens with non-canonical base64), both fixed in 51.0.1, which #693 targets.
  VERIFIED: tokens made with 50.0.2 decrypt and rotate under 51.0.1 and the reverse; PyJWT 2.12.1 HS256/ES256/RS256 round
  trips; #693's CI green. Exposure: none found. Not merged (gate 3b, major); GG's call.
- **Probe credential: BLOCKED on GG.** The admin service can create orgs and keys and is reachable with an IAM token, but
  its Basic password exists only in GG's password manager. New orgs are `stateless`, which CSV ingest refuses, and no
  endpoint sets retention. #708 (draft) gives GG one command that provisions org + key into Secret Manager
  (`probe-api-key`, never printed) and sets that org to retained/30d; `scripts/live_csv_date_check.py` then runs the
  live mixed-format CSV comparison.

## Session 37 (2026-12-17 UTC, same day as S36): GG's decisions on the S36 report

- **Live web app is 69 days stale** (VERIFIED). app.samidhareviews.xyz serves the 2026-10-09 production build (`60117920`).
  - Vercel's Ignored Build Step canceled every later production build. On a push to main, `merge-base(HEAD, main)` is HEAD, so
    the script always found `web/` unchanged; the #610 build log says exactly that.
  - Never shipped: the #263 dashboard series (8 PRs, 10-11), #577 and #610. That is 17 commits, +3,674/−1,507 lines in `web/`.
  - The live CSS still loads DM Serif/DM Sans (removed 10-11) and is Tailwind 3 output. S36's "web app 200 after" proved the page
    loads, not that it was current.
  - Fix with 4 regression tests (3 fail on the old script): **#700, draft for GG, because merging it deploys all of the above.**
- **Live smoke test:** the login page renders, with 1 console issue (a missing `autocomplete` attribute) and all assets 200, but
  it is the old build. The dashboard needs a magic-link sign-in, so it was not reached.
- **python-dateutil 4.0.0 (#664):**
  - Differential check of the app's own parser under 2.9.0.post0 and 4.0.0, in throwaway uv environments: 18,144 parse calls over
    6,093 date strings and 501 day/month convention checks; **0 differences**. The corpus included every input the 4.0 notes name.
  - 4.0 changes only `isoparse`, which the app does not call.
  - Live: revision `00115-vvq` runs `sha-90f76d7`, whose lock has 4.0.0; no ERROR log and no 5xx since the 12-16 22:30 UTC deploy.
  - No real CSV ingest happened in that time, and there is no probe credential to send one, so the live parse path is unexercised.
- **Firebase fixes (GG approved all three):**
  - (a) Hosting logging can only be linked in the Firebase console (Project settings → Integrations → Cloud Logging); no API, so
    it is GG's step.
  - Logging baseline: 9.0 MiB/day ingested; month to date 145.5 MiB of the 50 GiB free.
  - (b) Uptime check `app-health-run-direct` on the run.app host plus two `[APP: Cloud Run direct]` policies **applied**; the edge
    policies were renamed `[EDGE: Firebase Hosting -> Cloud Run]` (#699). First 15 min: 82/82 passed from 6 locations.
  - (c) GET-only retry on a 5xx in the web client (#701; 3 of 8 tests fail on the old client). It reaches users only after #700.
- **Dependabot:**
  - The failed uv job was httpx 0.29 (no supabase 2.x allows it) and numpy 2.5 (needs Python 3.12), not the supabase bound.
    #698 merged, ignoring both ranges.
  - #693 (cryptography 51, major) and #697 fail gate 3b and were not merged. #697 also moves the classify stack's onnxruntime off
    the evaluated 1.31.0.
  - #687–#690 are gate-eligible, left for GG. #691 (jest-dom 8, major) fails gate 3b.

## Session 36 (2026-12-17 IST, after a six-week gap): audit, unblocking CI, next-steps plan

Record: `docs/autonomy/S36_PROGRESS.md`. Plan: `docs/plans/s37-next-steps.md`.

- **Production unchanged and healthy over six weeks** (VERIFIED, 11-02 to 12-16 UTC): no deploy since `review-iq-00111-kfc` (11-03);
  `/health` 200 in 0.4 s; `llm.rate_limited` 0, `llm.failover` 0, `db_timeout` 1 (12-12); failover probe 50/50; backups and the
  restore test green; classify private (403). 80 of 82 ERROR logs are one external scan on 12-11 against endpoints that fail closed.
- **Uptime alerts flapped** (13 failure-rate and 3 availability openings, all auto-resolved). Addendum diagnosis (VERIFIED for the 8
  multi-region windows since 11-25, the Cloud Run log retention limit): uptime requests reaching Cloud Run plus logged failures equal
  the checks sent (6/min, within 1-3), so the failed checks never reached Cloud Run, which returned only 200s (max 1.4 s; 6.9 s once,
  at an instance start). Failures since 11-17: 49 timeouts at 10 s (mostly Singapore-only, 12-10; those requests did reach Cloud Run),
  28 HTTP 500 with a 14-byte body at about 1 s, 8 host-unreachable. Firebase status lists one Hosting incident in the period (elevated
  502s on dynamic content, 11-11 19:25 to 11-12 18:06). Real-user impact: unknown, because Firebase Hosting logging is off. Cloud Run
  domain mapping is not offered in asia-south1 (and is Preview, "not recommended for production"). Proposed free steps in the
  progress file; nothing changed in production.
- **Models:** both Groq orgs serve gpt-oss-120b and 20b; neither is on Groq's deprecation page (VERIFIED).
- **The 2026-12-31 braces deadline is moot:** GitHub WITHDREW GHSA-vfj7-8cjw-p6xm on 2026-10-23 and `npm audit` no longer reports it.
  #676 removes the dead allowlist entry. Tailwind 4 (#610) is no longer forced by a date.
- **What actually blocked merging:** new critical advisories in dev tooling (cross-spawn, vite) failed the npm-audit job on every PR
  since 12-07 (fixed in #675, lockfile only, CSS output byte-identical); and Docker Hub's anonymous-pull 429 failed the REQUIRED
  `bypassrls-check` (#678 pulls the image from ECR Public). **Both merged** (#678 `d89fe25`, #675 `e0bcfd6`); web app 200 after.
- **A18 120b secondary scored once, INCOMPLETE n = 45 of 200** (#677, verifier 14/14): R1+ 44/45 vs 120b 41/45, paired +0.067
  [0.000, 0.156], McNemar 3 vs 0 (p 0.25). Not gating; P1 PASS unchanged.
- #485's conflict resolved (net diff 5 lines). #610 refreshed (lockfile, criticals cleared) with new before/after screenshots and a
  list of every visual difference (4 found; 360 px dashboards identical). GG approved the merge; main was merged in again (lint 0,
  70/70, build OK, audit 0) and it is CLEAN at `aac30a4`, but the merge gate FAILS gate 4 on `web/src/pages/ApiKeys.tsx` (its only
  change: `focus:outline-none` to `focus:outline-hidden` on two inputs), so it is back in draft for GG to merge.
- **#683** (`89be2e8`): backup, restore-test, schema-drift and pre-cutover workflows pull Postgres 17 from ECR Public; each was run
  by `workflow_dispatch` on the branch before merging, all green. The first scheduled backup after the merge is the remaining check.
- #660 (jsdom 31, dev) was merged to main at 20:26 UTC on 12-16 by GG's account during this session, not by S36.
- claude-config: the live checkout is on `origin/main` with #82 live; it still carries uncommitted edits (report only).
- **Billed cost not verified:** no project on the billing account exports billing to BigQuery, and no API returns actual spend
  without one; it is only in the Console's Billing Reports. Usage since 11-02 (VERIFIED, Cloud Monitoring): `review-iq` about 104k
  instance-seconds and 431k requests in 44 days, inside the Cloud Run free tier (shared across the billing account). Likely small
  charges (BELIEVED): Secret Manager, 17 secrets against 6 free versions; Artifact Registry, 1.45 GB against 0.5 GB free.
- **Next phase: Judge.me test store first** (GG decision). Runbook re-verified, seed CSV (`ops/judgeme/seed-reviews.csv`, 50 CC0
  reviews, leakage-checked) and a token path that never touches a terminal (`record_judgeme_fixture.py --secret judgeme-test-token`).
  Free-plan API access is UNCONFIRMED; the development store's free Awesome access (VERIFIED) is the route.

## Session 35 (autonomous prep, 2026-11-02): served R1+

Handoff: `docs/HANDOFF_S35.md`. Record: `docs/autonomy/S35_PROGRESS.md`.

- **The served path now implements R1+**, the evaluated router (#655 merged; VERIFIED). This corrects the S34 line below ("the served
  path implements R1 only"). CI parity test against the stored A17/A18 predictions: 0 divergences on 4,200 + 8,100 items, with a
  control that fails. Live check on the private classify service (#656 merged): 757 of 757 OK, 0 R1 and 0 R1+ routing flips.
- **Router stays OFF** (GG: until a paying customer exists). #655 deployed `review-iq-00109-rhj` with `ENABLE_ENCODER_FIRST` unset;
  `/health` 200 (VERIFIED).
- Enable chain parked for GG and now consistent with R1+: #578 called `route_r1` and was fixed to `route_r1_plus`; #649 step 2 points
  at #655/#656.
- claude-config #82 (draft): the trailer hook amends only a commit made in the same Bash call (selftest 568/568).
- 120b secondary for A18: 45 of 200 items, not scored (deadline 2026-11-15).
- Cleanup: `D:/ml-cache` about 2.28 GB -> 633 MB (byte-identical duplicates only); 90 merged local branches deleted.
- Daily checks clean (`/health`, classify invoker, failover probe, 24 h error counts all 0).
- **Follow-up 2026-11-03 (GG's permissions):** claude-config #82 merged; #318, #275, #267 closed (branches kept). Dependabot:
  #653 (app minor/patch; its `onnxruntime` bump in `requirements-classify.*` was reverted on the branch, so the classify
  stack stays on the evaluated 1.31.0), #651 and #652 merged; #653 then #651 deployed `review-iq-00110-6zb` then `00111-kfc`, `/health`
  200, smoke OK, rollback revision `00110-6zb` (tag `smoketest`) kept Ready. #654 (dateutil 3.0, major) parked with
  `docs/plans/dateutil-3-upgrade-plan.md`. #396 fixed for main's `|| true` workflow test.
- **Disk:** C: fell about 45 GB during S35, almost all from other projects (agentic-shopping-assistant scratch about 33 GB;
  Docker disk image 67.5 GB with about 38 GB slack). Cleaned only pure caches (pip 0.97 GB, npm GC 0.47 GB). Details: handoff
  section 8.
- **Live hook conflict:** the live `~/.claude` checkout is behind and carries another session's uncommitted warn-only trailer
  hook; #82 is not live until GG reconciles it.

## Sessions 33 and 34 (autonomous, 2026-10-30 to 2026-11-01): the S4 question, answered

Handoff: `docs/HANDOFF_S34.md`. Records: `docs/autonomy/S33_PROGRESS.md`, `S34_PROGRESS.md`.

- **The S32 S4 check ran once in S33 and took branch D1, on a thin margin** (#635; VERIFIED, verifier 85/85).
  - It was INCOMPLETE: 147 of 259 120b rows, under a timing deviation logged before the run.
  - Pooled R1+ minus 120b: 0.000 [-0.048, +0.048].
  - R1+ minus 20b: +0.112 [0.058, 0.166] (recall only).
- **Amendment 18 PASSED (P1)** (#648; VERIFIED, verifier 31/31). Amendment 18 is in `docs/specs/review-intent.md` (#638).
  - fresh18: 8,100 S4 items, 301 gold-yes.
  - Recall: R1+ 0.944 vs gpt-oss-20b 0.861; paired delta **+0.083 [0.040, 0.126]** > -0.05; McNemar 35 vs 10.
  - **Precision goes the other way: R1+ 0.258 (strict 0.235), gpt-oss-20b 0.609 (strict 0.544)** (`reports/intent/router_precision.json`). The model is a cheap high-recall filter, not a better detector.
  - Results: `docs/reports/a18-fresh18-results.md`.
  - It shows non-inferior recall to the LLM path the product can run itself. It does **not** show parity with 120b: the registered 120b secondary is
    blocked by triage-iq's recording on the shared pool (deadline 2026-11-15).
  - **A17's F2 failure stands.**
- **Router enable plan: PARKED for GG** (`docs/plans/router-enable-plan.md`, #649 draft). **The served path implements R1 only**; R1+ (the
  evaluated router: R1 OR p(needs_action = yes) >= 0.07) needs a step-2 PR with a parity test before the flag can be turned on. Router stays OFF.
- **Tooling:**
  - Secrets hook uses an absolute path (#631).
  - No-cd rule (#632).
  - Per-project ledger caps are a first-sale runbook step (#639), not adopted.
  - Kaggle panel pull retry (#645) and stage P2 (#647).
  - Groq 120b runner for the secondary (#646).
- **Finding for claude-config:** `hook_strip_trailer.py` amends whatever HEAD is after a Bash call that contains a commit statement. Twice it
  rewrote main's GitHub squash commit locally (identical tree; realigned). See the handoff, section 4.
- Production: 0 changes. Daily checks on 10-31 and 11-01 were clean.

## Session 32 (autonomous, 2026-10-29): decisions recorded

Full record: `docs/autonomy/S32_PROGRESS.md`.

- **Classifier parity tolerance ACCEPTED (GG, 2026-10-29).** Tolerance for the served classifier against its offline reference:
  **at most 0.5 percent of task decisions may differ, every difference must be at the abstention boundary (label vs abstained), and
  0 class-to-class flips.** The S31 live measurement meets it: 5 of 3,028 decisions (0.17 percent), all 5 abstain-boundary, 0 class flips
  (VERIFIED, `reports/serving/classify_redeploy_s31.json` `p3.live_parity`). "Cloud Run numerics parity" is no longer parked.
- **Reply prompt v2.2 (#298) merges on c1 alone (GG, 2026-10-29); reply drafting stays OFF.** A full reply eval is REQUIRED before
  drafting is ever enabled: v2.2 removes invented contact details (3/20 -> 0/20, VERIFIED), but whether it is "not worse" on drafting
  quality is unmeasured (S31 judges saturated; the calibrated re-judge was inconclusive).
- **Failover headroom on the shared Groq org (S32 addendum, 2026-10-29, CORRECTED the same day; no production change).** The failover
  key (`groq-api-key`, gpt-oss-120b) sits in an org that other projects also spend from.
  - **WITHDRAWN: "0 of 168 hours too low" (#628).** It counted only spend that wrote a ledger, so it was a lower bound on usage
    and an upper bound on headroom, not a measurement of headroom.
  - **What is known for the worst hour (10-29 ~07:40 UTC):** ledgered spend in the rolling 24 h was 160,401 tokens (triage-iq recorder
    97,500 + this session's benchmark 60,732 + the 02:30 probe 2,169), so Groq-side headroom was at most 39,599 (VERIFIED, `reports/ops/failover_headroom_s32.json`). The benchmark's last call at
    07:40 succeeded, so Groq's own count was then below its 200,000 cap: unledgered spend was between 0 and ~39,600 tokens. **Whether
    headroom fell below one failover extraction (2,169 tokens) on 10-29 is NOT established either way.**
  - **Correction to a figure in the S32 session log:** "1,768 free" was the ledger's ALLOCATABLE remainder (160,000 - 158,232), printed by a
    ledger-only check that makes no Groq request. It is not Groq-side headroom.
  - **Groq does not expose daily headroom.** `x-ratelimit-remaining-tokens` is per-MINUTE (TPM) per Groq's rate-limit page; daily usage
    appears only in a 429 body ("Limit 200000, Used U"). None of the 147 benchmark calls, 7 probes or production calls since 10-22
    got a 429 (VERIFIED: 0 `llm.rate_limited`, 0 `llm.failover`, probe 7/7 PASS). Neither the probe nor the benchmark records headers.
  - **The 40,000 production reserve binds only ledger-wired projects** (triage-iq's recorder and review-iq's benchmarks). Local repos that
    call Groq with NO ledger (read-only sweep of `ml-projects`, rule-55e repos excluded); which org each key belongs to is NOT known
    from code (GG: Groq console):
    - gpt-oss-120b (same model pool as the failover): **gg-portfolio chatbot** (live on Vercel, `lib/chatbot/llm-provider.ts`; its
      canary POSTs a chat 4 times a day, 27 runs since 10-22, plus real visitors; not observable from here); **DealHunter**
      (agentic-travel-booking-system, demo profile `demo-gpt-oss-120b`; 0 log lines naming the model in `dealhunter-prod-260812` in 7 days);
      **swasarthi** (doubt eval: 444,666 tokens in three runs, 10-23 08:19, 10-24 00:11, 10-29 04:13; its 10-23 + 10-24 runs alone are
      336,050 tokens within about 16 hours with 1 error, and the 10-24 02:30 probe and the 10-29 06:52 benchmark call both succeeded, so it
      cannot be on a 200,000-cap failover org: BELIEVED, from arithmetic); **agentgauge-r1** and **token-efficiency-scorer** (research
      code; no run output in the window found).
    - Other models only (no effect on the 120b pool): agentic-shopping-assistant, next-season-styles, expense-tracker,
      multimodal-fashion-recommender, agentgauge, gold-rate-tracker.
  - Re-decide at the first sale (`ops/runbooks/groq-paid-tier.md` section 6), with a Groq-console reading of the shared org's daily usage.

## Session 31 (autonomous, 2026-10-23 to 2026-10-25): what changed

Full record: `docs/autonomy/S31_PROGRESS.md`; handoff: `docs/HANDOFF_2026-10-27_s31.md`.

- **Amendment 16 (run 4: targeted training additions + input-length arms) FAILED** on its one sealed evaluation: E2 recall on 4+ star reviews 0.905
  (lower bound 0.841 < 0.85) and E5 sentiment F1 -0.021; E1, E3, E4, E6 met (`docs/reports/amendment16-results.md`, verifier recomputed: 0
  differences). The 256/512-token arms were dropped before training by the Cloud Run capacity probe (p95 1,107 / 2,137 ms > 1 s).
- **Amendment 17 (served run 2 + a recall floor on the router, tau 0.07 chosen on validation) FAILED F2** on a fresh sealed set: recall on 4+
  star reviews 119/133 = 0.895 (lower bound 0.831); F1 0.962, F3 share 0.297, F4 recall +0.058 over gpt-oss-20b met, with precision 0.534 against 0.802 for the 20b (`docs/reports/amendment17-results.md`).
  The router stays OFF; the open problem is complaints inside positive-star reviews.
- **Classifier redeployed on the pinned numerics** (revision 00002): live parity 5/3,028 (was 81). Exact parity not reached on Cloud Run: parked for GG.
- **Reply prompt v2.2 (#298)**: invented contact details 3/20 -> 0/20 (VERIFIED, deterministic). "Not worse" could not be established: the 8B
  judges saturated and the calibrated re-judge was inconclusive (gemma3 12b failed its gate). #298 parked; reply drafting OFF.
- Controls fixed (mutation-tested): numerics-pin helper, cost-alert boundary/default/fraction, ingest-timeout client, panel-pin across sessions,
  leakage scan (fingerprints covered only 3,483 of the sealed hashes until S31; now all 11,583, and the scan runs in 2.6 min instead of 93),
  Judge.me fixture recorder (would have committed real reviewer IPs).
- Incidents: a Kaggle resume silently redid 10.25 GPU-hours (fixed: fail-closed resume, #609); the weekly GPU quota ran out once.

## Live in production (Cloud Run `review-iq`, asia-south1)

| Item | State | Evidence |
|---|---|---|
| Serving revision | `review-iq` 100 percent on `review-iq-00111-kfc` (S35 follow-up, 2026-11-03, VERIFIED; deployed by the #651 merge after #653 deployed `00110-6zb`; router flag unset; rollback `00110-6zb`, tag `smoketest`). Earlier: `review-iq-00080-4bx` at 2026-10-12 about 14:40 UTC (every merge to main deploys a new revision); `review-iq-admin` on `review-iq-admin-00063-tgq`. `DEMO_MAX_SHARE=0.1` on the service (set 2026-10-12) | VERIFIED `gcloud run services describe` (S23, per the orchestrator's session record; not re-run in this docs pass) |
| Primary LLM | Groq, key secret `groq-api-key-samidha`. Groq limits are per account pool, and the benchmark key shares the Personal account with the production keys (GG, Groq console, #510), so eval and prod draw on the same pools | VERIFIED env; sharing per GG and #510. BELIEVED: the benchmark and failover keys share one org (identical org id in two 429 bodies) |
| Failover | Secondary Groq key (`groq-api-key`), `openai/gpt-oss-120b`, `SECONDARY_PROVIDER_KIND=groq` (ADR 0038). The variable has NO default now: unset with a secondary configured fails loudly at startup (#509 merged). Nightly probe is a Cloud Run Job `failover-probe` plus Scheduler `failover-probe-nightly` (02:30 UTC) reading Secret Manager directly (#503, #504 merged); alert via a log-based metric to the existing email channel. Runs seen: one PASS, one real FAIL on quota (shared pool near 199K of 200K), one forced failure that opened the alert | VERIFIED executions. After the next CI deploy ships the Dockerfile COPY line, re-run `PROBE_SOURCE=image bash ops/probes/apply-failover-probe.sh` (open) |
| 429 visibility | Every final Groq 429 logs `llm.rate_limited` (WARNING), each failover logs `llm.failover` (#491 merged and deployed); before it a 429 left no event | VERIFIED merged. Prod log search 2026-10-10..12 05:07 UTC found 0 x 429 and 0 failovers, but prod made only 3 Groq calls then, none clearly in the pool-full period: the clean log says little |
| Gemini fallback | **Removed from app code** (#360); `GEMINI_API_KEY` is still bound on the service until GG does the ADR 0035 clean-up | VERIFIED merged and deployed |
| OpenRouter | Env unbound; the runner service account's `secretAccessor` binding on `secondary-provider-api-key` was removed 2026-10-12. The secret is kept (1 version) | VERIFIED |
| Supabase service-role key (leaked-key incident) | CLOSED 2026-10-10 | VERIFIED: removed from Cloud Run (step d); GG disabled legacy API keys (step f); probe `python -I g4_jwt_dead.py` returned HTTP 401 `Legacy API keys are disabled` on `/rest/v1/` for the legacy service_role JWT (role service_role, ref enqpluazgxewepchdeut, exp 2094); before step f the same probe returned 200. Zero consumers (no Cloud Run service or job bound it; code only falls back to it when the anon key is empty, and `SUPABASE_ANON_KEY` is set); secret `supabase-service-role-key` (1 version) deleted, list now shows 0. Anon path: auth endpoint with the publishable key returns 400 `invalid_credentials` for bad credentials (key accepted), `/api/health` 200. BELIEVED: a full login with a real account was not run (no credentials). The Secret Manager value is assumed to be the leaked JWT (same ref and role; not provable) |
| Migrations | 46/46 applied; `20261009000003` (weekly_digest CHECK + `list_orgs_with_weekly_digest`) applied 2026-10-10 as review_iq_migrator; `push.py --verify` PASS=99 | VERIFIED 2026-10-10; Migration Drift Check and Schema Drift Check workflows green after apply |
| Schedulers | ingest-tick ENABLED (every 2 min); digest-daily and detector-sweep PAUSED; failover-probe-nightly ENABLED; no weekly job | VERIFIED (orchestrator record, 2026-10-12) |
| Admin service | `review-iq-admin` has NO IAM bindings: unauthenticated gets 403; an identity token without Basic gets 401 from the app (Basic is the second factor). The earlier "IAM-gated" claim was FALSE from 2026-08-13 16:43:54Z (`allUsers` run.invoker) to 2026-10-12 07:48:06Z, about 60 days. See the incident section. Doc correction is #512 (draft, gate 4) | VERIFIED 2026-10-12 (audit log, live requests) |
| Admin secret pinning | `ADMIN_PASSWORD_HASH` is pinned to Secret Manager version 3 on BOTH services (explicit version: `latest` returns FAILED_PRECONDITION when the newest version is disabled). Versions 1 and 2 destroyed 2026-10-12 14:42 UTC. All other secret refs are still `latest` | VERIFIED |
| API keys and orgs | 0 active API keys (6 unused keys revoked 2026-10-12 14:45 UTC; none used since 2026-07-07; nothing in the repo, workflows or secrets references any). 19 organizations, all GG's or test fixtures | VERIFIED; org ownership confirmed by GG |
| Trigger tokens | ROTATED in S24 (A4). `INGEST_TICK_TOKEN`, `DIGEST_TRIGGER_TOKEN`, `DETECTOR_SWEEP_TRIGGER_TOKEN` are now Secret Manager refs pinned to explicit versions (the plain env vars were removed in the same `gcloud run services update`), and the three Scheduler headers were PATCHed to the new values. Values were generated in memory by `scripts/rotate_trigger_tokens.py` (#532) and never printed, logged, put in argv or written to a file. Live revision `review-iq-00086-v2v`. A first attempt failed at the Cloud Run update because the runtime service account lacked `secretAccessor` on the new secrets; per-secret grants were added and the script re-run. That failed attempt had already dropped the plain vars from the service spec, so the "old plain value now returns 401" check could not be run as a direct test | VERIFIED: a random token returns 401 on all three endpoints, the new ingest token returns 200, secret versions read back equal to what was written (compare only, nothing shown). BELIEVED: the old exposed values are rejected, because nothing accepts them any more (structural, not directly tested). The script disables the previous secret versions only after its checks pass (destroying them is a separate step); older Cloud Run revisions still hold the old plain values in their specs, so they must not be re-routed to |
| Uptime monitoring | Monitoring as code (#500, #501 merged): HTTPS check `api-health-https` (6 regions, body must contain `"status":"ok"`, 10 s timeout), availability policy (2 regions, 120 s), NEW failure-rate policy (pass fraction below 0.97 over 900 s; replay of 2026-10-09..12 data opens 2 incidents, silent on 5 probe-side blips and 3 single-region bursts), NEW certificate-expiry policy (under 14 days; currently 50.8 days). The old HTTP check was deleted after the new one proved green. Known gaps: a single-region failure never alerts; one email route. Secret Manager data-access logging: ENABLED in S24 (A5) for `secretmanager.googleapis.com` only (DATA_READ, via an etag-guarded `set-iam-policy` that added `auditConfigs` and changed no binding), so secret reads from 2026-10-17 on are logged; earlier reads stay unlogged. Fit to the free Cloud Logging allotment (50 GiB per project per month) was checked against the project's measured ingestion for the last 30 days (`logging.googleapis.com/billing/bytes_ingested`); the result is in the A5 session record, not a committed artifact. Watch it for one month, since secret-read volume is new | VERIFIED (orchestrator record). A temporary failing check opened an incident about 4 min 22 s after creation; inbox RECEIPT is NOT proven (GG to confirm `s23-alert-test`). #502 (retire `uptime-alert.yml`) is HELD until then |
| `/health` 503s | 23 in 2026-10-10..12 (about 10 bursts of a few to about 20 s), all `reason=db_timeout` with an empty error. ROOT CAUSE NOT PROVEN. Healthy ping 1.77 s fixed cost. Measured from a Cloud Run job in Mumbai (`reports/ops/db_latency_s23.json`, PR #499, open, not on main): DB is the Sydney pooler (transaction mode, port 6543); one TCP round trip p50 218.8 ms; new connection p50 1773.8 ms (connect 1333.3 + `SELECT 1` 440.5); n 60. #494 merged (8 s guard, stage/connect_ms/elapsed_ms diagnostics, `health.db_slow`). S24: #513 (pool module) and #514 (`/health` pooled) are MERGED; #515 (all call sites, gate 4) stays parked for GG. The real-Postgres tenant-isolation suite (`tests/integration/test_pooled_connection_isolation.py` on #515's branch) was RUN in S24 against ephemeral postgres:17 in CI: 6 of 6 cases pass (scope leak to the next borrower, rolled-back uncommitted write, interleaved open transactions across orgs on two physical connections, randomized borrow sequence, failed statement then reuse, cross-org INSERT rejected on a reused connection). Measured live after the merges (S24, from GG's workstation, client wall clock, n 30 each, 1 s apart): `/health` p50 558 ms, p95 2712 ms, max 15599 ms; the no-DB `/openapi.json` p50 699 ms, p95 1087 ms. So the DB ping now adds no visible time over the network floor, against 1.77 s per probe before pooling (Mumbai job measurement). The 15.6 s max is one outlier (BELIEVED cold start, not diagnosed). NOT proven: that the running image contains #514 (the image push time, 07:41Z, is 1 min 41 s after the #514 merge, which fits but does not prove it), and no in-Mumbai after-measurement exists; the workstation numbers include the internet path. A Mumbai region move is a PLAN only (`docs/ops/db-region-migration-plan.md` in #499) | VERIFIED measurement artifact (on the #499 branch); cause BELIEVED (connection setup cost), unproven |
| Demo allowance | Trailing-24 h token ledger (in-memory, per instance) with `DEMO_MAX_SHARE`; sees only the demo's own tokens, not eval or production extraction (a persisted shared ledger needs an RLS policy change, gate 4). The "resets at midnight UTC" text is gone (#493 merged) | VERIFIED merged |
| Classification engine | `engine/` on main; not deployed anywhere (deployment waits for the review-intent model) | VERIFIED |
| Private classify service (S31) | `review-iq-classify`, asia-south1, revision `review-iq-classify-00002-zh5` (image `review-iq-classify:b3cabc36d2b8`, digest `sha256:69618259...`, built by Cloud Build from main `b3cabc3` with the ORT numerics pin), 1 vCPU / 2 GiB, min 0, max 2. Rollback image tagged `keep-classify-prev` (the S29 digest `sha256:b6d3ef10...`). PRIVATE: exactly one binding (`roles/run.invoker` -> `review-iq-runner@`), no public principal, unauthenticated POST 403 (re-checked 2026-10-22). **Nothing calls it** (router OFF). Live parity on the 757 sealed reviews: **5 of 3,028 decisions differ** (S29: 81), all abstention-boundary flips; 87 percent of reviews bit-identical in probability. Cold starts 12.0 / 17.3 / 13.8 s. Server p95 311-456 ms per minute at 128 tokens. Registry about 1.98 GB in total after the push (both classify images kept): about $0.15 a month at the BELIEVED $0.10/GB-month | VERIFIED (`reports/serving/classify_redeploy_s31.md`) |
| Judge.me connector | Code merged behind `ENABLE_JUDGEME_CONNECTOR` (default off): spec, client, mapper and scans, sync engine (#351-#354). Migration and the rest of the stack are open PRs | VERIFIED merged; flag off; nothing applied |

## Model: what is proven, what is in progress, what each feature needs, the honest gaps

**Proven (public benchmarks, sealed test, 3 seeds, bit-reproducible across two Kaggle sessions).**
A fine-tuned multilingual-e5-base encoder with a linear head, calibrated on validation:
known-intent macro-F1 and accuracy on CLINC150, BANKING77 and MASSIVE-en (`docs/reports/e2-benchmark.md`, every
number rendered from `reports/engine/e2/*.json`); precision at coverage with a conservative, validation-style
threshold rule; open-set rejection (Mahalanobis best AUROC on all four unknown sets); int8 CPU serving inside
the 100 ms p95 target on one thread once the threshold is recalibrated on the int8 model. Against a prompted
LLM on BANKING77, paired on the same 168 items, it leads on accuracy (0.917 against 0.786, difference +0.131
[0.071, 0.196], McNemar p 0.00011) and, the headline, on calibration: at a 95 percent precision requirement it
answers 96.4 percent of inputs against 13.1 percent for gpt-oss-120b (coverage intervals [0.869, 1.000] and
[0.000, 0.488], oracle points, public benchmark, not review text). On CLINC150 the paired comparison against qwen
is UNDERPOWERED (n 109, difference +0.055 [0.000, 0.119]). Source: `docs/reports/e2-benchmark.md`
(`reports/engine/e2/paired_*.json`), merged in #386.

**In progress.** Review intent on real review text. Pilot 1 passed no task. Re-pilot 1 (fresh items, v2
definitions, four model families) gave: sentiment alpha 0.759 and urgency 0.683 USABLE-WITH-CAVEAT; 10-class
intent 0.653 FAIL; explicit-no-repurchase 0.487 FAIL; aspect presence FAIL; aspect sentiment usable for beauty and
food; mining did not fill the rare classes. Amendment 4 (committed before any run) coarsens the taxonomy to
`needs_action` (yes/no) and a five-value broad intent, keeps sentiment, urgency and beauty/food aspect sentiment,
and re-pilots on 360 fresh items (zero overlap with earlier pilots, verified). Re-pilot 2 (VERIFIED, `reports/labelling/pilot3/repilot2.json`, #389): no task PASSes; five are
USABLE-WITH-CAVEAT (needs_action alpha 0.789 / consensus 0.960; 5-class intent 0.711 / 0.903; sentiment 0.719 /
0.883; urgency 0.704 / 0.930; aspect sentiment beauty 0.749, food 0.744). delivery and service have 4 consensus
items each: reported as insufficient data. Amendment 5 (#390, merged before any scale run) sets the scale-labelling
rule: two-judge training labels with a mistral tiebreak, a four-judge sealed test, about 5,000 items, gate
unchanged. Scale labelling is DONE (VERIFIED, #465): 5,000 items; sealed set of 763 labelled by four judges, none of the tasks
PASSes the label-quality gate (all USABLE-WITH-CAVEAT). The e5-base multi-task model (run 1, 6 epochs, val macro-F1 still
rising) reproduces the panel consensus on the sealed set: needs_action accuracy 0.960, conservative p0.95 coverage 0.917
at precision 0.983. These are agreement with silver labels; the four labelling judges score 0.97 to 0.99 against the
other three, so the encoder is a cheap copy of the panel, not better than it. delivery, service, urgency high and
several aspects are insufficient data. Source: `reports/intent/model_report.md`.

**S23 (2026-10-12/13).** The sealed set is 757 items after leakage-ledger exclusions (763 minus 6: 4 exact and
2 near-duplicate hits in benchmark and vernacular_v2; ledger and near-duplicate scan are CI-enforced, #467, #474).
Run 2 (same recipe, up to 30 epochs, validation-only early stopping, best epoch 7, int8 export, CPU latency) is
merged (#478, #479, #481). The out-of-domain food-delivery auxiliary set (for delivery/service) was DROPPED on
2026-10-12 (panel alpha 0.45, scraped from Google Play) and deleted from Kaggle and disk (BELIEVED per the
orchestrator record; #486 and #487 are closed). Run 3 (safety stratum added to training) is a NEGATIVE RESULT and
environment-confounded; its code and results are open PRs (#495 to #498), not on main, so the run 3 numbers below
come from the artifacts on the #498 branch (`reports/intent/eval_run3.json` and `model_report.md` there).
A 5-seed paired re-run per arm (Amendment 8, #505) and per-class-threshold serving as the default (#506, #507)
are open PRs. The comparison against plain-prompted LLMs (the moat) is NOT complete: see its subsection.

## Sealed results: review-intent encoder (silver labels, never human truth)

Source: `reports/intent/model_report.md` on main (runs 1 and 2; `eval_run1.json`, `eval_run2.json`; evaluation
commit `a74d535`) and on the open #498 branch (run 3). Convention: macro-F1 [95 percent bootstrap, item level; the
cluster interval resamples products and is within 0.005 of the item interval on every core task in the report].
A class with fewer than 20 sealed positives is reported as insufficient data. Single seeds: run-to-run differences
are not separated from seed noise (see the run 3 control below).

| Task (n) | Run 1 (6 epochs) | Run 2 (best epoch 7) | Run 3 (safety stratum in training) |
|---|---|---|---|
| needs_action (717) | 0.923 [0.892, 0.948] | 0.929 [0.900, 0.952] | 0.911; diff vs run 2 -0.018 [-0.039, 0.002] |
| broad_intent (700) | 0.825 [0.781, 0.866] | 0.844 [0.805, 0.880] | 0.837; diff -0.007 [-0.046, 0.030] |
| sentiment (673) | 0.920 [0.890, 0.945] | 0.939 [0.912, 0.961] | 0.933; diff -0.006 [-0.026, 0.016] |
| urgency (703) | 0.893 [0.856, 0.926] | 0.894 [0.856, 0.926] | 0.885; diff -0.008 [-0.040, 0.021] |
| aspect:beauty:results_efficacy (192) | 0.862 [0.784, 0.928] | 0.926 [0.871, 0.975] | not tabulated here |
| aspect:food:taste (109) | 0.855 [0.765, 0.928] | 0.863 [0.778, 0.936] | not tabulated here |

Run 2 conservative p0.95 (threshold chosen on validation, applied once to the sealed set): needs_action coverage
0.894 at precision 0.988; broad_intent 0.790 at 0.977; sentiment 0.831 at 0.989; urgency 0.832 at 0.990. Majority-class
macro-F1 for the same four tasks is 0.458, 0.283, 0.446, 0.469 and TF-IDF + LR is 0.807, 0.698, 0.821, 0.768
(`model_report.md`, baselines). Run 2 CPU latency (Ryzen 7 6800H, batch 1, int8_linear): p50 78.9 ms, p95 114.6 ms;
fp32 p95 154.2 ms (the Kaggle-Xeon figure in the features table is a different machine).

Run 3 verdict (pre-registered Amendment 7; `model_report.md` on the #498 branch): criterion A (every core task within
-0.02 of run 2) PASS; criterion B (urgency=high recall up with an interval excluding 0, precision not down more than
0.05) FAIL. The `run2_local` control (run 2 recipe re-run on this machine, no safety data) differs from run 2 by
-0.026 macro-F1 on broad_intent, so seed and environment noise is the size of the effects. NEGATIVE RESULT, not
promoted.

**Safety stratum (urgency=high; enriched, keyword-mined, silver labels; never pooled with the sealed set above; not
a base rate).** Binding n = independent positive groups: 131 before ledger exclusions, 130 evaluated after (nominal
positive items 143 before, 142 after). The pre-registered bar of 138 independent positives (`docs/specs/review-intent.md`)
is NOT met. Train plus validation hold 174 positives (BELIEVED, orchestrator record). Group-bootstrap 95 percent
intervals, `model_report.md` on the #498 branch:

| Run | Operating point | Recall | Precision |
|---|---|---|---|
| run 2 | argmax | 0.119 [0.068, 0.179] | 0.838 [0.636, 1.000] |
| run 2 | threshold chosen on safety validation | 0.865 [0.804, 0.918] | 0.643 [0.572, 0.708] |
| run 3 | argmax | 0.877 [0.823, 0.933] | 0.669 [0.598, 0.733] |
| run 3 | threshold chosen on safety validation | 0.931 [0.886, 0.971] | 0.635 [0.569, 0.694] |

Run 3 minus run 2 (paired): argmax recall +0.758 [0.688, 0.832], precision -0.169 [-0.325, 0.017] (past the 0.05
guard); matched-threshold recall +0.065 [0.016, 0.122], precision -0.008 [-0.057, 0.038]. Serving finding: int8
collapses argmax recall on urgency=high (0.035 to 0.154 across variants, against 0.877 in fp32) while threshold
recall survives (0.650 to 0.750), so rare classes must be served with per-class thresholds, never argmax.

### Insufficient data (fewer than 20 sealed positives; no metric is given)

- Intent classes delivery (1 sealed positive) and service (0); sentiment neutral (11) and mixed (19); urgency high
  on the sealed set (4). Source: per-class table, `model_report.md` (run 2).
- Aspect tasks: beauty value (14), food ingredient_quality (17), food efficacy_claims (13), food quantity (3) have no
  metric at all; macro-F1 is withheld for beauty texture, skin_reaction, fragrance and food value (fewer than 2
  classes with 20 positives), accuracy only. Classes under 20: texture negative (6) and neutral (4), skin_reaction
  positive (12) and neutral (1), fragrance negative (8) and neutral (2), food value negative (11) and neutral (2),
  results_efficacy neutral (4), food taste neutral (0).
- delivery and service stay insufficient after the auxiliary-data attempt was dropped; they need real customer
  reviews (Judge.me ingestion), not out-of-domain data.

### Moat comparison (plain-prompted LLMs against the encoder): 20b ARMS DONE, 120b PENDING A VALID KEY

All labels are the four-judge panel consensus (SILVER), never human gold. Pre-registered harness: #477; amendments in
`docs/specs/review-intent.md` (7 and 8 run 3, 9 the local 20b arm, 10 the few-shot arm, 11 the compare rule).

- **20b zero-shot, local (Amendment 9, merged #525 to #527).** gpt-oss-20b on Ollama on two Kaggle T4s, digest equal to
  the registered manifest, all 757 sealed items. At n=300 the registered rule decided broad_intent and urgency
  (encoder ahead) and left needs_action and sentiment undecided, so the run continued to 757. Groq-vs-local
  agreement on the 502 overlapping ids is in `reports/intent/moat_local20b/agreement.json`. VERIFIED, committed
  artifacts under `reports/intent/moat_local20b/`.
- **20b few-shot, local (Amendment 10, merged #530).** 7 worked examples from TRAINING items only. The stopping rule
  fired at n=300 and the run stopped there. **RETRACTED reading:** that run said few-shot was worse on every task, but 27 of
  300 few-shot (and 6 of 300 zero-shot) completions hit the 600-token cap with empty content and scored wrong, so the
  difference was largely a harness artefact. The artefacts stay on main, labelled cap 600, under
  `reports/intent/moat_local20b_fewshot/`.
- **20b re-run without truncation (Amendment 12, merged #538).** Canary rung 1 (reasoning effort low, max_tokens 1500) gave 0 of
  30 empty; the few-shot arm was re-run from the start on Kaggle (all 757 sealed ids; the stopping rule left sentiment and
  urgency undecided at n=300) with a zero-shot arm of identical settings on the first 300. Empty or unparseable completions:
  0 of 757 and 0 of 300. VERIFIED, `reports/intent/moat_local20b_fewshot_v2/`. Findings on matched ids (silver, n about 250 to
  280 per task): few-shot is worse than zero-shot on needs_action, better on urgency, not separated on broad_intent accuracy
  and sentiment. Against the encoder (Amendment 11 rule): the encoder beats both arms on broad_intent, beats zero-shot on
  urgency, and is NOT separated from zero-shot on needs_action or from either arm on sentiment. So the moat claim stands for
  broad_intent and urgency only; the earlier "encoder ahead on every task" was built on arms with empty answers. Caveats: reasoning
  effort low is itself a change (the zero-shot v2 arm differs from the cap-600 zero-shot in both directions); n is 300. The two
  other S25 caveats are resolved by Amendment 13 (next bullet): the effort field is honoured, and both v2 arms (the ones every
  verdict here uses) ran on ONE Ollama build; only the cap-600 arms ran on others.
- **One Ollama build, and `reasoning_effort` tested (Amendment 13, S26, registered before any row; #542).** Builds actually used
  (from the committed `run_status.json` files): cap-600 zero-shot 0.40.3, cap-600 few-shot 0.40.5, BOTH v2 arms 0.40.6. The
  kernel now downloads the v0.40.6 release asset from GitHub and refuses to continue unless its sha256 equals the published
  digest (the Kaggle run matched it). Test (20 zero-shot items, same items at none/low/medium/high, completion tokens): mean 558 (default), 379
  (low), 549 (medium), 822 (high); high longer than low on 20 of 20 items, exact sign test p 2e-06, median 377.5 against 739.5
  (ratio 1.96); criterion (p below 0.05 and ratio at least 1.25) MET. VERIFIED, `reports/intent/moat_effort_check/`. So "reasoning
  effort low" in Amendment 12 was a real setting, and the default behaves like medium. Not shown: that answer quality is unchanged
  across settings, or the same effect on the few-shot prompt. Consequence for comparisons: the v2 few-shot vs v2 zero-shot pairs
  are same-build, same-settings and stand; any v2-versus-cap-600 difference mixes truncation, effort and build and is not separable.
- **The moat claim, as far as the evidence goes (S26; silver labels, first 300 sealed ids, matched per task, v2 arms, 20b only).**
  Accuracy edge over gpt-oss-20b zero-shot: broad_intent 0.916 against 0.747 (paired difference +0.168 [0.117, 0.220]) and urgency
  0.942 against 0.851 (+0.091 [0.044, 0.142]); the registered rule says the encoder beats it on both. No accuracy edge on
  needs_action (0.957 against 0.957, difference 0.000 [-0.028, 0.028]) or sentiment (0.960 against 0.941, +0.020 [-0.004, 0.047]):
  NOT separated, so there the reasons to prefer the encoder are cost, latency and independence from a provider quota, not accuracy.
  Source: `reports/intent/moat_local20b_fewshot_v2/moat_compare_v2.{json,md}` (code commit in its header). 120b: PENDING (no key), so
  nothing is claimed against it. Cost and latency per 1,000 reviews, both models, all four tasks in one pass:

  | | encoder (static-int8 ONNX, own Cloud Run service) | gpt-oss-20b via Groq, effort low |
  |---|---|---|
  | cost per 1,000 reviews | about $0.0044 outside the free tier, $0 inside it (up to about 1.3 million reviews a month in the free vCPU allowance). BELIEVED: Cloud Run unit prices ($0.000024 per vCPU-s, $0.0000025 per GiB-s, $0.40 per million requests) are recalled, not verified against Google's page this session; the 137.2 ms is VERIFIED local-container p50 | $0.133 (default effort $0.187, high $0.266). Price VERIFIED in `app/core/pricing.py` (as of 2026-09-10); completion tokens VERIFIED (mean 379.1 at low, effort check); prompt tokens ESTIMATED at 260 (911 characters, not tokenised) |
  | latency per review | batch 1 p50 137.2 ms, p95 245.8 ms in a 1 vCPU container (S25, local Docker); 161.5 / 302.6 ms client side over HTTP (S26 rehearsal). Cloud Run NOT measured | NOT measured on Groq for 20b. Measured only locally: the mixed T4 run took 2086 s for 1,057 reviews on two servers, about 4 s per review per server (mostly few-shot, about 1,112 tokens). One Groq sample exists (120b failover, 259 in/437 out): 4.75 s |
  | quota | none | about 640 tokens per review means about 313 reviews a day on a 200,000-token daily pool (the figure in this file's failover row, BELIEVED per account) |

  Ratio of cost: about 30 times, on estimates marked above; it moves with the Cloud Run prices and the prompt-token estimate, not with the
  direction. This is a cost and quota argument at the model-serving layer; it says nothing about Groq's price changing.
- **Moat table (S27 consolidation; silver labels, first 300 sealed ids matched per task, v2 arms, 20b zero-shot only; 120b PENDING).**
  Source `reports/intent/moat_local20b_fewshot_v2/moat_compare_v2.{json,md}`. Accuracy, paired item bootstrap 95 percent:

  | task (matched n) | encoder | gpt-oss-20b | encoder minus 20b | reading |
  |---|---|---|---|---|
  | broad_intent (273) | 0.916 | 0.747 | +0.168 [0.117, 0.220] | accuracy edge |
  | urgency (275) | 0.942 | 0.851 | +0.091 [0.044, 0.142] | accuracy edge |
  | needs_action (281) | 0.957 | 0.957 | 0.000 [-0.028, 0.028] | not separated: edge is cost, latency, quota |
  | sentiment (253) | 0.960 | 0.941 | +0.020 [-0.004, 0.047] | not separated: edge is cost, latency, quota |

  Cost per 1,000 reviews (all four tasks in one pass): encoder about $0.0044 outside the free tier (BELIEVED unit prices), 20b $0.133 at
  low effort (price VERIFIED, completion tokens VERIFIED, prompt tokens ESTIMATED): about 30 times. Latency: encoder 137 ms p50 per
  review (local container); 20b not measured on Groq. Details and caveats in the S26 bullet above.
- **Encoder-first routing (Amendment 14, S27; draft #559, flag OFF, verdict: DO NOT ENABLE).** Registered (commit ed74662 on #559's branch; the spec text
  lands on main with #561) before any router output. Capacity arithmetic is in the product-wide capacity section below. Measured on the 757 sealed ids
  with the served ONNX decisions: rule R1 (route when needs_action is yes or abstained, or urgency is high-candidate or abstained) sends 208
  = 0.275 [0.244, 0.308] to the LLM (expected 0.25 to 0.45). Quality criteria (silver labels): C1 urgent reviews, safety-stratum test (130
  independent gold urgency=high groups, ENRICHED not a base rate): R1 routing recall 1.0 [0.971, 1.0], MET. C4, the urgent items the
  gpt-oss-20b zero-shot path also caught (44 groups, 720 LLM rows, 0 empty): 1.0 [0.920, 1.0], MET. C3, gold needs_action=yes on the sealed
  set: 106 of 111 = 0.955 [0.8989, 0.9806], the lower bound misses the 0.90 bar by 0.0011, MISSED (S41: without six copied reviews 103 of 107, which meets it; see Session 41). By the registered rule R1 must not be
  enabled; no criterion was changed after the result. S28 error analysis of the 5 misses (`reports/intent/fresh15/c3_miss_votes.json`): the
  four-judge panel did NOT split on them (2 are 4-0 yes, 3 are 3-1 yes; across all 111 gold-yes items 90 are 4-0 and 21 = 18.9 percent are 3-1),
  the encoder was confident on all five (p(yes) 0.035 to 0.099), so they are not all ambiguous labels. Amendment 15 (S28, registered before any
  fresh item was drawn; merged #561, result #565) is the larger re-test on 2,000 FRESH items (666 apparel, 667 beauty, 667 food; English
  only because the Hinglish pool was exhausted; zero overlap with every earlier set by hash, exact text and near-duplicate, and the set is
  now on the sealed list, `leakage_ledger check` ok), labelled by the four-judge panel (SILVER). 1,924 reached consensus, **306 are gold
  needs_action=yes** (expected 270 to 360). **A (absolute) MET:** R1 routes 292 of 306 = 0.954, Wilson 95 [0.925, 0.973], lower bound >= 0.90.
  **B (non-inferior to the all-LLM path, margin 0.05) MET:** the stand-in for the all-LLM path (gpt-oss-20b zero-shot answering the same
  needs_action question, effort low, Ollama 0.40.6 pinned and digest-checked; 0 empty of 2,000 rows) catches 275 of 306 = 0.899 [0.860, 0.928];
  delta recall_R minus recall_L = +0.056, paired bootstrap 95 [0.013, 0.098]. Precision goes the other way: 0.542 for the router, 0.747 for the 20b
  (reviews without a judge consensus counted as wrong; `reports/intent/router_precision.json`). Router recall on 4-0 positives 0.966, on 3-1 positives 0.918;
  8 of the 14 misses are 4-0 yes and 6 are 3-1 (S29 CORRECTION: this text said 9; `result.json` always held 225/233 and 67/73). R1 routes 0.2695 of this set (multiplier 2.92 at an open rate of 0.1). `reports/intent/fresh15/`.
  Deviations and limits: the PANEL ran on an unpinned Ollama build (a queued earlier kernel version without the pin ran; the old kernel does
  not record the build), as the earlier panels did; the comparator is the 20b only (no 120b key) and the production extraction has no
  needs_action field; silver labels; corpus samples, not a customer stream. Under the registered rule this removes C3 as the reason Amendment
  14 says the router must not be enabled, and enables NOTHING: persisting skipped reviews (a migration, gate 4) and the on-open extraction
  path do not exist, and turning it on is a separate product decision.
  **S29 error analysis of the 14 misses** (`reports/intent/fresh15/miss_analysis.json`, #570; descriptive, nothing tuned; review text stays private,
  the file holds ids, tallies, lengths and one reader's tags, BELIEVED): 9 are 4 or 5 star reviews that praise the product and mention a defect, a fit
  problem, a return or an exchange (recall on gold-yes at >= 4 stars 58/67 = 0.866 [0.764, 0.928] against 0.979 [0.952, 0.991] at <= 3 stars);
  7 are over the 128-token cut (recall 60/67 = 0.896 [0.800, 0.949] over it, 232/239 = 0.971 within it; for one the only cue lies past the cut);
  4 (three of them 3-1) are taste complaints with no request, label-ambiguous and not worth chasing. Encoder p(yes) on the misses 0.013 to 0.123.
  The 14 ids are now development-exposed and must not be counted in a later evaluation. **PROPOSAL, not started (a pre-registered Amendment 16,
  written before any new data):** (1) targeted training examples from NON-sealed pools: mixed praise-plus-problem reviews at >= 4 stars and long
  reviews with the cue late, labelled by the four-judge panel on Kaggle; (2) a head-and-tail truncation ablation on validation only; (3) a NEW fresh
  set (not fresh15; the remaining pool size must be checked first) with criteria fixed in advance: routing recall lower bound >= 0.90 overall AND
  >= 0.85 on the >= 4 star stratum (today 0.764), routed share <= 0.30, no task's validation macro-F1 down by more than 0.02, and non-inferiority
  to the all-LLM path as in Amendment 15; (4) evaluated on the numerics the router will actually run on (next section), not the laptop's.
- **Compare rule, Wilson lower bound, matched coverage (Amendment 11).** Merged as #535 (statistics, spec) and #536 (loading,
  writer, cap-600 report with a notice); #531 closed as superseded. #531 failed gate 3 because of the 577-line module, not the
  generated files, which were already under the designated path.
- **Run 3 seeds (#529).** Merged as generated artifacts under `reports/intent/run3_seeds/`.
- **120b: PENDING.** The benchmark Groq key returns HTTP 401 and no workaround was attempted. The 120b arm needs a
  valid key in an org separate from the failover pool, or another provider. No 120b comparison number exists, and
  nothing here says 120b loses or wins.

### Served model: `POST /v2/classify` is DEPLOYED PRIVATELY (S29), flag OFF, nothing calls it (S24 A6; split in S26)

**S29 state.** GG approved the deploy (about 4 cents a month of registry storage). #545 (image, CMD `app.classify_service`) was rebased and merged; #571
(deploy script via Cloud Build, runbook with these numbers; gate 4) is open for GG. The image was built in CLOUD BUILD, not locally (laptop overheat
rule): Google's pricing page (read 2026-10-20) gives 2,500 free build-minutes a month on the default pool; October's 43 builds used about 30; this build
took about 2 minutes (a first attempt failed in 45 s: the Cloud Build docker client has no `--build-context`, so the weights are a local image named
`artifacts`). The uploaded 392 MB weights tarball was deleted from the Cloud Build bucket afterwards. Deployed with the script's flags by image digest;
access asserted (one invoker, no public principal, 403 unauthenticated; the project Owner can invoke without a binding, which is standard).
- **Live parity target (0 mismatches) NOT met.** 757 sealed reviews, one per request, identity token: 0 errors, `thresholds_sha256` equal, **81 of 3028
  decisions differ (67 of 757 reviews)**, all at a class/abstained boundary. Per-review maximum probability difference vs the offline reference: median
  0.008, p95 0.143, max 0.405. The service is deterministic (8 worst items x 3 calls identical) and the laptop reproduces the offline reference exactly
  (0.0, 0 mismatches), so the cause is the host CPU's int8 kernel. On 200 sealed reviews ONNX Runtime's `session.x64quantprecision=1` run on the laptop
  matches Cloud Run (median difference 0, p95 0.0009, 1 label mismatch of 800) against 21 mismatches with the default. The mechanism (a saturating AVX2
  u8s8 path on the laptop that the Cloud Run CPU does not use) is BELIEVED; the Cloud Run CPU flags were not read. Effect on the router, silver labels,
  nothing tuned: sealed 757 routed share 0.2761 served vs 0.2748 offline; needs_action=yes recall 104/111 = 0.937 [0.876, 0.969] vs 106/111 = 0.955;
  Amendment 15's criterion A recomputed on the deployed service's decisions for the 2,000 fresh items is 293/306 = 0.9575 [0.9287, 0.975] (still met).
  OPEN decision before the router can be enabled: make `x64quantprecision=1` the reference everywhere and regenerate the validation predictions and
  thresholds and the sealed evaluation, or accept CPU-dependent decisions and gate on the served-numerics evaluation.
- Cloud Run measurements (VERIFIED): cold start 15.2 s for the first request after scale-to-zero (one sample); warm p50 124 ms / p95 136 ms (30 short
  requests, client side); 757 real reviews p50 308 ms / p95 616 ms client side; server side p50 about 206 ms / p95 about 476 ms (Cloud Monitoring, parity
  runs); memory p99 utilization 0.62 of 2 GiB. `RemoteClassifier`'s timeout is 10 s, so the first call after scale-to-zero fails open to the LLM path
  (safe, wastes the saving): raise it or set min-instances before enabling. Rollback: `gcloud run services delete review-iq-classify` (runbook).

**S26 state.** #533 was split along its seams and closed as superseded (all 47 files accounted for by blob comparison; 5 changed on
purpose). Merged, each through the gate, flag `ENABLE_V2_CLASSIFY` still default OFF: #541 thresholds/errors/flag/metrics, #544 runtime,
#547 endpoint + serving spec, #548 quantization script, #549 evaluation scripts/pred files/report, #550 parity check, #551 benchmark.
GG's decisions were implemented: own service at 2 GiB, 1 vCPU, min-instances 0; weights baked in (both sha256 pinned in the deploy
script); `requirements-classify.txt` hash-pinned (`uv pip compile --generate-hashes`, install with `--require-hashes`).
Parked as drafts (deploy config, gate 4): #545 image and hashed requirements, #546 deploy script + live batch-1 parity check + runbook.
VERIFIED this session, in the built hash-pinned image run at `--cpus 1 --memory 2g` (local Docker, NOT Cloud Run): 757 sealed reviews sent one
per HTTP request: 0 errors, 0 mismatches of 3028 decisions, `thresholds_sha256` equal to the committed file's; client latency p50 161.5 ms,
p95 302.6 ms, cgroup peak 846 MB, not OOM-killed (the check is `scripts/classify_live_parity.py`; result kept at
`D:/ml-cache/s25/live_parity_rehearsal_s26.json`, not committed). The headline precision/coverage at batch 1 is unchanged from S25.
S27 (GG decisions): the service is PRIVATE (`--no-allow-unauthenticated`, invoked only by `review-iq-runner@` with a Google identity
token, no API key, no DB credential). Merged #554: `app/classify_service.py` (only `POST /v2/classify` and `/healthz`, no docs surface,
model loaded at startup, shares `run_classify` with the unchanged public route). #545 and #546 reworked for it and kept as DRAFTS; the
deploy is DEFERRED by GG until a product path calls the classifier, so nothing was pushed or deployed and no yes/no is asked now.
VERIFIED locally (Docker, 1 vCPU, 2 GiB, hash-pinned image of the private app, NOT Cloud Run): 757 sealed reviews one per HTTP request,
0 errors, 0 mismatches of 3028 decisions, thresholds sha equal; client p50 179 ms, p95 397 ms; cgroup peak 783 MiB, no OOM. Compressed
image size 526 MB (sum of the local image's compressed layer blobs, 386.7 MB of it the model; the registry was not pushed to). A push
would add about 0.5 GB to a registry that now holds 0.79 GB against 0.5 GB free: about 5 cents a month (BELIEVED price). Cloud Run p50,
p95 and cold start are NOT measured. The deploy script asserts no public principal in the IAM policy and a refused unauthenticated request.

**S25 state (measured on the #533 branch, now merged in pieces; flag off, nothing deployed).** Served model switched from torch dynamic
int8 to **static int8 on ONNX Runtime with no PyTorch in the image** (`docs/specs/review-intent-serving.md`, numbers in
`reports/serving/v2_classify_onnx.{md,json}` on the PR branch, silver labels, local Docker 1 vCPU, NOT Cloud Run). VERIFIED:
- Batch independence: 0 of 3028 sealed task decisions differ between one review per forward, padded batches of 128 and of 8
  (max probability difference 1e-6); 0 of 757 items differ over HTTP inside the container; token ids from the `tokenizers`
  library equal the transformers tokenizer on 763 texts. The torch variant had 166 of 3028 flips.
- Honest history: the three pre-registered static candidates all missed the 0.90 validation-agreement criterion (0.86, 0.85,
  0.83); the cause was the second feed-forward MatMul (GELU outliers under per-tensor uint8). A mixed-precision candidate was
  chosen on validation only under a rule fixed before its numbers were read (Addendum 1); post-hoc candidates are labelled so.
  Chosen: validation agreement 0.9842 (torch dynamic: 0.9000), test 0.9794.
- Quality at batch 1 vs the torch numbers (different model, thresholds refit): coverage higher on all four tasks; precision about
  equal, urgency slightly lower (still above the 0.95 target). Intervals in the report.
- Container at 1 vCPU / 1 GiB: no OOM, peak RSS about 0.9 GB; cold start 7.5 s (torch 21.3 s); batch 1 p50 137 ms / p95 246 ms
  (torch 803 / 1200 ms); image 1.38 GB on disk (torch 2.21 GB). It fits a 1 GiB container but with about 120 MB headroom:
  co-hosting in the existing `review-iq` service is not advisable; a separate service (1Gi minimum, 2Gi comfortable).
- A defect found and fixed on the way: ONNX Runtime sized its thread pool from the host's cores, not the CPU quota (over a second
  per review in a 1 vCPU container); the backend now reads the cgroup quota.
- BELIEVED / not measured: Cloud Run cold start with a real image pull, CPU throttling, int8 kernel differences on other CPUs.

Below is the S24 torch-variant record, kept as history.

Flag `ENABLE_V2_CLASSIFY`, default off (404 before auth). Outputs needs_action, broad intent, sentiment and urgency
with per-class thresholds and an explicit `abstained` (urgency high is chosen by its validation-fitted threshold,
never argmax). S24 variant: run 2, `int8_ffn_full` (no doc designated one; chosen by best agreement with the fp32
CPU model under the served decision rule, a margin that is within noise). Run 3 is not served. Numbers are in
`reports/serving/v2_classify_bench.{md,json}` on the PR branch (code commit 8953ecf), all on a loaded workstation in
local Docker with 1 vCPU, NOT on Cloud Run:

- Memory: OOM-killed at 1 GiB on the first request (twice); runs at 2 GiB, peak RSS 1559 MB, cgroup peak 1087 MB.
  It needs its own service with at least 2 GiB. VERIFIED locally; which Cloud Run CPU and memory pairs are offered is
  BELIEVED.
- Cold start 21.3 s, of which model load 16.3 s. Batch 1: p50 803 ms, p95 1200 ms (n 757). Image 2.21 GB on disk.
- Parity with the offline evaluation: run in batches of 128 in pred-file order, the served code reproduces all 3028
  sealed decisions with 0 mismatches. Served one review per forward (what the endpoint does), 166 of 3028 differ, all
  answer-versus-abstain, 0 class flips, 0 urgency-high flips. Cause: torch dynamic int8 quantises activations per batch
  tensor, so a logit depends on its batch-mates. Bit-for-bit per-review parity is therefore NOT achievable; thresholds
  are bit-for-bit equal to a recomputation from the offline artifacts. In the container, 164 differ, a different set
  by 14 borderline items (torch builds differ).
- Gates: size fails (1532 hand-written plus 2214 generated lines) and the new Dockerfile is arguably gate 4; the PR body
  proposes a split. Unblocks: GG chooses the weights delivery (bake-in or bucket with a checksum pin), a separate
  service at 2 GiB or more, and adds the requirements to the lock.

## Capacity is product-wide: free inference serves about two Starter customers at best (S28)

Free inference is ONE ceiling for the whole business, not a per-customer allowance. `eval/results/capacity_model.json` says so itself: the
single production Groq key's per-model pools (200K tokens/day each, 8K TPM; the 120b pool binds) are shared by every consumer: customer
extraction, CSV ingest, the public demo, and any live eval or CI call. Tokens per extraction are measured (below), so the figures are the TOTAL
for all customers together:

| | extractions/day | extractions/month (30 d) | Starter customers at full quota (5,000/month) |
|---|---|---|---|
| hard limit, no router (today) | 140.6 | 4,217 | 0.8 |
| 100K working budget, no router | 70.3 | 2,109 | 0.4 |
| hard limit, encoder-first R1 (open rate 0.1, multiplier 2.88; NOT enabled) | 404.8 | 12,143 | 2.4 (about 2) |
| 100K budget, R1 | 202.4 | 6,071 | 1.2 |

VERIFIED arithmetic on `capacity_model.json` and the measured routing share (`reports/intent/encoder_first/` on #559); the open rate is an
ASSUMPTION. So today the whole business can extract 4,217 reviews a month on free inference, less than one Starter customer; with the router
(not enabled: Amendment 15 now meets its criteria, but persistence of skipped reviews and the on-open path do not exist) about two. **Growth (25,000/month) is not deliverable on free inference**: one
Growth customer needs 5.9 times today's hard limit, and 2.06 times the router's entire total.

Paid Groq (pay per token), at MEASURED tokens per review: 106 held-out fixtures replayed from cassettes at $0
(`eval/results/token_cost_measurement_n106.json`, `docs/cost-model.md` section 1): gpt-oss-20b (40.6 percent of traffic) 1,751 tokens in and 774
out, gpt-oss-120b (59.4 percent) 1,746 in and 647 out. At the verified unit prices in `app/core/pricing.py` (20b $0.075 in / $0.30 out per M;
120b $0.15 / $0.60; as of 2026-09-10) that is $0.000363 and $0.000650 per extraction, blended $0.000534 (recomputed this session). Per customer
at full quota: **Starter 5,000 reviews = $2.67 a month; Growth 25,000 = $13.35 a month.** With R1 at an open rate of 0.1 only 34.75 percent of
reviews are extracted: Starter $0.93, Growth $4.64, plus the encoder service at about $0.0044 per 1,000 reviews (BELIEVED Cloud Run prices):
$0.02 and $0.11. The same $0.000534 sits behind the margins in `docs/cost-model.md`. S29 CORRECTION: the S28 text here quoted Starter $59 and Growth $99 from a superseded
table in section 4 of that file; the source of truth `docs/pricing.json` and the live site say Starter $29 (INR 1,499), Growth $79 (INR 4,999), Scale $199
(INR 12,999), so the full-quota cost is 9.2, 16.9 and 26.8 percent of the price (India: 17.0, 25.6, 39.3). NOT verified: Groq's paid-tier rate
limits (TPM, requests) at these volumes, any price change after 2026-09-10, and that 106 fixtures represent the production stream. The public
pricing page and prices are unchanged and are GG's decision.

**Paid Groq from the first payment (GG decision, S29; ADR 0041 and `ops/runbooks/groq-paid-tier.md`, #574; nothing activated).** Free tiers until the first
paying customer; from their first payment their inference runs on paid Groq (Developer plan on the dedicated organisation), funded by the subscription.
VERIFIED from Groq's own pages (2026-10-20): token prices equal `app/core/pricing.py`; the upgrade needs a payment method and bills monthly in arrears
with early charges at $1, $10, $100, $500, $1,000 (India: $1, $10, then each $100); a hard monthly spend limit exists and, at the limit, EVERY key in the
organisation gets `400 blocked_api_access`. NOT verified: the Developer plan's per-model rate limits (the public page shows one unlabelled table, 30 RPM
/ 1K RPD / 8K TPM / 200K TPD, that equals what ADR 0037 called free; if it is also the paid limit, one Starter customer at quota needs about 237K
tokens a day on 120b, over its 200K pool) and a cached-input price (not listed). Per-customer cost alert at 20 percent of plan price: #573 (merged), flag OFF; at
FULL quota Growth India, Scale and Scale India are above that line by the price file's own numbers, at its typical 40 percent utilisation none is.

## Model: what each feature needs, honest gaps

**What each feature needs.**
- Per-review classes (defect, delivery, refund request...): the customers' own reviews (Judge.me ingestion, a
  real store) because the rare classes do not occur in public corpora; a re-pilot; a human audit of the consensus
  labels if a precision number is to be published as true precision rather than precision against panel labels.
- Campaign (suspicious-pattern) alerts: a plumbing change so extraction rows carry ratings and a verified flag
  (production rows have neither today); real timestamps at hour resolution; a real store to see real campaigns.
- Judge.me: a free development store, the private token, and one recording session to re-validate every metric
  on real responses; Judge.me's terms read by a person.
- Serving: a new Cloud Run service, only after the review-intent model exists.

**Honest gaps.**
- Every review-intent number so far is against panel consensus (silver labels), not the truth.
- The public benchmarks are English-dominant, short, clean intent sentences; seller reviews are longer, noisier
  and partly Hinglish. The multilingual result (in-language data matters) is the only direct evidence on that.
- The campaign detector and the Judge.me connector are evaluated on synthetic injections and fake-server
  fixtures. They test the cases we modelled.
- The reference figure for open-set rejection from the earlier private project (23 to 34 percent at 0.95
  retention) is a different task; beating it on public data is context, not a head-to-head.
- Extraction accuracy is not a moat: the full pipeline and a plain prompted Llama 3.3 70B were within two points
  on the held-out set (BELIEVED, brief figure; no committed artifact contains the plain-Llama number).

## Features: metric, target, current value, status

| Feature | Metric | Target (pre-registered) | Current value | Status |
|---|---|---|---|---|
| Known-intent classifier (public data) | Macro-F1 with accuracy beside it, 3 seeds | Beat the baseline ladder; reproduce published accuracy | CLINC150 0.966, BANKING77 0.936, MASSIVE-en 0.880 macro-F1 (e5-base); accuracy 0.967, 0.936, 0.900 | PROVEN on public data, `docs/reports/e2-benchmark.md` |
| Precision at coverage (the product claim) | Coverage where precision reaches 0.95; precision at coverage 0.9, 0.8, 0.7 | Claim only with a threshold chosen on other data | BANKING77: oracle coverage 0.974; threshold chosen on half then read on the other half with the conservative rule: precision 0.961, coverage 0.952, target hit in 0.96 of splits. CLINC150 holds 0.95 at full coverage. MASSIVE-en: 0.876 oracle, 0.825 conservative, hit rate 0.92 | MEASURED on public data; not yet on review text |
| Open-set / novel issue | Rejection recall at 0.95 validation retention, AUROC | Beat calibrated softmax with CI excluding zero; known retention at least 0.90 | Mahalanobis best AUROC on all four unknown sets; rejection recall 0.43 (MASSIVE-en) to 0.93 (CLINC150 out-of-scope) | MEASURED on public data |
| CPU serving (int8 ONNX) | p50 and p95 latency on one thread, cost per 1,000 | p95 under 100 ms | e5 p50 44.5 ms, p95 65.1 ms; MiniLM p50 16.2 ms, p95 22.1 ms (Kaggle Xeon 2.2 GHz); about 0.0013 and 0.0005 USD per 1,000 (arithmetic from remembered Cloud Run rates, BELIEVED) | MEASURED in process; not deployed |
| Review intent, pilot 1 | Krippendorff alpha, clear-consensus fraction (the coverage ceiling) | alpha 0.80 and consensus 0.80 to pass | Intent 0.693 / 0.893, sentiment 0.772 / 0.923, urgency 0.716 / 0.916, buy_again 0.416, mismatch 0.392, aspect presence 0.23 to 0.33 | GATE NOT PASSED |
| Review intent, re-pilot 1 (random 300) | alpha, clear-consensus fraction | alpha 0.80 and consensus 0.80 to pass | Sentiment 0.759 / 0.923, urgency 0.683 / 0.897 (both USABLE-WITH-CAVEAT); 10-class intent 0.653 / 0.863 FAIL; explicit-no 0.487 / 0.957 FAIL | NOT PASSED; led to the coarse taxonomy (Amendment 4) |
| Review intent, re-pilot 2 (random 300, coarse taxonomy) | alpha, clear-consensus fraction | alpha 0.80 and consensus 0.80 to pass | needs_action 0.789 / 0.960; 5-class intent 0.711 / 0.903; sentiment 0.719 / 0.883; urgency 0.704 / 0.930; beauty 0.749 / 0.908, food 0.744 / 0.844 | NO PASS; five USABLE-WITH-CAVEAT; delivery/service insufficient data; `reports/labelling/pilot3/repilot2.json` |
| Review intent encoder, sealed set (runs 1 to 3) | Macro-F1 per task, bootstrap intervals, silver labels | Pre-registered Amendments 5 and 7 | See "Sealed results": run 2 needs_action 0.929, broad_intent 0.844, sentiment 0.939, urgency 0.894; run 3 within noise of run 2 | MEASURED against silver labels; run 3 NEGATIVE RESULT; delivery/service insufficient data |
| Calibration vs prompted LLM (the headline) | Coverage at 95 percent precision, paired items | Claim only with intervals that separate | (Review-text moat comparison NOT complete, see its subsection.) BANKING77: 0.964 [0.869, 1.000] against 0.131 [0.000, 0.488]; accuracy +0.131 [0.071, 0.196]. CLINC150 vs qwen: n 109, difference +0.055 [0.000, 0.119], underpowered | PROVEN on a public benchmark (n 168); not on review text; not on the public site |
| Judge.me ingestion | Completeness, idempotency, edit/delete correctness, freshness, failure handling | 100 percent completeness; 0 duplicates after 5 re-runs; 100 percent edits and deletions after reconciliation; p95 freshness within the interval | All met on fixtures (synthetic): completeness 100 percent across 7 sizes and 3 orders; 0 duplicates; edit lag 1 run, deletion lag 12 h (unknown order); freshness p95 5.75 h at a 6 h schedule | CODE MERGED OFF; migration and real-store check pending |
| Campaign (suspicious-pattern) detector | Alert-level recall, false alerts per product-month, time to detect | Recall above the best baseline with CI excluding zero, at most 1 false alert per product-month, wording test passes | SYNTHETIC: recall 0.880 [0.855, 0.903] vs best baseline 0.782; 0.060 false alerts per product-month on assumed-organic real streams; median 5 campaign reviews before the alert | USEFUL by the rule; draft PRs; flag stays off; no real-world claim |
| Merge gate | Fails closed | A killed or slow hook must block | claude-config #44, #45 and #46 are MERGED (the hook fails closed; the standing waiver for gates 1 and 3 exists in the repo). BELIEVED not yet live in GG's checkout: it has uncommitted edits to files the merge also changes, so I did not pull it. #48 (gate-4 evidence) is a draft in SHADOW mode with head-SHA pinning: it logs verdicts and enforces nothing; shadow verdicts are to be reported for 2 weeks before enforcement is proposed | PARTLY LIVE |
| U4d injection twin control | Landing rate per attack type with exact McNemar test | All 74 pairs, 3 types | 52 of 74 pairs after day 3; partial, not a finding | PAUSED (resumes when the trailing-24h eval cap has room; Groq TPD is a rolling window, there is no 00:00 UTC reset) |

## Measured (other)

| Claim | Number | Source |
|---|---|---|
| Held-out accuracy, full pipeline vs plain-prompted Llama 3.3 70B | <!-- METRICS:HISTORICAL -->79.6% vs 78.3%<!-- /METRICS:HISTORICAL --> (extraction accuracy is not a moat) | BELIEVED: figures as stated in the S21 brief; no committed artifact in `eval/results/` was found that contains the plain-Llama number, so it is unreproduced here |
| Groq free limits | 1,000 req/day and 8,000 tokens/min per model (20b, 120b, qwen3.8-27b) | VERIFIED response headers 2026-10-10 |
| Groq daily token pool | 200K/model, ROLLING 24h window (not a 00:00 UTC reset) | VERIFIED Groq 429 body 2026-10-12 00:07 UTC: "Limit 200000, Used 199445, Requested 972 ... try again in 3m0s". Eval/benchmark cap: 100K/model/rolling 24h (#488, #489, `eval/rolling_window.py`); every benchmark Groq call goes through the machine-wide `~/.groq_budget` ledger (#510). 2026-10-11: the benchmark key drained the pool (about 300K tokens on 120b, 230K on 20b) and the failover probe then saw a 429. 2026-10-12 header test: primary and secondary keys keep SEPARATE counters; the benchmark key returned HTTP 401 (revoked or rotated), so it could not be compared |
| Failover latency (Groq to Groq, 120b) | 4.75 s for one 259-in/437-out call | one VERIFIED sample |
| Load test (mock LLM, one local uvicorn worker) | about 326 req/s at 0 ms provider latency, no error knee to c=128 | PR #323 (waiting for the standing waiver); DB path and Cloud Run unmeasured |
| Usage | 19 orgs, all GG's or test fixtures (GG confirmed 2026-10-12); 1 with a notification email, 0 with an alert preference enabled, 0 with an extraction in the last 7 days (as of 2026-10-10); 0 active API keys (2026-10-12) | VERIFIED read-only counts 2026-10-10; keys and ownership 2026-10-12 |

## Incident: admin password exposure (2026-10-12)

What happened: the live admin password (secret version 2, created 2026-10-12 07:35 UTC) appeared in an agent
transcript. Separately, `review-iq-admin` had been reachable by anyone (`allUsers` run.invoker) since 2026-08-13, so
the "IAM-gated" statement in the docs was false for about 60 days. Basic auth stayed in force throughout.
Timeline, UTC 2026-10-12 unless stated (VERIFIED from the audit log and Secret Manager, orchestrator record):

| Time | Event |
|---|---|
| 2026-08-13 16:43:54 | `allUsers` bound to `review-iq-admin` (audit log) |
| 07:35 | Secret version 2 created (the value later exposed) |
| 07:48 | `allUsers` removed; the policy is now empty |
| 07:52 | Version 2 disabled |
| 08:14 | Version 3 created by GG running `scripts/rotate_admin_password.py` (#508, draft) in his own terminal; the new value was never seen by Claude |
| 08:15 | Version 1 disabled |
| 14:42 | Versions 1 and 2 destroyed; both services pinned to version 3 by explicit version |
| 14:45 | Six unused API keys revoked (none used since 2026-07-07) |

Closed (VERIFIED): version 3 is enabled and 1 and 2 are destroyed; both services serve a revision pinned to version 3;
the admin service answers 403 unauthenticated and 401 with an identity token but no Basic credential; two literals
found in repo history (a CI throwaway in `pre-cutover-verification.yml` and a 9-character value in
`secret-rotation.md`) do not verify against version 3 (HTTP 401 from the live endpoint); whether either was the
pre-rotation password cannot be proven. 30-day misuse check (request logs reach back only to 2026-09-12): no
successful or guessed admin login and no mutation on `/admin`; only scanner probes on the PUBLIC service, all 404,
from Google ranges.

S24 closure of the two follow-ups (2026-10-17): the three trigger tokens were rotated and moved to Secret Manager
(A4, see the production table), and Secret Manager DATA_READ audit logging was enabled (A5). The admin-password
incident itself is closed; the remaining items below are open for GG.

Open: (1) NOT checkable: 2026-08-13 to 2026-09-12 and any secret read before 2026-10-17 (Secret Manager data-access
audit logging started in S24). (2) DONE in S24: trigger tokens rotated. (3) Doc correction #512, rotation script #508, runbook wording #485: open, gate 4,
human merge. (4) Billing: no export in the project; per-SKU cost must be read in the Console. Cloud Run requests rose
about 13x from 2026-10-05 (BELIEVED: the new uptime checks). (5) Guard: claude-config #49 and #50 (a hook that blocks a
random token printed beside the words password/secret/key/token, including in the assistant's own message) are open;
the Stop entry was added to the user settings with GG's authorization, but the live hook script is the older version
without Stop support, so that registration is inert until #49 and #50 are deployed. (6) Process gaps this session: a
`gh`/Cloud Run listing once printed plain env values (the trigger tokens); conflict markers were pushed to the #502
branch for a few minutes (fixed in `c969e11`, nothing merged).

## Open, and what blocks each

| Item | Blocked on |
|---|---|
| claude-config #48 (shadow mode + SHA pinning) | Owner review of the pin (every gated merge will need `--match-head-commit`); then 2 weeks of shadow verdicts before any enforcement proposal |
| Size-only review-iq PRs | Done by splitting, not waiving: #278, #323, #271, #273, #263, #383, #389 and the campaign stack are merged as sub-400-line pieces (46 PRs merged since 07:00 UTC 2026-10-11, counted with gh). Not mergeable by gate: #429 and #432 (single JSON files over 400 lines, drafts), #318 and #268 (7,168 and 1,120 lines of one JSON file each; fragment splits were withdrawn because they leave invalid partial JSON on main) - these need the standing waiver live in the checkout |
| Judge.me migration (#355) | GG: gate 4, apply with push.py; then #356 to #359 |
| Recency dashboard | #263 is merged as #440-#447. #269 (migration, gate 4) and #275 remain open |
| #262 split into #360 to #369 | #361 is gate 4 (workflows, runbooks) and gates #362 onward; #367 and #368 are regenerated artifacts over the size cap |
| Campaign detector stack | Merged (#372 to #379, #449 to #456); detector flag stays off. Real validation needs are in `docs/reports/campaign-real-validation-needs.md` (#388) |
| Weekly digest Scheduler job and #298 | Deferred by GG |
| Shopify stack #291 to #293 | GG: needs the Shopify app registration |
| Gemini clean-up (ADR 0035) | GG: GitHub secret `GEMINI_API_KEY` and Secret Manager `gemini-api-key` still exist. OpenRouter binding is already removed (see production table) |
| `SUPABASE_DIRECT_URL` (write-capable GitHub secret) | Removal waits on #472 (read-only role, draft, GG's steps) |
| Parked PRs (GG merges; S24 merged #505 to #507, #513, #514, #521, #525 to #527, #529, #530, #532) | #485 (runbook wording), #499 (DB latency report and region plan), #508 (admin rotation script), #512 (admin doc correction), #472 (read-only role), #502 (retire `uptime-alert.yml`; waits on GG's `s23-alert-test` email confirmation), claude-config #49 and #50 (billing-blocked CI; only GG merges), #545 and #546 (private classify image and deploy script, drafts, deploy DEFERRED), #559 (encoder-first, draft, verdict do not enable), #298 (reply prompt v2.2: no eval run, and its tone examples contradict its own rule 7; #537 was a duplicate of it plus cassettes and is closed, rebased branch `fix/s26-reply-placeholders`). #515 was merged by GG. S25 merged #535, #536, #538, and the S25 docs PR; #531 closed as superseded. S26 merged #541, #544, #547 to #551 (the #533 split), #542 (Amendment 13) and this docs PR; #533 and #537 closed. #318 (U4d twin control, parked) gained one commit with progress that had been left uncommitted in a worktree |
| Local branch hygiene (S26, S27, S29) | S29: 254 -> 221 local branches. Every branch tip was first written to ONE private bundle `D:/ml-cache/archive/review-iq-local-branches.bundle` (verified; all 254 tips equal the bundle's heads, list in `review-iq-local-branches.tips.txt`), then 33 branches whose whole net diff reverse-applies to current main (work already merged) were deleted (tips in `D:/ml-cache/archive/s29_deleted_branch_tips.txt`). The other 190 with unmerged work were kept, unjudged. The dropped food-delivery set is NOT pushed anywhere (see GG list). Earlier: (S27: 249 local branches after deleting the merged `feat/s27-classify-private`; tips recorded in `D:/ml-cache/archive/s27_deleted_branch_tips.txt`). S26: Local branches 502 -> 248: deleted 259 + 7 that were fully merged (154 by ancestry, 105 + 7 squash-merged with the branch tip equal to the merged PR's head commit, checked against `gh pr list --state merged`). Kept: 3 `archive/s25-*`, 26 with an open PR, 3 checked out, and 216 holding unmerged work (not judged). The record of the first 259 tips was overwritten by a second run of the same script (my mistake); they are all merged, so each is recoverable from its PR head on GitHub. The stray `review-iq-wt-c2-before_held_out.json` (a 2026-09-12 held-out eval output, outside any repo) was MOVED, not deleted, to `D:/ml-cache/archive/` |
| Docker build cache (S28) | Pruned with `docker builder prune --filter until=168h` (only cache unused for a week): build cache 28.85 GB -> 23.62 GB, 5.23 GB reclaimed (VERIFIED, `docker system df`); 13.35 GB of the rest is still reported reclaimable but was used within a week, so it was left for the other sessions | VERIFIED |
| Artifact Registry (S27) | CLEANED. Before: unique layer bytes 4,216.7 MB (reconstructed from the registry manifests; equals the registry's own 3,742.6 + 474.3), 74 + 3 images, billed above the 0.5 GB free tier: about 37 cents a month (BELIEVED price, $0.10 per GB-month). 69 images in `cloud-run-source-deploy` deleted: each referenced by no serving revision or job and not among the 3 newest per image (re-checked against a fresh inventory right before deleting; the list is `D:/ml-cache/s27/ar_deleted_s27.jsonl`, local only). Kept there: 5 images, 311.2 MB. `gcf-artifacts` (474.3 MB, the gen1 billing-kill-switch function builds) left untouched on purpose. After: 785.6 MB, about 3 cents a month. `review-iq` stayed healthy (`/health` 200, revision 00092). The registry's own size field still shows the old figure (it lags). Policy: #555 merged `ops/artifact-registry-cleanup.json` (keep tags `keep-*`, keep the 3 newest per image, delete older than 30 days) and it was applied to `cloud-run-source-deploy` in DRY-RUN; the failover-probe job image carries the tag `keep-failover-probe`. TO DO on or after 2026-10-25 (one week of dry-run; NOT yet due in S28 or S29, 2026-10-20; S29 added the 481.5 MB classify image, repository now 914.9 MB): check the dry-run decisions for a wrongly selected digest, then switch to enforce (`--no-dry-run`). I could not find the dry-run entries in Admin Activity audit logs (searched cleanup-policy methods, last day, nothing), so where they are logged must be confirmed first. A serving revision rolled back to an image older than the 3 newest needs a `keep-` tag before enforcement | VERIFIED (gcloud, manifests); enforcement NOT done |
| Moat comparison, 120b arm | A valid Groq benchmark key in an org separate from the failover pool, or another provider |
| `/v2/classify` deployment | DEPLOYED privately in S29 (see Served model). Open: merge #571 (gate 4, deploy script and runbook); the int8 numerics decision; the 10 s client timeout vs a 15.2 s cold start. Rollback: `gcloud run services delete review-iq-classify`. Nothing calls it |
| Encoder-first prerequisites (S29, all flag OFF) | Migration `classified_reviews` #576 (gate 4, NOT applied; rehearsed on a restored backup: applied as `review_iq_migrator`, 4 postconditions PASS, 4 undo cases PASS to FAIL, no table lost rows; workflow run `39331316224` on the throwaway #575, closed). Persist side #578 and on-open path #579 (stacked on #578) are PARKED for GG: both pass the gate's path rules, but #578 changes the retention purge and `POST /v2/purge` and the ingest worker, which I treat as gate 4 (data deletion) by judgment. The rehearsal workflow itself is still the draft #396: merging it makes every migration PR rehearse automatically. The router also needs the numerics decision and a product decision |
| Cost alert and paid Groq (S29) | ADR 0041 and runbook #574; cost alert code #573 MERGED (flag OFF, needs `ORG_PLANS_JSON` at first sale because the app holds no subscription data). ADR #574 is gate 4 by the gate's path rule (its file name says `payment`), so GG merges it. Nothing else to do until the first sale |
| Error analysis of the router misses (S29) | #570 MERGED (analysis report, descriptive); the pre-registered Amendment 16 is a proposal in the encoder-first bullet, not started |
| DB region (Sydney pooler, Cloud Run in Mumbai) | GG decides among options A to D in #499; Mumbai move is a plan only, about 20 to 30 min write freeze (BELIEVED), the backup lacks `auth.users` |
| Engine deployment | Waits for the review-intent model |
| Tailwind 4 (#610) | GG's UI sign-off. No deadline any more: the braces advisory was withdrawn on 2026-10-23 (S36; #676 removes the entry) |

## GG must do

S36, in unblock order:

1. Nothing blocking: #678, #675, #676 and #677 are merged (S36, by gate).
2. Decide the next phase: `docs/plans/s37-next-steps.md` (recommendation: one named brand, end to end; Judge.me store as its ingestion step).
3. #610 Tailwind 4: visual sign-off on the refreshed screenshots, whenever convenient (no deadline).
4. Check the Console cost view for 11-02 to now (not verifiable from here).
5. Dependabot majors: #664 (python-dateutil 4.0.0), #660 (jsdom 31, dev). The S35 dateutil plan was for 3.0; re-check it for 4.0.

S35, in unblock order (details: `docs/HANDOFF_S35.md`, section 6):

1. Router, only when a paying customer exists: #396 → #576 (apply the migration) → #578 → #579 → #634; re-run the live routing check
   (`scripts/classify_live_parity.py`) right before enabling. Served R1+ (step 2) is done (#655).
2. Reconcile the live `~/.claude` checkout (another session's uncommitted warn-only trailer hook vs merged #82), then pull.
3. Disk: decide on the other projects' items (handoff section 8).
4. #654 (dateutil 3.0) when wanted, per its plan. Older parked items, unchanged (list below). The 120b secondary needs nothing
   from you. (#82 merged and #318/#275/#267 closed on 2026-11-03.)

S34, in unblock order (details: `docs/HANDOFF_S34.md`, section 8):

1. Router: read the enable plan (#649, draft). Enabling is your decision. My recommendation is to wait for a paying customer. If you go
   ahead, step 2 (served R1+) gets written first, then the gate-4 chain #396 → #576 (apply the migration) → #578 → #579 → #634.
2. The A18 120b secondary needs nothing from you. It runs once triage-iq's recorder releases the shared 120b pool; the commands are in the
   handoff. Deadline 2026-11-15.
3. claude-config #77, plus a fix to `hook_strip_trailer.py` so it only amends a commit made in the same call.
4. Older items, unchanged: #502, #586, #588, #610, and the gate-4 PRs #485, #508, #512, #499 and #472.

S29 (kept for reference), in unblock order:

1. **Dropped food-delivery data is still reachable on GitHub.** Its ids and labels were in the closed PRs #486 and #487 since 2026-10-12 (GitHub keeps
   `refs/pull/N/head` for a closed PR even after the branch is deleted, so deleting the S29 archive branches did not remove them). Only GitHub Support can
   purge that (contact support, ask to remove the cached views and pull refs of #486 and #487). Nothing of it is on main; a bundle is kept privately.
2. Merge the gate-4 PRs: #571 (deploy script and runbook; the classify service is already live), #574 (ADR 0041 and the first-sale runbook). When you want to move toward
   encoder-first: #396 (rehearsal workflow), #576 (migration; rehearsed), then #578 and #579 (persist side and on-open path, both flag OFF).
3. Decide the int8 numerics reference (see Served model) before the router can be enabled; the router stays OFF.
4. At the first sale follow `ops/runbooks/groq-paid-tier.md` (Groq console steps, spend limit, read and record the real rate limits).
5. On or after 2026-10-25: #555 enforcement check (pending).

Regenerated each session (S23 list, from the orchestrator record):

In unblock order (S24; trigger-token rotation and Secret Manager audit logs are done and no longer on this list):

1. Confirm the `s23-alert-test` email arrived; then #502 retires `uptime-alert.yml`.
2. Merge the gate-4 PRs: #485, #508, #512, #499, then claude-config #49 and #50.
3. #472 read-only role steps, then remove `SUPABASE_DIRECT_URL` from GitHub secrets.
4. Provide a valid Groq benchmark key in an org separate from the failover pool (or choose another provider) to run the 120b arm.
5. Decide the DB region move (#499); confirm in the Groq console which org each key is in.
6. Reply prompt: #298 needs its two tone examples fixed and a reply eval run (shared Groq quota) before it can merge. `/v2/classify` deploy is DEFERRED (nothing to decide now).
7. Decide on a persisted shared demo/prod token ledger (needs an RLS policy change, gate 4).
8. Check the Console cost view (no billing export exists) and the new audit-log volume after a month.
9. PID 15252 (a `python -` spinner, not Claude's) was no longer running when checked in S24; nothing to do unless it returns.
