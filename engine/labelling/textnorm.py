"""The ONE place that decides when two reviews are the same text. Every draw, split and ledger check uses it.

    python -m engine.labelling.textnorm build --texts <every private text file, comma-separated>   # writes text_keys.json

Why (S41): the first draws compared `text_sha`, which keeps punctuation, while the near-duplicate scan ignored it. "Pesa vasool, good
item" went to training and "pesa vasool good item" to the sealed test. Two reviews are now the same when their `text_key` is equal.

  text_key  identity for deduplication, exclusion and splitting: case, punctuation, emoji and spacing do not count;
  text_sha  the id of an item in the committed manifests. It never changes, and it never decides whether two texts are the same.

The committed manifests hold only `text_sha`, so `text_keys.json` maps every hash the ledger knows to its key (hashes only, no text).
Note: `norm` keeps letters and digits only, so Devanagari vowel signs drop out and a few different Hindi words share a key. That can
only exclude one review too many, never let a copy through.
"""

from __future__ import annotations

import argparse
import hashlib
import html
import json
import re
import unicodedata
from collections.abc import Iterable
from pathlib import Path

KEYS = Path(__file__).resolve().parents[2] / "reports" / "labelling" / "text_keys.json"


def clean(t: str) -> str:
    t = html.unescape(re.sub(r"<br\s*/?>", " ", str(t)))
    return re.sub(r"\s+", " ", t).strip()


def norm(t: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKC", t).casefold() if c.isalnum())


def text_sha(t: str) -> str:
    return hashlib.sha256(t.lower().encode()).hexdigest()[:16]


def text_key(t: str) -> str:
    """Same key = same review. A text without any letter or digit (emoji only) falls back to its cleaned form."""
    c = clean(t)
    return hashlib.sha256(f"key-v1:{norm(c) or 'raw:' + c}".encode()).hexdigest()[:16]


def load_keys() -> dict[str, str]:
    """{text_sha: text_key} of every review the ledger knows."""
    return json.loads(KEYS.read_text(encoding="utf-8"))["keys"]


def with_keys(shas: Iterable[str]) -> set[str]:
    """An exclusion set that `is_known` can use: the hashes plus the key of each."""
    shas, keys = set(shas), load_keys()
    return shas | {keys[s] for s in shas if s in keys}


def is_known(text: str, banned: set[str]) -> bool:
    return text_key(text) in banned or text_sha(clean(text)) in banned


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["build"])
    ap.add_argument("--texts", required=True)
    from engine.labelling.leakage_ledger import manifests

    known = {i["sha"] for _, items in manifests() for i in items}
    keys = {}
    for p in ap.parse_args().texts.split(","):
        for ln in Path(p).read_text(encoding="utf-8").splitlines():
            if ln.strip():
                t = json.loads(ln)["text"]
                keys[text_sha(clean(t))] = text_key(t)
    if missing := known - set(keys):
        raise SystemExit(f"{len(missing)} known hashes have no text in --texts")
    doc = {"note": "text_sha -> text_key (engine/labelling/textnorm.py)", "keys": {s: keys[s] for s in sorted(known)}}  # fmt: skip
    KEYS.write_text(json.dumps(doc, indent=0) + "\n", encoding="utf-8")
    print(f"{len(known)} keys")


if __name__ == "__main__":
    main()
