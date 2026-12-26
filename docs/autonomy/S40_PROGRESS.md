# S40 progress (2026-12-26 UTC)

Standing rules: `docs/specs/s31-autonomous-run.md` sections 1-5 and 9. All VERIFIED in this session unless marked BELIEVED.

## Queue

| ID | Task | Status | Evidence |
|---|---|---|---|
| 1a | Research sprint state | done | Queued 2026-12-19; the S38 session ended 2026-12-20 02:46Z before starting it. No file, branch or notes existed |
| 1b | Production since 12-20 | done | Table below |
| 1c | Repo | done | No merges between #723 (12-19 22:12Z) and this session; #717 closed 12-20 10:47Z; open alert issues: only the permanent canary #190 |
| 1d | GG items | done | #691, #708, #685 open; both secrets absent; no Firebase Hosting log stream |
| 1e | Disk | done | See Disk |
| 2a | Live CSV date check | BLOCKED | needs #708 and `probe-api-key` |
| 2b | Judge.me ingestion checks | BLOCKED | needs #685 and `judgeme-test-token` |
| 2c | Edge log volume and failures | BLOCKED | needs Firebase Hosting logging linked |
| 2d | Fix what is broken | done | #729 (backup image fallback), #727 merged |
| 2e | Research sprint | done | `docs/research/s39-feature-opportunities.md` |
| 3 | Product proposal | done | `docs/plans/s40-product-proposal.md`; nothing built |

## Production, 2026-12-20 to 12-26

| Check | Result |
|---|---|
| `/health`, `/version`, `/version.json` | 200. API at `cda5bef5` and web at `f2e22fa9` before this session, both current for their paths (freshness check green daily) |
| Cloud Run | `review-iq-00118-cvb` since 12-19; `00119-tdl` after #727. Admin `00099-fkd`, classify `00002-zh5` unchanged |
| `llm.rate_limited`, `llm.failover`, `db_timeout`, ERROR, 5xx | 0 each. Control query on the scheduler: 14 of 14 expected rows |
| Incidents | 0 open. Drill incidents closed 12-22 15:10Z (db-backup) and 20:59Z (deploy-freshness), two days later than S38 predicted. One edge uptime alert, 12-20 13:19-13:32Z, closed itself |
| Failover probe, staleness check | Succeeded all 7 nights |
| Backups | 12-20 to 12-23 and 12-25 green; **12-24 failed** (run 51677575917), issue #728 opened and closed itself |
| Restore test | Green 12-21 |
| Scheduled workflows | 2 non-success runs since 12-20: the 12-24 backup, and CI on #726 |

## Decisions

- **#727 merged** (Tier A, all gates pass, pinned to its head). It deployed the API; `/health` 200 after.
- **#725 not merged:** gate 3b cannot classify its title. **#726 not merged:** major version, web build and npm audit fail.
- **#729:** `mirror.gcr.io` chosen as second registry because it needs no login and is Google's cache of the same official image.
  Both workflows were run for real on the branch before merging (backup 51942122938, restore test 51942134970). **ECR refused both, and both went green through the second registry**, so without this the next backup was at risk.
- **No scripted collection from Shopify.** Its terms forbid automated access. About 20 single page checks with curl were made before the terms were
  read; after that, 13 fixed pages were read once each through the page-reading tool, which robots.txt allows.

- **Independent check of the proposal:** a verifier reproduced the committed numbers and rejected the first draft for overstatement (test-set shares
  used as real-world rates, the free plan ignored, loose-setting recall credited to the list, one wrong reason). All were corrected.

## Deviations

- The research read first pages only (n = 118, one rater). G2 and Reddit were not opened, for the same reason.

## Findings worth keeping

- ECR Public refused again on 12-26, so this recurs. `services:` images cannot fall back; the last 9 bypassrls and schema-drift runs show no refusal, but the required `bypassrls-check` is exposed.
- The public `smoketest` URL is back on the API's previous revision: a deploy re-adds it. S38 had removed it.
- Amazon Fine Food Reviews has real dates and product ids, so the defect detector can be tested on real history, not only synthetic spikes.
- The primary checkout is 36+ commits behind main and holds 5 untracked files that are not this session's (`ERROR`, `WARNING`, 3 eval files). Left alone.

## PARKED for GG

1. **Decide on the proposal** (`docs/plans/s40-product-proposal.md`): demo only (recommended), demo plus pilot, or stop.
2. **#708**, then run its one command. It creates `probe-api-key`; the live CSV check can then run.
3. **#685**, plus the Judge.me test store and `judgeme-test-token`.
4. **Firebase console:** Project settings, Integrations, Cloud Logging, link Hosting.
5. **#691** (jest-dom 8, tests green) and #725 (icon library minor).

## Resources

No paid spend. Groq eval tokens 0. Kaggle 0 h. GitHub Actions: 2 dispatched runs.

## Disk

C: 234 GB free at start. One extra worktree, `review-iq-wt-work`, the reusable one. Session scratch is deleted at the end.
