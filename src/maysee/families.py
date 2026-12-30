"""Workflow families: roles, the fields each role sends and the forbidden combinations
(plan v2, Section 8.1).

A role is (name, fields). Fields that carry no constraint of their own (SCORE, DECISION,
DOC_SUMMARY, OUT) still travel with the role and appear in the ledger, so that the policy
check is uniform. The local fallback boundary is exempt from the policy by declaration.
"""
from __future__ import annotations

FAMILIES: dict[str, dict] = {
    "W1": {
        "name": "recruitment desk",
        "roles": [("identity_check", ("ID",)), ("cv_review", ("CV",)), ("report", ("ID", "SCORE"))],
        "forbidden": [frozenset({"ID", "CV"})],
        "doc_field": "CV",
    },
    "W2": {
        "name": "claims desk",
        "roles": [("identity_verification", ("ID",)), ("note_summary", ("MED",)),
                  ("payout_letter", ("ID", "DECISION"))],
        "forbidden": [frozenset({"ID", "MED"})],
        "doc_field": "MED",
    },
    "W3": {
        "name": "stress",
        "roles": [("intake", ("ID",)), ("doc_analysis", ("DOC",)), ("annotation", ("NOTE", "DOC_SUMMARY")),
                  ("outcome_letter", ("ID", "OUT"))],
        "forbidden": [frozenset({"ID", "DOC"}), frozenset({"NOTE", "OUT"})],
        "doc_field": "DOC",
    },
}


def roles(family: str) -> list[tuple[str, tuple[str, ...]]]:
    return FAMILIES[family]["roles"]


def fields_of(family: str, j: int) -> frozenset:
    return frozenset(FAMILIES[family]["roles"][j][1])


def forbidden(family: str) -> list[frozenset]:
    return FAMILIES[family]["forbidden"]


def n_roles(family: str) -> int:
    return len(FAMILIES[family]["roles"])


def protected_fields(family: str) -> frozenset:
    out: set[str] = set()
    for phi in forbidden(family):
        out |= set(phi)
    return frozenset(out)


def report_role(family: str) -> int:
    """The last role, which needs the identity again (the reservation case)."""
    return n_roles(family) - 1


def conflicting_role_pairs(family: str) -> list[tuple[int, int]]:
    """Pairs of roles whose field sets together contain a forbidden combination."""
    out = []
    k = n_roles(family)
    for i in range(k):
        for j in range(i + 1, k):
            union = fields_of(family, i) | fields_of(family, j)
            if any(phi <= union for phi in forbidden(family)):
                out.append((i, j))
    return out
