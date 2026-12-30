"""Case-level calibration of the MaySee-W settlement window (plan v2, Section 6.8, Equations 9 to
11, Algorithm 3; amendment 3).

Units must be independent. Cases inside one batch share a topology and an outage process, so the
calibration takes one case per batch, drawn with a fixed seed, from an independent split of
calibration seeds (SEEDS_CAL) in the regimes where providers support lookups. The loss of a unit at
window w is 1 if the replay of that case under MS_W(w) clears any attempt whose request was in fact
received (Equation 9); the stricter loss, a forbidden co-visibility in the replay, is reported beside
it. The walk over the frozen descending grid stops at the first window whose exact binomial p-value
exceeds delta; losses are computed lazily, window by window, in that order.
"""
from __future__ import annotations

import json

from . import arms
from . import config as C
from . import ltt
from . import suite
from .dispatcher import Engine
from .world import rng_for


def calibration_units(seeds=C.SEEDS_CAL, population: str = "nominal", families=C.FAMILIES) -> list[tuple]:
    units = []
    for regime, R in C.REGIMES.items():
        if R["lookup"] != "all":
            continue
        for fam in families:
            for s in seeds:
                for idx in range(C.N_TOPOLOGIES):
                    rng = rng_for("calib-unit", C.SUITE_VERSION, regime, fam, s, idx, population)
                    ci = int(rng.integers(C.N_CASES))
                    v = None
                    if population == "stress":
                        v = C.STRESS_VARIANTS[int(rng.integers(len(C.STRESS_VARIANTS)))]
                    units.append((regime, fam, s, idx, ci, v))
    return units


def unit_losses(units: list[tuple], w: float, population: str = "nominal") -> tuple[list[int], list[int]]:
    clear_loss, vio_loss = [], []
    for regime, fam, s, idx, ci, v in units:
        topo = suite.topology(regime, fam, s, idx)
        sched = suite.schedule(topo, s, idx, population)
        r = Engine(arms.spec("MS_W", w), topo, sched, fam).run(ci, v)
        clear_loss.append(int(r["n_false_clears"] > 0))
        vio_loss.append(int(r["violation"]))
    return clear_loss, vio_loss


def calibrate(units: list[tuple], grid_desc=C.WINDOW_GRID, alpha: float = C.ALPHA, delta: float = C.DELTA,
              population: str = "nominal", log=print) -> dict:
    trace = []
    w_star = None
    for w in grid_desc:
        cl, vl = unit_losses(units, w, population)
        k, n = sum(cl), len(cl)
        p = ltt.p_value(k, n, alpha)
        trace.append({"w": w, "k": k, "n": n, "p": p, "vio_k": sum(vl), "reject": p <= delta})
        log(f"  w={w:5.2f}  false-clear units {k}/{n}  p={p:.4g}  co-visibility units {sum(vl)}")
        if p > delta:
            break
        w_star = w
    return {"w_star": w_star, "disabled": w_star is None, "alpha": alpha, "delta": delta, "n_units": len(units),
            "unit": "one case per batch (independent topology and outage process), calibration seeds",
            "loss": "any clearance of an attempt that was in fact received, in the replay of the case under MS_W(w)",
            "population": population, "trace": trace}


def save_window(result: dict) -> None:
    (C.DOCS / "settlement_window.json").write_text(json.dumps(result, indent=1))


def load_window() -> dict:
    return json.loads((C.DOCS / "settlement_window.json").read_text())
