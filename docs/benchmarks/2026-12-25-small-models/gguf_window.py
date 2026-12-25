"""What a model's conversation takes on the card, from its GGUF header alone: GiB of weights, KiB a token with an 8-bit KV cache, and the total at some
window sizes. Written after Nanbeige4.3-3B, a 3.7 GB file, took 15.1 GiB with a 128K window (2026-12-25 01:38).

  python docs/benchmarks/2026-12-25-small-models/gguf_window.py <pin> [<pin> ...]
"""
import os
import struct
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))), "scripts"))
import common  # noqa: E402

SIZES = {0: "<B", 1: "<b", 2: "<H", 3: "<h", 4: "<I", 5: "<i", 6: "<f", 7: "<?", 10: "<Q", 11: "<q", 12: "<d"}


def header(path):
    """A GGUF file's metadata; arrays longer than 200 are left out."""
    with open(path, "rb") as f:
        def num(t):
            return struct.unpack(SIZES[t], f.read(struct.calcsize(SIZES[t])))[0]

        def value(t):
            if t == 8:
                return f.read(num(10)).decode("utf-8", "replace")
            if t == 9:
                kind, n = num(4), num(10)
                out = [value(kind) for _ in range(n)]
                return out if n <= 200 else f"[{n}]"
            return num(t)

        assert f.read(4) == b"GGUF"
        num(4), num(10)
        return {f.read(num(10)).decode(): value(num(4)) for _ in range(num(10))}


if __name__ == "__main__":
    for pin in sys.argv[1:]:
        path = common.model_file(pin)
        h = header(path)
        a = h["general.architecture"]
        meta = {k.removeprefix(a + "."): v for k, v in h.items() if k.startswith(a + ".") and not isinstance(v, str)}
        print(f"\n{pin}: {a}, {os.path.getsize(path) / 2**30:.1f} GiB")
        print("  " + ", ".join(f"{k}={v}" for k, v in meta.items() if any(w in k for w in ("block_count", "loop", "context", "head_count_kv", "key_length", "value_length", "interval"))))
        layers, heads = meta["block_count"], meta["attention.head_count"]
        kv = meta.get("attention.head_count_kv", heads)
        kv = kv if isinstance(kv, list) else [kv] * layers
        top = heads if isinstance(heads, int) else max(heads)
        k, v = (meta.get(f"attention.{x}_length", meta["embedding_length"] // top) for x in ("key", "value"))
        # Layers that keep the whole conversation: one in `full_attention_interval` for Qwen3.5-type models, the ones without a sliding window for
        # Inkling. A looped model runs layers more than once and keeps each pass (nanbeige: all of them; Inkling: loop.start to loop.end).
        every, sliding = meta.get("full_attention_interval", 1), meta.get("attention.sliding_window_pattern") or [False] * layers
        passes = [meta.get("num_loops", 1) * (meta.get("loop.count", 1) if meta.get("loop.start", 0) <= i < meta.get("loop.end", 0) else 1) for i in range(layers)]
        token = sum(n * p for i, (n, s, p) in enumerate(zip(kv, sliding, passes)) if not s and (i + 1) % every == 0) * (k + v) * 34 / 32  # q8_0: 34 bytes for 32 values
        print(f"  {token / 1024:.1f} KiB a token; weights + window, before the engine's work buffers and a drafter: "
              + ", ".join(f"{c // 1024}K {os.path.getsize(path) / 2**30 + token * c / 2**30:.1f}" for c in (32768, 65536, 98304, 131072)) + " GiB")
