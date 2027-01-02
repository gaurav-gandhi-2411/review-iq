"""Star-baseline comparison, step 1b: which reviews gpt-oss-20b must read (docs/specs/s41-baseline-comparison.md, "Running it").

    PYTHONPATH=. python -m engine.intent.star_baseline_flags --run2 <out dir> --items <items.jsonl> --out-dir <private dir> --report <json>

The two-model rule needs both models to say yes, so gpt-oss-20b only reads reviews our model flags at p >= 0.5. Refuses scores that are
incomplete, in another order, or from another model file. Prints a count only: nothing by product, date or stars.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

MANIFEST = Path("reports/intent/star_baseline/items.json")
P_MIN = 0.5
MODEL_SHA256 = "33158169d014fb424b1284dd32474863a62503530b618e4bf3db39210044b414"  # served run 2


def checked_logits(ids: list[str], logits: np.ndarray, expected: list[str], model_sha: str) -> None:
    if model_sha != MODEL_SHA256:
        raise SystemExit("the classifier file is not the served run-2 model")
    if ids != expected:
        raise SystemExit("scores are for different items, or in another order, than the manifest")
    if len(logits) != len(expected) or not np.isfinite(logits).all():
        raise SystemExit("scores are incomplete or not finite")


def main() -> None:
    # Imported here: these need scikit-learn, which CI does not install.
    from app.core.classify import runtime

    from engine.intent.a17_tau import r1_logits
    from engine.intent.fresh19_eval import MODEL_SHA256 as AMENDMENT_19_SHA
    from engine.intent.fresh19_eval import THRESHOLDS

    if AMENDMENT_19_SHA != MODEL_SHA256:
        raise SystemExit("this is not the model Amendment 19 tested")
    ap = argparse.ArgumentParser()
    ap.add_argument("--run2", type=Path, required=True)
    ap.add_argument("--items", type=Path, required=True)
    ap.add_argument("--out-dir", type=Path, required=True)
    ap.add_argument("--report", type=Path, required=True)
    a = ap.parse_args()
    run = json.loads((a.run2 / "run_result.json").read_text(encoding="utf-8"))
    expected = [r["id"] for r in json.loads(MANIFEST.read_text(encoding="utf-8"))["items"]]
    with np.load(a.run2 / "logits.npz") as z:
        ids, logits = [str(x) for x in z["ids"]], z["pinned"]
    checked_logits(ids, logits, expected, run["model_sha256"])
    th = runtime.load_thresholds(THRESHOLDS)
    p = r1_logits(th, logits)[1]
    flagged = {i for i, x in zip(ids, p, strict=True) if x >= P_MIN}
    lines = [x for x in a.items.read_text(encoding="utf-8").split("\n") if x]
    if [json.loads(x)["id"] for x in lines] != expected:
        raise SystemExit("the text file does not match the manifest")
    body = "".join(x + "\n" for x in lines if json.loads(x)["id"] in flagged).encode()
    a.out_dir.mkdir(parents=True, exist_ok=True)
    (a.out_dir / "items.jsonl").write_bytes(body)
    res = {
        "n_scored": len(ids),
        "n_flagged": len(flagged),
        "p_min": P_MIN,
        "model_sha256": run["model_sha256"],
        "thresholds_sha256": th.sha256,
        "logits_sha256": hashlib.sha256((a.run2 / "logits.npz").read_bytes()).hexdigest(),
        "llm_items_sha256": hashlib.sha256(body).hexdigest(),
        "run": run,
    }
    a.report.write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({k: res[k] for k in ("n_scored", "n_flagged")}))


if __name__ == "__main__":
    main()
