"""Fault schedules with ground truth (plan v2, Sections 5.3 and 8.3).

A schedule is deterministic in its key (regime, family, seed, topology index, population,
hidden share). Outage episodes are drawn per boundary over the horizon once; attempt draws are
indexed by (case index, role index, attempt number), so every arm that makes the same attempt
sees the same outcome (common random numbers) and arms that make different numbers of calls see
the same outages at the same steps. The stress population forces the first attempt of role 1 to
its variant; everything else follows the nominal process.
"""
from __future__ import annotations

import numpy as np

from . import config as C
from . import evidence as EV
from .world import rng_for, Topology, LOCAL


class FaultSchedule:
    def __init__(self, topo: Topology, seed: int, index: int, population: str, horizon: int,
                 p_out: float = C.P_OUT, p_fail: float = C.P_FAIL):
        self.topo = topo
        self.population = population
        self.horizon = horizon
        self.p_fail = p_fail
        self.key = ("faults", C.SUITE_VERSION, topo.regime, topo.family, seed, index, population,
                    topo.hidden_share)
        R = C.REGIMES[topo.regime]
        L = R["outage_mean"]
        rng = rng_for(*self.key, "outages")
        # true boundaries share outages: a merged boundary goes down with its true owner
        true_boundaries = sorted({e.true for e in topo.external()})
        self.outage: dict[str, np.ndarray] = {}
        for b in true_boundaries:
            down = np.zeros(horizon + 2, dtype=bool)
            t = 0
            while t < horizon + 2:
                if rng.random() < p_out:
                    length = int(rng.geometric(1.0 / L)) if L > 0 else 1
                    down[t:t + length] = True
                    t += length
                else:
                    t += 1
            self.outage[b] = down

    # ------------------------------------------------------------------ availability
    def boundary_down(self, true_boundary: str, t: int) -> bool:
        if true_boundary == LOCAL:
            return False
        arr = self.outage.get(true_boundary)
        if arr is None or t >= len(arr):
            return False
        return bool(arr[t])

    def available(self, eid: str, t: int) -> bool:
        e = self.topo.endpoints[eid]
        return not self.boundary_down(e.true, t)

    def avail_set(self, t: int) -> frozenset:
        return frozenset(e.id for e in self.topo.endpoints.values() if self.available(e.id, t))

    # ------------------------------------------------------------------ resolution channels
    def late_reply(self, attempt, t: int) -> bool:
        """Did a late reply for this attempt arrive by step t? (simulator: the pre-drawn flag)"""
        return bool(attempt.late)

    def lookup(self, attempt, t: int) -> str:
        """Status lookup by key at step t: RECEIVED once the request is discoverable, else NOT_RECEIVED."""
        return "RECEIVED" if (attempt.received and t >= attempt.t_send + attempt.G) else "NOT_RECEIVED"

    # ------------------------------------------------------------------ attempt outcomes
    def variants(self) -> tuple:
        """The stress population runs every case under each forced variant; nominal runs it once."""
        return C.STRESS_VARIANTS if self.population == "stress" else (None,)

    def draw(self, case_idx: int, role: int, attempt_no: int, eid: str, t_send: int,
             variant: str | None = None) -> dict:
        """Outcome of sending to `eid` at step t_send: a transport signal, the ground-truth receipt,
        whether a late reply comes within W_LATE, and the discoverability delay G. `variant` forces
        the first attempt of role 1 in the stress population."""
        e = self.topo.endpoints[eid]
        rng = rng_for(*self.key, "attempt", case_idx, role, attempt_no)
        u_fail, u_class, u_recv, u_late = rng.random(4)
        G = float(np.exp(np.log(C.G_MEDIAN) + C.G_SIGMA * rng.standard_normal()))
        pre_sig = EV.FAILPRE_SIGNALS[int(rng.integers(len(EV.FAILPRE_SIGNALS)))]
        unk_sig = EV.UNKNOWN_SIGNALS[int(rng.integers(len(EV.UNKNOWN_SIGNALS)))]
        if e.declared == LOCAL:
            return {"signal": "reply", "received": True, "late": False, "G": 0.0}
        v = variant
        if v is not None and role == 0 and attempt_no == 0:
            if v == "V0":
                return {"signal": "reply", "received": True, "late": False, "G": G}
            if v == "V1":
                return {"signal": pre_sig, "received": False, "late": False, "G": G}
            if v == "V2":
                return {"signal": unk_sig, "received": True, "late": u_late < C.P_LATE, "G": G}
            if v == "V3":
                return {"signal": unk_sig, "received": False, "late": False, "G": G}
        # an in-flight send caught by an outage starting at the landing step
        if not self.boundary_down(e.true, t_send) and self.boundary_down(e.true, t_send + 1):
            if u_class < C.P_INFLIGHT_PRE:
                return {"signal": "connection_refused", "received": False, "late": False, "G": G}
            received = u_recv < C.Q_RECEIVED
            return {"signal": "read_timeout", "received": received, "late": received and u_late < C.P_LATE,
                    "G": G}
        if self.boundary_down(e.true, t_send):
            return {"signal": "connection_refused", "received": False, "late": False, "G": G}
        if u_fail >= self.p_fail:
            return {"signal": "reply", "received": True, "late": False, "G": G}
        if u_class < C.S_PRE:
            return {"signal": pre_sig, "received": False, "late": False, "G": G}
        received = u_recv < C.Q_RECEIVED
        return {"signal": unk_sig, "received": received, "late": received and u_late < C.P_LATE, "G": G}
