"""A Secret Manager read inside `echo "$(...)"` cannot fail its step, so a refused read passes an
empty secret on. On 2026-12-31 that turned a billing shutdown into a false "model no longer
available" alert (#756). Every workflow must read a secret by assignment, which fails under bash -e.
"""

from __future__ import annotations

import re
from pathlib import Path

WORKFLOWS = Path(__file__).resolve().parents[2] / ".github" / "workflows"
# a command substitution that reads a secret, anywhere on a line that is not a plain assignment
_SUBST = re.compile(r"\$\(\s*gcloud\s+secrets\s+versions\s+access")
_ASSIGN = re.compile(r"^\s*(?:export\s+|local\s+)?[A-Za-z_][A-Za-z0-9_]*=\$\(\s*gcloud\s+secrets")


def _offending(text: str) -> list[str]:
    return [ln.strip() for ln in text.splitlines() if _SUBST.search(ln) and not _ASSIGN.match(ln)]


def test_no_workflow_reads_a_secret_inside_another_command() -> None:
    bad = {p.name: _offending(p.read_text(encoding="utf-8")) for p in WORKFLOWS.glob("*.yml")}
    assert {k: v for k, v in bad.items() if v} == {}


def test_the_rule_catches_the_2026_12_31_shape() -> None:
    old = 'echo "groq_key=$(gcloud secrets versions access latest --secret=groq-api-key)" >> "$GITHUB_OUTPUT"'
    assert _offending(old) == [old]
    assert _offending('echo "::add-mask::$(gcloud secrets versions access latest --secret=x)"')
    assert _offending("KEY=$(gcloud secrets versions access latest --secret=x)") == []


def test_model_check_rejects_an_empty_key_and_names_the_failed_step() -> None:
    text = (WORKFLOWS / "model-availability-check.yml").read_text(encoding="utf-8")
    assert 'if [ -z "$KEY" ]' in text
    assert "steps.keys.outcome" in text
