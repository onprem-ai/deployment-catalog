"""build_corpora.py: the routing-profiling corpora (user prompts only) from pinned public sources.

Run in the directory where fetch_sources.py wrote src/, with coding/prompts.jsonl from OnPrem AI model
storage onprem-ai--coding-prompts--v1 (the load generator's coding prompt set). Writes, one
{"id", "source", "prompt"} per line, seed 1:
  coding-rank.jsonl (8,000) and coding-holdout.jsonl (2,000; never used for ranking), split per kind;
  reasoning.jsonl: GSM8K train (1,000) and MATH train (1,000), training splits only;
  coding-gen.jsonl: 2,000 random prompts of coding-rank, for the generation (decode) profile.
"""
import glob, json, random
import pandas as pd

S = "src"; R = random.Random(1); MAXC = 12000
def clip(t): return t if len(t) <= MAXC else t[:MAXC]
def pick(xs, n): xs = list(xs); R.shuffle(xs); return xs[:n]
def write(name, rows):
    with open(name, "w") as f:
        for i, (src, p) in enumerate(rows):
            f.write(json.dumps({"id": "%s-%05d" % (name.split(".")[0], i + 1), "source": src, "prompt": clip(p)}) + "\n")
    print(name, len(rows))

# coding: split per kind, 80/20
cod = [json.loads(l) for l in open("coding/prompts.jsonl")]
rank, hold = [], []
for kind in sorted({c["kind"] for c in cod}):
    xs = pick([c for c in cod if c["kind"] == kind], 10**9); k = int(len(xs) * 0.8)
    rank += xs[:k]; hold += xs[k:]
write("coding-rank.jsonl", [("coding-prompts-v1/" + c["kind"], c["prompt"]) for c in rank])
write("coding-holdout.jsonl", [("coding-prompts-v1/" + c["kind"], c["prompt"]) for c in hold])
json.dump([c["id"] for c in hold], open("coding-holdout-ids.json", "w"))
# reasoning: training splits only (the evaluations use GSM8K test)
R2 = random.Random(11)
g = pd.read_parquet(S + "/gsm8k-train.parquet")["question"].tolist(); R2.shuffle(g)
m = []
for f in sorted(glob.glob(S + "/math/*.parquet")):
    m += [(f.split("/")[-1][:-8], q) for q in pd.read_parquet(f)["problem"].tolist()]
R2.shuffle(m)
STEP = "Solve the following problem step by step, then give the final answer.\n\n"
rows = [("gsm8k-train", STEP + q) for q in g[:1000]] + [("math-train/" + sub, STEP + q) for sub, q in m[:1000]]
R2.shuffle(rows); write("reasoning.jsonl", rows)
for name, src in (("coding-gen.jsonl", "coding-rank.jsonl"),):
    xs = [json.loads(l) for l in open(src)]; R2.shuffle(xs)
    write(name, [(x["source"], x["prompt"]) for x in xs[:2000]])
