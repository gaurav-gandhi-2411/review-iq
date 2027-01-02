# Handoff: Session 42 (2027-01-02 UTC, autonomous, two sittings)

Record: `docs/autonomy/S42_PROGRESS.md`. VERIFIED = observed this session; BELIEVED = inferred.

## Outcome in one line

**The star-baseline comparison has no result yet.** The panel kernel stopped at its 8-hour budget with 2,800 to 3,200 of 3,610 reviews labelled per judge, the brief allows two kernels
and both are used, so nothing was scored. The top-up (about 2.3 GPU-hours) is staged and checked, but not pushed. **No demo was built and no PASS or FAIL is claimed.**

## What was done

| Item | Result | Evidence |
|---|---|---|
| Reconstruction | The 2 January step fired: gpt-oss-20b answered all 10,590 flagged reviews, 0 empty, 0 unparseable | kernel `review-intent-star19-llm-run` output; S42 progress, section 0 |
| Alerts and candidate months | Committed before the panel kernel was submitted (#758; commit 05:43:34, submit 05:43:57 UTC) | `reports/intent/star_baseline/candidates.json` |
| Decision rule | #749's spec rule used unchanged; the brief's default rule not applied | `docs/specs/s41-baseline-comparison.md` |
| Pre-score checks | Leakage 0 of 66,357 against 39,340 ledger keys and 30,483 sealed hashes; licence `CC0-1.0` verbatim; event rule fixed in spec and code | S42 progress, row 3a |
| Strict score and intervals | #761, report only, merged before any label | main `aba256b0` |
| Retry on empty answers | #762, opt-in `--empty-retries K`, new seed per re-ask; default byte-identical; nothing re-run | main `2c2f1aee`, 24 tests pass |
| Model-check misread | #759: a refused key read no longer reads as a retired model | main `19a9dd39` |
| Panel kernel | COMPLETE but **partial**: `budget_hit: true`, 29,044 s; qwen3 3,200, llama3.1 3,000, mistral 3,000, gemma2 2,800 of 3,610. Pin recorded and correct | `D:/ml-cache/s41/panel_star19_out/out/status.json`, `panel_pin` |
| Votes, score, verifier | **Not run**: `votes` requires every judge on all 3,610, and a subset would change the registered rule | |
| Dependabot | #744 merged; #745 held (uv.lock triggers a Cloud Run deploy that cannot succeed while billing is off); #743 parked (gate 4, deploy config); #726, #691 majors held | merge gate output |
| Parked PRs | 32 open, 0 conflicted (22 behind, 8 clean, 2 waiting on checks) | `gh pr view --json mergeable,mergeStateStatus`, 10:50 UTC |
| Guards still fail when broken | cassette replay miss: 2 of 25 fail; ledger `check()` empty: 1 of 9; `sealed_hashes()` empty: 5 of 9; files restored | S42 progress, row 5c |

GPU-hours this week (quota resets 2027-01-09 00:00 UTC, 30 h BELIEVED): llm-run 4.78 + panel 8.07 = **12.85 h**.

## Production: still down (incident I1, Tier C, not touched)

`api.samidhareviews.xyz/health` and `/version` return 503 (VERIFIED 10:40 UTC). The four prod projects are still linked to billing account `01285B-91E4CB-70AD7E`, which is closed
(VERIFIED). Account `012406-9630DD-634BEC` is open; a concurrent session's draft #760 works on billing. The web app is up (`version.json` 200). Backups to Supabase ran every night from 12-28 to 01-01 (VERIFIED in the first sitting).

## The top-up, ready to run (third kernel; needs a brief that allows it)

Remaining: 1,420 items on GPU0 (llama3.1 + gemma2) and 1,020 on GPU1 (qwen3 + mistral). From this run's rates that is about 2.0 h and 1.3 h plus setup; budget 4 h. Fits the quota this week.

Checked in S42 (VERIFIED): the private prior dataset `gauravgandhi2411/review-intent-star19-panel-out` lists the four judge files flat at its root, the layout the kernel's name-based discovery reads
(#609). It fails closed if it finds none. A dry-run build differs from the first session's kernel only in `EXPECT_PRIOR` and the budget. Nothing the judges run changed between `19a9dd39` and `2c2f1aee`.

```powershell
$d = "$env:TEMP\claude\review-iq\<date>\job_panel2"
.venv\Scripts\python.exe -m engine.kaggle.push_scale --stage P --items star19_panel.jsonl --dataset gauravgandhi2411/review-intent-star19-judge-items `
  --prior gauravgandhi2411/review-intent-star19-panel-out --branch main --slug review-intent-star19-panel-2 --budget-hours 4 --dry-run-dir $d
```

Then add the two fields the first session pinned to `$d\kernel-metadata.json`, and push:

```json
"docker_image": "gcr.io/kaggle-private-byod/python@sha256:fc720c15545eb096a510e1f085b17fc118387a007599424d953a4f327b71cacf",
"machine_shape": "NvidiaTeslaT4"
```

```powershell
kaggle kernels push -p $d
```

After it completes (its output is cumulative: prior lines are copied in first):

```powershell
kaggle kernels output gauravgandhi2411/review-intent-star19-panel-2 -p D:/ml-cache/s41/panel_star19_out2
.venv\Scripts\python.exe -m engine.labelling.panel_pin D:/ml-cache/s41/panel_star19_out/out/status.json D:/ml-cache/s41/panel_star19_out2/out/status.json
.venv\Scripts\python.exe -m engine.intent.star_compare votes --judges D:/ml-cache/s41/panel_star19_out2/out/judges --out reports/intent/star_baseline/votes.json
.venv\Scripts\python.exe -m engine.intent.star_compare score --out reports/intent/star_baseline/result.json
```

Check `prior_files` in the new `status.json` first: it must show 3,200 / 3,000 / 3,000 / 2,800. Then an independent verifier recomputes every number, and step 4 of the S42 brief follows.

## GG decisions needed

1. **Allow a third kernel for the panel top-up** (about 2.3 free GPU-hours, fits this week). Without it the comparison has no result.
2. **Billing (I1):** reopen `01285B-91E4CB-70AD7E` or link the four prod projects to an open account. Then merge #745.
3. **#743** (google-github-actions/auth 3.1.0, deploy config): merge or not.
