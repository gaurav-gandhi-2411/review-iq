"""GG's wording rule for the problem list (2026-12-28): strict precision and recall beside every consensus precision, and never "beats the LLM".

Reads docs, README and web pages. It knows the Amendment 19 figures in the forms used so far; a new way of writing them needs a new pattern.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
FILES = [
    p
    for pattern in ("*.md", "docs/**/*.md", "web/src/**/*.ts*", "web/public/**/*.html")
    for p in ROOT.glob(pattern)
]

PCT = r"(?:\.\d)? ?(?:%|percent)"
# consensus precision -> (strict precision, recall) that must be in the same file
FIGURES = {
    "4-5 stars": (
        r"174/200|\b0\.870?\b(?=[^\n]*174/)|\b87" + PCT + r"(?=[^\n]*(?:4-5|74))",
        r"174/235|\b0\.740?\b|\b74" + PCT,
        r"174/316|\b0\.551?\b|\b55" + PCT,
    ),
    "natural mix": (r"281/305", r"281/336|\b0\.836\b", r"281/332|\b0\.846\b"),
}
CLAIM = re.compile(
    r"(?:\blist\b|two-model rule|Samidha)[^.\n|]{0,60}\b(?:beats?|outperforms?|is better than)\b"
    r"[^.\n|]{0,40}(?:\bLLMs?\b|gpt-oss|20b|ChatGPT)",
    re.IGNORECASE,
)
DENIAL = re.compile(r"\b(?:never|not|no|don't|cannot)\b|\?", re.IGNORECASE)


def problems(text: str) -> list[str]:
    found = []
    for name, (consensus, strict, recall) in FIGURES.items():
        if re.search(consensus, text):
            if not re.search(strict, text):
                found.append(f"{name}: consensus precision without strict precision")
            if not re.search(recall, text):
                found.append(f"{name}: precision without recall")
    for line in text.splitlines():
        if CLAIM.search(line) and not DENIAL.search(line):
            found.append(f"claims the list beats an LLM: {line.strip()[:120]}")
    return found


def test_every_page_follows_the_rule() -> None:
    assert len(FILES) > 50  # the globs still reach the docs
    bad = {
        str(p.relative_to(ROOT)): f
        for p in FILES
        if (f := problems(p.read_text(encoding="utf-8", errors="replace")))
    }
    assert bad == {}


@pytest.mark.parametrize(
    "text",
    [
        "On 4-5 stars precision is 174/200 = 0.870, recall 0.551.",
        "On 4-5 star reviews 87% / 74% of listed reviews are right.",
        "Natural mix precision 281/305, recall 281/332.",
        "Our list beats the LLM on 4-5 star reviews.",
        "The two-model rule outperforms gpt-oss-20b.",
    ],
)
def test_the_check_catches_a_violation(text: str) -> None:
    assert problems(text)


@pytest.mark.parametrize(
    "text",
    [
        "4-5 stars: 87% / 74% precision, 55% recall.",
        "Never say the list beats the LLM.",
        "The encoder beats zero-shot on urgency.",
    ],
)
def test_the_check_accepts_correct_wording(text: str) -> None:
    assert problems(text) == []
