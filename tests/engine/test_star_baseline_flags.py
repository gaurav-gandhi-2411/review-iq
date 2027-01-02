"""Star-baseline flags: scores from another model, order or with holes are refused."""

from __future__ import annotations

import numpy as np
import pytest
from engine.intent.star_baseline_flags import MODEL_SHA256, checked_logits

GOOD = np.zeros((2, 3))


def test_complete_scores_in_manifest_order_are_accepted() -> None:
    checked_logits(["a", "b"], GOOD, ["a", "b"], MODEL_SHA256)


@pytest.mark.parametrize(
    ("ids", "logits", "sha"),
    [
        (["b", "a"], GOOD, MODEL_SHA256),
        (["a"], GOOD[:1], MODEL_SHA256),
        (["a", "b"], GOOD[:1], MODEL_SHA256),
        (["a", "b"], np.full((2, 3), np.nan), MODEL_SHA256),
        (["a", "b"], GOOD, "other"),
    ],
)
def test_bad_scores_are_refused(ids: list[str], logits: np.ndarray, sha: str) -> None:
    with pytest.raises(SystemExit):
        checked_logits(ids, logits, ["a", "b"], sha)
