# maysee-research

MaySee: choosing the next provider under uncertain delivery in multi-agent LLM workflows.
A dispatcher that routes on the set of providers that may have received each protected field,
charges that set before every send, clears it only on proof of non-receipt, and plans later roles
so that no forbidden combination of fields can meet at one logging boundary.

- `docs/plan_v2.md`: the research and implementation plan; `docs/amendments.md`: dated changes.
- `src/maysee/`: the engine (families, topologies, fault schedules, evidence classes, the ledger,
  the gate, the planner, the dispatcher, arms, metrics, Learn then Test, the linkage attacker).
- `notebooks/`: numbered notebooks 00 to 10; each ends with the standard commit cell.
- `tests/`: checks that run before anything else.
- `reports/`, `figures/`, `tables/`: committed outputs; `data/` and `cache/` live on the Drive root.
