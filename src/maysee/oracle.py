"""Gate G0 machinery (plan v2, Section 9.3): exact checks of Propositions 1, 1b and 2 on tiny
instances, a ledger-level fuzz of soundness, and the two fixtures from the technical review.

1. Enumeration of delivery worlds. Histories of single-field attempts over three boundaries, with a
   known or unknown destination and an observed status OK, PRE (proven pre-send failure) or ?
   (unknown outcome). Every world consistent with the history is enumerated (each ? received or
   not; each unknown destination at any one boundary). For every proposed payload and destination
   from every universally safe history, three decisions must agree: the gate on possible-observer
   sets (Equation 5), the transposed recipient view, and the world oracle (safe in every consistent
   world after the send). Agreement on rejections is Proposition 1b (a violating consistent world
   exists); agreement on admissions is Proposition 1 on these instances.
2. A mutually exclusive receipt pattern, which the dispatcher's model never produces, showing the
   documented limit: the union representation rejects a send that is in fact safe.
3. A fuzz of random attempt-and-resolution traces on suite topologies: T inside S after every event
   for the strict rules.
4. Tiny topologies for Proposition 2: every assignment of eligible boundaries to roles, no outages,
   every send succeeds; MaySee completes externally whenever a feasible plan exists at the start.
5. The review's counterexample to the old completion floor, and the review's "more paths, less
   resilience" fixture.
"""
from __future__ import annotations

from itertools import combinations, product

import numpy as np

from . import config as C
from . import families as FAM
from . import planner as PL
from . import policy as P
from .dispatcher import Engine
from .arms import spec as arm_spec
from .faults import FaultSchedule
from .ledger import Ledger, CLEARED
from .world import Endpoint, Topology, LOCAL, rng_for

BOUNDS = ("A", "B", "C")
UNKNOWN_DEST = "?"


# ----------------------------------------------------------------------------- 1. enumeration
def _worlds(history):
    """Every consistent world: boundary -> set of fields actually received."""
    choices = []
    for f, dest, st in history:
        if st == "PRE":
            choices.append([None])
        else:
            places = list(BOUNDS) if dest == UNKNOWN_DEST else [dest]
            opts = places[:] + ([None] if st == "?" else [])
            choices.append(opts)
    for pick in product(*choices):
        w = {b: set() for b in BOUNDS}
        for (f, dest, st), where in zip(history, pick):
            if where is not None:
                w[where].add(f)
        yield w


def _possible(history):
    S = {}
    for f, dest, st in history:
        if st == "PRE":
            continue
        S.setdefault(f, set()).update(BOUNDS if dest == UNKNOWN_DEST else {dest})
    return {f: frozenset(v) for f, v in S.items()}


def _recipient(history):
    H = {}
    for f, dest, st in history:
        if st == "PRE":
            continue
        for b in (BOUNDS if dest == UNKNOWN_DEST else (dest,)):
            H.setdefault(b, set()).add(f)
    return {b: frozenset(v) for b, v in H.items()}


def enumerate_worlds(fields=("x", "y", "z"), forbidden=(frozenset("xy"),), max_len: int = 3) -> dict:
    payloads = [frozenset(p) for n in range(1, len(fields) + 1) for p in combinations(fields, n)]
    dests = list(BOUNDS) + [UNKNOWN_DEST]
    alphabet = list(product(fields, dests, ("OK", "?", "PRE")))
    stats = {"histories": 0, "safe_histories": 0, "decisions": 0, "admitted": 0, "rejected": 0,
             "witnesses": 0, "disagree_gate_oracle": 0, "disagree_gate_H": 0, "max_len": max_len,
             "forbidden": [sorted(phi) for phi in forbidden]}
    for length in range(max_len + 1):
        for h in product(alphabet, repeat=length):
            stats["histories"] += 1
            worlds = list(_worlds(h))
            if any(any(phi <= w[b] for phi in forbidden) for w in worlds for b in BOUNDS):
                continue
            stats["safe_histories"] += 1
            S = _possible(h)
            H = _recipient(h)
            for payload in payloads:
                for d in dests:
                    beta = frozenset(BOUNDS) if d == UNKNOWN_DEST else frozenset({d})
                    gate = P.admissible(S, payload, beta, list(forbidden))
                    viaH = P.admissible_H(H, payload, beta, list(forbidden))
                    targets = BOUNDS if d == UNKNOWN_DEST else (d,)
                    witness = any(any(phi <= (w[b] | payload) for phi in forbidden)
                                  for w in worlds for b in targets)
                    oracle = not witness
                    stats["decisions"] += 1
                    stats["admitted"] += int(gate)
                    stats["rejected"] += int(not gate)
                    stats["witnesses"] += int((not gate) and witness)
                    stats["disagree_gate_oracle"] += int(gate != oracle)
                    stats["disagree_gate_H"] += int(gate != viaH)
    stats["agree"] = stats["disagree_gate_oracle"] == 0 and stats["disagree_gate_H"] == 0
    stats["necessity_holds"] = stats["witnesses"] == stats["rejected"]
    return stats


# ----------------------------------------------------------------------------- 2. the documented limit
def exclusive_receipt_limit() -> dict:
    """x and y each possibly at A, but at most one of the two was received (exclusive receipts).
    The union representation charges both and rejects z to A; the exclusive worlds are all safe."""
    triple = [frozenset("xyz")]
    S = {"x": frozenset({"A"}), "y": frozenset({"A"})}
    gate = P.admissible(S, frozenset({"z"}), frozenset({"A"}), triple)
    exclusive_worlds = [{"x"}, {"y"}, set()]
    safe_in_fact = all(not (triple[0] <= (w | {"z"})) for w in exclusive_worlds)
    return {"gate_admits": gate, "safe_in_fact": safe_in_fact, "union_is_conservative": (not gate) and safe_in_fact}


# ----------------------------------------------------------------------------- 3. fuzz of soundness
def fuzz_soundness(n_traces: int = 20000, seed: int = 0, regime: str = C.PRIMARY_REGIME) -> dict:
    """Random reservations, outcomes and resolution events on suite topologies; T inside S after every
    event under the strict rules (clears only on FAILPRE; late replies and lookups only confirm)."""
    from . import suite
    rng = np.random.default_rng(seed)
    topos = [suite.topology(regime, fam, C.SEEDS_DEV[0], i) for fam in C.FAMILIES for i in range(3)]
    events = 0
    violations = 0
    for n in range(n_traces):
        topo = topos[n % len(topos)]
        fam = topo.family
        L = Ledger(topo)
        k = FAM.n_roles(fam)
        for step in range(int(rng.integers(1, 9))):
            j = int(rng.integers(k))
            cands = [e.id for e in topo.by_role(j)] + [LOCAL]
            eid = cands[int(rng.integers(len(cands)))]
            if rng.random() < 0.15:
                topo.endpoints[eid].unknown = True if eid != LOCAL else False
            a = L.reserve(j, FAM.fields_of(fam, j), eid, step, f"{j}:{eid}")
            events += 1
            if not _sound(L):
                violations += 1
            u = rng.random()
            if u < 0.6:
                draw = {"signal": "reply", "received": True, "late": False, "G": 1.0}
            elif u < 0.75:
                draw = {"signal": "connection_refused", "received": False, "late": False, "G": 1.0}
            else:
                draw = {"signal": "read_timeout", "received": bool(rng.random() < 0.5),
                        "late": bool(rng.random() < 0.3), "G": float(rng.uniform(0, 4))}
            L.record_outcome(a, draw)
            events += 1
            if not _sound(L):
                violations += 1
            for b in L.open_attempts():
                if b.late and rng.random() < 0.5:
                    L.confirm(b, "late_reply", result=True)
                elif b.received and rng.random() < 0.3:
                    L.confirm(b, "lookup", result=True)
                events += 1
                if not _sound(L):
                    violations += 1
        for e in topo.endpoints.values():
            e.unknown = False
    return {"traces": n_traces, "events": events, "violations_of_T_in_S": violations}


def _sound(L: Ledger) -> bool:
    S = L.possible()
    T = L.truth()
    return all(set(v) - {LOCAL} <= set(S.get(f, frozenset())) for f, v in T.items())


# ----------------------------------------------------------------------------- 4. tiny topologies
def tiny_topology(family: str, eligible: list[frozenset], costs: dict | None = None,
                  regime: str = "B3_short_none", tid: str = "tiny") -> Topology:
    """One endpoint per (role, eligible boundary); boundaries A, B, C; optional cost table keyed by
    (role, boundary)."""
    topo = Topology(tid, family, regime, list(BOUNDS), {}, {}, 0.0, "none")
    for j, bs in enumerate(eligible):
        for b in sorted(bs):
            eid = f"r{j}{b}"
            cost = float((costs or {}).get((j, b), 1.0))
            topo.endpoints[eid] = Endpoint(eid, b, b, frozenset({j}), cost, False)
    topo.endpoints[LOCAL] = Endpoint(LOCAL, LOCAL, LOCAL, frozenset(range(FAM.n_roles(family))), C.LOCAL_COST, False)
    return topo


def _quiet_schedule(topo: Topology) -> FaultSchedule:
    return FaultSchedule(topo, 0, 0, "nominal", C.T_DEADLINE[topo.family] + C.HOLD_BUDGET + 2, p_out=0.0, p_fail=0.0)


def proposition2_exhaustive(families=("W1", "W2", "W3")) -> dict:
    out = {}
    subsets = [frozenset(s) for n in range(1, 4) for s in combinations(BOUNDS, n)]
    for fam in families:
        k = FAM.n_roles(fam)
        n_inst = feasible = completed = violations = local_when_infeasible = 0
        for elig in product(subsets, repeat=k):
            topo = tiny_topology(fam, list(elig))
            V = frozenset(e.id for e in topo.external())
            is_feas = PL.feasible(topo, fam, {}, 0, V)
            run = Engine(arm_spec("MS"), topo, _quiet_schedule(topo), fam).run(0)
            n_inst += 1
            feasible += int(is_feas)
            completed += int(is_feas and run["comp_ext"])
            violations += int(run["violation"])
            local_when_infeasible += int((not is_feas) and run["outcome"] != "EXTERNAL")
        out[fam] = {"instances": n_inst, "feasible": feasible, "completed_when_feasible": completed,
                    "violations": violations, "not_external_when_infeasible": local_when_infeasible,
                    "holds": completed == feasible and violations == 0
                             and local_when_infeasible == n_inst - feasible}
    return out


# ----------------------------------------------------------------------------- 5. review fixtures
def review_counterexample() -> dict:
    """W1 with eight endpoints (review, Section 3): ID at A or B, CV at A or B, the report at A or C;
    A is cheaper for ID; B is down from step 1 to the deadline; every send succeeds."""
    topo = Topology("review_cx", "W1", "B3_short_none", list(BOUNDS), {}, {}, 0.0, "none")
    rows = [("A1", "A", 0, 1.0), ("B1", "B", 0, 2.0), ("A4", "A", 0, 2.0), ("B3", "B", 0, 3.0),
            ("A2", "A", 1, 1.0), ("B2", "B", 1, 1.0), ("A3", "A", 2, 2.0), ("C1", "C", 2, 1.0)]
    for eid, b, j, cost in rows:
        topo.endpoints[eid] = Endpoint(eid, b, b, frozenset({j}), cost, False)
    topo.endpoints[LOCAL] = Endpoint(LOCAL, LOCAL, LOCAL, frozenset(range(3)), C.LOCAL_COST, False)

    def sched():
        s = _quiet_schedule(topo)
        s.outage["B"][1:] = True
        return s

    ms = Engine(arm_spec("MS"), topo, sched(), "W1").run(0)
    b2 = Engine(arm_spec("B2"), topo, sched(), "W1").run(0)
    # the review's fixed route B1, A2, C1 sent step by step under the same schedule
    s = sched()
    L = Ledger(topo)
    fixed_ok = True
    for t, (j, eid) in enumerate([(0, "B1"), (1, "A2"), (2, "C1")]):
        if not s.available(eid, t):
            fixed_ok = False
            break
        S = L.possible()
        if not P.admissible(S, FAM.fields_of("W1", j), topo.lifted(eid), FAM.forbidden("W1")):
            fixed_ok = False
            break
        a = L.reserve(j, FAM.fields_of("W1", j), eid, t, f"{j}:{eid}")
        L.record_outcome(a, s.draw(0, j, 0, eid, t))
    fixed_ok = fixed_ok and not P.truth_violation(L.truth(), FAM.forbidden("W1"))
    V0 = frozenset(e.id for e in topo.external())
    tol = {eid: PL.tolerance(topo, "W1", P.charged({}, FAM.fields_of("W1", 0), topo.lifted(eid)), 1, V0)
           for eid in ("A1", "B1")}
    return {"ms_first_choice": ms["decisions"][0][1], "ms_outcome": ms["outcome"], "ms_violation": ms["violation"],
            "fixed_route_B1_A2_C1_finishes": fixed_ok, "b2_static_map": PL.static_assignment(topo, "W1"),
            "b2_outcome": b2["outcome"], "tolerance_after_id": tol,
            "reproduces": ms["outcome"] != "EXTERNAL" and fixed_ok and not ms["violation"]}


def review_paths_fixture() -> dict:
    """ID at A or B; four CV services at A, one at B, one at C; reports at A and C (review, Section 3).
    ID at A survives three single outages with three paths; ID at B survives one with five."""
    topo = Topology("review_paths", "W1", "B3_short_none", list(BOUNDS), {}, {}, 0.0, "none")
    rows = [("iA", "A", 0, 1.0), ("iB", "B", 0, 1.0),
            ("cA1", "A", 1, 1.0), ("cA2", "A", 1, 1.0), ("cA3", "A", 1, 1.0), ("cA4", "A", 1, 1.0),
            ("cB", "B", 1, 1.0), ("cC", "C", 1, 1.0), ("rA", "A", 2, 1.0), ("rC", "C", 2, 1.0)]
    for eid, b, j, cost in rows:
        topo.endpoints[eid] = Endpoint(eid, b, b, frozenset({j}), cost, False)
    topo.endpoints[LOCAL] = Endpoint(LOCAL, LOCAL, LOCAL, frozenset(range(3)), C.LOCAL_COST, False)
    V = frozenset(e.id for e in topo.external())
    pick_tol, tol = PL.choose(topo, "W1", {}, 0, V, "tolerance_cost", True, {})
    pick_cnt, _ = PL.choose(topo, "W1", {}, 0, V, "count_cost", True, {})
    detail = {}
    for eid in ("iA", "iB"):
        S1 = P.charged({}, FAM.fields_of("W1", 0), topo.lifted(eid))
        detail[eid] = {"paths": PL.count_plans(topo, "W1", S1, 1, V, {}), "tolerance": PL.tolerance(topo, "W1", S1, 1, V, {})}
    return {"tolerance_first_picks": pick_tol, "count_first_picks": pick_cnt, "detail": detail,
            "as_expected": pick_tol == "iA" and pick_cnt == "iB"}
