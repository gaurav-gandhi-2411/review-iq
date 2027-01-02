# S41 progress

Standing rules: `docs/specs/s31-autonomous-run.md` sections 1, 2, 3, 4, 5 and 9. Router OFF, reply drafting OFF, nothing sent externally, no paid compute.

| Step | State | Evidence |
|---|---|---|
| 1 Leakage ledger | done | #734, #737, #738 |
| 2 Precision beside recall | done | #735 |
| Corrected scores, validation copies | done | #739, #741, #742 |
| 3 Amendment 19 | **primary PASS, strict FAIL** | #736, #740, #746, #747; `docs/reports/amendment19-results.md` |
| 4a Star-baseline rules | registered | #748, `docs/specs/s41-baseline-comparison.md` |
| 4b Our model on 66,357 reviews | done 2026-12-28, complete and in order | `reports/intent/star_baseline/run2_flags.json`; 10,590 flagged at p >= 0.5 |
| 4c gpt-oss-20b on the 10,590 flagged reviews | started 2027-01-02 on free Kaggle GPU (quota reset, 30 h) | kernel `review-intent-star19-llm-run`, private dataset `review-intent-star19-llm`; same script as Amendment 19. Output goes to `D:/ml-cache/s41/llm20_star19_out` |
| 4d Alerts, candidate months, panel labels, result, verifier | code ready, nothing computed | `engine/intent/star_compare.py`: `draw` (once), then panel on `star19_panel.jsonl`, `votes`, `score` (once) |
| 4e Demo (draft PR, preview only) | only if 4d is "supported" | wording rule: `CLAUDE.md` and the baseline spec |
| Real-brand gap list, wording rule | done | #750, `docs/plans/s41-real-brand-gaps.md` |
| Shared-error check | done, report only | #751, `docs/reports/s41-shared-errors.md` |

## To resume
- Private files: `D:/ml-cache/s41/` (`ds_star19/items.jsonl` = the 66,357 texts). Kaggle quota: `kaggle quota` exists from CLI 2.2.6.
- Judge panel speed on free T4 x2: 3,600 reviews take 7.0 to 8.1 hours. Jobs queued 0.7 to 2.3 hours on 2026-12-27.
- The text of these 66,357 reviews must be registered in the leakage ledger before any later training or draw uses the food corpus.
