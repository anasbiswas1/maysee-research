"""Sharded sweeps over regimes, families, seeds, topologies, populations and arms, with a store on
Drive so an interrupted run resumes where it stopped (plan v2, Sections 9 and 10).

A shard is one (regime, family, seed): every arm on its ten topologies and both populations. Each
batch keeps its summary and per-run bit strings (external completion, violation) so that paired
case-level wins and losses can be counted later without rerunning.
"""
from __future__ import annotations

import json
import multiprocessing as mp
import os
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

from . import arms
from . import config as C
from . import suite


def shard_path(tag: str, regime: str, family: str, seed: int) -> Path:
    return C.CACHE / tag / f"{regime}_{family}_s{seed}.json"


def run_shard(tag: str, regime: str, family: str, seed: int, arm_names: list[str],
              n_topologies: int = C.N_TOPOLOGIES, populations=C.POPULATIONS,
              w_set: float | None = None, extra: dict | None = None) -> str:
    p = shard_path(tag, regime, family, seed)
    if p.exists():
        return str(p)
    extra = extra or {}
    out = {"regime": regime, "family": family, "seed": seed, "arms": {}, "w_set": w_set,
           "suite_version": C.SUITE_VERSION}
    for name in arm_names:
        sp = arms.spec(name, w_set)
        per = {}
        for pop in populations:
            for idx in range(n_topologies):
                r = suite.run_batch(sp, regime, family, seed, idx, pop, **extra)
                runs = r["runs"]
                per[f"{pop}/{idx}"] = {
                    "summary": r["summary"],
                    "comp_ext": "".join("1" if x["comp_ext"] else "0" for x in runs),
                    "violation": "".join("1" if x["violation"] else "0" for x in runs),
                    "local": "".join("1" if x["local_used"] else "0" for x in runs),
                }
        out["arms"][name] = per
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(out))
    os.replace(tmp, p)
    return str(p)


def _job(args):
    return run_shard(*args[:5], **args[5])


def run_all(tag: str, seeds, arm_names: list[str], regimes=None, families=None, workers: int | None = None,
            log=print, **kw) -> list[str]:
    regimes = list(C.REGIMES) if regimes is None else list(regimes)
    families = list(C.FAMILIES) if families is None else list(families)
    jobs = [(tag, rg, fam, s, list(arm_names), kw) for s in seeds for rg in regimes for fam in families]
    todo = [j for j in jobs if not shard_path(j[0], j[1], j[2], j[3]).exists()]
    log(f"{len(jobs)} shards, {len(jobs) - len(todo)} already in the store, {len(todo)} to run")
    workers = workers or max(1, os.cpu_count() or 1)
    done = []
    if workers == 1:
        for j in todo:
            done.append(_job(j))
            log(f"  done {len(done)}/{len(todo)}: {Path(done[-1]).name}")
    else:
        with ProcessPoolExecutor(max_workers=workers, mp_context=mp.get_context("fork")) as ex:
            futs = [ex.submit(_job, j) for j in todo]
            for f in as_completed(futs):
                done.append(f.result())
                if len(done) % 6 == 0 or len(done) == len(todo):
                    log(f"  done {len(done)}/{len(todo)}: {Path(done[-1]).name}")
    return [str(shard_path(j[0], j[1], j[2], j[3])) for j in jobs]


def load_rows(paths: list[str]) -> list[dict]:
    """One row per (regime, family, seed, topology, population, arm) with the batch summary."""
    rows = []
    for p in paths:
        d = json.loads(Path(p).read_text())
        for arm, per in d["arms"].items():
            for key, b in per.items():
                pop, idx = key.split("/")
                s = b["summary"]
                rows.append({"regime": d["regime"], "family": d["family"], "seed": d["seed"], "topology": int(idx),
                             "population": pop, "arm": arm, "n": s["n"], "VIO": s["VIO"], "COMP_ext": s["COMP_ext"],
                             "COMP_all": s["COMP_all"], "LOCAL": s["LOCAL"], "UNF": s["UNF"], "HOLD": s["HOLD"],
                             "COST": s["COST"], "TOL": s["TOL"], "n_violations": s["n_violations"],
                             "n_false_clears": s["RES"]["n_false_clears"], "n_clears": s["RES"]["n_clears"],
                             "comp_bits": b["comp_ext"], "vio_bits": b["violation"]})
    return rows
