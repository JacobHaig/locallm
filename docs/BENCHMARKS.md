# Measured results

All runs: RTX 5080 16 GB (driving the desktop, WDDM), Core Ultra 9 285K, 32 GB RAM, Windows 11, driver 610.60.
Client-side over HTTP with `scripts/bench.py`, median of 3 runs. Reasoning off = greedy, 768 max tokens. Reasoning on
= temperature 1.0 / top-p 0.95 / top-k 20 (the model card's thinking settings), and the tok/s includes the reasoning
tokens because you wait for them. Raw results are in [benchmarks/](benchmarks/).

## Progress

Best result per stack on each test day, reasoning off, output tok/s (median of 3). Day-by-day detail:
[journal/](journal/).

| Date | Stack · pack · mode | prose | code | JSON | edit | 3D Snake | prompt reading | VRAM used before load |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 2026-12-12 | llama.cpp · UD-IQ4_XS · fast | 65 | 111 | 125 | 133 | – | ~870 | ~2.6 GB |
| 2026-12-12 | Basalt · STQ 3.0 · fast | 194 | 295 | 471 | 656 | – | ~7,000 (27K) | ~2.6 GB |
| 2026-12-13 | Basalt · STQ 3.0 · long | 212 | 216 | 408 | 482 | 278 | 11,604 (135K) | 3.1 GB |
| 2026-12-13 | qwen4_fast · IQ3_XXS · fast | 72 | 147 | 160 | 230 | 149 | ~2,100 | 1.1 GB |
| 2026-12-13 | **Basalt · NVFP4 · long** (default) | 212 | **447** | 531 | **819** | 462 | 14,878 (135K) | 0.9 GB |
| 2026-12-13 | Basalt · NVFP4 · mtp | **273** | 426 | 513 | 687 | 383 | 16,558 (4K) | 0.9 GB |
| 2026-12-13 | Basalt · NVFP4 · fast | 204 | 437 | **544** | 801 | **464** | **18,567** (4K) | 1.2 GB |
| 2026-12-13 | Basalt · NVFP4 · long, desktop apps open, 16.8 GiB free (`@desk`) | 209 | 389 | 482 | 719 | 426 | 5,175 (4K) | 1.7 GB |
| 2026-12-13 | Basalt · NVFP4 · long, desktop apps open, 16.1 GiB RAM free | 206 | 381 | 497 | 701 | 405 | 2,861 (23K) | 1.7 GB |
| 2026-12-13 | Basalt · NVFP4 · long, desktop apps open, 13.3 GiB free (5.6 GiB experts on SSD) | 167 | 161 | 350 | 491 | 179 | 3,007 (23K) | 1.7 GB |
| reference | Basalt · NVFP4, community run, Linux RTX 5080, 47 GB RAM | 387 | – | 907 | – | – | 20,664 (16K) | – |

The Linux reference had 47 GB of RAM and no WDDM; how much of the gap each explains hasn't been tested here.

## 2026-12-13 (evening): the desktop as used

Raw data: [`benchmarks/2026-12-13-desktop/`](benchmarks/2026-12-13-desktop/) (matrix.json with per-start placement,
server logs, games, report.html). NVFP4 `long`, reasoning off, 3 runs per workload, Discord, Brave, Steam, VS Code,
Orca, Claude and T3 Code open, VRAM used before load 1.7 GB. Each row is one server start, in order.

| Variant | Free RAM at start | Basalt saw | Experts RAM / SSD | prose | code | JSON | edit | 3D Snake | agent write | agent read | agent wall |
|---|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| default (`@base`) | 13.3 GiB | 9.0 GiB | 2.3 / 5.6 GiB | 167 | 161 | 350 | 491 | 179 | 184 | 3,007 | 26 s |
| `--vision off` | 15.4 GiB | 12.0 GiB | 7.6 / 0 GiB | 207 | 398 | 517 | 740 | 429 | 450 | 3,030 | 16 s |
| `--ram-reserve-mib 1024` | 16.0 GiB | 11.7 GiB | 7.9 / 0 GiB | did not start: `RAM ran out loading (1017 MiB free)` | | | | | | | |
| `--vision off --ram-reserve-mib 1024` | 15.7 GiB | 12.3 GiB | 7.8 / 0 GiB | 209 | 381 | 452 | 736 | 420 | 503 | 3,609 | 14 s |
| default again (`@base2`) | 16.1 GiB | 11.8 GiB | 7.4 / 0.3 GiB | 206 | 381 | 497 | 701 | 405 | 433 | 2,861 | 16 s |

Agent task: a 23.4K-token generated codebase, then write `app/audit.py` plus tests (all 15 runs parse). Read = prompt
tokens / time to first token, write = output tok/s while streaming.

- **Free RAM at server start decides the speed, via a cliff in Basalt's placement** (see
  [TUNING §1b](TUNING.md#1b-keep-ram-free-the-biggest-factor-measured-so-far)): at 9.0 GiB Basalt-free, 5.6 GiB of
  experts were read from the SSD and code / game / agent writing ran at 0.4–0.5× of the rows where all experts sat in
  RAM. The two default rows differ only in how much RAM the other apps held at the time.
- `--vision off`'s first row looked like a 2.4× code win; most of that was the 2.1 GiB more RAM free when it started.
  `@base2` (vision on, 16.1 GiB free) ran at the same speed.
- Prompt reading (2.9–3.6K tok/s on 23K tokens) barely moves with expert placement.
### The desktop matrix, reasoning off and on (`@desk`, 21:16)

One start at 16.8 GiB free (every expert in RAM: 11.7 GiB GPU, 7.9 GiB RAM), all workloads, reasoning off then on,
then prompt reading. Against the clean afternoon run (same config, 17–21 GiB free, fewer apps):

| Reasoning | prose | code | JSON | edit | 3D Snake | agent read | agent write | agent total | agent answer | agent wall |
|---|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|
| off | 209 | 389 | 482 | 719 | 426 tok/s, 2,197 tokens, 5 s | 2,995 | 491 | 242 | 242 | 16 s |
| on | 200 | 269 | 367 | 488 | 328 tok/s, 4,605 tokens (3,043 reasoning), 14 s | 2,852 | 328 | 260 | 104 | 39 s |
| off, as share of the clean run | 0.99 | 0.87 | 0.91 | 0.88 | 0.92 | – | – | – | – | – |
| on, as share of the clean run | 0.92 | 0.78 | 0.77 | 0.82 | 0.99 | – | – | – | – | – |

All 3D Snake and agent outputs parse (12 of 12). With reasoning on, the agent task spends 6,365 of its 10,086 tokens
reasoning: total throughput rises (260 tok/s) while visible-answer throughput falls to 104 tok/s and the request
takes 2.4× as long.

**Prompt reading is where the desktop loses most:** 4K prompts read at 5,175 tok/s (clean run 14,555), 32K at 2,974
(clean 7,014, itself one fast 12.4K run and one 1.6K run), 128K at 7,263 (clean 13,310). Basalt's engine log
([`engine-evening.log`](benchmarks/2026-12-13-desktop/engine-evening.log) against
[`engine-afternoon.log`](benchmarks/2026-12-13-matrix/engine-afternoon.log)) shows similar expert-cache lending
(4K: 1.11 vs 1.28 GiB; 32K: 4.62 vs 5.76 GiB) and hit rates (67–90% vs 67–88%) in both runs, so the GPU cache
doesn't explain a 2–3× gap. What differs: on the desktop Basalt starts serving
with 1.6–2.0 GiB free (vision on), under its 2 GiB RAM guard; in the afternoon it had 2.6–3.0 GiB. The 128K read ran
at ~17.8K tok/s for its first 96K tokens (large chunks stream every expert to the GPU) and slowed on the rest.
Being tested: `--prefill-cpu-share` and `--vision off` (`config/sweeps/prefill-share.json`).

- **Placement A/B** (load-only, `config/sweeps/placement-ab.json`, default and `--vision off` alternated, 3 starts each,
  21:12–21:14, 16.6–16.8 GiB free in Windows for all six): Basalt planned with 12.4–12.5 GiB free with vision and
  13.4–13.5 GiB without, i.e. **vision off adds 1.0 GiB to what Basalt plans with**. Every start put all experts in RAM
  (7.8–7.9 GiB) and 11.7–11.8 GiB on the GPU. After load, vision off left only 0.2 GiB more free (3.4–3.5 vs 3.2–3.3
  GiB) and loaded ~1.5 s faster (17.9–18.6 vs 19.5–21.1 s). It matters at the edge of the cliff, not while serving.

## 2026-12-13: the full matrix

[`benchmarks/2026-12-13-matrix/`](benchmarks/2026-12-13-matrix/) holds `matrix.json`, `matrix.md`, every generated
game, every server log, and [`report.html`](benchmarks/2026-12-13-matrix/report.html) (self-contained; open it in a
browser). Run with `python scripts/matrix.py`, one server at a time, each config started fresh.

New workload: **one-shot 3D Snake**. The prompt asks for a complete, playable 3D Snake game in Python with the Ursina
engine (20×20 grid, angled camera, arrows/WASD, food, growth, game over, R to restart, score, rising speed) as one
code block. `bench.py` saves each answer and checks it parses (`ast.parse`) and uses Ursina. It doesn't run the game.

Output tok/s (reasoning off / on):

| Pack · mode | prose | code | JSON | edit | 3D Snake | game time | game tokens (reasoning) |
|---|---:|---:|---:|---:|---:|---:|---:|
| **NVFP4 · long** (default) | 212 / 217 | **447** / **347** | 531 / **478** | **819** / **594** | 462 / 333 | **5 s** / 13 s | 2,256 / 4,397 (2,913) |
| NVFP4 · fast | 204 / 227 | 437 / 316 | **544** / 434 | 801 / 447 | **464** / 347 | 6 s / 12 s | 2,675 / 3,998 (2,331) |
| NVFP4 · mtp | **273** / **245** | 426 / 296 | 513 / 430 | 687 / 443 | 383 / **390** | 6 s / 11 s | 2,246 / 4,201 (2,714) |
| NVFP4 · max (1M ctx) | 218 / 210 | 420 / 213 | **544** / 406 | 782 / 460 | 437 / 342 | 6 s / 8 s | 2,379 / 2,888 (594) |
| STQ 3.0 · fast | 200 / 196 | 249 / 184 | 405 / 324 | 559 / 443 | 260 / 213 | 8 s / 16 s | 1,968 / 3,498 (2,208) |
| STQ 3.0 · long | 212 / 194 | 216 / 166 | 408 / 385 | 482 / 451 | 278 / 239 | 8 s / 19 s | 2,286 / 4,234 (2,788) |
| STQ 3.0 · mtp | 219 / 201 | 175 / 138 | 304 / 242 | 439 / 319 | 206 / 244 | 11 s / 23 s | 2,207 / 4,435 (2,707) |
| qwen4_fast · IQ3_XXS | 72 / 80 | 147 / 117 | 160 / 157 | 230 / 198 | 149 / 133 | 13 s / 31 s | 1,872 / 4,137 |

All 48 game runs parsed as valid Python and imported Ursina. Bold = best in the column.

Prompt reading (server counter, median of 2 runs after one warm-up prompt):

| Pack · mode | ~4K | ~16K | ~33K | ~61K | ~135K |
|---|---:|---:|---:|---:|---:|
| NVFP4 · fast | 18,567 | 17,358 | 12,096 (1 run) | 1,836 (paging) | — |
| NVFP4 · mtp | 16,558 | 14,699 | 12,050 | 5,693 (RAM low) | — |
| NVFP4 · long | 18,026 | — | 7,180 (1 run slow) | — | 14,878 |
| NVFP4 · max | 15,763 | — | — | — | 12,113 |
| STQ 3.0 · mtp | 5,348 | 8,533 | 9,319 | 9,810 | — |
| qwen4_fast | ~2,100 (client) | ~2,100 | ~2,100 | ~2,100 | — |

The dips at 33–61K line up with `RAM low: … < 2048 MiB guard` warnings in the server logs: other apps were using RAM
during the test. The same engine reads 135K-token prompts at 12–15K tok/s. NVFP4 · max at ~555K tokens was stopped by
Basalt's RAM guard ("other programs took 2908 MiB since the engine was ready"), and the ~1M size overshot the
context (1,069,659 + 2 > 1,048,576 tokens); `matrix.py` now asks for 950K.

GPU load, reasoning off, during the game (nvidia-smi every 250 ms):

| Pack · mode | GPU busy | power | SM clock | VRAM peak |
|---|---:|---:|---:|---:|
| NVFP4 · fast / long / max / mtp | 91–95% | 192–214 W | 2,845 MHz | 15.1–15.2 GB |
| qwen4_fast | 99% | 108 W | 2,872 MHz | 14.9 GB |

The card is rated 360 W. NVFP4 at ~210 W is computing; qwen4_fast at 99% busy and ~108 W is waiting on experts
fetched from RAM over PCIe.

Conditions. VRAM used before load: NVFP4 0.9–1.2 GB, STQ 2.4–3.1 GB (more apps open), qwen4_fast 1.1 GB. Free RAM
before load 17.2–21.2 GiB. NVFP4 placed 12.2–12.9 GiB on the GPU and 7.0–7.4 GiB of experts in RAM in every mode.
llama.cpp was dropped from this run: with 2.8 GB of RAM free it paged to disk at 7–14 tok/s. Its row in the report is
the 2026-12-12 run below.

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
python .\scripts\bench.py --workloads game --thinking
python .\scripts\matrix.py --configs nvfp4:long,nvfp4:mtp   # or the whole matrix, servers started for you
```

Close GPU-heavy apps first, and stop GPU jobs such as training runs. To compare against these numbers, check
`nvidia-smi` shows ~13 GB or more free.
