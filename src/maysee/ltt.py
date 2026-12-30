"""Learn then Test machinery for the case-level settlement-window certificate (plan v2,
Section 6.8, Equations 9 to 11, Algorithm 3).

Exact one-sided binomial p-value for "the case risk exceeds alpha"; fixed-sequence selection
over a frozen descending grid that stops at the first non-rejection; the smallest number of
independent zero-loss units that can certify a level.
"""
from __future__ import annotations

import math

from scipy.stats import binom


def p_value(k: int, n: int, alpha: float) -> float:
    """Equation 10: P[Bin(n, alpha) <= k]."""
    return float(binom.cdf(k, n, alpha))


def min_n_zero_loss(alpha: float, delta: float) -> int:
    """Smallest n with (1 - alpha)^n <= delta."""
    return int(math.ceil(math.log(delta) / math.log(1.0 - alpha)))


def select_window(losses_by_window: dict[float, list[int]], grid_desc: list[float], alpha: float,
                  delta: float) -> dict:
    """Equation 11 (Algorithm 3): walk the grid from the largest window down; the first window whose
    exact p-value exceeds delta stops the walk; return the last window that passed, or DISABLED."""
    chosen = None
    trace = []
    for w in grid_desc:
        vals = losses_by_window[w]
        assert vals and all(v in (0, 1) for v in vals), "binary losses per independent unit"
        k, n = int(sum(vals)), len(vals)
        p = p_value(k, n, alpha)
        trace.append({"w": w, "k": k, "n": n, "p": p, "reject": p <= delta})
        if p > delta:
            break
        chosen = w
    return {"w_star": chosen, "disabled": chosen is None, "trace": trace, "alpha": alpha, "delta": delta}


def wilson(k: int, n: int, z: float = 1.959963984540054) -> tuple[float, float]:
    if n == 0:
        return (0.0, 1.0)
    p = k / n
    den = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return (max(0.0, centre - half), min(1.0, centre + half))
