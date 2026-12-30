# Amendments

Dated decisions that change plan v2 after it was committed. Each entry names the notebook
that triggered it, what was decided and why.

## Amendment 0 (notebook 00, 30 December 2026): layout and engine as built

- The code lives in the package `src/maysee/` (imported as `maysee.<module>`); `pytest.ini`
  sets `pythonpath = src`. Modules used only by the live transport lane (`transport`, `proxy`,
  `providers_http`), the agent lane (`agent_tools`, `prompts`, `serving`, `recording`) and the
  paper figures (`paper_figures`) are written by notebooks 05, 08 and 10, where they run and
  are tested, rather than by notebook 00 as the plan's notebook table lists.
- Circuit breaker: an endpoint that returned anything but OK for a case is not tried again by
  that case; failover goes to another endpoint, inside or outside the charged boundary, which
  is the behaviour the paper studies. The OPCP-style arms (B4a, B4b) override this and retry
  the same endpoint or hold, as their rule says. MaySee's outage-tolerance objective prefers a
  failover endpoint inside an already charged boundary when one exists, since it adds no
  possible observer.
- Lookups: one immediate lookup after the late-reply window confirms receipt (a RECEIVED
  answer carries the stored result and completes the role); open attempts are looked up again
  at every held step. Clearing on a NOT_RECEIVED answer at or after the settlement window is
  done by MaySee-W only; strict arms never clear on a lookup.
- Baseline B5 charges budgets per forbidden set (the fields of each set held at a boundary may
  not exceed its size minus one half), charged on success (B5s) or on every attempt (B5a); for
  pair policies this coincides with the completed-roles rule and with attempt accounting
  respectively, which the paper states. The approximation never rejects a payload that the
  pair rule accepts.
- The stress population runs every case under each of the four forced variants (400 traces per
  batch); the nominal population runs each case once. Fault schedules are regenerated from
  their keys and are not stored; cases and base topologies are stored under `data/suite/`.
- The local fallback boundary is exempt from the policy by declaration; the trusted in-house
  endpoint may hold every field. Every run records `sound` (true receipts inside the possible
  sets) so notebook 01 can assert Proposition 1's soundness across arms.
- Arms as built: B0, B1, B2, the eight factorial arms F000 to F111 (F111 is strict MaySee),
  MS, MS_cost, MS_count, MS_W, LEDGER, B4a, B4b, B5s, B5a, B6: 21 arms (plan v2, Section 8.6,
  counted 22 by listing MS twice). MS_W uses a placeholder window of 4 steps until notebook 03
  calibrates w* at case level.
- Time constants as in plan v2, Section 14: deadline 12 steps (16 for W3), hold budget 3,
  retry cap 2, late window 1, local cost 5.

## Amendment 1 (notebook 01, 30 December 2026): static route rule, caching, gate G0

- Baseline B2's fixed route is now chosen as plan v2, Section 7 says: by the tolerance rule on the
  initial topology (a fixed route survives the loss of a boundary exactly when it does not use it,
  so routes using fewer boundaries come first), then the lowest cost. Notebook 00 chose the
  cheapest valid route; the B2 numbers in reports/00_engine_preview.json are superseded.
- The planner memo is shared by the cases of one batch (its keys are the state, the role and the
  availability, which do not depend on the case); 640 stress runs gave identical decisions and
  outcomes with a per-case memo. Parsed cases and topologies are cached in memory, so Drive is
  read once per batch rather than once per arm. Neither change alters any decision.
- Gate G0 is computed in notebook 01 from the module `oracle.py` (world enumeration, the exclusive
  receipt limit, the soundness fuzz, the exhaustive tiny-topology check of Proposition 2, and the
  two review fixtures) together with an engine sweep over every regime and family.

## Amendment 2 (notebook 02, 30 December 2026): gate G1 reading on the development seeds

- Primary regime (B4_long_all, W1, nominal), 30 development batches: COMP_ext MaySee 0.897, attempt accounting (F000) 0.781; difference +0.116, batch-bootstrap 95 in 100 interval [+0.055, +0.188]. Gate G1 passed.
- Arms that should be safe recorded zero violations over 11,340,000 case runs on the development seeds.
- No rung of the dig-deeper ladder is needed; the plan proceeds to notebook 03.

## Amendment 3 (notebook 03, 30 December 2026): B6 on the declared map, calibration seeds, the window

- Baseline B6 knows which attempts were received but uses the declared map, so under hidden sharing it differs from MaySee only in knowing receipts; with no hidden sharing its decisions equal notebook 02's.
- The settlement-window certificate uses an independent calibration split (seeds 31 to 35) and one case per batch as the unit, because cases inside a batch share a topology and an outage process; 900 units in the six lookup regimes and three families; loss = any clearance of an attempt that was in fact received.
- Selected window w* = 2.25 steps (alpha 0.05, delta 0.1); frozen in docs/settlement_window.json for the test evaluation.
- Factorial on the development seeds, primary regime: lookahead +0.110 [+0.052, +0.185], pre-send clearing +0.004, late-reply recovery +0.002; pooled nominal: L +0.109, P +0.006, R +0.008.

## Amendment 4 (notebook 04, 30 December 2026): linkage attacker corrected and tuned

- The abstention costs of the partial assignment made a pair link only when its score exceeded twice the threshold, so the no-identifier attacker abstained on every pair; corrected so a pair links when its score exceeds the threshold. Stress variants are kept in separate logs. The no-identifier B1 value in reports/01_oracle.json (0.0) came from the fault; the other G0 checks are unaffected.
- Thresholds tuned per family on the held-aside batch (seed 13, topology 9, B1, nominal): {'W1': 1.0, 'W2': 1.0, 'W3': 2.4}.
- Development reading: B1 nominal LINK_all without an identifier 0.773, LINK_cond 0.583 against a null of 0.018; every arm with zero violations has LINK_all = 0.

## Amendment 5 (notebook 05, 30 December 2026): resolution channels and the live lane

- Late replies and status lookups are read through the schedule object (`late_reply`, `lookup`) so that a live HTTP schedule can replace the simulator; 6,000 simulator runs gave identical decisions before and after.
- Live lane as built: local aiohttp providers and a fault-injecting proxy; a scheduled connect timeout is produced by the refused-connection mechanism (observed as connection refused, the same class); a pre-write exception is emulated by not sending.
- Reading: 28,440 HTTP attempts; class agreement 1.0000; receipt agreement 1.0000; MaySee co-visibility in the providers' logs: 0.
