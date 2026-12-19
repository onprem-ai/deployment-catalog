"""Per-expert routing statistics of DeepSeek V4.1 Flash on SGLang, for ranking experts before pruning.

Switched on by DSV41_ROUTING=1 (sitecustomize.py of this folder). A hook on each target layer's router
(`mlp.gate`, whose output are the router logits; the DSpark drafter is not hooked) recomputes the
text-token routing: sqrtsoftplus scores plus the gate's correction bias, top-k, weights renormalized as
the layer does. The router is the one call every MoE path shares: V4.1 routes through `vision_topk` (it
has an image-token bias) or fused graph kernels, not through `TopK`, and the flashinfer backends return
no expert ids. Per layer and expert it accumulates the routed-token count and the sum, sum of squares
and maximum of the gate weight in fixed GPU buffers, separately for prompt tokens and generated tokens:
an eager forward (prefill) writes the prompt buffers, a forward SGLang captures into a CUDA graph
(decode) writes the decode buffers, so every graph replay counts its tokens there. Run without
speculative decoding and with a graph for every batch size up to --max-running-requests, so the decode
counts are exactly the generated tokens (no rejected draft tokens, no padding rows).

Routes on SGLang's HTTP server:
  POST /routing/control {"routing": "<suite>"}  arms a suite; switching to another suite (or "") writes
       the finished one to rank<r>/routing-<suite>.pt ({layer: {counts, weight_sum, weight_sq,
       weight_max, "decode": {the same four}}}, float64 on CPU; the top-level keys are the prompt tokens)
       and zeroes the buffers.
  GET  /routing/status   the control file, each rank's heartbeat and the files the ranks wrote.
  GET  /routing/file?name=rank0/routing-<suite>.pt
Work directory: DSV41_ROUTING_WORK (default /tmp/routing), shared by the ranks and the HTTP server.
"""
import json
import os
import re
import sys
import threading
import time
import traceback

WORK = os.environ.get("DSV41_ROUTING_WORK", "/tmp/routing")
CONTROL = os.path.join(WORK, "control.json")
_LAYER = re.compile(r"(?:^|\.)layers\.(\d+)\.")


def _log(msg):
    print("[routing41] " + msg, file=sys.stderr, flush=True)


class _Runtime:
    def __init__(self):
        self.rank = None
        self.device = None
        self.thread = None
        self.errors = []
        self.routing = []        # (layer, buffers dict) of the target model's router hooks
        self.routing_on = {}     # device -> 0-dim float64 tensor, 1 while a suite is armed
        self.routing_suite = ""

    def rank_dir(self):
        d = os.path.join(WORK, "rank%s" % self.rank)
        os.makedirs(d, exist_ok=True)
        return d

    def attach(self, model):
        import torch.distributed as dist
        if self.rank is None:
            self.rank = dist.get_rank() if dist.is_available() and dist.is_initialized() else 0
        self._attach_routing(model)
        if self.thread is None:
            self.thread = threading.Thread(target=self._control_loop, daemon=True)
            self.thread.start()

    def _attach_routing(self, model):
        import torch
        n = 0
        mods = dict(model.named_modules())
        for name, gate in mods.items():
            if not name.endswith(".mlp.gate") or getattr(gate, "e_score_correction_bias", None) is None:
                continue
            topk = getattr(mods.get(name[: -len(".gate")]), "topk", None)
            cfg = getattr(topk, "topk_config", None)
            m = _LAYER.search(name)
            if cfg is None or not m:
                self.errors.append("no top-k config or layer index for %s" % name)
                continue
            layer = int(m.group(1))
            if cfg.scoring_func != "sqrtsoftplus" or cfg.use_grouped_topk:
                self.errors.append("layer %s scoring %s not supported" % (layer, cfg.scoring_func))
                continue
            bias = gate.e_score_correction_bias
            device = bias.device
            if self.device is None and device.type == "cuda":
                self.device = device
            e = int(bias.numel())
            bufs = {phase: {k: torch.zeros((e,), dtype=torch.float64, device=device)
                            for k in ("counts", "weight_sum", "weight_sq", "weight_max")}
                    for phase in ("prompt", "decode")}
            on = self.routing_on.get(device)
            if on is None:
                on = torch.zeros((), dtype=torch.float64, device=device)
                self.routing_on[device] = on
            gate.register_forward_hook(self._make_hook(bias, int(cfg.top_k), bool(cfg.renormalize), bufs, on))
            self.routing.append((layer, bufs))
            n += 1
        _log("rank %s: routing counters on %d MoE gates" % (self.rank, n))

    def _make_hook(self, bias, k, renorm, phases, on):
        import torch
        import torch.nn.functional as F

        def hook(_mod, _args, logits):
            if not isinstance(logits, torch.Tensor) or logits.dim() != 2 or logits.shape[0] == 0:
                return None
            capturing = torch.cuda.is_available() and torch.cuda.is_current_stream_capturing()
            bufs = phases["decode" if capturing else "prompt"]
            t = logits.shape[0]
            scores = F.softplus(logits.float()).sqrt()
            ids = torch.topk(scores + bias.float().unsqueeze(0), k, dim=-1, sorted=False).indices
            w = scores.gather(1, ids).double()
            if renorm:
                w = w / w.sum(-1, keepdim=True).clamp_min(1e-20)
            vm = on.expand(t * k)
            flat = ids.reshape(-1)
            wv = w.reshape(-1) * vm
            bufs["counts"].index_add_(0, flat, vm)
            bufs["weight_sum"].index_add_(0, flat, wv)
            bufs["weight_sq"].index_add_(0, flat, wv * w.reshape(-1))
            bufs["weight_max"].scatter_reduce_(0, flat, wv, reduce="amax")
            return None
        return hook

    def set_suite(self, suite):
        import torch
        if self.routing_suite:
            self._flush(self.routing_suite)
        for _l, phases in self.routing:
            for bufs in phases.values():
                for b in bufs.values():
                    b.zero_()
        for t in self.routing_on.values():
            t.fill_(1.0 if suite else 0.0)
        if self.device is not None:
            torch.cuda.synchronize(self.device)
        self.routing_suite = suite
        _log("rank %s: routing suite %r" % (self.rank, suite))

    def _flush(self, suite):
        import torch
        if self.device is not None:
            torch.cuda.synchronize(self.device)
        out = {}
        for layer, phases in self.routing:
            out[layer] = {k: b.detach().cpu().clone() for k, b in phases["prompt"].items()}
            out[layer]["decode"] = {k: b.detach().cpu().clone() for k, b in phases["decode"].items()}
        path = os.path.join(self.rank_dir(), "routing-%s.pt" % suite)
        torch.save(out, path + ".partial")
        os.replace(path + ".partial", path)
        n = max(1, len(out))
        pt = sum(float(v["counts"].sum()) for v in out.values()) / n
        dt = sum(float(v["decode"]["counts"].sum()) for v in out.values()) / n
        _log("rank %s: saved routing %s (%d layers; routed slots per layer: %.0f prompt, %.0f decode)"
             % (self.rank, suite, len(out), pt, dt))

    def _control_loop(self):
        import torch
        if self.device is not None:
            torch.cuda.set_device(self.device)  # never touch another rank's GPU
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
                if (ctl.get("routing") or "") != self.routing_suite and self.routing:
                    self.set_suite(ctl.get("routing") or "")
                with open(os.path.join(self.rank_dir(), "heartbeat.json"), "w") as f:
                    json.dump({"rank": self.rank, "routing_layers": len(self.routing),
                               "routing_suite": self.routing_suite, "errors": self.errors[-20:],
                               "time": time.time()}, f)
            except Exception as e:  # report, never kill serving
                self.errors.append("control: %s: %s" % (type(e).__name__, e))
                _log(traceback.format_exc())


RUNTIME = _Runtime()


def add_routes(module):
    """Add the /routing routes to SGLang's FastAPI app (HTTP server process)."""
    from fastapi import Request
    from fastapi.responses import FileResponse, JSONResponse

    app = module.app
    os.makedirs(WORK, exist_ok=True)

    async def control(request: Request):
        body = await request.json()
        ctl = json.load(open(CONTROL)) if os.path.exists(CONTROL) else {}
        ctl.update(body)
        tmp = CONTROL + ".tmp"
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
                else:
                    out["files"].append([rel, os.path.getsize(p)])
        return JSONResponse(out)

    async def file(name: str):
        p = os.path.realpath(os.path.join(WORK, name))
        if not p.startswith(os.path.realpath(WORK) + "/") or not os.path.isfile(p):
            return JSONResponse({"error": "no such file"}, status_code=404)
        return FileResponse(p)

    app.add_api_route("/routing/control", control, methods=["POST"])
    app.add_api_route("/routing/status", status, methods=["GET"])
    app.add_api_route("/routing/file", file, methods=["GET"])
    _log("routes /routing/* added")
