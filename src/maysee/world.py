"""Topologies: endpoints, declared and true logging boundaries, capabilities, costs, lookup
flags, hidden sharing and unknown-ownership tags (plan v2, Sections 6.1 and 8.2).

A topology is drawn per (regime, family, seed, index) from its own seed. The dispatcher
sees `declared` boundaries; the simulator scores violations on `true` boundaries. The
scarcity rule: every role is served by endpoints in at least two declared boundaries, and in
the scarce regimes the last role is served by exactly two endpoints in two different
boundaries.
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass, field

import numpy as np

from . import config as C
from . import families as FAM

LOCAL = "local"


def rng_for(*parts) -> np.random.Generator:
    key = ":".join(str(p) for p in parts).encode()
    return np.random.default_rng(int.from_bytes(hashlib.sha256(key).digest()[:8], "little"))


@dataclass
class Endpoint:
    id: str
    declared: str            # declared boundary id
    true: str                # true boundary id (hidden sharing can differ)
    caps: frozenset          # role indices this endpoint can perform
    cost: float
    lookup: bool
    unknown: bool = False    # ownership not established: lifted to every external boundary


@dataclass
class Topology:
    id: str
    family: str
    regime: str
    boundaries: list[str]                 # declared external boundaries
    endpoints: dict[str, Endpoint] = field(default_factory=dict)
    merged: dict[str, str] = field(default_factory=dict)   # declared boundary -> true boundary it secretly is
    hidden_share: float = 0.0
    tagging: str = "none"

    # ------------------------------------------------------------------ views
    def external(self) -> list[Endpoint]:
        return [e for e in self.endpoints.values() if e.declared != LOCAL]

    def lifted(self, eid: str) -> frozenset:
        """Equation 1: the declared boundary, or every external boundary for unknown ownership."""
        e = self.endpoints[eid]
        if e.declared == LOCAL:
            return frozenset({LOCAL})
        if e.unknown:
            return frozenset(self.boundaries)
        return frozenset({e.declared})

    def true_boundary(self, eid: str) -> str:
        return self.endpoints[eid].true

    def by_role(self, j: int) -> list[Endpoint]:
        return [e for e in self.external() if j in e.caps]

    def to_json(self) -> dict:
        return {
            "id": self.id, "family": self.family, "regime": self.regime, "boundaries": self.boundaries,
            "hidden_share": self.hidden_share, "tagging": self.tagging, "merged": self.merged,
            "endpoints": [{"id": e.id, "declared": e.declared, "true": e.true, "caps": sorted(e.caps),
                           "cost": e.cost, "lookup": e.lookup, "unknown": e.unknown} for e in self.endpoints.values()],
        }

    @classmethod
    def from_json(cls, d: dict) -> "Topology":
        t = cls(d["id"], d["family"], d["regime"], list(d["boundaries"]), {}, dict(d["merged"]),
                d["hidden_share"], d["tagging"])
        for e in d["endpoints"]:
            t.endpoints[e["id"]] = Endpoint(e["id"], e["declared"], e["true"], frozenset(e["caps"]), e["cost"],
                                            e["lookup"], e["unknown"])
        return t


def _valid(endpoints: list[Endpoint], family: str, scarce: bool, boundaries: list[str]) -> bool:
    k = FAM.n_roles(family)
    last = FAM.report_role(family)
    for j in range(k):
        served = [e for e in endpoints if j in e.caps]
        if len({e.declared for e in served}) < 2:
            return False
        if scarce and j == last:
            if len(served) != 2 or len({e.declared for e in served}) != 2:
                return False
    # every declared boundary hosts at least one endpoint
    if {e.declared for e in endpoints} != set(boundaries):
        return False
    return True


def build_topology(regime: str, family: str, seed: int, index: int, hidden_share: float = 0.0,
                   tagging: str = "none") -> Topology:
    """Draw one topology. `hidden_share` is the probability that one pair of declared boundaries is
    secretly one (at most one merge per topology); `tagging` is none, random or cover."""
    R = C.REGIMES[regime]
    rng = rng_for("topology", C.SUITE_VERSION, regime, family, seed, index)
    nb = R["n_boundaries"]
    boundaries = [f"b{i}" for i in range(nb)]
    k = FAM.n_roles(family)
    last = FAM.report_role(family)
    endpoints: list[Endpoint] = []
    for attempt in range(500):
        n_ep = int(rng.integers(C.N_ENDPOINTS[0], C.N_ENDPOINTS[1] + 1))
        endpoints = []
        for i in range(n_ep):
            decl = boundaries[i % nb] if i < nb else boundaries[int(rng.integers(nb))]
            caps = {j for j in range(k) if rng.random() < 0.55}
            if not caps:
                caps = {int(rng.integers(k))}
            cost = float(C.COST_TIERS[int(rng.integers(len(C.COST_TIERS)))])
            lookup = R["lookup"] == "all"
            endpoints.append(Endpoint(f"e{i:02d}", decl, decl, frozenset(caps), cost, lookup))
        if R["scarce"]:
            # exactly two endpoints in two different boundaries serve the last role
            for e in endpoints:
                e.caps = frozenset(e.caps - {last})
            order = list(rng.permutation(len(endpoints)))
            chosen: list[Endpoint] = []
            for idx in order:
                e = endpoints[idx]
                if all(e.declared != c.declared for c in chosen):
                    chosen.append(e)
                if len(chosen) == 2:
                    break
            for e in chosen:
                e.caps = frozenset(e.caps | {last})
        if _valid(endpoints, family, R["scarce"], boundaries):
            break
    else:
        raise RuntimeError(f"no valid topology for {regime} {family} {seed} {index}")
    topo = Topology(f"{regime}_{family}_s{seed}_t{index}", family, regime, boundaries,
                    {e.id: e for e in endpoints}, {}, hidden_share, tagging)
    topo.endpoints[LOCAL] = Endpoint(LOCAL, LOCAL, LOCAL, frozenset(range(k)), C.LOCAL_COST, False)
    # hidden sharing: one pair of declared boundaries is secretly one
    rng_h = rng_for("hidden", C.SUITE_VERSION, regime, family, seed, index, hidden_share)
    if hidden_share > 0 and rng_h.random() < hidden_share and nb >= 2:
        a, b = (boundaries[i] for i in rng_h.choice(nb, size=2, replace=False))
        topo.merged[b] = a
        for e in topo.endpoints.values():
            if e.declared == b:
                e.true = a
    apply_tagging(topo, tagging, seed, index)
    return topo


def apply_tagging(topo: Topology, tagging: str, seed: int = 0, index: int = 0) -> None:
    """Unknown-ownership tags: none; random at UNKNOWN_TAG_RATE; cover = exactly the endpoints of
    boundaries that are secretly merged (the guaranteed-coverage condition)."""
    topo.tagging = tagging
    for e in topo.endpoints.values():
        e.unknown = False
    if tagging == "random":
        rng = rng_for("tags", C.SUITE_VERSION, topo.id, seed, index)
        for e in topo.external():
            e.unknown = bool(rng.random() < C.UNKNOWN_TAG_RATE)
    elif tagging == "cover":
        for e in topo.external():
            e.unknown = e.declared in topo.merged
    elif tagging != "none":
        raise ValueError(tagging)
