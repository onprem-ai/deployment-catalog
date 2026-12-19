"""evals210.py humaneval|speed|needle|gsm8k|tools LABEL: checks for the 210-expert coder card (SGLang /generate, PRUNE_URL).

Stores scores and per-task pass/fail in $PRUNE_WORK_DIR/out/ (default: the current directory); reads the
evaluation sets from $PRUNE_WORK_DIR/data/ (fetch_sources.py and build_corpora.py write them).
humaneval: the 164 HumanEval problems, chat mode, greedy; the completion runs with the problem's tests in
           a Docker container without network (python:3.12-slim, 10 s per problem).
speed:     64 held-out coding prompts one at a time, greedy, 512 tokens: decode tok/s and DSpark acceptance.
needle:    needle LABEL LENGTHS: one request per length (comma-separated target tokens), each unique from its
           first token (a random nonce sentence first, a fresh random haystack of Alpaca prose), so no request
           reuses the prefix cache; records prompt_tokens and cached_tokens, so a fresh prefill is visible as
           cached 0.
gsm8k:     gsm8k LABEL [N]: the first N (250) problems of the GSM8K test set, greedy, think-high,
           'Answer: <number>'; with DSpark acceptance.
tools:     one tool schema (DeepSeek's DSML through encoding.py), chat and think-high; the completion must
           parse into a call of the right tool with every required argument.
"""
import json, os, random, re, subprocess, sys, tempfile, time
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); V = os.environ.get("PRUNE_WORK_DIR", os.getcwd())
sys.path.insert(0, HERE)
import client  # noqa: E402
OUT = client.OUT; EV = os.path.join(V, "data", "eval")


def save(label, kind, out):
    json.dump(out, open(os.path.join(OUT, "eval-%s-%s.json" % (label, kind)), "w"), indent=1)
    print(kind, label, json.dumps({k: v for k, v in out.items() if k != "per_task"}), flush=True)


def chat(text, max_tokens, mode="chat"):
    r = client.generate(client.prompt(text, mode), max_tokens)
    t = r.get("text", "")
    if "</think>" in t:
        t = t.split("</think>", 1)[1]
    return t.replace("<｜end▁of▁sentence｜>", "").strip(), r.get("meta_info", {})


RUNNER = r'''
import json, subprocess, sys
res = {}
for p in json.load(open("/w/tasks.json")):
    src = p["code"] + "\n\n" + p["test"] + "\n\ncheck(%s)\n" % p["entry_point"]
    open("/tmp/t.py", "w").write(src)
    try:
        r = subprocess.run([sys.executable, "/tmp/t.py"], capture_output=True, timeout=10)
        res[p["task_id"]] = r.returncode == 0
    except subprocess.TimeoutExpired:
        res[p["task_id"]] = False
json.dump(res, open("/w/result.json", "w"))
'''


def extract_code(answer, prompt, entry):
    blocks = re.findall(r"```(?:python|py)?\s*\n(.*?)```", answer, re.S)
    code = max(blocks, key=len) if blocks else answer
    if ("def %s" % entry) not in code:
        code = prompt + code
    head = "\n".join(l for l in prompt.splitlines() if l.startswith(("import ", "from ")))
    return head + "\n" + code


def humaneval(label):
    import pandas as pd
    df = pd.read_parquet(os.path.join(EV, "humaneval.parquet"))
    rows = df.to_dict("records")

    def one(r):
        t = ("Complete the following Python function. Reply with the complete function (including the given "
             "signature and imports) in one ```python code block.\n\n```python\n%s```" % r["prompt"])
        a, _ = chat(t, 1536)
        return {"task_id": r["task_id"], "entry_point": r["entry_point"], "test": r["test"], "code": extract_code(a, r["prompt"], r["entry_point"])}
    t0 = time.time()
    with ThreadPoolExecutor(8) as ex:
        tasks = list(ex.map(one, rows))
    w = tempfile.mkdtemp()
    json.dump(tasks, open(os.path.join(w, "tasks.json"), "w")); open(os.path.join(w, "run.py"), "w").write(RUNNER)
    subprocess.run(["docker", "run", "--rm", "--network", "none", "--memory", "1g", "--cpus", "2", "-v", "%s:/w" % w,
                    "python:3.12-slim", "python", "/w/run.py"], check=True, capture_output=True, timeout=3600)
    res = json.load(open(os.path.join(w, "result.json")))
    save(label, "humaneval", {"n": len(res), "pass_at_1": round(sum(res.values()) / len(res), 4), "seconds": round(time.time() - t0), "per_task": res})


def speed(label, n=64):
    rows = [json.loads(l) for l in open(os.path.join(V, "data", "coding-holdout.jsonl"))]
    random.Random(3).shuffle(rows)
    tps, al = [], []
    for r in rows[:n]:
        t0 = time.time()
        a, mi = chat(r["prompt"], 512)
        el = time.time() - t0; ct = mi.get("completion_tokens") or 0
        if ct > 50:
            tps.append(ct / el)
        if mi.get("spec_accept_length"):
            al.append(mi["spec_accept_length"])
    save(label, "speed", {"n": len(tps), "tok_s_mean_incl_prefill": round(sum(tps) / len(tps), 1) if tps else None,
                          "accept_length_mean": round(sum(al) / len(al), 3) if al else None})


def needle(label, lengths="160000,200000,250000"):
    import uuid
    filler = client.prose()
    res = []
    for L in [int(x) for x in str(lengths).split(",")]:
        rng = random.Random(uuid.uuid4().int)
        code = "%06d" % rng.randrange(10 ** 6)
        words, parts = 0, []
        while words < L * 0.72:
            s_ = rng.choice(filler); parts.append(s_); words += len(s_.split())
        parts.insert(len(parts) // 2, "The secret access code is %s. Remember it." % code)
        q = ("Session %s. " % uuid.uuid4().hex) + " ".join(parts) + \
            "\n\nWhat is the secret access code mentioned in the text above? Answer with the six digits only."
        t0 = time.time()
        try:
            r = client.generate(client.prompt(q, "chat"), 32)
            mi = r.get("meta_info", {}); text = r.get("text", ""); err = None
        except Exception as e:
            mi, text, err = {}, "", "%s: %s" % (type(e).__name__, str(e)[:200])
        res.append({"target_tokens": L, "prompt_tokens": mi.get("prompt_tokens"), "cached_tokens": mi.get("cached_tokens"),
                    "ok": code in text, "seconds": round(time.time() - t0), "error": err})
        print(json.dumps(res[-1]), flush=True)
        if err:
            break
    save(label, "needle", {"n": len(res), "found": sum(r["ok"] for r in res), "per_task": res})


PROMPT = ("Solve the following math problem. Put your final answer as a plain number "
          "on the last line in the form 'Answer: <number>'.\n\n{q}")


def _num(s):
    s = s.replace(",", "").replace("$", "").strip()
    try:
        return float(s)
    except ValueError:
        return None


def _extract(text):
    for pat in (r"Answer:\s*\**\s*(-?[\d,]*\.?\d+)", r"\\boxed\{\s*(-?[\d,]*\.?\d+)", r"-?[\d,]*\.?\d+"):
        m = re.findall(pat, text or "")
        if m:
            return _num(m[-1])
    return None


def _accept(metas):
    al = [m.get("spec_accept_length") for m in metas if m.get("spec_accept_length")]
    ar = [m.get("spec_accept_rate") for m in metas if m.get("spec_accept_rate") is not None]
    return {"accept_length_mean": round(sum(al) / len(al), 3) if al else None,
            "accept_rate_mean": round(sum(ar) / len(ar), 4) if ar else None}


def gsm8k(label, n=250, max_tokens=8192):
    rows = [json.loads(l) for l in open(os.path.join(V, "data", "gsm8k_test.jsonl"))][: int(n)]

    def one(row):
        gold = _num(row["answer"].split("####")[-1])
        r = client.generate(client.prompt(PROMPT.format(q=row["question"]), "think-high"), int(max_tokens))
        text = r.get("text", ""); mi = r.get("meta_info", {})
        answer = text.split("</think>", 1)[1] if "</think>" in text else ""
        pred = _extract(answer)
        return {"ok": pred is not None and gold is not None and abs(pred - gold) < 1e-6,
                "finish": (mi.get("finish_reason") or {}).get("type"), "no_answer": not answer.strip(),
                "meta": {k: mi.get(k) for k in ("completion_tokens", "spec_accept_length", "spec_accept_rate")}}
    t0 = time.time()
    with ThreadPoolExecutor(8) as ex:
        rs = list(ex.map(one, rows))
    save(label, "gsm8k", {"n": len(rs), "accuracy": round(sum(r["ok"] for r in rs) / len(rs), 4),
                          "cut_off": sum(r["finish"] == "length" for r in rs), "no_answer": sum(r["no_answer"] for r in rs),
                          "seconds": round(time.time() - t0)} | _accept([r["meta"] for r in rs]))


TOOLS = [{"type": "function", "function": {"name": "get_weather", "description": "Current weather for a city",
          "parameters": {"type": "object", "properties": {"city": {"type": "string"}, "unit": {"type": "string", "enum": ["celsius", "fahrenheit"]}},
                         "required": ["city", "unit"]}}},
         {"type": "function", "function": {"name": "search_web", "description": "Search the web",
          "parameters": {"type": "object", "properties": {"query": {"type": "string"}}, "required": ["query"]}}},
         {"type": "function", "function": {"name": "send_email", "description": "Send an email",
          "parameters": {"type": "object", "properties": {"to": {"type": "string"}, "subject": {"type": "string"}, "body": {"type": "string"}},
                         "required": ["to", "subject", "body"]}}}]
CASES = [("What's the weather in Zurich right now, in celsius?", "get_weather"),
         ("Search the web for the latest SGLang release notes.", "search_web"),
         ("Email alice@example.com with subject 'Lunch' and say I'm 10 minutes late.", "send_email"),
         ("Is it raining in Tokyo? Use fahrenheit.", "get_weather")]


def tools(label):
    enc = client.enc
    res = []
    for mode in ("chat", "think-high"):
        tm, effort = client.MODES[mode]
        for q, want in CASES:
            if "tools" in enc.encode_messages.__code__.co_varnames:
                p = enc.encode_messages([{"role": "user", "content": q}], thinking_mode=tm, reasoning_effort=effort, tools=TOOLS)
            else:
                p = enc.encode_messages([{"role": "system", "content": "", "tools": TOOLS}, {"role": "user", "content": q}],
                                        thinking_mode=tm, reasoning_effort=effort)
            r = client.generate(p, 2048)
            text = r.get("text", ""); fin = ((r.get("meta_info") or {}).get("finish_reason") or {}).get("type")
            if fin == "stop" and not text.endswith(enc.eos_token):
                text += enc.eos_token
            try:
                msg = enc.parse_message_from_completion_text(text, thinking_mode=tm)
                calls = msg.get("tool_calls") or []
                fn = calls[0]["function"] if calls else {}
                args = fn.get("arguments")
                args = json.loads(args) if isinstance(args, str) else (args or {})
                req = next(t["function"]["parameters"]["required"] for t in TOOLS if t["function"]["name"] == want)
                ok, err = bool(calls) and fn.get("name") == want and all(k in args for k in req), None
            except Exception as e:
                ok, fn, err = False, {}, "%s: %s" % (type(e).__name__, e)
            res.append({"mode": mode, "want": want, "ok": ok, "got": fn.get("name"), "error": err})
    save(label, "tools", {"ok": sum(r["ok"] for r in res), "of": len(res), "per_task": res})


if __name__ == "__main__":
    {"humaneval": humaneval, "speed": speed, "needle": needle, "gsm8k": gsm8k, "tools": tools}[sys.argv[1]](*sys.argv[2:])
