"""client.py: the SGLang client the expert-pruning scripts share.

Talks to SGLang directly (PRUNE_URL, an SSH tunnel to the replica's port on the inference node's
loopback, default http://127.0.0.1:18080). Prompts are built with DeepSeek's own encoding
(encoding/encoding.py of the model repository, fetched by fetch_sources.py into $PRUNE_WORK_DIR).
"""
import json
import os
import sys
import urllib.request

WORK = os.environ.get("PRUNE_WORK_DIR", os.getcwd())
sys.path.insert(0, os.path.join(WORK, "encoding"))
import encoding as enc  # noqa: E402

URL = os.environ.get("PRUNE_URL", "http://127.0.0.1:18080")
MODES = {"chat": ("chat", None), "think-high": ("thinking", "high"), "think-max": ("thinking", "max")}
OUT = os.path.join(WORK, "out")
os.makedirs(OUT, exist_ok=True)


def prompt(text, mode):
    tm, effort = MODES[mode]
    return enc.encode_messages([{"role": "user", "content": text}], thinking_mode=tm, reasoning_effort=effort)


def post(path, body, timeout=1800):
    req = urllib.request.Request(URL + path, json.dumps(body).encode(), {"Content-Type": "application/json"})
    return json.loads(urllib.request.urlopen(req, timeout=timeout).read() or b"{}")


def get(path, timeout=600):
    return urllib.request.urlopen(URL + path, timeout=timeout).read()


def generate(text, max_new_tokens, temperature=0.0):
    return post("/generate", {"text": text, "sampling_params": {"max_new_tokens": max_new_tokens, "temperature": temperature,
                                                                  "skip_special_tokens": False}})


def prose():
    """Alpaca instructions without input, as filler prose for the needle test."""
    alpaca = json.load(open(os.path.join(WORK, "data", "alpaca_data.json")))
    return [e["instruction"] for e in alpaca if not e.get("input")]
