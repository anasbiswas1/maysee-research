"""Tests that must pass before anything else runs (plan v2, Section 9.3, gate G0 inputs)."""
from __future__ import annotations

import numpy as np
import pytest

from maysee import arms
from maysee import attacker as AT
from maysee import config as C
from maysee import evidence as EV
from maysee import families as FAM
from maysee import ltt
from maysee import planner as PL
from maysee import policy as P
from maysee import suite
from maysee import world as W
from maysee.ledger import Ledger, POSSIBLE, CONFIRMED, CLEARED

PAIR = [frozenset({"ID", "CV"})]
TRIPLE = [frozenset({"x", "y", "z"})]
A, B, Cb = frozenset({"A"}), frozenset({"B"}), frozenset({"C"})
ALL = frozenset({"A", "B", "C"})


# ----------------------------------------------------------------------------- evidence
def test_failure_classes():
    for s in EV.FAILPRE_SIGNALS:
        assert EV.classify(s) == EV.FAILPRE
    for s in EV.UNKNOWN_SIGNALS:
        assert EV.classify(s) == EV.UNKNOWN
    assert EV.classify("reply") == EV.OK
    assert EV.EARLY_DATA_DISABLED and EV.RESERVE_BEFORE_WRITE
    with pytest.raises(ValueError):
        EV.classify("something_else")


# ----------------------------------------------------------------------------- the gate (Equation 5)
def test_gate_pair_examples():
    S = {"ID": A}
    assert P.admissible(S, frozenset({"CV"}), B, PAIR)
    assert not P.admissible(S, frozenset({"CV"}), A, PAIR)
    assert not P.admissible(S, frozenset({"CV"}), ALL, PAIR)          # unknown ownership
    assert not P.admissible({}, frozenset({"ID", "CV"}), B, PAIR)     # both fields in one payload
    assert P.admissible({}, frozenset({"CV"}), ALL, PAIR)             # nothing charged yet
    assert P.admissible({"ID": A, "CV": B}, frozenset({"ID"}), A, PAIR)


def test_gate_triple_unknown_destination():
    # x at A and y at B: the intersection over the other fields is empty, so z may go anywhere
    assert P.admissible({"x": A, "y": B}, frozenset({"z"}), ALL, TRIPLE)
    # x and y both possible at A: z must not reach A
    assert not P.admissible({"x": A, "y": A}, frozenset({"z"}), A, TRIPLE)
    assert P.admissible({"x": A, "y": A}, frozenset({"z"}), B, TRIPLE)


def test_recipient_view_equivalence_random():
    rng = np.random.default_rng(0)
    fields = ["ID", "CV", "SCORE"]
    bounds = ["A", "B", "C"]
    for _ in range(3000):
        S = {}
        H = {}
        for f in fields:
            bs = frozenset(b for b in bounds if rng.random() < 0.4)
            S[f] = bs
            for b in bs:
                H.setdefault(b, set()).add(f)
        H = {b: frozenset(v) for b, v in H.items()}
        if P.violates(S, PAIR):
            continue
        payload = frozenset(f for f in fields if rng.random() < 0.5) or frozenset({"CV"})
        beta = frozenset(b for b in bounds if rng.random() < 0.5) or ALL
        assert P.admissible(S, payload, beta, PAIR) == P.admissible_H(H, payload, beta, PAIR)


# ----------------------------------------------------------------------------- ledger
def _topo():
    return suite.topology("B4_long_all", "W1", 11, 0)


def test_reservation_is_charged_before_outcome():
    topo = _topo()
    L = Ledger(topo)
    e = topo.by_role(0)[0]
    a = L.reserve(0, frozenset({"ID"}), e.id, 0, "0:" + e.id)
    assert a.status == POSSIBLE
    assert e.declared in L.possible()["ID"]
    L.record_outcome(a, {"signal": "connection_refused", "received": False, "late": False, "G": 1.0})
    assert a.status == CLEARED and "ID" not in L.possible()
    b = L.reserve(0, frozenset({"ID"}), e.id, 1, "0:" + e.id)
    L.record_outcome(b, {"signal": "read_timeout", "received": True, "late": False, "G": 1.0})
    assert b.status == POSSIBLE and L.truth()["ID"] == frozenset({e.true})
    assert L.truth()["ID"] <= L.possible()["ID"]


def test_unknown_endpoint_lifts_to_every_boundary():
    topo = _topo()
    e = topo.by_role(1)[0]
    e.unknown = True
    assert topo.lifted(e.id) == frozenset(topo.boundaries)
    e.unknown = False


# ----------------------------------------------------------------------------- planner
def test_static_assignment_separates_conflicting_roles():
    for fam in C.FAMILIES:
        for idx in range(3):
            topo = suite.topology("B4_long_all", fam, 11, idx)
            m = PL.static_assignment(topo, fam)
            assert m is not None
            for i, j in FAM.conflicting_role_pairs(fam):
                assert m[i] != m[j]


def test_tolerance_never_exceeds_boundaries():
    topo = _topo()
    V = frozenset(e.id for e in topo.external())
    tol = PL.tolerance(topo, "W1", {}, 0, V)
    assert 0 <= tol <= len(topo.boundaries)
    assert PL.feasible(topo, "W1", {}, 0, V)


def test_fixed_availability_completion():
    """Proposition 2: no outages, every send succeeds, feasible at the start: MaySee completes."""
    for regime in ("B3_long_all", "B4_long_all"):
        for fam in C.FAMILIES:
            r = suite.run_batch(arms.spec("MS"), regime, fam, 11, 0, "nominal", p_out=0.0, p_fail=0.0, n_cases=10)
            topo = suite.topology(regime, fam, 11, 0)
            V = frozenset(e.id for e in topo.external())
            if PL.feasible(topo, fam, {}, 0, V):
                assert all(run["comp_ext"] for run in r["runs"])


# ----------------------------------------------------------------------------- engine
def test_soundness_and_safety_on_faulty_runs():
    for arm in ("MS", "F000", "F010", "B6", "LEDGER", "B4b"):
        for pop in ("nominal", "stress"):
            r = suite.run_batch(arms.spec(arm), "B3_long_all", "W1", 12, 1, pop, n_cases=30)
            for run in r["runs"]:
                assert run["sound"]
                assert not run["violation"]


def test_blind_spot_reproduces_on_history_forwarding():
    r = suite.run_batch(arms.spec("B1"), "B4_long_all", "W1", 11, 0, "stress", n_cases=10)
    assert all(run["violation"] for run in r["runs"] if run["comp_ext"])


def test_ledger_control_matches_maysee():
    for idx in range(2):
        a = suite.run_batch(arms.spec("MS"), "B4_long_all", "W1", 11, idx, "stress", n_cases=25)
        b = suite.run_batch(arms.spec("LEDGER"), "B4_long_all", "W1", 11, idx, "stress", n_cases=25)
        for ra, rb in zip(a["runs"], b["runs"]):
            assert ra["decisions"] == rb["decisions"]


def test_schedule_is_common_random_numbers():
    topo = _topo()
    s1 = suite.schedule(topo, 11, 0, "nominal")
    s2 = suite.schedule(topo, 11, 0, "nominal")
    e = topo.by_role(0)[0].id
    for ci in range(5):
        assert s1.draw(ci, 0, 0, e, 0) == s2.draw(ci, 0, 0, e, 0)
    st = suite.schedule(topo, 11, 0, "stress")
    assert st.draw(0, 0, 0, e, 0, "V1")["received"] is False
    assert EV.classify(st.draw(0, 0, 0, e, 0, "V1")["signal"]) == EV.FAILPRE
    d2, d3 = st.draw(0, 0, 0, e, 0, "V2"), st.draw(0, 0, 0, e, 0, "V3")
    assert d2["received"] and not d3["received"] and EV.classify(d2["signal"]) == EV.classify(d3["signal"]) == EV.UNKNOWN


# ----------------------------------------------------------------------------- Learn then Test
def test_ltt_minimum_units_and_selection():
    assert ltt.min_n_zero_loss(0.05, 0.10) == 45
    assert ltt.min_n_zero_loss(0.01, 0.10) == 230
    losses = {10.0: [0] * 60, 8.0: [1] + [0] * 59, 6.0: [0] * 60}
    res = ltt.select_window(losses, [10.0, 8.0, 6.0], 0.05, 0.10)
    assert res["w_star"] == 10.0 and len(res["trace"]) == 2          # stops without looking at window 6
    assert ltt.select_window({10.0: [0] * 44}, [10.0], 0.05, 0.10)["disabled"]


# ----------------------------------------------------------------------------- attacker
def test_attacker_links_with_shared_identifier():
    r = suite.run_batch(arms.spec("B1"), "B4_long_all", "W1", 11, 0, "nominal", n_cases=20)
    cs = suite.load_cases("W1", 11, 0)
    res = AT.linkage_for_batch(r["runs"], cs, "W1", shared_id=True)
    assert res["LINK_all"] > 0.9
    res2 = AT.linkage_for_batch(r["runs"], cs, "W1", shared_id=False)
    assert 0.0 <= res2["LINK_all"] <= 1.0
    safe = suite.run_batch(arms.spec("MS"), "B4_long_all", "W1", 11, 0, "nominal", n_cases=20)
    assert AT.linkage_for_batch(safe["runs"], cs, "W1", shared_id=True)["LINK_all"] == 0.0
    assert AT.linkage_for_batch(safe["runs"], cs, "W1", shared_id=False)["LINK_all"] == 0.0


def test_topology_scarcity_rule():
    for regime in ("B3_long_all", "B4_short_none"):
        for fam in C.FAMILIES:
            topo = suite.topology(regime, fam, 11, 2)
            last = FAM.report_role(fam)
            served = topo.by_role(last)
            assert len(served) == 2 and len({e.declared for e in served}) == 2
            for j in range(FAM.n_roles(fam)):
                assert len({e.declared for e in topo.by_role(j)}) >= 2


# ----------------------------------------------------------------------------- gate G0 machinery
def test_oracle_enumeration_small():
    from maysee import oracle as O
    for phi in (frozenset("xy"), frozenset("xyz")):
        r = O.enumerate_worlds(forbidden=(phi,), max_len=2)
        assert r["agree"] and r["necessity_holds"] and r["decisions"] > 0


def test_review_fixtures():
    from maysee import oracle as O
    assert O.review_counterexample()["reproduces"]
    assert O.review_paths_fixture()["as_expected"]
    assert O.exclusive_receipt_limit()["union_is_conservative"]
