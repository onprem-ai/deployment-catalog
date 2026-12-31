"""routing_split.py PROMPT.pt FULL.pt OUT.pt: prompt and answer routing of one corpus, apart.

PROMPT.pt is the corpus profiled with one answer token (profile_routing.py, ML5_MAX_TOKENS=1), FULL.pt
the same corpus profiled with its answers. Both are {sublayer: {counts, weight_sum, weight_sq,
weight_max}}. OUT.pt has the format build_keep_set.py reads (the one of the DeepSeek V4.1 pruning):
the top-level values are the prompt tokens, "decode" holds FULL minus PROMPT, the generated tokens.
weight_max cannot be subtracted: "decode" keeps FULL's.

The prompt profile holds one generated token for each request; it is left with the prompt tokens.
A count that comes out below zero means the two runs did not route the same prompts (prefix caching
on, another corpus, a failed request): the script stops.
"""
import sys

import torch

KEYS = ("counts", "weight_sum", "weight_sq")


def split(prompt, full, tolerance=1e-6):
    out = {}
    for layer, p in prompt.items():
        f = full[layer]
        dec = {k: f[k] - p[k] for k in KEYS}
        worst = float(dec["counts"].min())
        if worst < -tolerance * max(1.0, float(f["counts"].sum())):
            raise SystemExit("sublayer %s: the full profile counts %.0f fewer tokens for an expert than the "
                             "prompt profile" % (layer, -worst))
        dec = {k: v.clamp_min(0) for k, v in dec.items()}
        dec["weight_max"] = f["weight_max"].clone()
        out[layer] = {k: p[k].clone() for k in KEYS + ("weight_max",)}
        out[layer]["decode"] = dec
    return out


def main():
    prompt, full, path = (torch.load(sys.argv[1], map_location="cpu"), torch.load(sys.argv[2], map_location="cpu"),
                          sys.argv[3])
    out = split(prompt, full)
    torch.save(out, path)
    n = max(1, len(out))
    print("wrote %s: %d sublayers, routed slots per sublayer: %.0f prompt, %.0f decode"
          % (path, len(out), sum(float(v["counts"].sum()) for v in out.values()) / n,
             sum(float(v["decode"]["counts"].sum()) for v in out.values()) / n))


if __name__ == "__main__":
    main()
