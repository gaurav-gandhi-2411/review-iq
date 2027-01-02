# review-iq: project rules for Claude Code sessions

Global defaults live in `~/.claude/CLAUDE.md`; this file adds only what is specific to this repo.

- **Never `cd` into a subdirectory in a shell tool call.** Use `npm --prefix web ...`, `git -C <path> ...`, absolute paths, or a
  subshell `(cd web && ...)`. A plain `cd` persists into later tool calls. If a project hook runs a script by a relative path, it then
  cannot find the script, and every tool call is refused. Incident S33 (2026-10-30): `cd web && npm ci` locked the session out until
  GG ran `! cd` at the prompt. The secrets hook now uses an absolute path (#631); the rule stands for any other hook.
- **Wording rule for the problem list (GG, 2026-12-28), for every doc, page and demo.** Always give consensus and strict precision together
  <!-- METRICS:HISTORICAL -->(4-5 stars: 87% / 74%), with recall beside them (55%; beauty 42%, food 48%).<!-- /METRICS:HISTORICAL --> Never say the list "beats" the LLM: it is a cleaner, cheaper
  list that finds fewer problems. Source: `docs/reports/amendment19-results.md`. Checked by `tests/unit/test_list_wording.py`.
