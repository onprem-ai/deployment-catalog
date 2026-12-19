"""make_cards.py coder KEEP_SET.json MEM_FRACTION: the 210-expert coder card directory from the prune224 card.

PRUNE224_CARD_DIR: the deepseek-v4-1-flash-1017-prune224 card (files as in the catalog); measured-block.txt
(optional): the measured GPU memory to insert.
CARD_CONTEXT (default 204800) and CARD_MEMORY_LIMIT_GIB (default 32) set context and host memory."""
import os, re, shutil, sys
V, KEEP, FRAC = sys.argv[1], sys.argv[2], float(sys.argv[3])
SRC = os.environ.get("PRUNE224_CARD_DIR", "prune224"); DST = V
NAME = {"coder": "deepseek-v4-1-flash-1017-prune210-coder"}[V]
SERVED = {"coder": "deepseek-v4.1-flash-coder"}[V]
KEEPNAME = {"coder": "keep210-coder.json"}[V]
if os.path.exists(DST): shutil.rmtree(DST)
shutil.copytree(SRC, DST, ignore=shutil.ignore_patterns("benchmarks", "journal", "__pycache__"))
os.remove(os.path.join(DST, "container-files/dsv41-keep224r2-d64.json"))
shutil.copy(KEEP, os.path.join(DST, "container-files", KEEPNAME))
os.makedirs(os.path.join(DST, "journal"), exist_ok=True)
c = open(os.path.join(DST, "compose.yaml")).read()
c = c[c.index("services:"):]
head = {"coder": ("# DeepSeek V4.1 Flash 1017 for coding on two RTX PRO 6000: routed experts pruned at load time to the\n"
                  "# 210 of 384 per layer that carry the most routing mass on coding requests (container-files/keep210-coder.json,\n"
                  "# ranked on 8,000 prompts of onprem-ai--coding-prompts--v1 only; see the journal). The DSpark\n"
                  "# drafter keeps all 128 experts. Pruning runs from container-files (expert_keep.py through sitecustomize.py,\n"
                  "# which also keeps the image's disk-Engram hook). Image: the official 1017 card's, unchanged.\n")}[V]
c = head + c
c = re.sub(r"--served-model-name \S+", "--served-model-name " + SERVED, c)
c = re.sub(r"--mem-fraction-static [0-9.]+", "--mem-fraction-static %.3f" % FRAC, c)
c = c.replace("--max-running-requests 4 --cuda-graph-max-bs-decode 4", "--max-running-requests 8 --cuda-graph-max-bs-decode 8")
CTX = int(os.environ.get("CARD_CONTEXT", "204800"))
c = c.replace("--context-length 1048576", "--context-length %d" % CTX)
c = c.replace('DSV41_EXPERT_KEEP_SET: "/opt/profile-files/dsv41-keep224r2-d64.json"', 'DSV41_EXPERT_KEEP_SET: "/opt/profile-files/%s"' % KEEPNAME)
assert "--max-running-requests 8" in c and KEEPNAME in c
LIMIT = int(os.environ.get("CARD_MEMORY_LIMIT_GIB", "32"))
c = c.replace("          memory: 32G\n", "          memory: %dG\n" % LIMIT)
open(os.path.join(DST, "compose.yaml"), "w").write(c)
a = open(os.path.join(DST, "ai-deploy.yaml")).read()
i = a.index("  measured_gpu_memory_bytes_per_device:"); j = a.index("\napi:")
a = a[:i].rstrip("\n") + "\n" + a[j:]
a = re.sub(r"engine_memory_booking_bytes_per_device: \d+", "engine_memory_booking_bytes_per_device: %d" % round(FRAC * 97887 * 1024 * 1024), a)
if os.path.exists("measured-block.txt"):
    a = re.sub(r"(  engine_memory_booking_bytes_per_device: \d+\n)", lambda m: m.group(1) + open("measured-block.txt").read(), a, count=1)
a = a.replace("routing_model_id: deepseek-v4.1-flash-prune224", "routing_model_id: " + SERVED)
a = a.replace("parameter_count: 515000000000", "parameter_count: 502000000000")
a = a.replace("max_context_length: 1048576", "max_context_length: %d" % CTX)
a = a.replace("    host_bytes: 34359738368\n", "    host_bytes: %d\n" % (LIMIT * 1024**3))
sub = {"coder": "Coder · pruned 210/384 experts · 2× GPU · disk Engram"}[V]
a = re.sub(r"(?m)^  subtitle: .*$", "  subtitle: " + sub, a)
i = a.index("  short_description: >-\n"); j = a.index("\n  maturity:")
desc = {"coder": ("    DeepSeek V4.1 Flash 1017 tuned for coding: its routed experts pruned at load time to the 210 of 384 per\n"
                  "    layer that carry the most routing mass on real coding requests, so it fits two RTX PRO 6000 Blackwell\n"
                  "    GPUs with the full DSpark drafter, 8 parallel requests and 200k context. Native FP4 experts, Engram tables\n"
                  "    read from local disk, upstream SGLang (pinned September build).")}[V]
a = a[:i] + "  short_description: >-\n" + desc + a[j:]
open(os.path.join(DST, "ai-deploy.yaml"), "w").write(a)
print("built", DST, NAME)
