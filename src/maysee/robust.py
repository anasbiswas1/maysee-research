"""Outage robustness (plan v2, claim C4 and Proposition 2b): what fraction of cases still finish
through external providers when one boundary goes down right after the first role and stays down
to the deadline, on top of the regime's own faults and outages.

ROB(arm, batch) = mean over the declared boundaries b and the cases of the batch of COMP_ext when b is
forced down from step 1. A plan with higher outage tolerance after role 1 should keep more cases
external under such a loss.
"""
from __future__ import annotations

import numpy as np

from . import arms
from . import config as C
from . import suite
from .dispatcher import Engine


def forced_outage_batch(arm: str, regime: str, family: str, seed: int, idx: int, population: str = "nominal",
                        start: int = 1, n_cases: int | None = None) -> dict:
    topo = suite.topology(regime, family, seed, idx)
    cs = suite.load_cases(family, seed, idx)
    n = len(cs) if n_cases is None else min(n_cases, len(cs))
    per_b = {}
    for b in topo.boundaries:
        sched = suite.schedule(topo, seed, idx, population)
        true_b = {e.true for e in topo.external() if e.declared == b}
        for tb in true_b:
            sched.outage[tb][start:] = True
        eng = Engine(arms.spec(arm), topo, sched, family)
        vals = []
        for ci in range(n):
            for v in sched.variants():
                vals.append(eng.run(ci, v)["comp_ext"])
        per_b[b] = float(np.mean(vals))
    return {"arm": arm, "regime": regime, "family": family, "seed": seed, "idx": idx, "population": population,
            "per_boundary": per_b, "ROB": float(np.mean(list(per_b.values())))}
