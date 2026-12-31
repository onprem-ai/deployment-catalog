"""profile_routing.py SUITE CORPUS.jsonl OUT_DIR: per-expert routing statistics of one corpus.

Talks to the profiling deployment's OpenAI API, where ml5_routing.py added its routes:
  ML5_URL             the engine's address (default http://127.0.0.1:18080, an SSH tunnel to the replica's
                      port), or an API gateway address that passes the routes through
  ML5_KEY_FILE        a file holding a bearer key, when the address needs one
  ML5_ROUTING_PREFIX  where the routing routes are (default /routing)
  ML5_CONCURRENCY     requests at a time (default 16)
  ML5_MAX_TOKENS      most answer tokens, reasoning included (default 1: a prompt profile)
  ML5_EFFORT          reasoning_effort sent with every request: low, high (default) or max

Arms the counters (POST control {"routing": SUITE}), sends every row of the corpus to
/v1/chat/completions, disarms (which writes rank<r>/routing-SUITE.pt), downloads every rank's file,
checks that the ranks counted the same, and keeps rank 0's in OUT_DIR. A row is {"prompt": text}
(one user message) or {"messages": [...], "tools": [...]} (sent as they are). Sampling is the model
card's: temperature 1.0, top_p 1.0, min_p 0.005, with a seed. Answers are not stored; only token counts
are logged.

The counters do not tell prompt tokens from generated tokens. Profile a corpus twice, with
ML5_MAX_TOKENS=1 and with the answer length, and split the two with routing_split.py.

Subcommands for traffic another program sends (an agent harness):
  profile_routing.py arm SUITE            arm SUITE and check every rank
  profile_routing.py status               the counters' status
  profile_routing.py save SUITE OUT_DIR   disarm, download and check the ranks' files
"""
import io
import json
import os
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

URL = os.environ.get("ML5_URL", "http://127.0.0.1:18080").rstrip("/")
KEY = open(os.environ["ML5_KEY_FILE"]).read().strip() if os.environ.get("ML5_KEY_FILE") else None
ROUTING = os.environ.get("ML5_ROUTING_PREFIX", "/routing")
CONC = int(os.environ.get("ML5_CONCURRENCY", "16"))
MAXT = int(os.environ.get("ML5_MAX_TOKENS", "1"))
EFFORT = os.environ.get("ML5_EFFORT", "high")


def _request(path, body=None, timeout=1800):
    headers = {"Content-Type": "application/json"}
    if KEY:
        headers["Authorization"] = "Bearer " + KEY
    data = json.dumps(body).encode() if body is not None else None
    return urllib.request.urlopen(urllib.request.Request(URL + path, data, headers), timeout=timeout).read()


def post(path, body, timeout=1800):
    return json.loads(_request(path, body, timeout) or b"{}")


def get(path, timeout=600):
    return _request(path, None, timeout)


def arm(suite):
    post(ROUTING + "/control", {"routing": suite})
    for _ in range(30):
        time.sleep(1)
        ranks = json.loads(get(ROUTING + "/status"))["ranks"]
        if ranks and all(v.get("suite") == suite for v in ranks.values()):
            errors = {r: v["errors"] for r, v in ranks.items() if v.get("errors")}
            if errors:
                raise SystemExit("routing counters report errors: %s" % errors)
            return sorted(ranks)
    raise SystemExit("routing not armed on every rank: %s" % ranks)


def save(suite, out):
    import torch
    os.makedirs(out, exist_ok=True)
    ranks = sorted(json.loads(get(ROUTING + "/status"))["ranks"])
    arm("")
    time.sleep(3)
    stats = {}
    for r in ranks:
        data = get(ROUTING + "/file?name=%s/routing-%s.pt" % (r, suite))
        stats[r] = torch.load(io.BytesIO(data), map_location="cpu")
        if r == ranks[0]:
            open(os.path.join(out, "routing-%s.pt" % suite), "wb").write(data)
    first = stats[ranks[0]]
    differ = [r for r in ranks[1:] for layer in first
              if not torch.equal(first[layer]["counts"], stats[r][layer]["counts"])]
    slots = sum(float(v["counts"].sum()) for v in first.values()) / max(1, len(first))
    print("saved routing-%s.pt: %d sublayers, %.0f routed slots per sublayer, ranks %s%s"
          % (suite, len(first), slots, ranks, "; RANKS DIFFER: %s" % sorted(set(differ)) if differ else ""), flush=True)
    return {"ranks": ranks, "ranks_differ": sorted(set(differ)), "routed_slots_per_sublayer": slots}


def main():
    if sys.argv[1] == "arm":
        print("armed %s on %s" % (sys.argv[2], arm(sys.argv[2])))
        return
    if sys.argv[1] == "status":
        print(json.dumps(json.loads(get(ROUTING + "/status")), indent=1))
        return
    if sys.argv[1] == "save":
        save(sys.argv[2], sys.argv[3])
        return
    suite, corpus, out = sys.argv[1:4]
    rows = [json.loads(line) for line in open(corpus)]
    model = json.loads(get("/v1/models"))["data"][0]["id"]
    arm(suite)
    t0 = time.time()
    done = [0, 0, 0, 0]  # requests, prompt tokens, completion tokens, errors

    def one(r):
        body = {"model": model, "messages": r.get("messages") or [{"role": "user", "content": r["prompt"]}],
                "max_tokens": MAXT, "temperature": 1.0, "top_p": 1.0, "min_p": 0.005, "seed": 1,
                "reasoning_effort": EFFORT}
        if r.get("tools"):
            body["tools"] = r["tools"]
            body["tool_choice"] = "auto"
        try:
            u = post("/v1/chat/completions", body).get("usage") or {}
            done[1] += u.get("prompt_tokens", 0)
            done[2] += u.get("completion_tokens", 0)
        except Exception as e:
            done[3] += 1
            if done[3] <= 5:
                print("error:", type(e).__name__, str(e)[:200], flush=True)
        done[0] += 1
        if done[0] % 250 == 0:
            el = time.time() - t0
            print("%s %d/%d requests, %d prompt + %d completion tokens, %d errors, %.0f s"
                  % (suite, done[0], len(rows), done[1], done[2], done[3], el), flush=True)

    with ThreadPoolExecutor(CONC) as ex:
        list(ex.map(one, rows))
    meta = {"suite": suite, "corpus": os.path.basename(corpus), "requests": done[0], "prompt_tokens": done[1],
            "completion_tokens": done[2], "errors": done[3], "seconds": round(time.time() - t0),
            "max_tokens": MAXT, "reasoning_effort": EFFORT, "concurrency": CONC, "model": model}
    meta.update(save(suite, out))
    json.dump(meta, open(os.path.join(out, "routing-%s.json" % suite), "w"), indent=1)
    print("DONE", json.dumps(meta), flush=True)


if __name__ == "__main__":
    main()
