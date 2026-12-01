"""Warmup for build.sh: real chat requests against the local server, so that every kernel the
deploy profile runs is compiled and autotuned once and lands in the image's caches (Triton,
FlashInfer autotune and JIT). The answers are checked: a wrong answer fails the build.

Usage: python3 warmup.py PORT
"""
import json
import random
import sys
import threading
import time
import urllib.request

BASE = "http://127.0.0.1:%s" % (sys.argv[1] if len(sys.argv) > 1 else "8080")
S = ("The Gotthard Base Tunnel in Switzerland is a railway tunnel through the Alps, "
     "opened in 2016, and it is the longest railway tunnel in the world. ")
Q_MUL = " Question: what is 6 times 7? Answer with only the number."
Q_YEAR = " In which year did the tunnel open? Answer with only the year."
WORDS = ("alpine railway tunnel granite engineer schedule freight passenger ventilation "
         "drill segment portal station signal gradient concrete survey").split()


def log(*a):
    print("WARMUP", *a, flush=True)


def chat(content, max_tokens=24):
    body = json.dumps({"model": "deepseek-v4.1-flash", "temperature": 0.0, "max_tokens": max_tokens,
                       "messages": [{"role": "user", "content": content}]}).encode()
    req = urllib.request.Request(BASE + "/v1/chat/completions", body,
                                 {"Content-Type": "application/json"})
    t = time.time()
    with urllib.request.urlopen(req, timeout=900) as r:
        d = json.load(r)
    text = (d["choices"][0]["message"].get("content") or "").strip()
    return d["usage"]["prompt_tokens"], text, time.time() - t


def unique(seed, n):
    rng = random.Random(seed)
    out = []
    for i in range(n):
        a, b = rng.randint(11, 97), rng.randint(11, 97)
        filler = " ".join(rng.choice(WORDS) for _ in range(rng.choice([40, 200, 900, 1800])))
        out.append(("u%d-%d" % (seed, i), "Notes %d-%d: %s\nIgnore the notes. Question: what is %d "
                    "times %d? Answer with only the number." % (seed, i, filler, a, b), str(a * b)))
    return out


def cases():
    out = [
        ("short", "What is 6 times 7? Answer with only the number.", "42"),
        ("p120", S * 3 + Q_MUL, "42"),
        ("p318", S * 9 + Q_MUL, "42"),
        ("p1669", S * 50 + Q_YEAR, "2016"),
        ("p6619", S * 200 + Q_YEAR, "2016"),
        ("needle", S * 120 + " The secret code is 7319-ORCHID. " + S * 120 +
         " What is the secret code? Answer with only the code.", "7319-ORCHID"),
    ]
    return out + unique(1017, 8)


def main():
    t0 = time.time()
    while True:
        try:
            with urllib.request.urlopen(BASE + "/health", timeout=5) as r:
                if r.status == 200:
                    break
        except Exception:
            pass
        if time.time() - t0 > 3600:
            log("FAIL server not healthy after 3600 s")
            return 1
        time.sleep(5)
    log("server healthy after %.0f s" % (time.time() - t0))
    wrong = 0
    all_cases = cases()
    for name, content, want in all_cases:
        n, text, dt = chat(content)
        good = text.replace(",", "") == want
        wrong += not good
        log("%s prompt=%d %.2fs %s answer=%r" % (name, n, dt, "OK" if good else "WRONG", text[:80]))
    # Concurrent: one long generation decodes while seven prompts prefill (decode batch sizes
    # 1..8 and mixed prefill+decode batches).
    results = []

    def one(name, content, want, max_tokens):
        try:
            _, text, _ = chat(content, max_tokens)
            results.append((name, want is None or text.replace(",", "") == want, text[:60]))
        except Exception as ex:
            results.append((name, False, repr(ex)[:60]))

    threads = [threading.Thread(target=one, args=("gen", "Write a short story about a tunnel.", None, 400))]
    threads += [threading.Thread(target=one, args=(n, c, w, 24)) for n, c, w in unique(2026, 7)]
    threads[0].start()
    time.sleep(2)
    for t in threads[1:]:
        t.start()
    for t in threads:
        t.join()
    for name, good, text in results:
        wrong += not good
        log("concurrent %s %s %r" % (name, "OK" if good else "WRONG", text))
    total = len(all_cases) + len(results)
    log("RESULT %d/%d correct in %.0f s" % (total - wrong, total, time.time() - t0))
    return 1 if wrong else 0


sys.exit(main())
