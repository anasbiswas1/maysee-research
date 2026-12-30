"""The dispatch engine (plan v2, Section 6.7, Algorithm 1) and the arm switches that turn it into
every baseline of Section 7.

One engine runs every arm, so differences between arms are differences in the gate, the
switches and the planner, never in the simulator. Time is discrete: a send takes one step,
waiting for a late reply takes W_LATE steps, holding takes up to HOLD_BUDGET steps with a
re-evaluation after every step, the local fallback takes one step. Lookups: right after the late
window an open attempt is looked up once to confirm receipt (RECEIVED carries the stored result);
while holding, open attempts are looked up again and, in the MaySee-W variant only, cleared when a
NOT_RECEIVED answer arrives at or after the settlement window.
"""
from __future__ import annotations

from dataclasses import dataclass

from . import config as C
from . import evidence as EV
from . import families as FAM
from . import planner as PL
from . import policy as P
from .faults import FaultSchedule
from .ledger import Ledger, CONFIRMED, POSSIBLE
from .world import Topology, LOCAL

EXTERNAL, LOCAL_OUT, UNFINISHED = "EXTERNAL", "LOCAL", "UNFINISHED"
BUDGET_PER_BOUNDARY = 1.5   # baseline B5: one unit per protected field, so a forbidden pair exceeds it


@dataclass(frozen=True)
class ArmSpec:
    name: str
    gate: str = "strict"            # strict | confirmed | none | truth | H | budget
    pre_send_clear: bool = True     # switch P
    lookahead: bool = True          # switch L
    late_recovery: bool = True      # switch R
    objective: str = "tolerance_cost"
    w_set: float | None = None      # MaySee-W settlement window (steps); None = strict
    stop_after_unknown: bool = False
    static: bool = False
    forward_history: bool = False
    budget_charge: str | None = None   # success | attempt
    use_lookup: bool = True


class Engine:
    def __init__(self, spec: ArmSpec, topo: Topology, schedule: FaultSchedule, family: str):
        self.spec = spec
        self.topo = topo
        self.sched = schedule
        self.family = family
        self.k = FAM.n_roles(family)
        self.forbidden = FAM.forbidden(family)
        self.protected = FAM.protected_fields(family)
        self.T_dl = C.T_DEADLINE[family]
        self.static_map = PL.static_assignment(topo, family) if spec.static else None
        self.memo: dict = {}      # planner memo: keys are (state, role, availability), valid for every case

    # ------------------------------------------------------------------ views and the gate
    def _view(self, L: Ledger) -> dict[str, frozenset]:
        g = self.spec.gate
        if g in ("strict", "H"):
            return L.possible()
        if g == "confirmed":
            return L.possible(confirmed_only=True)
        if g == "truth":
            return L.received_declared()
        return {}

    def _admit(self, L: Ledger, S, fields: frozenset, beta: frozenset) -> bool:
        g = self.spec.gate
        if LOCAL in beta or g == "none":
            return True
        if g == "H":
            return P.admissible_H(L.recipient_view(), fields, beta, self.forbidden)
        if g == "budget":
            spent: dict[str, float] = {}
            for a in L.attempts:
                counted = (a.status == CONFIRMED) if self.spec.budget_charge == "success" else (a.outcome is not None)
                if not counted:
                    continue
                for b in self.topo.lifted(a.endpoint):
                    spent[b] = spent.get(b, 0.0) + float(len(a.fields & self.protected))
            add = float(len(fields & self.protected))
            return all(spent.get(b, 0.0) + add <= BUDGET_PER_BOUNDARY for b in beta)
        return P.admissible(S, fields, beta, self.forbidden)

    # ------------------------------------------------------------------ resolution while holding
    def _advance(self, L: Ledger, t: int, counters: dict) -> None:
        sp = self.spec
        for a in L.open_attempts():
            if sp.late_recovery and t >= a.t_send + 1 + C.W_LATE and self.sched.late_reply(a, t):
                L.confirm(a, "late_reply", result=True)
                counters["n_late"] += 1
                continue
            if sp.use_lookup and self.topo.endpoints[a.endpoint].lookup:
                counters["n_lookups"] += 1
                if self.sched.lookup(a, t) == "RECEIVED":
                    L.confirm(a, "lookup", result=True)
                elif sp.w_set is not None and t >= a.t_send + sp.w_set:
                    L.clear(a, "lookup_clear")
                    counters["n_clears"] += 1
                    if a.received:
                        counters["n_false_clears"] += 1

    @staticmethod
    def _role_resolved(L: Ledger, j: int) -> bool:
        return any(a.role == j and a.status == CONFIRMED and a.result_available for a in L.attempts)

    # ------------------------------------------------------------------ one case
    def run(self, case_idx: int, variant: str | None = None) -> dict:
        sp = self.spec
        L = Ledger(self.topo)
        t, j, held = 0, 0, 0
        roles_done: list[str] = []
        decisions: list[tuple] = []
        tol_r1 = -1
        outcome = None
        cnt = {"n_late": 0, "n_lookups": 0, "n_clears": 0, "n_false_clears": 0}
        attempt_no = {r: 0 for r in range(self.k)}
        restrict_role: dict[int, frozenset] = {}
        force_hold = False
        memo = self.memo

        def fields_for(role: int) -> frozenset:
            f = FAM.fields_of(self.family, role)
            if sp.forward_history:
                f = f | L.fields_sent()
            return f

        def pick(role: int, t_now: int):
            S = self._view(L)
            # circuit breaker: an endpoint that failed for this case is not tried again by this case
            # (the OPCP-style arms override this with their same-endpoint restriction)
            failed = frozenset(a.endpoint for a in L.attempts if a.outcome != EV.OK and a.endpoint != LOCAL)
            V = frozenset(eid for eid in self.sched.avail_set(t_now) if eid not in failed)
            restrict = restrict_role.get(role)
            if sp.static and self.static_map is not None:
                b = self.static_map[role]
                restrict = frozenset(e.id for e in self.topo.by_role(role) if e.declared == b)
            if restrict is not None and sp.stop_after_unknown:
                V = frozenset(eid for eid in self.sched.avail_set(t_now) if eid in restrict)
            return PL.choose(self.topo, self.family, S, role, V, sp.objective, sp.lookahead, memo,
                             restrict=restrict, admit=lambda f, beta: self._admit(L, S, f, beta))

        while j < self.k:
            if t >= self.T_dl:
                outcome = UNFINISHED
                break
            fields = fields_for(j)
            chosen, tol = (None, -1) if force_hold else pick(j, t)
            if chosen is None:
                # hold: re-evaluate after every step; then the local fallback
                waited = 0
                advanced = False
                while waited < C.HOLD_BUDGET and t < self.T_dl:
                    t += 1
                    waited += 1
                    held += 1
                    self._advance(L, t, cnt)
                    if self._role_resolved(L, j):
                        advanced = True
                        break
                    if not force_hold:
                        chosen, tol = pick(j, t)
                        if chosen is not None:
                            break
                if advanced:
                    roles_done.append(EXTERNAL)
                    j += 1
                    force_hold = False
                    continue
                if chosen is None:
                    if t >= self.T_dl:
                        outcome = UNFINISHED
                        break
                    a = L.reserve(j, fields, LOCAL, t, f"{j}:{LOCAL}")
                    L.record_outcome(a, self.sched.draw(case_idx, j, attempt_no[j], LOCAL, t, variant))
                    t += 1
                    roles_done.append(LOCAL_OUT)
                    decisions.append((j, LOCAL))
                    j += 1
                    force_hold = False
                    continue
            if j == 0 and tol_r1 < 0:
                tol_r1 = tol
            decisions.append((j, chosen))
            a = L.reserve(j, fields, chosen, t, f"{j}:{chosen}")      # reservation before the send
            draw = self.sched.draw(case_idx, j, attempt_no[j], chosen, t, variant)
            attempt_no[j] += 1
            L.record_outcome(a, draw)
            t += 1
            if a.outcome == EV.OK:
                roles_done.append(EXTERNAL)
                j += 1
                force_hold = False
                continue
            if a.outcome == EV.FAILPRE:
                if not sp.pre_send_clear:
                    a.status = POSSIBLE                     # switch P off: the proven failure stays charged
                else:
                    cnt["n_clears"] += 1
            else:
                resolved = False
                if t < self.T_dl:                           # wait for a late reply
                    t += C.W_LATE
                    held += C.W_LATE
                    if sp.late_recovery and self.sched.late_reply(a, t):
                        L.confirm(a, "late_reply", result=True)
                        cnt["n_late"] += 1
                        resolved = True
                if not resolved and sp.use_lookup and self.topo.endpoints[chosen].lookup and t < self.T_dl:
                    cnt["n_lookups"] += 1                   # one immediate lookup to confirm receipt
                    if self.sched.lookup(a, t) == "RECEIVED":
                        L.confirm(a, "lookup", result=True)
                        resolved = True
                    elif sp.w_set is not None and t >= a.t_send + sp.w_set:
                        L.clear(a, "lookup_clear")
                        cnt["n_clears"] += 1
                        if a.received:
                            cnt["n_false_clears"] += 1
                if resolved:
                    roles_done.append(EXTERNAL)
                    j += 1
                    force_hold = False
                    continue
                if sp.stop_after_unknown:
                    restrict_role[j] = frozenset({chosen})
                    force_hold = False
            if attempt_no[j] > C.RETRY_CAP:
                force_hold = True
        if outcome is None:
            outcome = EXTERNAL if all(r == EXTERNAL for r in roles_done) else LOCAL_OUT
        T = L.truth()
        S_final = L.possible()
        sound = all(set(v) - {LOCAL} <= set(S_final.get(f, frozenset())) for f, v in T.items())
        return {
            "arm": sp.name, "case_idx": case_idx, "variant": variant, "outcome": outcome,
            "roles_done": roles_done, "violation": P.truth_violation(T, self.forbidden), "sound": sound,
            "comp_ext": outcome == EXTERNAL, "comp_all": outcome != UNFINISHED,
            "local_used": any(r == LOCAL_OUT for r in roles_done), "held": held, "t_end": t,
            "cost": L.cost(), "tol_r1": tol_r1, "n_attempts": len(L.attempts), **cnt,
            "decisions": decisions,
            "attempts": [{"role": a.role, "endpoint": a.endpoint, "true": self.topo.true_boundary(a.endpoint),
                          "declared": self.topo.endpoints[a.endpoint].declared, "t": a.t_send,
                          "received": a.received, "fields": sorted(a.fields), "key": a.key,
                          "status": a.status, "signal": a.signal} for a in L.attempts],
            "truth": {f: sorted(v) for f, v in T.items()},
            "possible": {f: sorted(v) for f, v in L.possible().items()},
        }
