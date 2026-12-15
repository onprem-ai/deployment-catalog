"""compare_keep_sets.py KEEP.json... --stats NAME=FILE#PHASE ...: absolute kept share of each corpus' routing
mass (mean and worst layer, of all experts' mass) per keep set, and the overlap between the keep sets."""
import json, sys
import torch
keeps, stats = [], []
a = sys.argv[1:]
while a:
    x = a.pop(0)
    if x == "--stats":
        n, rest = a.pop(0).split("=", 1); f, ph = rest.rsplit("#", 1); stats.append((n, f, ph))
    else:
        keeps.append(x)
K = {k.split("/")[-1]: {int(l): v for l, v in json.load(open(k)).items() if l.isdigit()} for k in keeps}
def mass(f, ph):
    d = torch.load(f, map_location="cpu")
    return {l: ((v["decode"] if ph == "decode" else v)["weight_sum"].double()) for l, v in d.items()}
print("%-16s" % "corpus" + "".join("%26s" % k for k in K))
for n, f, ph in stats:
    m = mass(f, ph); row = "%-16s" % n
    for k, ks in K.items():
        sh = [float(m[l][ks[l]].sum() / m[l].sum()) for l in sorted(ks)]
        row += "%26s" % ("%.1f %% / %.1f %%" % (100 * sum(sh) / len(sh), 100 * min(sh)))
    print(row)
names = list(K)
for i in range(len(names)):
    for j in range(i + 1, len(names)):
        ov = [len(set(K[names[i]][l]) & set(K[names[j]][l])) for l in sorted(K[names[i]])]
        print("overlap %s / %s: mean %.0f of %d experts per layer (min %d, max %d)" % (names[i], names[j], sum(ov) / len(ov), len(K[names[i]][0]), min(ov), max(ov)))
