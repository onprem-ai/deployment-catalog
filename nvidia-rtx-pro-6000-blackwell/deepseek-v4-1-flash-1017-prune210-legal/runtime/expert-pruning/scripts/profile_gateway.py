"""profile_gateway.py SUITE CORPUS.jsonl OUT_DIR: per-expert routing statistics of one corpus, through the API gateway.

The gateway variant of profile_routing.py. It talks to a routing profile card (the official card with
ABL_ROUTING=1 of abl41.py) whose hook routes are a passthrough API of the API gateway:
  GW_URL       the gateway's address, such as https://<platform-address>
  GW_KEY_FILE  a file holding an API gateway key
  GW_MODEL     the routing model id (default deepseek-v4.1-flash-routing-profile); the hook routes are
               expected under /<GW_MODEL>/abl
Arms the routing counters (POST control {"routing": SUITE}), sends every prompt of the corpus as one user
message to /v1/chat/completions (ABL_CONCURRENCY requests at a time, at most ABL_MAX_TOKENS answer
tokens, thinking included), disarms (which writes rank<r>/routing-SUITE.pt) and downloads rank 0's file
into OUT_DIR. ABL_MODE=chat sends no reasoning setting; think-high (default) and think-max send
reasoning_effort high or max, so the generated tokens are the model's reasoning and answer. Answers are
not stored; only token counts are logged.

Subcommands for traffic another program sends (an agent harness):
  profile_gateway.py arm SUITE          arm SUITE and check every rank
  profile_gateway.py status             the hook's status
  profile_gateway.py save SUITE OUT_DIR disarm, download rank 0's routing-SUITE.pt
"""
import json, os, sys, time, urllib.error, urllib.request
from concurrent.futures import ThreadPoolExecutor

URL = os.environ["GW_URL"].rstrip("/")
KEY = open(os.environ["GW_KEY_FILE"]).read().strip()
MODEL = os.environ.get("GW_MODEL", "deepseek-v4.1-flash-routing-profile")
ABL = "/%s/abl" % MODEL
CONC = int(os.environ.get("ABL_CONCURRENCY", "16")); MAXT = int(os.environ.get("ABL_MAX_TOKENS", "768"))
MODE = os.environ.get("ABL_MODE", "think-high")


def call(path, body=None, timeout=1800, raw=False):
    headers = {"Authorization": "Bearer " + KEY}
    data = None
    if body is not None:
        data = json.dumps(body).encode(); headers["Content-Type"] = "application/json"
    out = urllib.request.urlopen(urllib.request.Request(URL + path, data, headers), timeout=timeout).read()
    return out if raw else json.loads(out or b"{}")


def arm(suite):
    call(ABL + "/control", {"routing": suite})
    time.sleep(2)
    st = call(ABL + "/status")
    armed = {r: v.get("routing_suite") for r, v in st["ranks"].items()}
    errors = {r: v.get("errors") for r, v in st["ranks"].items() if v.get("errors")}
    if not armed or not all(s == suite for s in armed.values()):
        raise SystemExit("routing not armed on every rank: %s" % armed)
    if errors:
        raise SystemExit("hook errors: %s" % errors)
    return st


def save(suite, out):
    os.makedirs(out, exist_ok=True)
    call(ABL + "/control", {"routing": ""})
    time.sleep(5)
    data = call(ABL + "/file?name=rank0/routing-%s.pt" % suite, raw=True)
    path = os.path.join(out, "routing-%s.pt" % suite)
    open(path, "wb").write(data)
    return path, len(data)


def main():
    if sys.argv[1] == "arm":
        st = arm(sys.argv[2]); print("armed", sys.argv[2], "on", sorted(st["ranks"])); return
    if sys.argv[1] == "status":
        print(json.dumps(call(ABL + "/status"), indent=1)); return
    if sys.argv[1] == "save":
        print("saved %s (%d bytes)" % save(sys.argv[2], sys.argv[3])); return
    suite, corpus, out = sys.argv[1:4]
    rows = [json.loads(l) for l in open(corpus)]
    if os.environ.get("ABL_LIMIT"):
        rows = rows[: int(os.environ["ABL_LIMIT"])]
    arm(suite)
    t0 = time.time(); done = [0, 0, 0, 0]  # requests, prompt tokens, completion tokens, errors

    def one(r):
        body = {"model": MODEL, "messages": [{"role": "user", "content": r["prompt"]}],
                "max_tokens": MAXT, "temperature": 0.6, "top_p": 0.95}
        if MODE != "chat":
            body["reasoning_effort"] = MODE.split("-", 1)[1]
        try:
            u = call("/v1/chat/completions", body).get("usage") or {}
            done[1] += u.get("prompt_tokens", 0); done[2] += u.get("completion_tokens", 0)
        except Exception as e:
            done[3] += 1
            if done[3] <= 5:
                detail = e.read()[:200] if isinstance(e, urllib.error.HTTPError) else b""
                print("error:", type(e).__name__, str(e)[:200], detail, flush=True)
        done[0] += 1
        if done[0] % 250 == 0:
            el = time.time() - t0
            print("%s %d/%d requests, %d prompt + %d completion tokens, %d errors, %.0f s"
                  % (suite, done[0], len(rows), done[1], done[2], done[3], el), flush=True)

    with ThreadPoolExecutor(CONC) as ex:
        list(ex.map(one, rows))
    path, size = save(suite, out)
    meta = {"suite": suite, "corpus": os.path.basename(corpus), "requests": done[0], "prompt_tokens": done[1],
            "completion_tokens": done[2], "errors": done[3], "seconds": round(time.time() - t0), "max_tokens": MAXT,
            "mode": MODE, "concurrency": CONC, "model": MODEL, "file_bytes": size}
    json.dump(meta, open(os.path.join(out, "routing-%s.json" % suite), "w"), indent=1)
    print("DONE", json.dumps(meta), flush=True)


if __name__ == "__main__":
    main()
