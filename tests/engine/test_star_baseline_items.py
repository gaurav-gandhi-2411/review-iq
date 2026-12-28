"""Star-baseline items: repeats and known reviews never get in, and small products are dropped after that, not before."""

from __future__ import annotations

from engine.intent.star_baseline_items import select
from engine.labelling.textnorm import text_key


def _row(i: int, product: str, text: str, day: int = 100) -> dict:
    return {
        "Id": str(i),
        "ProductId": product,
        "Text": text,
        "Time": str(day * 86_400 + 5),
        "Score": "4",
    }


def test_a_repeat_is_kept_once_even_with_other_case_and_punctuation() -> None:
    rows = [
        _row(1, "A", "Pesa vasool, good item"),
        _row(2, "B", "pesa vasool good item"),
        _row(3, "B", "other"),
    ]
    got = select(rows, set(), min_reviews=1)
    assert [(r["product"], r["id"]) for r in got] == [
        ("A", "star19-000001"),
        ("B", "star19-000003"),
    ]


def test_a_known_review_is_removed_together_with_its_repeats() -> None:
    rows = [_row(1, "A", "Seen before!"), _row(2, "A", "seen before"), _row(3, "A", "new")]
    assert [r["id"] for r in select(rows, {text_key("Seen before")}, min_reviews=1)] == [
        "star19-000003"
    ]


def test_the_size_rule_counts_only_what_is_left_and_days_are_sorted() -> None:
    rows = [_row(1, "A", "x1", 9), _row(2, "A", "x2", 3), _row(3, "B", "x1"), _row(4, "B", "y1")]
    got = select(rows, set(), min_reviews=2)
    assert [(r["product"], r["day"]) for r in got] == [("A", 3), ("A", 9)]
