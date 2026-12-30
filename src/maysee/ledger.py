"""The attempt ledger: reservations, statuses, possible-observer sets, the truth and the
transposed recipient view (plan v2, Sections 6.2 to 6.4).

Equation 2: S_c(f) is the union of the lifted boundaries of every charged attempt that carried f.
Equation 3: T_c(f) is the set of true boundaries that in fact received f.
Equation 4: the status rule. The reservation (status POSSIBLE) is written before the send.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from . import evidence as EV
from .world import Topology, LOCAL

CONFIRMED, POSSIBLE, CLEARED = "CONFIRMED", "POSSIBLE", "CLEARED"


@dataclass
class Attempt:
    id: int
    role: int
    fields: frozenset
    endpoint: str
    t_send: int
    key: str                       # logical operation key, reused across retries at the same endpoint
    status: str = POSSIBLE
    signal: str | None = None      # transport signal observed
    outcome: str | None = None     # OK, FAILPRE, UNKNOWN
    received: bool | None = None   # ground truth (simulator only; never read by the dispatcher)
    late: bool = False
    G: float = 0.0
    resolved_by: str | None = None
    result_available: bool = False  # the role's output is in hand (reply, late reply or lookup)
    aid: str | None = None          # live lane: the request id sent in the X-Attempt header
    key_live: str | None = None     # live lane: the idempotency key the provider indexes


@dataclass
class Ledger:
    topo: Topology
    attempts: list = field(default_factory=list)
    events: list = field(default_factory=list)
    _n: int = 0

    # ------------------------------------------------------------------ reservation and outcomes
    def reserve(self, role: int, fields: frozenset, endpoint: str, t: int, key: str) -> Attempt:
        """Reservation before the send: the attempt is charged as POSSIBLE from this moment."""
        self._n += 1
        a = Attempt(self._n, role, frozenset(fields), endpoint, t, key)
        self.attempts.append(a)
        return a

    def record_outcome(self, a: Attempt, draw: dict) -> None:
        a.signal = draw["signal"]
        a.outcome = EV.classify(draw["signal"])
        a.received = bool(draw["received"])
        a.late = bool(draw["late"])
        a.G = float(draw["G"])
        a.aid = draw.get("aid")
        a.key_live = draw.get("key_live")
        if a.outcome == EV.OK:
            a.status, a.result_available, a.resolved_by = CONFIRMED, True, "reply"
        elif a.outcome == EV.FAILPRE:
            a.status, a.resolved_by = CLEARED, "failpre"
        else:
            a.status = POSSIBLE

    def confirm(self, a: Attempt, how: str, result: bool) -> None:
        a.status, a.resolved_by = CONFIRMED, how
        a.result_available = a.result_available or result
        self.events.append((how, a.id))

    def clear(self, a: Attempt, how: str) -> None:
        a.status, a.resolved_by = CLEARED, how
        self.events.append((how, a.id))

    # ------------------------------------------------------------------ views
    def possible(self, confirmed_only: bool = False) -> dict[str, frozenset]:
        """Equation 2 (S), or the completed-roles view when confirmed_only (baseline B0)."""
        out: dict[str, set] = {}
        for a in self.attempts:
            if a.status == CLEARED or (confirmed_only and a.status != CONFIRMED):
                continue
            lifted = self.topo.lifted(a.endpoint)
            for f in a.fields:
                out.setdefault(f, set()).update(lifted)
        return {f: frozenset(v) for f, v in out.items()}

    def truth(self) -> dict[str, frozenset]:
        """Equation 3 (T): true boundaries that received each field."""
        out: dict[str, set] = {}
        for a in self.attempts:
            if a.received:
                for f in a.fields:
                    out.setdefault(f, set()).add(self.topo.true_boundary(a.endpoint))
        return {f: frozenset(v) for f, v in out.items()}

    def received_declared(self) -> dict[str, frozenset]:
        """Baseline B6's view: the attempts in fact received, on the declared (lifted) map, so that
        B6 differs from MaySee only in knowing receipts, not in knowing the true map."""
        out: dict[str, set] = {}
        for a in self.attempts:
            if a.received:
                for f in a.fields:
                    out.setdefault(f, set()).update(self.topo.lifted(a.endpoint))
        return {f: frozenset(v) for f, v in out.items()}

    def recipient_view(self) -> dict[str, frozenset]:
        """The transposed view H(b): fields a boundary may hold (the ledger control of Section 7)."""
        H: dict[str, set] = {}
        for a in self.attempts:
            if a.status == CLEARED:
                continue
            for b in self.topo.lifted(a.endpoint):
                H.setdefault(b, set()).update(a.fields)
        return {b: frozenset(v) for b, v in H.items()}

    def fields_sent(self) -> frozenset:
        out: set = set()
        for a in self.attempts:
            if a.endpoint != LOCAL:
                out |= a.fields
        return frozenset(out)

    def open_attempts(self) -> list:
        return [a for a in self.attempts if a.status == POSSIBLE]

    def cost(self) -> float:
        return float(sum(self.topo.endpoints[a.endpoint].cost for a in self.attempts))
