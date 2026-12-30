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
