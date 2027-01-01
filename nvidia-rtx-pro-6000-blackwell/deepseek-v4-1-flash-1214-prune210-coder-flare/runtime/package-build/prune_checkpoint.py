#!/usr/bin/env python3
"""Write a pruned copy of a DeepSeek V4.1 Flash checkpoint directory.

prune_checkpoint.py SRC DST KEEP.json

Keeps, in every decoder layer, only the routed experts KEEP.json lists ({"0": [ids], ..., "39": [...]}),
renumbers them 0..n-1 in the listed order, selects the same rows of the router (gate.weight, gate.bias,
gate.bias_vl), and sets n_routed_experts in config.json. The drafter (mtp.*) is left as it is.

Works on bytes only (no tensor library): a tensor is copied as its byte range, a router tensor row by row.
Shards without a changed tensor are hard-linked. Every shard is written without holes, as the source is.
"""
import json
import os
import re
import struct
import sys

EXPERT = re.compile(r"^(?P<pre>.*?)layers\.(?P<idx>\d+)\.ffn\.experts\.(?P<e>\d+)\.(?P<rest>.+)$")
GATE = re.compile(r"^(?P<pre>.*?)layers\.(?P<idx>\d+)\.ffn\.gate\.(?P<what>weight|bias|bias_vl)$")
CHUNK = 64 << 20


def read_header(path):
    with open(path, "rb") as f:
        (n,) = struct.unpack("<Q", f.read(8))
        header = json.loads(f.read(n))
    return header, 8 + n


def plan_tensor(name, keep, n_source):
    """Return (new_name, rows) : new_name None drops the tensor; rows None copies it whole."""
    m = EXPERT.match(name)
    if m:
        ids = keep[m["idx"]]
        e = int(m["e"])
        if e not in ids:
            return None, None
        return f'{m["pre"]}layers.{m["idx"]}.ffn.experts.{ids.index(e)}.{m["rest"]}', None
    m = GATE.match(name)
    if m:
        return name, keep[m["idx"]]
    return name, None


def copy_range(src, dst, begin, end):
    src.seek(begin)
    left = end - begin
    while left:
        buf = src.read(min(CHUNK, left))
        if not buf:
            raise IOError("short read")
        dst.write(buf)
        left -= len(buf)


def rewrite_shard(src_path, dst_path, keep, n_source, stats):
    header, base = read_header(src_path)
    meta = header.pop("__metadata__", None)
    entries = sorted(header.items(), key=lambda kv: kv[1]["data_offsets"][0])
    plans = [(name, info) + plan_tensor(name, keep, n_source) for name, info in entries]
    if all(new == name and rows is None for name, _, new, rows in plans):
        os.link(src_path, dst_path)
        stats["linked"] += 1
        return {name: info for name, info in entries}
    new_header, offset = {}, 0
    layout = []
    for name, info, new, rows in plans:
        if new is None:
            stats["dropped"] += 1
            continue
        begin, end = info["data_offsets"]
        shape = list(info["shape"])
        size = end - begin
        if rows is not None:
            if shape[0] != n_source:
                raise ValueError(f"{name}: first dimension {shape[0]}, expected {n_source}")
            row = size // shape[0]
            shape[0] = len(rows)
            size = row * len(rows)
            stats["gates"] += 1
        elif new != name:
            stats["renamed"] += 1
        new_header[new] = {"dtype": info["dtype"], "shape": shape, "data_offsets": [offset, offset + size]}
        layout.append((info, rows, size))
        offset += size
    if not new_header:
        stats["emptied"] += 1
        return {}
    out = dict(new_header)
    if meta is not None:
        out = {"__metadata__": meta, **out}
    blob = json.dumps(out, separators=(",", ":")).encode()
    blob += b" " * (-len(blob) % 8)
    with open(src_path, "rb") as src, open(dst_path, "wb") as dst:
        dst.write(struct.pack("<Q", len(blob)))
        dst.write(blob)
        for info, rows, size in layout:
            begin, end = info["data_offsets"]
            if rows is None:
                copy_range(src, dst, base + begin, base + end)
            else:
                row = (end - begin) // info["shape"][0]
                for r in rows:
                    copy_range(src, dst, base + begin + r * row, base + begin + (r + 1) * row)
    stats["rewritten"] += 1
    return new_header


def set_expert_count(node, n_source, n_new, path=""):
    changed = []
    if isinstance(node, dict):
        for k, v in node.items():
            if k == "n_routed_experts" and v == n_source:
                node[k] = n_new
                changed.append(path + "/" + k)
            else:
                changed += set_expert_count(v, n_source, n_new, path + "/" + k)
    return changed


def main(src, dst, keep_path):
    keep = {k: list(v) for k, v in json.load(open(keep_path)).items() if not k.startswith("mtp.")}
    sizes = {len(v) for v in keep.values()}
    if len(sizes) != 1:
        raise SystemExit(f"keep set has layers of different sizes: {sorted(sizes)}")
    n_new = sizes.pop()
    index = json.load(open(os.path.join(src, "model.safetensors.index.json")))
    config = json.load(open(os.path.join(src, "config.json")))
    text = config.get("text_config", config)
    n_source = text["n_routed_experts"]
    if sorted(keep, key=int) != [str(i) for i in range(text["num_hidden_layers"])]:
        raise SystemExit("keep set does not name every layer exactly once")
    os.makedirs(dst)
    shards = sorted(set(index["weight_map"].values()))
    stats = dict(linked=0, rewritten=0, emptied=0, dropped=0, renamed=0, gates=0)
    weight_map, total = {}, 0
    for i, shard in enumerate(shards, 1):
        header = rewrite_shard(os.path.join(src, shard), os.path.join(dst, shard), keep, n_source, stats)
        for name, info in header.items():
            weight_map[name] = shard
            total += info["data_offsets"][1] - info["data_offsets"][0]
        print(f"{i}/{len(shards)} {shard}: {len(header)} tensors", flush=True)
    changed = set_expert_count(text, n_source, n_new)
    if "quantization_config" in config:
        print("note: config.json has a quantization_config; check it for per-expert entries", flush=True)
    json.dump(config, open(os.path.join(dst, "config.json"), "w"), indent=2)
    new_index = {"metadata": {**index.get("metadata", {}), "total_size": total}, "weight_map": dict(sorted(weight_map.items()))}
    json.dump(new_index, open(os.path.join(dst, "model.safetensors.index.json"), "w"), indent=2)
    for name in sorted(os.listdir(src)):
        if name in shards or name in ("config.json", "model.safetensors.index.json") or name.startswith("."):
            continue
        if os.path.isfile(os.path.join(src, name)):
            os.link(os.path.join(src, name), os.path.join(dst, name))
    experts = sum(1 for n in weight_map if EXPERT.match(n))
    print(json.dumps({"experts_kept_per_layer": n_new, "of": n_source, "config_keys_changed": changed, **stats,
                      "expert_tensors": experts, "tensors": len(weight_map), "total_size": total}))


if __name__ == "__main__":
    main(*sys.argv[1:4])
