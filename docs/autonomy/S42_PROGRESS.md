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
| 1 Health | in progress | |
| 2 Decision rule | fixed by #749 spec, unchanged | `docs/specs/s41-baseline-comparison.md` |
| 3 Panel -> votes -> score -> verifier | waiting on kernel | |
| 4 Branch | waiting on 3 | |
| 5 While kernels run | pending | |
| 6 Close-out | pending | |

## Resource ledger (Kaggle GPU, week from 2027-01-02 00:00 UTC, 30 h BELIEVED)

| Kernel | Hours | State |
|---|---|---|
| review-intent-star19-llm-run | 4.78 (wall, T4 x2) | COMPLETE |
| review-intent-star19-panel | <= 8.3 expected | QUEUED |

## Decisions
## Deviations
## PARKED
## Incidents

## To resume
- Check `kaggle kernels status gauravgandhi2411/review-intent-star19-panel`. COMPLETE -> `kaggle kernels output ... -p D:/ml-cache/s41/panel_star19_out`, check the pin with
  `engine/labelling/panel_pin.py`, then `engine/intent/star_compare.py votes` and `score` (once). Never re-launch it while it is queued or running.
