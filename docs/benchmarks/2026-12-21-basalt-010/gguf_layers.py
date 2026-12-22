"""Bytes per layer in a GGUF file, split into MoE experts and the rest, from its tensor table (the header only). Sizes
which `--n-cpu-moe N` keeps in RAM (layers 0..N-1's experts) and what stays on the GPU.

  python gguf_layers.py <shard-1.gguf> [--n-cpu-moe 20,30,34]
"""

import argparse
import re
import struct
from collections import defaultdict

SCALAR = {0: "B", 1: "b", 2: "H", 3: "h", 4: "I", 5: "i", 6: "f", 7: "?", 10: "Q", 11: "q", 12: "d"}


def read(f, fmt):
    return struct.unpack("<" + fmt, f.read(struct.calcsize("<" + fmt)))[0]


def string(f):
    return f.read(read(f, "Q")).decode("utf-8", "replace")


def value(f, t):
    if t == 8:
        return string(f)
    if t == 9:
        et, n = read(f, "I"), read(f, "Q")
        if et in SCALAR:  # skip arrays of scalars in one read
            f.seek(n * struct.calcsize("<" + SCALAR[et]), 1)
            return None
        return [value(f, et) for _ in range(n)]
    return read(f, SCALAR[t])


def tensors(path):
    with open(path, "rb") as f:
        assert f.read(4) == b"GGUF", "not a GGUF file"
        read(f, "I")
        n_t, n_kv = read(f, "Q"), read(f, "Q")
        kv = {}
        for _ in range(n_kv):
            k = string(f)
            kv[k] = value(f, read(f, "I"))
        infos = []
        for _ in range(n_t):
            name = string(f)
            dims = [read(f, "Q") for _ in range(read(f, "I"))]
            read(f, "I")
            infos.append((name, read(f, "Q")))
        align = kv.get("general.alignment") or 32
        start = -(-f.tell() // align) * align
        f.seek(0, 2)
        end = f.tell() - start
    infos.sort(key=lambda x: x[1])
    return kv, [(n, (infos[i + 1][1] if i + 1 < len(infos) else end) - o) for i, (n, o) in enumerate(infos)]


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("gguf")
    p.add_argument("--n-cpu-moe", default="20,30,32,34,36")
    a = p.parse_args()
    kv, ts = tensors(a.gguf)
    experts, other, rest = defaultdict(int), defaultdict(int), 0
    for name, size in ts:
        m = re.match(r"blk\.(\d+)\.", name)
        if not m:
            rest += size
        elif re.search(r"_exps\.", name):
            experts[int(m.group(1))] += size
        else:
            other[int(m.group(1))] += size
    layers = max(experts) + 1
    gib = 2**30
    print(f"{a.gguf}: {len(ts)} tensors, {layers} layers with experts; "
          f"experts {sum(experts.values()) / gib:.2f} GiB, other layer tensors {sum(other.values()) / gib:.2f} GiB, "
          f"outside layers {rest / gib:.2f} GiB; per layer experts {sum(experts.values()) / layers / 2**20:.0f} MiB")
    for n in [int(x) for x in a.n_cpu_moe.split(",")]:
        ram = sum(experts[i] for i in range(min(n, layers)))
        gpu = sum(experts.values()) - ram + sum(other.values()) + rest
        print(f"  --n-cpu-moe {n}: experts in RAM {ram / gib:.2f} GiB, weights on the GPU {gpu / gib:.2f} GiB")


if __name__ == "__main__":
    main()
