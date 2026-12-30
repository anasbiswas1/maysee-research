"""Live transport lane (plan v2, Section 8.7): local HTTP providers behind a fault-injecting proxy,
a real HTTP client whose exceptions and status codes are classified by `evidence.classify`, and a
schedule that sends every attempt over the network.

What is real here: sockets, HTTP requests and responses, the client's exceptions (connection refused,
name resolution failure, TLS handshake failure against a plain-HTTP port, read timeout after the
request was written, connection reset after the write, gateway 502/503/504), and the providers' own
append-only logs, which are the ground truth for receipts and co-visibility. What is still scheduled:
which fault hits which attempt (the frozen nominal or stress schedule, so live runs are comparable with
the simulator), boundary outages and the providers' index delay, on the engine's logical clock. A
pre-write exception is emulated by not sending. Lookups and late replies use the providers' status
endpoint and the proxy's late-reply channel.
"""
from __future__ import annotations

import asyncio
import json
import logging
import socket
import threading
import time
from pathlib import Path

import requests
from aiohttp import web

from . import evidence as EV
from .faults import FaultSchedule
from .world import LOCAL

logging.getLogger("aiohttp").setLevel(logging.CRITICAL)
logging.getLogger("aiohttp.server").setLevel(logging.CRITICAL)
logging.getLogger("aiohttp.access").setLevel(logging.CRITICAL)

CLIENT_TIMEOUT = (0.5, 0.4)      # connect, read (seconds)
PROXY_HOLD = 1.2                 # how long the proxy sits on a dropped request or response


def _free_port() -> int:
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return port


class Farm:
    """Providers and proxy for one topology, on a background asyncio loop."""

    def __init__(self, topo, log_dir: Path):
        self.topo = topo
        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(parents=True, exist_ok=True)
        self.faults: dict[str, dict] = {}        # attempt id -> intended fault
        self.index: dict[tuple, tuple] = {}      # (run, eid, key) -> (arrival_step, G)
        self.late_store: dict[str, dict] = {}    # attempt id -> provider response held by the proxy
        self.received_aids: dict[str, set] = {}  # run -> attempt ids the providers logged
        self.provider_port = _free_port()
        self.proxy_port = _free_port()
        self.closed_port = _free_port()          # nothing listens here: connections are refused
        self.loop = asyncio.new_event_loop()
        self._ready = threading.Event()
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._session = None

    # ------------------------------------------------------------------ servers
    def _run(self):
        asyncio.set_event_loop(self.loop)
        self.loop.run_until_complete(self._start())
        self._ready.set()
        self.loop.run_forever()

    async def _start(self):
        import aiohttp
        self._session = aiohttp.ClientSession()
        prov = web.Application()
        prov.router.add_post("/p/{eid}/role", self._provider_role)
        prov.router.add_get("/p/{eid}/status/{key}", self._provider_status)
        prox = web.Application()
        prox.router.add_post("/x/{eid}/role", self._proxy_role)
        prox.router.add_get("/x/{eid}/late/{aid}", self._proxy_late)
        self._runners = []
        for app, port in ((prov, self.provider_port), (prox, self.proxy_port)):
            runner = web.AppRunner(app, access_log=None)
            await runner.setup()
            await web.TCPSite(runner, "127.0.0.1", port).start()
            self._runners.append(runner)

    def start(self):
        self._thread.start()
        self._ready.wait(10)
        return self

    def stop(self):
        async def _stop():
            await self._session.close()
            for r in self._runners:
                await r.cleanup()
        fut = asyncio.run_coroutine_threadsafe(_stop(), self.loop)
        try:
            fut.result(10)
        except Exception:
            pass
        self.loop.call_soon_threadsafe(self.loop.stop)
        self._thread.join(5)

    # ------------------------------------------------------------------ provider: logs every request it receives
    async def _provider_role(self, request):
        eid = request.match_info["eid"]
        body = await request.json()
        run = request.headers.get("X-Run", "run")
        tb = self.topo.true_boundary(eid)
        rec = {"aid": body["aid"], "key": body["key"], "case": body["case"], "fields": body["fields"],
               "eid": eid, "true": tb, "step": body["step"]}
        d = self.log_dir / run
        d.mkdir(parents=True, exist_ok=True)
        with open(d / f"{tb}.jsonl", "a") as fh:
            fh.write(json.dumps(rec) + "\n")
        self.received_aids.setdefault(run, set()).add(body["aid"])
        G = float(request.headers.get("X-Index-Delay", "0"))
        self.index[(run, eid, body["key"])] = (int(body["step"]), G)
        return web.json_response({"result": f"done:{body['aid']}", "eid": eid})

    async def _provider_status(self, request):
        eid, key = request.match_info["eid"], request.match_info["key"]
        run = request.headers.get("X-Run", "run")
        now = float(request.query.get("now", "0"))
        hit = self.index.get((run, eid, key))
        ok = hit is not None and now >= hit[0] + hit[1]
        return web.json_response({"status": "RECEIVED" if ok else "NOT_RECEIVED"})

    # ------------------------------------------------------------------ proxy: injects the scheduled fault
    async def _forward(self, eid, request, raw):
        url = f"http://127.0.0.1:{self.provider_port}/p/{eid}/role"
        headers = {k: v for k, v in request.headers.items() if k.startswith("X-")}
        async with self._session.post(url, data=raw, headers={**headers, "Content-Type": "application/json"}) as r:
            return await r.json()

    async def _proxy_role(self, request):
        eid = request.match_info["eid"]
        raw = await request.read()
        aid = request.headers.get("X-Attempt", "")
        f = self.faults.get(aid, {"mode": "pass"})
        mode = f["mode"]
        if mode == "pass":
            return web.json_response(await self._forward(eid, request, raw))
        if mode == "drop_request":
            await asyncio.sleep(PROXY_HOLD)
            return web.Response(status=504)
        if mode == "drop_response":
            resp = await self._forward(eid, request, raw)
            if f.get("late"):
                self.late_store[aid] = resp
            await asyncio.sleep(PROXY_HOLD)
            return web.Response(status=504)
        if mode == "reset":
            if f.get("forward"):
                resp = await self._forward(eid, request, raw)
                if f.get("late"):
                    self.late_store[aid] = resp
            request.transport.abort()
            return web.Response(status=500)
        if mode == "gateway":
            if f.get("forward"):
                resp = await self._forward(eid, request, raw)
                if f.get("late"):
                    self.late_store[aid] = resp
            return web.Response(status=int(f["code"]))
        return web.Response(status=500)

    async def _proxy_late(self, request):
        aid = request.match_info["aid"]
        if aid in self.late_store:
            return web.json_response(self.late_store[aid])
        return web.Response(status=404)

    # ------------------------------------------------------------------ ground truth from the providers' logs
    def receipts(self, run: str) -> dict[str, list[dict]]:
        d = self.log_dir / run
        out: dict[str, list[dict]] = {}
        if not d.exists():
            return out
        for p in d.glob("*.jsonl"):
            for line in p.read_text().splitlines():
                rec = json.loads(line)
                out.setdefault(rec["aid"], []).append(rec)
        return out


# ---------------------------------------------------------------------- client side
_session = requests.Session()


def classify_exception(exc: Exception) -> str:
    txt = repr(exc)
    if isinstance(exc, requests.exceptions.SSLError):
        return "tls_handshake_failure"
    if isinstance(exc, requests.exceptions.ConnectTimeout):
        return "connect_timeout"
    if isinstance(exc, requests.exceptions.ReadTimeout):
        return "read_timeout"
    if isinstance(exc, requests.exceptions.ConnectionError):
        if "NameResolution" in txt or "Name or service not known" in txt or "Failed to resolve" in txt \
                or "getaddrinfo" in txt or "nodename nor servname" in txt:
            return "dns_failure"
        if "Connection refused" in txt or "ConnectionRefusedError" in txt or "NewConnectionError" in txt:
            return "connection_refused"
        if "RemoteDisconnected" in txt or "Connection aborted" in txt or "ConnectionResetError" in txt \
                or "BrokenPipe" in txt or "IncompleteRead" in txt:
            return "reset_after_write"
    return "no_reply"


def http_send(url: str, payload: dict, headers: dict) -> tuple[str, dict | None]:
    try:
        r = _session.post(url, json=payload, headers=headers, timeout=CLIENT_TIMEOUT)
    except Exception as exc:  # the class of the failure is the evidence
        return classify_exception(exc), None
    if r.status_code == 200:
        return "reply", r.json()
    if r.status_code in (502, 503, 504):
        return f"gateway_{r.status_code}", None
    return "no_reply", None


class LiveSchedule(FaultSchedule):
    """Same outages, variants and intended faults as the frozen schedule; every attempt is sent over HTTP
    and its outcome is what the client observes; receipts come from the providers' logs."""

    def __init__(self, base: FaultSchedule, farm: Farm, run: str, case_names: list[str]):
        self.__dict__.update(base.__dict__)
        self.base = base
        self.farm = farm
        self.run = run
        self.case_names = case_names
        self.trace: list[dict] = []

    def _url(self, eid: str, mechanism: str) -> str:
        if mechanism == "connection_refused" or mechanism == "connect_timeout":
            return f"http://127.0.0.1:{self.farm.closed_port}/x/{eid}/role"
        if mechanism == "dns_failure":
            return f"http://provider-{eid}.invalid/x/{eid}/role"
        if mechanism == "tls_handshake_failure":
            return f"https://127.0.0.1:{self.farm.proxy_port}/x/{eid}/role"
        return f"http://127.0.0.1:{self.farm.proxy_port}/x/{eid}/role"

    def draw(self, case_idx, role, attempt_no, eid, t_send, variant=None):
        intended = self.base.draw(case_idx, role, attempt_no, eid, t_send, variant)
        if self.topo.endpoints[eid].declared == LOCAL:
            return intended
        aid = f"{self.run}|{case_idx}|{variant}|{role}|{attempt_no}"
        sig = intended["signal"]
        cls = EV.classify(sig)
        fault = {"mode": "pass"}
        if cls == EV.UNKNOWN:
            fwd = bool(intended["received"])
            if sig in ("read_timeout", "no_reply"):
                fault = {"mode": "drop_response" if fwd else "drop_request", "late": intended["late"]}
            elif sig == "reset_after_write":
                fault = {"mode": "reset", "forward": fwd, "late": intended["late"]}
            else:
                fault = {"mode": "gateway", "code": int(sig.split("_")[1]), "forward": fwd, "late": intended["late"]}
        self.farm.faults[aid] = fault
        payload = {"aid": aid, "key": f"{case_idx}|{variant}|{role}|{eid}", "case": self.case_names[case_idx],
                   "fields": sorted(self._fields_hint(role)), "step": t_send}
        headers = {"X-Attempt": aid, "X-Run": self.run, "X-Index-Delay": f"{intended['G']:.4f}",
                   "Idempotency-Key": payload["key"]}
        if sig == "pre_write_exception":
            observed, resp = "pre_write_exception", None          # emulated: the dispatcher fails before writing
        else:
            mech = sig if cls == EV.FAILPRE else "proxy"
            observed, resp = http_send(self._url(eid, mech), payload, headers)
        received = aid in self.farm.received_aids.get(self.run, set())
        self.trace.append({"aid": aid, "eid": eid, "intended": sig, "observed": observed,
                           "intended_class": cls, "observed_class": EV.classify(observed),
                           "intended_received": bool(intended["received"]), "received": received})
        return {"signal": observed, "received": received, "late": bool(intended["late"]) and received,
                "G": intended["G"], "aid": aid, "key_live": payload["key"]}

    def _fields_hint(self, role):
        from . import families as FAM
        return FAM.fields_of(self.topo.family, role)

    def late_reply(self, attempt, t):
        aid = getattr(attempt, "aid", None)
        if not aid:
            return False
        try:
            r = _session.get(f"http://127.0.0.1:{self.farm.proxy_port}/x/{attempt.endpoint}/late/{aid}", timeout=2)
            return r.status_code == 200
        except Exception:
            return False

    def lookup(self, attempt, t):
        key = attempt.key_live if getattr(attempt, "key_live", None) else None
        if key is None:
            return "NOT_RECEIVED"
        try:
            r = _session.get(f"http://127.0.0.1:{self.farm.provider_port}/p/{attempt.endpoint}/status/{key}",
                             params={"now": t}, headers={"X-Run": self.run}, timeout=2)
            return r.json()["status"]
        except Exception:
            return "NOT_RECEIVED"


# ---------------------------------------------------------------------- one live batch
def run_live_batch(arm: str, regime: str, family: str, seed: int, idx: int, population: str, log_root: Path,
                   n_cases: int | None = None, w_set: float | None = None) -> dict:
    """Run one batch through the real HTTP transport and audit co-visibility from the providers' logs."""
    from . import arms as ARMS
    from . import families as FAM
    from . import policy as P
    from . import suite
    from .dispatcher import Engine
    topo = suite.topology(regime, family, seed, idx)
    base = suite.schedule(topo, seed, idx, population)
    cs = suite.load_cases(family, seed, idx)
    n = len(cs) if n_cases is None else min(n_cases, len(cs))
    run = f"{arm}_{regime}_{family}_s{seed}_t{idx}_{population}"
    farm = Farm(topo, Path(log_root) / run).start()
    try:
        live = LiveSchedule(base, farm, run, [c["case"] for c in cs])
        eng = Engine(ARMS.spec(arm, w_set), topo, live, family)
        runs = []
        t0 = time.time()
        for ci in range(n):
            for v in live.variants():
                runs.append(eng.run(ci, v))
        seconds = time.time() - t0
        # audit from the providers' own logs: which true boundaries hold which fields, per case and variant
        rec = farm.receipts(run)
        held: dict[tuple, dict] = {}
        for aid, entries in rec.items():
            _, ci, v, role, _ = aid.split("|")
            for e in entries:
                for f in e["fields"]:
                    held.setdefault((int(ci), v), {}).setdefault(f, set()).add(e["true"])
        forbidden = FAM.forbidden(family)
        log_vio = {k: P.truth_violation({f: frozenset(b) for f, b in d.items()}, forbidden) for k, d in held.items()}
        engine_vio = {(r["case_idx"], str(r["variant"])): r["violation"] for r in runs}
        agree_vio = sum(int(log_vio.get(k, False) == v) for k, v in engine_vio.items())
        trace = live.trace
    finally:
        farm.stop()
    return {"arm": arm, "run": run, "runs": runs, "trace": trace, "seconds": seconds,
            "log_violations": int(sum(log_vio.values())), "engine_violations": int(sum(engine_vio.values())),
            "vio_agreement": agree_vio, "n_runs": len(runs)}
