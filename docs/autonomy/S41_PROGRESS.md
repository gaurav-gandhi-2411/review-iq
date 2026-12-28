# S41 progress

Standing rules: `docs/specs/s31-autonomous-run.md` sections 1, 2, 3, 4, 5 and 9. Router OFF, reply drafting OFF, nothing sent externally, no paid compute.

| Step | State | Evidence |
|---|---|---|
| 1 Leakage ledger | done | #734, #737, #738 |
| 2 Precision beside recall | done | #735 |
| Corrected scores, validation copies | done | #739, #741, #742 |
| 3 Amendment 19 | **primary PASS, strict FAIL** | #736, #740, #746, #747; `docs/reports/amendment19-results.md` |
| 4a Star-baseline rules | registered | #748, `docs/specs/s41-baseline-comparison.md` |
| 4b Our model on 66,357 reviews | running since 2026-12-28 07:16 UTC | Kaggle CPU `review-intent-star19-score`, about 4.5 h |
| 4c gpt-oss-20b on reviews we flag | waits for GPU quota | after 2027-01-02 00:00 UTC (2.68 h left before that) |
| 4d Alerts, candidate months, panel labels, result, verifier | not started | needs 4b and 4c |
| 4e Demo (draft PR, preview only) and real-brand gap list | only if 4d is "supported" | |

## To resume
- Private files: `D:/ml-cache/s41/` (`ds_star19/items.jsonl` = the 66,357 texts). Kaggle quota: `kaggle quota` exists from CLI 2.2.6.
- Judge panel speed on free T4 x2: 3,600 reviews take 7.0 to 8.1 hours. Jobs queued 0.7 to 2.3 hours on 2026-12-27.
- The text of these 66,357 reviews must be registered in the leakage ledger before any later training or draw uses the food corpus.
