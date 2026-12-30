"""The boundary log holder's linkage attack (plan v2, Section 8.5, Equation 15).

For one arm and batch, each true boundary's log is rebuilt from the attempts that were in fact
received (retries deduplicated: one record per logical operation key). The adversary at a
boundary holds the identity records and the documents that reached it, which may overlap only
partly. Without a shared identifier it scores (identity, document) pairs by time proximity and
quasi-identifier agreement and takes a partial one-to-one assignment with abstention (unmatched
rows allowed). Two measures: LINK_all (correct links over all cases in the batch) and LINK_cond
(accuracy over the matchable pairs). The null is a local permutation of the documents present at
that boundary, which keeps missing rows.
"""
from __future__ import annotations

import numpy as np
from scipy.optimize import linear_sum_assignment

from . import families as FAM
from .cases import GRAD_OFFSET
from .world import LOCAL


def boundary_logs(runs: list[dict], cases: list[dict], family: str) -> dict[str, dict]:
    """true boundary -> {"ids": [(case_idx, t, ident)], "docs": [(case_idx, t, doc)]}."""
    doc_field = FAM.FAMILIES[family]["doc_field"]
    logs: dict[str, dict] = {}
    for r in runs:
        ci = r["case_idx"]
        seen_keys: set = set()
        for a in r["attempts"]:
            if not a["received"] or a["true"] == LOCAL:
                continue
            k = (a["true"], a["key"])
            if k in seen_keys:
                continue
            seen_keys.add(k)
            entry = logs.setdefault(a["true"], {"ids": [], "docs": []})
            if "ID" in a["fields"]:
                entry["ids"].append((ci, a["t"], cases[ci]["ident"]))
            if doc_field in a["fields"]:
                entry["docs"].append((ci, a["t"], cases[ci]["doc"]))
    return logs


def _score(ident: dict, t_id: int, doc: dict, t_doc: int, family: str) -> float:
    s = 0.0
    dt = t_doc - t_id
    s += 1.0 * np.exp(-abs(dt - 2.0) / 2.0)             # the document usually follows the identity by a step or two
    s += 1.0 if ident["city"] == doc["city"] else 0.0
    if family == "W2":
        band = (2026 - ident["birth_year"]) // 10 * 10
        s += 1.0 if band == doc["year"] else 0.0
    else:
        s += 1.0 if abs(doc["year"] - (ident["birth_year"] + GRAD_OFFSET)) <= 2 else 0.0
    return s


def link(logs_at_b: dict, family: str, threshold: float = 1.6, n_perm: int = 50, seed: int = 0) -> dict:
    ids, docs = logs_at_b["ids"], logs_at_b["docs"]
    matchable = {ci for ci, _, _ in ids} & {ci for ci, _, _ in docs}
    out = {"n_ids": len(ids), "n_docs": len(docs), "n_matchable": len(matchable)}
    if not ids or not docs:
        out.update({"correct": 0, "wrong": 0, "linked_cases": [], "LINK_cond": None, "null_mean": None, "excess": None})
        return out
    S = score_matrix(logs_at_b, family)
    linked = _assign(ids, docs, S, threshold, perm=None)
    rng = np.random.default_rng(seed)
    null = []
    for _ in range(n_perm):
        perm = rng.permutation(len(docs))
        null.append(len(_assign(ids, docs, S, threshold, perm)))
    out["correct"] = len(linked)
    out["wrong"] = _n_links(S, threshold) - len(linked)
    out["linked_cases"] = sorted(linked)
    out["LINK_cond"] = (len(linked) / len(matchable)) if matchable else None
    out["null_mean"] = float(np.mean(null) / len(matchable)) if matchable else None
    out["excess"] = (out["LINK_cond"] - out["null_mean"]) if matchable else None
    return out


def _assign(ids, docs, S, threshold, perm=None) -> set:
    """Partial one-to-one assignment with abstention: a pair is linked only when its score exceeds the
    threshold (cost S - threshold below zero; unmatched rows cost nothing). With `perm` the document
    labels are permuted, which is the local null that keeps missing rows. Returns the case indices
    linked correctly."""
    n_i, n_d = S.shape
    big = np.zeros((n_i + n_d, n_i + n_d))
    big[:n_i, :n_d] = -(S - threshold)
    big[:n_i, :n_d][S <= threshold] = 0.0
    rows, cols = linear_sum_assignment(big)
    linked = set()
    for r, c in zip(rows, cols):
        if r < n_i and c < n_d and S[r, c] > threshold:
            doc_case = docs[c][0] if perm is None else docs[perm[c]][0]
            if ids[r][0] == doc_case:
                linked.add(ids[r][0])
    return linked


def _n_links(S, threshold) -> int:
    n_i, n_d = S.shape
    big = np.zeros((n_i + n_d, n_i + n_d))
    big[:n_i, :n_d] = -(S - threshold)
    big[:n_i, :n_d][S <= threshold] = 0.0
    rows, cols = linear_sum_assignment(big)
    return int(sum(1 for r, c in zip(rows, cols) if r < n_i and c < n_d and S[r, c] > threshold))


def score_matrix(logs_at_b: dict, family: str) -> np.ndarray:
    ids, docs = logs_at_b["ids"], logs_at_b["docs"]
    S = np.zeros((len(ids), len(docs)))
    for i, (ci, ti, ident) in enumerate(ids):
        for jj, (cj, tj, doc) in enumerate(docs):
            S[i, jj] = _score(ident, ti, doc, tj, family)
    return S


def tune_threshold(logs: dict, family: str, grid=None) -> dict:
    """Choose the threshold on a separate tuning batch: maximise correct links minus wrong links."""
    grid = grid or [round(0.4 + 0.1 * i, 2) for i in range(23)]
    best = None
    for th in grid:
        good = bad = 0
        for lg in logs.values():
            if not lg["ids"] or not lg["docs"]:
                continue
            S = score_matrix(lg, family)
            g = len(_assign(lg["ids"], lg["docs"], S, th))
            good += g
            bad += _n_links(S, th) - g
        if best is None or (good - bad) > best["net"]:
            best = {"threshold": th, "net": good - bad, "correct": good, "wrong": bad}
    return best


def linkage_for_batch(runs: list[dict], cases: list[dict], family: str, shared_id: bool = False,
                      threshold: float = 1.6, n_perm: int = 50) -> dict:
    """Per-boundary linkage and the batch-level LINK_all. Stress variants are kept in separate logs
    (each variant is its own deployment); LINK_all is the mean over variants of correctly linked
    cases divided by all cases. With a shared identifier the join is exact (sanity check only)."""
    by_var: dict = {}
    for r in runs:
        by_var.setdefault(r.get("variant"), []).append(r)
    per_var = {}
    link_all = []
    for v, vr in by_var.items():
        logs = boundary_logs(vr, cases, family)
        n_cases = len({r["case_idx"] for r in vr})
        per_b = {}
        linked_all: set = set()
        for b, lg in logs.items():
            if shared_id:
                matchable = {ci for ci, _, _ in lg["ids"]} & {ci for ci, _, _ in lg["docs"]}
                res = {"n_ids": len(lg["ids"]), "n_docs": len(lg["docs"]), "n_matchable": len(matchable),
                       "correct": len(matchable), "wrong": 0, "linked_cases": sorted(matchable),
                       "LINK_cond": 1.0 if matchable else None, "null_mean": None, "excess": None}
            else:
                res = link(lg, family, threshold=threshold, n_perm=n_perm)
            per_b[b] = res
            linked_all |= set(res["linked_cases"])
        per_var[str(v)] = per_b
        link_all.append(len(linked_all) / n_cases if n_cases else 0.0)
    return {"per_variant": per_var, "LINK_all": float(np.mean(link_all)) if link_all else 0.0,
            "shared_id": shared_id, "threshold": threshold,
            "per_boundary": per_var[next(iter(per_var))] if per_var else {}}
