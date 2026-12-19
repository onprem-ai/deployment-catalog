"""fetch_sources.py: download the public sources of the routing corpora and the evaluation inputs.

Writes, under the current directory ($PRUNE_WORK_DIR), each at a pinned revision:
  src/gsm8k-train.parquet, src/math/*.parquet   the reasoning corpus (training splits only)
  eval/humaneval.parquet                        HumanEval
  data/gsm8k_test.jsonl                         GSM8K test set (openai/grade-school-math)
  data/alpaca_data.json                         Alpaca (tatsu-lab/stanford_alpaca), filler prose for the needle test
  encoding/encoding.py                          DeepSeek's prompt encoding from the model repository (MIT)
Prompts built from these are model inputs only; nothing here is redistributed with a card.
"""
import os, urllib.request

HF = "https://huggingface.co/datasets"
DATASETS = [  # (repo, revision, file, local name)
    ("openai/gsm8k", "740312add88f781978c0658806c59bc2815b9866", "main/train-00000-of-00001.parquet", "src/gsm8k-train.parquet"),
    ("openai/openai_humaneval", "7dce6050a7d6d172f3cc5c32aa97f52fa1a2e544", "openai_humaneval/test-00000-of-00001.parquet", "eval/humaneval.parquet"),
] + [("EleutherAI/hendrycks_math", "21a5633873b6a120296cce3e2df9d5550074f4a3", "%s/train-00000-of-00001.parquet" % s, "src/math/%s.parquet" % s)
     for s in ("algebra", "counting_and_probability", "geometry", "intermediate_algebra", "number_theory", "prealgebra", "precalculus")]
FILES = [  # (url, local name)
    ("https://raw.githubusercontent.com/openai/grade-school-math/b0bb162abedc65e1fdd8e93ed090fd7598ee68bc/grade_school_math/data/test.jsonl", "data/gsm8k_test.jsonl"),
    ("https://raw.githubusercontent.com/tatsu-lab/stanford_alpaca/f13496211289def0ff88ae673389ae14a818b4b3/alpaca_data.json", "data/alpaca_data.json"),
    ("https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1017/resolve/1bae0e1088993b9b82de08f59de5be5a34e42170/encoding/encoding.py", "encoding/encoding.py"),
]
UA = {"User-Agent": "routing-corpus-builder"}


def get(url, timeout=600):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout).read()


def save(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True); open(path, "wb").write(data); print(path, len(data))


def main():
    for repo, rev, f, out in DATASETS:
        save(out, get("%s/%s/resolve/%s/%s" % (HF, repo, rev, f)))
    for url, out in FILES:
        save(out, get(url))


if __name__ == "__main__":
    main()
