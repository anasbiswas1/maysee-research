"""The hiredesk suite: batches of cases, topologies per regime, fault schedules and the batch
runner (plan v2, Sections 8.1 to 8.6).

Cases are keyed by (family, seed, index) and shared across regimes; topologies by (regime,
family, seed, index); schedules are regenerated from their keys and never stored. Everything is
deterministic in SUITE_VERSION and the seeds.
"""
from __future__ import annotations

import json
from pathlib import Path

from . import cases as CS
from . import config as C
from . import families as FAM
from . import metrics as M
from . import world as W
from .dispatcher import ArmSpec, Engine
from .faults import FaultSchedule

CASES_DIR = C.DATA / "suite" / "cases"
TOPO_DIR = C.DATA / "suite" / "topologies"
_CASES_CACHE: dict = {}
_TOPO_CACHE: dict = {}


def horizon(family: str) -> int:
    return C.T_DEADLINE[family] + C.HOLD_BUDGET + 2


def cases_path(family: str, seed: int, idx: int) -> Path:
    return CASES_DIR / f"{family}_s{seed}_b{idx}.json"


def load_cases(family: str, seed: int, idx: int) -> list[dict]:
    """Read-only list of the batch's cases (cached in memory after the first read)."""
    key = (family, seed, idx)
    if key in _CASES_CACHE:
        return _CASES_CACHE[key]
    p = cases_path(family, seed, idx)
    if p.exists():
        cs = json.loads(p.read_text())
    else:
        cs = CS.build_batch(family, seed, idx)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(cs))
    _CASES_CACHE[key] = cs
    return cs


def topology(regime: str, family: str, seed: int, idx: int, hidden_share: float = 0.0,
             tagging: str = "none") -> W.Topology:
    """The base topology (no hidden sharing, no tags) is stored; variants are derived in memory.
    A fresh Topology object is returned on every call (callers may change tags)."""
    base = hidden_share == 0.0 and tagging == "none"
    key = (regime, family, seed, idx)
    if base and key in _TOPO_CACHE:
        return W.Topology.from_json(_TOPO_CACHE[key])
    p = TOPO_DIR / f"{regime}_{family}_s{seed}_t{idx}.json"
    if p.exists() and base:
        d = json.loads(p.read_text())
        _TOPO_CACHE[key] = d
        return W.Topology.from_json(d)
    topo = W.build_topology(regime, family, seed, idx, hidden_share, tagging)
    if base:
        d = topo.to_json()
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(d))
        _TOPO_CACHE[key] = d
    return topo


def schedule(topo: W.Topology, seed: int, idx: int, population: str, p_out: float | None = None,
             p_fail: float | None = None) -> FaultSchedule:
    return FaultSchedule(topo, seed, idx, population, horizon(topo.family),
                         C.P_OUT if p_out is None else p_out, C.P_FAIL if p_fail is None else p_fail)


def run_batch(spec: ArmSpec, regime: str, family: str, seed: int, idx: int, population: str = "nominal",
              hidden_share: float = 0.0, tagging: str = "none", p_out: float | None = None,
              p_fail: float | None = None, n_cases: int | None = None, keep_runs: bool = True) -> dict:
    """Every arm on the same batch consumes the same cases, topology and schedule."""
    topo = topology(regime, family, seed, idx, hidden_share, tagging)
    sched = schedule(topo, seed, idx, population, p_out, p_fail)
    cs = load_cases(family, seed, idx)
    n = len(cs) if n_cases is None else min(n_cases, len(cs))
    eng = Engine(spec, topo, sched, family)
    runs = []
    for ci in range(n):
        for v in sched.variants():
            r = eng.run(ci, v)
            r["case"] = cs[ci]["case"]
            runs.append(r)
    out = {"arm": spec.name, "regime": regime, "family": family, "seed": seed, "idx": idx,
           "population": population, "hidden_share": hidden_share, "tagging": tagging,
           "topology": topo.id, "summary": M.summarise(runs)}
    if keep_runs:
        out["runs"] = runs
    return out


def build_suite(seeds=C.SEEDS_DEV + C.SEEDS_TEST, n_topologies: int = C.N_TOPOLOGIES) -> dict:
    """Write every case batch and base topology; return the manifest with counts."""
    manifest = {"suite_version": C.SUITE_VERSION, "seeds": list(seeds), "n_cases": C.N_CASES,
                "n_topologies": n_topologies, "regimes": list(C.REGIMES), "families": list(C.FAMILIES),
                "batches": 0, "topologies": 0, "endpoint_counts": {}}
    for family in C.FAMILIES:
        for seed in seeds:
            for idx in range(n_topologies):
                load_cases(family, seed, idx)
                manifest["batches"] += 1
    for regime in C.REGIMES:
        for family in C.FAMILIES:
            counts = []
            for seed in seeds:
                for idx in range(n_topologies):
                    t = topology(regime, family, seed, idx)
                    counts.append(len(t.external()))
                    manifest["topologies"] += 1
            manifest["endpoint_counts"][f"{regime}/{family}"] = {"min": min(counts), "max": max(counts),
                                                                  "mean": sum(counts) / len(counts)}
    manifest["nominal_cases_per_seed"] = len(C.REGIMES) * len(C.FAMILIES) * n_topologies * C.N_CASES
    manifest["stress_traces_per_seed"] = manifest["nominal_cases_per_seed"] * len(C.STRESS_VARIANTS)
    manifest["roles"] = {f: [r[0] for r in FAM.roles(f)] for f in C.FAMILIES}
    return manifest
