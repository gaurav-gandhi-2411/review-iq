"""Near-duplicate and quoted-substring leakage scan for the sealed review-intent set (Amendment 2, S23).

Exact content hashes miss a sealed review that was lightly edited, re-cased, re-punctuated or quoted inside a
longer text. Both texts are normalised (NFKC, casefold, keep letters and digits only), then:

  * near-duplicate: exact Jaccard of 4-character shingle sets >= 0.9 (stronger than a MinHash estimate of it);
  * quoted substring: >= 90 percent of a sealed item's 12-character shingles occur in the candidate string, for
    sealed items of at least 40 normalised characters.

The committed fingerprints hold only CRC32 shingle hashes per sealed item (no text). `sealed_fingerprints.json` covers every set up
to fresh17 and is frozen (58 MB; GitHub refuses files over 100 MB). Each later set has its own compact file, built locally from its
private text: `python -m engine.labelling.leakage_neardup build --set fresh18 --texts <fresh18.jsonl>`.
Candidates are every line, JSON string value and blank-line-separated paragraph of every tracked text file.
Limits: a sealed review split across two non-adjacent lines, or paraphrased beyond 0.9 Jaccard, is not caught;
translations are not caught.
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
import unicodedata
import zlib
from collections import Counter
from pathlib import Path

import numpy as np

from engine.labelling.leakage_ledger import ROOT, _strings, sealed_hashes, tracked_files
from engine.labelling.pilot_sample import clean
from engine.labelling.scale_sample import text_sha

FP = ROOT / "reports" / "labelling" / "sealed_fingerprints.json"
FP_DIR = ROOT / "reports" / "labelling" / "fingerprints"  # one <set>.npz per set after fresh17
JACCARD = 0.9
CONTAIN = 0.9
MIN_QUOTE_CHARS = 40
MIN_CAND_CHARS = 20
MAX_BYTES = 5_000_000


def norm(t: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKC", t).casefold() if c.isalnum())


def shingles(s: str, k: int) -> set[int]:
    return {zlib.crc32(s[i : i + k].encode("utf-8")) for i in range(len(s) - k + 1)}


def save_npz(path: Path, items: dict[str, dict]) -> None:
    """{hash: {n, gj, g12}} as flat uint32 arrays with per-item lengths."""
    path.parent.mkdir(parents=True, exist_ok=True)
    rows = [items[h] for h in items]
    np.savez_compressed(
        path,
        sha=np.array(list(items)),
        n=np.array([r["n"] for r in rows], dtype=np.uint32),
        **{f"{k}_len": np.array([len(r[k]) for r in rows], dtype=np.uint32) for k in ("gj", "g12")},
        **{k: np.array([g for r in rows for g in r[k]], dtype=np.uint32) for k in ("gj", "g12")},
    )


def load_npz(path: Path) -> dict[str, dict]:
    with np.load(path, allow_pickle=False) as z:
        parts = {
            k: np.split(z[k], np.cumsum(z[f"{k}_len"])[:-1].astype(np.int64)) for k in ("gj", "g12")
        }
        return {
            str(h): {"n": int(n), "gj": gj.tolist(), "g12": g12.tolist()}
            for h, n, gj, g12 in zip(z["sha"], z["n"], parts["gj"], parts["g12"], strict=True)
        }


def load_fingerprints() -> dict:
    """Every committed fingerprint: the frozen file plus one file per later sealed set."""
    fp = json.loads(FP.read_text(encoding="utf-8"))
    for p in sorted(FP_DIR.glob("*.npz")):
        fp["items"].update(load_npz(p))
    return fp


def build_fingerprints(sealed: set[str], texts: list[Path]) -> dict[str, dict]:
    """Fingerprints of the given sealed hashes, from the private text files that hold them."""
    items = {}
    for path in texts:
        for ln in path.open(encoding="utf-8"):
            d = json.loads(ln)
            c = clean(d["text"])
            if text_sha(c) not in sealed:
                continue
            n = norm(c)
            items[text_sha(c)] = {
                "n": len(n),
                "gj": sorted(shingles(n, 4)),
                "g12": sorted(shingles(n, 12)),
            }
    if missing := sealed - set(items):
        raise SystemExit(f"{len(missing)} sealed hashes have no text in the given files")
    return items


def candidates(path: Path):
    try:
        if path.stat().st_size > MAX_BYTES:
            return
        raw = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return
    yield from raw.splitlines()
    yield from (p.replace("\n", " ") for p in re.split(r"\n\s*\n", raw))
    strings = []
    try:
        if path.suffix == ".json":
            strings = list(_strings(json.loads(raw)))
        elif path.suffix == ".jsonl":
            for ln in raw.splitlines():
                try:
                    strings += list(_strings(json.loads(ln)))
                except ValueError:
                    continue
    except ValueError:
        return
    yield from strings


def scan(fp: dict, files: list[str] | None = None, root: Path = ROOT) -> list[tuple[str, str, str]]:
    items = {h: (set(v["gj"]), set(v["g12"]), v["n"]) for h, v in fp["items"].items()}
    index12: dict[int, list[str]] = {}
    for h, (_, g12, _) in items.items():
        for g in g12:
            index12.setdefault(g, []).append(h)
    indexj: dict[int, list[str]] = {}
    for h, (gj, _, _) in items.items():
        for g in gj:
            indexj.setdefault(g, []).append(h)
    hits: set[tuple[str, str, str]] = set()
    for rel in files if files is not None else tracked_files():
        seen: set[str] = set()
        for cand in candidates(root / rel):
            n = norm(cand)
            if len(n) < MIN_CAND_CHARS or n in seen:
                continue
            seen.add(n)
            # Cheap prefilter: a near-duplicate or a quote shares 12-grams at (almost) every position, so
            # sampling every 2nd position is enough to find it; only survivors pay for the full computation.
            if not any(
                zlib.crc32(n[i : i + 12].encode("utf-8")) in index12
                for i in range(0, len(n) - 11, 2)
            ):
                continue
            gj = shingles(n, 4)
            g12 = shingles(n, 12)
            # Lossless candidate filters (S31: the old union over every 4-gram's posting list made the scan quadratic once
            # the sealed set doubled). Jaccard >= JACCARD means at most |gj| - ceil(JACCARD * |gj|) of the candidate's 4-grams
            # can be missing from the item, so ANY |gj| - ceil(JACCARD * |gj|) + 1 of them include a shared one: look up only
            # the rarest that many. Containment >= CONTAIN of a non-empty 12-gram set implies a shared 12-gram.
            k = len(gj) - math.ceil(JACCARD * len(gj)) + 1
            prefix = sorted(gj, key=lambda g: len(indexj.get(g, ())))[:k]
            dup: set[str] = set()
            for h in {h for g in prefix for h in indexj.get(g, ())}:
                sj = items[h][0]
                if not JACCARD * len(gj) <= len(sj) <= len(gj) / JACCARD:
                    continue  # sizes this far apart cannot reach the Jaccard bound
                if len(sj & gj) / max(1, len(sj | gj)) >= JACCARD:
                    dup.add(h)
                    hits.add((rel, h, "near-duplicate"))
            # S41: walking the posting lists counts |item 12-grams & candidate 12-grams| exactly, so no set is intersected.
            shared = Counter(h for g in g12 for h in index12.get(g, ()))
            for h, c in shared.items():
                _, s12, ln = items[h]
                if h not in dup and ln >= MIN_QUOTE_CHARS and c / len(s12) >= CONTAIN:
                    hits.add((rel, h, "quoted-substring"))
    return sorted(hits)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["build", "scan"])
    ap.add_argument("--set", help="build: the sealed set's folder under reports/labelling")
    ap.add_argument("--texts", type=Path, nargs="+")
    a = ap.parse_args()
    if a.cmd == "build":
        if not (a.set and a.texts):
            ap.error("build needs --set and --texts")
        man = json.loads((FP.parent / a.set / "manifest.json").read_text(encoding="utf-8"))
        want = {i["sha"] for i in man["items"]}
        if want - sealed_hashes():
            raise SystemExit(f"{a.set} is not registered in leakage_ledger.SEALED_MANIFESTS")
        items = build_fingerprints(want, a.texts)
        save_npz(FP_DIR / f"{a.set}.npz", items)
        print(f"fingerprinted {len(items)} sealed items")
        return 0
    fp = load_fingerprints()
    hits = scan(fp)
    for rel, h, kind in hits:
        print(f"{kind}: {rel} (sealed hash {h})")
    print(f"{len(hits)} near-duplicate / quoted hits")
    return 0


if __name__ == "__main__":
    sys.exit(main())
