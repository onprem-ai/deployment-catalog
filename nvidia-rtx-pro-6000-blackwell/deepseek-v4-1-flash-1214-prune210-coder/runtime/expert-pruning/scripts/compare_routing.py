"""compare_routing.py: how routing statistics and keep sets relate.

  compare_routing.py --keep NAME=keep.json ... --stats NAME=routing.pt[#phase] ... [--pairs A:B ...]

For every stats corpus and keep set: the share of the corpus's gate-weight mass (weight_sum, per layer
normalized to 1) the keep set carries, as mean and worst layer, next to the best any 210 experts can carry
(the top 210 of that corpus). For keep-set pairs: kept experts in common per layer (mean, min). For stats
pairs: the Spearman correlation of the per-expert mass per layer (mean, min).
"""
import argparse, json
import numpy as np
import torch


def load_stats(spec):
    name, rest = spec.split("=", 1)
    path, _, phase = rest.partition("#")
    phase = phase or "prompt"
    raw = torch.load(path, map_location="cpu", weights_only=False)
    out = {}
    for layer, v in raw.items():
        if not str(layer).isdigit():
            continue
        if phase == "prompt":
            w = v["weight_sum"]
        elif phase == "decode":
            w = v["decode"]["weight_sum"]
        else:
            w = v["weight_sum"] + v["decode"]["weight_sum"]
        w = w.double().numpy()
        out[int(layer)] = w / w.sum()
    return name, out


def rank(a):
    r = np.empty(len(a)); r[np.argsort(a)] = np.arange(len(a)); return r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--keep", action="append", default=[])
    ap.add_argument("--stats", action="append", default=[])
    ap.add_argument("--pairs", action="append", default=[])
    ap.add_argument("--n", type=int, default=210)
    ap.add_argument("--json")
    a = ap.parse_args()
    keeps = {k.split("=", 1)[0]: {int(l): set(e) for l, e in json.load(open(k.split("=", 1)[1])).items()} for k in a.keep}
    stats = dict(load_stats(s) for s in a.stats)
    res = {"coverage": {}, "keep_overlap": {}, "stats_corr": {}}
    print("coverage of each corpus's mass (mean / worst layer)")
    print("%-28s %-14s" % ("corpus", "best %d" % a.n) + "".join("%-16s" % k for k in keeps))
    for sn, st in stats.items():
        best = [np.sort(w)[::-1][:a.n].sum() for w in st.values()]
        row = "%-28s %.4f/%.4f  " % (sn, np.mean(best), np.min(best))
        res["coverage"][sn] = {"best": [float(np.mean(best)), float(np.min(best))]}
        for kn, ks in keeps.items():
            c = [st[l][sorted(ks[l])].sum() for l in st if l in ks]
            rel = [ci / bi for ci, bi in zip(c, best)]
            row += "%.4f/%.4f (rel %.1f/%.1f %%)   " % (np.mean(c), np.min(c), 100 * np.mean(rel), 100 * np.min(rel))
            res["coverage"][sn][kn] = {"abs": [float(np.mean(c)), float(np.min(c))], "rel": [float(np.mean(rel)), float(np.min(rel))]}
        print(row)
    for p in a.pairs:
        x, y = p.split(":")
        if x in keeps and y in keeps:
            common = [len(keeps[x][l] & keeps[y][l]) for l in keeps[x]]
            print("keep %s vs %s: %.1f of %d in common per layer (min %d), %d swapped in total"
                  % (x, y, np.mean(common), a.n, min(common), sum(a.n - c for c in common)))
            res["keep_overlap"]["%s:%s" % (x, y)] = {"mean": float(np.mean(common)), "min": int(min(common))}
        elif x in stats and y in stats:
            rho = [np.corrcoef(rank(stats[x][l]), rank(stats[y][l]))[0, 1] for l in stats[x]]
            print("stats %s vs %s: Spearman per layer mean %.3f, min %.3f (layer %d)"
                  % (x, y, np.mean(rho), np.min(rho), int(np.argmin(rho))))
            res["stats_corr"]["%s:%s" % (x, y)] = {"mean": float(np.mean(rho)), "min": float(np.min(rho))}
    if a.json:
        json.dump(res, open(a.json, "w"), indent=1)


main()
