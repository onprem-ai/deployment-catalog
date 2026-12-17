"""fetch_compare.py LOCAL_1214_DIR OUT_DIR

Reads the 43 attention output projections (wo_b weight and scale of the 40 target layers and the 3 DSpark
drafter stages) of DeepSeek V4.1 Flash 1017 from Hugging Face by byte range, without downloading the
shards, writes them to OUT_DIR/wo_b-1017.safetensors, and compares each with the same tensor of the local
1214 checkpoint: equal bytes, and for unequal ones the relative difference of the dequantized weights.
"""
import hashlib
import json
import os
import re
import struct
import sys
import urllib.request

REPO = "https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1017/resolve/1bae0e1088993b9b82de08f59de5be5a34e42170/"
WO_B = re.compile(r"(?:^|\.)(layers|mtp)\.(\d+)\.attn\.wo_b\.(weight|scale)$")


def get(url, start=None, end=None):
    req = urllib.request.Request(url, headers={"User-Agent": "dsv41-compare"})
    if start is not None:
        req.add_header("Range", "bytes=%d-%d" % (start, end))
    with urllib.request.urlopen(req, timeout=300) as r:
        return r.read()


def header_remote(shard):
    n = struct.unpack("<Q", get(REPO + shard, 0, 7))[0]
    return n, json.loads(get(REPO + shard, 8, 8 + n - 1))


def header_local(path):
    with open(path, "rb") as f:
        n = struct.unpack("<Q", f.read(8))[0]
        return n, json.loads(f.read(n))


def main(local, out):
    os.makedirs(out, exist_ok=True)
    idx17 = json.loads(get(REPO + "model.safetensors.index.json"))["weight_map"]
    idx14 = json.load(open(os.path.join(local, "model.safetensors.index.json")))["weight_map"]
    names = sorted(n for n in idx17 if WO_B.search(n))
    print("1017 wo_b tensors:", len(names), "in", len({idx17[n] for n in names}), "shards", flush=True)
    blobs, meta, off = [], {}, 0
    rows = []
    heads17, heads14 = {}, {}
    for name in names:
        s17 = idx17[name]
        if s17 not in heads17:
            heads17[s17] = header_remote(s17)
        n17, h17 = heads17[s17]
        a, b = h17[name]["data_offsets"]
        data17 = get(REPO + s17, 8 + n17 + a, 8 + n17 + b - 1)
        assert len(data17) == b - a, (name, len(data17), b - a)
        blobs.append(data17)
        meta[name] = {"dtype": h17[name]["dtype"], "shape": h17[name]["shape"], "data_offsets": [off, off + len(data17)]}
        off += len(data17)
        s14 = idx14.get(name)
        same = None
        if s14:
            if s14 not in heads14:
                heads14[s14] = header_local(os.path.join(local, s14))
            n14, h14 = heads14[s14]
            m14 = h14[name]
            with open(os.path.join(local, s14), "rb") as f:
                f.seek(8 + n14 + m14["data_offsets"][0])
                data14 = f.read(m14["data_offsets"][1] - m14["data_offsets"][0])
            same = data14 == data17
            frac = sum(x == y for x, y in zip(data14, data17)) / max(len(data17), 1) if not same else 1.0
        rows.append((name, same, frac if s14 else None))
        print("%-40s %s %s" % (name, {True: "IDENTICAL", False: "differs", None: "missing in 1214"}[same],
                                 "" if same in (True, None) else "(%.4f of bytes equal)" % frac), flush=True)
    hdr = json.dumps(meta).encode()
    path = os.path.join(out, "wo_b-1017.safetensors")
    with open(path, "wb") as f:
        f.write(struct.pack("<Q", len(hdr)) + hdr)
        for bl in blobs:
            f.write(bl)
    print("wrote", path, os.path.getsize(path), "bytes, sha256", hashlib.sha256(open(path, "rb").read()).hexdigest(), flush=True)
    print("SUMMARY: %d identical, %d differ, %d missing" % (sum(r[1] is True for r in rows), sum(r[1] is False for r in rows), sum(r[1] is None for r in rows)))


if __name__ == "__main__":
    main(*sys.argv[1:])
