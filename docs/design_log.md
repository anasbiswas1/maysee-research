# Design log

Short factual record of design decisions, one line each, newest last.

- 30 Dec 2026, nb00: package `src/maysee`; engine with arm switches; 22 arms; suite of 12 regimes,
  3 families, 10 topologies per regime and seed, 100 cases per batch, nominal and stress populations;
  tests pass; see docs/amendments.md (amendment 0).
- 30 Dec 2026, nb01: B2 route by the tolerance rule; batch-level planner memo; in-memory caches;
  oracle.py for gate G0; two tests added (18 tests).
- 30 Dec 2026, nb02: development sweep, 45,360 batch rows; gate G1 passed (MS - F000 +0.116, lower limit +0.055).
- 30 Dec 2026, nb03: factorial, planner objectives and outage robustness, hidden boundaries, settlement window w* = 2.25.
- 30 Dec 2026, nb04: attacker abstention fixed, thresholds tuned on a held-aside batch, linkage on four regimes.
- 30 Dec 2026, nb05: live transport lane; resolution channels on the schedule object.
- 30 Dec 2026, nb07: test evaluation under preregistration v1; C3 held (MS - F000 +0.128, lower limit +0.070).
- 30 Dec 2026, nb09: agent analysis; A0 violations 116, A2 violations 0, A2 non-inferior to MS at 0.10: False.
- 30 Dec 2026, nb11: amendment 6 preregistered (agent lane 2: A4 MaySee routing, constrained answers, seed 22, Qwen2.5-7B and Phi-4) before any model call.
- 30 Dec 2026, nb11: agent lane 2 read; primary model H1 True, H2 non-inferior at 0.10 True (A4 minus MS -0.060), H3 True (A4 minus A2 +0.125).
- 30 Dec 2026, nb12: lane 2 replayed exactly from the answer cache (6,000 episodes); Phi-4 A4 out of time in 87 episodes, mean steps {'send OK': 1.0, 'send failed before sending': 0.54, 'send, no reply': 2.05, 'send, no reply, late reply came': 0.3, 'checks': 7.14, 'wasted checks': 2.2, 'held by the router': 0.91, 'in-house service': 0.08}.
- 31 Dec 2026, nb13: figures and tables redrawn for the manuscript (amendment 7).
