"""Outcomes per batch and arm (plan v2, Section 9.1, Equations 12 to 14), the batch-level
bootstrap for comparisons between arms, and report writing.

A batch (one topology, n cases, one population) is the independent unit; a case's stress
variants are kept together inside their batch.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from . import config as C

OUTCOME_KEYS = ("violation", "comp_ext", "comp_all", "local_used", "held", "cost", "tol_r1", "n_attempts",
                "n_late", "n_lookups", "n_clears", "n_false_clears")


def summarise(runs: list[dict]) -> dict:
    """Means over the runs of one batch and arm; VIO, COMP_ext, COMP_all, LOCAL, UNF, HOLD, COST, TOL, RES."""
    n = len(runs)
    if n == 0:
        return {"n": 0}
    out = {"n": n}
    out["VIO"] = float(np.mean([r["violation"] for r in runs]))
    out["COMP_ext"] = float(np.mean([r["comp_ext"] for r in runs]))
    out["COMP_all"] = float(np.mean([r["comp_all"] for r in runs]))
    out["LOCAL"] = float(np.mean([r["local_used"] for r in runs]))
    out["UNF"] = float(np.mean([r["outcome"] == "UNFINISHED" for r in runs]))
    out["HOLD"] = float(np.mean([r["held"] for r in runs]))
    out["COST"] = float(np.mean([r["cost"] for r in runs]))
    tols = [r["tol_r1"] for r in runs if r["tol_r1"] >= 0]
    out["TOL"] = float(np.mean(tols)) if tols else float("nan")
    out["RES"] = {k: int(sum(r[k] for r in runs)) for k in ("n_late", "n_lookups", "n_clears", "n_false_clears")}
    out["n_violations"] = int(sum(r["violation"] for r in runs))
    return out


def batch_bootstrap_diff(a_by_batch: list[float], b_by_batch: list[float], n_boot: int = 2000,
                         seed: int = 0) -> dict:
    """Difference of batch means (a - b) with a percentile interval over batch resampling;
    batches are paired (same cases and schedule) so the resample index is shared."""
    a = np.asarray(a_by_batch, dtype=float)
    b = np.asarray(b_by_batch, dtype=float)
    assert a.shape == b.shape and a.size > 0
    rng = np.random.default_rng(seed)
    diffs = a - b
    boots = []
    for _ in range(n_boot):
        idx = rng.integers(0, a.size, size=a.size)
        boots.append(float(diffs[idx].mean()))
    boots = np.sort(np.asarray(boots))
    return {"diff": float(diffs.mean()), "lo95": float(boots[int(0.025 * n_boot)]),
            "hi95": float(boots[int(0.975 * n_boot) - 1]), "lo90_one_sided": float(boots[int(0.05 * n_boot)]),
            "n_batches": int(a.size)}


def write_report(name: str, obj: dict, folder: Path | None = None) -> Path:
    folder = C.REPORTS if folder is None else folder
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{name}.json"
    path.write_text(json.dumps(obj, indent=1, sort_keys=True, default=_default))
    return path


def _default(o):
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating,)):
        return float(o)
    if isinstance(o, (set, frozenset)):
        return sorted(o)
    if isinstance(o, np.ndarray):
        return o.tolist()
    if isinstance(o, Path):
        return str(o)
    raise TypeError(f"not serialisable: {type(o)}")
