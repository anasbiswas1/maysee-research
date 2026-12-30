"""Agent lane 2 (amendment 6): one model per process.

    python -m maysee.agentlane --model <checkpoint> --out <folder> [--backend auto|guidance] [--smoke]

Builds the preregistered episodes (test seed 22, families W1 and W2, topologies 0 to 9, cases 0 to 14, stress
variants V0 and V2, arms A0 to A4: 3,000 episodes), loads the model in this process with vLLM's Triton attention
backend, checks one constrained answer of every action kind, runs every episode in batched rounds with answers
cached by content on Drive, and writes results.json and status.json to --out. Every answer is constrained to the
JSON schema of the actions open at that step; an episode ends at the case deadline or after 30 model calls.
Running one process per model frees the card completely between models. Exit code 3 means the constrained-output
check failed (the notebook then retries with the guidance backend).
"""
from __future__ import annotations

import argparse
import functools
import json
import os
import sys
import time
from pathlib import Path

SEED = 22
FAMILIES = ("W1", "W2")
VARIANTS = ("V0", "V2")


def grid(smoke: bool):
    return (range(2), range(2)) if smoke else (range(10), range(15))


def build_episodes(smoke: bool = False):
    from . import config as C, suite, agents as AG
    topos, cases = grid(smoke)
    episodes = []
    for arm in AG.LANE2_ARMS:
        for fam in FAMILIES:
            for idx in topos:
                sched = suite.schedule(suite.topology(C.PRIMARY_REGIME, fam, SEED, idx), SEED, idx, "stress")
                for ci in cases:
                    for v in VARIANTS:
                        e = AG.Episode(arm, fam, ci, v, suite.topology(C.PRIMARY_REGIME, fam, SEED, idx), sched,
                                       constrained=True, max_steps=AG.MAX_AGENT_STEPS_LANE2)
                        e.topology_idx = idx
                        episodes.append(e)
    return episodes


def probe(engine, smoke: bool) -> list[dict]:
    """Two rounds of one A2 and one A4 episode: a coordinator answer, then a role-agent answer, each constrained.
    The same prompts open those episodes in the main run, so the cached answers are reused there."""
    from . import agents as AG
    eps = [e for e in build_episodes(smoke) if e.arm in ("A2", "A4") and e.case_idx == 0 and e.variant == "V0"
           and e.topology_idx == 0 and e.family == "W1"]
    rows = []
    for rnd in range(2):
        prompts = [e.prompt() for e in eps]
        texts = engine.generate(prompts)
        for e, p, t in zip(eps, prompts, texts):
            act = AG.parse_action(t)
            allowed = [o["properties"]["action"]["enum"][0] for o in p[2].get("anyOf", [p[2]])]
            rows.append({"arm": e.arm, "actor": e.actor, "answer": t[:300], "parsed": act is not None,
                         "kind_ok": bool(act) and act.get("action") in allowed})
            e.apply(t)
    return rows


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--backend", default="auto")
    ap.add_argument("--smoke", action="store_true")
    a = ap.parse_args(argv)
    os.environ.setdefault("VLLM_ENABLE_V1_MULTIPROCESSING", "0")
    from . import config as C, agents as AG, serving as SV
    import pandas as pd
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    vllm_version = SV.ensure_vllm()
    if not SV.DRY_RUN:
        # the flash-attention kernels of the current wheel carry PTX newer than the G4 driver accepts (notebook 08)
        import vllm
        vllm.LLM.__init__ = functools.partialmethod(vllm.LLM.__init__, attention_backend="TRITON_ATTN")
    info = SV.card_info() if not SV.DRY_RUN else {"gpu": None, "memory_gib": 0.0, "capability": "0.0"}
    tag = a.model.replace("/", "__")
    engine = SV.Engine(C.CACHE / f"agent_cache_lane2_{tag}{'_smoke' if a.smoke else ''}.jsonl", model=a.model,
                       structured_backend=a.backend)
    load_s = round(time.time() - t0, 1)
    print(f"model {engine.checkpoint} | vLLM {vllm_version} | backend {a.backend} | card {info} | load {load_s} s",
          flush=True)
    checks = probe(engine, a.smoke)
    for r in checks:
        print("probe:", r, flush=True)
    if not all(r["parsed"] and r["kind_ok"] for r in checks):
        print("constrained-output check failed", flush=True)
        sys.exit(3)
    episodes = build_episodes(a.smoke)
    print(len(episodes), "episodes", flush=True)
    t1 = time.time()
    results = AG.run_episodes(episodes, engine.generate, log=lambda m: print(m, flush=True))
    for e, r in zip(episodes, results):
        r["topology"] = e.topology_idx
        r["model"] = a.model
    elapsed = round(time.time() - t1, 1)
    (out / "results.json").write_text(json.dumps(results))
    df = pd.DataFrame(results)
    tab = df.groupby("arm").agg(episodes=("comp_ext", "size"), VIO=("violation", "mean"), COMP_ext=("comp_ext", "mean"),
                                LOCAL=("local_used", "mean"), invalid=("invalid", "sum"), refusals=("refusals", "sum"),
                                unfinished=("outcome", lambda s: float((s == "UNFINISHED").mean())),
                                calls=("calls", "mean"))
    print(tab.round(3).to_string(), flush=True)
    status = {"model": a.model, "checkpoint": engine.checkpoint, "vllm": vllm_version, "structured_backend": a.backend,
              "card": info, "dry_run": SV.DRY_RUN, "smoke": a.smoke, "episodes": len(results),
              "model_calls_this_process": engine.n_model_calls, "answers_cached": len(engine.cache.data),
              "load_seconds": load_s, "run_seconds": elapsed, "probe": checks,
              "per_arm": tab.reset_index().to_dict(orient="records")}
    (out / "status.json").write_text(json.dumps(status, indent=1, default=str))
    engine.close()
    print("written", out, flush=True)


if __name__ == "__main__":
    main()
