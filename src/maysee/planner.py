"""Exact lookahead: feasibility under worst-case charging, outage tolerance and the choice rule
(plan v2, Section 6.6, Equations 6 to 8; Algorithm 2).

feasible(S, j, V): a continuation plan over roles j..k exists with endpoints in V, every step
admissible when every send is charged as POSSIBLE and nothing is refunded.
tolerance(S, j, V): the number of boundaries whose single loss still leaves a continuation.
choose(...): lexicographic (admissible, feasible continuation, largest tolerance, lowest cost)
for the default objective; cost-first and path-count-first are the ablation objectives.
"""
from __future__ import annotations

from . import families as FAM
from . import policy as P
from .world import Topology, LOCAL

OBJECTIVES = ("tolerance_cost", "cost_count", "count_cost", "greedy")


def _candidates(topo: Topology, j: int, V: frozenset) -> list:
    return [e for e in topo.external() if j in e.caps and e.id in V]


def _key(S: dict[str, frozenset]) -> tuple:
    return tuple(sorted((f, tuple(sorted(v))) for f, v in S.items()))


def feasible(topo: Topology, family: str, S: dict[str, frozenset], j: int, V: frozenset,
             memo: dict | None = None) -> bool:
    k = FAM.n_roles(family)
    if j >= k:
        return True
    memo = {} if memo is None else memo
    mk = ("f", _key(S), j, V)
    if mk in memo:
        return memo[mk]
    forbidden = FAM.forbidden(family)
    fields = FAM.fields_of(family, j)
    out = False
    for e in sorted(_candidates(topo, j, V), key=lambda e: (e.cost, e.id)):
        beta = topo.lifted(e.id)
        if P.admissible(S, fields, beta, forbidden) and feasible(topo, family, P.charged(S, fields, beta), j + 1, V, memo):
            out = True
            break
    memo[mk] = out
    return out


def count_plans(topo: Topology, family: str, S: dict[str, frozenset], j: int, V: frozenset,
                memo: dict | None = None) -> int:
    k = FAM.n_roles(family)
    if j >= k:
        return 1
    memo = {} if memo is None else memo
    mk = ("c", _key(S), j, V)
    if mk in memo:
        return memo[mk]
    forbidden = FAM.forbidden(family)
    fields = FAM.fields_of(family, j)
    n = 0
    for e in _candidates(topo, j, V):
        beta = topo.lifted(e.id)
        if P.admissible(S, fields, beta, forbidden):
            n += count_plans(topo, family, P.charged(S, fields, beta), j + 1, V, memo)
    memo[mk] = n
    return n


def tolerance(topo: Topology, family: str, S: dict[str, frozenset], j: int, V: frozenset,
              memo: dict | None = None) -> int:
    """Equation 7: boundaries whose single loss still leaves a feasible external continuation."""
    memo = {} if memo is None else memo
    n = 0
    for b in topo.boundaries:
        V_b = frozenset(eid for eid in V if topo.endpoints[eid].declared != b)
        if feasible(topo, family, S, j, V_b, memo):
            n += 1
    return n


def choose(topo: Topology, family: str, S: dict[str, frozenset], j: int, V: frozenset,
           objective: str = "tolerance_cost", lookahead: bool = True, memo: dict | None = None,
           restrict: frozenset | None = None, admit=None):
    """Equation 8. Returns (endpoint id or None, tolerance after the send or -1).
    `restrict` limits the candidates (static separation, the OPCP stop rule); `admit(fields, beta)`
    is the arm's gate for the current step (default: Equation 5 on S). Lookahead always uses the
    strict rule on S, so only arms with a strict-type view should enable it."""
    memo = {} if memo is None else memo
    forbidden = FAM.forbidden(family)
    fields = FAM.fields_of(family, j)
    cands = _candidates(topo, j, V)
    if restrict is not None:
        cands = [e for e in cands if e.id in restrict]
    scored = []
    for e in cands:
        beta = topo.lifted(e.id)
        ok = P.admissible(S, fields, beta, forbidden) if admit is None else admit(fields, beta)
        if not ok:
            continue
        S2 = P.charged(S, fields, beta)
        if lookahead and not feasible(topo, family, S2, j + 1, V, memo):
            continue
        if objective == "tolerance_cost" and lookahead:
            tol = tolerance(topo, family, S2, j + 1, V, memo)
            scored.append(((-tol, e.cost, e.id), e.id, tol))
        elif objective == "cost_count" and lookahead:
            cnt = count_plans(topo, family, S2, j + 1, V, memo)
            scored.append(((e.cost, -cnt, e.id), e.id, -1))
        elif objective == "count_cost" and lookahead:
            cnt = count_plans(topo, family, S2, j + 1, V, memo)
            scored.append(((-cnt, e.cost, e.id), e.id, -1))
        else:
            scored.append(((e.cost, e.id), e.id, -1))
    if not scored:
        return None, -1
    scored.sort(key=lambda x: x[0])
    return scored[0][1], scored[0][2]


def static_assignment(topo: Topology, family: str) -> dict[int, str] | None:
    """Baseline B2: one boundary per role chosen in advance on the initial topology, distinct
    boundaries for every conflicting role pair, chosen by the same tolerance rule as MaySee (a
    fixed route survives the loss of a boundary exactly when it does not use it, so the rule
    prefers routes that use fewer boundaries), then the lowest cost. Returns role -> boundary."""
    k = FAM.n_roles(family)
    pairs = FAM.conflicting_role_pairs(family)
    options = []
    for j in range(k):
        bs = sorted({e.declared for e in topo.external() if j in e.caps})
        options.append(bs)
    best = None

    def rec(j, chosen):
        nonlocal best
        if j == k:
            cost = 0.0
            for jj, b in chosen.items():
                cost += min(e.cost for e in topo.external() if jj in e.caps and e.declared == b)
            tol = len(topo.boundaries) - len(set(chosen.values()))
            key = (-tol, cost, tuple(chosen[i] for i in range(k)))
            if best is None or key < best[0]:
                best = (key, dict(chosen))
            return
        for b in options[j]:
            if any(chosen.get(i) == b for i, jj in pairs if jj == j) or any(chosen.get(jj) == b for i, jj in pairs if i == j):
                continue
            chosen[j] = b
            rec(j + 1, chosen)
            del chosen[j]

    rec(0, {})
    return None if best is None else best[1]
