"""Arm specifications (plan v2, Section 7): the method, the factorial, the planner ablations,
the certified variant, the ledger control and the baselines, all as switches on one engine."""
from __future__ import annotations

from . import config as C
from .dispatcher import ArmSpec


def factorial_spec(name: str) -> ArmSpec:
    """F(P, L, R): strict gate with pre-send clearing, lookahead and late-reply recovery on or off.
    F000 is attempt accounting (plan v1's B3); F111 is strict MaySee."""
    p, l, r = (ch == "1" for ch in name[1:])
    return ArmSpec(name, gate="strict", pre_send_clear=p, lookahead=l, late_recovery=r,
                   objective="tolerance_cost" if l else "greedy")


def spec(name: str, w_set: float | None = None) -> ArmSpec:
    if name.startswith("F") and len(name) == 4:
        return factorial_spec(name)
    table = {
        "MS": ArmSpec("MS"),
        "MS_cost": ArmSpec("MS_cost", objective="cost_count"),
        "MS_count": ArmSpec("MS_count", objective="count_cost"),
        "MS_W": ArmSpec("MS_W", w_set=w_set if w_set is not None else 4.0),
        "LEDGER": ArmSpec("LEDGER", gate="H"),
        "B0": ArmSpec("B0", gate="confirmed", lookahead=False, objective="greedy"),
        "B1": ArmSpec("B1", gate="none", lookahead=False, objective="greedy", forward_history=True),
        "B2": ArmSpec("B2", gate="strict", lookahead=False, objective="greedy", static=True),
        "B4a": ArmSpec("B4a", gate="confirmed", lookahead=False, objective="greedy", stop_after_unknown=True),
        "B4b": ArmSpec("B4b", gate="strict", lookahead=False, objective="greedy", stop_after_unknown=True),
        "B5s": ArmSpec("B5s", gate="budget", lookahead=False, objective="greedy", budget_charge="success"),
        "B5a": ArmSpec("B5a", gate="budget", lookahead=False, objective="greedy", budget_charge="attempt"),
        "B6": ArmSpec("B6", gate="truth"),
    }
    return table[name]


def all_specs(w_set: float | None = None) -> list[ArmSpec]:
    return [spec(n, w_set) for n in C.ARMS]
