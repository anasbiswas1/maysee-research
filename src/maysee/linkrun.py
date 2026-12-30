"""Sharded linkage evaluation (plan v2, Section 8.5, claim C10): every chosen arm's boundary logs are
rebuilt from true receipts and attacked with and without a shared case identifier. Shards are stored
on Drive so an interrupted run resumes.
"""
from __future__ import annotations

import json
import multiprocessing as mp
import os
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

from . import arms
from . import attacker as AT
from . import config as C
from . import suite


def shard_path(tag: str, regime: str, family: str, seed: int) -> Path:
    return C.CACHE / tag / f"{regime}_{family}_s{seed}.json"


def run_link_shard(tag: str, regime: str, family: str, seed: int, arm_names: list[str], thresholds: dict,
                   topologies: list[int], populations=C.POPULATIONS, w_set: float | None = None) -> str:
    p = shard_path(tag, regime, family, seed)
    if p.exists():
        return str(p)
    cs = suite.load_cases(family, seed, 0)
    out = {"regime": regime, "family": family, "seed": seed, "rows": []}
    for name in arm_names:
        sp = arms.spec(name, w_set)
        for pop in populations:
            for idx in topologies:
                cs = suite.load_cases(family, seed, idx)
                r = suite.run_batch(sp, regime, family, seed, idx, pop)
                no_id = AT.linkage_for_batch(r["runs"], cs, family, False, threshold=thresholds[family])
                with_id = AT.linkage_for_batch(r["runs"], cs, family, True)
                pooled = {"matchable": 0, "correct": 0, "wrong": 0, "null_correct": 0.0}
                for pv in no_id["per_variant"].values():
                    for v in pv.values():
                        if v["n_matchable"]:
                            pooled["matchable"] += v["n_matchable"]
                            pooled["correct"] += v["correct"]
                            pooled["wrong"] += v["wrong"]
                            pooled["null_correct"] += (v["null_mean"] or 0.0) * v["n_matchable"]
                out["rows"].append({"arm": name, "population": pop, "topology": idx, "VIO": r["summary"]["VIO"],
                                    "n_violations": r["summary"]["n_violations"], "n": r["summary"]["n"],
                                    "LINK_all_no_id": no_id["LINK_all"], "LINK_all_shared_id": with_id["LINK_all"],
                                    **{f"pooled_{k}": v for k, v in pooled.items()}})
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(out))
    os.replace(tmp, p)
    return str(p)


def _job(a):
    return run_link_shard(*a)


def run_all(tag: str, seeds_topologies: dict, arm_names: list[str], thresholds: dict, regimes, families=C.FAMILIES,
            workers: int | None = None, log=print, w_set: float | None = None) -> list[str]:
    jobs = [(tag, rg, fam, s, list(arm_names), thresholds, list(tops), C.POPULATIONS, w_set)
            for s, tops in seeds_topologies.items() for rg in regimes for fam in families]
    todo = [j for j in jobs if not shard_path(j[0], j[1], j[2], j[3]).exists()]
    log(f"{len(jobs)} shards, {len(jobs) - len(todo)} already in the store, {len(todo)} to run")
    workers = workers or max(1, os.cpu_count() or 1)
    done = 0
    with ProcessPoolExecutor(max_workers=workers, mp_context=mp.get_context("fork")) as ex:
        futs = [ex.submit(_job, j) for j in todo]
        for f in as_completed(futs):
            f.result()
            done += 1
            if done % 6 == 0 or done == len(todo):
                log(f"  done {done}/{len(todo)}")
    return [str(shard_path(j[0], j[1], j[2], j[3])) for j in jobs]


def load_rows(paths: list[str]) -> list[dict]:
    rows = []
    for p in paths:
        d = json.loads(Path(p).read_text())
        for r in d["rows"]:
            rows.append({"regime": d["regime"], "family": d["family"], "seed": d["seed"], **r})
    return rows
