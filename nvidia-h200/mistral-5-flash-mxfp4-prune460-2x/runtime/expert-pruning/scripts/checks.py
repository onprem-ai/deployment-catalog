"""checks.py full | needle TOKENS [TOKENS ...] | gsm8k N | tools N: answer checks of a Mistral 5 deployment.

Through the path clients use, the OpenAI chat API:
  ML5_URL       the API's address without /v1 (an API gateway address, or the engine's)
  ML5_KEY_FILE  a file holding a bearer key, when the address needs one
  ML5_MODEL     the model name (default: the first one /v1/models lists)
  ML5_WORK      for gsm8k and tools: the directory with gsm8k-test.jsonl and tools.jsonl (default: here)

full    known answers at every reasoning_effort, each asked three times; a single and a parallel tool
        call; an answer built from a tool result; JSON-schema output; an image.
needle  a number hidden in filler prose of about TOKENS prompt tokens, at three depths. Every request is
        unique from its first token, so no length passes on a cached prefix; the reply's own
        prompt_tokens and cached tokens are printed.
gsm8k   the first N problems of gsm8k-test.jsonl ({"question", "answer"}), reasoning_effort high, greedy.
tools   the first N rows of tools.jsonl ({"messages", "tools"}): a well-formed call to a listed function,
        without reasoning effort set and with high.

Sampling is the model card's (temperature 1.0, top_p 1.0, min_p 0.005) except where a check says greedy.
Prints one line per check and a total; the exit code is 1 when a check failed.
"""
import base64
import json
import os
import re
import struct
import sys
import urllib.request
import zlib
from concurrent.futures import ThreadPoolExecutor

URL = os.environ["ML5_URL"].rstrip("/")
KEY = open(os.environ["ML5_KEY_FILE"]).read().strip() if os.environ.get("ML5_KEY_FILE") else None
WORK = os.environ.get("ML5_WORK", os.getcwd())
SAMPLING = {"temperature": 1.0, "top_p": 1.0, "min_p": 0.005}
GREEDY = {"temperature": 0.0}
RESULTS = []


def call(path, body=None, timeout=3600):
    headers = {"Content-Type": "application/json"}
    if KEY:
        headers["Authorization"] = "Bearer " + KEY
    data = json.dumps(body).encode() if body is not None else None
    return json.loads(urllib.request.urlopen(urllib.request.Request(URL + path, data, headers), timeout=timeout).read())


MODEL = os.environ.get("ML5_MODEL") or call("/v1/models")["data"][0]["id"]


def chat(messages, effort="high", max_tokens=4096, sampling=SAMPLING, **extra):
    body = {"model": MODEL, "messages": messages, "max_tokens": max_tokens, **sampling, **extra}
    if effort:
        body["reasoning_effort"] = effort
    d = call("/v1/chat/completions", body)
    return d["choices"][0]["message"], d.get("usage") or {}


def record(name, ok, detail=""):
    RESULTS.append(ok)
    print("%s  %s%s" % ("ok  " if ok else "FAIL", name, ("  " + detail) if detail else ""), flush=True)


def numbers(text):
    return re.findall(r"-?\d+(?:\.\d+)?", (text or "").replace(",", ""))


QUESTIONS = [
    ("How many primes are there below 100? Answer with the number only.", "25"),
    ("What is 17 * 23? Answer with the number only.", "391"),
    ("What is the capital of Australia? Answer with the city only.", "Canberra"),
    ("Quelle est la capitale de la Suisse ? Réponds par le nom de la ville seulement.", "Bern"),
    ("Wie viele Kantone hat die Schweiz? Antworte nur mit der Zahl.", "26"),
    ("A train leaves at 14:35 and arrives at 17:10 the same day. How many minutes does the trip take? "
     "Answer with the number only.", "155"),
]
WEATHER = {"type": "function", "function": {
    "name": "get_weather", "description": "Get the current weather for a city.",
    "parameters": {"type": "object", "properties": {"city": {"type": "string"}}, "required": ["city"]}}}


def png(width, height, rgb):
    """A plain-colour PNG, built here so the check needs no file and no network."""
    row = b"\x00" + bytes(rgb) * width
    raw = zlib.compress(row * height)
    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", raw) + chunk(b"IEND", b""))


def full():
    for effort in ("low", "high", "max"):
        for question, answer in QUESTIONS:
            for attempt in range(3):
                msg, _ = chat([{"role": "user", "content": question}], effort=effort)
                text = msg.get("content") or ""
                ok = answer.lower() in text.lower() or (answer == "Bern" and "berne" in text.lower())
                record("%s #%d [%s] %s" % (effort, attempt + 1, answer, question[:40]), ok, "" if ok else repr(text[:120]))
    msg, _ = chat([{"role": "user", "content": "What is the weather in Paris right now? Use the tool."}],
                  tools=[WEATHER], tool_choice="auto")
    calls = msg.get("tool_calls") or []
    ok = len(calls) == 1 and calls[0]["function"]["name"] == "get_weather" \
        and "paris" in json.loads(calls[0]["function"]["arguments"]).get("city", "").lower()
    record("tool call, single", ok, "" if ok else repr(msg)[:200])
    first = calls
    msg, _ = chat([{"role": "user", "content": "What is the weather in Paris, in Tokyo and in Lima right now? "
                    "Call the tool once for each city, all in one turn."}], tools=[WEATHER], tool_choice="auto")
    calls = msg.get("tool_calls") or []
    cities = sorted(json.loads(c["function"]["arguments"]).get("city", "").lower() for c in calls)
    ok = len(calls) == 3 and all(any(n in c for c in cities) for n in ("paris", "tokyo", "lima"))
    record("tool calls, parallel", ok, "" if ok else repr(cities))
    if first:
        history = [{"role": "user", "content": "What is the weather in Paris right now? Use the tool."},
                   {"role": "assistant", "tool_calls": first},
                   {"role": "tool", "tool_call_id": first[0]["id"], "name": "get_weather",
                    "content": "Hail, 3 degrees Celsius, wind 71 km/h"}]
        msg, _ = chat(history, tools=[WEATHER], tool_choice="auto")
        text = (msg.get("content") or "").lower()
        ok = "hail" in text and "71" in text
        record("answer from a tool result", ok, "" if ok else repr(text[:160]))
    else:
        record("answer from a tool result", False, "no tool call to answer")
    schema = {"type": "object", "properties": {"city": {"type": "string"}, "population_millions": {"type": "number"}},
              "required": ["city", "population_millions"], "additionalProperties": False}
    msg, _ = chat([{"role": "user", "content": "Give the largest city of Japan and its population in millions."}],
                  response_format={"type": "json_schema", "json_schema": {"name": "city", "schema": schema, "strict": True}})
    try:
        d = json.loads(msg.get("content") or "")
        ok = set(d) == {"city", "population_millions"} and "tokyo" in d["city"].lower()
    except Exception:
        ok = False
    record("JSON schema output", ok, "" if ok else repr(msg.get("content"))[:160])
    for name, rgb in (("red", (220, 20, 20)), ("blue", (20, 40, 220))):
        uri = "data:image/png;base64," + base64.b64encode(png(512, 512, rgb)).decode()
        msg, _ = chat([{"role": "user", "content": [
            {"type": "text", "text": "Which single colour fills this image? Answer with one word."},
            {"type": "image_url", "image_url": {"url": uri}}]}])
        ok = name in (msg.get("content") or "").lower()
        record("image input, %s" % name, ok, "" if ok else repr(msg.get("content"))[:120])


FILLER = ("The harbour office keeps a ledger of every vessel that ties up at the long quay. Entry %d notes the "
          "tide, the cargo and the name of the pilot, and the clerk signs each page before the lamp is put out. ")


def needle(lengths):
    for tokens in lengths:
        for depth in (0.1, 0.5, 0.9):
            secret = 100000 + (tokens * 7 + int(depth * 1000) * 13) % 899999
            n = max(4, int(tokens / 47))          # one filler sentence pair is about 47 tokens
            parts = ["Run %d-%d. " % (tokens, int(depth * 100))] + [FILLER % (i + secret % 97) for i in range(n)]
            parts.insert(1 + int(depth * n), "Remember this: the harbour master's secret number is %d. " % secret)
            prompt = "".join(parts) + "\n\nWhat is the harbour master's secret number? Answer with the number only."
            try:
                msg, usage = chat([{"role": "user", "content": prompt}], effort="low", max_tokens=2048)
                cached = (usage.get("prompt_tokens_details") or {}).get("cached_tokens", 0)
                ok = str(secret) in numbers(msg.get("content"))
                record("needle at %d %% of %d prompt tokens (%d cached)" % (depth * 100, usage.get("prompt_tokens", 0), cached),
                       ok, "" if ok else repr(msg.get("content"))[:120])
            except Exception as e:
                record("needle at %d %% of about %d tokens" % (depth * 100, tokens), False, "%s: %s" % (type(e).__name__, str(e)[:160]))


def gsm8k(n):
    rows = [json.loads(line) for line in open(os.path.join(WORK, "gsm8k-test.jsonl"))][:n]

    def one(r):
        gold = numbers(r["answer"].split("####")[-1])[0]
        try:
            msg, _ = chat([{"role": "user", "content": r["question"] + "\n\nEnd with the final number alone on the last line."}],
                          sampling=GREEDY)
            got = numbers(msg.get("content"))
            return bool(got) and float(got[-1]) == float(gold)
        except Exception:
            return False

    with ThreadPoolExecutor(16) as ex:
        hits = sum(ex.map(one, rows))
    record("GSM8K, first %d, greedy: %d correct (%.1f %%)" % (len(rows), hits, 100.0 * hits / len(rows)), True)


def tools(n):
    rows = [json.loads(line) for line in open(os.path.join(WORK, "tools.jsonl"))][:n]

    def one(args):
        r, effort = args
        try:
            msg, _ = chat(r["messages"], effort=effort, max_tokens=1024, sampling=GREEDY, tools=r["tools"], tool_choice="auto")
            names = {t["function"]["name"] for t in r["tools"]}
            calls = msg.get("tool_calls") or []
            return bool(calls) and all(c["function"]["name"] in names and isinstance(json.loads(c["function"]["arguments"]), dict)
                                       for c in calls)
        except Exception:
            return False

    for effort in (None, "high"):
        with ThreadPoolExecutor(16) as ex:
            hits = sum(ex.map(one, [(r, effort) for r in rows]))
        record("tool calls, %s: %d of %d well-formed" % ("reasoning_effort " + effort if effort else "no reasoning effort set",
                                                          hits, len(rows)), True)


def main():
    mode = sys.argv[1]
    if mode == "full":
        full()
    elif mode == "needle":
        needle([int(a) for a in sys.argv[2:]])
    elif mode == "gsm8k":
        gsm8k(int(sys.argv[2]))
    elif mode == "tools":
        tools(int(sys.argv[2]))
    else:
        raise SystemExit(__doc__)
    print("%d of %d passed (model %s)" % (sum(RESULTS), len(RESULTS), MODEL))
    sys.exit(0 if all(RESULTS) else 1)


if __name__ == "__main__":
    main()
