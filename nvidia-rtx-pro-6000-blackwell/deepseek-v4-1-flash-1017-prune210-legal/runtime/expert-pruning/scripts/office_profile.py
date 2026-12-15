"""office_profile.py OUT_DIR BENCHMARK...: routing statistics of office benchmark runs, one suite per benchmark.

For each benchmark key (ssb, ob, lbr, oqa) in turn: arm the suite office-<key> on the routing profile
card (profile_gateway.py arm), start the benchmark in the bench-app for the profiling model, follow it
until it ends, then disarm and download rank 0's routing-office-<key>.pt into OUT_DIR, beside a JSON with
the run's id, score, errors and model-call totals.

While a run goes, every status round also reads the hook's status: if a rank no longer has the suite
armed (the replica restarted: its counters and files are gone), the run is paused and the script stops
with exit status 2, so nothing more is sent uncounted.

Environment: GW_URL, GW_KEY_FILE, GW_MODEL as profile_gateway.py; BENCH_URL (the bench-app, such as
http://<host>:8400); BENCH_MODEL (the model's name there, default GW_MODEL); OFFICE_CONCURRENCY (most tasks
at once, default 16); OFFICE_START_CONCURRENCY (default the same): the run starts with it; after every
OFFICE_RAMP_AFTER finished tasks (default 10) without a new error it is raised by 2, and a new error lowers
it by 2 (never below the start value). OFFICE_ATTACH=<key>:<run_id> follows a run that already goes
instead of starting one for that benchmark. A run that ends with errors has its failed tasks retried once
(OFFICE_RETRY_ERRORS=0 turns that off) before the suite is written, so their traffic is counted too.
"""
import json, os, subprocess, sys, time, urllib.error, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
BENCH = os.environ["BENCH_URL"].rstrip("/")
GW_MODEL = os.environ.get("GW_MODEL", "deepseek-v4.1-flash-routing-profile")
BENCH_MODEL = os.environ.get("BENCH_MODEL", GW_MODEL)
CONC = int(os.environ.get("OFFICE_CONCURRENCY", "16"))
START = int(os.environ.get("OFFICE_START_CONCURRENCY", str(CONC)))
RAMP_AFTER = int(os.environ.get("OFFICE_RAMP_AFTER", "10"))
ATTACH = dict(x.split(":", 1) for x in os.environ.get("OFFICE_ATTACH", "").split(",") if x)
RETRY = os.environ.get("OFFICE_RETRY_ERRORS", "1") == "1"


def log(msg):
    print(time.strftime("%H:%M:%S", time.gmtime()), msg, flush=True)


def bench(path, body=None, timeout=200, tries=8):
    """One bench-app call; 'database is locked' and connection errors are retried."""
    for i in range(tries):
        try:
            data = None if body is None else json.dumps(body).encode()
            req = urllib.request.Request(BENCH + path, data, {"Content-Type": "application/json"}, method="POST" if body is not None else "GET")
            return json.loads(urllib.request.urlopen(req, timeout=timeout).read() or b"{}")
        except urllib.error.HTTPError as e:
            detail = e.read()[:300].decode("utf-8", "replace")
            if e.code < 500 and "locked" not in detail:
                raise SystemExit("bench-app %s answered %s: %s" % (path, e.code, detail))
            log("bench-app %s: %s %s (retry %d)" % (path, e.code, detail[:120], i + 1))
        except Exception as e:
            log("bench-app %s: %s %s (retry %d)" % (path, type(e).__name__, str(e)[:120], i + 1))
        time.sleep(10)
    raise SystemExit("bench-app %s did not answer" % path)


def hook(*args):
    r = subprocess.run([sys.executable, "-I", os.path.join(HERE, "profile_gateway.py"), *args], capture_output=True, text=True)
    return r.returncode, (r.stdout + r.stderr).strip()


def armed_suites():
    code, out = hook("status")
    if code != 0:
        return None
    try:
        return sorted({v.get("routing_suite") for v in json.loads(out)["ranks"].values()})
    except Exception:
        return None


def follow(key, suite, rid, conc):
    """Follows run rid until it ends; adapts its concurrency; stops everything when the hook lost the suite."""
    last = None; unreadable = 0; seen_errors = None; clean_from = None
    while True:
        st = bench("/api/runs/%s/status?wait_seconds=120" % rid)
        fin = st.get("finished") or 0; err = st.get("errors") or 0
        line = "%s: %s, %s running, %s queued, %s/%s finished, %s solved, score of finished %s, %s errors %s, llm calls %s (errors %s)" % (
            key, st["state"], st.get("running"), st.get("queued"), fin, st.get("n_tasks"), st.get("solved"), st.get("score_of_finished"),
            err, json.dumps(st.get("error_types") or {}), (st.get("llm") or {}).get("calls"), (st.get("llm") or {}).get("errors"))
        if line != last:
            log(line); last = line
        if st["state"] not in ("running", "paused", "queued", "starting"):
            return st
        suites = armed_suites()
        unreadable = unreadable + 1 if suites is None else 0
        if suites is None:
            log("%s: hook status not readable (%d in a row)" % (key, unreadable))
        if (suites is not None and suites != [suite]) or unreadable >= 5:
            bench("/api/runs/%s/pause" % rid, {})
            log("%s: STOP: the hook has %s armed, expected %s; run %s paused" % (key, suites, suite, rid))
            sys.exit(2)
        if seen_errors is None:
            seen_errors, clean_from = err, fin
        target = conc
        if err > seen_errors:
            seen_errors, clean_from = err, fin; target = max(START, conc - 2)
        elif fin - clean_from >= RAMP_AFTER:
            clean_from = fin; target = min(CONC, conc + 2)
        if target != conc:
            bench("/api/runs/%s/concurrency" % rid, {"concurrency": target})
            log("%s: %s tasks at once (was %s)" % (key, target, conc)); conc = target
        if st["state"] != "running":
            time.sleep(30)


def main():
    out = sys.argv[1]; keys = sys.argv[2:]
    os.makedirs(out, exist_ok=True)
    model_id = next(m["model_id"] for m in bench("/api/models") if m["name"] == BENCH_MODEL)
    for key in keys:
        suite = "office-" + key
        code, text = hook("arm", suite)
        if code != 0:
            raise SystemExit("arming %s failed: %s" % (suite, text))
        log("%s: %s" % (key, text))
        if key in ATTACH:
            rid = ATTACH[key]; conc = int(bench("/api/runs/%s/status" % rid).get("concurrency") or START)
            log("%s: following run %s, %s tasks at once" % (key, rid, conc))
        else:
            rid = bench("/api/runs", {"model_id": model_id, "benchmark_key": key, "concurrency": START})["run_id"]; conc = START
            log("%s: run %s started, %s tasks at once" % (key, rid, START))
        st = follow(key, suite, rid, conc)
        if RETRY and (st.get("errors") or 0) > 0 and st["state"] == "finished":
            log("%s: retrying %s failed tasks once" % (key, st.get("errors")))
            bench("/api/runs/%s/retry-errors" % rid, {})
            time.sleep(15)
            st = follow(key, suite, rid, int(bench("/api/runs/%s/status" % rid).get("concurrency") or START))
        code, text = hook("save", suite, out)
        if code != 0:
            raise SystemExit("saving %s failed: %s" % (suite, text))
        llm = bench("/api/runs/%s/llm" % rid)
        meta = {"suite": suite, "benchmark": st.get("benchmark"), "run_id": rid, "state": st["state"], "n_tasks": st.get("n_tasks"),
                "finished": st.get("finished"), "solved": st.get("solved"), "score": st.get("score"), "errors": st.get("errors"),
                "error_types": st.get("error_types"), "elapsed_sec": st.get("elapsed_sec"),
                "llm": {k: v for k, v in llm.items() if not isinstance(v, (list, dict))}}
        json.dump(meta, open(os.path.join(out, "routing-%s.json" % suite), "w"), indent=1)
        log("%s: %s; score %s, %s errors" % (key, text, st.get("score"), st.get("errors")))
    log("ALL DONE: " + " ".join(keys))


if __name__ == "__main__":
    main()
