# Measured results

All runs: RTX 5080 16 GB (driving the desktop, WDDM), Core Ultra 9 285K, 32 GB RAM, Windows 11, driver 610.60.
Client-side over HTTP with `scripts/bench.py`: temperature 0, reasoning off, 768 max tokens, median of 3 runs.
Raw results are in [benchmarks/](benchmarks/).

## 2026-12-12

VRAM free before load: ~13.4 GB (desktop and apps held ~2.6 GB). System RAM free: ~8 GB.

| Stack | Mode | prose | code | struct (JSON) | edit (repetitive) | Prefill, 26.8K-token prompt |
|---|---|---:|---:|---:|---:|---:|
| **Basalt v0.7.3 + STQ 3.0 bpw** | `fast` (64K, int8 KV, DFlash2) | **194** | **295** | **471** | **656** | **~7,000 tok/s** (3.8 s) |
| llama.cpp b12977 + UD-IQ4_XS | `fast` (32K, q8_0 KV, MTP n=3) | 65 | 111 | 125 | 133 | ~870 tok/s (30.9 s) |

Decode tok/s. Time to first token on short prompts: Basalt 0.03–0.05 s, llama.cpp 0.09–0.13 s.

Both answered the sanity prompts correctly (17×23 = 391; counted 1,100 records in the 26.8K-token prompt).

**Basalt is 2.6–4.9× faster at decode and 8× faster at prefill**, at higher measured accuracy (91.2% BF16 top-1).
Its numbers sit near the upstream Windows RTX 5080 community runs (270 / 720 / 236 conv/struct/prose) despite ~2.6 GB
of VRAM held by the desktop: at load, 11.5 GiB was on the GPU and 2.6 GiB of experts in RAM.

### llama.cpp placement notes

| Config | prose | code | struct |
|---|---:|---:|---:|
| `-ot per_layer_token_embd=CPU` (Unsloth README) | 7 | 13 | — |
| `--fit` auto placement, no `-ot` (now the default) | 50–65 | 78–111 | 108–125 |
| + `--fit-target 512 --moe-cache-mib 1536` | 34 | 48 | 83 |
| `--spec-draft-n-max 2` | 56 | 55 | 101 |

(The rows other than the 3-run default used 1 run × 256 tokens, so treat them as rough.) Any `-ot` makes `--fit`
abort ("tensor_buft_overrides already set by user"), and the weights then overflow VRAM into WDDM shared memory.

## Reproduce

```powershell
.\scripts\serve.ps1                               # terminal 1
python .\scripts\bench.py --json bench-mine.json  # terminal 2
```

Close GPU-heavy apps first, and stop GPU jobs such as training runs. To compare against these numbers, check
`nvidia-smi` shows ~13 GB or more free.
