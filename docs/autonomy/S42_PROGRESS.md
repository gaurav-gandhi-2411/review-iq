# S42 progress

Standing rules: `docs/specs/s31-autonomous-run.md` sections 1, 2, 3, 4, 5 and 9; `CLAUDE.md` (no cd into subdirectories; wording rule; never commit and switch branch
in one call). Router OFF, reply drafting OFF, nothing sent externally, no paid compute, no human labelling. **If this session closes, a new one resumes from "To resume".**

## 0. Reconstruction (2027-01-02 06:50 UTC)

- main = `2cd4b2b0` (#758). Local main was 60 commits behind origin and was fast-forwarded before any file was read.
- **The 2 January step fired** (S41, same day): kernel `review-intent-star19-llm-run` ran gpt-oss-20b on all 10,590 flagged reviews, COMPLETE. VERIFIED: 5,295 + 5,295 rows,
  0 unparseable, 0 empty answers, every answer finished with `stop`; Ollama v0.40.6 sha256 `c164ab8b...c5e0` recorded; wall time 17,207 s = 4.78 h. `"complete": false` in its
  result is an artefact of the runner's `limit` mode (`engine/intent/llm_moat_local.py:255` always returns False there), not missing rows.
- **Retry on empty answers was NOT implemented** in that run (the runner records an empty answer as wrong). It changes nothing here: 0 of 10,590 answers were empty. Not re-run (rule: never re-score).
- **Alerts and candidate months are computed and committed** (#758): 98 alert months, 90 drawn months (the registered 60 from alert months + 30 quiet), 3,610 reviews for the panel.
  Branch commit `72a590c1` at 05:43:34 UTC, **before** the panel kernel was submitted (05:43:57 UTC).
- **Panel kernel `review-intent-star19-panel`: QUEUED** at 06:47 UTC. Stage P = llama3.1:8b + gemma2:9b on GPU0, qwen3:8b + mistral:7b on GPU1, every judge on all 3,610
  items; no gpt-oss-family judge; Ollama pinned by sha256; 8.0 h chunk budget. Estimate from measured speeds: GPU0 7.7 h, GPU1 6.7 h (risk: GPU0 may stop at the budget).
- **Decision rule:** the #749 spec (`docs/specs/s41-baseline-comparison.md`) already fixes one ("Supported" only if a, b and c hold). Used unchanged; the brief's default rule is not applied.
- Two kernels at most this week: both already used (llm-run, panel). **No further kernel will be launched in S42.**

## Queue

| Step | State | Evidence |
|---|---|---|
| 0 Reconstruct | done | above |
| 1 Health | done: **API DOWN (I1)**, rest healthy | table below |
| 1b Fix: model check misread | merged #759 (`19a9dd39`), main CI green | 3 tests; the old line fails the new rule |
| 2 Decision rule | fixed by #749 spec, unchanged | `docs/specs/s41-baseline-comparison.md` |
| 3 Panel -> votes -> score -> verifier | kernel RUNNING since ~07:14 UTC | expected out ~15:30 UTC |
| 3a Pre-score checks | done | Judge output format: `text.needs_action` is the string "yes" (fresh19 files), file names `<judge>.jsonl` match `votes`. Leakage (independent script, shared normaliser): 0 of 66,357 star19 texts match any of 39,340 ledger keys or 30,483 sealed hashes; 0 sealed hashes lack a key (fresh15 to fresh19 all covered); panel texts = star19 texts for all 3,610. Note: `clean()` is not idempotent for 1 text (`star19-169284`, not in the panel, manifest sha matches the stored text). Licence verbatim `CC0-1.0` (spec); event rule fixed in spec and code |
| 3b Strict + intervals, report only | PR #761, before any label | 4-of-4 strict score and bootstrap intervals (2,000, seed 65); decision unchanged |
| 3c Retry on empty answers (D-1 follow-up) | merged #762 (`2c2f1aee`), all gates eligible | `--empty-retries K`, opt-in, seed 43, 44, ...; default 0 is byte-identical. Not wired into the kernel (new placeholder belongs to the next registered run). Nothing re-run |
| 3d Panel output | **INCOMPLETE: stopped at its 8 h chunk budget** (15:43 UTC) | `status.json`: `budget_hit: true`, 29,044 s; done of 3,610: qwen3 3,200, llama3.1 3,000, mistral 3,000, gemma2 2,800. `panel_pin`: recorded and correct. Structure: ids unique, all inside the drawn 3,610 (no label counted) |
| 3e Votes, score, verifier | **NOT RUN** | `votes` refuses unless every judge labelled all 3,610; scoring a subset would change the registered rule. Nothing scored |
| 3f Top-up | **STAGED, NOT PUSHED** (third kernel; brief allows two) | prior dataset `gauravgandhi2411/review-intent-star19-panel-out` created, private, 4 files flat at root (VERIFIED `kaggle datasets files`); dry-run kernel differs from the first session's only in `EXPECT_PRIOR` and budget (VERIFIED `diff --strip-trailing-cr`); judge code path unchanged `19a9dd39..2c2f1aee` (VERIFIED `git diff --stat`). Commands in `docs/HANDOFF_S42.md` |
| 4 Branch | **not reached**: no result, so neither demo nor FAIL write-up | |
| 5a Dependabot | #744 merged (web, Vercel). #745 HELD (see Decisions). #743 PARKED (gate 4). #726, #691 unchanged | merge gate output |
| 5b Parked PRs clean | done: 0 conflicted. #288 and #472 had conflicts, resolved by merging main (`0a9d49a3`, `0679f6f7`). 21 others are BEHIND (no conflict), not updated, to avoid 21 CI runs | `gh pr view --json mergeable` per PR |
| 5c Guards still fail when broken | done | M1 cassette replay miss falls through: 2 of 25 fail. M2 ledger `check()` returns []: 1 of 9 fail. M3 `sealed_hashes()` returns set(): 5 of 9 fail. Files restored, tree clean |
| 6 Close-out | pending | |

## Resource ledger (Kaggle GPU, week from 2027-01-02 00:00 UTC, 30 h BELIEVED)

| Kernel | Hours | State |
|---|---|---|
| review-intent-star19-llm-run | 4.78 (wall, T4 x2) | COMPLETE |
| review-intent-star19-panel | 8.07 (29,044 s, T4 x2) | COMPLETE, budget hit, partial |
| **Used** | **12.85 of 30** | top-up estimate ~2.3 h (GPU0 1,420 items at 5.0 s/item = 2.0 h; GPU1 1,020 at 4.7 s = 1.3 h; plus setup) fits |

## Health, 2026-12-28 to 2027-01-02 07:00 UTC

| Check | Result |
|---|---|
| `/health`, `/version` | **503** (I1) |
| `/version.json` (web) | 200, `2cd4b2b0` = main at the time |
| Prod logs since 12-28 (until shutdown) | 0 `llm.rate_limited`, 0 `llm.failover`, 0 `db_timeout`, 0 severity>=ERROR, 0 status>=500; control query returned 1,000+ entries. After 12-31 09:47 there are no logs at all: the 503s are served by Google's front end, not the app, so "0 5xx" after that says nothing |
| Cloud Monitoring incidents, failover probe, staleness check, Scheduler | **Unreadable**: the APIs refuse while billing is off |
| DB Backup (GitHub Actions to Supabase) | success every night 12-28 to 01-01 |
| DB Restore Test | 1 run since 12-28, success |
| Main CI | green at `2cd4b2b0`, then at `19a9dd39` (#759) |
| Open alert issues | #752 to #756 (one cause, I1) plus canary #190 |

## Decisions
- D1 (Tier A): #745 (uv.lock: fastapi, python-multipart, anthropic, resend, kaggle, playwright; no classify-stack pin) is **held, not merged**: `uv.lock` triggers the Cloud Run deploy,
  which cannot succeed while billing is off, and a failed deploy would leave prod behind main when billing returns. Merge it after billing is back.
- D2: #743 (google-github-actions/auth 3.0.0 -> 3.1.0) touches `deploy-cloud-run.yml`: gate 4, parked for GG.
- D3: The brief's default decision rule (matched false-alert budget) is not used: the #749 spec already fixes one, and the brief says to use it unchanged.

## Deviations
- D-1: The gpt-oss-20b run (S41) had no retry on empty answers, which the S42 brief asked for. 0 of 10,590 answers were empty, so a retry would have changed nothing. Not re-run.

## PARKED
- **I1 update, 07:35 UTC: a concurrent session is working on billing.** Draft #760 (opened 07:05 UTC, "one budget alert detaches billing from all four prod projects") names a
  *new* billing account; `gcloud billing accounts list` now shows `012406-9630DD-634BEC` OPEN (VERIFIED). The four projects are still linked to the closed `01285B...`, and
  `/health` is still 503. The primary checkout is on `fix/killswitch-account-wide`: this session stays in `review-iq-wt-work`, does not touch billing or #760.
  BELIEVED: the 12-31 shutdown was either the account closing or the old kill-switch; not determinable from here.
- **P1 (I1): reopen billing.** GG: (1) open the Cloud Billing console for account `01285B-91E4CB-70AD7E` as gaurav.gandhi1129@, see why it closed (payment, trial end, or closed by hand);
  (2) reopen it or link the four projects to an open account; (3) `curl https://api.samidhareviews.xyz/health` should give 200 within minutes, and Scheduler jobs `ingest-tick` and `digest-daily` should resume.
  Then merge #745 (D1). No data was lost: the database is Supabase, backed up nightly.
- P2: #743, gate 4 (deploy config).
## Incidents

### I1 — Production API down since 2026-12-31 09:47:21 UTC: billing account closed (Tier C, PARKED for GG)
- `api.samidhareviews.xyz/health`, `/version` and the direct `review-iq-vd6nfefddq-el.a.run.app/health`: **503** (VERIFIED 2027-01-02 ~06:50 UTC, twice, 35 s apart).
- Last Cloud Run log line: `2026-12-31T09:47:21Z INFO Billing disabled. Shutting down instance.` Nothing after it (VERIFIED).
- `gcloud billing accounts describe 01285B-91E4CB-70AD7E`: **`open: false`** (VERIFIED). The project is still linked to it (`billingEnabled: true` on the project record).
  Cloud Scheduler, Cloud Monitoring and Secret Manager all refuse: "This API method requires billing to be enabled" (VERIFIED).
- Same account carries `triageiq-prod-260812`, `stylemaitri-prod-260813`, `dealhunter-prod-260812` (VERIFIED by `gcloud billing projects list`); those products are BELIEVED down too (not probed).
- Why the account closed: **unknown** (no billing audit entry readable). Not a code or deploy problem: revision `review-iq-00119-tdl` (2026-12-26) served 200s up to 09:47:11 UTC.
- Alerts worked: #752, #753 (09:53-09:55 UTC), #754 "prod /health is DOWN" (10:03 UTC), #755, #756. All five have this one cause.
- **#756 was misdiagnosed by its own check:** the Secret Manager refusal left the Groq key empty, the model list call failed, and the issue says "model no longer available". Fixed in a PR (S42 below).
- Rollback would not help (Tier B rollback is for a bad deploy). Nothing in this spec can reopen billing. **Web app is up** (Vercel, `version.json` = `2cd4b2b0`) but every API call fails.

## Session 2 (resumed 2027-01-02 10:29 UTC)

- Panel kernel RUNNING at 10:29 UTC (VERIFIED, `kaggle kernels status`). Not touched.
- Health recheck 10:40 UTC: `/health` and `/version` still 503; web `version.json` 200 at `32f66ebf` (#744; #761 and #762 are engine-only, the Vercel ignore step skips them).
  Prod still linked to closed `01285B...` (VERIFIED, `gcloud billing projects describe`). I1 unchanged, still PARKED for GG; billing not touched.
- Parked PRs: 32 open, **0 conflicted** (22 BEHIND, 8 CLEAN, 2 BLOCKED on pending checks), VERIFIED per PR with `gh pr view --json mergeable,mergeStateStatus`.
- No new Dependabot PRs since session 1.
- Disk 10:45 UTC: C: 219.7 GB free (start of session 2: 201.3 GB), D: 1,198.6 GB free; `D:/ml-cache/s41` 1.35 GB; scratch `%TEMP%/claude/review-iq/20270102` 0.41 GB (kernel push dirs, kept
  until close-out). Three empty scratch folders from 2026-10/11 deleted (0 files each, checked first). Worktrees: primary + `review-iq-wt-work` only.
- Waiting: one-time checks at 13:07 and 15:43 UTC (session-only). No background waiter.

## To resume
- **S42 is closed.** The panel finished partial (budget hit); the first session's output is in `D:/ml-cache/s41/panel_star19_out` and in the private prior dataset. Never re-launch
  `review-intent-star19-panel`. `result.json` and `votes.json` do not exist. Next: the top-up in `docs/HANDOFF_S42.md` (needs a brief that allows a third kernel), then merge, pin check
  over both sessions, `votes`, `score` once, independent verifier, step 4.
