"""The admissibility gate (plan v2, Section 6.5, Equation 5) and its transposed form.

A send of `fields` to an endpoint with lifted boundary set `beta` is admissible iff, after
charging beta to every field in the payload, no forbidden combination has a common boundary.
The local fallback boundary is exempt from the policy by declaration.
"""
from __future__ import annotations

from .world import LOCAL


def charged(S: dict[str, frozenset], fields: frozenset, beta: frozenset) -> dict[str, frozenset]:
    out = dict(S)
    for f in fields:
        out[f] = frozenset(out.get(f, frozenset()) | beta)
    return out


def violates(S: dict[str, frozenset], forbidden) -> bool:
    for phi in forbidden:
        common = None
        for f in phi:
            sf = S.get(f, frozenset()) - {LOCAL}
            common = sf if common is None else (common & sf)
            if not common:
                break
        if common:
            return True
    return False


def admissible(S: dict[str, frozenset], fields: frozenset, beta: frozenset, forbidden) -> bool:
    """Equation 5 on the sets after charging."""
    if LOCAL in beta:
        return True
    for phi in forbidden:
        if phi <= fields:
            return False
    return not violates(charged(S, fields, beta), forbidden)


def admissible_H(H: dict[str, frozenset], fields: frozenset, beta: frozenset, forbidden) -> bool:
    """The same decision from the recipient view H(b): reject iff some forbidden set would be
    contained in some updated H(b)."""
    if LOCAL in beta:
        return True
    for phi in forbidden:
        if phi <= fields:
            return False
    for b in beta:
        held = H.get(b, frozenset()) | fields
        if any(phi <= held for phi in forbidden):
            return False
    return True


def truth_violation(T: dict[str, frozenset], forbidden) -> bool:
    """Equation 12's event for one case: a true boundary holds a forbidden combination."""
    return violates(T, forbidden)
