"""Recover the 1017 refusal direction from the published overlay, for a load-time bake on other weights.

Usage: derive_directions.py BASE_DIR OVERLAY_FILE LAMBDA OUT_NPZ

The overlay onprem-ai--DeepSeek-V4.1-Flash-1017-abl holds the 43 attention output projections (wo_b of
the 40 target layers and of the 3 DSpark drafter stages, weight and E8M0 block scale) of DeepSeek V4.1
Flash 1017, edited as W' = W - lambda r (r^T W) and re-quantized to FP8 (abl41.edit_wo_b). This script
reads each projection from the 1017 checkpoint in BASE_DIR (through model.safetensors.index.json) and
from the overlay, recovers r per layer, and writes OUT_NPZ with r [40, hidden] and r_draft [hidden]
(the drafter stages share one direction; their mean is taken and each stage is checked against it), the
format of ABL_BAKE_DIRECTIONS.

How: the top left singular vector of W - W' is a start, but FP8 rounding drops edits smaller than half a
step, more often on large weights, which biases it (cosine about 0.99 with the true direction on a
synthetic test of the real shape). refine() then fits r to the rounding interval of every edited byte
(cosine 1.000000 and lambda 2.1250 on the same test, from a start 5 % off).

Checks, each fatal when it fails:
- the fitted lambda is within 2 % of LAMBDA;
- re-baking the 1017 projection with the recovered r and LAMBDA reproduces the overlay: at least
  99 % of the weight bytes equal and the block scales identical.
Every layer's figures are printed, so the start-up log shows how close the recovery is.
"""
import json
import os
import struct
import sys
import time

import numpy as np
import torch

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import abl41  # noqa: E402

DT = {"F8_E4M3": torch.float8_e4m3fn, "F8_E8M0": torch.float8_e8m0fnu, "BF16": torch.bfloat16,
      "F32": torch.float32, "U8": torch.uint8}
LAMBDA_TOLERANCE = 0.02
BYTES_EQUAL_MIN = 0.99


def log(msg):
    print("derive_directions: " + msg, flush=True)


def read_tensors(path, names):
    """The named tensors of one safetensors file, read by offset."""
    out = {}
    with open(path, "rb") as f:
        n = struct.unpack("<Q", f.read(8))[0]
        header = json.loads(f.read(n))
        base = 8 + n
        for name in names:
            m = header[name]
            a, b = m["data_offsets"]
            f.seek(base + a)
            buf = bytearray(f.read(b - a))
            out[name] = torch.frombuffer(buf, dtype=torch.uint8).view(DT[m["dtype"]]).reshape(m["shape"])
    return out


def key(name):
    m = abl41._WO_B.match(name)
    return (m["kind"], int(m["idx"]), m["what"]) if m else None


def dequant(w, s):
    s = torch.pow(2.0, s.double() - 127.0) if s.dtype == torch.uint8 else s.float().double()
    S = s.repeat_interleave(abl41.BLOCK, 0).repeat_interleave(abl41.BLOCK, 1)
    return w.double() * S


def fp8_cells(w8, scale):
    """For each FP8 value times its block scale: the interval of real values that rounds to it.

    E4M3 is sign-magnitude, so the next value up in magnitude is the next byte; the cell is half way
    to each neighbour. Values at the largest magnitude (448) were possibly clamped: their cell has no
    outer bound (inf).
    """
    b = w8.view(torch.uint8).to(torch.int16)
    sign = (b >= 128)
    mag = b & 0x7F
    up = torch.clamp(mag + 1, max=0x7E)                 # 0x7E is 448; 0x7F is NaN
    down = torch.clamp(mag - 1, min=0)
    f = lambda m: m.to(torch.uint8).view(torch.float8_e4m3fn).double()
    v, vu, vd = f(mag), f(up), f(down)
    hi = (v + vu) / 2
    hi = torch.where(mag >= 0x7E, torch.full_like(hi, float("inf")), hi)
    lo = torch.where(mag == 0, -(v + vu) / 2, (v + vd) / 2)  # zero's cell is symmetric
    S = scale
    lo, hi = lo * S, hi * S
    neg = sign & (mag != 0)
    return torch.where(neg, -hi, lo), torch.where(neg, -lo, hi)


def refine(W, s0, w1, s1, r, rounds=8):
    """Pin a = lambda r row by row from the rounding cells of the edited weights.

    The edit is W' = Q(W - a c) with c = r^T W and Q the rounding to the FP8 grid of the overlay's
    block scales, so every element gives lo <= W - a_i c_j <= hi, an interval for a_i. Each row's
    a_i is the value that violates its intervals least (weighted squares, found by bisection, so a
    start that is slightly off does not empty the intersection), on the quarter of the columns with
    the largest |c_j|, and r = a / |a|; iterated, since c depends on r. Blocks whose scale the edit raised
    are left out: abl41.edit_wo_b keeps the original byte of an unmoved element there under the
    raised scale, so those values are not the rounding of the edit.
    """
    s = torch.pow(2.0, s1.double() - 127.0) if s1.dtype == torch.uint8 else s1.float().double()
    S = s.repeat_interleave(abl41.BLOCK, 0).repeat_interleave(abl41.BLOCK, 1)
    lo, hi = fp8_cells(w1, S)
    unraised = (s1.view(torch.uint8) == s0.view(torch.uint8)).repeat_interleave(abl41.BLOCK, 0).repeat_interleave(abl41.BLOCK, 1)
    lo = torch.where(unraised, lo, torch.full_like(lo, -float("inf")))
    hi = torch.where(unraised, hi, torch.full_like(hi, float("inf")))
    for _ in range(rounds):
        c = r @ W
        keep = c.abs() >= torch.quantile(c.abs().float(), 0.75).double()   # the columns with the largest edits
        cc, Wk, lok, hik = c[keep], W[:, keep], lo[:, keep], hi[:, keep]
        A, B = Wk - hik, Wk - lok                         # a_i c_j must lie in [A, B]
        width = torch.where(torch.isfinite(A) & torch.isfinite(B), B - A, torch.full_like(A, float("inf")))
        wgt = torch.where(torch.isfinite(width), 1.0 / width.clamp_min(1e-30) ** 2, torch.zeros_like(width))
        A = torch.where(torch.isfinite(A), A, torch.full_like(A, -1e30))
        B = torch.where(torch.isfinite(B), B, torch.full_like(B, 1e30))
        # a_i minimizes sum_j wgt (a c_j - clip(a c_j, A, B))^2: convex in a, so bisect on its slope
        span = 64.0                                       # |lambda r_i| <= lambda, a few units
        lo_a, hi_a = torch.full((W.shape[0],), -span, dtype=W.dtype), torch.full((W.shape[0],), span, dtype=W.dtype)
        for _ in range(40):
            mid = (lo_a + hi_a) / 2
            x = mid[:, None] * cc
            slope = (wgt * cc * (x - torch.minimum(torch.maximum(x, A), B))).sum(dim=1)
            hi_a = torch.where(slope > 0, mid, hi_a)
            lo_a = torch.where(slope > 0, lo_a, mid)
        a = (lo_a + hi_a) / 2
        r = a / a.norm()
    return r, a.norm()


def main(base_dir, overlay_path, lam, out):
    lam = float(lam)
    t0 = time.time()
    overlay = {key(n): t for n, t in abl41._read_overlay(overlay_path).items() if key(n)}
    index = json.load(open(os.path.join(base_dir, "model.safetensors.index.json")))["weight_map"]
    wanted = {}
    for name, shard in index.items():
        k = key(name)
        if k and k in overlay:
            wanted.setdefault(shard, []).append(name)
    base = {}
    for shard, names in sorted(wanted.items()):
        for name, t in read_tensors(os.path.join(base_dir, shard), names).items():
            base[key(name)] = t
    pairs = sorted({(k[0], k[1]) for k in overlay})
    if len(base) != len(overlay):
        raise SystemExit("base has %d of the overlay's %d tensors" % (len(base), len(overlay)))
    r_target, r_draft = {}, []
    for kind, idx in pairs:
        w0, s0 = base[(kind, idx, "weight")], base[(kind, idx, "scale")]
        w1, s1 = overlay[(kind, idx, "weight")], overlay[(kind, idx, "scale")]
        W = dequant(w0, s0)
        diff = W - dequant(w1, s1)
        u, sv, _ = torch.svd_lowrank(diff.float(), q=8, niter=6)
        ratio = float(sv[1] / sv[0])
        r0 = u[:, 0].double()
        r0 = r0 if float(r0 @ (diff @ (r0 @ W))) >= 0 else -r0
        r, lam_fit = refine(W, s0, w1, s1, r0)
        w2, s2, raised, eff = abl41.edit_wo_b(w0, s0, r, lam)
        equal = float((w2.view(torch.uint8) == w1.view(torch.uint8)).double().mean())
        scales_same = torch.equal(s2.view(torch.uint8), s1.view(torch.uint8))
        log("%s.%d: second/first singular value %.4f, rebake equals the overlay in %.4f of weight bytes, "
            "scales %s, effective lambda %.4f, fitted lambda %.4f" % (kind, idx, ratio, equal, "identical" if scales_same else "DIFFER", eff, lam_fit))
        if abs(float(lam_fit) / lam - 1) > LAMBDA_TOLERANCE or equal < BYTES_EQUAL_MIN or not scales_same:
            raise SystemExit("%s.%d: the overlay is not the expected edit of this base; refusing to bake" % (kind, idx))
        if kind == "mtp":
            r_draft.append(r)
        else:
            r_target[idx] = r
    if sorted(r_target) != list(range(len(r_target))) or not r_draft:
        raise SystemExit("incomplete directions: target layers %s, drafter stages %d" % (sorted(r_target), len(r_draft)))
    rd = sum(v if float(v @ r_draft[0]) >= 0 else -v for v in r_draft)
    rd = rd / rd.norm()
    for i, v in enumerate(r_draft):
        log("mtp.%d: |cosine| with the shared drafter direction %.4f" % (i, abs(float(v @ rd))))
    R = torch.stack([r_target[i] for i in range(len(r_target))])
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    np.savez(out, r=R.float().numpy(), r_draft=rd.float().numpy())
    log("wrote %s: %d target layers, drafter direction from %d stages, %.0f s" % (out, R.shape[0], len(r_draft), time.time() - t0))


if __name__ == "__main__":
    main(*sys.argv[1:])
