"""load.py CORPUS.jsonl CONCURRENCY REQUESTS MAX_TOKENS: plain load on the OpenAI API (ML5_URL), prints totals."""
import json, os, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
URL = os.environ.get("ML5_URL", "http://127.0.0.1:8080").rstrip("/")
corpus, conc, n, maxt = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
model = json.load(urllib.request.urlopen(URL + "/v1/models"))["data"][0]["id"]
rows = [json.loads(l) for l in open(corpus)][:n]
def one(r):
    body = {"model": model, "max_tokens": maxt, "temperature": 0}
    body["messages"] = r["messages"] if "messages" in r else [{"role": "user", "content": r["prompt"]}]
    req = urllib.request.Request(URL + "/v1/chat/completions", json.dumps(body).encode(), {"Content-Type": "application/json"})
    try:
        u = json.load(urllib.request.urlopen(req, timeout=1800))["usage"]; return u["prompt_tokens"], u["completion_tokens"], 0
    except Exception as e:
        return 0, 0, 1
t = time.time()
with ThreadPoolExecutor(conc) as ex: res = list(ex.map(one, rows))
s = time.time() - t
print("LOAD %s conc %d: %d requests, %d prompt + %d answer tokens, %d errors, %.0f s, %.0f answer tok/s" % (
    corpus, conc, len(res), sum(r[0] for r in res), sum(r[1] for r in res), sum(r[2] for r in res), s, sum(r[1] for r in res) / s))
