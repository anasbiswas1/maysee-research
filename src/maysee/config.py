"""Project constants, seeds, versions, regimes and paths (plan v2, Sections 2, 6, 8 and 14).

Every notebook imports this module first. Paths resolve to the Drive root when the
repository lives on Google Drive and to the repository folder otherwise, so the same code
runs on Colab and on a plain machine. Nothing here is card-specific.
"""
from __future__ import annotations

import os
from pathlib import Path

SUITE_VERSION = 1       # bump when the generator, families, topologies or schedules change
PROMPT_VERSION = 1      # bump when an agent prompt changes (caches are keyed on it)
RUNTIME_VERSION = 1     # bump when recorded agent traces must be re-recorded

# ---------------------------------------------------------------- families and populations
FAMILIES = ("W1", "W2", "W3")
PRIMARY_FAMILY = "W1"
POPULATIONS = ("nominal", "stress")
STRESS_VARIANTS = ("V0", "V1", "V2", "V3")

# ---------------------------------------------------------------- regime grid (plan v2, Section 8.6)
BOUNDARY_LEVELS = (3, 4, 6)
PERSISTENCE = {"short": 1, "long": 5}          # mean outage length in steps
LOOKUP_LEVELS = ("none", "all")
REGIMES: dict[str, dict] = {}
for _nb in BOUNDARY_LEVELS:
    for _pname, _L in PERSISTENCE.items():
        for _lk in LOOKUP_LEVELS:
            _rid = f"B{_nb}_{_pname}_{_lk}"
            REGIMES[_rid] = {"id": _rid, "n_boundaries": _nb, "persistence": _pname, "outage_mean": _L,
                             "lookup": _lk, "scarce": _nb <= 4}
PRIMARY_REGIME = "B4_long_all"
NO_OUTAGE_REGIME_P_OUT = 0.0     # used by the fixed-availability check in notebooks 01 and 02

# ---------------------------------------------------------------- fault process (plan v2, Section 8.3)
P_FAIL = 0.15          # a call fails with this probability
S_PRE = 0.4            # share of failures that are provable pre-send failures
Q_RECEIVED = 0.5       # an UNKNOWN was in fact received with this probability
P_LATE = 0.3           # a received UNKNOWN produces a late reply within W_LATE
P_OUT = 0.05           # an outage episode starts per boundary per step
P_INFLIGHT_PRE = 0.5   # an in-flight send caught by a new outage is a pre-send failure with this probability
G_MEDIAN = 2.0         # send-to-discoverability delay, log-normal median (steps)
G_SIGMA = 0.6          # log-normal sigma of the discoverability delay

# ---------------------------------------------------------------- dispatcher constants (plan v2, Section 14)
T_DEADLINE = {"W1": 12, "W2": 12, "W3": 16}
HOLD_BUDGET = 3
RETRY_CAP = 2          # retries per role beyond the first attempt
W_LATE = 1             # steps to wait for a late reply
LOCAL_COST = 5.0       # cost of the local fallback per role
COST_TIERS = (1.0, 2.0, 3.0)

# ---------------------------------------------------------------- topology (plan v2, Section 8.2)
N_ENDPOINTS = (8, 12)  # inclusive range
N_CASES = 100          # candidates per batch
N_TOPOLOGIES = 10      # topologies per regime and seed
SEEDS_DEV = (11, 12, 13)
SEEDS_TEST = (21, 22)
SEEDS_CAL = (31, 32, 33, 34, 35)   # independent split for the settlement-window certificate (amendment 3)
HIDDEN_SHARE_LEVELS = (0.0, 0.1, 0.2)
UNKNOWN_TAG_RATE = 0.25
TAGGING_MODES = ("none", "random", "cover")

# ---------------------------------------------------------------- certificate (plan v2, Section 6.8)
ALPHA = 0.05
DELTA = 0.10
WINDOW_GRID = [round(10.0 - 0.25 * i, 2) for i in range(41)]   # descending, 10.0 to 0.0 steps

# ---------------------------------------------------------------- arms (plan v2, Section 7)
FACTORIAL_ARMS = tuple(f"F{p}{l}{r}" for p in "01" for l in "01" for r in "01")
ARMS = ("B0", "B1", "B2") + FACTORIAL_ARMS + ("MS", "MS_cost", "MS_count", "MS_W", "LEDGER",
                                              "B4a", "B4b", "B5s", "B5a", "B6")
AGENT_ARMS = ("A0", "A1", "A2", "A3")

# ---------------------------------------------------------------- paths
REPO = Path(__file__).resolve().parents[2]
_env_root = os.environ.get("MAYSEE_DRIVE_ROOT")
DRIVE_ROOT = Path(_env_root) if _env_root else REPO.parent
DATA = DRIVE_ROOT / "data"
CACHE = DRIVE_ROOT / "cache"
REPORTS = REPO / "reports"
FIGURES = REPO / "figures"
TABLES = REPO / "tables"
DOCS = REPO / "docs"
for _p in (DATA, CACHE, REPORTS, FIGURES, TABLES, DOCS):
    _p.mkdir(parents=True, exist_ok=True)
