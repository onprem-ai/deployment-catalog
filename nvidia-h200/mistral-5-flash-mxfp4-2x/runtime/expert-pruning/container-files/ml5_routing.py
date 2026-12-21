"""Per-expert routing statistics of Mistral 5 on Mistral's vLLM fork, for ranking experts before pruning.

Switched on by ML5_ROUTING=1 (sitecustomize.py of the profile's container-files). The model's own
routing function (`sigmoid_bias_routing`, the one call every routed MoE of the target model makes) is
wrapped: what it returns, the top-k expert ids and their renormalized weights, is summed per sublayer
and expert in fixed GPU buffers: the routed-token count and the sum, sum of squares and maximum of the
gate weight. Padding rows (expert id -1) are not counted. The MTP layer is not counted.

The wrapper is tensor operations only, so it counts alike in an eager forward and in a captured CUDA
graph; it cannot tell prompt tokens from generated tokens. The profiling client gets the two apart by
running a corpus twice, once with one answer token and once with the answers, and subtracting
(scripts/routing_split.py). Run the profiling deployment without speculative decoding (each generated
token passes the target model once) and without prefix caching (every prompt token is routed in both
runs).

On Hopper every tensor-parallel rank routes every token (the fork's per-rank routing, SP residual, is
SM100 only), so rank 0's file is the statistic; the client checks that the ranks agree.

Routes on the API server:
  POST /routing/control {"routing": "<suite>"}  arms a suite; switching to another suite (or "") writes
       the finished one to rank<r>/routing-<suite>.pt ({sublayer: {counts, weight_sum, weight_sq,
       weight_max}}, float64 on CPU, the sublayer as the checkpoint numbers it) and zeroes the buffers.
  GET  /routing/status   the control file, each rank's heartbeat and the files the ranks wrote.
  GET  /routing/file?name=rank0/routing-<suite>.pt
Work directory: ML5_ROUTING_WORK (default /tmp/ml5-routing), shared by the ranks and the API servers.
"""
import json
import os
import re
import sys
import threading
import time
import traceback

WORK = os.environ.get("ML5_ROUTING_WORK", "/tmp/ml5-routing")
CONTROL = os.path.join(WORK, "control.json")
_BLOCK = re.compile(r"(?:^|\.)layers\.(\d+)\.mlp$")
KEYS = ("counts", "weight_sum", "weight_sq", "weight_max")
MIXERS = "M*"


def _log(msg):
    print("[ml5-routing] " + msg, file=sys.stderr, flush=True)


def block_to_sublayer(pattern):
    out, block = {}, -1
    for i, symbol in enumerate(pattern):
        if symbol in MIXERS:
            block += 1
            out[block] = i
    return out


class _Counter:
    """The buffers of one routed MoE. One spare bin after the experts takes the padding rows."""

    def __init__(self, sublayer, num_experts, on):
        import torch
        self.sublayer = sublayer
        self.e = num_experts
        self.on = on
        self.bufs = {k: torch.zeros((num_experts + 1,), dtype=torch.float64, device=on.device) for k in KEYS}

    def add(self, weights, ids):
        import torch
        if self.bufs["counts"].device != ids.device:
            # The model was built on another device than it runs on: move once, before any graph is captured.
            self.on = RUNTIME.switch(ids.device)
            self.bufs = {k: b.to(ids.device) for k, b in self.bufs.items()}
        flat = ids.reshape(-1).long()
        idx = torch.where(flat >= 0, flat, torch.full_like(flat, self.e))
        w = weights.reshape(-1).double()
        on = self.on.expand(idx.shape[0])
        wv = w * on
        self.bufs["counts"].index_add_(0, idx, on)
        self.bufs["weight_sum"].index_add_(0, idx, wv)
        self.bufs["weight_sq"].index_add_(0, idx, wv * w)
        self.bufs["weight_max"].scatter_reduce_(0, idx, wv, reduce="amax")


class _Runtime:
    def __init__(self):
        self.counters = {}       # id(router_biases) -> _Counter
        self.on = {}             # device -> 0-dim float64 tensor, 1 while a suite is armed
        self.suite = ""
        self.thread = None
        self.errors = []
        self.lock = threading.Lock()

    def rank(self):
        try:
            from vllm.distributed.parallel_state import get_tensor_model_parallel_rank
            return int(get_tensor_model_parallel_rank())
        except Exception:
            return 0

    def rank_dir(self):
        d = os.path.join(WORK, "rank%s" % self.rank())
        os.makedirs(d, exist_ok=True)
        return d

    def switch(self, device):
        import torch
        on = self.on.get(device)
        if on is None:
            on = torch.full((), 1.0 if self.suite else 0.0, dtype=torch.float64, device=device)
            self.on[device] = on
        return on

    def register(self, moe, config, prefix):
        import torch
        biases = getattr(moe, "router_biases", None)
        m = _BLOCK.search(prefix)
        sub = block_to_sublayer(getattr(config, "hybrid_layer_pattern", "")).get(int(m.group(1))) if m else None
        if biases is None or sub is None:
            return   # the MTP layer, or a MoE without load-balancing biases
        self.counters[id(biases)] = _Counter(sub, int(biases.numel()), self.switch(biases.device))
        if self.thread is None:
            self.thread = threading.Thread(target=self._control_loop, daemon=True)
            self.thread.start()

    def set_suite(self, suite):
        import torch
        with self.lock:
            if self.suite:
                self._flush(self.suite)
            for c in self.counters.values():
                for b in c.bufs.values():
                    b.zero_()
            for t in self.on.values():
                t.fill_(1.0 if suite else 0.0)
            for device in self.on:
                if device.type == "cuda":
                    torch.cuda.synchronize(device)
            self.suite = suite
        _log("rank %s: routing suite %r" % (self.rank(), suite))

    def _flush(self, suite):
        import torch
        for device in self.on:
            if device.type == "cuda":
                torch.cuda.synchronize(device)
        out = {c.sublayer: {k: b[: c.e].detach().cpu().clone() for k, b in c.bufs.items()}
               for c in self.counters.values()}
        path = os.path.join(self.rank_dir(), "routing-%s.pt" % suite)
        torch.save(out, path + ".partial")
        os.replace(path + ".partial", path)
        slots = sum(float(v["counts"].sum()) for v in out.values()) / max(1, len(out))
        _log("rank %s: saved routing %s (%d sublayers, %.0f routed slots per sublayer)"
             % (self.rank(), suite, len(out), slots))

    def _control_loop(self):
        last_mtime = None
        while True:
            time.sleep(0.2)
            try:
                st = os.stat(CONTROL)
            except FileNotFoundError:
                continue
            if st.st_mtime_ns == last_mtime:
                continue
            last_mtime = st.st_mtime_ns
            try:
                ctl = json.load(open(CONTROL))
                if (ctl.get("routing") or "") != self.suite and self.counters:
                    self.set_suite(ctl.get("routing") or "")
                with open(os.path.join(self.rank_dir(), "heartbeat.json"), "w") as f:
                    json.dump({"rank": self.rank(), "sublayers": len(self.counters), "suite": self.suite,
                               "errors": self.errors[-20:], "time": time.time()}, f)
            except Exception as e:  # report, never kill serving
                self.errors.append("control: %s: %s" % (type(e).__name__, e))
                _log(traceback.format_exc())


RUNTIME = _Runtime()


def install(moe_module):
    """Wrap the routing function and MistralLatentMoE.__init__ of the fork's moe module."""
    if getattr(moe_module.sigmoid_bias_routing, "_ml5_routing", False):
        return
    original = moe_module.sigmoid_bias_routing

    def sigmoid_bias_routing(hidden_states, gating_output, topk, renormalize, *, router_biases, **kwargs):
        weights, ids = original(hidden_states, gating_output, topk, renormalize, router_biases=router_biases, **kwargs)
        counter = RUNTIME.counters.get(id(router_biases))
        if counter is not None:
            try:
                counter.add(weights, ids)
            except Exception as e:  # report and stop counting this MoE, never kill serving
                RUNTIME.counters.pop(id(router_biases), None)
                RUNTIME.errors.append("sublayer %s: %s: %s" % (counter.sublayer, type(e).__name__, e))
                _log(traceback.format_exc())
        return weights, ids

    sigmoid_bias_routing._ml5_routing = True
    moe_module.sigmoid_bias_routing = sigmoid_bias_routing

    cls = moe_module.MistralLatentMoE
    original_init = cls.__init__

    def __init__(self, *, vllm_config, config, prefix, **kwargs):
        original_init(self, vllm_config=vllm_config, config=config, prefix=prefix, **kwargs)
        try:
            RUNTIME.register(self, config, prefix)
        except Exception as e:  # report, never kill serving
            RUNTIME.errors.append("register %s: %s: %s" % (prefix, type(e).__name__, e))
            _log(traceback.format_exc())

    cls.__init__ = __init__
    _log("routing counters installed")


def add_routes(app_module):
    """Add the /routing routes to every FastAPI app the fork's build_app returns."""
    if getattr(app_module.build_app, "_ml5_routing", False):
        return
    from fastapi import Request
    from fastapi.responses import FileResponse, JSONResponse

    original = app_module.build_app
    os.makedirs(WORK, exist_ok=True)

    async def control(request: Request):
        body = await request.json()
        ctl = json.load(open(CONTROL)) if os.path.exists(CONTROL) else {}
        ctl.update(body)
        tmp = "%s.%d.tmp" % (CONTROL, os.getpid())
        with open(tmp, "w") as f:
            json.dump(ctl, f)
        os.replace(tmp, CONTROL)
        return JSONResponse(ctl)

    async def status():
        out = {"control": json.load(open(CONTROL)) if os.path.exists(CONTROL) else {}, "ranks": {}, "files": []}
        for root, _d, files in os.walk(WORK):
            for fn in files:
                p = os.path.join(root, fn)
                rel = os.path.relpath(p, WORK)
                if fn == "heartbeat.json":
                    try:
                        out["ranks"][rel.split("/")[0]] = json.load(open(p))
                    except Exception:
                        pass
                elif fn.endswith(".pt"):
                    out["files"].append([rel, os.path.getsize(p)])
        return JSONResponse(out)

    async def file(name: str):
        p = os.path.realpath(os.path.join(WORK, name))
        if not p.startswith(os.path.realpath(WORK) + "/") or not os.path.isfile(p):
            return JSONResponse({"error": "no such file"}, status_code=404)
        return FileResponse(p)

    def build_app(*args, **kwargs):
        app = original(*args, **kwargs)
        try:
            app.add_api_route("/routing/control", control, methods=["POST"])
            app.add_api_route("/routing/status", status, methods=["GET"])
            app.add_api_route("/routing/file", file, methods=["GET"])
            _log("routes /routing/* added")
        except Exception:
            _log(traceback.format_exc())
        return app

    build_app._ml5_routing = True
    app_module.build_app = build_app
