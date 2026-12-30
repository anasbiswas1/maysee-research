"""Local model serving for the agent lane (plan v2, Sections 8.8 and 11).

One model is loaded in-process with vLLM. The checkpoint is chosen from the card Colab assigned: a card
with enough memory and bf16 support takes the full Qwen2.5-7B-Instruct checkpoint, any other card takes
the AWQ-INT4 checkpoint in float16; nothing is card-specific. Generation is greedy (temperature 0) so a
rerun reproduces the same actions; every prompt and answer is cached by content on Drive.

Agent lane 2 (amendment 6): a model can be named explicitly (`Engine(model=...)`, bf16), and a prompt may
carry a JSON schema as a third element; its answer is then constrained to that schema with vLLM structured
output (`StructuredOutputsParams(json=...)`), and the schema is part of the cache key.

Dry run (MAYSEE_DRY_RUN=1, set only by the offline check of a notebook): no model is loaded and the
scripted stand-in in `agents.py` answers. Nothing it produces is a result.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path

from . import config as C

DRY_RUN = os.environ.get("MAYSEE_DRY_RUN") == "1"
MODEL = {"bf16": "Qwen/Qwen2.5-7B-Instruct", "awq": "Qwen/Qwen2.5-7B-Instruct-AWQ", "bf16_min_gib": 22}
MAX_LEN = 4096
MAX_TOKENS = 200
MAX_TOKENS_CONSTRAINED = 400     # schema strings are capped at 300 characters, so an answer closes well before this


def hf_token() -> str | None:
    p = C.DRIVE_ROOT / ".secrets" / "hf_token"
    if p.exists():
        tok = p.read_text().strip()
        if tok:
            os.environ.setdefault("HF_TOKEN", tok)
            os.environ.setdefault("HUGGING_FACE_HUB_TOKEN", tok)
            return tok
    return os.environ.get("HF_TOKEN")


def card_info() -> dict:
    try:
        import torch
        if not torch.cuda.is_available():
            return {"gpu": None, "memory_gib": 0.0, "capability": "0.0"}
        p = torch.cuda.get_device_properties(0)
        return {"gpu": torch.cuda.get_device_name(0), "memory_gib": round(p.total_memory / 2 ** 30, 2),
                "capability": f"{p.major}.{p.minor}"}
    except Exception as e:  # pragma: no cover
        return {"gpu": None, "memory_gib": 0.0, "capability": "0.0", "why": type(e).__name__}


def choose_checkpoint(info: dict | None = None) -> dict:
    info = info or card_info()
    major = int(str(info.get("capability", "0.0")).split(".")[0])
    if info.get("memory_gib", 0) >= MODEL["bf16_min_gib"] and major >= 8:
        return {"model": MODEL["bf16"], "dtype": "bfloat16", "quantization": None}
    return {"model": MODEL["awq"], "dtype": "float16", "quantization": "awq"}


def ensure_vllm() -> str:
    if DRY_RUN:
        return "dry-run"
    try:
        import vllm
        return vllm.__version__
    except Exception:
        import subprocess
        import sys
        subprocess.run([sys.executable, "-m", "pip", "install", "-q", "vllm"], check=True)
        import importlib
        importlib.invalidate_caches()
        import vllm
        return vllm.__version__


class Cache:
    """Answers cached by content (system, user, checkpoint, prompt version)."""

    def __init__(self, path: Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.data: dict[str, str] = {}
        if self.path.exists():
            for line in self.path.read_text().splitlines():
                try:
                    d = json.loads(line)
                    self.data[d["k"]] = d["v"]
                except Exception:
                    continue

    @staticmethod
    def key(model: str, system: str, user: str, schema: dict | None = None) -> str:
        tail = "" if schema is None else "|" + json.dumps(schema, sort_keys=True)
        return hashlib.sha256(f"{C.PROMPT_VERSION}|{model}|{system}|{user}{tail}".encode()).hexdigest()

    def add(self, items: list[tuple[str, str]]):
        with open(self.path, "a") as fh:
            for k, v in items:
                self.data[k] = v
                fh.write(json.dumps({"k": k, "v": v}) + "\n")


class Engine:
    def __init__(self, cache_path: Path, gpu_frac: float = 0.90, model: str | None = None,
                 structured_backend: str = "auto"):
        if DRY_RUN:
            self.checkpoint = {"model": f"stand-in:{model}" if model else "stand-in", "dtype": "none", "quantization": None}
        elif model:
            self.checkpoint = {"model": model, "dtype": "bfloat16", "quantization": None}
        else:
            self.checkpoint = choose_checkpoint()
        self.structured_backend = structured_backend
        self.cache = Cache(cache_path)
        self.n_model_calls = 0
        if DRY_RUN:
            self.llm = None
            return
        hf_token()
        from vllm import LLM
        kw = dict(model=self.checkpoint["model"], dtype=self.checkpoint["dtype"], max_model_len=MAX_LEN,
                  gpu_memory_utilization=gpu_frac, seed=0, enable_prefix_caching=True,
                  structured_outputs_config={"backend": structured_backend})
        if self.checkpoint["quantization"]:
            kw["quantization"] = self.checkpoint["quantization"]
        self.llm = LLM(**kw)
        self.tokenizer = self.llm.get_tokenizer()

    def generate(self, prompts: list[tuple]) -> list[str]:
        """prompts: (system, user) or (system, user, json_schema)."""
        model = self.checkpoint["model"]
        keys = [Cache.key(model, p[0], p[1], p[2] if len(p) > 2 else None) for p in prompts]
        todo, seen = [], set()
        for i, k in enumerate(keys):
            if k not in self.cache.data and k not in seen:
                todo.append((i, k))
                seen.add(k)
        if todo:
            if DRY_RUN:
                from .agents import standin_generate
                texts = standin_generate([prompts[i] for i, _ in todo])
            else:
                from vllm import SamplingParams
                chats = [self.tokenizer.apply_chat_template([{"role": "system", "content": prompts[i][0]},
                                                             {"role": "user", "content": prompts[i][1]}],
                                                            tokenize=False, add_generation_prompt=True)
                         for i, _ in todo]
                params = []
                for i, _ in todo:
                    schema = prompts[i][2] if len(prompts[i]) > 2 else None
                    if schema is None:
                        params.append(SamplingParams(max_tokens=MAX_TOKENS, temperature=0.0, seed=0))
                    else:
                        from vllm.sampling_params import StructuredOutputsParams
                        params.append(SamplingParams(max_tokens=MAX_TOKENS_CONSTRAINED, temperature=0.0, seed=0,
                                                     structured_outputs=StructuredOutputsParams(
                                                         json=schema, disable_any_whitespace=True)))
                outs = self.llm.generate(chats, params, use_tqdm=False)
                texts = [o.outputs[0].text for o in outs]
            self.n_model_calls += len(todo)
            self.cache.add([(k, t) for (_, k), t in zip(todo, texts)])
        return [self.cache.data[k] for k in keys]

    def close(self):
        try:
            import gc
            import torch
            del self.llm
            gc.collect()
            torch.cuda.empty_cache()
        except Exception:
            pass
