"""Draw the Amendment 19 SEALED set `fresh19`: Block N (natural mix) and Block S (stars >= 4), for the one test of the two-model rule.

    PYTHONPATH=. python -m engine.labelling.fresh19_sample --corpus D:/ml-cache/review-corpus \
        --tokenizer D:/ml-cache/s25/classify_artifacts_onnx/hf/tokenizer.json --prior-texts <every earlier private text file> \
        --out-dir D:/ml-cache/s41/fresh19 --manifest-dir reports/labelling [--topup N|S]

Refuses to run until "### Amendment 19" is in the history of docs/specs/review-intent.md, while any committed manifest is unregistered
in the leakage ledger, or while an earlier item's text is missing from --prior-texts. Everything the ledger knows (sealed or seen) is
banned by content (`textnorm`). `CopyIndex` drops every near-duplicate of an earlier text or kept item, and every review that quotes
one or is quoted by one.
The committed manifest holds ids, block, category, stars, token length and content hash; text goes to the private files.
"""

from __future__ import annotations

import argparse
import json
import random
import subprocess
from pathlib import Path

from engine.labelling import leakage_ledger as LL
from engine.labelling.fresh16_sample import CATEGORIES, _draw
from engine.labelling.fresh_sample import NearDupIndex, load_prior_texts
from engine.labelling.leakage_neardup import CONTAIN, MIN_QUOTE_CHARS, shingles
from engine.labelling.pilot_sample import load_all
from engine.labelling.scale_sample import build_pools, load_banned
from engine.labelling.textnorm import clean, norm, text_key, text_sha

SEEDS = {"main": 53, "N": 54, "S": 55}  # fresh18 used 51 / 52
PER_CATEGORY = {
    "N": 700,
    "S": 2900,
}  # expected gold-yes: N about 308 (14.7 percent), S about 323 (3.7 percent)
TOPUP_PER_CATEGORY = {"N": 100, "S": 400}
PANEL_PARTS = 3  # equal interleaved files, one per Kaggle panel session
PRIVATE_KEYS = ("id", "text", "stars", "category", "stratum", "block", "split", "ntok", "sha")
MANIFEST_KEYS = ("id", "block", "category", "split", "stars", "ntok", "sha")


class CopyIndex(NearDupIndex):
    """Near-duplicates plus quotes, both ways: >= 90 percent of the 12-character shingles of one review (of at least 40 normalised
    characters) occur in the other. Added before the draw because fresh16 and fresh18 share one quoted review that Jaccard cannot see."""

    def __init__(self) -> None:
        super().__init__()
        self.inv12: dict[int, list[int]] = {}
        self.quote: list[
            tuple[int, int]
        ] = []  # (normalised length, number of 12-shingles) per item

    def add(self, text: str) -> None:
        super().add(text)
        n = norm(text)
        sh = shingles(n, 12)
        for s in sh:
            self.inv12.setdefault(s, []).append(len(self.quote))
        self.quote.append((len(n), len(sh)))

    def hit(self, text: str) -> bool:
        if super().hit(text):
            return True
        n = norm(text)
        sh = shingles(n, 12)
        common: dict[int, int] = {}
        for s in sh:
            for i in self.inv12.get(s, ()):
                common[i] = common.get(i, 0) + 1
        return any(
            (len(n) >= MIN_QUOTE_CHARS and c >= CONTAIN * len(sh))
            or (self.quote[i][0] >= MIN_QUOTE_CHARS and c >= CONTAIN * self.quote[i][1])
            for i, c in common.items()
        )


def registered_commit(repo: Path) -> str:
    out = subprocess.run(
        ["git", "-C", str(repo), "log", "-S### Amendment 19", "--format=%H", "--", "docs/specs/review-intent.md"],
        capture_output=True, text=True, check=True,
    ).stdout.split()  # fmt: skip
    if not out:
        raise SystemExit("Amendment 19 is not in the history: register it before drawing")
    return out[-1]


def eligible(block: str, it: dict) -> bool:
    return block == "N" or (it["stars"] is not None and it["stars"] >= 4)


def draw_sealed(
    pools: dict[str, list[dict]], index: NearDupIndex, topup: str | None = None
) -> list[dict]:
    """pools[category] = [{text, stars, sha}] -> sealed rows with ids. topup='N' or 'S' draws that block's registered top-up."""
    taken: set[str] = set()
    rng = random.Random(SEEDS[topup or "main"])
    plan = (
        [(topup, f"{topup}2", TOPUP_PER_CATEGORY[topup])]
        if topup
        else [(b, b, n) for b, n in PER_CATEGORY.items()]
    )
    rows: list[dict] = []
    for kind, block, n in plan:
        for cat in CATEGORIES:
            items = [it for it in pools[cat] if eligible(kind, it)]
            got = _draw(rng, items, n, taken, index, f"fresh19 block {block} {cat}")
            rows += [
                {**it, "id": f"fresh19-{block}-{cat}-{k:04d}", "block": block, "category": cat, "stratum": cat, "split": "test"}
                for k, it in enumerate(got)
            ]  # fmt: skip
    return rows


def banned_and_checked(prior: list[str], ledger: str) -> tuple[set[str], dict]:
    """Every hash the ledger knows; stops if a manifest is unregistered or an earlier item has no text to compare against."""
    seen, info = load_banned([rel for rel, _ in LL.manifests()], ledger)
    if problems := LL.unregistered(LL.sealed_hashes(), set(json.loads(LL.LEDGER.read_text(encoding="utf-8"))["entries"])):  # fmt: skip
        raise SystemExit("leakage ledger is incomplete: " + "; ".join(problems))
    banned = seen | LL.sealed_hashes()
    if missing := banned - {h for t in prior for h in (text_sha(clean(t)), text_key(t))}:
        raise SystemExit(f"{len(missing)} earlier items have no text in --prior-texts")
    return banned, {**info, "banned_total": len(banned)}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--corpus", required=True)
    ap.add_argument("--flipkart", default="data/processed/vernacular_subset.jsonl")
    ap.add_argument("--tokenizer", required=True, type=Path)
    ap.add_argument("--ledger", default="reports/labelling/ledger.json")
    ap.add_argument("--prior-texts", required=True, help="comma-separated jsonl files")
    ap.add_argument("--out-dir", required=True, type=Path)
    ap.add_argument("--manifest-dir", default="reports/labelling", type=Path)
    ap.add_argument("--topup", choices=["N", "S"])
    a = ap.parse_args()
    commit = registered_commit(Path(__file__).resolve().parents[2])
    from tokenizers import Tokenizer

    name = f"fresh19_topup_{a.topup}" if a.topup else "fresh19"
    if (a.manifest_dir / name / "manifest.json").exists():
        raise SystemExit(f"{name} is already drawn: a sealed set is drawn once")
    prior = load_prior_texts([p for p in a.prior_texts.split(",") if p])
    banned, info = banned_and_checked(prior, a.ledger)
    raw, _ = build_pools(load_all(Path(a.corpus), Path(a.flipkart)), banned)
    pools = {c: [{"text": t, "stars": s, "sha": h} for t, s, h in raw[c]] for c in CATEGORIES}
    index = CopyIndex()
    for t in prior:
        index.add(t)
    rows = draw_sealed(pools, index, a.topup)
    tok = Tokenizer.from_file(str(a.tokenizer))
    for r, e in zip(rows, tok.encode_batch([r["text"] for r in rows]), strict=True):
        r["ntok"] = len(e.ids)
    a.out_dir.mkdir(parents=True, exist_ok=True)
    lines = [json.dumps({k: r[k] for k in PRIVATE_KEYS}, ensure_ascii=False) + "\n" for r in rows]
    (a.out_dir / f"{name}.jsonl").write_text("".join(lines), encoding="utf-8")
    for p in range(PANEL_PARTS):
        (a.out_dir / f"{name}_part{p + 1}.jsonl").write_text(
            "".join(lines[p::PANEL_PARTS]), encoding="utf-8"
        )
    counts: dict[str, int] = {}
    for r in rows:
        key = f"{r['block']}/{r['category']}"
        counts[key] = counts.get(key, 0) + 1
    man = {
        "name": name, "registered_in_commit": commit, "spec": "docs/specs/review-intent.md Amendment 19", "seeds": SEEDS,
        "exclusions": info, "n_prior_texts_for_near_duplicate_scan": len(prior),
        "near_duplicate_rule": "same text_key, or Jaccard of 4-character shingles >= 0.9, or >= 90 percent of one review's 12-character shingles inside the other (reviews of >= 40 characters, both directions)",
        "pool_sizes": {c: len(pools[c]) for c in CATEGORIES}, "counts": counts,
        "items": [{k: r[k] for k in MANIFEST_KEYS} for r in rows],
    }  # fmt: skip
    (a.manifest_dir / name).mkdir(parents=True, exist_ok=True)
    (a.manifest_dir / name / "manifest.json").write_text(
        json.dumps(man, indent=1) + "\n", encoding="utf-8"
    )
    print(json.dumps({"registered_in_commit": commit, name: len(rows), "counts": counts}))


if __name__ == "__main__":
    main()
