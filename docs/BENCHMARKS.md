# Measured results

All runs: RTX 5080 16 GB (driving the desktop, WDDM), Core Ultra 9 285K, 32 GB RAM, Windows 11, driver 610.60
(617.24 from 2026-12-15 02:44).
Client-side over HTTP with `scripts/bench.py`, median of 3 runs. Reasoning off = greedy, 768 max tokens. Reasoning on
= temperature 1.0 / top-p 0.95 / top-k 20 (the model card's thinking settings), and the tok/s includes the reasoning
tokens because you wait for them. Raw results are in [benchmarks/](benchmarks/). Scripts named `.ps1` below are Python since
2026-12-15 21:30, same name and behaviour (`serve.ps1 -Mode max` is now `serve.py --mode max`).

## Progress

Best result per stack on each test day, reasoning off, median of 3 runs. Day-by-day detail: [journal/](journal/).
Inputs (as measured on 2026-12-14): prose 48-token prompt → ~760 tokens written; code 55 → 768; JSON 82 → 768; edit
1,050 → 768; 3D Snake 144 → 2,000–4,200. Write tok/s = (output tokens − 1) ÷ seconds from the first to the last
output token. Read tok/s = prompt tokens ÷ seconds to the first output token, at the prompt size in brackets.

| Date | Stack · pack · mode | Prose write tok/s | Code write tok/s | JSON write tok/s | Edit write tok/s | 3D Snake write tok/s | Read tok/s (prompt size) | VRAM used before load |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 2026-12-12 | llama.cpp · UD-IQ4_XS · fast | 65 | 111 | 125 | 133 | – | ~870 | ~2.6 GB |
| 2026-12-12 | Basalt · STQ 3.0 · fast | 194 | 295 | 471 | 656 | – | ~7,000 (27K) | ~2.6 GB |
| 2026-12-13 | Basalt · STQ 3.0 · long | 212 | 216 | 408 | 482 | 278 | 11,604 (135K) | 3.1 GB |
| 2026-12-13 | qwen4_fast · IQ3_XXS · fast | 72 | 147 | 160 | 230 | 149 | ~2,100 | 1.1 GB |
| 2026-12-13 | **Basalt · NVFP4 · long**, auto prompt chunk (default until the night) | 212 | **447** | 531 | **819** | 462 | 14,878 (135K) | 0.9 GB |
| 2026-12-13 | Basalt · NVFP4 · mtp | **273** | 426 | 513 | 687 | 383 | 16,558 (4K) | 0.9 GB |
| 2026-12-13 | Basalt · NVFP4 · fast | 204 | 437 | **544** | 801 | **464** | 18,567 (4K) | 1.2 GB |
| 2026-12-13 | **Basalt · NVFP4 · long, new default** (16K prompt chunks, pinned RAM copy), desktop apps open, 19.7 GiB free (`@newdef`) | 204 | 416 | 499 | 721 | 433 | 19,000 (135K) | 1.7 GB |
| 2026-12-13 | Basalt · NVFP4 · fast, new default, apps open, 18.6 GiB free (`@nd`) | 203 | 394 | 516 | 747 | 439 | 17,909 (33K) | 1.7 GB |
| 2026-12-13 | Basalt · NVFP4 · mtp, new default, apps open, 18.1 GiB free (`@nd`) | 242 | 404 | 516 | 693 | 447 | 17,274 (33K) | 1.7 GB |
| 2026-12-13 | Basalt · NVFP4 · max (1M context), new default, apps open, 18.2 GiB free (`@nd`) | 204 | 400 | 476 | 736 | 419 | 17,008 (135K) | 1.7 GB |
| 2026-12-13 | Basalt · NVFP4 · long, desktop apps open, 16.8 GiB free (`@desk`) | 209 | 389 | 482 | 719 | 426 | 5,175 (4K) | 1.7 GB |
| 2026-12-13 | Basalt · NVFP4 · long, desktop apps open, 16.1 GiB RAM free | 206 | 381 | 497 | 701 | 405 | 2,861 (23K) | 1.7 GB |
| 2026-12-13 | Basalt · NVFP4 · long, desktop apps open, 13.3 GiB free (5.6 GiB experts on SSD) | 167 | 161 | 350 | 491 | 179 | 3,007 (23K) | 1.7 GB |
| 2026-12-14 | Basalt · NVFP4 · long, today's default (8K prompt chunks below 19.6 GiB), apps open, 16.8 GiB free | 211 | 409 | 549 | 730 | 434 | 16,849 (135K) | 1.2 GB |
| 2026-12-14 | Basalt · NVFP4 · max (1M context), same conditions | 210 | 418 | 524 | 733 | 423 | 16,393 (135K); **5,643 (1.02M)** | 1.2 GB |
| 2026-12-14 | Basalt · NVFP4 · long, 16K prompt chunks, 19.5 GiB free (`@c195-c16k`, prompts and agent only) | – | – | – | – | – | **19,259** (135K) | 1.2 GB |
| 2026-12-14 | Basalt v0.7.3 · NVFP4 · long, 8K chunks, apps open, 15.8–17.0 GiB free (`@rel-2..4`, median of 3 starts) | 210 | 419 | 491 | 732 | 428 | 15,726 (23K); 16,725 (135K) | 1.3 GB |
| 2026-12-14 | **Basalt main 8a71034 (built here)** · NVFP4 · long, same session (`@main-1..4`, median of 4 starts) | 214 | 423 | **538** | **758** | **452** | **16,044** (23K); 16,816 (135K) | 1.3 GB |
| 2026-12-14 | llama.cpp b12977 · UD-IQ4_XS · 64K, no mmap (GGUF head-to-head), 15.8 GiB free | 41 | 67 | 102 | 89 | 81 | 1,519 (23K); 32K read ran out of VRAM | 2.0 GB |
| 2026-12-14 | RustingStrata v1.8.5 · UD-IQ4_XS · 64K, q8 KV, MTP 1, 14.9 GiB free | 80 | 57 | 123 | 65 | 102 | 1,942 (23K); 2,227 (33K); 1,939 (61K) | 1.2 GB |
| 2026-12-15 | Betelgeuse v0.10.0 (built for sm_120) · UD-IQ4_XS · 64K, q4_0 KV, DFlash2, 18.7 GiB free | 84 | 137 | 175 | 230 | 179 | 5,312 (23K); 5,768 (33K); 5,907 (61K) | 0.8 GB |
| 2026-12-15 | Basalt v0.8.0 · NVFP4 · long, driver 617.24, 18.5 GiB free (one start) | 227 | 459 | **581** | **830** | 479 | 17,499 (23K); 20,010 (135K) | 0.8 GB |
| 2026-12-15 | Basalt v0.7.3 · NVFP4 · long, driver 617.24, 22.5 GiB free (one start, RAM guard hit) | 215 | 431 | 573 | 818 | **494** | **21,391** (33K); **20,415** (135K) | 0.8 GB |
| 2026-12-15 | Strata v0.2.32 · Balanced-v3 · 256K, int8 KV, MTP, 21.6 GiB free | 59 | 59 | 67 | 55 | 62 | 4,795 (23K); 4,602 (135K) | 1.6 GB |
| 2026-12-15 | Strata v0.2.32 · Balanced-v3 · 64K, MTP, 19.6 GiB free | 83 | 82 | 111 | 107 | 84 | 4,870 (23K) | 0.8 GB |
| 2026-12-21 | **Basalt v0.10.0** · NVFP4 · long, 19.7–20.3 GiB free (`@v0.10.0-1..3`, median of 3 starts) | **241** | 448 | 545 | 786 | 472 | 18,435 (23K); 19,521 (135K) | 1.1 GB |
| 2026-12-21 | Basalt v0.8.0 · NVFP4 · long, same session, alternating (`@v0.8.0-1..3`; RAM copy over the pin budget and kept pageable in 2 of 3 starts) | 205 | 413 | 506 | 723 | 419 | 18,618 (23K); 19,476 (135K) | 1.1 GB |
| 2026-12-21 | Basalt v0.10.0 · **STQ 2.5 v3** (every expert on the card) · long, 8K chunks, 20.6–21.6 GiB free (`@v0.10.0-ram-1..2`, `-direct-1..2`, median of 4 starts) | **263** | **557** | **607** | **873** | **574** | 7,043–8,506 (23K); 8,317–9,379 (135K) | 1.6 GB |
| 2026-12-21 | Basalt v0.10.0 · **STQ 2.5 v3**, table in RAM, **4K chunks** · long, 18.7 GiB free (`@v0.10.0-ram-c4096`, one start; 2K vision off the same; 2K with vision on read the SSD); **no SSD reads** | **293** | **619** | **679** | **962** | **640** | 5,740 (23K); 6,128 (33K); 6,574 (135K) | 0.7 GB |
| 2026-12-21 | L0xRE v0.1.8.2 · UD-IQ4_XS · 64K, its `Low` preset, 22.3 GiB free; **no SSD reads** | 44 | 95 | 86 | 121 | 99 | 3,195 (23K); 3,047 (33K); 2,983 (61K) | 0.9 GB |
| 2026-12-21 | llama.cpp b13569 · UD-IQ4_XS · 64K, no mmap, `-fitt 2048`, 22.6 GiB free; **no SSD reads** | 68 | 108 | 108 | 126 | 109 | 2,168 (23K); 2,216 (33K); 2,222 (61K) | 1.8 GB |
| 2026-12-21 | Betelgeuse c4a4d2f · UD-IQ4_XS · 64K, n-gram table in RAM (`--lazy-mode off`), 22.6 GiB free; paged 287 MiB | 90 | 132 | 160 | 252 | 166 | 5,957 (23K); 5,613 (33K); 6,112 (61K) | 1.7 GB |
| 2026-12-21 | FLYX v0.4.1 · UD-IQ4_XS · 64K, fp8 KV, table in RAM, 21.0 GiB free; paged 1,705 MiB, failed with reasoning on | 90 | 100 | 120 | 167 | 113 | 3,681 (23K) | 1.7 GB |
| 2026-12-21 | Basalt v0.10.0 · **STQ 4.0** · long, 8K chunks, 22.1–22.4 GiB free (`@v0.10.0-1..2`, 2 starts, the faster shown) | 235 | 409 | 534 | 752 | 439 | 7,984 (33K); 8,200 (135K) | 1.8 GB |
| 2026-12-21 | Basalt v0.10.0 · **Inkling 2 Mini** NVFP4-MX8 · 256K, 19.9 GiB free; **no SSD reads** | 166 | 233 | 266 | 252 | 239 | 8,041 (26K); 6,617 (106K) | 1.1 GB |
| 2026-12-21 | Basalt main f4f4a07 · **Muse Glimmer 1.5 STQ 2.5** (dense, DFlash 2, int8 KV) · 135,168-token context, 19.1 GiB free; **no SSD reads** | 124 | 275 | 353 | **428** | 293 | 2,562 (26K); 2,097 (107K) | 1.1 GB |
| 2026-12-21 | Basalt main f4f4a07 · **Muse Glimmer 1.5 30B STQ 3.0** (dense, `--spec 0`, int8 KV) · 160K, **7 GiB of RAM held**; no SSD reads | 70 | 70 | 70 | 69 | 69 | – (see 16:04) | 0.9 GB |
| 2026-12-22 | Basalt v0.10.0 · STQ 2.5 v3 · `make strict` live (table in RAM, 4K chunks, vision off) · 256K, 19.8 GiB free; **no SSD reads** | 288 | 611 | 664 | 949 | 626 | 5,694 (33K); 6,366 (135K) | ~1.9 GB |
| 2026-12-22 | Basalt v0.10.0 · STQ 2.5 v3 · `make strict` with 16K chunks · 256K, 23.4 GiB free; **no SSD reads** | 296 | 627 | 684 | **977** | 646 | 10,520 (33K); 11,715 (135K) | – |
| 2026-12-22 | **Basalt v0.10.0 · STQ 2.5 v3 · `make daily`** (table in RAM, 4K chunks, vision off) · 256K, 21.2 GiB free, mean of 3 starts; **no SSD reads** | 288 | 596 | 658 | 941 | 630 | 5,711 (23K); 6,051 (33K); 6,507 (135K) | 0.8 GB |
| 2026-12-22 | Basalt main 807657b · the same setup, mean of 3 starts; **no SSD reads** | 293 | 623 | 655 | 953 | 644 | 5,705 (23K); 6,065 (33K); 6,513 (135K) | 0.8 GB |
| 2026-12-22 | Basalt v0.10.0 · STQ 2.5 v3 · the same setup with a **1M window**, 21.4 GiB free, one start per chunk size; **no SSD reads** up to ~414K tokens | – | 594 | – | – | – | 6,530 (135K); 6,303 (272K); 6,062 (414K) | 0.8 GB |
| 2026-12-22 | RustingStrata v1.8.5 · UD-IQ4_XS · 64K, 24.3 GiB free; page file unchanged, but drive C: read 521 KiB per generated token (mapped GGUF re-read, B-325) | 126 | 144 | 166 | 174 | 145 | 3,001 (23K); 2,937 (33K); 3,021 (61K) | 0.7 GB |
| 2026-12-23 | **Basalt v0.11.0 · STQ 2.5 v3 · `daily`'s setup** · 256K, 20.2 GiB free, mean of 3 starts; **no SSD reads** | **307** | **650** | **701** | **988** | **666** | 6,148 (33K); 6,618 (135K) | 1.5 GB |
| 2026-12-23 | Basalt v0.11.0 · STQ 2.5 v3 · preset `long`, 360K, 20.0 GiB free, mean of 2 starts; **no SSD reads** | 308 | 652 | 703 | 989 | 666 | 6,705 (135K); 6,348 (346K) | 1.3 GB |
| 2026-12-23 | Basalt v0.10.0 · the same, alternating, mean of 3 starts; **no SSD reads** | 297 | 630 | 684 | 982 | 647 | 6,123 (33K); 6,671 (135K) | 1.5 GB |
| 2026-12-23 | Basalt v0.11.0 · Inkling 2 Mini NVFP4-MX8 · 256K, 20.1 GiB free; **no SSD reads** | 192 | 251 | 283 | 310 | 270 | 7,858 (26K); 6,568 (106K) | 1.5 GB |
| 2026-12-23 | Basalt v0.11.0 · Muse Glimmer 1.5 STQ 2.5 · 135,168-token context, 19.8 GiB free; **no SSD reads** | 133 | 251 | 344 | 454 | 310 | 2,604 (26K); 2,127 (107K) | 1.3 GB |
| 2026-12-23 | llama.cpp b13649 · Inkling 2 Mini UD-IQ4_XS · 64K, **8.0 GiB of the card** (a 10 GB card imitated), 20.5 GiB free; **no SSD reads** | 48 | 56 | 62 | 72 | 67 | 2,390 (26K); 2,252 (48K) | 1.1 GB |
| 2026-12-25 | **Basalt v0.11.0 · Muse Glimmer 1.5 STQ 2.5 · `muse`** · 135,168-token context, 18.5 GiB free, 2 runs; **no SSD reads** | 127 | 275 | 349 | 509 | 289 | 2,577 (26K); 2,161 (98K) | 0.6 GB |
| 2026-12-25 | llama.cpp b13709 · MiniCPM5 15B Q4_K_M, DSpark · `minicpm` · 128K, 19.9 GiB free, 2 runs; **no SSD reads** | 201 | 418 | 439 | 678 | 421 | 6,985 (26K); 3,695 (97K) | 0.6 GB |
| 2026-12-25 | PrismML llama.cpp · Ternary Bonsai 2.5 27B PTQ1, MTP · `bonsai` · 128K, 19.7 GiB free, 2 runs; **no SSD reads** | 153 | 221 | 255 | 276 | 238 | 2,372 (33K); 1,604 (124K) | 0.7 GB |
| 2026-12-25 | llama.cpp b13709 · Inkling 2 Mini UD-IQ3_XXS on the card, DSpark · `inkling` · 64K, 19.2 GiB free, 2 runs; **no SSD reads** | 113 | 149 | 172 | 205 | 177 | 3,201 (26K); 2,778 (48K) | 0.6 GB |
| 2026-12-25 | llama.cpp b13709 · Ornith 1.5 9B Q6_K · `ornith` · 128K, 19.9 GiB free, 2 runs; **no SSD reads** | 113 | 113 | 115 | 115 | 115 | 5,947 (33K); 4,520 (124K) | 0.6 GB |
| 2026-12-25 | llama.cpp b13709 · Nanbeige4.3 3B Q6_K · 64K, 19.8 GiB free, 2 runs; **no SSD reads** | 122 | 121 | 120 | 115 | 118 | 3,051 (33K); 2,037 (61K) | 0.6 GB |
| 2026-12-29 | Fermion 0.3.46 · Neutrino-2, its drafter · 64K, 12.5 GiB free, 1 run, beside a compile; **no SSD reads**; its programs are broken (B-460) | 177 | 292 | 301 | 412 | 240 | 6,418 (26K) | 2.9 GB |
| 2026-12-31 | **Basalt v0.12.0 · Muse Glimmer 1.5 STQ 2.5** · 135,168-token context, 23.0 GiB free, 2 runs; **no SSD reads** | 203 | 334 | 421 | 639 | 328 | 4,151 (26K); 3,295 (98K) | 1.1 GB |
| 2026-12-31 | **Basalt v0.12.0 · STQ 2.5 v3 · `daily`'s setup** · 256K, 2K chunks, 23.0 GiB free, 1 run; **no SSD reads** | **322** | **688** | **745** | **1,100** | **808** | 4,353 (33K); 4,479 (124K) | 1.1 GB |
| 2026-12-31 | Basalt v0.11.0 · the same, right after it, 23.0 GiB free, 1 run; **no SSD reads** | 303 | 623 | 673 | 965 | 717 | 4,209 (33K); 4,341 (124K) | 1.1 GB |
| reference | Basalt · NVFP4, community run, Linux RTX 5080, 47 GB RAM | 387 | – | 907 | – | – | 20,664 (16K) | – |

The Linux reference had 47 GB of RAM and no WDDM; how much of the gap each explains hasn't been tested here, and the
155-row community table doesn't separate them either ([2026-12-14 06:55](#2026-12-14-0655-where-this-pc-sits-among-rtx-5080s-in-basalts-community-table)).

Accuracy ([`scripts/evals.py`](../scripts/evals.py)), Basalt · NVFP4 pack, 2026-12-14: right answers. Reasoning off is
greedy; reasoning on samples, so its GSM8K and HumanEval runs were done twice where two numbers are shown. Within a
reasoning mode the modes don't differ beyond run-to-run noise.

| Mode | Reasoning | GSM8K | HumanEval | MATH-500 | AIME 2025 |
|---|---|---:|---:|---:|---:|
| long | off | 1,268 / 1,319 (96.1%) | 152 / 164 (92.7%) | 467 / 500 (93.4%) | 12 / 30 |
| fast | off | 1,273 / 1,319 (96.5%) | 153 / 164 (93.3%) | 464 / 500 (92.8%) | 14 / 30 |
| mtp | off | 1,269 / 1,319 (96.2%) | 153 / 164 (93.3%) | 469 / 500 (93.8%) | 14 / 30 |
| long | on | 248, 242 / first 250 | 159, 157 / 164 | **495 / 500 (99.0%)** | **29 / 30** |
| fast | on | 243, 245 / first 250 | 155, 160 / 164 | **495 / 500 (99.0%)** | 27 / 30 |
| mtp | on | 243 / first 250 | 157 / 164 | **495 / 500 (99.0%)** | 28 / 30 |

MATH-500 as regraded at 08:05. Speed with reasoning on: `mtp` writes the hard sets 3–13% slower than `long` / `fast`
([08:05](#2026-12-14-0805-math-500-and-aime-with-reasoning-on-every-mode-same-answers-mtp-writes-slower)).

## 2026-12-31 (12:56): Qwen4 answers as many problems right on Basalt v0.12.0; `daily` moves to it, recall missed its mark, so `long` stays

**In short.** Qwen4 gets 626 of 694 maths and coding problems right on Basalt v0.12.0, as many as on v0.11.0. `daily` runs on v0.12.0 now. Exact recall from ~135K tokens came to 94.2% over six runs, under the mark of 96 to 97% set before the run. At 346K tokens v0.12.0 is no faster than v0.11.0. So `long`
stays on v0.11.0, and that version stays installed.

**How to read the numbers.** Right answers: higher is better; the sign test looks only at problems the two versions answered differently, and p under 0.05 would mean more than chance. Recall: of 60 records copied out of a long prompt, the share that is exact. Read tok/s = prompt tokens ÷ seconds to the
first output token; write tok/s = (output tokens − 1) ÷ seconds from the first to the last.

**Inputs.** [queue.py](benchmarks/2026-12-29-candidates/queue.py), group `switch`, 12:33 to 12:55, nobody at the PC, other programs 9 to 10% of the CPU, 22.3 to 22.8 GiB of RAM and 14.1 to 14.3 of the card free at the starts. STQ 2.5 v3, reasoning off, temperature 0. The problems and the ~135K prompts: `daily`'s
flags for little RAM (2K chunks, 1,024 MiB reserve, 262,144-token window). The 346K prompts: `long`'s flags (4K chunks, 368,640-token window). The marks were written beside the jobs before they ran. v0.11.0's figures are the stored runs of 2026-12-23. Nothing was read from the SSD. The comparison:
[compare_switch.py](benchmarks/2026-12-29-candidates/compare_switch.py), [its output](benchmarks/2026-12-29-candidates/compare-switch.txt).

**Accuracy.** Mark: no worse than v0.11.0 beyond chance, for each set and for all. **Passed.**

| Set | v0.11.0 right | v0.12.0 right | Right only on v0.12.0 / only on v0.11.0 | Sign test p | Same text | v0.12.0 write tok/s, median (v0.11.0) |
|---|---:|---:|---:|---:|---:|---:|
| HumanEval | 148 of 164 | 148 | 0 / 0 | 1.00 | 164 | 1,041 (952) |
| MATH-500 | 462 of 500 | 464 | 2 / 0 | 0.50 | 481 | 744 (701) |
| AIME 2025 | 16 of 30 | 14 | 0 / 2 | 0.50 | 21 | 699 (674) |
| **All** | **626 of 694** | **626** | 2 / 2 | 1.00 | 666 | |

On the version that got them wrong, all four problems that changed sides break off without a boxed answer. Those are not grading errors.

**Recall and reading of long prompts.**

| Prompt | Version | Runs | Recall, mean | Each run | Read tok/s | Seconds to the first token | Write tok/s |
|---|---|---:|---:|---|---:|---:|---:|
| ~135K tokens, 2K chunks | v0.12.0 | 6 | **94.2%** | 67, 100, 100, 100, 100, 98 | 4,587 | 29.5 | 827 |
| ~135K, 4K chunks | v0.11.0 | 10 | 96.8% | 100, 98, 73, 100, 100, 100, 100, 100, 97, 100 | 6,941 | 19.5 | 797 |
| ~346K, 4K chunks | v0.12.0 | 4 | **70.0%** | 100, 30, 85, 65 | 6,578 | 52.5 | 658 |
| ~346K, 4K chunks | v0.11.0 | 5 | 75.7% | 97, 83, 67, 67, 65 | 6,504 | 53.1 | 677 |

- **~135K tokens: the mark was missed.** It asked for 96 to 97% on average with 1 run in 10 losing the middle block. One of the six runs lost it and wrote invented numbers. The mark was badly set for six runs: a single lost block leaves 94.4% at most. It was not changed afterwards.
- One lost block in six runs is no sign of a loss against one in ten before. Ten more runs on each version could only show a very large difference, so there are none (decided with the coordinating session, 2026-12-31).
- The ~135K test ran with `daily`'s flags, so the open question is `daily`'s too. Check details that matter in very long prompts, on any version.
- ~346K tokens: off the SSD, read in 52.5 s (mark: about 54), written at 658 tok/s (mark: about 679, 3% under). One run kept only 30%, the lowest seen at this length; four runs against five say nothing certain.
- The reading speeds at ~135K don't compare: 2K chunks read slower than 4K by design.

**The normal commands, live.** `gmake muse` (12:32) and `gmake daily` (12:57) on v0.12.0: one short request each, right answers, 314 and 711 write tok/s, stopped again ([log](benchmarks/2026-12-29-candidates/live-starts-v012.log)).

## 2026-12-31 (10:53): Basalt v0.12.0 writes 14 to 22% faster with Muse and 12% faster with Qwen4, at the same memory

**In short.** Against v0.11.0, the version in use, Basalt v0.12.0 is faster in every average and takes no more memory. Muse gains most: +17 to +22% writing without thinking, +14% with, and it reads long prompts 1.5 to 1.6 times as fast. Qwen4 (`daily`) writes 12% faster
and reads 3% faster. Every program came out whole and all 12 web pages can start. The fork Nest-LLM is as fast with Muse and takes 0.8 GiB less of the card, not enough for an engine everyone has to build. The version in use is not changed: the user decides.

**How to read the numbers.** Write tok/s = (output tokens − 1) ÷ seconds from the first to the last, thinking included; total tok/s = output ÷ the whole request; read tok/s = prompt tokens ÷ seconds to the first output token. Higher is better. Card and RAM: the
most the server itself held. "Can start" = the page's script has no syntax error ([pagecheck.py](../scripts/pagecheck.py)); nobody played them.

**Inputs.** [queue.py](benchmarks/2026-12-29-candidates/queue.py), 10:17 to 10:53, nobody at the PC, other programs 6 to 8% of the CPU, 23.0 GiB of RAM and 14.5 of the card free at every start, the fast cores asked for. Ten tasks (prompts of 48 to ~30,000 tokens, answers of 768 to 23,986).
Without thinking = temperature 0 (Muse: its lowest level). **Muse**: STQ 2.5, int8 KV, 135,168-token window, twice per task; the v0.11.0 figures are the stored runs of 2026-12-25 and 2026-12-26 with the same settings. **Qwen4**: STQ 2.5 v3, `daily`'s flags (table in RAM, vision off, 2K chunks),
262,144-token window, once per task, one start per version, one after the other. Nothing was read from the SSD.

**Reading.**

| Model | Prompt | v0.11.0 read tok/s (seconds to the first token) | v0.12.0 | Change |
|---|---:|---:|---:|---:|
| Muse | 26,000 tokens | 2,577 (10.1 s) | **4,151** (6.3 s) | +61% |
| Muse | 97,500 | 2,161 (45.1 s) | **3,295** (29.6 s) | +52% |
| Qwen4 | 33,000 | 4,209 (7.8 s) | 4,353 (7.6 s) | +3% |
| Qwen4 | 123,700 | 4,341 (28.5 s) | 4,479 (27.6 s) | +3% |

**Writing, average of ten tasks, write / total tok/s.**

| Model | Thinking | v0.11.0 | v0.12.0 | Change in writing | Whole programs on v0.12.0 | Pages that can start |
|---|---|---:|---:|---:|---:|---:|
| Muse | lowest | 344 / 307 | **418 / 376** | +22% | 12 of 12 | 4 of 4 |
| Muse | at most 8,192 tokens | 266 / 260 | **304 / 298** | +14% | 12 of 12 | 4 of 4 |
| Qwen4 | off | 695 / 568 | **781 / 631** | +12% | 6 of 6 | 2 of 2 |
| Qwen4 | on, free | 536 / 478 | **627 / 540** | +17% (one sampled answer per task: rough) | 6 of 6 | 2 of 2 |

Over the six usual tasks, the figure used in the other tables: Muse 381 / 320 (310 / 257) and 310 / 301 (268 / 259), Qwen4 752 / 538 (667 / 487) and 619 / 487 (489 / 402).

**The short checks before it**, minutes apart, Muse with a 40,960-token window, six tasks once:

| Engine | Write / total tok/s | Read tok/s (26K) | Card / RAM GiB |
|---|---:|---:|---:|
| Basalt v0.11.0 | 317 / 257 | 2,586 | 12.3 / 3.2 |
| Basalt v0.12.0 | **371 / 309** (+17%) | 4,111 | 12.4 / 3.2 |
| Nest-LLM 62af63b, with its smaller drafter (`nvfp25_mix`) | **371 / 310** | **4,248** | **11.6** / 3.4 |

**Memory.** Muse with its full window 12.9 GiB of the card and 3.7 of RAM (13.1 and 4.4 on v0.11.0), with a thinking limit 12.5 and 3.4. Qwen4 13.6 and 17.6 (13.6 and 17.8).

**What limits the comparison.** Muse's +22% compares with another day; +17% is the same-day figure. v0.11.0 itself wrote Qwen4 8% faster today (695) than on 2026-12-26 (639 and 644), with 23 instead of 20 GiB of RAM free, so Qwen4's numbers compare within a day only. That also answers what was open
about Windows build 26300: Qwen4 is not slower on it.

**Accuracy.** Measured two hours later: [12:56](#2026-12-31-1256-qwen4-answers-as-many-problems-right-on-basalt-v0120-daily-moves-to-it-recall-missed-its-mark-so-long-stays). At this point not measured on v0.12.0. Qwen4's answers without thinking are not the same text as on v0.11.0 (main cd8df28's were, on these prompts), so the 694 problems have to run before it becomes `daily`'s version. Also not run: recall at ~135K tokens and the 360K window of `long`.

## 2026-12-29 (18:11): Neutrino-2 writes 277 tok/s in 8.7 GiB of the card, but its programs don't start

**In short.** Neutrino-2 is Inkling 2 Mini squeezed into 4.8 GB. It writes 56% faster than Inkling's own preset and takes about 2 GiB less of the card. Without thinking its 3D game fell into a loop in the first lines. With thinking all four programs came out
complete, but neither of its two web pages can start: both have a JavaScript error. All 16 pages of the preset `inkling` start. Dropped. The same check on every page stored here found one more model with that fault: MiniCPM5, 8 of its 21 complete pages.

**How to read the numbers.** Write tok/s = (output tokens − 1) ÷ seconds from the first to the last, thinking included; total tok/s = output ÷ the whole request; read tok/s = prompt tokens ÷ seconds to the first output token. Higher is better. Card and RAM: the
most the server itself held. "Whole" = the page is complete. "Can start" = its script has no syntax error (`node --check`, [pagecheck.py](../scripts/pagecheck.py)); nobody played them.

**Inputs.** [queue.py](benchmarks/2026-12-29-candidates/queue.py), Fermion runtime 0.3.46, context window 65,536 tokens, drafter on, nobody at the PC, a compile with 6 threads beside it (other programs 38 to 46% of the CPU), 12.5 to 17.5 GiB of RAM and 11.6 to 12.8 of the
card free at the start. One answer a task. Without thinking: the six usual tasks at temperature 0, 343 to 1,023 output tokens. With thinking (`high`, at most 8,192 tokens): four programs, 10,828 to 19,031 output tokens. The first try at 18:01 doesn't count: a test run of
the game took the RAM and the card beside it, and the guard stopped the server. Nothing was read from the SSD.

**Reading.** 25,898 tokens at **6,418 read tok/s** (4.0 s to the first token), twice as fast as `inkling` (25,875 at 3,100, 8.3 s); the agent task's 30,224 at 4,795 (6.3 s). The runtime's log calls 8,192 tokens of each long prompt cached: it reads those first, within the same request.

**Writing and memory.**

| Setup | Thinking | Card / RAM GiB | Six tasks, write / total tok/s | Four programs, write tok/s | Seconds a program | Whole programs |
|---|---|---:|---:|---:|---:|---:|
| Neutrino-2 | off | 8.7 / 5.9 | **277 / 214** | – | 1.5 to 10.5 | 1 of 2 (the game: a loop, ended after 343 tokens) |
| Neutrino-2 | at most 8,192, used up each time | 6.4 / 4.7 | – | 196 | 57 to 97 | 4 of 4 |
| `inkling`, Ora 2.6bpw (2026-12-26) | lowest | 10.9 / 1.9 | 178 / 157 | – | 40 | 10 of 12 |

After loading it holds 6.1 GiB of the card; a 30K-token prompt takes that to 8.7.

**Can the pages start?** Every Tetris and Kanban page stored since 2026-12-25, 240 of them ([page-check.txt](benchmarks/2026-12-29-candidates/page-check.txt)):

| Model | Pages | Whole | Can start |
|---|---:|---:|---:|
| Muse Glimmer 1.5, all files | 86 | 84 | **84** |
| Qwen4 (`daily`) | 40 | 40 | 39 |
| Inkling 2 Mini, all files | 44 | 36 | **36** |
| Ternary Bonsai 2.5 27B | 20 | 12 | **12** |
| Ornith 1.5 9B | 12 | 9 | **9** |
| Nanbeige 4.3 3B | 8 | 3 | 3 |
| **MiniCPM5 15B** | 28 | 21 | **13** |
| **Neutrino-2** | 2 | 2 | **0** |

**Not run.** Muse on Nest-LLM needs 13.0 GiB of the card and on Basalt v0.12.0 13.9; 12.3 were free.

## 2026-12-29 (03:40): a better Muse file on L0xRE at 260 tok/s that keeps a thinking limit, and no harm from the slow cores of the new Windows build

**In short.** L0xRE v0.3.1 with the second version of its Muse file writes 11% faster than its predecessor at the lowest reasoning, reads long prompts 19 to 23% faster, and keeps a limit on thinking, with which it finished 12 of 12 programs. llama.cpp b13792 is
as fast as b13721 or a little faster. Windows build 26300 puts background programs on the slow cores, but models on llama.cpp write as fast as before the update. Qwen4 and Basalt v0.12.0 did not fit in the free RAM. No run read the SSD.

**How to read the numbers.** Write tok/s = (output tokens − 1) ÷ seconds from the first to the last, thinking included; total tok/s = output ÷ the whole request; read tok/s = prompt tokens ÷ seconds to the first output token. Higher is better. Card and RAM: the
most the server itself held. "Whole" = the code parses or the page is complete, of 12 answers; nobody ran the programs. CPU: the server's share of all 24 cores.

**Inputs.** [queue.py](benchmarks/2026-12-26-all-models/queue.py), 01:49 to 03:40, nobody at the PC (other programs 7 to 10% of the CPU), 15.8 to 17.1 GiB of RAM and 13.0 of the card free at each start. Muse: the same ten prompts as on 2026-12-26, two answers each;
the others: the code, game and agent prompts, one answer a start. Reasoning off or lowest: temperature 0; on: temperature 1.0, top-p 0.95, top-k 20. Context window 65,536 tokens, Ornith 131,072. Windows build 26300, driver 617.24.

**Reading.**

| Setup | Prompt tokens | Read tok/s | Seconds to the first token |
|---|---:|---:|---:|
| **Muse V2 Low QSA on L0xRE v0.3.1** | 48,354 | **3,078** | 15.7 |
| the same | 26,012 | **3,115** | 8.4 |
| V1 on v0.2.3 (2026-12-27) | 48,352 / 26,012 | 2,581 / 2,533 | 18.8 / 10.3 |
| Muse IQ2_S on llama.cpp b13792 | 26,013 | 2,420 to 2,430 | 10.7 |

**Writing and memory.**

| Setup | Reasoning | Card / RAM GiB | Six tasks, write / total tok/s | Four programs, write tok/s | Seconds a code answer (longest) | Whole (of 12) |
|---|---|---:|---:|---:|---:|---:|
| **Muse V2 Low QSA on L0xRE v0.3.1** | lowest | 11.3 / 3.1 | **260 / 232** | **302** | 14 (20) | **12** |
| the same | at most 8,192 | 11.3 / 3.1 | **213 / 208** | **207** | 69 (99) | **12** |
| V1 on v0.2.3 (2026-12-27) | lowest | 11.2 / 3.1 | 235 / 202 | 288 | 14 (25) | 12 |
| the same | on; the limit ignored | 11.1 / 3.1 | 186 / 182 | 176 | 104 (173) | 9 |
| Muse IQ2_S on llama.cpp (2026-12-26) | lowest | 12.2 / 4.0 | 201 / 177 | 247 | 16 (23) | 11 |
| the same, b13792 | **off** (a limit of 0) | 12.2 / 4.0 | 236 / 189 | 300 | 14 (17) | **12** |

**The slow cores.** Write tok/s on the code / game prompt, two starts each in turn, with the fast cores asked for and as Windows chooses:

| Setup | Asked | Windows' choice | 2026-12-26, build 26200 |
|---|---:|---:|---:|
| Ornith, whole on the card | 116.0, 116.3 / 116.1, 116.2 | 114.5, 114.8 / 116.5, 116.6 | 116.0 / 116.6 |
| MiniCPM5, whole on the card | 412, 415 / 362, 365 | 403, 398 / 370, 371 | 393 / 356 (128K window) |
| Muse IQ2_S, 6 of 52 layers on 15 CPU threads | 46.7, 46.4 / 52.2, 51.9 | 46.5, 46.5 / 52.1, 51.8 | – |
| the same on 24 threads | 54.3 / 60.7 | 54.4 / 60.6 | 45.7 / 57.2 (beside builds) |

llama.cpp and Basalt ask Windows for the fast cores themselves (BIBLE B-442). With two threads instead of 15 the split Muse wrote 12 to 14 tok/s: `serve.py` no longer sets two when layers are in RAM (B-443).

**CPU while reading a 22K-token prompt:** MiniCPM5 5.7 to 6.1% (77.0 with the default threads), Bonsai 4.7% (46.2), at the same speeds; writing 4.1 to 4.5%.

**Not run**, for lack of RAM (18.1 to 19.5 GiB needed): Qwen4 with and without the fast cores, Basalt v0.12.0 on `daily`, Mistral 5 Nano. For lack of video memory: Muse on Basalt v0.12.0 (14.3 GiB).

## 2026-12-27 (08:44): Muse on L0xRE writes 235 tok/s in 11.2 GiB of the card, Inkling finishes every program without thinking, and Basalt main is as accurate as v0.11.0

**In short.** L0xRE's own file of Muse takes 1 GiB less of the card than IQ2_S with its drafter, writes 17% faster at the lowest reasoning and finished 12 of 12 programs; 28 long answers held no loop. It ignores a limit on thinking. Inkling Ora without
thinking finishes 12 of 12 programs instead of 10. Basalt main cd8df28 answers 627 of 694 problems, v0.11.0 626. With 12.1 GiB of the card free, Qwen4 can't read a 135K-token prompt without the SSD, so main's recall is still open. No run that counts read the SSD.

**How to read the numbers.** As in the next section: write tok/s = (output tokens − 1) ÷ seconds from the first to the last; total tok/s = output ÷ the whole request; read tok/s = prompt tokens ÷ seconds to the first output token. Higher is better. Card and RAM:
the most the server itself held. "Whole" = the code parses or the page is complete, of 12 answers; nobody ran the programs.

**Inputs.** [queue.py](benchmarks/2026-12-26-all-models/queue.py), 07:17 to 08:44, alone on the PC (other programs 4 to 9% of the CPU), 19.0 to 19.8 GiB of RAM and 12.1 of the card free at each start. The same ten prompts, two runs each. Reasoning off or lowest: temperature 0; on: temperature 1.0,
top-p 0.95, top-k 20. L0xRE v0.2.3 with its profile `glimmer-low`, llama.cpp b13721, Basalt main cd8df28 with `daily`'s flags. Context window 65,536 tokens, Basalt 262,144.

**Reading.**

| Setup | Prompt tokens | Read tok/s | Seconds to the first token |
|---|---:|---:|---:|
| Muse Low QSA on L0xRE | 48,352 | 2,581 | 18.8 |
| the same | 26,012 | 2,533 | 10.3 |
| Muse IQ2_S on llama.cpp (2026-12-26) | 48,354 / 26,013 | 2,337 / 2,430 | 20.7 / 10.7 |
| Inkling Ora | 25,878 | 2,620 | 9.9 |

L0xRE's first long prompt after a start is slower: 22,058 tokens took 16.0 s in its very first start (NVIDIA's compiler builds code for the card then), 12.7 and 9.7 s in the next two, 8.7 s once warm.

**Writing and memory.**

| Setup | Reasoning | Card / RAM GiB | Six tasks, write / total tok/s | Four programs, write tok/s | Seconds a code answer (longest) | Whole (of 12) |
|---|---|---:|---:|---:|---:|---:|
| **Muse Low QSA on L0xRE** | lowest | **11.2 / 3.1** | **235 / 202** | **288** | **14 (25)** | **12** |
| the same | on; asked for at most 8,192, used up to 25,819 | 11.2 / 3.1 | 186 / 182 | 176 | 104 (173) | 9 |
| Muse IQ2_S on llama.cpp (2026-12-26) | lowest | 12.2 / 4.0 | 201 / 177 | 247 | 16 (23) | 11 |
| the same (beside builds) | at most 8,192 | 12.2 / 4.0 | 144 / 141 | 137 | 98 (138) | **12** |
| **Inkling Ora 2.6bpw** | off (a limit of 0) | 10.9 / 1.9 | 178 / 157 | 201 | 28 (38) | **12** |
| the same (2026-12-26) | lowest | 10.9 / 1.9 | 178 / 166 | 211 | 40 (73) | 10 |

**Accuracy: Basalt main cd8df28 against v0.11.0** (Qwen4 STQ 2.5, reasoning off, temperature 0).

| | HumanEval | MATH-500 | AIME 2025 | All |
|---|---:|---:|---:|---:|
| main cd8df28 | **153** / 164 | 462 / 500 | 12 / 30 | **627** / 694 |
| v0.11.0 (2026-12-23) | 148 / 164 | 462 / 500 | **16** / 30 | 626 / 694 |
| right only on main / only on v0.11.0 | 5 / 0 | 15 / 15 | 2 / 6 | 22 / 21 |

The differences are within chance (sign test p = 0.06, 1.00 and 0.29). Main had 10.3 GiB of the experts on the card, v0.11.0 11.8, so more was computed on the CPU, which is most likely why the texts differ.

**CPU while reading a long prompt**, of all 24 cores, with two threads instead of the default: Nanbeige 6.4% (84.5), Muse IQ2_S without its drafter 5.6% (83.5), Muse on L0xRE 5.0% (19 to 21 with its profile's 12). Writing stays at 4.1 to 4.3%.

**Not run**, for lack of video memory: main's recall and 360K window (13.7 GiB), Mistral 5 Nano (13.7), Muse IQ2_S without thinking (12.8), the CPU figures of MiniCPM5 (13.0) and Bonsai (14.5).

## 2026-12-26 (20:00): Muse in 9.8 to 12.7 GiB of the card, a smaller Inkling, Basalt main 7.5% faster on Qwen4, and what each model takes of the CPU

**In short.** Muse as a GGUF writes 201 tok/s in 12.2 GiB of the card with its drafter and 75 in 9.8 without, so it fits beside the user's programs (the STQ pack needs 13.9 GiB free). Inkling Ora 2.6bpw takes 10.9 GiB instead of 13.9
at the same speed. Basalt main cd8df28 writes Qwen4 7.5% faster than v0.11.0 with the same programs byte for byte. A model that sits on the card uses one CPU core while it writes; llama.cpp used 74 to 83% of the CPU while it read,
and 5 to 8% since it gets two threads for that. Mistral 5 Nano did not finish yet. No run read the SSD.

**How to read the numbers.** Write tok/s = (output tokens − 1) ÷ seconds from the first to the last, thinking included; total tok/s = output ÷ the whole request; read tok/s = prompt tokens ÷ seconds to the first output token. Higher is
better. Card and RAM: the most the server itself held. "Whole" = the code parses or the page is complete, of 12 answers; nobody ran the programs. CPU: the server's share of all 24 cores while it writes or reads one answer.

**Inputs.** [queue.py](benchmarks/2026-12-26-all-models/queue.py), 11:38 to 20:00. The ten prompts of 2026-12-25 (36 to 1,277 tokens; the agent task 22,000 to 30,000), two runs each unless it says one. Reasoning off or lowest: temperature 0; on: temperature 1.0,
top-p 0.95, top-k 20. Engines: llama.cpp b13721, Basalt v0.11.0 and main cd8df28, PrismML's llama.cpp for Bonsai. "Beside builds" = other sessions used 22 to 58% of the CPU; everything else ran with others at 7 to 17%.
14.4 to 14.8 GiB of the card and 14 to 20 GiB of RAM were free at the start.

**Reading.**

| Setup | Prompt tokens | Read tok/s | Seconds to the first token |
|---|---:|---:|---:|
| Qwen4 STQ 2.5, Basalt main, 256K window | 123,697 | **4,461** | 27.7 |
| the same on v0.11.0 | 123,697 | 4,291 | 28.8 |
| Muse STQ 2.5, Basalt main, 132K window (beside builds) | 97,534 | 3,073 | 31.7 |
| Muse IQ2_S, 128K window | 97,532 | 2,120 | 46.0 |
| Muse IQ3_XXS, 128K window | 97,532 | 2,091 | 46.6 |
| Muse IQ2_S without its drafter, 64K window | 48,354 | 2,384 | 20.3 |
| Inkling Ora 2.6bpw, 64K window | 48,214 | 2,816 | 17.1 |
| Inkling Q2_K_XL, 64K window | 48,214 | 2,767 | 17.4 |

**Writing and memory.**

| Setup | Reasoning | Card / RAM GiB | Six tasks, write / total tok/s | Four programs, write tok/s | Seconds a code answer (longest) | Whole (of 12) |
|---|---|---:|---:|---:|---:|---:|
| **Muse IQ2_S, 64K window** | lowest | 12.2 / 4.0 | **201 / 177** | 247 | 16 (23) | 11 |
| Muse IQ2_S, 64K window (beside builds) | at most 8,192 | 12.2 / 4.0 | 144 / 141 | 137 | 98 (138) | **12** |
| Muse IQ2_S, 128K window | lowest | 12.7 / 4.1 | 197 / 174 | 242 | 17 (23) | 11 |
| **Muse IQ2_S without its drafter, 64K window** | lowest | **9.8 / 3.5** | 75 / 71 | 74 | 48 (93) | **12** |
| the same (beside builds) | at most 2,048 | 9.8 / 3.5 | 71 / 69 | 70 | 92 (182) | **12** |
| Muse IQ3_XXS, 128K window | lowest | 13.4 / 4.1 | 194 / 174 | 239 | 19 (23) | **12** |
| Muse STQ 2.5, Basalt main (beside builds) | lowest | 13.6 / 3.7 | **333 / 285** | 446 | 11 (15) | **12** |
| the same (beside builds) | at most 8,192 | 13.6 / 3.7 | 301 / 293 | 294 | 52 (64) | **12** |
| **Inkling Ora 2.6bpw, 64K window** | lowest | **10.9 / 1.9** | 178 / 166 | 211 | 40 (73) | 10 |
| the same (beside builds) | at most 8,192 | 10.9 / 1.9 | 170 / 164 | 184 | 79 (113) | **12** |
| Inkling Q2_K_XL, 64K window | lowest | 11.6 / 2.6 | 177 / 165 | 213 | 47 (72) | 8 |

- **The window is cheap on Muse:** 128K takes 0.5 GiB more than 64K with the drafter and 0.6 without.
- **What shrinks it** (one run, three tasks): the drafter's cache at 8 bits nothing, `-ub 256` 0.3 GiB, a 32K window 0.2 more, no drafter 2.4 GiB for 60% of the speed. Six of 52 layers in RAM: 10.9 GiB at 54 tok/s, worse on both.
- **Builds next door** took 2 to 11% off Ornith's writing, 2% off Inkling's and ~10% off Muse IQ2_S's with its drafter (180 against 201).

**Basalt main cd8df28 against v0.11.0 on `daily`** (Qwen4 STQ 2.5, two alternating starts each, 19.1 to 20.0 GiB of RAM available):

| | Main | v0.11.0 | Difference |
|---|---:|---:|---:|
| Six tasks, reasoning off, write / total tok/s | **669 / 533** | 621 / 501 | +7.5% over the ten prompts (each +4 to +9%) |
| Six tasks, reasoning on, write / total tok/s | **477 / 419** | 457 / 412 | +4.6% over the ten prompts (sampled) |
| Programs whole, off / on, of 24 | 24 / 22 | 24 / 23 | |
| Card / RAM GiB | 13.7 / 17.2 | 13.7 / 17.0 | |

The five programs (game, Tetris, kanban, API, bug fix) with reasoning off are the same byte for byte in all eight answers. The accuracy sets, recall and the 360K window have not run on main yet, so v0.11.0 is still the default.

**CPU** (three tasks, one run; others at 7 to 13%):

| Model | While it writes | While it reads a 22K to 30K-token prompt |
|---|---:|---:|
| Qwen4 and Muse on Basalt main | 4% | 5% and 2% |
| Muse IQ2_S, Inkling Ora, Ornith on llama.cpp | 4% | 74 to 83%; **5 to 8% with `-tb 2`**, at the same read tok/s |
| MiniCPM5, Nanbeige | 4 to 5% | 77 and 85% (not yet repeated with `-tb 2`) |
| Bonsai (PrismML's build) | 4% | 46% (the same) |
| Inkling NVFP4 on Basalt, half its experts in RAM | **70%** | 2% |

The card does the reading; llama.cpp's threads only spun beside it. `--poll 0` changed nothing (75%). `serve.py` passes `-tb 2` for every model that sits whole on the card.

**Accuracy.** Not measured here (the user takes it from the public leaderboards). Inkling Ora in 24 long answers without a limit: 1 stuck, 1 without code (UD-IQ3_XXS: 1 and 3).

**Didn't work.** `inkling THINK=off`: its prompt says effort 0 and it thinks on, 9 of 12 answers were cut off at 4,000 tokens (B-420). Muse IQ3_XXS at 8,192 tokens: stopped by the memory guard with 204 MiB of the card left. Mistral 5
Nano (95B at 2 bits, split with RAM): 51 to 59 write tok/s on the four short tasks in 13.8 GiB of the card and 14.7 of RAM, then stopped by the guard when the user came back. The last two get another try.

Files: [2026-12-26-all-models](benchmarks/2026-12-26-all-models/) (`matrix.json`, `summary.py` for the table, `games/` for the code, `effort-check.log`, server and console logs).

## 2026-12-26 (04:31): MiniCPM5 and Muse with the same number of thinking tokens: MiniCPM5 writes a third faster at 8,192, Muse finishes more at 2,048

**In short.** The user asked for both "with the same reasoning". On 2026-12-25 they had different amounts of it. With at most 8,192 thinking tokens each, both finished 12 of 12 programs; MiniCPM5 wrote them at
387 write tok/s and Muse at 294. With at most 2,048 Muse finished 12 of 12 in 23 s each and MiniCPM5 9 of 12 in 25 s. Without a limit both got slower and lost programs (10 and 7 of 12). Cut off at a limit,
MiniCPM5 often goes on thinking in its answer; a closing sentence at the limit mostly stops that. No run read the SSD.

**How to read the numbers.** Write tok/s = (output tokens − 1) ÷ seconds from the first to the last, thinking included; total tok/s = output ÷ the whole request. Higher is better. "Whole" = the code parses (Python) or
the page is complete (HTML); **nobody ran the programs**. Two runs a task with sampling: the same MiniCPM5 setup without a limit finished 11 of 12 on 2026-12-25 and 7 of 12 now, so a difference of a few programs
can be chance.

**Inputs.** [queue.py](benchmarks/2026-12-26-same-reasoning/queue.py), 02:44–04:31, one start per setup, reasoning on, temperature 1.0, top-p 0.95, top-k 20. The ten prompts of 2026-12-25 (36 to 1,277 tokens; the agent task
22,058 on Muse, 24,017 on MiniCPM5). Output limits: the thinking limit + 768 tokens for the four short tasks, 24,000 for the agent task, 28,000 for a program (28,000 for the short tasks too without a limit). Muse Glimmer 1.5 STQ 2.5 on
Basalt main 1ba35fe, 135,168-token window, its default level `xhigh`, no room kept for the answer (`--answer-room 0`), thinking closed without a sentence (`--reasoning-wrap-up bare`). MiniCPM5 15B Q4_K_M with its DSpark drafter on
llama.cpp b13718, 128K window (`--reasoning-budget`). 18.5–19.4 GiB of RAM available, 954–1,031 MiB of the card held by other programs, which used 5–6% of the CPU.

**Why the first comparison was not equal.** Reasoning on: Basalt keeps a quarter of the output for the answer unless told otherwise, so Muse stopped after 378 tokens in the short tasks and ~21,000 in the programs;
MiniCPM5 had no limit. Reasoning off: Muse has no off, Basalt gives it the level `low`, and it thought 78 to 557 tokens an answer; MiniCPM5 thought none. MiniCPM5 has no levels, so only a token limit can be the same.

**Writing and what came out.** Thinking and seconds: medians of the 12 code answers.

| Setup | Thinking tokens | Six usual tasks, write / total tok/s | Four programs, write / total tok/s | Seconds a code answer (longest) | Whole (of 12) | Cut off |
|---|---:|---:|---:|---:|---:|---:|
| **Muse, at most 8,192** | 8,192 | 279 / 271 | 294 / 293 | 52 (66) | **12** | 0 |
| MiniCPM5, at most 8,192 | 8,191 | 375 / 369 | 387 / 387 | 36 (56) | **12** | 0 |
| MiniCPM5, 8,192 and a closing sentence | 8,206 | 378 / 371 | 370 / 370 | 33 (46) | **12** | 0 |
| **Muse, at most 2,048** | 2,048 | 288 / 270 | 364 / 360 | **23 (34)** | **12** | 0 |
| MiniCPM5, at most 2,048 | 2,047 | 360 / 347 | 374 / 373 | 25 (77) | 9 | 0 |
| MiniCPM5, 2,048 and a closing sentence | 2,062 | 353 / 343 | **396 / 395** | 23 (55) | 11 | 1 |
| Muse, no limit | 13,062 (most 17,892) | 301 / 292 | 272 / 271 | 68 (94) | 10 | 2 |
| MiniCPM5, no limit | 22,081 (most 28,005) | 386 / 380 | 358 / 358 | 64 (101) | 7 | 5 |
| Muse, at most 8,192, on the release v0.11.0 | 8,192 | 268 / 259 | 263 / 262 | 58 (70) | 11 | 0 |

- **Muse writes faster with less thinking** (364 against 294 and 272 over the programs). Its drafter guesses code better than thoughts.
- **MiniCPM5 thinks on in its answer when it is cut off.** At 2,048 tokens both Tetris answers were ~24,000 tokens of thoughts without a whole program. At 8,192 it happened in 3 of 12 answers (Tetris 1, kanban 2, API 1), up to
  ~7,000 tokens, so those three thought longer than Muse did. Worked out from the length of the code against the length of the answer; the later runs record it (`beside_code_chars`). Muse never did.
- **The closing sentence** ("I have thought about this long enough; time to give my answer.", llama.cpp's `--reasoning-budget-message`, Basalt's own text): at 8,192 no program came with more than 1,536 characters beside its code. At
  2,048 both games still held 11,000 to 17,000, and one Tetris repeated a line until the limit.

**Memory.** Muse 12.3 GiB of the card and 3.3 of RAM (12.6 and 3.8 on v0.11.0), MiniCPM5 12.7 and 1.3.

**Basalt main 1ba35fe against v0.11.0**, Muse at 8,192 tokens: +4% write tok/s over the six tasks, +12% over the programs (every program between 5 and 15%), and the 22,058-token agent prompt read at 3,635 against 2,632 read tok/s
(6.1 s against 8.4). One start each and sampled answers: the reading gain repeated in all three main starts (3,627 to 3,642), the writing gain is less certain. Qwen4 has not been measured on it, so the default stays.

Files: [2026-12-26-same-reasoning](benchmarks/2026-12-26-same-reasoning/) (`matrix.json`, `summary.py` for the table, `games/` for the code, server and console logs).

## 2026-12-25 (07:55): six smaller models on the same ten coding prompts: Muse writes 310 tok/s in 13 GiB of the card, MiniCPM5 420, and only two finish their programs with reasoning on

**In short.** The user wants the PC usable while a model runs. Every model here takes far less than `daily`'s 29.8 GiB (12.8 of the card, 17.0 of RAM), and most of what it takes is on the
card. **Muse Glimmer 1.5** is the pick: 310 / 257 write / total tok/s with reasoning off and 215 / 199 with it on, 13.2 GiB of the card and 4.4 of RAM, first of these on the public
leaderboards. **Ornith 1.5 9B** leaves the most room (9.2 GiB of the card, 1.7 of RAM) at 113 write tok/s. **MiniCPM5** is the fastest small one (420) and scores low on the leaderboards. With
reasoning on, only Muse and MiniCPM5 finished most programs inside 28,000 tokens. Nothing read the SSD while running, and nothing crashed in six hours.

**How to read the numbers.** Write tok/s = (output tokens − 1) ÷ seconds from the first to the last; total tok/s = output ÷ the whole request; read tok/s = prompt tokens ÷ seconds to the
first token. Higher is better. "Whole programs" counts answers whose code parses (Python) or whose page is complete (HTML), out of 12: 3D Snake, the agent task, Tetris, a kanban board, a REST
API with tests, and a module with bugs to fix, two runs each. **Nobody ran the programs**: this says the answer was finished, not that it works. Quality comes from the leaderboards below.

**Inputs.** [queue.py](benchmarks/2026-12-25-small-models/queue.py), groups `graphs` and `coding`, 01:39–07:55, PC idle, one start per model, median of 2 runs a task. Prompts of 36 to 1,277 tokens;
the agent task 22,058 to 30,205 (the same text, counted by each model). Output limits: 768 tokens for prose, code, JSON and edit; with reasoning off 16,384 for a program and 6,144 for the agent
task; with it on 28,000 and 24,000. 18.5–19.9 GiB of RAM available, 600–671 MiB of the card held by other programs, which used 5–9% of the CPU. Muse on Basalt v0.11.0 (STQ 2.5, DFlash 2 drafter,
135,168-token window); Bonsai on PrismML's llama.cpp (PTQ1, MTP drafter, 128K); the others on llama.cpp b13709 (Ornith Q6_K, no drafter, 128K; MiniCPM5 Q4_K_M, DSpark drafter, 128K; Inkling 2 Mini
UD-IQ3_XXS, DSpark drafter, 64K on the card and 128K split with RAM; Nanbeige Q6_K, no drafter, 64K).

**Memory** (the most each took during its run).

| Model | Card | RAM | Both | Loads in |
|---|---:|---:|---:|---:|
| **Muse Glimmer 1.5** | 13.2 GiB | 4.4 GiB | 17.6 | 6 s |
| Inkling 2 Mini, on the card | 13.9 | 1.9 | 15.8 | 10 s |
| Inkling 2 Mini, split with RAM | 9.1 | 8.5 | 17.6 | 13 s |
| Ternary Bonsai 2.5 27B | 14.2 | 2.1 | 16.3 | 4 s |
| Ornith 1.5 9B | **9.2** | 1.7 | 10.9 | 3 s |
| MiniCPM5 15B | 12.7 | 1.3 | 14.0 | 6 s |
| Nanbeige4.3 3B | 9.5 | 1.1 | 10.6 | 3 s |
| `daily` (Qwen4) | 13.4 | 17.1 | 30.5 | 18 s |
| Inkling 2 Mini NVFP4 on Basalt | 14.4 | 14.6 | 29.0 | 13 s |
| Bonsai, the Q2_0 file | 13.5 | 2.0 | 15.5 | 6 s |

**Reading.**

| Model | Prompt | Read | Wait | Prompt | Read | Wait |
|---|---:|---:|---:|---:|---:|---:|
| Muse | 26,013 tokens | 2,577 read tok/s | 10 s | 97,533 tokens | 2,161 read tok/s | 45 s |
| Inkling, on the card | 25,876 | 3,201 | 8 s | 48,214 | 2,778 | 17 s |
| Inkling, split | 25,876 | 1,446 | 18 s | 97,396 | 1,284 | 76 s |
| Bonsai | 32,960 | 2,372 | 14 s | 123,687 | 1,604 | 77 s |
| Ornith | 32,960 | 5,947 | 6 s | 123,687 | **4,520** | 27 s |
| MiniCPM5 | 25,876 | **6,985** | 4 s | 97,395 | 3,695 | 26 s |
| Nanbeige | 32,983 | 3,051 | 11 s | 61,312 | 2,037 | 30 s |
| `daily` (2K prompt chunks) | 32,972 | 4,287 | 8 s | 123,697 | 4,326 | 29 s |
| Inkling on Basalt | 25,875 | 7,959 | 3 s | 97,397 | 6,697 | 15 s |
| Bonsai, Q2_0 | 32,958 | 2,042 | 16 s | 123,686 | 1,383 | 89 s |

**Writing, reasoning off** (write tok/s per task).

| Model | Prose | Code | JSON | Edit | 3D game | Agent | Average of six, write / total | Tetris | Kanban | API | Bug fix | Whole programs | A Tetris page takes |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **Muse** | 127 | 275 | 349 | 509 | 289 | 311 | **310 / 257** | 397 | 407 | 429 | 342 | **12 of 12** | 12 s |
| Inkling, on the card (effort 0) | 113 | 149 | 172 | 205 | 177 | 177 | 166 / 155 | 205 | 201 | 214 | 186 | 8 | 50 s |
| Inkling, split (effort 0) | 30 | 39 | 43 | 52 | 46 | 58 | 45 / 38 | 52 | 52 | 53 | 50 | 8 | 208 s |
| Bonsai | 153 | 221 | 255 | 276 | 238 | 231 | 229 / 206 | 251 | 254 | 257 | 249 | **12** | 23 s |
| Ornith | 113 | 113 | 115 | 115 | 115 | 106 | 113 / 109 | 114 | 114 | 114 | 115 | **12** | 64 s |
| **MiniCPM5** | 201 | 418 | 439 | 678 | 421 | 363 | **420 / 388** | 383 | 437 | 550 | 449 | 9 | 12 s |
| Nanbeige | 122 | 121 | 120 | 115 | 118 | 61 | 110 / 107 | 110 | 111 | 107 | 117 | 7 | 59 s |
| `daily` (Qwen4) | 300 | 629 | 675 | 960 | 680 | 742 | **664 / 537** | 759 | 739 | 782 | 664 | **12** | 11 s |
| Inkling on Basalt (effort 0) | 186 | 241 | 267 | 300 | 330 | 259 | 264 / 238 | 351 | 349 | 369 | 317 | 9 | 35 s |
| Bonsai, Q2_0 | 109 | 167 | 174 | 194 | 168 | 152 | 161 / 148 | 178 | 180 | 184 | 176 | **12** | 32 s |

**Writing, reasoning on** (thinking tokens count, since you wait for them).

| Model | Prose | Code | JSON | Edit | 3D game | Agent | Average of six, write / total | Tetris | Kanban | API | Bug fix | Whole programs | Cut off at the limit | A Tetris page takes |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **Muse** | 130 | 206 | 252 | 301 | 194 | 208 | **215 / 199** | 250 | 241 | 256 | 215 | **10 of 12** | 2 of 12 | 89 s |
| Inkling, on the card | 119 | 180 | 157 | 173 | 178 | 163 | 162 / 155 | 173 | 172 | 178 | 185 | 6 | 6 | none finished |
| Inkling, split | 29 | 40 | 37 | 41 | 43 | 61 | 42 / 35 | 48 | 47 | 47 | 44 | 7 | 4 | 486 s, 1 of 2 |
| Bonsai | 140 | 165 | 179 | 161 | 183 | 169 | 166 / 160 | 189 | 186 | 188 | 169 | 3 | 9 | none finished |
| Ornith | 115 | 115 | 115 | 115 | 112 | 102 | 113 / 112 | 110 | 112 | 110 | 110 | 5 | 7 | none finished |
| **MiniCPM5** | 192 | 244 | 372 | 278 | 369 | 310 | **294 / 288** | 315 | 369 | 441 | 318 | **11** | 1 | 88 s, 1 of 2 |
| Nanbeige | 123 | 123 | 122 | 117 | 93 | 54 | 105 / 104 | 82 | 83 | 82 | 94 | 7 | 5 | none finished |
| `daily` (Qwen4) | 309 | 429 | 564 | 748 | 481 | 516 | **508 / 443** | 513 | 586 | 707 | 507 | **12 of 12** | 0 | 19 s |
| Inkling on Basalt | 164 | 234 | 264 | 297 | 279 | 245 | 247 / 224 | 312 | 295 | 324 | 287 | 7 | 4 | 86 s |
| **Bonsai, thinking limit 8,192** (the preset) | 139 | 171 | 188 | 163 | 178 | 174 | 169 / 161 | 206 | 199 | 226 | 169 | **12** | 0 | 89 s |
| **Ornith, thinking limit 8,192** (the preset) | 116 | 116 | 116 | 116 | 115 | 105 | 114 / 113 | 114 | 113 | 113 | 115 | **11** | 0 | 131 s |
| Bonsai, Q2_0 | 117 | 104 | 136 | 117 | 114 | 108 | 116 / 113 | 131 | 122 | 140 | 118 | 3 | 10 | none finished |

Bonsai's two saved game thoughts show long checking ("Potential issue: …"), not repetition. Twenty-four long answers for each preset (09:50–12:06, B-404): Muse and
MiniCPM5 never got stuck and always wrote code; Inkling left it out 3 times; Bonsai and Ornith, with reasoning on, 8 and 7 times out of 12. **With a limit of 8,192 thinking tokens** (`--reasoning-budget`, now in
both presets) they wrote code 12 times out of 12, and on the ten prompts Bonsai finished 12 of 12 programs instead of 3 and Ornith 11 instead of 5 (B-405, B-408).

**Quality, from the leaderboards** (other people's scores for the full-size models, read 2026-12-25, all in [leaderboards.md](benchmarks/2026-12-25-small-models/leaderboards.md)).

| Model | Artificial Analysis index | Terminal-Bench 4.1 (AA) | LiveBench 2.0 coding |
|---|---:|---:|---:|
| **Muse Glimmer 1.5** | **31** | **34.8%** | **55.6** |
| Qwen4-35B-A3B (`daily`), reasoning on / off | 24 / 14 | 21.7% / 0.5% | 53.1 / – |
| Inkling 2 Mini | 19 | 5.6% | 46.4 |
| MiniCPM5 15B | 11 on 2 December, now not listed | 0.0% | – |
| Nanbeige4.3 3B | not listed | 9.6% | – |
| Bonsai 2.5, Ornith 1.5 | on none of them | – | – |

**`daily` on the same prompts** (added 09:44; run 09:35–09:43, one start, 19.4 GiB of RAM and 14.9 of video memory free at start). Qwen4 is still about twice as fast as Muse, and the only one that
finished every program in both modes. It also left 2.4 GiB of RAM free at its fullest, which is what makes the PC hard to use. The user was back at the PC near its end, and other programs took about
0.9 GiB of the card, so its card figure is the server's own counter.

**What was learned.** Split with RAM, Inkling writes at about a quarter of its speed on the card and keeps every CPU core busy, so it is no help for a PC in use. Bonsai's file is 6.2 GB, but with a 128K
window and its drafter it fills as much of the card as Muse. `GGML_CUDA_DISABLE_GRAPHS=1`, the workaround for hangs on RTX 50 cards, costs 23–29% (BIBLE B-396), so it is off. An answer that was
all thinking used to count as a program that parses; that is fixed, and six results of this run were corrected (B-399).

**Other configurations.** Added at 14:05: Inkling's full-quality file on Basalt (12:06–12:29) is faster than the preset's smaller one, takes nearly as much memory as `daily` and still leaves programs unfinished
(B-406). Bonsai's Q2_0 file, for stock llama.cpp, is 30% slower than the preset's PTQ1 file (13:07–14:04, B-407). Not run: Inkling UD-IQ4_XS split with RAM, about 90 minutes and ~18 GiB of RAM, and the loop
checks of the two setups without a preset (Nanbeige, Inkling split with RAM).

Files: [2026-12-25-small-models](benchmarks/2026-12-25-small-models/) (`matrix.json`, `summary.py` for the averages, `games/` for every answer, server and console logs).

## 2026-12-23 (10:25): a model for a 10 GB card without Basalt: Inkling 2 Mini on llama.cpp, 63 write tok/s in 8 GiB of VRAM, nothing off the SSD

**In short.** Basalt needs an RTX 50, so an RTX 3080 10 GB had no setup here that stays off the SSD. Inkling 2 Mini (UD-IQ4_XS) on llama.cpp b13649 does it with 8.0 GiB of
this card and 15.7 GiB of RAM: **63 write / 60 total tok/s** at its lowest reasoning effort, 60 / 58 at its default. Every game parsed and no answer got stuck. The card is
imitated on this PC. A real RTX 3080 has a slower bus and usually a slower CPU and RAM, so expect less there (not measured).

**How to read the numbers.** As in the 05:14 section below; higher is better. "Off" is effort 0: this model can't switch reasoning off.

**Inputs.** Queue step `card10` ([queue.py](benchmarks/2026-12-23-basalt-011/queue.py)), 09:42–10:25, PC idle, one start, median of 3 runs a task. llama.cpp b13649 (CUDA 13),
64K context, its DSpark drafter, `-fitt 7270` (`--fit` leaves that much of the card free), and `serve.py`'s settings for this model: one slot, all experts in pinned RAM, the
most used ones cached on the card (1.9 GiB), 95% of the misses computed by the CPU (22 threads). 20.5 GiB of RAM available at start, 4.9 after load; 1.1 GB of VRAM held
by other programs.

**Reading.**

| Prompt | Read | Wait |
|---:|---:|---:|
| 25,875 tokens | 2,390 read tok/s | 10.8 s |
| 48,217 tokens | 2,252 read tok/s | 21.4 s |

**Writing** (write tok/s; prompts of 48 to 1,050 tokens, 30,203 for the agent task in this model's count).

| | Prose | Code | JSON | Edit | 3D game | Agent | Average write / total |
|---|---:|---:|---:|---:|---:|---:|---:|
| Reasoning at its lowest | 48 | 56 | 62 | 72 | 67 | 72 | **63 / 60** |
| Reasoning at its default | 44 | 65 | 60 | 59 | 64 | 67 | 60 / 58 |

A game takes 57 s at the lowest effort and 244 s at the default; the agent task takes 267 s at the default. At the lowest effort all three agent answers were cut off at the test's
6,144-token limit, still thinking. What limits it is the CPU's share of the experts: the GPU was 37–47% busy.

**Getting stuck** (`loop_check.py`, BIBLE B-388): 0 of 24 long answers with this pack on the whole card, 0 of 24 with Basalt's pack, 3 of 24 with ISTA's smaller IQ3_S. In an
earlier run at 8 GiB one of two agent answers ran silent to the cap; none of these three did.

**With the whole card** (`card16`, 10:25–11:09, `-fitt 1536`, a 5.8 GiB expert cache, 20.7 GiB of RAM available): 97 / 91 write / total tok/s at the lowest effort, 92 / 89 at the
default; 49 of the first 50 MATH-500 problems and 48 of 50 HumanEval right at the lowest effort (Basalt's pack: 49 and 47). Basalt writes 267 with this model on this card.

**That run ended in a blue screen.** From ~36 minutes in, writing fell from ~90 to ~20–45 tok/s, and at ~11:09 Windows stopped in the NVIDIA driver (`nvlddmkm.sys`, stop code
0xD1). It is the first with that code in this PC's log since June, and the cause isn't known. The accuracy with reasoning on, the long reads and the SSD figures of that run are
missing. BIBLE B-391.

Files: [2026-12-23-basalt-011](benchmarks/2026-12-23-basalt-011/) (`matrix.json` `inkling-gguf:64k@b13649-card10`, `card10-probe/`, `loop-check.jsonl`).

## 2026-12-23 (05:14): Basalt v0.11.0 writes 2% faster than v0.10.0 with the same answers; the default pack's full accuracy; what it needs in memory

**In short.** On `daily`'s setup v0.11.0 averages **679 write / 601 total tok/s** with reasoning off against 664 / 591 for v0.10.0, and is level with it with reasoning
on, in reading and in recall. All 694 reasoning-off answers are the same text. The default pack gets 92.4% of MATH-500 without reasoning and 99.4% with it. v0.11.0 needs
~0.4 GiB more RAM at start; a 1,024 MiB reserve lowers the need by ~1 GiB, for prompts under ~95K tokens.

**How to read the numbers.** Write tok/s = (output tokens − 1) ÷ seconds from the first to the last output token. Total tok/s = output tokens ÷ the whole request. Read
tok/s = prompt tokens ÷ seconds to the first output token. Higher is better for all three; averages are over the six tasks. Accuracy is right answers.

**Inputs.** [queue.py](benchmarks/2026-12-23-basalt-011/queue.py), 01:09–05:11, PC idle, 19.7–20.3 GiB of RAM available, 1.3–1.5 GB of VRAM held by other programs. Qwen4 STQ
2.5 v3, 262,144-token context, NVFP4 KV, n-gram table in RAM, vision off, 4K chunks, `--ram-reserve-mib 2048`. v0.11.0 and v0.10.0 alternate, three starts each, median
of 3 runs per task. Prompts and outputs as in [README](../README.md#inputs-the-setup-and-the-tests). Nothing was read from the SSD unless said.

**Reading** (mean of 3 starts, 2 reads each).

| Prompt | v0.11.0 | v0.10.0 |
|---:|---:|---:|
| 32,971 tokens | 6,148 read tok/s (5.4 s) | 6,123 read tok/s (5.4 s) |
| 135,185 tokens | 6,618 read tok/s (20.4 s) | 6,671 read tok/s (20.3 s) |
| 135,270 tokens, 60 records copied back, 10 runs | recall 96.8%, 7 exact, 1 lost the middle block | 96.7%, 9 exact, 1 lost it (2026-12-22) |

**Writing** (write tok/s, mean of 3 starts).

| | Prose | Code | JSON | Edit | 3D game | Agent | Average write / total |
|---|---:|---:|---:|---:|---:|---:|---:|
| v0.11.0, reasoning off | 307 | 650 | 701 | 988 | 666 | 760 | **679 / 601** |
| v0.10.0, reasoning off | 297 | 630 | 684 | 982 | 647 | 744 | 664 / 591 |
| v0.11.0, reasoning on | 301 | 416 | 579 | 729 | 456 | 512 | 499 / 463 |
| v0.10.0, reasoning on | 298 | 403 | 577 | 779 | 454 | 513 | 504 / 462 |
| v0.11.0 `--spec 32`, off, 3 starts | 306 | 647 | 699 | **1,227** | 660 | 733 | 712 / 633 |
| v0.11.0 `--spec 32`, on, 3 starts | 301 | 411 | 599 | 779 | 470 | 546 | 518 / 452 |

Every start of v0.11.0 averaged above every start of v0.10.0 with reasoning off (676–681 against 663–665).

**Accuracy** (full sets; the NVFP4 pack is v0.10.0, earlier runs, and reads the SSD).

| | STQ 2.5 v3, off | on (v0.11.0) | NVFP4, off | on |
|---|---:|---:|---:|---:|
| MATH-500 | 462 (92.4%) | 497 (99.4%) | 472 | 498 |
| HumanEval, 164 | 148 (90.2%) | 160 (97.6%) | 152 | 153 and 158 |
| AIME 2025, 30 | 16 | 24, 26, 28 (3 runs) | 12 | 29 (1 run) |

In the first run with reasoning on, thinking reached the test's limit in 6 of 694 problems; 5 of those 6 answers were wrong. Over the three AIME runs, 8 of 90
answers were cut off at 30,720 thinking tokens and 1 of the 8 was right; one more right answer thought for 26,284.

**Memory: 18.2 GiB of RAM available** (v0.11.0, one start each, RAM held by `ballast.py`).

| Setup | Starts | Write / total tok/s, off | ~33K tokens | ~135K tokens | RAM left after load |
|---|---|---:|---:|---|---:|
| `daily` as it is: 4K chunks, 2,048 MiB reserve | no: 413 RAM copies for 1,352 slots (v0.10.0: 818) | – | – | – | – |
| 4K chunks, 1,024 MiB | yes | 677 / 598 | 5.3 s | stopped, 534 MiB read | 2.4 GiB |
| 2K chunks, 1,536 MiB | yes | 679 / 585 | 8.3 s | stopped, 1,521 MiB read | 2.7 GiB |
| **2K chunks, 1,024 MiB** (05:36) | yes | 679 / 590 | 8.2 s | **32.4 s** (4,176 read tok/s), nothing off the SSD | 2.3 GiB |

`daily` uses the last one below 19.5 GiB available since 2026-12-23 05:45.

**A 360K-token window** (05:42, two starts, 19.9–20.1 GiB available, `--max-context 368640 --ram-reserve-mib 1024`, 4K chunks; the preset `long`).

| Prompt | Read | Recall of 60 records (5 runs) | Write tok/s while copying them |
|---:|---:|---:|---:|
| 135,185 tokens | 6,705 read tok/s (20.2 s) | – | – |
| ~272,200 tokens | 6,579 read tok/s (41.4 s) | 85%; 2 of 5 runs lost a third | 750 |
| 345,551 tokens | 6,348 read tok/s (54.4 s) | 76%; 3 of 5 runs lost a third | 679 |

The six tasks average 679 / 603 write / total tok/s off and 502 / 467 on, as in `daily`'s 256K window.

How long a conversation can get depends on both kinds of memory: it takes the video memory left after loading (7 KiB a token), then expert slots, and each slot needs a copy
in RAM. The guard now prints that length at start; its estimate fits seven starts (`python scripts/ssd_guard.py --selftest`).

**Other models on v0.11.0** (one start each).

| | Write / total tok/s, off | on | Long prompt | RAM left after load |
|---|---:|---:|---:|---:|
| Inkling 2 Mini, 256K ("off" is its lowest effort, see below) | 267 / 256 | 263 / 257 | 106,455 tokens, 6,568 read tok/s (16.2 s) | 6.4 GiB |
| Muse Glimmer 1.5 STQ 2.5, 135K | 298 / 256 | 224 / 209 | 106,591 tokens, 2,127 read tok/s (50.1 s) | 17.2 GiB |
| Muse Glimmer 1.5 STQ 3.0, 160K | 69 / 66 | 70 / 68 | 106,593 tokens, 2,155 read tok/s (49.5 s) | 17.3 GiB |

Inkling has no way to switch reasoning off, only an effort from 0 to 0.99. Its "off" column, here and in the 2026-12-21 sections, is effort 0, and it still thinks:
4,600–7,300 of the tokens it wrote for a game or an agent task were reasoning.

Files: [2026-12-23-basalt-011](benchmarks/2026-12-23-basalt-011/) (`matrix.json`, `evals/`, `longctx/`, engine and server logs).

## 2026-12-22 (20:35): with a 1M window the default pack reads prompts of ~414K tokens without the SSD; ~555K tokens needs it

**In short.** `daily`'s 256K window is not the limit of what fits off the SSD. With a 1M window the same setup read a ~414K-token prompt in 68 s with nothing
from the SSD, and the guard stopped it at ~555K tokens. A window of ~400K tokens for a new preset is being tested next (`long400`).

**How to read the numbers.** Read tok/s = prompt tokens ÷ seconds to the first output token; higher is better. Write tok/s = (output tokens − 1) ÷ seconds
from the first to the last output token.

**Inputs.** Queue step `million` ([queue.py](benchmarks/2026-12-22-no-ssd/queue.py)), 20:20–20:34, PC idle, 21.4 GiB of RAM available, 0.8 GB of VRAM held by
other programs. Basalt v0.10.0, Qwen4 STQ 2.5 v3, mode `max`: 1,048,576-token context, NVFP4 KV, table in RAM, vision off, `--ram-reserve-mib 2048`.
Reasoning off. One start per chunk size, 2 reads per prompt size, each a new document; the mean is shown. The two reads differ by less than 1% at 4K.

**Reading.**

| Prompt | 4K chunks | Time to first token | 2K chunks | Time to first token |
|---:|---:|---:|---:|---:|
| 135,186 tokens | 6,530 read tok/s | 20.7 s | 4,153 read tok/s | 32.6 s |
| 272,214 tokens | 6,303 read tok/s | 43.2 s | 4,042 read tok/s | 67.3 s |
| 413,877 tokens | **6,062 read tok/s** | **68.3 s** | 3,845 read tok/s | 107.6 s |
| ~555,500 tokens | stopped: 3,470 MiB read from the SSD | – | stopped: 811 MiB | – |

**Writing.** The code task (55-token prompt, 768 tokens written) runs at 594 write tok/s with reasoning off and 403 with it on, in the 2K start: a larger window
costs nothing until it is filled (`daily`: 596 off).

**Why it stops there.** The conversation's memory takes expert slots on the card, and each of those experts then needs its copy in RAM.

| Chunk | Slots with a copy in RAM | Needed at ~414K tokens (chunk + conversation) | Needed at ~555K tokens |
|---|---:|---:|---:|
| 4K | 3,768 | 1,352 + 2,017 = 3,369 | 1,352 + 3,073 = 4,425 |
| 2K | 3,909 | 979 + 2,024 = 3,003 | 979 + 3,077 = 4,056 |

The slot counts are from the engine log. From them the limit at 21.4 GiB available would be ~467K tokens with 4K chunks (inferred, not run). With less RAM at
start the copy is smaller and the limit comes sooner: 1,897 copies at 18.7 GiB.

**A fix to the harness.** `matrix.py` recorded the second stop as a refused request and the queue was about to repeat it, which would have read the SSD again.
The server's processes outlived the failed request by a few seconds, so the script didn't wait for the guard's reason. It now reads the guard's message in the server log.
No other session of the day was affected.

Files: `million-c4096.json` and `engine-stq25-max_v0.10.0-million-c4096.log` (4K), `matrix.json` `stq25:max@v0.10.0-million` (2K), `server-stq25-max_v0.10.0-million.log`
(both) in [2026-12-22-no-ssd](benchmarks/2026-12-22-no-ssd/).

## 2026-12-22 (20:20): at ~135K tokens the default finds 97% of the records and invents a block in 1 run of 10; a smaller RAM copy fails near the full window

**In short.** Asked to copy 60 records out of a ~135K-token document, `daily`'s setup returns 97% of them (10 runs, v0.10.0); main 807657b 96%. In 1 run of
10 on each, the 20 records from the middle came back with **invented numbers** in the right format. A smaller RAM copy of the experts would leave
1.6 GiB more RAM for other programs at the same speed, but reads the SSD at ~243K tokens, so `daily` keeps the full copy.

**How to read the numbers.** Recall = records copied back exactly ÷ 60 asked for (20 each from 10%, 50% and 90% of the document); higher is better. Read
tok/s = prompt tokens ÷ seconds to the first output token. Write tok/s = (output tokens − 1) ÷ seconds from the first to the last.

**Inputs.** Queue steps `recall`, `fulllen`, `margin`, `loops` ([queue.py](benchmarks/2026-12-22-no-ssd/queue.py)), 19:32–20:20, PC idle, 21.3–21.5 GiB
available, 0.8 GB of VRAM held by other programs. Qwen4 STQ 2.5 v3, 262,144-token context, reasoning off, table in RAM, 4K chunks unless said. Every run
has a new document.

**Recall at ~135,250 tokens** (~1,560 tokens written).

| | Exact | Middle block lost | One or two records wrong | Mean recall | Wait | Write tok/s |
|---|---:|---:|---:|---:|---:|---:|
| v0.10.0 | 9 of 10 | 1 | 0 | 96.7% | 20.3 s | 793 |
| main 807657b | 7 of 10 | 1 | 2 | 96.2% | 20.2 s | 801 |
| *NVFP4 on v0.7.3 (2026-12-14, 11 runs)* | – | 2 of 11 | – | 94% | – | – |

**Prompts near the full window** (v0.10.0).

| RAM copy, chunk | RAM available after load | ~135K tokens | ~243K tokens |
|---|---:|---:|---|
| 3.4 GiB (its own choice), 4K | 3.8–3.9 GiB | 6,469 read tok/s (20.9 s) | **6,344 read tok/s (38.3 s)**, nothing off the SSD |
| capped at 1.9 GiB, 4K | 5.5 GiB | 6,510 (20.8 s) | stopped by the guard: 412 MiB read from the SSD |
| capped at 2.9 GiB, 8K | 4.3 GiB | 8,949 (15.1 s) | stopped by the guard: 509 MiB |

The engine log says why. Up to ~135K tokens the conversation's KV fits in free VRAM; past that it takes expert slots (10,240 → 9,531 at 247K cells), about
one per 150 tokens. A prompt then needs a RAM copy for the chunk's slots (1,352 at 4K, 2,257 at 8K) plus those. Basalt sizes the copy for the whole window by
itself when RAM allows: 3,269 of 3,269 at 4K from ~21 GiB available, but 1,897 at 18.7. The guard now says at start when it doesn't cover the whole window.

**The 40-game test** (reasoning off): 40 of 40 without a loop on both versions, but all 80 are one game, byte for byte. With every expert on the card, temperature 0
repeats exactly; on NVFP4, which computes some experts on the CPU, 40 runs gave 40 games. So this test says nothing about loops here; the accuracy sets
(694 different answers) will.

Files: `longctx/`, `console-recall-*.log`, `console-full-*.log`, `console-margin*.log`, `console-loops-*.log`, `matrix.json` in
[2026-12-22-no-ssd](benchmarks/2026-12-22-no-ssd/).

## 2026-12-22 (19:32): on the no-SSD default, Basalt main 807657b writes 2% faster than v0.10.0 and reads the same; with reasoning on, this pack thinks to the limit in a quarter of the games

**In short.** `make daily`'s new setup averages **638 write / 565 total tok/s** with reasoning off and **466 / 439** with it on (v0.10.0, three starts).
Basalt's unreleased main 807657b averages 650 / 578 and 482 / 445: +2.0% / +2.3% off, +3.5% / +1.4% on. A ~135K-token prompt takes 20.8 s on
both. Nothing was read from the SSD. `daily` stays on v0.10.0 until the 40-game test. A cost of this pack showed up in the counts: with reasoning on,
15 of 58 3D games since 2026-12-21 thought up to the 21,000-token limit, against 5 of 60 on the NVFP4 pack.

**How to read the numbers.** Read tok/s = prompt tokens ÷ seconds to the first output token. Write tok/s = (output tokens − 1) ÷ seconds from the
first to the last. Total tok/s = output ÷ the whole request. Higher is better. Each task is the median of 3 runs, each read the mean of 2; averages
are over the six tasks, then the three starts.

**Inputs.** Queue step `daily` ([queue.py](benchmarks/2026-12-22-no-ssd/queue.py)), 18:57–19:32, starts alternating, v0.10.0 first. Qwen4 STQ 2.5 v3 pack,
262,144-token context, NVFP4 KV, DFlash2 drafts of 8, `--ple-io ram --vision off --ram-reserve-mib 2048 --prefill 4096` (the chunk `daily` picks at
21.2–21.3 GiB available). 834–842 MiB of VRAM held by other programs, the PC otherwise idle, WSL off. Prompts: prose 48 tokens, code 55, JSON 82,
edit 1,050 (768 written each), game 144 (2,157 written off), agent 23,400 (2,895–4,018 written off); reads of ~32,971 and ~135,185 tokens.

**Reading** (read tok/s, wait to the first token).

| Prompt | v0.10.0 | main 807657b |
|---|---:|---:|
| ~135,185 tokens | 6,507 (20.8 s) | 6,513 (20.8 s) |
| ~32,971 tokens | 6,051 (5.4 s) | 6,065 (5.4 s) |
| 23,400 tokens (agent task, off) | 5,711 | 5,705 |

**Writing** (write / total tok/s, mean of three starts).

| Task | v0.10.0, off | main, off | v0.10.0, on | main, on |
|---|---:|---:|---:|---:|
| Prose | 288 / 281 | 293 / 287 | 285 / 280 | 287 / 283 |
| Code | 596 / 580 | 623 / 604 | 400 / 389 | 402 / 386 |
| JSON | 658 / 641 | 655 / 640 | 569 / 524 | 576 / 538 |
| Edit | 941 / 905 | 953 / 912 | 608 / 598 | 687 / 629 |
| 3D game | 630 / 615 | 644 / 619 | 448 / 442 | 430 / 428 |
| Agent | 714 / 370 | 733 / 406 | 487 / 402 | 512 / 407 |
| **Average** | **638 / 565** | **650 / 578** | **466 / 439** | **482 / 445** |

Per start, write tok/s off: v0.10.0 638, 635, 640; main 651, 653, 647: every main start beats every v0.10.0 one. On: 455, 489, 456 against 480, 473,
494: they overlap, and the edit's thinking length moves them. Every game and agent answer parsed.

v0.10.0 wrote 4% faster in the afternoon (665 / 590, two starts, [15:05](#2026-12-22-1505-basalt-main-431e079-writes-23-faster-than-v0100-on-make-stricts-setup-reads-the-same-and-scores-the-same)).
Everything here has been slower since 15:47 and the cause is unknown: not the clocks (checked against network time), not WSL (off).

**Long thinking.** The bench gives a game with reasoning on 28,000 tokens; Basalt keeps a quarter for the answer, so thinking ends at 21,000. Games that
reached that: STQ 2.5 v3 15 of 58, NVFP4 5 of 60 in the same days (p = 0.014, two-sided Fisher; I looked after seeing it, so it needs a test of its
own), GGUF UD-IQ4_XS 0 of 66. They still ended with a game that parses, after ~50 s instead of ~10. No agent task did. The thinking text wasn't
saved, so whether it loops isn't known: queue step `think` saves it. In daily use there is no limit unless the program sets one.

**The first pair doesn't count** (17:45, tag `daily-1`): another session benchmarked in WSL and Basalt refused requests for lack of RAM (BIBLE B-360). What it
adds: main read ~135K tokens in 16.2 s in 8K chunks from a 2.75 GiB copy of the experts, nothing off the SSD.

Files: `console-daily-*.log`, `server-*.log`, `engine-*.log`, `matrix.json`, `matrix.md`, `queue.log` in [2026-12-22-no-ssd](benchmarks/2026-12-22-no-ssd/).

## 2026-12-22 (16:38): capped at 11.5 GiB, v0.10.0's RAM copy page-locks and writes 6% faster; v0.10.0 finishes 1M context; long-prompt recall on it is untested at ~135K

**In short.** `--resident-budget-gib 11.5` makes v0.10.0's RAM copy of the experts small enough for the driver to page-lock on `make daily`'s
setup: 556 / 528 against 522 / 498 write / total tok/s with reasoning off, over five alternating starts. v0.10.0 also finishes a
1,015,621-token prompt, twice, and the drive read 8–16 GiB over the long prompts where v0.8.0's run read 375. Copying records back
from ~556K tokens failed in whole blocks on every version, v0.7.3 included, and no version after v0.7.3 has had that test at ~135K tokens. Both
are queued (`cap`, `recall`) before a preset changes or a version is removed.

**How to read the numbers.** Read tok/s = prompt tokens ÷ seconds to the first output token; write tok/s = (output tokens − 1) ÷ seconds from
first to last; total tok/s = output ÷ the whole request. Averages are over the six tasks. Higher is better; for seconds, lower. Recall is
the share of 60 records copied back exactly from a long prompt: 20 each from 10%, 50% and 90% of the way in.

**Inputs.** Queue step `budget` ([queue.py](benchmarks/2026-12-22-basalt-main/queue.py)), Basalt v0.10.0, NVFP4 pack, `--ram-reserve-mib 2048`, 16K
chunks, the n-gram table on the SSD. `daily`: 262,144-token context, 22.1–23.1 GiB available, 1,073–1,269 MiB of VRAM in use before
the starts. 1M: 1,048,576 tokens, `--conversation-cache-min-free-mib 8192`, 22.9 GiB available with the cap and 22.5 without.

**The cap on `daily`'s setup**, in time order. The PC was in the slow period that began about 15:47 (16:03 section) and sped up again during the test.

| Start | RAM copy | Page-locked | Off: write / total tok/s | On: write / total tok/s | ~32K prompt, read tok/s | 135,185-token prompt, read tok/s (wait) |
|---|---:|---|---:|---:|---:|---:|
| 15:58, cap 11.5 | 11.50 GiB | yes | 531 / 503 | 397 / 386 | 18,999 | 20,116 (6.72 s) |
| 16:05, no cap | 11.86 GiB | no | 513 / 490 | 373 / 357 | 17,569 | 17,565 (7.70 s) |
| 16:10, cap 11.5 | 11.50 GiB | yes | 554 / 526 | 430 / 420 | 20,545 | 20,339 (6.65 s) |
| 16:16, no cap | 12.01 GiB | no | 531 / 505 | 441 / 408 | 21,497 | 21,807 (6.20 s) |
| 16:20, cap 11.5 | 11.50 GiB | yes | 583 / 555 | 475 / 449 | 22,190 | 22,000 (6.15 s) |
| **mean, cap** | | | **556 / 528** | **434 / 418** | 20,578 | 20,818 (6.51 s) |
| **mean, no cap** | | | 522 / 498 | 407 / 383 | 19,533 | 19,686 (6.95 s) |

- The order (cap, none, cap, none, cap) cancels a steady drift, so +6% writing with reasoning off is the estimate. It is the size of the 4.5–8.5% a
  pageable copy cost on v0.7.3 (TUNING §1d). Reasoning on is sampled, so its +7% is rougher.
- The log says the GPU's cache leaves 6.65–6.85 GiB of experts for RAM; the rest of the 11.5 GiB is room for the slots a prompt borrows. So
  the cap leaves ~4.7 GiB before an expert would have to live on the SSD. SSD reads were the same with and without it: 29–32 KiB per generated
  token, the n-gram table.

**Reading at 1M context** (read tok/s, mean of 2 runs, and the wait). v0.8.0 is the 15:47 start.

| Prompt | v0.10.0, cap 10 GiB (16:24) | v0.10.0, no cap (16:31) | v0.8.0 (15:47) |
|---|---:|---:|---:|
| 135,185 tokens | 22,027 (6.1 s) | 22,294 (6.1 s) | 20,615 (6.6 s) |
| 555,537 tokens | 16,832 (33.0 s) | **17,381 (32.0 s)** | 15,605 (35.6 s) |
| 1,015,621 tokens | 10,341 (98.2 s) | 11,084 (91.6 s) | **11,488 (88.4 s)** |
| Lowest free RAM noted (at the end) | 3,578 MiB | 2,291 MiB | 3,333 MiB |
| Read from the drive over the long prompts | 15.8 GiB | 8.4 GiB | 374.5 GiB |

- Uncapped, v0.10.0 got through 1M this time with 2,291 MiB free at the end, 243 above the guard that refused it at 15:46. The cap costs 7% of the 1M
  reading speed and leaves 1.3 GiB more.
- **The re-reads came from RAM.** The server's own counter shows 2,141 GiB read with the cap and 536 without, against 15.8 and 8.4 GiB from the drive. Sampled for
  32 s during the uncapped 1M read, it made 1,520–1,775 file reads a second and Windows' cache manager counted as many cached
  reads (async), at 97.6–99.1% hits, while the drive read 0–37 MB/s.

**Writing at 1M context.** Code: 503 write tok/s off and 390 on with the cap, 453 and 361 without, 400 and 301 on v0.8.0 (one start each). Copying 60
records back from ~555,600 tokens: 506 and 595 with the cap, 601 and 645 without.

**Recall from long prompts, every NVFP4-KV run so far.** A failed block is wrong from end to end, not in a digit or two.

| Prompt | Version | Runs | Mean recall | Blocks of 20 lost (more than half wrong) |
|---|---|---:|---:|---:|
| ~33K tokens | v0.7.3 | 11 | 100% | 0 of 33 |
| ~135K tokens | v0.7.3 | 11 | 94% | 2 of 33, both the middle block |
| ~135K tokens | v0.8.0, v0.10.0 | 0 | not measured | – |
| ~556K tokens | v0.7.3 | 28 | 77% | 18 of 84 |
| ~556K tokens | v0.8.0 | 2 | 66% | 2 of 6 |
| ~556K tokens | v0.10.0 | 4 | 55% | 5 of 12 |

**Correction.** This repo has said recall is "exact to 135K, ~98% at 556K". 98% is the median of the 15 runs of 2026-12-14 02:41–03:07; the mean of all 28 is 77%, and
two of 11 runs at ~135K lost their middle block. The newer versions' 5 failed runs of 6 against v0.7.3's 14 of 28 can be chance (p = 0.15, Fisher,
one-sided). `recall` runs both sizes 8 times each on v0.10.0 and v0.7.3.

## 2026-12-22 (16:03): main looped in 1 of 40 games; at 1M context v0.8.0 finishes a 1,015,621-token prompt and v0.10.0 is refused (to repeat)

**In short.** Basalt main 431e079 wrote `make daily`'s 3D game 40 times and repeated itself to the 16,384-token limit once; v0.10.0 did in 0 of
40 (2026-12-21). `daily` stays on v0.10.0. On `make million`'s setup v0.10.0 reads ~135K and ~556K-token prompts faster than v0.8.0, but its RAM
guard refused the 1M one. **v0.8.0 finished it in 88 s, and over the read tests the drive read 375 GiB**: at these sizes `million` reads
experts from the SSD. Starts from 15:47 on ran slower than the afternoon's others for a reason not found, so these speeds and
v0.10.0's refusal are to be repeated.

**How to read the numbers.** As in the 15:05 section. Recall is the share of 60 records copied back exactly from a long prompt.

**Inputs.** Queue steps `million` and `loops` ([queue.py](benchmarks/2026-12-22-basalt-main/queue.py)), NVFP4 pack, `--ram-reserve-mib 2048`,
16K chunks, the n-gram table on the SSD. `million`: 1,048,576-token context, `--conversation-cache-min-free-mib 8192`, one start each, 21.4 GiB
available (v0.10.0, 15:44) and 20.4 (v0.8.0, 15:47). `loops`: 262,144 tokens, reasoning off, 22.3 GiB available, 15:54.

**Reading at 1M context** (read tok/s, mean of 2 runs, and the wait).

| Prompt | v0.10.0 | v0.8.0 |
|---|---:|---:|
| 135,185 tokens | 22,449 (6.0 s) | 20,615 (6.6 s) |
| 555,536 tokens | 16,591 (33.5 s) | 15,605 (35.6 s) |
| 1,015,621 tokens | refused: 1,608 MiB free, under the 2,048 MiB guard | 11,488 (88.4 s) |

v0.10.0 filled 13.0 GiB of RAM with experts at load, v0.8.0 7.2 (its log's `loaded` line). So v0.10.0 had copies for more of the slots a prompt
borrows and less free RAM. Basalt said other programs took 2,504 MiB after it was ready; that was 15:46:31, 24 s after Windows' audio
service started. Which of the two tipped it isn't settled. `--resident-budget-gib 10` caps the copy without raising the guard, and is queued.

**Writing.** Code at 1M context: v0.10.0 464 write tok/s off, 344 on; v0.8.0 400 and 301. v0.8.0 copied the 60 records back from a
~555,500-token prompt at 459 write tok/s with 33% and 98% recall in its two runs, the swing seen at this size before (2026-12-14 02:56).
v0.10.0's copy test was refused too.

**The 40 games.** Main: 1 of 40 hit the limit and didn't parse, 39 parsed. With the `daily` starts, 2 loops in 46 games with reasoning off
against v0.10.0's 0 in 55. That few can be chance (one-sided p = 0.20, Fisher). Main wrote them at a median 449 write tok/s against 572–623 in its
`daily` starts, with the same draft acceptance (0.72) and expert-cache hits (97%). Its log warns of 228 MiB of VRAM free after loading, as only
the 15:58 start's does, and Basalt's own CPU speed test at load took 17–22 ms/GB from 15:47 on against 15–17 before. Something else was using the PC;
what isn't known. Not Discord's VRAM, my first explanation: it held 906 MiB at 16:03, but the whole card had 1,158 MiB in use then, as
before the fast starts (1,024–1,175).

**No-SSD check.** `million` fails twice over: the n-gram table (47 KiB per generated token) and, on v0.8.0, experts re-read while prompts
load (375 GiB by the drive's counter for 4.5M prompt tokens; the server's own counter says 855, part of it from the file cache).

## 2026-12-22 (15:44): Basalt main 431e079 writes 8% faster than v0.10.0 on `make daily`'s setup; one of its 12 games looped

**In short.** On `make daily`'s setup main averages **617 write / 580 total tok/s** with reasoning off against v0.10.0's 573 / 544, and
481 / 461 against 423 / 411 with it on. A ~135K-token prompt waits 6.0 s against 6.2. Accuracy is level. Main kept its RAM copy of
the experts page-locked in both starts; v0.10.0's was a little over the limit in all five and stayed pageable. One of main's 12 games
repeated three lines to the token limit; v0.10.0 looped in 0 of 30 here and 0 of 40 on 2026-12-21. `daily` stays on v0.10.0 until main's
40-game test (queue step `loops`) and a release.

**How to read the numbers.** As in the 15:05 section: write tok/s = (output tokens − 1) ÷ seconds from the first to the last token,
total tok/s = output ÷ the whole request, read tok/s = prompt ÷ seconds to the first token; higher is better; an average is the mean
of six tasks' medians of 3 runs.

**Inputs.** Queue steps `daily` and `pin` ([queue.py](benchmarks/2026-12-22-basalt-main/queue.py)). Qwen4 NVFP4 pack, 262,144-token context,
DFlash2 drafts of 8, 16K prompt chunks, vision on, the n-gram table read from the SSD, `--ram-reserve-mib 2048` (v0.10.0 also 2304).
1.1–1.2 GB of VRAM in use before load. Prompts as in the 15:05 section.

**Writing and reading** (average write / total tok/s; read tok/s is the mean of 2 runs).

| Start | Reserve | RAM available | RAM copy | Reasoning off | Reasoning on | ~135K-token prompt (wait) |
|---|---:|---:|---|---:|---:|---:|
| main, 15:05 | 2048 | 21.1 GiB | 11.57 GiB, locked | 609 / 573 | 496 / 472 | 22,519 (6.00 s) |
| main, 15:21 | 2048 | 21.8 GiB | 11.63 GiB, locked | 626 / 586 | 466 / 450 | 22,642 (5.97 s) |
| v0.10.0, 15:14 | 2048 | 21.3 GiB | 11.83 GiB, pageable | 568 / 540 | 416 / 405 | 21,638 (6.25 s) |
| v0.10.0, 15:25 | 2048 | 21.6 GiB | 11.82 GiB, pageable | 575 / 546 | 418 / 410 | 21,657 (6.24 s) |
| v0.10.0, 15:35 | 2048 | 21.5 GiB | 11.76 GiB, pageable | 572 / 541 | 447 / 436 | 21,676–21,803 (6.2 s) |
| v0.10.0, 15:30 | 2304 | 21.6 GiB | 11.82 GiB, pageable | 575 / 547 | 424 / 405 | as above |
| v0.10.0, 15:39 | 2304 | 21.4 GiB | 11.76 GiB, pageable | 573 / 543 | 411 / 399 | as above |

Per task with reasoning off, main against v0.10.0 (two `daily` starts each, write tok/s): prose 284 / 276, code 547 / 510, JSON 669 / 611,
edit 924 / 896, 3D game 598 / 535, agent 682 / 604. With reasoning on the sampled answers differ in length, so those gaps are rougher.

**Why v0.10.0's copy isn't locked, and why a small change doesn't fix it.** The driver allows 15.10 GiB less 2.09–2.37 in use less 1.00 of
reserve. With 21–22 GiB available v0.10.0 copies all it needs, 11.8 GiB, which is just over. 2304 MiB was meant to shrink that and
didn't: Basalt had 17.9 GiB free less a 4.6 GiB floor, room for the whole copy. It takes ~4,096 MiB (serve.py's rule), and Basalt refuses
requests once free RAM falls under the reserve (B-263), so `daily` keeps 2048. Main sizes its copy under the limit by itself. How much of
the 8% is locking and how much newer kernels is queued (`pin4096`).

**Accuracy** (first starts, first 50 problems each, off / on): MATH-500 main 45 / 50, v0.10.0 46 / 50; HumanEval 49 / 49 on both.

**The loop.** Main's second game with reasoning off (greedy) wrote `Direction = Vec3`, `UP = ...`, `DOWN = ...` 268 times, 16,384 tokens, and
doesn't parse. It doesn't lift the average: the game's figure is the median of three.

**No-SSD check.** Both fail as "lookup table": 26–31 KiB per generated token of n-gram rows, as `daily` always has.

**Against 2026-12-21.** v0.10.0 averaged 511 / 478 then and 573 / 544 now on the same pack, with less of its copy locked. Not explained. A
guess is the code-index tool, which rewrote its index during that day's runs until B-335. Compare versions within one afternoon.

## 2026-12-22 (15:05): Basalt main 431e079 writes 2–3% faster than v0.10.0 on `make strict`'s setup, reads the same and scores the same

**In short.** Basalt's unreleased main (431e079, 584 commits after v0.10.0) averages **678 write / 604 total tok/s** with reasoning
off against v0.10.0's 665 / 590 (+2.0% / +2.3%), and **512 / 468** against 482 / 448 with it on. Most of the reasoning-on gain is one
task: without the code edit it is +2.7%. A ~135K-token prompt takes 20.3 s on both. Neither read anything from the SSD.
`make strict` stays on v0.10.0 for now; the same comparison on `daily` is running.

**How to read the numbers.** Read tok/s = prompt tokens ÷ seconds to the first output token. Write tok/s = (output tokens − 1) ÷
seconds from the first to the last. Total tok/s = output ÷ the whole request. Higher is better. Each task is the median of 3 runs,
each read of 2; an average is the mean of the six tasks' medians, then of the two starts.

**Inputs.** Queue step `strict` ([queue.py](benchmarks/2026-12-22-basalt-main/queue.py)), two starts each, alternating, main first. Qwen4
STQ 2.5 v3 pack, 262,144-token context, NVFP4 KV, DFlash2 drafts of 8, `--ple-io ram --vision off --ram-reserve-mib 2048 --prefill 4096`.
RAM available at start 19.9 / 20.2 GiB (main) and 20.3 / 21.2 (v0.10.0); 1.1 GB of VRAM in use before load. Prompts: prose 48
tokens, code 55, JSON 82, edit 1,050 (768 output tokens each), game 144 (2,157 written), agent 23,400 (3,228–3,734 written), reads of
~32,971 and ~135,185. A disk-usage scan of mine overlapped the end of v0.10.0's first start and the beginning of main's second; both
agree with their pair within 1% there.

**Reading.**

| Prompt | main, read tok/s (wait) | v0.10.0, read tok/s (wait) |
|---|---:|---:|
| ~135,185 tokens | 6,657, 6,685 (20.3 s, 20.2 s) | 6,629, 6,630 (20.4 s, 20.4 s) |
| ~32,971 tokens | 6,240, 6,193 (5.3 s) | 6,201, 6,256 (5.3 s) |

**Writing** (write tok/s, mean of the two starts).

| Task | main, off | v0.10.0, off | | main, on | v0.10.0, on | |
|---|---:|---:|---:|---:|---:|---:|
| Prose | 306 | 298 | +2.7% | 296 | 297 | −0.4% |
| Code | 648 | 631 | +2.8% | 417 | 412 | +1.2% |
| JSON | 701 | 686 | +2.1% | 606 | 576 | +5.3% |
| Edit | 985 | 984 | +0.1% | 772 | 658 | +17.4% |
| 3D game | 664 | 649 | +2.3% | 454 | 437 | +3.8% |
| Agent | 764 | 740 | +3.3% | 525 | 514 | +2.0% |
| **Average write tok/s** (each start) | **678** (679, 677) | **665** (663, 666) | **+2.0%** | **512** (509, 515) | **482** (484, 481) | **+6.1%** |
| **Average total tok/s** | **604** | **590** | +2.3% | **468** | **448** | +4.4% |

The edit's +17.4% isn't engine speed. With reasoning on the answers are sampled, and main thought for 21–178 tokens there against
v0.10.0's 127–384. Thinking text writes slower than copied code: v0.10.0's own three runs fell from 723 to 597 write tok/s as thinking
went from 127 to 300 tokens. The other five tasks average +2.7%.

**Accuracy** (first starts, first 50 problems each).

| Set | main, off | v0.10.0, off | main, on | v0.10.0, on |
|---|---:|---:|---:|---:|
| MATH-500 | 45 | 45 | 49 | 47 |
| HumanEval | 48 | 48 | 49 | 49 |

Two problems more or less is within the start-to-start noise. Every game parsed; 2 of 3 agent answers did in main's first start
with reasoning off, 3 of 3 in every other.

**No-SSD check.** All four starts pass: 0.0 KiB per generated token in files and page faults.

## 2026-12-22 (07:02): RustingStrata maps its n-gram table and reads it from the SSD, ~20 KiB of faults per generated token: it fails like L0xRE

**Question.** RustingStrata v1.8.7 and v1.8.5 wrote ~150 write tok/s at 01:31 / 01:55 (B-329) with their own file reads at
0, while the drive read ~500 KiB per generated token. Those runs predate the fault count, so their verdict was "not
measured" (B-338). Does RustingStrata read its GGUF from the SSD?

**How to read the numbers.** As at 05:47: counted reads per generated token (the server's file reads + its hard faults
× 4 KiB), `cache_probe.py` on each shard with a fresh seed per look, `mapped_files.py` on the server.

**Inputs.** RustingStrata v1.8.7 (`rstrata:h2h`: UD-IQ4_XS GGUF, 65,536-token context, the runtime's defaults), one
start at 06:49 after the queue read Basalt's NVFP4 pack through the file cache (32.0 GiB in 11 s); six tasks both ways,
3 runs each, then ~33K- and ~62K-token prompts twice. 23.2 GiB of RAM available at start, VRAM in use by other apps
958 MiB. It placed 6,129 of 10,496 experts on the GPU (10,025 MB) and left the rest in its mapping of shard 1.

| When | Shard 1 (weights, 19.11 GiB) | Shard 2 (n-gram table, 10.73 GiB) |
|---|---|---|
| 06:49:05, after the eviction | 0 of 2,000 cached (median 102 µs) | 0 of 2,000 (median 106 µs) |
| 06:50:43, prose to edit done with reasoning off | 1,997 of 2,000; mapped, 16.28 GiB in the working set | 74 of 2,000 (4%); mapped, 0.27 GiB in the working set |
| 06:55:00 | not probed | 198 of 2,000 (10%) |
| 07:01:53, after the run | not probed | 312 of 2,000 (16%) |

**What came off the SSD.** 80,039 generated tokens: **0.0 KiB of file reads and 20.4 KiB of hard faults per generated
token** (0.09 KiB per prompt token in the reading tests). The fault count catches RustingStrata's reads, as it does
L0xRE's (28 KiB, B-339) and not llama.cpp's (B-341). The table's cached share grew to 16% (~1.7 GiB): rows read on
demand through the mapping. Verdict: **fails**, "lookup table". The page file grew 12 MiB. Windows' available RAM fell
from 15.2 GiB after load to 1.6 GiB at the end while free commit stayed at 15.7–19.6 GiB: the mapped GGUF's pages, not
private memory. The drive (every program) read 38.9 GiB in the tests, 510 KiB a token, of which the fault count covers
4%; the rest is not attributed, as at 05:47. `matrix.py` now places RustingStrata's table on the SSD (no switch is known),
so the 01:31 and 01:55 sessions read "lookup table"; `serve.py --stack rstrata` warns.

**Reading results.** ~33K-token prompt at 2,893 read tok/s (11.4 s to the first token), ~62K at 2,799 (22.3 s), the agent
task's 23,400 tokens at 2,999 (7.8 s).

**Writing results.** 153 / 145 write / total tok/s with reasoning off (per task: prose 126, code 146, JSON 166, edit 173,
game 155, agent 153), 140 / 136 with it on (124, 136, 158, 143, 137, 142). Every game and agent reply parsed. Within 1–4%
of the 01:31 run (151 / 143 off, 135 / 132 on).

So no GGUF engine here keeps Qwen4's table off the SSD by default. Only llama.cpp with `--lazy-mode off --cache-ram 0`
does (06:37), at 118 write tok/s against RustingStrata's 153.

Files: `console-rstrata-v1.8.7-probe.log`, `server-rstrata-h2h_v1.8.7-probe.log`, `queue.log`, `matrix.json`,
`matrix.md` in [2026-12-21-basalt-010](benchmarks/2026-12-21-basalt-010/).

## 2026-12-22 (06:37): with the n-gram table held in RAM and its prompt cache off, llama.cpp keeps the SSD out from 21.5 GiB available, at 118 write tok/s; L0xRE needs ~24

**Question.** Only `--lazy-mode off` keeps Qwen4's n-gram table off the SSD in llama.cpp and L0xRE (05:47, B-341). It
reads the 10.73 GiB table once at load and holds it in private memory. Does that fit in this desktop's RAM without
making Windows page, and how fast does it write?

**How to read the numbers.** As at 05:47. With `--lazy-mode off` neither engine maps a GGUF (`mapped_files.py` on
llama.cpp: no GGUF mapped, 34.3 GiB private, against 24.4 by default), so every read it makes is a file read or a fault
its counters see. "Page file" is Windows' page file in use from the end of loading to the end of the tests; 256 MiB of
growth fails a run ("paging"). "Available" is Windows' available RAM.

**Inputs.** UD-IQ4_XS GGUF, 65,536-token context, the six tasks with reasoning off and on (3 runs each), then ~33K- and
~62K-token prompts twice (`--prefill 32768,61000`). llama.cpp b13569 `--load-mode none -fitt 2048 --lazy-mode off`, with
`--cache-ram 0` (its prompt cache in RAM, 8 GiB by default) where marked; L0xRE v0.1.8.2 through its `qwen4-512k`
profile (which sets `--cache-ram 0` itself) with `--lazy-mode off`. "21.5 GiB" runs: `ballast.py` held RAM until about
that much was available before the server started (1,376 MiB for L0xRE, 2,220 for llama.cpp). VRAM in use by other apps
~0.95 GB.

| Run | Start | Available at start / after load / at the end | Commit free after load | Page file during the tests | Counted per generated token (files + faults) | Verdict |
|---|---|---:|---:|---|---:|---|
| llama.cpp, prompt cache on | 04:51 | 22.2 / 2.4 / 0.9 GiB | 1.0 GiB | 1,116 → 6,185 MiB (+5,069) | 0.0 + 0.1 KiB | **fails**: paging |
| L0xRE | 05:08 | 24.3 / 3.5 / 2.5 GiB | 1.9 GiB | 1,842 → 1,675 MiB | 0.9 + 0.0 KiB | **passes** |
| llama.cpp, `--cache-ram 0` | 05:47 | 23.1 / 3.2 / 2.3 GiB | 1.0 GiB | 1,444 → 1,378 MiB | 0.0 + 0.0 KiB | **passes** |
| L0xRE, from 21.5 GiB | 06:03 | 21.2 / 0.6 / 1.7 GiB | 1.8 GiB | 1,388 → 2,453 MiB (+1,065, from ~06:10) | 0.9 + 0.0 KiB | **fails**: paging |
| llama.cpp, `--cache-ram 0`, from 21.5 GiB | 06:20 | 21.5 / 1.6 / 1.4 GiB | 1.0 GiB | 1,557 → 1,544 MiB | 0.0 + 0.0 KiB | **passes** |

After load L0xRE left 0.6 GiB available from 21.2, llama.cpp 1.6 from 21.5, and Windows paged L0xRE's run during
the reasoning-on tests. llama.cpp's own prompt cache was what paged it at 04:51. The drive
(every program) read 5.6 and 10.2 GiB in the two passing llama.cpp runs' tests, against 24 GiB for the default at 05:24
(not attributed to a program).

**Reading results** (read tok/s, wait to the first token).

| Run | ~33K-token prompt | ~62K-token prompt | Agent task's 23,400-token prompt, reasoning off |
|---|---:|---:|---:|
| llama.cpp, prompt cache on (04:51) | 2,213 (14.9 s) | 2,223 (28.1 s) | 2,171 |
| L0xRE (05:08) | 3,348 (9.8 s) | 3,172 (19.7 s) | 3,347 |
| llama.cpp, `--cache-ram 0` (05:47) | 2,233 (14.8 s) | 2,227 (28.0 s) | 2,180 |
| L0xRE, from 21.5 GiB (06:03) | 3,348 (9.8 s) | 3,173 (19.7 s) | 3,324 |
| llama.cpp, `--cache-ram 0`, from 21.5 GiB (06:20) | 2,228 (14.8 s) | 2,230 (28.0 s) | 2,188 |

**Writing results.**

| Run | Reasoning | Write / total tok/s (six-task average) | Per task, write tok/s: prose, code, JSON, edit, game, agent |
|---|---|---:|---|
| llama.cpp, prompt cache on (04:51) | off / on | 118 / 110, 95 / 92 | 74, 122, 121, 137, 125, 127 (off) |
| L0xRE (05:08) | off / on | 103 / 98, 87 / 85 | 59, 108, 106, 119, 109, 114 (off) |
| llama.cpp, `--cache-ram 0` (05:47) | off / on | 116 / 108, 99 / 96 | 71, 120, 129, 138, 117, 120 (off) |
| L0xRE, from 21.5 GiB (06:03) | off / on | 100 / 94, 88 / 86 | 58, 102, 102, 116, 105, 114 (off) |
| **llama.cpp, `--cache-ram 0`, from 21.5 GiB (06:20)** | off | **118 / 111** | 73, 120, 128, 136, 125, 127 |
| | on | **99 / 94** | 72, 90, 98, 125, 102, 104 |

Every game and agent reply parsed (3 of 3) but one agent reply with reasoning on at 05:47 (2 of 3). Holding the table in
RAM costs llama.cpp nothing (its default wrote 117 / 110 at 05:24) and makes L0xRE 6–10% faster than its default (94 / 89,
B-339). Against `make strict` (661 / 602, Basalt with the STQ 2.5 v3 pack, 04:30), llama.cpp writes at 18%, and reads a
~33K-token prompt at about a quarter of the speed (8,464 read tok/s there).

**So:** on this PC, Qwen4 on the GGUF keeps the SSD out with llama.cpp b13569 `--lazy-mode off --cache-ram 0` from 21.5
GiB available, 2 of 2 starts (21.5 and 23.1 GiB). The margin is thin: 1.4–1.6 GiB available and 1.0 GiB of commit free
while it serves. L0xRE needs ~24 GiB. `serve.py --stack llamacpp` (and `l0xre`) now warns when it starts the table on the
SSD and prints the flags; it doesn't add them itself, since with less RAM they page. `make fit` lists the setup for this
PC and the 5090.

Files: `console-llamacpp-b13569-lazyoff.log`, `console-llamacpp-b13569-lazyoff-cr0.log`,
`console-llamacpp-b13569-lazyoff-cr0-ram21.log`, `console-l0xre-v0.1.8.2-lazyoff.log`,
`console-l0xre-v0.1.8.2-lazyoff-ram21.log`, their `server-*.log`, `matrix.json`, `matrix.md`, `queue.log`,
`volume-watch.tsv` in [2026-12-21-basalt-010](benchmarks/2026-12-21-basalt-010/).

## 2026-12-22 (05:47): llama.cpp's default reads its n-gram table from the SSD with none of it in its counters; its passes are undone

**Question.** At 03:47 (B-339) and again from a cold file cache at 04:30, llama.cpp b13569 read nothing per generated token
by its own counters (file reads and hard page faults), yet it holds 10.5 GiB less RAM after load than with `--lazy-mode
off`, so its 10.73 GiB n-gram table shard is not resident. Was the 04:30 cache really cold, and where do the table's rows
come from?

**How to read the numbers.** "Counted" is what the no-SSD check sees: the server's file reads plus its hard faults × 4 KiB,
per generated token. "Table cached" is `cache_probe.py`: 2,000 random 4 KiB reads of the table shard, timed; under 30 µs
is a page already in RAM (a cached page answers in ~5 µs, one from the SSD in ~90 µs). Each look uses fresh pages
(a new seed), since a probed page stays cached. After an eviction, any growth is pages read from the SSD since: a lower
bound, as a page read twice counts once. "Drive" is the whole volume, every program.

**Inputs.** llama.cpp b13569 (`llamacpp:h2h`: UD-IQ4_XS GGUF, 65,536-token context, `--load-mode none -fitt 2048`,
`--lazy-mode` at its default `auto`, MTP drafts, `--cache-ram` at its default 8 GiB), six tasks with reasoning off and
on, 3 runs each, then ~33K- and ~62K-token prompts twice (`--prefill 32768,61000`, as in every queue step from
`gguf-faults` on; the GGUF runs before 03:28 asked for 60,000 and got ~61,300). VRAM in use by other apps ~0.95 GB. Before `cold` and `cold2`
the queue read Basalt's 33 GB NVFP4 pack through the file cache (32.0 GiB in 10 s) to push the GGUF out.

| Run | Start | RAM available at start / after load / at the end | Commit free at start / after load / at the end | Page file during the tests |
|---|---|---:|---:|---|
| `faults` (B-339), after L0xRE had read the GGUF | 03:47 | 22.4 / 13.1 / 3.3 GiB | 34.5 / 10.7 / 3.0 GiB | 1,189 → 1,133 MiB |
| `cold`, after the eviction | 04:30 | 22.2 / 13.0 / 2.5 GiB | 34.5 / 10.6 / 2.8 GiB | 1,137 → 1,114 MiB |
| `cold2`, after the eviction and a probe | 05:24 | 23.3 / 14.0 / 3.3 GiB | 34.4 / 10.6 / 2.7 GiB | 1,543 → 1,466 MiB |

**What came off the SSD.**

| Run | Generated tokens | Counted per generated token (files + faults) | Drive, every program, in the tests | Table cached (fresh pages) |
|---|---:|---:|---:|---|
| `faults` | 75,721 | 0.0 + 0.0 KiB | 20.87 GiB (289 KiB a token) | not probed |
| `cold` | 102,011 | 0.0 + 0.0 KiB | 26.45 GiB (272 KiB a token) | not probed |
| `cold2` | 96,474 | 0.0 + 0.0 KiB | 23.98 GiB (261 KiB a token) | 0% after the eviction (05:24); 4% at 05:28; 11% at 05:32; 24% at 05:43; 23% after the run (05:47) |

The eviction and the probe were checked together: right after the eviction 0 of 2,000 table pages were cached (median
93 µs); the same pages probed again answered from RAM, 1,999 of 2,000 (median 4.6 µs). During `cold2`:

- `mapped_files.py` on the server: the table shard **mapped (10.73 GiB), 0.15 GiB of it in the working set**, shard 1
  mapped too (19.11 GiB, none resident), 24.37 GiB private. `--load-mode none` does not stop the mapping: `auto` maps
  tensors over 4 GiB and reads their rows on demand.
- `faults_by_process.py`, 20 s of the reasoning-on tests: the drive read 425 MiB (21.2 MiB/s); llama-server took no hard
  faults; Memory Compression 2.5 MiB, every other process under 0.1 MiB.
- `llama.dll` carries `PrefetchVirtualMemory` and the string "lazy read enabled". A page the memory manager reads for a
  prefetch is charged to no process's faults, which fits what the counters show (inferred; not traced).

So at least ~2.5 GiB of the table came off the SSD during `cold2` (23% of 10.73 GiB), with nothing counted, and `cold`
was cold: its zero counts don't mean nothing was read. **llama.cpp's default fails the no-SSD rule**, as L0xRE's default
does (28 KiB of counted faults a token, B-339): both read the table on demand. The drive's own figure can't stand in for
the counters: the `--lazy-mode off` runs, which hold the table in RAM, read as much (267–366 KiB a token, 04:51 and 05:08).

**Reading results.** ~33K-token prompt: `cold` 2,192 read tok/s (15.0 s to the first token), `cold2` 2,199 (15.0 s);
~62K: 2,194 (28.4 s) and 2,199 (28.4 s). The agent task's 23,400-token prompt: 2,146 and 2,139 read tok/s.

**Writing results.**

| Run | Reasoning | Write / total tok/s (six-task average) | Per task, write tok/s: prose, code, JSON, edit, game, agent |
|---|---|---:|---|
| `cold` | off | 113 / 105 | 72, 118, 115, 130, 118, 126 |
| `cold` | on | 94 / 91 | 73, 84, 93, 117, 94, 105 |
| `cold2` | off | 117 / 110 | 74, 121, 123, 134, 125, 125 |
| `cold2` | on | 96 / 91 | 70, 85, 93, 129, 99, 102 |
| `faults` (B-339) | off / on | 119 / 110, 96 / 94 | |

Every game and agent reply parsed but one `cold2` game with reasoning on that hit its token cap (2 of 3).

**What changed.** `matrix.py` now knows llama.cpp and L0xRE keep the table on the SSD unless started with `--lazy-mode
off`, and a setup whose table is on the SSD by placement fails as "lookup table" even at 0 KiB counted. Seven stored
sessions change: llama.cpp `faults` and `cold` (from "none"), L0xRE `faults` and its 10 GB profile (from "unexplained
reads"), and three from 2026-12-21 (from "not measured"). `matrix.py --selftest` (in `make selftest`) pins eight stored
verdicts, and fails under the old rule. `start.py` refuses `--ssd-guard` for Betelgeuse, llama.cpp and L0xRE: the guard
watches the same counters. `make fit` lists no llama.cpp setup on any machine now; L0xRE with `--lazy-mode off` (103 / 98,
05:08) shows only where 24 GiB of RAM is available, until the run below lands.

**Next** (06:37 above): llama.cpp with `--lazy-mode off --cache-ram 0` passes from 21.5 GiB available; L0xRE that way
pages there.

Files: `console-llamacpp-b13569-cold.log`, `console-llamacpp-b13569-cold2.log`, `probes-cold2.txt`, `cache_probe.py`,
`mapped_files.py`, `faults_by_process.py`, `queue.log`, `volume-watch.tsv` in
[2026-12-21-basalt-010](benchmarks/2026-12-21-basalt-010/).

## 2026-12-22 (04:30): `make strict` live: the chunk picked from free RAM and the step-down both work

**Question.** Since 01:21 (B-328) `make strict` picks its prompt chunk from free RAM at start (16K from 23 GiB available,
8K from 21.5, 4K below) and, when the SSD guard finds Basalt's RAM copy too small for the chunk, starts again with the
next smaller one. The 02:35 try was stopped by the guard arming mid-load (B-332, fixed). Do both work live?

**How to read the numbers.** As at 01:08. "Reads after load" are the server's own file reads from the end of loading to
the end of the tests, from `volume-watch.tsv`'s 5 s samples.

**Inputs.** `start.py strict` as `make strict` runs it (Basalt v0.10.0, Qwen4 STQ 2.5 v3, 262,144 tokens, n-gram table
in RAM, `--vision off`, `--ram-reserve-mib 2048`, the guard on), without `--open`. VRAM in use by other apps ~0.95 GB.

| Run | Start | RAM available | What it did |
|---|---|---:|---|
| `strict-auto-2` | 04:26 | 22.3 GiB | the rule picked 8K; Basalt's free RAM at load 9.0 GiB; the guard armed on the end-of-load line: 4,174 RAM copies cover the 2,257 slots an 8K chunk borrows |
| `strict-retry` | 04:29 | 20.5 GiB (`ballast.py` held 1,824 MiB) | 16K forced first: 2,976 copies for 4,209 slots, so the guard stopped it; `start.py` started again with 8K: 2,721 copies for 2,257, the guard armed |

**Results.**

| Run | ~135K-token prompt, read tok/s (wait) | ~33K, read tok/s (wait) | Write / total tok/s, reasoning off (six-task average) | Per task, write tok/s: prose, code, JSON, edit, game, agent | Reads after load |
|---|---:|---:|---:|---|---:|
| `strict-auto-2`, 8K | 9,332 (14.5 s) | 8,464 (3.9 s) | **661 / 602** | 296, 626, 683, 982, 646, 735 | ~2 MiB |
| `strict-retry`, 16K stopped, then 8K | not run | 8,575 (3.8 s) | not run | not run | ~0.5 MiB |
| 01:08, 8K given by hand (B-323) | 9,349 (14.5 s) | 8,604 (3.8 s) | 661 / 600 | 296, 626, 682, 974, 644, 742 | under 256 MiB (the guard didn't stop) |

Every game and agent reply parsed (3 of 3 each). The page file stayed at 1,136–1,137 MiB. `strict-auto-2` matches the 8K start
given by hand at 01:08 to within 1%. In `strict-retry` the guard stopped the first start at the end of its load and
the second loaded in 11.1 s: ~34 s from the first start to the guard arming on 8K. With the ballast and Basalt both loaded, Windows had 3.2 GiB available.

So B-328's rule and step-down both hold on this PC. Left open: a 16K pick by the rule (from 23 GiB available) and a 4K one
(below 21.5), and the thresholds with more starts.

Files: `console-strict-auto-2.log`, `console-strict-retry.log`, `strict-auto-2-*.json`, `strict-retry-reads.json`,
`games/strict-auto-2/` in [2026-12-21-basalt-010](benchmarks/2026-12-21-basalt-010/).

## 2026-12-22 (04:26): with page faults counted, L0xRE reads ~30 KiB per generated token from the SSD and fails, full card or 10 GB; llama.cpp read nothing, on a warm cache

**Question.** L0xRE and llama.cpp passed the no-SSD check on 2026-12-21 (12:10, B-291 / B-292) and L0xRE again on the
10 GB-card profile (00:54, B-321), when the check counted only a server's own file reads. Pages of a memory-mapped file
come in through hard page faults, which it missed (B-325). Now that sessions count those faults (B-330), do the passes
hold?

**How to read the numbers.** As at 02:14. Reads per generated token = the server's file reads + its hard page faults
× 4 KiB (a lower bound: one fault can bring in more than one page). The drive's own counter (`volume`) counts every
program on the PC and is not part of the verdict.

**Inputs.** `gguf-faults`, three `matrix.py` sessions on the Unsloth UD-IQ4_XS GGUF, 65,536 tokens, six tasks both ways,
reads of ~33K and ~62K tokens:

| Session | Engine and flags | Start | RAM available at start / after load / at the end | VRAM in use by other apps |
|---|---|---|---|---|
| L0xRE, full card | v0.1.8.2, `Low` preset as on 12-21 (`--load-mode none`, `--n-cpu-moe 20`) | 03:28 | 22.7 / 12.4 / 9.6 GiB | 953 MiB |
| llama.cpp, full card | b13569, `--load-mode none -fitt 2048`, q8_0 KV, MTP drafts of 3 | 03:47, right after L0xRE | 22.4 / 13.1 / 3.3 GiB | 953 MiB |
| L0xRE, 10 GB profile | as above, `--n-cpu-moe 32`, VRAM held at 8.5 GiB free (took 7,544 MiB) | 04:03 | 22.2 / 7.1 / 4.5 GiB | 953 MiB + the hold |

**Reading** (read tok/s, wait; higher and shorter are better):

| Session | 23,400-token agent prompt | ~33K tokens | ~62K tokens |
|---|---:|---:|---:|
| L0xRE, full card | 3,338 (7.0 s) | 3,344 (9.9 s) | 3,168 (19.7 s) |
| llama.cpp, full card | 2,161 (10.8 s) | 2,203 (15.0 s) | 2,209 (28.2 s) |
| L0xRE, 10 GB profile | 2,788 (8.4 s) | 2,771 (11.9 s) | not run |

**Writing** (average write / total tok/s over the six tasks; per task with reasoning off: prose, code, JSON, edit, game,
agent):

| Session | Reasoning off | Reasoning on | Per task, off | Then (12-21 / 00:54) |
|---|---:|---:|---|---|
| L0xRE, full card | 94 / 89 | 77 / 74 | 46, 98, 93, 117, 101, 108 | 92 / 87, 79 / 77 |
| llama.cpp, full card | **119 / 110** | 96 / 94 | 74, 122, 127, 139, 125, 127 | 108 / 99, 103 / 99 |
| L0xRE, 10 GB profile | 70 / 66 | 60 / 58 | 37, 73, 72, 85, 74, 80 | 70 / 67, 61 / 59 |

Every game parsed except one of llama.cpp's three with reasoning on.

**The SSD.**

| Session | File reads, KiB per generated token | Hard faults × 4 KiB, per token | Page file during tests | Verdict | Drive read during tests (every program) |
|---|---:|---:|---:|---|---:|
| L0xRE, full card | 0.0 | **28.0** | −57 MiB | **fails** (unexplained reads) | 54.5 GiB |
| llama.cpp, full card | 0.0 | 0.0 | −56 MiB | passes | 20.9 GiB |
| L0xRE, 10 GB profile | 0.9 | **29.3** | +4 MiB | **fails** (unexplained reads) | 65.3 GiB |

Reading long prompts took almost no faults (0.17 and 0.49 KiB per prompt token for L0xRE).

L0xRE's ~28–30 KiB per generated token is about what Basalt reads from its n-gram table on the SSD (22–31 KiB), so these
are most likely the table's rows coming in through the mapping (inferred). Both servers' `--help` (b13569 and L0xRE
v0.1.8.2) say why: `--lazy-mode` defaults to `auto`, "on, but only for tensors larger than 4 GiB", and `on` reads "the
rows of such tensors from disk on demand instead of keeping them resident (requires mmap)". The table is 10.7 GiB.
LANDSCAPE's note that `--load-mode none` without `--lazy-mode` keeps the table in RAM was wrong for these builds.

llama.cpp read nothing, but it ran right after L0xRE on the same file, and its free RAM fell 9.8 GiB during the tests with
no file reads and no hard faults. Pages already in Windows' file cache come in as soft faults, which don't touch the SSD.
So llama.cpp most likely took the table's pages L0xRE had just read (inferred). The 10 GB-profile L0xRE run came after
llama.cpp, but its load (15.1 GiB of RAM) left 7.1 GiB free, too little to keep the cached table, and it faulted as
L0xRE did cold. Under memory pressure the cache shrinks and the reads come back.

So: L0xRE's no-SSD passes (B-291, B-321) don't hold, and on a 10 GB card no measured Qwen4 setup keeps the SSD out.
llama.cpp's pass is a warm-cache pass. `gguf-cold` (queued) reads Basalt's 33 GB pack through the cache first, then runs
llama.cpp cold, then llama.cpp and L0xRE with `--lazy-mode off`, which should read the table once at load and keep it in
RAM (10.7 GiB more at start: about 20 GiB for llama.cpp, 21 for L0xRE on this PC, computed from the RAM taken at load).

The drive read 33.6 GiB more during L0xRE's full-card tests than during llama.cpp's, which took about as long. If all of
that was L0xRE, it read ~440 KiB per generated token, 16 times its fault count: Windows can read several pages around a
faulting page of a mapped file (inferred; the drive counter can't name the program).

Files: `console-l0xre-v0.1.8.2-faults.log`, `console-llamacpp-b13569-faults.log`,
`console-tier-vram8.5-l0xre-ncm32-faults.log`, the server logs and `volume-watch.tsv` in
[2026-12-21-basalt-010](benchmarks/2026-12-21-basalt-010/).

## 2026-12-22 (03:28): Basalt v0.10.0 with reasoning on, run again: AIME 2025 29 of 30, HumanEval 158 of 164 by a fixed grader

**Question.** On 2026-12-21 (17:14, B-305) v0.10.0's AIME run with reasoning on stopped after 13 problems at Basalt's
RAM guard, and HumanEval with reasoning on scored 153 of 164 against v0.7.3's 159 and 157 (158 by the fixed grader, B-337). With the presets' 2,048 MiB
RAM reserve, does the AIME run finish, and is HumanEval really lower?

**How to read the numbers.** Right answers out of the set (higher is better). Write tok/s is the median per problem,
thinking tokens counted. Reasoning on samples (temperature 1.0, top-p 0.95, top-k 20), so one setup moves by a few
problems between runs (B-175).

**Inputs.** `aime-on`: `matrix.py --configs nvfp4:long --runtime basalt-v0.10.0 --engine-args "--ram-reserve-mib 2048"
--evals aime25,humaneval --reasoning on`. NVFP4 pack, 262,144 tokens, nvfp4 KV, 16K prompt chunks, n-gram table on the
SSD. One start at 03:16, 23.1 GiB available (22.5 GiB free), 959 MiB of VRAM in use by other apps, ready in 28 s. AIME
2025 (30 problems, up to 40,960 output tokens), then HumanEval (164, up to 16,384).

**Results.**

| Set | Right | Write tok/s (median per problem) | Tokens; time | Requests refused |
|---|---:|---:|---|---:|
| AIME 2025 | **29 / 30** (v0.7.3 on 2026-12-14: 29) | 546 | 249,203 in 490 s (508 total tok/s) | 0 |
| HumanEval | **158 / 164** by the fixed grader (156 as the run graded it) | 661 | 80,229 in 190 s (422 total tok/s) | 0 |

Free RAM stayed at 6.4–6.5 GB for the whole run. With `serve.py`'s raised reserve (5,376 MiB) the 17:14 run had been
refused at 5,123 MiB free; with 2,048 nothing was. AIME's one miss is problem 17.

**The HumanEval grader failed correct code.** Two of the 8 misses (problems 55 `fib` and 63 `fibfib`) were right. Their
replies end in `if __name__ == "__main__": doctest.testmod()`. The check ran the program as `__main__`, so doctest was
imported, and doctest fails under the sandbox that disables file, process and socket calls ("TypeError: NoneType takes no
arguments"). The reference harness runs the code in fresh globals, where `__name__` is not `"__main__"`. `evals.py` now sets
`__name__` before the model's code, its self-test checks that a reply with that block passes, and `--regrade` re-runs
saved HumanEval answers (B-337). Of every HumanEval miss saved in `docs/benchmarks/`, 3 had such a block and all 3 pass now:
the two above and problem 48 in v0.7.3's second `long` run with reasoning on (2026-12-14, 157 → 158). The other 6 misses
here are the model's own. Four fail a test assertion (91, 103, 120, 145; v0.7.3's runs missed 91, 103 and 145 too), 114
keeps the wrong running minimum (read), and 95 names its parameter `dict` as the dataset's signature does, then calls
`isinstance(x, dict)` on it (read).

**HumanEval with reasoning on, every saved run** (fixed grader): v0.10.0 153 and 158; v0.7.3 `long` 159 and 158, `fast`
155 and 160, `mtp` 157. v0.10.0 sits inside v0.7.3's spread. The 17:14 conclusion that v0.10.0 is lower on this set
doesn't hold.

**SSD.** 22.0 KiB of file reads per generated token, no faults: Basalt's n-gram table ("lookup table"), as in every
NVFP4 run with the table on the SSD.

Files: `console-nvfp4-v0.10.0-aime-on.log`, `server-nvfp4-long_v0.10.0-evals-aime-on.log`,
`evals/*-nvfp4-long_v0.10.0-evals-aime-on-reason-on.jsonl` in [2026-12-21-basalt-010](benchmarks/2026-12-21-basalt-010/).

## 2026-12-22 (03:16): Strata v0.2.37 writes 1.8× and reads 1.6× faster than v0.2.32 at 256K, still a fifth of Basalt's writing, and reads ~29 KiB per generated token from the SSD

**Question.** Strata v0.2.37 (2026-12-21) moved Qwen4 to its `strata-q4-lite` engine and claimed 2.36× writing on a
Windows RTX 5070. How does it do on this 5080 against v0.2.32 (2026-12-15 18:06, B-261), and does it keep the SSD out?

**How to read the numbers.** As at 02:14. Reads per generated token now add the server's file reads and its hard page
faults (4 KiB each, B-330).

**Inputs.** `strata-v0.2.37`: `strata_setup.py --mode long --runtime strata-v0.2.37` (Strata fetched its engine, 0.1.89,
whose files match its signed manifest), then `matrix.py --configs strata:long`: the Balanced-v3 pack, 262,144 tokens,
int8 KV, MTP, as v0.2.32 ran. One start at 02:45, 23.4 GiB available, 0.9 GB of VRAM in use by other apps (v0.2.32:
21.6 GiB, 1.6 GB), load 52 s. The six tasks both ways, reads of 32,971 and 135,185 tokens, MATH-500's first 50 both ways.

**Reading** (read tok/s, wait to the first token):

| Prompt | v0.2.37 | v0.2.32 (B-261) | Basalt v0.10.0 NVFP4 `daily` (2026-12-21 09:50) |
|---|---:|---:|---:|
| 23,400 tokens (agent) | 7,772 (3.0 s) | 4,795 (4.9 s) | 18,435 (1.27 s) |
| 32,971 tokens | 7,755 (4.3 s) | 4,690 (7.0 s) | 19,259 (1.71 s) |
| 135,185 tokens | **7,571 (17.9 s)** | 4,602 (29.4 s) | 19,521 (6.93 s) |

**Writing** (write tok/s):

| Version, reasoning | Prose | Code | JSON | Edit | 3D game | Agent | Average write / total |
|---|---:|---:|---:|---:|---:|---:|---:|
| v0.2.37, off | 111 | 99 | 122 | 125 | 99 | 89 | **107 / 106** |
| v0.2.32, off (B-261) | 59 | 59 | 67 | 55 | 62 | 59 | 60 |
| v0.2.37, on | 93 | 82 | 110 | 132 | 90 | 93 | 100 / 99 |
| Basalt v0.10.0 NVFP4 `daily`, off (09:50) | 241 | 448 | 545 | 786 | 472 | 535 | 511 / 478 |

Every game parsed (3 of 3 both ways).

**Accuracy** (MATH-500, first 50): 44 with reasoning off (v0.2.32: 49), 50 with it on (v0.2.32: 49). Six misses with
reasoning off against one is more than the 1–2 problems two starts usually differ by. Read one by one (03:50): three
wrong final answers (problems 11, 17, 18), two still working at the 4,096-token cap (26, 43), and one reply that
degenerated into a run of zeros (10, 1,006 tokens). The grader is right on all six.

**The SSD.** The server read 4.15 GiB from files during the writing tests, 26.8 KiB per generated token, plus 2.6 KiB
through page faults: **29 KiB, "unexplained reads"**, about what Basalt reads from its n-gram table (30 KiB), so most
likely Strata's table rows (inferred; where it keeps the table isn't documented). Reads of long prompts: 0.1 KiB per
prompt token. The page file shrank 129 MiB. The drive wrote 39.0 GiB during the tests, which is the code-index tool, not
Strata (03:16 entry in the journal).

**What it means.** The release is a real step for Strata here (1.8× writing, 1.6× reading), but Basalt still writes 4.8×
and reads 2.6× faster on this card, and Strata reads from the SSD per token as `daily` does. No change to the presets;
`make strata` stays on v0.2.32 until the presets are next revised.

Data: `console-strata-setup-v0.2.37.log`, `console-strata-v0.2.37.log`, `server-strata-long_v0.2.37.log`, games
`games/snake3d-strata-long_v0.2.37-*`, `evals/math500-strata-long_v0.2.37-*`, `matrix.json` (`strata:long@v0.2.37`).

## 2026-12-22 (02:35): FLYX v0.4.2 answers with reasoning on (MATH-500 50 of 50, against v0.4.1's 0), but long prompts fail in its planner and Windows still pages

**Question.** FLYX v0.4.1 (2026-12-21 12:10) returned no tokens with reasoning on and for prompts of 32K and more, and
made Windows page. v0.4.2 (2026-12-22, "critical paged K/V fixes"): does it answer, how fast, and does it keep the SSD out?

**How to read the numbers.** As at 02:14 (RustingStrata). This session counts the drive but not yet the server's page
faults (B-330 came after it started).

**Inputs.** `flyx3`: `matrix.py --configs flyx:h2h --runtime flyx-v0.4.2`, the UD-IQ4_XS GGUF at 65,536 tokens, its n-gram
table in RAM (`--ple host`), fp8 KV, as v0.4.1 ran. One start at 02:14, 23.3 GiB available, 0.9 GB of VRAM in use by
other apps, load 39 s. The six tasks with reasoning off and on, reads of 3,990, 32,970 and ~58,000 tokens, MATH-500's
first 50 both ways.

**Reading** (read tok/s, wait to the first token): 3,990 tokens at 2,148 (1.9 s; v0.4.1: 1,117); the 23,400-token agent
prompt at 5,963 (3.9 s; v0.4.1: 3,681); 32,970 at 4,014 (8.2 s; v0.4.1: no tokens) once, then failed; ~58,000 failed
(v0.4.1: no tokens). The failures are a server error, `solve_prefill_residency: no feasible plan found for any candidate
shape`: its memory planner found no layout for the prompt.

**Writing** (write tok/s):

| Version, reasoning | Prose | Code | JSON | Edit | 3D game | Agent | Average write / total |
|---|---:|---:|---:|---:|---:|---:|---:|
| v0.4.2, off | 85 | 104 | 132 | 143 | 131 | 118 | **119 / 109** |
| v0.4.1, off (12:10) | 90 | 100 | 120 | 167 | 113 | 118 | 118 / 101 |
| v0.4.1, off (`flyx2`, stopped at 00:58) | 97 | 101 | 132 | 191 | 124 | 131 | 129 / 115 |
| v0.4.2, on | 68 | 82 | 96 | 103 | 101 | failed (planner) | five of six |
| v0.4.1, on (12:10) | 57 | 76 | 92 | 114 | 106 | 97 (1 of 3) | – |

Every game parsed (3 of 3 both ways).

**Accuracy** (MATH-500, first 50): 46 with reasoning off (v0.4.1: 46), **50 with it on** (v0.4.1: 0, every answer empty).

**The SSD.** The server's own reads: 0.1 KiB per generated token. The page file grew 1,504 MiB during the tests (1,526 →
3,030 MiB): **paging, a fail**, as v0.4.1's 1,705. The drive read 7.3 GiB (76 KiB per generated token) and wrote 29.7 GiB
in the tests, every program counted.

**What it means.** v0.4.2 fixes the empty answers with reasoning on, but it still makes Windows page beside the user's
apps, and its planner now refuses prompts of ~32K and more that v0.4.1 answered empty. It writes at about the speed of
llama.cpp (108) and below RustingStrata (151). Not a candidate under the no-SSD rule; watch for a release that fixes the
planner.

Data: `console-flyx-v0.4.2.log`, `server-flyx-h2h_v0.4.2.log`, games `games/snake3d-flyx-h2h_v0.4.2-*`, `evals/math500-flyx-h2h_v0.4.2-*`,
`matrix.json` (`flyx:h2h@v0.4.2`), `queue.log`.

## 2026-12-22 (02:14): RustingStrata v1.8.8, v1.8.7 and v1.8.5: ~150 write tok/s on the GGUF, the fastest GGUF engine that leaves the page file alone, but the drive reads ~500 KiB per generated token

**Question.** RustingStrata v1.8.8 came out on 2026-12-21 and v1.8.7's install had failed in the queue (B-322). Does a
newer version write or read faster than v1.8.5 on this card, and does it keep the SSD out?

**How to read the numbers.** As in the head-to-head of 2026-12-21 12:10: write tok/s per task (median of 3), the average
over the six tasks as write / total tok/s, read tok/s with the wait to the first token. Higher is better, a shorter wait
is better. New here: each session from v1.8.7 on also stores what the whole drive C: read and wrote during the tests
(`disk_in_tests.volume`, `common.volume_io`), beside what the server read itself. The drive figure counts every program;
the server figure misses pages of a mapped file (B-325).

**Inputs.** `rstrata` step: `matrix.py --configs rstrata:h2h` on the Unsloth UD-IQ4_XS GGUF at 65,536 tokens, the
runtime's defaults (serve.py `--stack rstrata`). One start each: v1.8.8 at 01:08 (21.1 GiB available, 1.1 GB of VRAM
in use by other apps), v1.8.7 at 01:31 (24.1 GiB, 0.7 GB), v1.8.5 at 01:55 (24.3 GiB, 0.7 GB). The six tasks with
reasoning off and on, reads of 3,990, 32,971 and 61,298 tokens, MATH-500's first 50 both ways. The user's apps were open;
`codebase-memory-mcp` re-indexed this repo now and then (B-324).

**Reading** (read tok/s, wait to the first token):

| Version | 3,990 tokens | 23,400 (agent, reasoning off) | 32,971 | 61,298 |
|---|---:|---:|---:|---:|
| v1.8.8 | 3,317 (1.2 s) | 2,713 (8.6 s) | 2,924 (11.3 s) | 2,921 (21.0 s) |
| v1.8.7 | 2,510 (1.7 s) | 3,097 (7.6 s) | 3,188 (10.3 s) | 3,091 (19.8 s) |
| v1.8.5 | 3,337 (1.2 s) | 3,001 (7.8 s) | 2,937 (11.2 s) | 3,021 (20.3 s) |
| L0xRE v0.1.8.2 (B-291) | – | – | 3,047 (10.8 s) | 2,983 |
| llama.cpp b13569 (B-292) | – | 2,168 | 2,216 (14.9 s) | 2,222 |

**Writing** (write tok/s):

| Version, reasoning | Prose | Code | JSON | Edit | 3D game | Agent | Average write / total |
|---|---:|---:|---:|---:|---:|---:|---:|
| v1.8.8, off | 122 | 142 | 161 | 173 | 142 | 143 | 147 / 140 |
| v1.8.7, off | 125 | 144 | 167 | 176 | 142 | 151 | **151 / 143** |
| v1.8.5, off | 126 | 144 | 166 | 174 | 145 | 151 | **151 / 144** |
| v1.8.8, on | 112 | 121 | 139 | 145 | 128 | 134 | 130 / 126 |
| v1.8.7, on | 112 | 129 | 132 | 163 | 133 | 139 | 135 / 132 |
| v1.8.5, on | 120 | 135 | 135 | 143 | 130 | 139 | 134 / 130 |
| L0xRE v0.1.8.2, off (B-291) | | | | | | | 92 / 87 |
| llama.cpp b13569, off (B-292) | 68 | 108 | 108 | 126 | 109 | | 108 / 99 |

The three versions write within 3% of each other: v1.8.8 is no faster on Qwen4 (its release notes name nothing for it).
Every game parsed (3 of 3 each).

**Accuracy** (MATH-500, first 50): v1.8.8 49 off, 50 on; v1.8.7 48, 49; v1.8.5 48, 50.

**The SSD.** The server's own read counter showed 0.0 KiB per generated token in all three. The page file grew 432 MiB
in v1.8.8's tests ("paging", a fail), 225 MiB in v1.8.7's and none in v1.8.5's (both under the 256 MiB line, so the old
check passes them). The drive counter disagrees: during the writing tests drive C: read **66.9 GiB (474 KiB per generated
token) under v1.8.7 and 65.5 GiB (521 KiB) under v1.8.5**, and wrote 25.9 and 24.1 GiB. During the reads it read 1.1 and
1.5 GiB (6 and 8 KiB per prompt token). Typeperf during v1.8.8's tests (01:23) showed 11,000–18,000 pages a second coming
in from hard faults (43–73 MB/s), 1.0–3.8 GB of RAM available and RustingStrata's working set at 19.4 GB; at 01:58 under
v1.8.5, 2,200 pages a second with an 18.4 GB working set. No page was written to the page file (`Pages Output/sec` 0), and
no program's own write counter accounts for the 18–26 MiB/s written. Between servers the drive read 5–38 MiB/s
(`volume-watch.tsv`, six samples).

**What it means.** RustingStrata maps the GGUF and, with ~19 GB of it in its working set beside the user's apps, Windows
evicts pages and reads them back from the SSD (inferred: the counters are machine-wide; the hard-fault rate and the
drive's reads move with RustingStrata's run, and its own counter sees none of it). That is weights from the SSD, about
17× Basalt's n-gram-table reads per token, so it fails the no-SSD rule even where the page file stays put; matrix.py
doesn't yet class it so. Speed-wise it is the fastest GGUF engine measured here that doesn't grow the page file
(151 against L0xRE's 92 and llama.cpp's 108 average write tok/s, reasoning off), at under a third of Basalt's. The
same blind spot may hide such reads in L0xRE's and llama.cpp's passes (B-325): they take the same check next. Where the
writes come from is open.

Data: `console-rstrata-v1.8.*.log`, `server-rstrata-h2h_v1.8.*.log`, games `games/snake3d-rstrata-h2h_v1.8.*`, `matrix.json`
(`rstrata:h2h@v1.8.*`), `volume-watch.tsv`, `queue.log`.

## 2026-12-22 (01:08): `make strict` with 8K and 16K prompt chunks at 23.5 GiB available: a 135K prompt read at 9,349 and 11,715 tok/s, writing 661 / 664; which chunk fits follows free RAM

**Question.** At 00:12, 4K chunks kept `make strict` off the SSD but a 135K prompt waited 21 s, and the 16K start at 20.9
GiB available had too few RAM copies. Larger chunks borrow more GPU expert slots; Basalt's RAM copies grow with free RAM.
With more RAM available, do 8K or 16K chunks keep the SSD out, and how much faster do they read?

**How to read the numbers.** As at 00:12. The guard (B-320's arming) compares Basalt's RAM copies with the slots a
chunk borrows at the end of loading and stops the server past 256 MiB of file reads after that.

**Inputs.** `strict-chunks`: `start.py strict` (Basalt's `--open` dropped) with `--prefill 8192`, then `--prefill 16384`;
otherwise as `make strict` (v0.10.0, STQ 2.5 v3, 262,144-token context, `--ple-io ram --vision off
--ram-reserve-mib 2048`). One start each at 01:03 and 01:06, 23.5 and 23.4 GiB available (the FLYX run before them had
been stopped), reads of 32,971 and 135,186 tokens (2 runs), then the six tasks with reasoning off (3 runs). Reasoning on
was not run.

| Chunk | Available at start | Basalt free at load | RAM copies / slots a chunk borrows | Guard |
|---|---:|---:|---:|---|
| 4K (00:06) | 19.8 GiB | 6.7 GiB | 2,426 / 1,352 | on; armed late (B-320) |
| 16K (00:11) | 20.9 GiB | 7.6 GiB | 3,303 / 4,210 | stopped the server |
| 8K | 23.5 GiB | – | 4,174 / 2,257 | on, didn't stop |
| 16K | 23.4 GiB | 10.0 GiB | 5,944 / 4,209 | on, didn't stop |

**Reading** (read tok/s, wait to the first token):

| Prompt | 4K (00:06) | 8K | 16K | NVFP4 `daily` (09:50, table on the SSD) |
|---|---:|---:|---:|---:|
| 23,400 tokens (agent task) | 5,556 (4.2 s, reasoning on) | 8,598 (2.7 s) | 10,121 (2.3 s) | 18,435 (1.27 s) |
| 32,971 tokens | 5,694 (5.8 s) | 8,604 (3.8 s) | 10,520 (3.1 s) | 19,259 (1.71 s) |
| 135,186 tokens | 6,366 (21.2 s) | 9,349 (14.5 s) | **11,715 (11.5 s)** | 19,521 (6.93 s) |

**Writing, reasoning off** (write tok/s):

| Chunk | Prose | Code | JSON | Edit | 3D game | Agent | Average write / total |
|---|---:|---:|---:|---:|---:|---:|---:|
| 4K (00:06) | 288 | 611 | 664 | 949 | 626 | refused | 627 over five |
| 8K | 296 | 626 | 682 | 974 | 644 | 742 | **661 / 600** |
| 16K | 296 | 627 | 684 | 977 | 646 | 757 | **664 / 608** |
| NVFP4 `daily` (09:50) | 241 | 448 | 545 | 786 | 472 | 535 | 511 / 478 |

The chunk doesn't change writing (8K and 16K within 1%); total tok/s rises with it because the agent task reads faster.
Neither start refused a request: Basalt had 10.0 GiB free at load at 16K against 6.7 at 00:06's 4K start.

**What it means.** With ~23.5 GiB available, `make strict` with 16K chunks writes 30% faster than `daily` and reads a
135K prompt in 11.5 s against `daily`'s 6.9 s, with no SSD reads. The chunk that fits follows free RAM (measured: 16K
failed at 20.9 GiB and passed at 23.4; 4K passed at 19.8). Computed, roughly, from two starts' logs (~950 copies per GiB of
Basalt's RAM budget; the budget was 2.61 GiB at 19.8 GiB available and 3.43 at 20.9): 16K needs ~22 GiB available, 8K
~19.5, 4K ~18. `make strict` should pick
its chunk from free RAM at start, as `serve.py` already does for NVFP4. Since 01:21 it does (B-328), more cautiously than
this estimate (16K from 23 GiB, 8K from 21.5) because starts at the same free RAM differ by 1,000–2,000 copies, and it
starts again with a smaller chunk when the guard finds one doesn't fit.

Data: `console-strict-c8192.log`, `console-strict-c16384.log`, `strict-c8192-*.json`, `strict-c16384-*.json`, `queue.log`, the 16K start's games `games/snake3d-strict-c16384-run*.py` (the 8K start's were written to the same names and overwritten; `queue.py` now gives each start its own folder).

## 2026-12-22 (00:54): Qwen4 on a 10 GB card (memory held): L0xRE keeps the SSD out at 70 write tok/s with `--n-cpu-moe 32`; llama.cpp pages

**Question.** On a 10 GB card beside a desktop (8.5 GiB of VRAM free) with 32 GB of RAM, does any Qwen4 setup run
without the SSD? Basalt needs an RTX 50, so an RTX 3080 has only the GGUF engines. B-316's first try was invalid:
llama.cpp's `--fit` didn't see the VRAM hold.

**How to read the numbers.** As at 00:12. These are this RTX 5080 with VRAM held by `vram_ballast.py`, not a 3080: a
3080 computes slower, so its speeds would be lower (not measured). The no-SSD verdict covers file reads per generated
token and page-file growth during the tests.

**Inputs.** UD-IQ4_XS GGUF, 64K context, `--load-mode none`, one start each. Each engine's GPU share was set by hand
from the file's tensor table (`gguf_layers.py`, B-318): `--n-cpu-moe 32` keeps layers 0–31's experts in RAM (13.0 GiB)
and 6.10 GiB of weights on the card. llama.cpp b13569: `--fit off -ngl all --n-cpu-moe 32`, q8_0 KV, MTP drafts of 3;
8,469 MiB of VRAM free under the hold, 21.1 GiB of RAM available at start. L0xRE v0.1.8.2 (its sm_120 build): its
`qwen4-512k` profile, DFlash2 drafter, `--n-cpu-moe 32`; 8,477 MiB free, 23.3 GiB available. `matrix.py`'s new check
(B-317) read the servers' dedicated VRAM after load: llama.cpp 7,953 MiB, L0xRE 7,544, both under the free figure.
Shared GPU memory 14,040 and 14,460 MiB: the experts kept in page-locked RAM (inferred from the 13.0 GiB).

| | Prose | Code | JSON | Edit | 3D game | Agent | Average write / total, off | On | 32K read |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| L0xRE, 10 GB profile | 37 | 73 | 72 | 85 | 73 | 80 | **70 / 67** | 61 / 59 | 2,782 (11.9 s) |
| L0xRE, full card (12:10) | 44 | 95 | 86 | 121 | 99 | 107 | 92 / 87 | 79 / 77 | 3,047 (10.8 s) |
| llama.cpp, 10 GB profile | 52 | 87 | 106 | 110 | 94 | 99 | 91 / 85 | 73 / 70 | 1,824 (18.1 s) |
| llama.cpp, full card (12:10) | 68 | 108 | 108 | 126 | 109 | 131 | 108 / 99 | 103 / 99 | 2,216 (14.9 s) |

Write tok/s per task with reasoning off; every game parsed (6 of 6 per engine).

**No-SSD verdicts.** L0xRE: 0.9 KiB of file reads per generated token, the page file didn't grow: passes. llama.cpp:
0.0 KiB of file reads, but the page file grew 1,200 MiB during the tests (582 to 1,782 MiB) and available RAM fell from
5.4 GiB after load to 2.8 GiB: fails ("paging"). Computed: llama.cpp keeps the n-gram table (10.7 GiB) in RAM beside the
13.0 GiB of experts, more than the 21.6 GiB a 32 GB PC has available.

**An open question about both passes (B-325).** The read counter is the server's own file reads. Pages of a
memory-mapped file come in through page faults, which it doesn't count. At full memory llama.cpp took 10.0 GiB of RAM at
load and 19.7 GiB by the end of its run, L0xRE 8.3 and 13.0; L0xRE's 8.1 GiB of experts in RAM leaves no room at load
for a 10.7 GiB table. That fits the table being mapped and read from the SSD as tokens touch it (a guess, not
measured). A whole-disk read counter (`IOCTL_DISK_PERFORMANCE`, readable without admin) counts those reads; it goes into
`matrix.py`, and L0xRE and llama.cpp run again on a quiet machine. Until then their passes stand as measured, with this
caveat.

So for an RTX 3080 10 GB with 32 GB of RAM, the one Qwen4 setup measured to pass is L0xRE with `--n-cpu-moe 32` (its
sm_86 build, which `install.py` now picks on a 3080; that build is not tested here). With 16 GB of RAM nothing passes:
L0xRE took 17.8 GiB here by the end of its run.

Data: `console-tier-vram8.5-llamacpp-ncm32.log`, `console-tier-vram8.5-l0xre-ncm32.log`, their `server-*.log`, `matrix.json`.

## 2026-12-22 (00:12): `make strict` live: no SSD reads, a 135K prompt read at 6,366 tok/s, one request refused at Basalt's RAM floor; the guard stops a 16K-chunk start

**Question.** `make strict` (20:04's 4K-chunk setup plus `scripts/ssd_guard.py`) had run only as a dry run. Run as a
person runs it, does it keep the SSD out and write as fast, and does the guard stop a start that would read the SSD?

**How to read the numbers.** As at 20:04: write tok/s = (output tokens − 1) ÷ seconds from the first to the last output
token; total tok/s = output tokens ÷ the whole request; read tok/s = prompt tokens ÷ seconds to the first output token,
with that wait beside it. Higher is better, except the wait. Each figure is the median of 3 runs (reads: 2).

**Inputs.** `start.py strict` through the queue's `strict-live` step, with Basalt's `--open` dropped so no browser tab
opened; everything else as `make strict`: Basalt v0.10.0, `basalt-stq-2.5-v3`, `long` (262,144-token context, NVFP4 KV,
DFlash2 drafts of 8), `--ram-reserve-mib 2048 --ple-io ram --prefill 4096 --vision off`. `bench.py` against it: the six
tasks with reasoning off, then on, then reads of 32,971 and 135,185 tokens. One start at 00:06, 19.8 GiB available
(Windows), ~1.9 GB of VRAM in use by other apps (`doctor.py`, 23:58). Basalt saw 6.7 GiB free at load: every expert
placed (`cuda0=11.8GiB ram=2.7GiB`, 0.0 GiB on the SSD), 2,426 of the 3,269 lendable slots with a RAM copy, 1,352
borrowed per prompt chunk. Then a second start with `--prefill 16384` added (20.9 GiB available, 00:11), which the guard
should stop. The earlier 4K-chunk start is 20:04's (18.7 GiB available, 0.7 GB of VRAM in use).

**SSD.** The server processes had read 26,711.2 MiB at 00:07:17 (the load: the pack and the table) and 26,712 MiB when
the run ended at 00:11: about 1 MiB across every test, 135K prompt included. The no-SSD rule holds.

**Reading** (read tok/s, wait to the first token in brackets):

| Prompt size | `make strict`, live | 20:04, 4K chunks | NVFP4 `daily` (09:50, table on the SSD) |
|---|---:|---:|---:|
| 23,399 tokens (agent task, reasoning on) | 5,556 (4.2 s) | 5,740 (4.1 s) | 18,435 (1.27 s) |
| 32,971 tokens | 5,694 (5.8 s) | 6,128 (5.4 s) | 19,259 (1.71 s) |
| 135,185 tokens | **6,366 (21.2 s)** | 6,574 (20.6 s) | 19,521 (6.93 s) |

**Writing** (write tok/s):

| | Prose | Code | JSON | Edit | 3D game | Agent | Average write / total |
|---|---:|---:|---:|---:|---:|---:|---:|
| Reasoning off, live | 288 | 611 | 664 | 949 | 626 | refused | 627 over five tasks |
| Reasoning off, 20:04 | 293 | 619 | 679 | 962 | 640 | 716 | 652 / 519 (639 over the same five) |
| Reasoning on, live | 298 | 393 | 560 | 691 | 455 | 428 | **471 / 441** |
| Reasoning on, 20:04 | 303 | 406 | 626 | 717 | 450 | 485 | 498 / 464 |

Writing is within 2% of 20:04 with reasoning off and 5% below with reasoning on (JSON −10%, agent −12%, one start each;
the desktop held ~1.2 GB more VRAM tonight). Every game parsed (6 of 6), every agent answer with reasoning on parsed (3 of 3).

**The refusal.** The agent task's first request with reasoning off (00:07:18, a minute after load) was stopped: "RAM
critical (935 MiB free < 1024 MiB hard floor): request stopped; other programs took 2365 MiB since the engine was ready".
`bench.py` then leaves that task out. The same 23,399-token prompt passed three times with reasoning on two minutes
later. Nothing else was started then; Basalt's lend region (2.61 GiB, page-locked) finished filling at 00:06:32, after
the server first answered, and may be what it counted as other programs (a guess). Its log warns "RAM low: 1.6–1.9 GiB
free < 2048 MiB guard" for the rest of the run. 20:04's 4K start was refused once the same way. So with ~19–20 GiB
available, `make strict` runs ~1–2 GiB above Basalt's floor and refuses a request now and then; sending it again works.

**The guard.** With 16K chunks Basalt saw too little RAM to copy what a chunk borrows, and the guard stopped the server
at 00:12:15, 42 s after the start: "only 3303 of the 4210 expert slots a prompt chunk borrows have a copy in RAM; every
prompt would re-read the rest from the SSD". Loading had ended at 00:11:50, and two 32K prompts ran before the stop
(10,413 read tok/s, 3.17 s: 16K chunks read 1.8× faster than 4K); their reads of the uncopied slots weren't measured,
as the counters left with the stopped process. The guard waited for 10 s without a single file read; in the 4K start
that took 2–3.5 minutes after load, as Basalt reads ~100 KB now and then while busy. A server that reads all the time
would never have armed it. Fixed the same night (BIBLE B-320): the guard now arms when Basalt logs its prompt slots at
the end of loading, or once reads fall under 64 MiB in 10 s, or 120 s after the API first answers.
`ssd_guard.py --simulate` runs it against three fake servers: it stops the one that loads, rests, then reads 40 MiB/s
(23 s) and the one that reads 30 MiB/s from the start (40 s; the old code never stopped it), and leaves the one that
reads 100 KB every 3 s.

Data: `strict-live-off.json`, `strict-live-on.json`, `strict-live-reads.json`, `console-strict-live.log`,
`console-strict-live-c16384.log`, `queue.log` (in [2026-12-21-basalt-010](benchmarks/2026-12-21-basalt-010/)).

## 2026-12-21 (20:04): STQ 2.5 v3 with the table in RAM and 4K or 2K prompt chunks writes 652 tok/s without the SSD, in 2 starts of 3

**Question.** At 10:42 STQ 2.5 v3 with the n-gram table in RAM passed the no-SSD check in one start of two, short by ~50
expert slots in the other: each 8K prompt chunk borrows 2,257 GPU expert slots and restores them from Basalt's RAM copy,
or from the model file where it has none. Smaller chunks borrow fewer slots. Do 4K or 2K chunks make the pass reliable,
and what do they cost in reading?

**How to read the numbers.** Write tok/s = (output tokens − 1) ÷ seconds from the first to the last output token; total
tok/s = output tokens ÷ the whole request, reading included; read tok/s = prompt tokens ÷ seconds to the first output
token, with that wait beside it. Higher is better, except the wait. The average is the plain mean over the six tasks of
each task's median of 3 runs. "Read per generated token" is what the server process read from files during the
generation tests divided by the tokens it wrote (under 4 KiB passes); reads during the long prompts are counted apart.

**Inputs.** Basalt v0.10.0, pack `basalt-stq-2.5-v3` (26.50 GB), mode `long`: context window 262,144 tokens, NVFP4 KV,
DFlash2 drafts of 8, `--ple-io ram` (the 10.73 GiB table locked in RAM). One start each, 19:45–20:04: `--prefill 4096`;
`--prefill 2048`; `--prefill 2048 --vision off`. Windows' available RAM as each session recorded it at start: 18.7, 21.1
and 18.4 GiB (`queue.log`'s check a minute earlier: 20.4, 19.3, 20.8); 702, 740 and 848 MiB of VRAM in use by other apps.
Every expert sat on the card in every start (`cuda0=11.8GiB`, 0.0 GiB on the SSD at load). Tasks as at 09:50; reads of
32,970 and 135,184 tokens. The 8K figures are 10:42's (four starts, ~1.6 GB of VRAM in use by other apps); NVFP4 is
09:50's (table on the SSD).

**Reading** (read tok/s, wait to the first token in brackets; reasoning off for the agent task):

| Prompt size | 8K chunks (10:42, table in RAM, start 2) | 4K chunks | 2K chunks | 2K, vision off | NVFP4 (09:50) |
|---|---:|---:|---:|---:|---:|
| 23,400 tokens (agent task) | 7,658 | 5,740 (4.1 s) | 3,570 (6.6 s) | 3,571 (6.6 s) | 18,435 (1.27 s) |
| 32,970 tokens | 8,618 (3.83 s) | 6,128 (5.4 s); the 2nd run refused | 4,058 (8.1 s) | refused | 19,259 (1.71 s) |
| 135,184 tokens | 9,303 (14.53 s) | 6,574 (20.6 s) | 4,310 (31.4 s) | 4,207 (32.1 s) | **19,521 (6.93 s)** |

Halving the chunk costs about a third of the reading speed each time: a 135K prompt waits 20.6 s at 4K and 32 s at 2K,
against 14.5 s at 8K and 6.9 s for NVFP4. "Refused": Basalt's 1,024 MiB hard floor stopped the request ("RAM critical
(1018 MiB free < 1024 MiB hard floor) ... other programs took 1334 MiB since the engine was ready"; with vision off 970
MiB free after other programs took 2,678 MiB). With the table locked in RAM the server runs ~2 GiB above that floor: the
4K start's log warns "RAM low: 1717–1978 MiB free < 2048 MiB guard" throughout.

**Writing, reasoning off** (write tok/s; average write / total):

| | Prose | Code | JSON | Edit | 3D game | Agent | **Average** |
|---|---:|---:|---:|---:|---:|---:|---:|
| 4K chunks | 293 | 619 | 679 | 962 | 640 | 716 | **652 / 519** |
| 2K chunks | 293 | 621 | 678 | 972 | 635 | 722 | **653 / 570** |
| 2K, vision off | 293 | 621 | 676 | 964 | 638 | 716 | **651 / 569** |
| 8K chunks (10:42, median of 4) | 263 | 557 | 607 | 873 | 574 | 670 | 590 / 538 |
| NVFP4 (09:50) | 241 | 448 | 545 | 786 | 472 | 535 | 511 / 478 |

**Writing, reasoning on:** 4K 498 / 464, 2K 504 / 419, 2K vision off 507 / 459 (8K: 472 / 429; NVFP4 380 / 364). Per task
with 4K chunks: 303, 406, 626, 717, 450, 485. Every game parsed (18 of 18); 7 of 9 agent answers with reasoning on parsed.

The chunk size doesn't change writing (the three starts are within 1%). All three write ~10% faster than the four 8K
starts on every task (587–626 there); that is not explained (a guess: those starts had ~1.6 GB of VRAM in use by other
apps against 0.7–0.85 GB here, so the desktop was busier). The 4K start's lower total comes from its edit and game
answers waiting 0.43–0.50 s for their first token against 0.03–0.04 s in the other two (not explained).

**SSD.**

| Start | Windows available at start | Basalt's free at load | experts with a RAM copy | slots a chunk borrows | read per generated token | read during the long prompts | verdict |
|---|---:|---:|---:|---:|---:|---:|---|
| 4K | 18.7 GiB | 6.2 GiB | 1,897 (2.13 GiB) | 1,352 (1.24 GiB) | **0.0 KiB** | 0.0 GiB | **none: passes** |
| 2K | 21.1 GiB | 4.4 GiB | **0** (0.37 GiB of pin room) | 899 (0.82 GiB) | 598.2 KiB (58.0 GiB in all) | 148.5 GiB (463 KiB a prompt token) | **weights** |
| 2K, vision off | 18.4 GiB | 7.6 GiB | 2,816 (2.96 GiB) | 899 (0.82 GiB) | **0.0 KiB** | 0.0 GiB | **none: passes** |

**Why.** The pass needs Basalt's RAM copy to cover the slots one chunk borrows. Smaller chunks borrow fewer (1,352 at 4K,
899 at 2K, against 2,257 at 8K), but the 2K start with vision on kept no copy at all: Basalt saw only 4.4 GiB free at
load, left 0.37 GiB of room to pin, and copied nothing, so every borrowed slot came back from the model file, 58 GiB over
the tests and 148 GiB over the two long reads. Windows' available RAM at start did not predict Basalt's own figure: the
failing start had the most (21.1 GiB). Not explained; a guess is that other programs' use moved in the seconds between
the record and Basalt's load.

**Decision.** With 4K chunks, or 2K with vision off, STQ 2.5 v3 is the fastest setup measured that keeps the SSD out:
651–652 average write tok/s with reasoning off and ~500 with it on, 2.2× Muse Glimmer STQ 2.5 (297) and 7× L0xRE (92).
It reads long prompts at a third of NVFP4's speed (135K: 20.6 s at 4K). It is not reliable: one start in three read 206
GiB of experts from the SSD, and two of the three refused a 32K read once other programs took 1.3–2.7 GiB. Not adopted as
a preset. A preset would need a guard that stops the server when its RAM copy doesn't cover the borrowed slots
(`matrix.py` already parses both from the engine log); built after the queue, since the queue runs `serve.py`.
`make fit ARGS='--machines'` credits the 4K start to the 5090 row only: it started with 15.2 GiB of VRAM free, more than
this PC's light-desktop row (14.8). Raw data: [benchmarks/2026-12-21-basalt-010/](benchmarks/2026-12-21-basalt-010/).

## 2026-12-21 (19:45): on a 10 GB-class card only Inkling 2 Mini loads (122 write tok/s at 64K, no SSD); Muse needs more VRAM

**Question.** At 16:04 none of the small models loaded with 8.5 GiB of VRAM free at their usual context. Do they at a
context such a card can hold (`tiers-small`)?

**How to read the numbers.** As at 19:20. **Inputs.** Basalt v0.10.0 (Inkling, `--max-context 65536`) and main f4f4a07
(Muse, `--max-context 40960`; STQ 2.5 also `--spec 0`), VRAM held at 8,476 MiB free, alone and with RAM held at 7 GiB
available; one start each, 19:20–19:45; the six tasks off and on and a 25,875-token read.

**Results.**

| Model | 8.5 GiB VRAM | 8.5 GiB VRAM and 7 GiB RAM |
|---|---|---|
| Inkling 2 Mini, 64K | **ran**: 122 / 106 average write / total tok/s off (prose 114 to agent 143), 111 / 110 on; 25,875 tokens at 7,219 read tok/s (3.6 s); 14.1 GiB of experts in RAM (19.0 GiB available at start); 0.1 KiB a token, page file +49 MiB: **passes** | did not load: "RAM ran out loading (815 MiB free)" |
| Muse STQ 3.0, 40K | did not load: "--max-context 40960 needs 2460 MiB, 1058 MiB available" | did not load: RAM ran out (515 MiB free) |
| Muse STQ 2.5, 40K, `--spec 0` | did not load: needs 2,136 MiB, 570 available | did not load: RAM ran out (390 MiB free) |

**Decision.** Muse Glimmer needs a 16 GB card. Inkling 2 Mini runs without the SSD on a card with ~8.5 GiB free if the
PC has ~19 GiB of RAM available, at about half its speed with the whole 16 GB (236 → 122 write tok/s off). Basalt needs an
RTX 50 card, so this credits a 12 GB RTX 5070, not a 3080: `make fit ARGS='--machines'` has a 5070 row now. For a 3080
the GGUF engines are the candidates (`tiers-gguf`, next).

## 2026-12-21 (19:20): smaller models keep the SSD out on this PC: Muse Glimmer STQ 2.5 writes 297 tok/s, Inkling 2 Mini 236 (Qwen4 under the same rule: 92)

**Question.** No Qwen4 setup has passed the strict no-SSD rule faster than L0xRE's 92 write tok/s. Do smaller models
that fit this card whole or nearly do better, and do they answer as well? (The first attempt at 14:25 stopped at start:
`serve.py` passed them Qwen4's `--ple-io`, [B-297](BIBLE.md).)

**How to read the numbers.** As at 16:04: write tok/s = (output tokens − 1) ÷ seconds from the first to the last output
token, total tok/s = output tokens ÷ the whole request, read tok/s = prompt tokens ÷ seconds to the first output token,
that wait beside it; higher is better except the wait. Averages are the mean over the six tasks of each task's median (3
runs). "No SSD": under 4 KiB of file reads per generated token and under 256 MiB added to the page file. Each model
counts tokens its own way: the 32,970- and 135,185-token Qwen4 prompts are 25,877 and 106,455 tokens for Inkling, 26,014
and 106,593 for Muse.

**Inputs.** One start each, the user's apps open, 17:15–19:20.
- **Inkling 2 Mini** (Thinking Machines; Basalt's NVFP4-MX8 pack, 19.6 GB, KLD 0.00297): Basalt v0.10.0, 262,144-token
  context, nvfp4 KV, its drafter; 19.9 GiB of RAM available, 1.1 GB of VRAM in use. Basalt placed 6.6 GiB on the card and
  10.4 GiB of experts in RAM (6.7 GiB available after load).
- **Muse Glimmer 1.5 30B STQ 3.0** (Meta, dense; 14.9 GB, KLD 0.0638): Basalt main f4f4a07, 163,840 tokens, int8 KV,
  `--spec 0` (no drafter: with it the pack doesn't fit); 19.7 GiB, 1.0 GB. All 10.5 GiB of weights on the card.
- **Muse Glimmer 1.5 30B STQ 2.5** (13.3 GB, KLD 0.1201): Basalt main f4f4a07, 135,168 tokens, int8 KV, its DFlash 2
  drafter, `--vram-reserve-mib 700`; 19.1 GiB, 1.1 GB. All 10.7 GiB on the card; it took 3.0 GiB of RAM at load, 4.6 by the end.

Tasks as at 09:50; MATH-500 and HumanEval are their first 50 problems. Qwen4 NVFP4's figures are 09:50's and 17:14's.

**Reading.**

| Model | ~26K-token prompt | ~106K-token prompt |
|---|---:|---:|
| Inkling 2 Mini | 8,041 read tok/s (3.2 s) | 6,617 (16.1 s) |
| Muse STQ 3.0 | 2,595 (10.0 s) | 2,122 (50.2 s) |
| Muse STQ 2.5 | 2,562 (10.2 s) | 2,097 (50.8 s) |
| *Qwen4 NVFP4, table on the SSD (32,970 / 135,185 tokens)* | *19,259 (1.7 s)* | *19,521 (6.9 s)* |

**Writing** (average write / total tok/s; per task write tok/s: prose, code, JSON, edit, game, agent):

| Model | reasoning off | per task, off | reasoning on | per task, on | drafts accepted, off |
|---|---:|---|---:|---|---|
| Muse STQ 2.5 | **297 / 258** | 124, 275, 353, 428, 293, 307 | 209 / 201 | 127, 188, 258, 277, 199, 208 | 11–59% |
| Inkling 2 Mini | 236 / 227 | 166, 233, 266, 252, 239, 262 | **239 / 234** | 152, 239, 243, 279, 233, 291 | 38–90% |
| Muse STQ 3.0 | 69 / 65 | 70, 69, 69, 69, 68, 66 | 68 / 66 | 69, 68, 69, 68, 67, 65 | no drafter |
| *Qwen4 NVFP4 (table on the SSD)* | *511 / 478* | *241, 448, 545, 786, 472, 535* | *380 / 364* | | |
| *Qwen4, best with no SSD at all: L0xRE* | *92 / 87* | | *79 / 77* | | |

Every game parsed except one of Inkling's three with reasoning off. Muse STQ 3.0 writes the same ~69 tok/s on every task:
a dense 30B with no drafter reads all its weights for each token (inferred: memory-bound, 16:04). Its drafter takes STQ 2.5 to 124–428.

**Accuracy** (first 50 problems; one start, so a problem or two is noise):

| Model | MATH-500 off / on | HumanEval off / on |
|---|---:|---:|
| Inkling 2 Mini | 49 / 50 | 48 / 50 |
| Muse STQ 3.0 | 48 / 49 | 50 / 50 |
| Muse STQ 2.5 | 49 / 49 | 49 / 49 |
| *Qwen4 NVFP4, v0.10.0 (17:14, the same 50 of the full runs)* | *47 / 50* | *49 / 50* |

All four are at the ceiling of these 50 problems; they don't separate the models. Artificial Analysis rates the
full-precision models Muse 31, Qwen4 24, Inkling 19 (config/pins.json), on harder sets than these.

**SSD and memory.** All three read 0.0 KiB from files per generated token; the page file shrank (−42 to −147 MiB): **all
pass**. Inkling leaves the desktop 6.7 GiB after load and 5.6 at the end; the Muse packs 14.5–15.6 GiB at the end.

**The tier table** (`make fit ARGS='--machines'`, strict) now has, for this PC, Muse STQ 2.5 (297 / 258), Inkling 2
Mini (236 / 227), L0xRE (92 / 87) and Muse STQ 3.0 (69 / 66); for a 5080 with 16 GB of RAM, Muse STQ 2.5 and 3.0. STQ
3.0 was measured with 7 GiB of RAM held (16:04); STQ 2.5 is credited there by the RAM it took (4.6 GiB, plus 2 GiB: 6.6 needed), not
by a held run. A busy desktop and the 3080 rows have nothing yet (`tiers-small`, `tiers-gguf` are running).

**Decision.** For the strict rule on this PC, the fastest setups are now other models: Muse Glimmer STQ 2.5 writes
3.2× and Inkling 2 Mini 2.6× as fast as the best strict Qwen4 setup, both read nothing from the SSD, and both score as
Qwen4 does on these sets. Qwen4 NVFP4 with its table read from the SSD remains 1.7–2.2× faster again and reads long
prompts 3–9× faster. Which way to go is the open no-SSD question (ROADMAP phase 4). Raw data:
[benchmarks/2026-12-21-basalt-010/](benchmarks/2026-12-21-basalt-010/) (`console-inkling.log`, `console-muse3.log`,
`console-muse25.log`, `evals/`).

## 2026-12-21 (17:14): Basalt v0.10.0 becomes `daily`: 40 of 40 games without a loop, same accuracy

**Question.** v0.10.0 writes 11% faster than v0.8.0 (09:50). Before `make daily` starts it: does it loop on the game
(v0.8.0 repeated itself to the token limit in 1 game of 3, 2026-12-15), and does it answer as many problems right as the
versions before it?

**How to read the numbers.** Right answers out of each set (higher is better); write tok/s as at 09:50. With reasoning off
the model answers greedily (the same every time); with it on it samples, so one run of HumanEval or AIME moves by a few
problems between runs. The sets are public and likely in the training data: they compare setups, not models.

**Inputs.** Basalt v0.10.0, NVFP4, `long` (256K context, nvfp4 KV, 16K prompt chunks), the user's apps open. Loops: the 3D
Snake game 40 times, reasoning off, 16:34–16:38, 22.5 GiB of RAM available, 1.6 GB of VRAM in use. Accuracy:
HumanEval (164), MATH-500 (500), AIME 2025 (30), reasoning off then on, 16:38–17:14, 22.7 GiB available, 1.5 GB of VRAM
in use, `serve.py`'s raised RAM reserve (5,376 MiB at that much free RAM). Compared with v0.7.3's full sets on 2026-12-14
04:40–08:05 (same pack and mode, older driver).

**Loops.** All 40 games ended on their own and parsed: 1,918–2,872 tokens each, none at the cap, 439–528 write tok/s
(median 492).

**Accuracy.**

| Set | v0.10.0, reasoning off | v0.7.3, off (2026-12-14) | v0.10.0, reasoning on | v0.7.3, on (2026-12-14) |
|---|---:|---:|---:|---:|
| HumanEval | 152 / 164 (92.7%) | 152 / 164 | 153 / 164 (93.3%) | 159, 157 (two runs) |
| MATH-500 | **472 / 500 (94.4%)** | 467 / 500 (93.4%) | **498 / 500 (99.6%)** | 495 / 500 |
| AIME 2025 | 12 / 30 | 12 / 30 | 13 of the first 13; then Basalt's RAM guard stopped it | 29 / 30 |

Write speeds while answering (median per problem, write tok/s): HumanEval 752 off / 611 on, MATH-500 595 / 629, AIME
568 / 509. Reasoning off, 9 MATH-500 and 2 AIME answers hit the length cap; none with it on.

HumanEval with reasoning on is the one set below v0.7.3: 11 misses against 5 and 7. The six v0.10.0 alone missed are the
model's own errors, read one by one (#120 returns the top k unsorted, #91 counts sentences starting with the letter "I"
rather than the word, #118 indexes past the end, #103 floors where the task rounds, #108 and #62 misread the task); v0.7.3's
two runs shared only one miss besides #145, so the set moves a lot between runs. A second run is queued (`aime-on`).

AIME with reasoning on stopped at problem 13: "RAM low (5123 MiB free < 5376 MiB guard) ... other programs took 1567 MiB
since the engine was ready". That is `serve.py`'s benchmark setting (it raises Basalt's RAM reserve, which is also its
guard, when much RAM is free; [B-263](BIBLE.md)); the presets keep Basalt's 2,048. `aime-on` runs the 30 again that way.

**Decision.** `make daily` and `make low-ram` start v0.10.0 (`scripts/start.py`, `make install`); `million` stays on
v0.8.0 until v0.10.0 has run at 1M tokens here; `stable` stays v0.7.3; `serve.py`'s default stays v0.7.3 so the
benchmark baseline doesn't move. Raw data: [benchmarks/2026-12-21-basalt-010/](benchmarks/2026-12-21-basalt-010/)
(`console-nvfp4-v0.10.0-loops.log`, `console-nvfp4-v0.10.0-evals.log`, `evals/`).

## 2026-12-21 (16:34): STQ 4.0 writes 2–9% slower than NVFP4 and reads 2.3–2.6× slower; the n-gram table in RAM costs NVFP4 half its writing and puts experts on the SSD

**Question.** Basalt's STQ 4.0 pack is more faithful to the full model than NVFP4 (KLD 0.0628 against 0.0721, Basalt's
precision page) with 1.7 GiB fewer bytes of experts. Is it as fast? And in full runs, what does keeping the n-gram table
in RAM (`--ple-io ram`, so the SSD sees no table reads) cost each pack?

**How to read the numbers.** As at 16:04: write tok/s = (output tokens − 1) ÷ seconds from the first to the last output
token; total tok/s = output tokens ÷ the whole request; read tok/s = prompt tokens ÷ seconds to the first output token,
that wait beside it. Higher is better, except the wait. Averages are the mean over the six tasks of each task's median
(3 runs).

**Inputs.** Basalt v0.10.0, 256K context, nvfp4 KV, 8K prompt chunks for STQ 4.0 (16K for NVFP4 with the table in RAM,
from `serve.py`'s rule), the user's apps open, 16:04–16:34. STQ 4.0 as `serve.py` starts it (the table read from the
SSD): two starts, 22.1 and 22.4 GiB of RAM available, 1.6–1.8 GB of VRAM in use at start. With the table in RAM: one start
each, NVFP4 at 21.5 GiB / 0.7 GB, STQ 4.0 at 22.8 GiB / 0.8 GB. NVFP4 with the table on the SSD is 09:50's three starts
(19.7–20.3 GiB). Tasks as at 09:50; reads of 32,970 and 135,185 tokens; no accuracy sets in these steps.

**Reading.**

| Setup | 32,970 tokens | 135,185 tokens |
|---|---:|---:|
| NVFP4, table on the SSD (09:50, 3 starts) | 18,618–19,671 read tok/s (1.7–1.8 s) | 18,758–19,522 (6.9–7.2 s) |
| STQ 4.0, table on the SSD (2 starts) | 7,487–7,984 (4.1–4.4 s) | 8,190–8,200 (16.5–16.6 s) |
| NVFP4, table in RAM | 5,418 (6.2 s) | 7,705 (17.5 s) |
| STQ 4.0, table in RAM | 5,362 (6.2 s) | stopped by Basalt's RAM guard ("2006 MiB free < 2048 MiB") |

**Writing** (average write / total tok/s; per task, reasoning off, write tok/s: prose, code, JSON, edit, game, agent):

| Setup | reasoning off | reasoning on | per task, off | SSD verdict |
|---|---:|---:|---|---|
| NVFP4, table on the SSD (09:50, median of 3) | **511 / 478** | **380 / 364** | 241, 448, 545, 786, 472, 535 | lookup table (~30 KiB a token) |
| STQ 4.0, table on the SSD, start 1 | 487 / 442 | 378 / 368 | 235, 409, 534, 752, 439, 552 | lookup table (29.5 KiB) |
| STQ 4.0, table on the SSD, start 2 | 470 / 432 | 369 / 340 | 226, 409, 487, 723, 445, 528 | lookup table (30.1 KiB) |
| STQ 4.0, table in RAM | 399 / 367 | 308 / 294 | 230, 356, 458, 624, 337, 392 | **weights** (1,016 KiB a token; 1.0 GiB of experts on the SSD; page file +399 MiB) |
| NVFP4, table in RAM | 272 / 258 | 160 / 156 | 195, 159, 395, 555, 164, 161 | **weights** (1,777 KiB a token; 6.8 GiB of experts on the SSD) |

STQ 4.0 writes 2–9% slower than NVFP4 per start with reasoning off (470–487 against 498–516) and about the same with it on
(369–378 against 372–386), and reads 32K to 135K prompts 2.3–2.6× slower (inferred, not measured: STQ unpacks its trellis
codes while reading, NVFP4 is the card's own format). All six games parsed in each start. With the table in RAM, both packs lose RAM for
experts and Basalt puts some on the SSD, as the load-only starts showed at 09:21 ([B-282](BIBLE.md)): NVFP4 writes 47%
slower with reasoning off and 58% slower with it on, STQ 4.0 17% and 18%.

**Decision.** NVFP4 stays the default: STQ 4.0's lower KLD has not been checked against accuracy sets here, and it costs
reading speed the user's 135K-token work needs. The table in RAM is no way around the SSD for either pack on 32 GB of
RAM. Raw data: [benchmarks/2026-12-21-basalt-010/](benchmarks/2026-12-21-basalt-010/) (`console-stq4-*.log`,
`console-*-pleram.log`).

## 2026-12-21 (16:04): other machines' memory on this 5080: only Muse Glimmer STQ 3.0 passes, at 69 tok/s; no Qwen4 setup passes with 8.5 GiB of VRAM or 7 GiB of RAM

**Question.** The user wants to know for certain what runs without the SSD on a 5080, a 5090 and a 3080 with 10 GB. This
PC can imitate smaller memory (not a slower or bigger chip): `matrix.py --hold-vram-free-gib` takes VRAM until 8.5 GiB is
free (a 10 GB card driving a desktop), `--hold-ram-avail-gib` takes RAM until 7 GiB is available (a 16 GB-RAM PC). Which
setups load, how fast do they write, and does any read weights from the SSD?

**How to read the numbers.** As at [12:10](#2026-12-21-1210-gguf-engines-with-the-n-gram-table-in-ram-l0xre-and-llamacpp-read-nothing-from-the-ssd-at-a-fifth-of-basalts-speed-betelgeuse-and-flyx-page):
write tok/s = (output tokens − 1) ÷ seconds from the first to the last output token, total tok/s = output tokens ÷ the
whole request, read tok/s = prompt tokens ÷ seconds to the first output token (that wait beside it). Higher is better,
except the wait. The average is the mean over the six tasks of each task's median (3 runs). "No SSD" needs under 4 KiB of
file reads per generated token and under 256 MiB added to the page file during the tests. Every speed here is this
5080's chip: a 3080 computes slower (and Basalt doesn't run on it at all, it needs an RTX 50), a 5090 faster.

**Inputs.** One start per setup and profile, 14:27–16:04, the user's apps open, Basalt v0.10.0 (Qwen4 packs, Inkling)
and main f4f4a07 (Muse). Profiles: **8.5 GiB VRAM** (8,476 MiB free after the hold; RAM not held, 18.3–22.2 GiB
available); **7 GiB RAM** (7.3 GiB available after the hold; VRAM not held, 15.0–15.3 GiB free); **both** (8,476 MiB / 6.9 GiB). Qwen4
packs at 256K context (NVFP4 with the n-gram table read from the SSD as `serve.py` starts it; STQ 4.0; STQ 2.5 v3 with the
table in RAM), Inkling 2 Mini at 256K, Muse STQ 3.0 at 160K without its drafter, Muse STQ 2.5 at 160K with it. Tasks:
the six of 09:50, reasoning off and on, then a 32,970-token read. FLYX was not run: `matrix.py` holds memory only for
engines that size themselves to what they find (Basalt); FLYX would make Windows page.

**What loaded.**

| Setup | 8.5 GiB VRAM | 7 GiB RAM | both |
|---|---|---|---|
| Basalt NVFP4, table on the SSD | ran; **0.3 GiB of experts on the SSD** | did not load: "RAM ran out loading (914 MiB free)" | did not load (1,012 MiB free) |
| Basalt STQ 4.0 | ran | ran; **4.4 GiB of experts on the SSD** | ran; **11.2 GiB on the SSD** |
| Basalt STQ 2.5 v3, table in RAM | ran; **3.2 GiB on the SSD** | did not load (537 MiB free) | did not load (813 MiB free) |
| Inkling 2 Mini | did not load at 262,144 tokens: "the card is 1179 MiB short ... --max-context 176128 fits" | did not load: "RAM ran out loading (872 MiB free); use --resident-experts or --mmap-experts" | did not load (card 1,161 MiB short) |
| Muse STQ 3.0, `--spec 0` | did not load: 748 MiB left for a 163,840-token cache and buffers that need 3,288 | **ran, nothing from the SSD** | did not load: RAM ran out (533 MiB free) |
| Muse STQ 2.5, drafter on | did not load: 0 MiB left for the cache | did not load: the card, not RAM: 3,352 MiB needed, 3,215 left | did not load: RAM ran out (436 MiB free) |

Basalt's suggestion for Inkling, a file mapping of the experts (`--mmap-experts`), reads them from the SSD, so it was not
tried. Muse STQ 2.5's miss was the config: it now runs at 135,168 tokens with a 700 MiB spare (Basalt's own for Qwen4 on
Windows, against Muse's 1 GiB) in `small-runs`. `tiers-small` runs Inkling at 64K and Muse at 40K (STQ 2.5 also without
its drafter) on the two 8.5 GiB-VRAM profiles.

**Reading** (32,970-token prompt):

| Setup and profile | read tok/s | wait |
|---|---:|---:|
| NVFP4, 8.5 GiB VRAM | 12,814 | 2.6 s |
| STQ 4.0, 8.5 GiB VRAM | 7,658 | 4.3 s |
| STQ 2.5, table in RAM, 8.5 GiB VRAM | 6,211 | 5.4 s |
| STQ 4.0, 7 GiB RAM | 5,430 | 6.4 s |
| STQ 4.0, both | 1,944 | 17.0 s |
| Muse STQ 3.0, 7 GiB RAM | not measured: the test asked for 2 output tokens and Muse spent both on tokens the server doesn't stream, so there was no first token to time (now 8) | |

With every memory free, NVFP4 reads 32K at 19,259 read tok/s (1.7 s) and STQ 4.0 / STQ 2.5 at ~8,500 (09:50, 10:42).

**Writing** (average write / total tok/s over the six tasks):

| Setup and profile | reasoning off | reasoning on | per task, reasoning off (write tok/s: prose, code, JSON, edit, game, agent) | SSD verdict |
|---|---:|---:|---|---|
| NVFP4, 8.5 GiB VRAM | 258 / 241 | 210 / 197 | 185, 218, 265, 418, 220, 245 | weights (788 KiB a token) |
| STQ 4.0, 8.5 GiB VRAM | 294 / 279 | 216 / 205 | 186, 230, 328, 462, 266, 292 | weights (77 KiB a token: prompt chunks borrowed more expert slots than had a RAM copy) |
| STQ 2.5, table in RAM, 8.5 GiB VRAM | 242 / 227 | 180 / 171 | 197, 177, 280, 408, 174, 218 | weights (1,238 KiB a token) |
| STQ 4.0, 7 GiB RAM | 355 / 327 | 270 / 257 | 228, 278, 452, 670, 234, 267 | weights (2,078 KiB a token; page file +597 MiB) |
| STQ 4.0, both | 60 / 57 | 59 / 55 | 49, 37, 62, 96, 56, 61 | weights (4,052 KiB a token; page file +1,276 MiB) |
| **Muse STQ 3.0, 7 GiB RAM** | **69 / 66** | **68 / 67** | 70, 70, 70, 69, 69, 66 | **none: passes** (0.0 KiB; page file −208 MiB) |

With every memory free, NVFP4 averages 511 / 478 (09:50). Muse writes the same ~69 tok/s on every task at 98% GPU and
335 W: a dense 30B with no drafter reads all its 10.5 GiB of weights per token, 69 × 10.5 GiB ≈ 780 GB/s against the
card's 960 GB/s (inferred: memory-bound). STQ 4.0 with 7 GiB of RAM wrote faster than with 8.5 GiB of VRAM because the
card still held 12.9 GiB of its experts.

**Accuracy.** Not run in this step (the six tasks only); Muse's MATH-500 and HumanEval come with `small-runs`.

**The tier table** (`make fit ARGS='--machines'`, strict rule). Two changes to `fit.py` came from these runs. A run that
takes a fixed amount of RAM (anything but Basalt placing experts in RAM) now needs what it took plus 2 GiB, not all that
was free at its start: Muse took 3.4 GiB, L0xRE 13.0, llama.cpp 19.7. A start can't choose its free VRAM (the desktop
held 967–1,823 MiB before load over 29 starts), so a point counts for a machine with up to 0.25 GiB less. And each
machine lists the fastest setup of each model, not one setup ranked by the model's quality score first.

| Machine | Fits, with no SSD reads (average write / total tok/s, reasoning off; on) |
|---|---|
| RTX 5090 32 GB, 64 GB RAM | llama.cpp b13569 · Qwen4 UD-IQ4_XS: 108 / 99; 103 / 99. Muse STQ 3.0: 69 / 66; 68 / 67 (only what fit this 5080) |
| RTX 5080 16 GB, 32 GB RAM (this PC, 14.8 GiB VRAM / 21.6 GiB RAM) | L0xRE v0.1.8.2 · Qwen4 UD-IQ4_XS: 92 / 87; 79 / 77. Muse STQ 3.0: 69 / 66; 68 / 67 |
| RTX 5080, busy desktop (13.4 / 16.7) | nothing measured |
| RTX 5080 16 GB, 16 GB RAM (14.8 / 7.0) | Muse STQ 3.0: 69 / 66; 68 / 67 |
| RTX 3080 10 GB, 32 or 16 GB RAM (8.5 / 21.6 or 7.0) | nothing measured (Basalt needs an RTX 50; the GGUF engines at 8.5 GiB VRAM run in `tiers-gguf`) |

llama.cpp misses this PC's row by 0.1 GiB: it ended its run with 2.9 GiB available. Allowing Basalt's n-gram table
reads (`--allow-table`) adds Basalt STQ 2.5 v3 (606 / 547) and NVFP4 (511 / 478) to this PC's row and the 5090's, and
nothing to the others.

**Decision.** On a 16 GB-RAM PC or a 10 GB card, no Qwen4 setup measured so far keeps the SSD out: Basalt either doesn't
load or puts 0.3–11.2 GiB of experts on the SSD. The one pass is Muse Glimmer STQ 3.0 on a 16 GB card with 7 GiB of RAM,
at a seventh of Basalt NVFP4's writing. Raw data: [benchmarks/2026-12-21-basalt-010/](benchmarks/2026-12-21-basalt-010/)
(`console-tier-*.log`, `server-*-vram8.5*.log`, `server-*-ram7.log`).

## 2026-12-21 (12:10): GGUF engines with the n-gram table in RAM: L0xRE and llama.cpp read nothing from the SSD at a fifth of Basalt's speed; Betelgeuse and FLYX page

**Question.** Basalt reads its n-gram table from the SSD, and keeping it in RAM pushes experts there instead. Do the GGUF
engines, which load the table into RAM, keep the SSD out of it entirely, and how fast are they? Newer versions of two of
them (L0xRE v0.1.8.2, llama.cpp b13569) and a new engine (FLYX v0.4.1) came out since the last head-to-head.

**How to read the numbers.** As in [09:50](#2026-12-21-0950-basalt-v0100-against-v080-11-faster-writing-with-reasoning-off-9-on-same-reading):
write tok/s = (output tokens − 1) ÷ seconds from the first to the last output token; total tok/s = output tokens ÷ the
whole request; read tok/s = prompt tokens ÷ seconds to the first output token, with that wait beside it. Higher is better,
except the wait. The average is the plain mean over the six tasks of each task's median (3 runs each). "No SSD" needs
under 4 KiB of file reads per generated token **and** under 256 MiB added to the page file during the tests (Windows
writes there when RAM runs out).

**Inputs.** One file for all: Unsloth's UD-IQ4_XS GGUF of Qwen4-35B-A3B (two shards, ~20 GB), context window 65,536
tokens, one start each, 10:43–12:10, the user's apps open. FLYX v0.4.1: fp8 KV, the table in RAM (`--ple host`), its MTP
drafter; 21.0 GiB available, 1.7 GB of VRAM in use at start. L0xRE v0.1.8.2: its `Low` preset; 22.3 GiB, 0.9 GB. llama.cpp
b13569: `--load-mode none -fitt 2048`; 22.6 GiB, 1.8 GB. Betelgeuse c4a4d2f (built here for sm_120): q4_0 KV, DFlash2,
the table in RAM (`--lazy-mode off`); 22.6 GiB, 1.7 GB. Tasks and prompts as at 09:50 (outputs capped at 768 tokens;
game and agent run to their end); MATH-500 is its first 50 problems. Basalt's figures are 09:50's (v0.10.0, NVFP4,
256K context, the table read from the SSD).

**Reading.**

| Prompt size | L0xRE | llama.cpp | Betelgeuse | FLYX | Basalt NVFP4 |
|---|---:|---:|---:|---:|---:|
| 23,400 tokens (agent task) | 3,195 read tok/s (7.3 s) | 2,168 (10.8 s) | 5,957 (3.9 s) | 3,681 (6.4 s) | 18,435 (1.3 s) |
| 32,970 tokens | 3,047 (10.8 s) | 2,216 (14.9 s) | 5,613 (5.9 s) | failed | 19,259 (1.7 s) |
| 61,300 tokens | 2,983 (20.6 s) | 2,222 (27.6 s) | **6,112 (10.0 s)** | failed | – |

**Writing, reasoning off** (write tok/s, total tok/s in brackets):

| | Prose | Code | JSON | Edit | 3D game | Agent | **Average** |
|---|---:|---:|---:|---:|---:|---:|---:|
| L0xRE v0.1.8.2 | 44 (43) | 95 (91) | 86 (82) | 121 (120) | 99 (97) | 107 (88) | 92 (87) |
| llama.cpp b13569 | 68 (68) | 108 (104) | 108 (106) | 126 (114) | 109 (108) | 131 (92) | 108 (99) |
| Betelgeuse, table in RAM | 90 (89) | 132 (130) | 160 (157) | 252 (245) | 166 (165) | 176 (141) | **163 (155)** |
| FLYX v0.4.1 | 90 (84) | 100 (88) | 120 (98) | 167 (133) | 113 (107) | 118 (97) | 118 (101) |
| Basalt NVFP4 (09:50) | 241 (233) | 448 (438) | 545 (533) | 786 (759) | 472 (468) | 535 (447) | 511 (478) |

**Writing, reasoning on:**

| | Prose | Code | JSON | Edit | 3D game | Agent | **Average** |
|---|---:|---:|---:|---:|---:|---:|---:|
| L0xRE v0.1.8.2 | 48 (47) | 67 (66) | 95 (94) | 101 (100) | 75 (75) | 87 (82) | 79 (77) |
| llama.cpp b13569 | 69 (68) | 90 (88) | 115 (113) | 127 (122) | 108 (107) | 109 (94) | 103 (99) |
| Betelgeuse, table in RAM | 97 (96) | 107 (105) | 111 (109) | 169 (163) | 127 (127) | 127 (121) | **123 (120)** |
| FLYX v0.4.1 | 57 (51) | 76 (64) | 92 (73) | 114 (82) | 106 (101) | 97 (86) | 90 (76) |
| Basalt NVFP4 (09:50) | 231 (229) | 334 (329) | 449 (439) | 484 (430) | 352 (348) | 406 (377) | 380 (364) |

llama.cpp b13569 writes 6–66% faster than b12977 did on 2026-12-14 at 15.8 GiB free and the older driver (prose 41 → 68,
code 67 → 108, JSON 102 → 108, edit 89 → 126, game 81 → 109 write tok/s): its drafts are now accepted 80–99% of the time
on code, JSON and edits (the Qwen4 DFlash2 fix in its notes). Every game parsed (24 of 24; FLYX's reasoning-on games included).

**Accuracy** (MATH-500, first 50; one start, so a problem or two is noise): reasoning off, L0xRE **48**, llama.cpp **49**,
Betelgeuse 45, FLYX 46 (Basalt NVFP4 46–48 in 13 earlier runs). Reasoning on: L0xRE 50, llama.cpp 49, Betelgeuse 50; FLYX
none (every reply after its second reasoning-on agent request came back empty, so its MATH-500 and its 32K / 61K reads
did not run).

**SSD and memory.**

| Engine | RAM available at start | RAM free after load | file reads per generated token | page file during the tests | verdict |
|---|---:|---:|---:|---:|---|
| L0xRE v0.1.8.2 | 22.3 GiB | 13.9 GiB | 0.0 KiB | −423 MiB | **none: passes** |
| llama.cpp b13569 | 22.6 GiB | 12.6 GiB | 0.0 KiB | −115 MiB | **none: passes** |
| Betelgeuse, table in RAM | 22.6 GiB | 2.3 GiB | 0.4 KiB | +287 MiB | paging |
| FLYX v0.4.1 | 21.0 GiB | 2.5 GiB | 0.1 KiB | +1,705 MiB | paging |

None of them reads the model or the table from the SSD while writing. Betelgeuse and FLYX leave ~2.4 GiB of RAM, and
Windows then pages: 287 MiB is just over the line, 1,705 MiB is not. The other two take ~8–10 GiB of RAM at load and leave the
desktop room then. *Corrected 16:04:* by the end of their runs they had taken more, L0xRE 13.0 GiB (9.3 GiB available at
the end) and llama.cpp 19.7 GiB (2.9 GiB available; its page file still shrank), so llama.cpp needs nearly all of this
PC's RAM. Why FLYX's replies stopped is not known (the client didn't keep the server's error then, and FLYX wasn't
logging requests); a guess is host memory, since it had the least. Both are fixed for its re-run (`flyx2`).

**Decision.** Under the strict rule, the setups that pass on this PC so far are L0xRE (92 / 87 average write / total tok/s)
and llama.cpp b13569 (108 / 99): a fifth of Basalt's writing and a sixth to a ninth of its reading. Basalt's own pass
(STQ 2.5 with the table in RAM, 590 / 538) held in one start of two ([10:42](#2026-12-21-1042-stq-25-v3-writes-15-faster-than-nvfp4-reads-half-as-fast-and-keeps-the-table-in-ram-without-the-ssd-only-by-luck)).
Allowing Basalt's table reads (~30 KiB a token, reads only) keeps 511 / 478. That choice is the user's (open, ROADMAP
phase 4). Queued: llama.cpp and L0xRE as on a 10 GB card (`tiers-gguf`), FLYX again (`flyx2`). Raw data:
[benchmarks/2026-12-21-basalt-010/](benchmarks/2026-12-21-basalt-010/).

## 2026-12-21 (10:42): STQ 2.5 v3 writes 15% faster than NVFP4, reads half as fast, and keeps the table in RAM without the SSD only by luck

**Question.** Under the no-SSD rule the 10.73 GiB n-gram table has to sit in RAM, and the full-size packs then put experts
on the SSD ([09:21](#2026-12-21-0921-the-n-gram-table-in-ram-puts-experts-on-the-ssd)). The research named a pack whose
experts nearly all fit the card: STQ 2.5 v3. Does it pass, and what does it cost against NVFP4?

**How to read the numbers.** As in [09:50](#2026-12-21-0950-basalt-v0100-against-v080-11-faster-writing-with-reasoning-off-9-on-same-reading):
write tok/s = (output tokens − 1) ÷ seconds from the first to the last output token; total tok/s = output tokens ÷ the
whole request; read tok/s = prompt tokens ÷ seconds to the first output token, with that wait beside it. Higher is better,
except the wait. The average is the plain mean over the six tasks of each task's median. "Read per generated token" is
what the server process read from files between load and the end of its generation tests, divided by the tokens it
wrote; under 4 KiB passes.

**Inputs.** Basalt v0.10.0; pack `basalt-stq-2.5-v3` (26.50 GB, 2.5 bits per weight; KLD 0.166 against NVFP4's 0.072 in
the research); mode `long`: context window 262,144 tokens, NVFP4 KV, DFlash2 drafts of 8, 8,192-token prompt chunks
(fixed). Four starts, 10:12–10:42, alternating the table in RAM (`--ple-io ram`) and read from the SSD (`direct`,
serve.py's); 20.6–21.6 GiB available in Windows at each start, ~1.6 GB of VRAM held by the user's apps, the page file
holding 488 MiB in the three starts that recorded it. Every expert sat on the card in every start (`cuda0=11.8GiB`, 10,240 of 10,240 expert slots,
0.0 GiB on the SSD); RAM holds only a copy of some of them. Tasks as at 09:50; MATH-500 is its first 50 problems. The
NVFP4 figures are 09:50's (same version, same morning, three starts).

**Reading.**

| Prompt size | STQ 2.5, table on the SSD (2 starts) | table in RAM, start 1 | table in RAM, start 2 | NVFP4 (09:50) |
|---|---:|---:|---:|---:|
| 23,400 tokens (agent task) | 7,679 / 8,506 read tok/s | 7,043 | 7,658 | 18,435 (1.27 s) |
| 32,970 tokens | 8,544 (3.86 s) / 8,534 (3.86 s) | 7,693 (4.29 s) | 8,618 (3.83 s) | 19,259 (1.71 s) |
| 135,184 tokens | 9,379 (14.41 s) / 9,298 (14.54 s) | 8,317 (16.26 s) | 9,303 (14.53 s) | **19,521 (6.93 s)** |

STQ 2.5 reads at less than half NVFP4's speed: a 135K prompt waits 14.5 s for its first token instead of 6.9 s. Why is
not measured; a guess is that NVFP4's prompt kernels run on the card's FP4 tensor cores and STQ's mixed 2–3-bit rows
don't.

**Writing, reasoning off** (write tok/s, total tok/s in brackets; median of the four starts):

| | Prose | Code | JSON | Edit | 3D game | Agent | **Average** |
|---|---:|---:|---:|---:|---:|---:|---:|
| STQ 2.5 v3 | 263 (260) | 557 (547) | 607 (592) | 873 (844) | 574 (563) | 670 (422) | **590 (538)** |
| NVFP4 (09:50) | 241 (233) | 448 (438) | 545 (533) | 786 (759) | 472 (468) | 535 (447) | 511 (478) |

**Writing, reasoning on:**

| | Prose | Code | JSON | Edit | 3D game | Agent | **Average** |
|---|---:|---:|---:|---:|---:|---:|---:|
| STQ 2.5 v3 | 275 (270) | 386 (370) | 522 (504) | 757 (601) | 433 (423) | 483 (407) | **472 (429)** |
| NVFP4 (09:50) | 231 (229) | 334 (329) | 449 (439) | 484 (430) | 352 (348) | 406 (377) | 380 (364) |

Per start the averages were 587, 585, 592 and 626 write tok/s with reasoning off, and 443–523 with it on (the games with
reasoning on thought for 3,821 to 23,790 tokens; sampling). Writing is 9–25% faster than NVFP4 on every task with
reasoning off (16–56% with it on). Inferred from where the time goes: with every expert on the card no step waits for the
CPU, and a 2.5-bit expert is a little over half the bytes of an NVFP4 one (4.5 bits with its scales). The agent task's total is lower (422 against 447) because its 23,400-token read takes 3 s instead
of 1.3 s. Every game parsed (24 of 24).

**Accuracy** (MATH-500, first 50): 45 / 50 with reasoning off in all four starts (greedy); NVFP4 scored 46–48 on the same
50 in 13 earlier runs. All five misses are wrong final answers, read by hand (problems 9, 11, 18, 26, 43; NVFP4 also
misses 18 and 43). Reasoning on: 47–50 / 50 (NVFP4 49–50). One answer printed a literal `<|im_end|>` before its end.

**SSD.**

| Start | n-gram table | RAM available at start | Basalt's free / its RAM copy of experts | experts with a RAM copy / slots an 8K chunk borrows | read per generated token | verdict |
|---|---|---:|---:|---:|---:|---|
| ram-1 | RAM | 21.6 GiB | 5.4 / 1.36 GiB | 1,059 / 2,257 | 118.6 KiB (18.79 GiB in all) | **weights** |
| direct-1 | SSD | 21.6 GiB | 18.1 / 4.2 GiB | 4,174 / 2,257 | 27.9 KiB (4.62 GiB) | lookup table |
| ram-2 | RAM | 20.6 GiB | 6.5 / 2.41 GiB | 2,204 / 2,257 | **2.3 KiB** (0.29 GiB) | **none: passes** |
| direct-2 | SSD | 21.1 GiB | 17.7 / 4.2 GiB | 4,174 / 2,257 | 26.5 KiB (3.13 GiB) | lookup table |

**Why.** Basalt reads a prompt in chunks. Each 8K chunk borrows 2.06 GiB of GPU expert slots for its buffers (2,257 STQ
2.5 experts) and afterwards restores those experts from its RAM copy, or from the model file when it has none. With the
table in RAM, the copy gets what is left: 1.36 GiB in start 1, so ~1,200 experts per chunk came back off the SSD (and its
reads were 11% slower); 2.41 GiB in start 2, ~50 short, and generation read 2.3 KiB a token. Start 2 had less RAM
available in Windows yet Basalt saw 1.1 GiB more free; that isn't explained (a guess: start 1 began the moment a load-only
start ended). The check stopped before the 32K and 135K reads, so their file reads are not in it; `matrix.py` now records
them separately (`disk_in_reads`, per prompt token). Start 2's 135K read was as fast as the starts with the table on the
SSD, so inferred: it re-read little.

**Decision.** STQ 2.5 v3 with the table in RAM is the first setup that passed the no-SSD check on this PC, but by ~50
expert slots, and the other start failed. It writes faster than NVFP4 (590 against 511 average write tok/s with reasoning
off, 472 against 380 on), reads long prompts at half the speed, and missed one to three more MATH-500 problems in 50 with
reasoning off. Not adopted. Smaller prompt chunks borrow fewer slots: the `chunks` step runs 4K, 2K, and 2K with vision
off, table in RAM, and records the reads during long prompts. Raw data:
[benchmarks/2026-12-21-basalt-010/](benchmarks/2026-12-21-basalt-010/).

## 2026-12-21 (09:50): Basalt v0.10.0 against v0.8.0: 11% faster writing with reasoning off, 9% on, same reading

**Question.** Basalt v0.10.0 (2026-12-19) is the newest release; the `daily` preset runs v0.8.0. Is it faster on this PC, and
does it still keep every weight off the SSD?

**How to read the numbers.** Write tok/s = (output tokens − 1) ÷ seconds from the first to the last output token; total
tok/s = output tokens ÷ the whole request, reading included; read tok/s = prompt tokens ÷ seconds to the first output
token, with that wait beside it. Higher is better, except the wait. The **average** is the plain mean over the six tasks
of each task's median (`make averages`). Each figure is the median of the three starts' medians (3 runs per task, 2 per
read); the starts alternated v0.10.0, v0.8.0, three times, 09:22–09:49.

**Inputs.** NVFP4 pack, mode `long`: context window 262,144 tokens, NVFP4 KV, DFlash2 drafts of 8, 16,384-token prompt
chunks (serve.py's rule from 19 GiB). 19.7–20.4 GiB available in Windows at each start, ~1.1 GB of VRAM held by other apps
(the user's Orca, Discord, Brave), NVIDIA driver 617.24. Prompts: prose 48 tokens, code 55, JSON 82, edit 1,050, game
144, agent 23,400; outputs capped at 768 tokens (game and agent run to their end). Reasoning off is greedy; on samples
(temperature 1.0, top-p 0.95, top-k 20) and its write speed counts the thinking tokens.

**Reading.**

| Prompt size | v0.10.0 read tok/s | first token | v0.8.0 read tok/s | first token |
|---|---:|---:|---:|---:|
| 23,400 tokens (agent task) | 18,435 | 1.27 s | 18,618 | 1.26 s |
| 32,970 tokens | 19,259 | 1.71 s | 19,001 | 1.74 s |
| 135,184 tokens | **19,521** | **6.93 s** | 19,476 | 6.94 s |

**Writing, reasoning off** (write tok/s; total tok/s in brackets):

| | Prose | Code | JSON | Edit | 3D game | Agent | **Average** |
|---|---:|---:|---:|---:|---:|---:|---:|
| v0.10.0 | 241 (233) | 448 (438) | 545 (533) | 786 (759) | 472 (468) | 535 (447) | **511 (478)** |
| v0.8.0 | 205 (204) | 413 (404) | 506 (493) | 723 (699) | 419 (415) | 506 (425) | 460 (440) |

**Writing, reasoning on:**

| | Prose | Code | JSON | Edit | 3D game | Agent | **Average** |
|---|---:|---:|---:|---:|---:|---:|---:|
| v0.10.0 | 231 (229) | 334 (329) | 449 (439) | 484 (430) | 352 (348) | 406 (377) | **380 (364)** |
| v0.8.0 | 215 (212) | 288 (283) | 402 (397) | 477 (434) | 334 (331) | 356 (342) | 348 (333) |

Per start, the averages were 516 / 511 / 498 write tok/s (v0.10.0) against 476 / 460 / 458 (v0.8.0) with reasoning off.
Every game parsed (18 of 18); one v0.10.0 game with reasoning on thought for 23,493 tokens before its code.

**Why.** Corrected 2026-12-21 19:58 (the first version said v0.8.0 never pinned and v0.10.0 always did; the engine facts
say otherwise). Whether Basalt page-locks its RAM copy of the experts followed the copy's size, not the version: copies of
10.78–11.33 GiB were locked (v0.10.0 starts 1 and 2, v0.8.0 start 1), copies of 11.83–11.84 GiB were refused and kept
pageable ("registered 11274 MiB in 11 ranges ... CUDA registration refused (over the pin budget)"; v0.10.0 start 3,
v0.8.0 starts 2 and 3), against a 15.10 GiB DXGI budget less 2.37 used and 1.00 reserve. Like for like, v0.10.0 still
writes faster: locked, 516 and 511 write tok/s against 476 (+7–8%); pageable, 498 against 460 and 458 (+8–9%). A locked
copy is worth 3–4% within each version. So the 11% median gap is ~8% from the version and the rest from v0.8.0 having
two pageable starts to v0.10.0's one. On 2026-12-15 at 18.9 GiB v0.8.0 was pinned and averaged 526 write tok/s
([19:35](#2026-12-15-1935-strata-v0232-against-basalt-v080-and-v073-at-256k-context-basalt-reads-3545-faster-and-writes-415-faster)),
a different day and driver state, so not compared here. serve.py's larger `--ram-reserve-mib` above 19.6 GiB didn't
keep every copy under the budget.

**SSD.** Both read ~30 KiB from files per generated token during the tests (30.2–31.4 v0.10.0, 29.8–30.3 v0.8.0) and wrote
2–6 MB in all: the n-gram table rows (`--ple-io direct`), no experts on the SSD (`ssd_gib` 0.0 every start). Under the
strict no-SSD rule both fail on the table ([placement](#2026-12-21-0921-the-n-gram-table-in-ram-puts-experts-on-the-ssd)).

**Decision.** v0.10.0 is faster at equal reading on this PC. It becomes the default once its accuracy and the 40-game
loop check have run (queue steps `evals`, `loops`). Raw data:
[benchmarks/2026-12-21-basalt-010/](benchmarks/2026-12-21-basalt-010/).

## 2026-12-21 (09:21): the n-gram table in RAM puts experts on the SSD

Load-only starts on v0.10.0 at 19.8–20.3 GiB available, ~1.1 GB of VRAM held by other apps. With `--ple-io ram` (the
whole 10.73 GiB table locked in RAM) Basalt saw 5.4–5.9 GiB free and kept a 4.3–4.8 GiB floor: NVFP4 put **6.7 GiB** and
STQ 4.0 **4.9 GiB** of experts on the SSD. With `direct` (serve.py's) both kept every expert on the card or in RAM
(NVFP4 `cuda0=12.4 ram=10.8`, STQ 4.0 `12.4 / 9.4`). Table in the [journal](journal/2026-12-21.md).

## 2026-12-15 (20:28): Strata v0.2.32 with a 64K context window: up to 2× faster than at 256K, still 3–9× slower than Basalt

**Question.** At 256K context (next section) Strata's Balanced pack had VRAM for only 4,058 of its 10,240 experts. Does the
smaller 64K window, which leaves more VRAM for experts, close the gap to Basalt?

**How to read the numbers.** Read tok/s = prompt tokens ÷ seconds to the first output token; write tok/s = (output tokens − 1) ÷
seconds from the first to the last output token; total tok/s = output tokens ÷ the whole request. Higher is better for all
three. Median of 3 runs, one start.

**Inputs.** Strata v0.2.32, Balanced-v3 pack, context window 65,536 tokens, NVIDIA driver 617.24. 19.6 GiB of RAM available and
777 MiB of VRAM held by other apps at start, 0.5 GiB of RAM left after load; 4,626 of 10,240 experts in VRAM. Same tests as the
next section. Basalt v0.8.0's column is its 256K-context run from that section, so the window favours Strata here.

**Reading.** The agent's 23,401-token prompt: 4,870 read tok/s (4.8 s to the first token) with reasoning off, 3,983 (5.9 s) with
it on. Basalt v0.8.0: 17,499 (1.3 s). No separate read tests: the run was stopped before them.

**Writing** (write tok/s):

| Test (prompt → output, reasoning off) | Strata 64K, off | Strata 256K, off | Basalt v0.8.0 256K, off | Strata 64K, on |
|---|---:|---:|---:|---:|
| Prose (48 → ~740) | 83 | 59 | **227** | 72 |
| Code (55 → 768) | 82 | 59 | **459** | 56 |
| JSON (82 → 768) | 111 | 67 | **581** | 69 |
| Code edit (1,050 → 768) | 107 | 55 | **830** | 76 |
| 3D game (144 → 2,850) | 84 | 62 | **479** | 54 |
| Agent (23,401 → 3,108) | 62 | 59 | **584** | 33 |
| Agent: total, reading included | 57 total tok/s | 55 total tok/s | **483 total tok/s** | 32 total tok/s |
| MATH-500 (~94 → ~257) | 67 | 85 | **531** | not run |

**Accuracy** (MATH-500, first 50, reasoning off): 48 / 50, the same within noise as every other setup.

**What it means.** The smaller window helps the five short tasks (1.4–2.0×) but not the agent task (1.04×) or MATH-500 (slower), and reasoning-on
writing at 64K came out slower than at 256K on four of the six tasks. Only 0.5 GiB of RAM was left, which may be why; that isn't proven.
Nothing here changes the choice: Basalt writes 2.7–9.4× faster with a window four times as large.

Stopped by hand at 20:28 when the user asked to wrap up: the reasoning-on MATH-500 and the read tests didn't run. Raw data:
[`benchmarks/2026-12-15-strata-basalt/`](benchmarks/2026-12-15-strata-basalt/) (`strata:fast@v0.2.32`); Bible B-265.

## 2026-12-15 (19:35): Strata v0.2.32 against Basalt v0.8.0 and v0.7.3 at 256K context: Basalt reads 3.5–4.5× faster and writes 4–15× faster

**Question.** Strata and Basalt are the two rivals for this model, and both released today. Which is faster on this PC, in
particular at the user's working size (~135,000 tokens of context)? Strata here is its **Balanced** pack; its setup
recommends the smaller Compact for this PC, which hasn't been measured yet (`make queue ONLY=queue-5`).

**How to read the numbers.** Read tok/s = prompt tokens ÷ seconds to the first output token (higher is better; the wait for
the first token is next to it, lower is better). Write tok/s = (output tokens − 1) ÷ seconds from the first to the last
output token (higher is better). Total tok/s = output tokens ÷ the whole request. Median of 3 runs (2 for the read tests),
one start per version: differences under ~10% between the two Basalts are within what one start can move.

**Inputs.** Context window 262,144 tokens for all three. Reasoning off: greedy; reasoning on: temperature 1.0, top-p 0.95,
top-k 20. NVIDIA driver 617.24. The desktop as used; the user's Go test runs took CPU and up to ~5 GB of RAM at times.

| | Strata v0.2.32 | Basalt v0.8.0 | Basalt v0.7.3 |
|---|---|---|---|
| Weights | Balanced-v3, 24.9 GB + Q4 n-gram table | NVFP4, 34.4 GB | NVFP4, 34.4 GB |
| Settings | int8 KV, MTP drafts of 2, 4,096-token prompt chunks | NVFP4 KV, DFlash2 drafts of 8, 16,384-token chunks (8,192 in the 135K coding task) | NVFP4 KV, DFlash2 drafts of 8, 16,384-token chunks |
| RAM available at start | 21.6 GiB | 18.5 GiB | 22.5 GiB |
| VRAM held by other apps | 1,566 MiB | 847 MiB | 826 MiB |
| RAM available after load | 1.0 GiB | 6.6 GiB | 6.1 GiB |

Tests (prompt → output tokens): prose 48 → ~740; code 55 → 768; JSON 82 → 768; code edit 1,050 → 768; 3D game 144 →
2,100–2,400 (reasoning on: 3,200–6,800); coding agent 23,400 → 3,500–3,800 (on: 8,300–10,700); the same task with a
137,600-token codebase; MATH-500, the first 50 problems; reads of 3,990, 32,970 and 135,184 tokens (1–2 tokens out).

**Reading** (reasoning off):

| Prompt size | Strata v0.2.32 | Basalt v0.8.0 | Basalt v0.7.3 |
|---|---:|---:|---:|
| 3,990 tokens | 4,067 read tok/s (0.98 s) | 14,212 read tok/s (0.28 s) | **15,740 read tok/s (0.25 s)** |
| 23,400 tokens (agent) | 4,795 read tok/s (4.9 s) | **17,499 read tok/s (1.3 s)** | 9,975 read tok/s (2.4 s; RAM guard, below) |
| 32,970 tokens | 4,690 read tok/s (7.0 s) | 19,137 read tok/s (1.7 s) | **21,391 read tok/s (1.5 s)** |
| 135,184 tokens | 4,602 read tok/s (29.4 s) | 20,010 read tok/s (6.8 s) | **20,415 read tok/s (6.6 s)** |

**A whole coding task with a 137,600-token codebase** (read it, then write the feature):

| | Read tok/s | Wait for the first token | Write tok/s | Output tokens | Whole task | Programs that parse |
|---|---:|---:|---:|---:|---:|---:|
| Basalt v0.8.0, reasoning off | **20,950** | **6.6 s** | **529** | 3,286 | **12.9 s** (257 total tok/s) | 3 / 3 |
| Strata v0.2.32, reasoning off | 4,576 | 30.1 s | 58 | 3,627 | 95 s (38 total tok/s) | 3 / 3 |
| Basalt v0.8.0, reasoning on | **20,967** | **6.6 s** | **365** | 5,360 | **21.4 s** (251 total tok/s) | 3 / 3 |
| Strata v0.2.32, reasoning on | 4,654 | 29.6 s | 34 | 8,767 | 311 s (31 total tok/s) | 3 / 3 |

Basalt v0.7.3's run of this task doesn't count: other programs took RAM while it started, so it put 6.5 GiB of experts on
the SSD and its RAM guard then refused requests. The repeat (`queue-8`, two starts each, alternating) hasn't run yet.

**Writing** (write tok/s):

| Test (prompt → output) | Strata, reasoning off | v0.8.0, off | v0.7.3, off | Strata, on | v0.8.0, on | v0.7.3, on |
|---|---:|---:|---:|---:|---:|---:|
| Prose (48 → ~740) | 59 | **227** | 215 | 65 | **236** | 218 |
| Code (55 → 768) | 59 | **459** | 431 | 59 | **352** | 239 |
| JSON (82 → 768) | 67 | **581** | 573 | 86 | **449** | 396 |
| Code edit (1,050 → 768) | 55 | **830** | 818 | 95 | **490** | 452 |
| 3D game (144 → 2,100–6,800) | 62 | 479 | **494** | 52 | **356** | 329 |
| Agent (23,400 → 3,500–10,700) | 59 | **584** | 502 | 64 | **381** | 377 |
| MATH-500 (~94 → ~200–1,000) | 85 | **531** | 500 (5 problems) | 75 | 524 | **575** |

**Accuracy** (MATH-500, first 50): Strata 49 / 50 with reasoning off and 49 / 50 on; v0.8.0 48 / 50 and 50 / 50; v0.7.3
5 / 5 answered (off; the server refused the rest) and 50 / 50 on. No difference beyond noise.

**What it means.**

- Strata Balanced is too big for this card: 4,058 of its 10,240 experts fit in VRAM, about a third of the experts each token
  needs come over PCIe, and 1 GB of RAM is left. It is as accurate as Basalt and 4–15× slower to write.
- v0.8.0 against v0.7.3 isn't settled. v0.7.3 itself is faster than its 2026-12-14 numbers on the new driver (a
  135K-token prompt at 20,415 against 16,725 read tok/s, with more RAM free). `queue-6` alternates more starts; not run yet.
- v0.8.0 wrote one of its three reasoning-off games as an endless loop (two lines repeated to the 16,384-token limit).
  v0.7.3 did that once in 234 runs. `queue-6` has the game run 40 times before v0.8.0 can become the default; not run yet.
- **Our own RAM rule refused requests.** Above 19.6 GiB available `serve.ps1` raises `--ram-reserve-mib` to keep the experts'
  RAM copy pinned (writing +4.5–8.5%), and that value is also the guard below which Basalt refuses requests: 5,120 MiB
  here. When other programs took ~4 GB, v0.7.3 refused 5 requests in a row with 1.9–3.4 GB still free. Until it is settled
  (`queue-7`, not run yet), `serve.py --engine-args="--ram-reserve-mib 2048"` puts the guard back at Basalt's default.

Raw data: [`benchmarks/2026-12-15-strata-basalt/`](benchmarks/2026-12-15-strata-basalt/); Bible B-261 to B-264.

## 2026-12-15 (00:19): the GGUF head-to-head: Betelgeuse is the fastest GGUF engine, all far behind Basalt

**Question.** The user's posts (2026-12-14) named four engines that run the common GGUF format. How fast do they read
and write on this PC, on one shared file, against llama.cpp, and how far are they from Basalt?

**How to read the numbers.** Read tok/s = prompt tokens ÷ seconds to the first output token (higher is better; time
to the first token is next to it, lower is better). Write tok/s = (output tokens − 1) ÷ seconds from the first to the
last output token (higher is better). Total tok/s = output tokens ÷ the whole request, reading included. Median of 3
runs per test.

**Caveat found 2026-12-15 18:00, softened 18:55.** Windows logged Modern Standby from 23:26 on 2026-12-14, so RustingStrata,
L0xRE and Betelgeuse ran in it and llama.cpp (22:11–23:05) didn't. On this PC that entry is logged when the display turns
off, and a run that went through it on 2026-12-15 kept its clocks (GPU 2,855 MHz before and after, CPU at 142% of base), so
these numbers probably stand. The repeat of all four under the same conditions hasn't run; it is the last step of
[`queue_rest.py`](benchmarks/2026-12-15-strata-basalt/queue_rest.py) (`make queue`).

**Inputs.** Weights: Unsloth Qwen4-35B-A3B UD-IQ4_XS (two GGUF files, ~18.5 GB) for every engine. Context window:
65,536 tokens for every engine. Reasoning off: greedy; reasoning on: temperature 1.0, top-p 0.95, top-k 20. The desktop
as used (Brave, Orca, Discord, VS Code, Go tests); free RAM and the VRAM other apps held at each start are in the table.

| Engine | Settings | RAM free at start | VRAM held by other apps | RAM free after load |
|---|---|---:|---:|---:|
| llama.cpp b12977 (reference) | q8_0 KV, `--fit`, MTP n=3, `--load-mode none` | 15.8 GiB | 1,975 MiB | 5.8 GiB |
| RustingStrata v1.8.5 | q8 KV, MTP 1, NVRTC 13.0.2 | 14.9 GiB | 1,238 MiB | 3.3 GiB |
| Betelgeuse v0.10.0, built here for sm_120 | q4_0 KV on the GPU, `--n-cpu-moe 20`, no mmap, DFlash2 drafter (sagittarius-a) | 18.7 GiB | 842 MiB | 4.9 GiB |
| L0xRE-Runtime v0.1.8.1 (rerun, 00:21–00:55) | its `qwen4-512k` profile with `--load-mode none -kvo` after it, its DFlash2 drafter | 16.3 GiB | 858 MiB | 1.0 GiB, 5.5 GiB a minute later |
| RustingStrata again (`@warm`, 00:56–01:00) | as above, reasoning off only, expert profile already learned | ≥14 GiB (gate) | 866 MiB | 12.4 GiB |

L0xRE's first run (23:58, 16.6 GiB free) used the profile as shipped (mmap, KV in host RAM): 1.2 GB of RAM left after
load and prose at 19.9 write tok/s, so it was stopped.

Tests (prompt → output tokens): prose 48 → ~740; code 55 → 768; JSON 82 → 768; code edit 1,050 → 768; 3D game 144 →
2,000–4,000; agent 23,400 → 3,100–3,800 (reasoning off); MATH-500, the first 50 problems, ~94 → ~240–350; prompt
reads of 3,989, 32,971 and 61,298 tokens (1–2 tokens out).

**Reading** (the agent's 23,400-token prompt and the read tests; reasoning off):

| Prompt size | llama.cpp | RustingStrata | L0xRE (rerun) | Betelgeuse | Basalt v0.7.3 NVFP4 `long`, for scale |
|---|---:|---:|---:|---:|---:|
| 3,989 tokens | 1,329 read tok/s (3.0 s) | 2,322 read tok/s (1.7 s) | 1,547 read tok/s (2.6 s) | **4,881 read tok/s (0.8 s)** | – |
| 23,400 tokens (agent) | 1,519 read tok/s (15.4 s) | 1,942 read tok/s (12.1 s) | 2,612 read tok/s (9.0 s) | **5,312 read tok/s (4.4 s)** | 15,726 read tok/s (1.5 s) |
| 32,971 tokens | failed: CUDA out of memory | 2,227 read tok/s (14.9 s) | 3,000 read tok/s (11.0 s) | **5,768 read tok/s (5.7 s)** | ~18,000 read tok/s (~1.8 s, `max`) |
| 61,298 tokens | – | 1,939 read tok/s (31.7 s) | 2,990 read tok/s (20.5 s) | **5,907 read tok/s (10.4 s)** | – |

**Writing**, reasoning off (write tok/s):

| Test (prompt → output) | llama.cpp | RustingStrata, first run | RustingStrata, warm | L0xRE (rerun) | Betelgeuse | Basalt v0.7.3, for scale |
|---|---:|---:|---:|---:|---:|---:|
| Prose (48 → ~740) | 41.3 | 80.3 | 76.1 | 35.9 | **83.8** | 210 |
| Code (55 → 768) | 67.4 | 56.6 | 114.3 | 93.8 | **137.0** | 419 |
| JSON (82 → 768) | 102.0 | 123.2 | 150.1 | 84.7 | **175.1** | 491 |
| Code edit (1,050 → 768) | 89.0 | 65.0 | 154.5 | 104.7 | **229.9** | 732 |
| 3D game (144 → 2,100–2,400) | 81.2 | 101.8 | 139.6 | 92.2 | **178.9** | 428 |
| Agent (23,400 → 3,100–3,800): write | 40.7 | 127.3 | 140.1 | 100.9 | **156.1** | 512 |
| Agent: total, reading included | 33.9 total tok/s | 85.4 total tok/s | 99 total tok/s | 78 total tok/s | **131.0 total tok/s** | 423 total tok/s |
| MATH-500 (~94 → ~240) | 67 | 111 | – | 96 | **163** | 477 |

Writing, reasoning on (write tok/s; llama.cpp ran with 1.7–3.2 GB of RAM available and paged, so its row is low):

| Test | llama.cpp (paging) | RustingStrata | L0xRE (rerun) | Betelgeuse |
|---|---:|---:|---:|---:|
| Prose | 29.2 | **86.0** | 51.1 | 81.5 |
| Code | 59.2 | **107.3** | 67.2 | 96.8 |
| JSON | 77.5 | **107.9** | 68.4 | 107.2 |
| Code edit | 44.0 | 117.1 | 94.8 | **182.6** |
| 3D game | 54.1 | 112.0 | 78.3 | **132.4** |
| Agent (read tok/s, time to first token) | 33.9 (1,567, 14.9 s) | 102.2 (1,534, 15.3 s) | 78.0 (2,366, 9.9 s) | **121.2 (5,292, 4.4 s)** |
| MATH-500 | 47 | 129 | 99 | **178** |

**Accuracy** (first 50 MATH-500 problems): llama.cpp 48 / 50 off, 50 / 50 on; RustingStrata 47 / 50, 50 / 50;
L0xRE 48 / 50, 50 / 50; Betelgeuse 49 / 50, 50 / 50. The same within noise (one start each).

**What it means.** Betelgeuse reads 2.1–3.7× faster than RustingStrata and llama.cpp and writes fastest on every
reasoning-off test (with reasoning on, RustingStrata leads on prose, code and JSON by 1–11%); it is the GGUF engine to
use if one is needed. Basalt on its NVFP4 pack still reads ~3× faster (15,726 against 5,312 read tok/s at 23,400
tokens) and writes 2.4–3.3× faster. RustingStrata's first run of each
task is slow (its expert hit rate climbs from ~93% to ~97% as it moves experts onto the GPU), so its reasoning-off
code and edit medians sat between cold and warm: the warm pass wrote them 2.0× and 2.4× faster. L0xRE with its KV cache
on the GPU reads 1.3–1.5× faster than RustingStrata from 23K tokens up, and writes slower. llama.cpp's 32K read died with
CUDA out of memory (`--fit` left ~1 GiB); the repeat in `queue_rest.py` uses `-fitt 2048`. Raw data:
[`benchmarks/2026-12-14-gguf-h2h/`](benchmarks/2026-12-14-gguf-h2h/) (the L0xRE rerun and the warm pass hold medians
only: their per-run values were lost when standby cut a write off, B-255); Bible B-249 to B-254.

## 2026-12-14 (11:04): Basalt main against v0.7.3 in `mtp` mode: 0–12% faster, MTP still drafts thinking text worse

[`config/sweeps/basalt-main-mtp.json`](../config/sweeps/basalt-main-mtp.json): `mtp` (int8 KV, MTP drafter, 64K), the
release against main 8a71034 (built here, 10:25), two rounds in rotation, 10:36–11:04; all six workloads (median of 3),
reasoning off and on, the first 50 MATH-500 problems in each. Every start: 16.36–16.77 GiB available, 1,318–1,338 MiB
VRAM in use before load, RAM copy 8.96–9.29 GiB pinned, nothing on the SSD, 5–11 RAM-low warnings, nothing refused.
Raw data: [`benchmarks/2026-12-14-basalt-main-mtp/`](benchmarks/2026-12-14-basalt-main-mtp/).

| Write tok/s per start (MATH-500: drafts accepted) | v0.7.3 | main |
|---|---:|---:|
| prose, reasoning off | 243.6, 243.0 | 250.9, 250.7 |
| code | 386.3, 387.2 | 408.4, 398.3 |
| JSON | 526.1, 529.2 | 534.0, 530.1 |
| edit | 638.0, 672.5 | 697.1, 713.0 |
| 3D game | 450.0, 457.5 | 468.5, 477.7 |
| agent | 476.0, 486.9 | 495.1, 495.3 |
| MATH-500 (50): right, write | 44, 439 (75%); 46, 428 (74%) | 47, 462 (74%); 46, 460 (77%) |
| prose, reasoning on | 230.6, 236.9 | 244.1, 246.8 |
| code | 293.1, 310.2 | 323.8, 328.6 |
| agent | 349.7, 352.2 | 367.1, 358.8 |
| MATH-500 (50): right, write | 50, 438 (73%); 50, 434 (73%) | 50, 441 (72%); 49, 453 (74%) |
| agent prompt read (23K), off / on | 16,098, 14,844 / 15,957, 15,636 | 16,660, 15,745 / 16,268, 17,329 |

- **Reasoning off, every main start beat both release starts on every task**: prose +3%, code +3–6%, JSON +0–2%,
  edit +4–12%, game +2–6%, agent +2–4%, MATH-500 +5–8% (smallest to largest change over the four start pairs).
  Reasoning on: prose +3–7%, code +4–12%, agent +2–5%, MATH-500 +1–4%; JSON, edit and game thought for different lengths per start and aren't compared.
- **The MTP drafter still drafts thinking text worse on main**: MATH-500 drafts accepted 72–74% on both builds, and
  `mtp` on main writes reasoning-on MATH-500 at 441–453 against 514–537 for main's `long` (10:25), as on the release
  (08:05). For reasoning, keep `long` or `fast`.
- Same answers: MATH-500 44–47 of 50 with reasoning off (greedy; the release 44 / 46, main 47 / 46), 49–50 with it on.

## 2026-12-14 (10:25): Basalt main against v0.7.3: 1–10% faster writing, same answers; `945cafc` alone shows nothing

Basalt has no release after v0.7.3, but main (8a71034, 506 commits later) carries Windows and CPU work, among them
`945cafc`, which fuses up to 8 tokens' NVFP4 gate/up rows in the AVX-VNNI-INT8 CPU kernel (3 before) on CPUs like this
285K. Built here with [`scripts/build_basalt.py`](../scripts/build_basalt.py) (then a PowerShell script) (CUDA 13.0.2 redistributables, VS 2022,
the release workflow's options for qwen4exp / sm_120), once as is and once with `945cafc` reverted.
[`config/sweeps/basalt-main.json`](../config/sweeps/basalt-main.json): `long` on serve.ps1's defaults, reasoning off and
on, all six workloads (median of 3), 32K / 128K reads (2 each), the first 50 MATH-500 problems in each reasoning mode;
release / main / revert in rotation for two rounds (09:05–09:53), then release / main for two more (09:54–10:25).
Raw data: [`benchmarks/2026-12-14-basalt-main/`](benchmarks/2026-12-14-basalt-main/) (matrix.json, report.html,
console-1/2.log, server and engine logs; `build/` holds both source builds' full logs, `smoke/` main's first start).

Conditions: the first release start (`rel-1`) had 15.8 GiB available and 2,055 MiB VRAM in use; its RAM copy didn't
fit (7.8 GiB, 250 experts on the SSD) and the RAM guard held requests back (41 warnings, first tokens up to 28 s), so
it is left out. The other nine: 15.8–17.0 GiB available, 1,312–1,344 MiB VRAM in use before load, RAM copy 8.77–9.28
GiB pinned with 762–1,067 slot copies, nothing on the SSD, kernel paged pool 5,904–5,964 MiB.

Write tok/s, median of the starts (release `rel-2..4`, main `main-1..4`, revert `no945-1..2`), with every start's value:

| Task | Release | Main | | Main without `945cafc` |
|---|---:|---:|---:|---:|
| prose, reasoning off | 210 (210, 210, 213) | 214 (212, 214, 215, 224) | +2% | 220 (225, 215) |
| code | 419 (421, 419, 399) | 423 (396, 422, 423, 451) | +1% | 434 (451, 417) |
| JSON | 491 (487, 491, 511) | **538** (554, 531, 546, 530) | **+10%** | 494 (518, 470) |
| edit | 732 (711, 732, 748) | 758 (736, 756, 771, 761) | +4% | 764 (762, 766) |
| 3D game | 428 (428, 433, 423) | 452 (449, 462, 439, 455) | +6% | 456 (454, 459) |
| agent | 512 (510, 512, 518) | 535 (548, 536, 519, 533) | +4% | 515 (522, 507) |
| agent prompt read (23K tokens) | 15,726 | 16,044 | +2% | 15,166 |
| MATH-500, 50 problems | 477 (477, 480, 471) | 500 (503, 499, 500, 478) | +5% | 499 (504, 493) |
| prose, reasoning on | 205 (209, 202, 205) | 220 (225, 217, 215, 222) | +7% | 224 (223, 226) |
| code | 313 (294, 317, 313) | 308 (309, 298, 310, 308) | −1% | 298 (306, 290) |
| JSON (384 thinking tokens) | 389 (389, 397, 388) | 401 (399, 403) | +3% | 394 |
| agent | 350 (364, 350, 350) | 372 (382, 363, 374, 369) | +6% | 369 (370, 369) |
| agent prompt read | 16,312 | 16,689 | +2% | 15,919 |
| MATH-500, 50 problems | 515 (515, 517, 494) | 526 (537, 531, 520, 514) | +2% | 517 (537, 496) |

- **Main writes 1–10% faster on most tasks** and reads the 23K agent prompt 2% faster. Every main start beat every
  release start on JSON, 3D game and agent (reasoning off) and on prose (reasoning on). Code is level either way.
  With reasoning on, edit and game thought for very different lengths per start (17–3,046 tokens), so their speeds
  aren't compared; JSON's are where thinking matched (384 tokens; two main starts thought for 131 and 219).
- **Same answers**: MATH-500 46–48 of 50 with reasoning off and 50 of 50 with it on, for every start of every build
  (49 in `rel-1`).
- **Drafts are accepted less often on main** (prose 47–49% against 58–62%, code 58–70% against 66–76%), yet it writes
  as fast or faster: its block drafter changed (drafts kept down to 0.7 of the cumulative threshold).
- **`945cafc` alone** is level with main on most tasks, but with reasoning off the revert falls back to the
  release's speed on JSON (470–518 against main's 530–554) and agent writing (507–522 against 519–548) in both
  rounds. A likely reason: with top-8 routing over 256 experts, an 8-row window gives most experts one or two rows, so
  fusing up to 8 rarely engages, except on repetitive, structured text whose rows may share experts. Two revert
  starts make this a lead, not a result. The pool's own timer (15 workers, ms per GB of expert weights) reads
  18.0–21.7 with the fusion and 17.8–18.9 without. **Follow-up (10:36), the lead refuted**: three more rounds of
  main against the revert, JSON and agent only ([`basalt-945.json`](../config/sweeps/basalt-945.json), 16.5–16.9 GiB
  available, no RAM warnings; [`benchmarks/2026-12-14-basalt-945/`](benchmarks/2026-12-14-basalt-945/)): JSON 507,
  540, 478 with `945cafc` against 483, 544, 539 without; agent 512, 534, 536 against 548, 539, 526. Each build's JSON
  spans ~75 tok/s across starts (main 478–554, the revert 470–544). `945cafc` makes no measurable difference here.
- **Main sizes its CPU pool by measuring**: it starts 23 workers and its first decode windows time them against 15;
  every start kept 15 (15: 17.8–21.7 ms/GB, 23: 27.5–57.9), the count the release starts with and the pool sweep
  chose (01:35).
- **Pinning**: main pins a RAM copy past the WDDM 50%-of-RAM cap less 3 GiB (#2395) as "page-locked and mapped"
  instead of through host VMM (9.09–9.28 GiB copies); every copy, either build, stayed pinned.
- **Reading under the RAM guard**: free RAM sat near the 2,048 MiB guard through every start (9–39 warnings, lowest
  1,596 MiB). In six of the nine starts one 32K read of three waited 4.8–21.5 s instead of ~1.8 (`rel-2`, `rel-3`,
  `rel-4`, `main-1`, `main-4`, `no945-2`), and one 128K read in `rel-4` took 27.8 s instead of ~8; the client's
  "median" of two reads is their mean, so those aren't quoted. In `main-3` the guard stopped both prompt reads ("other
  programs took 1231 MiB since the engine was ready"). Reads that didn't wait (client): 32K at 14.9–18.3K tok/s
  (release), 18.3–18.6K (main), 16.3–17.3K (revert); 128K at 16.5–17.0K, 16.7–17.2K and 16.2–17.0K.

Decision: v0.7.3 stays the default until a release carries these changes; `serve.ps1 -Runtime basalt-8a71034` runs
main for 1–10% more writing. Watch for v0.7.4.

## 2026-12-14 (08:48): the drafter window with reasoning on: keep 8

With reasoning on the drafter is what set `mtp` apart (08:05), so the DFlash 2 window got a second look; the knob
sweep had tried it with reasoning off only. [`config/sweeps/spec-reasoning.json`](../config/sweeps/spec-reasoning.json):
`long`, reasoning on (the model card's sampling), code / JSON / agent (median of 3) plus the first 50 MATH-500
problems, `--spec 8` (Basalt's default) against 4, 12 and 16, and `--suffix-draft 0` against its default 3; two
rounds in rotation, 10 starts from 08:10 to 08:48. Every start: 16.39–16.74 GiB available (kernel paged pool
5,910–5,945 MiB), 1,301–1,402 MiB VRAM in use before load, 8K chunks, RAM copy pinned, nothing on the SSD. Raw data:
[`benchmarks/2026-12-14-spec-reasoning/`](benchmarks/2026-12-14-spec-reasoning/) (matrix.json, report.html,
console-1.log, server and engine logs).

Write tok/s (median of 3; MATH-500 is the median over its 50 answers), with drafts accepted:

| Start | Code | JSON (median thinking) | Agent | MATH-500 (50) | right | MATH tokens | MATH overall tok/s |
|---|---:|---:|---:|---:|---:|---:|---:|
| `--spec 8` (default), round 1 | 288 (67%) | 414 (85%, 384) | 358 (74%) | 503 (81%) | 50 | 31,964 | 395 |
| `--spec 8`, round 2 | 287 (64%) | 419 (92%, 384) | 346 (74%) | 481 (82%) | 50 | 40,984 | 378 |
| `--spec 4`, round 1 | 256 (65%) | 425 (81%, *127*) | 343 (77%) | 438 (83%) | 50 | 34,855 | 372 |
| `--spec 4`, round 2 | 269 (69%) | 413 (85%, 384) | 326 (79%) | 453 (85%) | 50 | 35,260 | 378 |
| `--spec 12`, round 1 | 309 (64%) | 450 (79%, *111*) | 343 (74%) | 507 (80%) | 49 | 34,330 | 378 |
| `--spec 12`, round 2 | 273 (67%) | 371 (77%, 384) | 351 (74%) | 505 (81%) | 50 | 34,678 | 379 |
| `--spec 16`, round 1 | 288 (64%) | 370 (82%, 384) | 360 (75%) | 513 (81%) | 50 | 37,372 | 401 |
| `--spec 16`, round 2 | 282 (65%) | 357 (80%, 384) | 362 (76%) | 508 (81%) | 50 | 34,478 | 392 |
| `--suffix-draft 0`, round 1 | 272 (65%) | 394 (83%, 384) | 360 (75%) | 481 (80%) | 50 | 67,050 | 400 |
| `--suffix-draft 0`, round 2 | 286 (66%) | 406 (84%, 384) | 353 (75%) | 487 (81%) | 50 | 33,648 | 380 |

- **Window 4 is slower on everything but JSON**: MATH-500 −6 to −13% against the same round's window 8, code −6
  to −11%, agent −4 to −6%, though its drafts are accepted more often (83–85% on MATH-500). JSON is level where the
  thinking matched (413 against 419).
- **Windows 12 and 16 trade JSON for maths**: MATH-500 +1 to +6% (505–513 against 481–503), but JSON −11 to −15% on the
  three starts whose thinking matched window 8's 384 tokens (357–371 against 414–419; the two starts in italics
  thought for 111–127 tokens, so their JSON speed isn't comparable). Code and agent are level (−5 to +7% and −4 to +5%).
- **Suffix drafts off is noise**: MATH-500 −4 / +1%, JSON −5 / −3%, code −6 / 0%, agent 0 / +2% (round 1 / round 2).
  Round 1 drew two long, right replies (20,410 and 15,481 tokens) that doubled its MATH wall time (168 s against
  81–108); most likely sampling: drafts are verified, so the knob should change speed, not what gets written.
- **Noise floor**: the default window itself wrote MATH-500 at 503 and 481 in the two rounds (~4.5% apart), and a start
  that thought for 111 tokens on JSON wrote it 21% faster than its twin that thought for 384. Agent reading
  (23,400-token prompt) was 14,696–15,593 tok/s on every start: the window doesn't touch reading.
- **Accuracy**: 49–50 of 50 everywhere. The one miss (`--spec 12` round 1, problem 1197: `1/18` against `3/56`, a
  1,053-token reply) was right on the other nine starts.
- RAM: 1–3 RAM-low warnings per start (lowest 1,790 MiB free), no request refused or stopped, all 30 JSON replies
  parsed. Lowest free RAM during MATH-500: 2,328–2,904 MiB.

Decision: keep `--spec 8` and `--suffix-draft 3`. A larger window helps only reasoning-heavy maths, by about the
noise, and costs JSON 11–15%; the smaller one is slower outright.

## 2026-12-14 (08:05): MATH-500 and AIME with reasoning on, every mode: same answers, MTP writes slower

`fast` and `mtp` joined `long` (06:21) on the hard sets with reasoning on: `matrix.py --configs nvfp4:fast,nvfp4:mtp
--evals math500,aime25 --reasoning on --merge`, the model card's sampling, one answer each, caps 32,768 / 40,960
tokens (thinking budget 24,576 / 30,720). Starts at 07:01 and 07:28 with 17,221 / 17,296 MiB available, 1,358 / 1,315
MiB VRAM in use before load, serve.ps1's defaults (8K chunks), RAM copy pinned, nothing on the SSD. Raw data:
[`benchmarks/2026-12-14-evals/`](benchmarks/2026-12-14-evals/) (`console-8-math-reasoning-on-fast-mtp.log`,
`evals/*-reason-on.jsonl`, report.html). Scores below are from the grader as of 08:05 (this section's last bullet).

| Mode | MATH-500 | AIME 2025 | MATH write / overall tok/s | drafts accepted | median thinking | wall | AIME write / overall tok/s | drafts accepted | median thinking | wall |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| long (NVFP4 KV, 05:57) | **495 / 500** | 29 / 30 | 509 / 407 | 82% | 164 | 20.7 min | 434 / 397 | 79% | 3,571 | 9.2 min |
| fast (int8 KV) | **495 / 500** | 27 / 30 | 506 / 410 | 81% | 166 | 17.0 min | 427 / 392 | 80% | 4,292 | 9.9 min |
| mtp (int8 KV, MTP drafter) | **495 / 500** | 28 / 30 | **443** / 374 | 73% | 162 | 20.5 min | 416 / 383 | 72% | 4,660 | 11.6 min |

- **Accuracy is the same on every mode**: 495 / 500 each on MATH-500, with 1–3 problems flipping each way between any
  two; AIME 27–29 of 30, within two problems. Reasoning on against off: MATH-500 +30 / −2 (`long`), +33 / −2 (`fast`),
  +30 / −4 (`mtp`); AIME +15 to +17. Level 5 MATH: 130–131 of 134 with reasoning on, 111–120 off.
- **The MTP drafter is slower with reasoning on**: it writes MATH-500 12–13% slower than `long` / `fast` (443 against
  506–509) and AIME 3–4% slower; its drafts are accepted less (72–73% against 79–82%). With reasoning off the gap was
  6% on MATH-500 and none on AIME (05:42), so answer length alone doesn't explain it: the MTP head drafts thinking text
  worse than the default drafter. Overall (thinking included) `mtp` finishes 8–9% fewer tokens per second on MATH-500.
- **`fast` and `long` write the same** (506 against 509 on MATH-500, 427 against 434 on AIME): the int8 KV cache
  costs nothing here and the NVFP4 one gains nothing at these lengths.
- Thinking budget: `fast` hit it once on MATH-500 and twice on AIME, `mtp` three times on AIME (two of those right).
  Free RAM's lowest point: 3,050 MiB (`fast`) and 3,008 MiB (`mtp`) available, 960–1,000 MiB above the RAM guard.
- **Grading, read by hand again**: of `fast`'s 9 MATH-500 misses 4 were right, of `mtp`'s 7 two; the same forms hid
  5 more misses in the other runs, and reading every remaining miss on all six runs found 3 more (one the vector noted
  at 06:21). The forms: intervals written as inequalities (`3 < \lambda \le 4` for
  `(3,4]`, `y \le 0`, `x<2 \text{ or } x>3`), a trailing remark (`\text{Navin} \;(\approx \$39.57)`, `(-\infty,0]
  \quad \text{i.e. } y \le 0`), a vector in `\mathbf{i}, \mathbf{j}, \mathbf{k}` form, a list of `x = 3,\ x = 5,\ x =
  7`, and matrix rows with spacing (`\\[6pt]`). `evals.py` reads them all now (82 self-test cases, among them the
  wrong `3 \le \lambda \le 4` for `(3,4]`), and `--regrade` changed 14 answers, all wrong → right: MATH-500 with
  reasoning off is now 467 / 464 / 469 (`long` / `fast` / `mtp`, was 466 / 463 / 466), with it on 495 for `long` (was
  492). AIME is unchanged: its misses are wrong integers, four fractions and two replies cut off at 16,384 tokens. What's left is real: wrong values, replies cut
  off at 4,096 tokens (reasoning off), one non-answer ("the roots of ..."), and problem 284, where `\cot^{-1}` with
  range (0, π) gives two more roots than the reference's convention.

## 2026-12-14 (06:58): smaller prompt chunks at ~17 GiB: 8K stays

Raw data: [`benchmarks/2026-12-14-chunk-small/`](benchmarks/2026-12-14-chunk-small/) (matrix.json with each start's
placement and engine facts, server and engine logs, console, report.html). Sweep
[`chunk-4k.json`](../config/sweeps/chunk-4k.json): `long` with `--prefill 8192` (what `serve.ps1` passes below 19.0 GiB),
4096 and 6144, three rounds in rotation, 06:45–06:58, the same apps open as all morning, 16.7–17.2 GiB available and
1,291–1,352 MiB of VRAM in use before each load. Every start pinned its RAM copy; nothing on the SSD. Question (from the
06:42 sweep): at this RAM the copy holds fewer slot copies than an 8K chunk borrows (1,143), so does a 4K chunk (777
borrowed) read faster?

| Round | Chunk | Available | Lend copies / borrowed | Code write | Agent write | Agent read | 32K read | 128K read | RAM-low warnings |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 8K | 17.09 GiB | 999 / 1,143 | 418 | 513 | 16,211 | **18,563** | 12,259 | 4 |
| 1 | 4K | 17.11 GiB | 1,072 / 777 | 379 | 531 | 16,423 | 15,884 | 15,886 | 2 |
| 1 | 6K | 17.18 GiB | 888 / 960 | 382 | 503 | 16,073 | 16,551 | 16,619 | 0 |
| 2 | 8K | 16.83 GiB | 1,096 / 1,143 | 419 | 515 | 16,664 | **18,403** | 15,934 | 5 |
| 2 | 4K | 16.70 GiB | 1,043 / 777 | 425 | 521 | 16,005 | 15,831 | 15,734 | 0 |
| 2 | 6K | 16.94 GiB | 986 / 960 | 402 | 506 | 16,452 | 17,063 | 16,508 | 1 |
| 3 | 8K | 16.78 GiB | 1,027 / 1,143 | 430 | 512 | 16,318 | **17,843** | 17,212 | 5 |
| 3 | 4K | 16.74 GiB | 869 / 777 | 396 | 514 | 15,639 | 15,679 | 15,052 | 2 |
| 3 | 6K | 17.00 GiB | 849 / 960 | 390 | 520 | 15,803 | 16,080 | 16,439 | 2 |

Writing and the agent read: median of 3 requests; 32K and 128K: median of 2. RAM-low warnings: Basalt's
`RAM low: N MiB free < 2048 MiB guard` lines in the server log, all around the 32K and 128K reads.

- **8K reads 32K prompts fastest in every round**: 14–17% over 4K and 8–12% over 6K, no overlap. The agent prompt
  (23.4K tokens) reads at 15.6–16.7K with all three, the ranges overlapping, and writing is level (agent 503–531, the three ranges
  overlap). So the uncovered slots don't decide it here: 8K chunks left 47–144 borrowed slots without a RAM copy and
  still read fastest. Under ~1,500 uncovered slots the count didn't order reading before either (TUNING §1d).
- Code writing (the first task after each start) came out 418–430 with 8K and 379–425 with the smaller chunks: 8K
  led in two rounds of three. The code task runs first after each start, its first request is the slowest (342–396
  tok/s), and a start's three requests differ by up to 23%, so this isn't read as a chunk effect.
- 128K prompts: 6K read 16.4–16.6K every round; 4K 15.1–15.9K; 8K 15.9–17.2K, except one read in round 1. During that
  read free RAM sat at ~2 GiB, Basalt warned three times in 10 s, and the first 8K chunk took 10 s (794 tok/s); the
  read ended at 7,776 and its start's median at 12,259. Free RAM fell under Basalt's 2 GiB guard in seven of nine
  starts (lowest 1,805 MiB), the 8K starts more often (4–5 warnings each against 0–2). No request was refused.
- **Decision**: `serve.ps1` keeps 8K below 19.0 GiB. Someone who mostly sends ~128K prompts at this RAM can pass
  `-EngineArgs '--prefill 6144'` for steadier long reads at ~10% slower 32K reads.

## 2026-12-14 (06:55): where this PC sits among RTX 5080s in Basalt's community table

Basalt's [`docs/community/runs/`](https://github.com/jesdga95/basalt/tree/6a844e2/docs/community/runs/qwen4-35b-a3b)
held 155 Qwen4-35B-A3B rows at commit 6a844e2 (06:25 local), two of them new this morning. Every row is
`basalt-bench --community` (preset `community-1`, int8 KV, 66K context, engine defaults, a cold engine per fixture);
they come from other people's PCs, one run each, with open apps and overclocks mostly unstated. A copy without the
submitters' names: [`benchmarks/2026-12-14-community/community-runs.json`](benchmarks/2026-12-14-community/community-runs.json).
This PC's row is the one from 2026-12-13 23:09 ([below](#2026-12-13-late-night-basalts-community-preset-against-other-pcs)),
not submitted.

Every desktop RTX 5080 row on Windows from v0.7.2 or v0.7.3 (one GPU), this PC, and the two Linux Arrow Lake 5080s:

| PC (RTX 5080, NVFP4) | OS, Basalt | RAM | RAM read | prose | struct | conv | decode | 16K prompt | 64K prompt |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Core Ultra 7 265K | Windows 0.7.3 | 47 GB | 124.6 GB/s | 281 | 784 | 312 | 564 | 14,388 | 19,276 |
| Core Ultra 7 265K | Windows 0.7.3 | 47 GB | 82.4 GB/s | 269 | 772 | 335 | 553 | 15,822 | 19,281 |
| Core Ultra 9 285K | Windows 0.7.2 | 127 GB | 61.6 GB/s | 239 | 745 | 333 | 525 | 14,168 | 18,479 |
| Core Ultra 7 265K (a fine-tune, not the base model) | Windows 0.7.3 | 31 GB | 75.8 GB/s | 226 | 654 | 293 | 494 | 12,128 | 16,079 |
| Ryzen 7 9800X3D, PCIe 4 | Windows 0.7.2 | 31 GB | 51.0 GB/s | 236 | 720 | 270 | 494 | 12,681 | 17,793 |
| **This PC**: Core Ultra 9 285K, apps open | Windows 0.7.3 | 32 GB | 78.1 GB/s | 219 | 678 | 275 | 488 | 12,436 | 15,653 |
| Ryzen 9 9900X | Windows 0.7.2 | 31 GB | 71.3 GB/s | 200 | 555 | 207 | 388 | 9,448 | 11,523 |
| Core Ultra 7 265KF | Linux 0.7.3 | 47 GB | 115.4 GB/s | 387 | 907 | 387 | 684 | 20,664 | 22,767 |
| Core Ultra 9 285K | Linux 0.7.2 | 62 GB | 109.0 GB/s | 309 | 885 | 395 | 646 | 19,758 | 22,838 |

Medians over v0.7.2–0.7.3 rows with one GPU, by card and OS:

| Card | Windows rows | Windows decode | Linux rows | Linux decode | Linux ahead | 64K prompt, Windows / Linux |
|---|---:|---:|---:|---:|---:|---:|
| RTX 5080 | 6 | 510 | 10 | 610 | +20% | 18,136 / 18,626 |
| RTX 5070 Ti | 11 | 483 | 8 | 546 | +13% | 16,048 / 16,009 |
| RTX 5060 Ti | 7 | 293 | 4 | 337 | +15% | 8,738 / 9,916 |

The same medians split by RAM size (≤32 GB against more), which the first write-up of this section (ed337a8) skipped:

| Card, OS | ≤32 GB rows | decode | >32 GB rows | decode |
|---|---:|---:|---:|---:|
| RTX 5080, Windows | 3 | 494 | 3 | 553 |
| RTX 5080, Linux | 0 | – | 10 | 610 |
| RTX 5070 Ti, Windows | 3 | 526 | 8 | 482 |
| RTX 5070 Ti, Linux | 4 | 558 | 4 | 476 |
| RTX 5060 Ti, Windows | 2 | 263 | 5 | 293 |
| RTX 5060 Ti, Linux | 1 | 367 | 3 | 332 |

- This PC sits with the other ≤32 GB Windows 5080s (494, 494, 388), and the three with more RAM write 525–564 and read
  64K prompts 18–23% faster. But the 5070 Ti rows go the other way (Windows ≤32 GB 526, larger 482), so RAM size alone
  isn't shown to matter: three rows a side, with different CPUs and RAM speeds. This repo's own measurements say
  something narrower: free RAM at start decides placement, pinning and borrowed-slot coverage; with all experts in
  RAM and the copy pinned, agent writing held at 495–531 across 16.5–20 GiB available, while reading and 500K+
  writing moved with it.
- Overall, Linux rows write 13–20% faster by median on 16 GB cards; matched for RAM size the gap is −1% to +13% (5080
  >32 GB +10%, 5070 Ti ≤32 GB +6%, >32 GB −1%, 5060 Ti >32 GB +13%). The two Linux Arrow Lake 5080s write 646 and 684,
  32–40% above this PC. These rows can't say how much of any gap is the OS (no desktop on the card, no DXGI budget on
  pinned memory) and how much is the rest of the PC.
- From the rows' notes: two of the ten Linux 5080s are overclocked (390–400 W, +375 / +450 MHz core, memory offsets;
  632 and 648), which lifts that median. One Linux 5080 owner ran the same PC at DDR5-4600 and 3600: 588.5 against
  586.8 decode, so RAM speed barely moved writing there. Two Windows 5070 Tis ran the display on the iGPU (41 MiB left
  on the card; 526 on 31 GB, 568 on 61 GB), the option TUNING §1 proposes for this PC.
- Both are documented as options, not applied: a RAM upgrade is a purchase, Linux an install
  ([TUNING §9](TUNING.md#9-more-ram-or-linux-what-basalts-community-table-can-and-cant-say-proposals-only)).

## 2026-12-14 (06:42): a smaller RAM copy buys ~0.7 GiB of guard margin and costs prompt reading

Raw data: [`benchmarks/2026-12-14-resident/`](benchmarks/2026-12-14-resident/) (matrix.json, report.html, console and
engine logs), sweep [`config/sweeps/resident-budget.json`](../config/sweeps/resident-budget.json). `long` with
serve.ps1's defaults (8K chunks, Basalt's 2048 reserve) and Basalt's own RAM copy against `--resident-budget-gib 8` and
`7.6`, two rounds in rotation, 06:33–06:42, 16,514–17,209 MiB available before load, 1,336–1,373 MiB VRAM in use,
reasoning off. Basalt's RAM copy is the RAM tier (7.5 GiB of experts the GPU doesn't hold, the same in every start)
plus RAM copies of GPU slots that prompt reads borrow ("lend copies"); the cap only removes lend copies.

| RAM copy | lend copies | free after load (above the 2,048 MiB guard) | code | struct | agent write | agent read | read 32K | read 128K |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Basalt's own: 8.41 / 9.28 GiB | 451 / 959 | 3,614 / 3,387 MiB (1,566 / 1,339) | 402 / 421 | 514 / 528 | 508 / 536 | 12,774 / 15,670 | 15,489 / 17,953 | 16,189 / 17,182 |
| capped at 8 GiB | 191 / 185 | 4,162 / 4,210 MiB (2,114 / 2,162) | 391 / 385 | 522 / 517 | 523 / 516 | 11,815 / 11,907 | 13,282 / 14,362 | 16,015 / 16,293 |
| capped at 7.6 GiB (7.68) | none | 4,492 / 3,809 MiB (2,444 / 1,761) | 397 / 398 | 510 / 530 | 497 / 486 | 11,545 / 11,213 | 14,946 / 12,874 | 15,637 / 15,528 |

Output and prompt tok/s, client medians; each cell is round 1 / round 2.

- **Basalt's own copy grows into whatever RAM is free**, so the margin above the guard stays at ~1.3–1.5 GiB however
  much RAM the start sees (8.41 GiB with 451 lend copies at 16,514 MiB available, 9.28 GiB with 959 at 17,028). A cap
  keeps the rest free: ~2.1 GiB above the guard at 8 GiB (both rounds); 1.7–2.4 GiB at 7.6, where the desktop moved by
  ~1 GiB during the second load.
- **The cost is prompt reading, not writing.** Every prompt read lends GPU slots, and a lent slot without a RAM copy is
  read back from the file. Agent reading (23K tokens) fell from 12,774–15,670 to 11,213–11,907 tok/s, 32K prompts from
  15,489–17,953 to 12,874–14,946 (4–28% per round), 128K by 1–10%. Writing moved little: struct and agent write
  overlap, code ran 1–9% lower (385–398 against 402–421).
- **So the default stays.** A static cap buys ~0.7 GiB, less than the ~2.2 GiB the desktop took during the 03:59 run,
  and costs up to a quarter of mid-size reading on every request. For a machine whose desktop grows a lot while the server
  runs, `-EngineArgs '--resident-budget-gib 8'` is the trade on offer. The better fix is upstream: let the guard drop
  lend copies (~1.7 MiB each: 1.28 GiB for the 774 between 959 and 185) when RAM runs short, instead of refusing
  requests; the draft's question 4 now cites these numbers.

## 2026-12-14 (06:21): MATH-500 and AIME 2025, reasoning on: thinking is worth it on hard problems

**Regraded at 08:05**: MATH-500 is now 495 (reasoning on) and 467 (off) for `long`; the figures below are as first
written ([08:05](#2026-12-14-0805-math-500-and-aime-with-reasoning-on-every-mode-same-answers-mtp-writes-slower)).

`long` only, reasoning on with the model card's sampling, one answer each: `matrix.py --configs nvfp4:long --evals
math500,aime25 --reasoning on`. Caps 32,768 tokens for MATH-500 and 40,960 for AIME (Basalt keeps 8,192 / 10,240 for
the answer, so thinking gets up to 24,576 / 30,720). Start at 05:57 with 17,282 MiB available, 1,290 MiB VRAM in use
before load, 8K chunks. Raw data: `console-7-math-reasoning-on.log`, `evals/*-reason-on.jsonl`.

| Set | reasoning off | reasoning on | flips off → on | write tok/s | overall tok/s | median tokens (thinking) | longest thought | wall |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| MATH-500 | 466 / 500 (93.2%) | **492 / 500 (98.4%)** | +30 / −4 | 509 | 407 | 415 (164) | 24,576 (budget, 3 times) | 20.7 min |
| AIME 2025 | 12 / 30 | **29 / 30** | +17 / −0 | 434 | 397 | 4,219 (3,571) | 30,720 (budget, twice) | 9.2 min |

- **Thinking pays on hard problems**: MATH-500 level 5 goes from 119 to 130 of 134 and level 4 from 115 to 128 of 128
  (levels 1–5 with reasoning on: 43 / 43, 87 / 90, 104 / 105, 128 / 128, 130 / 134). On AIME it turns 12 of 30 into
  29: every problem right without thinking stays right, 17 more. The easy sets (GSM8K, HumanEval) gained only a few.
- **The cost is time, not speed**: writing holds 434–509 tok/s, but a hard AIME problem thinks for up to 30,720 tokens
  (~70 s); the median is 3,571 thinking tokens (~8 s). Two AIME thoughts and three MATH-500 thoughts reached Basalt's
  thinking budget; the budget closed them and each still answered (MATH-500: all three right; AIME: one right, one
  wrong).
- **Read 29 / 30 with care**: AIME 2025 has been public since February 2025, and seven of the right answers came after
  fewer than 600 thinking tokens (six of them also right with reasoning off). The set separates reasoning on from off; it doesn't rank this model against others.
- **Grading**: the answers with reasoning on are wordier (`\tan A = 2`, `(E) Hyperbola`, `12^{\text{th}}\ \text{grade}`,
  a remark after the result); 10 of the first 18 MATH-500 misses were right, and the grader now accepts those forms
  (commit 9c7238d). Every AIME answer was checked by hand. Of the 8 MATH-500 misses left, 5 are wrong (four wrong values,
  one with two extra roots) and 3 are right in a form the grader doesn't read: a vector in `i, j, k` form and two
  intervals written as inequalities (`3 < \lambda \le 4` against `(3,4]`).
- Free RAM held: lowest 2,651 MiB available during the AIME set, 603 MiB above the RAM guard.

## 2026-12-14 (05:42): MATH-500 and AIME 2025, reasoning off: still no difference between modes

**Regraded at 08:05**: MATH-500 is now 467 / 464 / 469 (`long` / `fast` / `mtp`); the figures below are as first
written ([08:05](#2026-12-14-0805-math-500-and-aime-with-reasoning-on-every-mode-same-answers-mtp-writes-slower)).

GSM8K and HumanEval sit at 93–99% on every mode, so `evals.py` gained two harder sets (pinned in `config/pins.json`):
MATH-500, 500 competition problems in five levels, graded on the last `\boxed{}`; and AIME 2025, 30 problems with
integer answers. `matrix.py --evals math500,aime25 --reasoning off`, one greedy answer each, caps 4,096 (MATH-500) and
16,384 tokens (AIME). Starts at 05:00 / 05:14 / 05:27 with 17,599 / 17,629 / 17,714 MiB available, ~1.3 GiB VRAM in
use before load, serve.ps1's defaults (8K chunks). Raw data in [`benchmarks/2026-12-14-evals/`](benchmarks/2026-12-14-evals/)
(`console-5-math-reasoning-off.log`, `evals/math500-*`, `evals/aime25-*`).

| Mode | MATH-500 right | first grade | write tok/s | overall | drafts accepted | hit 4,096 | AIME 2025 right | write tok/s | median tokens |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| long (NVFP4 KV) | 466 / 500 (93.2%) | 451 | 484 | 408 | 80% | 4 | 12 / 30 | 456 | 1,355 |
| fast (int8 KV) | 463 / 500 (92.6%) | 450 | 489 | 411 | 80% | 8 | 14 / 30 | 451 | 1,238 |
| mtp (int8 KV, MTP drafter) | 466 / 500 (93.2%) | 454 | 457 | 415 | 76% | 9 | 14 / 30 | 458 | 1,186 |

- **No mode changes accuracy here either.** Between any two modes, 12–17 MATH-500 problems flip each way (`fast`
  against `long` +14 / −17, `mtp` against `long` +16 / −16, `mtp` against `fast` +15 / −12). AIME's 12–14 of 30 differ
  by two problems, and one AIME problem is 3.3 points.
- **The first grader was too strict on 12–15 answers per mode**, all checked by hand: lists in another order (`-2, 1`
  against `1,-2`), `\mathbf{v} = \begin{pmatrix}-\frac{1}{3}...` against `-1/3`, a scalar in front of a vector,
  `4210_5` against `4210_{5}`, units (`864 \mbox{ inches}^2`), `12^{\text{th}}`, `\frac9{19}`, `9a + 11` against
  `11+9a`, `1 \pm \sqrt{19}` against the two roots, and replies with no box (a bare `64` or `(E)` on the last line).
  Two replies on `long` end inside the box (`\boxed{1+\sqrt{19}, 1-\sqrt{19}`): each of 14 replies checked against the
  server's `/tokenize` is one token longer than its text (the end token), these two included, so the model stopped
  there and nothing was lost in the stream. The
  grader now closes such a box. `evals.py --regrade` grades saved answers again; "first grade" is the score before (AIME: one more on `fast`,
  a bare `70`). The scores here are from the final grader (06:21, after the reasoning-on round below added more forms);
  `evals.py --selftest` checks it.
  No answer went from right to wrong, and all 500 reference solutions still grade right.
- **By level** (`long`): 42 / 43, 89 / 90, 101 / 105, 115 / 128, 119 / 134 for levels 1–5. The misses are real
  mistakes in the harder half, plus 4–9 replies per mode cut off at 4,096 tokens.
- **The MTP drafter's deficit shrinks with longer answers**: −20% on GSM8K (78-token answers), −10% on HumanEval
  (~160), −6% on MATH-500 (~300), none on AIME (~1,200): 457–458 against 451–489 tok/s. (With reasoning on it grows
  again, to 12–13% on MATH-500: 08:05.)

## 2026-12-14 (05:00): accuracy, reasoning on: a few more right, mostly on HumanEval

Same harness, `matrix.py --evals gsm8k,humaneval --eval-limit 250 --reasoning on`: the first 250 GSM8K problems and
all 164 HumanEval, reasoning on with the model card's sampling (temperature 1.0, top-p 0.95, top-k 20), so a rerun
would give different answers. Caps 16,384 tokens (Basalt keeps 4,096 of them for the answer). Starts at 04:38 / 04:46 /
04:53 with 18,550 / 17,810 / 18,035 MiB available, ~1.3 GiB VRAM in use before load, serve.ps1's defaults (8K chunks).
Raw data in [`benchmarks/2026-12-14-evals/`](benchmarks/2026-12-14-evals/) (`console-4-reasoning-on.log`,
`evals/*-reason-on.jsonl`).

| Mode | GSM8K right (95% interval) | same 250, reasoning off | write tok/s | overall tok/s | HumanEval right (95% interval) | reasoning off | write tok/s | overall tok/s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| long (NVFP4 KV) | 248 / 250, 99.2% (97.1–99.8) | 242 | 516 | 358 | 159 / 164, 97.0% (93.1–98.7) | 152 | 492 | 324 |
| fast (int8 KV) | 243 / 250, 97.2% (94.3–98.6) | 244 | 516 | 359 | 155 / 164, 94.5% (89.9–97.1) | 153 | 495 | 347 |
| mtp (int8 KV, MTP drafter) | 243 / 250, 97.2% (94.3–98.6) | 243 | 435 | 329 | 157 / 164, 95.7% (91.5–97.9) | 153 | 450 | 331 |

- **Thinking helps a little, on every mode.** Against the same problems with reasoning off: `long` +7 / −1 on GSM8K
  and +10 / −3 on HumanEval, `fast` +2 / −3 and +7 / −5, `mtp` +2 / −2 and +9 / −5. On HumanEval all three gain 2–7
  problems; on GSM8K only `long` gains.
- **It costs little time here**: the model thinks briefly on these easy problems, a median 54–75 thinking tokens
  (median answers 150–158 tokens on GSM8K, 280–320 on HumanEval, about twice reasoning off). A few runs go long: two
  thoughts hit Basalt's 12,288-token thinking budget (GSM8K 119 on `long`, HumanEval/32 on `mtp`); the budget closed
  them and both still answered (the first right, the second wrong). Nothing hit the cap, no request failed.
- **`long` scored highest, but one run of each can't separate the modes**: 248 against 243 on GSM8K (Fisher exact
  p = 0.18), 159 against 155 on HumanEval (p = 0.41), and the intervals overlap. A second run of `long` and `fast`
  (05:42 / 05:49, below) reversed the order. The two GSM8K problems `long` missed (12: "before he starts
  earning", 242: counting the letters read as written) are missed by every mode; so is HumanEval/145 (both ways).
  HumanEval/32 (`find_zero`) passes on every mode with reasoning off and fails on every mode with it on, three different
  ways (a time-out, a wrong root, a syntax error after the thinking budget closed). `fast`'s five other GSM8K misses are wrong answers too, not grading errors.
- **Writing is slower than with reasoning off, most on code**: `long` / `fast` write 516 tok/s on GSM8K (540–543
  off) and 492–495 on HumanEval (625–629 off); fewer drafts are accepted (79% against 82–83% on GSM8K, 86–87% against
  92–93% on HumanEval). `mtp` writes 435 / 450 (430 / 562 off), 9–16% under the other two.
- Free RAM held: the lowest sample during a set was 2,768 MiB available (`long`), 720 MiB above the RAM guard.
- **A second run settles it: the modes are equal** (`@r2`, `console-6-reasoning-on-r2.log`). Starts at 05:42 / 05:49 (17,676 / 16,543 MiB available, every
  expert still in RAM or VRAM): `long` 248 → 242 on GSM8K (+0 / −6) and 159 → 157 on HumanEval (+4 / −6); `fast` 243 →
  245 (+2 / −0) and 155 → 160 (+7 / −2). With sampling on, one config moves by up to 6 problems between runs, more than
  the gaps between modes. Over the five reasoning-on runs, 241 of the 250 GSM8K problems were right every time, 2
  never, 7 sometimes; HumanEval 143 / 1 / 20 of 164.

## 2026-12-14 (04:40): accuracy, reasoning off: every mode answers the same

Raw data: [`benchmarks/2026-12-14-evals/`](benchmarks/2026-12-14-evals/) (matrix.json, matrix.md, every answer in
`evals/*.jsonl`, server and engine logs). New [`scripts/evals.py`](../scripts/evals.py) through `matrix.py --evals
gsm8k,humaneval --reasoning off`: GSM8K's 1,319 test problems (graded on the final number) and HumanEval's 164
functions (graded by running the dataset's tests on the function written, in `python -I` with file and process calls
disabled), one greedy answer each. Both sets are old and very likely in the training data, so they compare this
repo's modes, not the model. Starts at 04:12 / 04:21 / 04:29 with 19,053 / 18,852 / 18,680 MiB available, ~1.3 GiB
VRAM in use before load, serve.ps1's defaults (8K chunks, Basalt's 2048 reserve).

| Mode | GSM8K right | write tok/s | drafts accepted | HumanEval right | write tok/s | drafts accepted |
|---|---:|---:|---:|---:|---:|---:|
| long (NVFP4 KV) | 1,268 / 1,319 (96.1%) | 540 | 82% | 152 / 164 (92.7%) | 629 | 92% |
| fast (int8 KV) | 1,273 / 1,319 (96.5%) | 543 | 83% | 153 / 164 (93.3%) | 625 | 93% |
| mtp (int8 KV, MTP drafter) | 1,269 / 1,319 (96.2%) | 430 | 74% | 153 / 164 (93.3%) | 562 | 89% |

- **No mode changes accuracy measurably.** Problem by problem, `long` → `fast` gained 10 and lost 5 GSM8K answers
  (HumanEval +4 / −3), `long` → `mtp` +13 / −12 (+4 / −3). Two starts of the *same* config (`long`, 8K chunks, ~19
  GiB; the soak start at 04:06 against this one) differ by +3 / −8 on the 700 problems both answered, and agree word
  for word on only 202 of the 700 answers: greedy decoding, but each start places experts differently and the GPU
  rounds differently from the CPU (Basalt says so at start), so the text drifts and correctness moves by ~1–2% of
  problems between any two starts. Differences under ~1.5 points on GSM8K are noise here.
- **The MTP drafter is the slow one on short answers**: 430 against 540–543 tok/s on GSM8K (−20%), 562 against
  625–629 on HumanEval (−10%), accepting fewer drafts (74% against 82–83%). `long` and `fast` write at the same speed;
  their KV precision only matters for long prompts (02:41).
- Answers are short with reasoning off: a median 78 tokens for GSM8K and ~160 for HumanEval, so the time to first
  token (0.12–0.15 s) is a large share and overall throughput is 274–350 tok/s of output against the 430–629 tok/s
  while streaming.
- All 12 HumanEval misses on `long` are wrong code (assertion or index errors), none a harness artifact; the harness
  passes all 164 canonical solutions.
- The first try at this (03:59) broke after ~320 questions when Basalt's RAM guard started refusing every request:
  see the next section.

## 2026-12-14 (04:10): a long run of short requests, and the RAM guard

Raw data: `nvfp4:long@guard-stop` and `nvfp4:long@soak-def` in [`benchmarks/2026-12-14-evals/`](benchmarks/2026-12-14-evals/)
(guard-stop is not a score: 992 of its 1,319 GSM8K requests and all 164 HumanEval ones were refused), sweep
[`config/sweeps/soak-short.json`](../config/sweeps/soak-short.json).

- **03:59, 20,980 MiB available at start** (serve.ps1: `--ram-reserve-mib 3072`, 16K chunks): 314 of the first 327
  GSM8K answers right at 521 tok/s, then from 04:02:20 Basalt refused every request: "RAM low (2,778–3,005 MiB free
  < 3,072 MiB guard): request stopped; other programs took 1,491–1,718 MiB since the engine was ready". Before that
  the guard had given back its mapped experts view, waited out ten short dips (up to 30 s each) and dropped a parked
  conversation and some checkpoint blocks. A 5 s sampler showed Basalt's private bytes (18,605–18,704 MiB) and the
  system's commit charge flat while Windows' available RAM fell from 4,989 to 2,868 MiB; the desktop's idle available
  RAM was 21,375 MiB at 03:58 and 19,167 MiB at 04:12, with no process, kernel pool (5.5 GB paged, 1.78 nonpaged) or
  other app's GPU memory (138–151 MiB shared) showing where ~2.2 GiB went.
- **04:06, 19,423 MiB available** (Basalt's 2048 reserve, 8K chunks): 700 questions, none refused, 677 right
  (96.7%), 531 tok/s. Free RAM slid 3,298 → 2,910 MiB over them (~0.55 MiB a request) with Basalt's working set,
  private working set and private bytes flat. The full reasoning-off runs above (1,483 requests per start) were
  refused nothing either.
- **What it means for use:** a start leaves ~1.2–2.3 GiB free above the guard whatever the reserve. If other programs
  take more than that while the server runs, every request is refused until RAM comes back or the server restarts:
  the guard sheds what it can but never shrinks the expert copy. Restarting the server re-sizes the copy to the RAM
  there is. Asked upstream (draft, not posted): could the guard shed lend copies instead of refusing.

## 2026-12-14 (04:00): recall and writing at 697K tokens

Raw data: [`benchmarks/2026-12-14-longctx/`](benchmarks/2026-12-14-longctx/) (`nvfp4:max@lc695-1..3`, console in
`console-9.log`, sweep [`config/sweeps/longctx-700.json`](../config/sweeps/longctx-700.json)). `max` with serve.ps1's
defaults plus `--conversation-cache-min-free-mib 8192 --decode-timing --wait-stats`, 3 starts of 2 runs of
`--longctx 655360` (697,221–697,454 prompt tokens), reasoning off. 20,351 / 21,331 / 21,483 MiB available
(19.9–21.0 GiB, no ballast), 1,284–1,305 MiB VRAM in use before load, 16K prompt chunks, RAM copy pinned
(11.41–11.65 GiB, 2,284–2,429 slot copies).

| Start · run | read tok/s | write tok/s | recall | at 10% / 50% / 90% | CPU wait / window | one CPU expert | hits |
|---|---:|---:|---:|---|---:|---:|---:|
| 1 · 1 | 12,431 | 367 | 97% | 90% / 100% / 100% | 4.7 of 17.5 ms | 105 µs | 93.0% |
| 1 · 2 | 12,865 | 376 | 67% | 0% / 100% / 100% | 3.9 of 16.3 ms | 98 µs | 94.0% |
| 2 · 1 | 13,163 | 346 | 67% | 0% / 100% / 100% | 4.7 of 17.6 ms | 109 µs | 92.9% |
| 2 · 2 | 13,289 | 396 | 97% | 90% / 100% / 100% | 4.0 of 16.5 ms | 103 µs | 93.6% |
| 3 | | | | stopped by the RAM guard | | | |

- **Recall at 697K: 97% or 67%, nothing between.** The middle and latest spans were right in all 4 runs; the span
  10% of the way in either lost its first two records (97%) or went whole: one run invented all 20 values, one
  invented the first and copied the next 19 one or two records off. With 556K (median 98%, 15 runs) and 839K (median
  65%, 10 runs), recall starts to fall between 556K and 697K, oldest text first. The first record of the 10% span was
  wrong in all 4 runs, as in 11 of 15 at 556K.
- **Writing at 697K: 346–396 tok/s (median 372)**, between 556K (506) and 839K (263 with the pin rule). The KV took
  ~2,890 of ~6,000 expert-cache slots, ~460–600 more than the RAM copy covers, so the CPU waited 3.9–4.7 ms per window
  (0.8–2.3 at 556K, 8.8–11.5 at 839K).
- **Start 3's request was stopped by the RAM guard** at 3,470 MiB free under serve.ps1's 3,584 MiB reserve ("other
  programs took 1,552 MiB since the engine was ready"). In start 2, sampled every 5 s, Windows' available RAM sat
  at 3,085–3,656 MiB through both requests: never more than ~70 MiB above that reserve, and at times under it (the
  guard reads free RAM its own way and lets short dips pass: its log has many "RAM low ... RAM back" pairs).
- **Memory commit during a start** (sampled every 5 s through starts 2 and 3): the system's commit charge went from
  ~38,200 MiB idle to 62,542–69,592 MiB (37.3 → up to 68.0 GiB). Basalt's own private bytes were 17,994–18,877 MiB;
  the rest fits the driver backing its VRAM with commit (TUNING §4). The system-managed page file grew from 18,122 MB
  to 31,218–38,817 MB during the start, free commit stayed at 227–2,002 MiB (227 while start 3 loaded), and each stop
  gave it back (18,122 MB again). Windows grows the page file as commit runs short, so nothing failed, but ~20 GB of
  C: comes and goes with every start, and a program asking for memory in a 227 MiB moment could be refused.

## 2026-12-14 (03:37): past ~560K tokens, a larger unpinned RAM copy writes 21% faster

Raw data: [`benchmarks/2026-12-14-longctx/`](benchmarks/2026-12-14-longctx/) (`nvfp4:max@pin-*`, sweep
[`longctx-pin.json`](../config/sweeps/longctx-pin.json), console in `console-8.log`), 03:37–03:49, alternating
starts, 2 runs of `--longctx 786432` (838,812–838,940 prompt tokens) each, all with `--conversation-cache-min-free-mib
8192 --decode-timing --wait-stats`. 20,914–21,798 MiB available (no ballast), 1,287–1,328 MiB VRAM in use before load.
At this much RAM `serve.ps1` raises `--ram-reserve-mib` (2,816 and 3,328 here) to keep Basalt's RAM copy under the pin limit;
the other variant passes Basalt's own 2048, which makes the copy ~1.6 GiB larger and pageable.

| RAM copy | write tok/s, each run | read tok/s | decode window | CPU wait per window | one CPU expert lands after |
|---|---|---:|---:|---:|---:|
| pinned, 11.31–11.45 GiB, 2,205–2,283 slot copies (`serve.ps1`'s rule) | 257, 269 · 255, 289 (median 263) | 11,643 | 23.0–25.4 ms | 9.8–11.5 ms | 115–139 µs |
| pageable, 13.02–13.04 GiB, 3,235–3,248 slot copies (`--ram-reserve-mib 2048`) | 318 · 312, 334 (median 318) | 11,905 | 17.7–20.2 ms | 3.9–4.8 ms | 69–81 µs |

- **The larger copy writes 839K prompts 21% faster** (no overlap between runs) and reads them 2% faster. An 839K
  prompt's KV takes ~3,500 expert-cache slots: the pinned copy covers ~2,250 of their experts, the larger one ~3,240,
  so far fewer come from the SSD, and the wait for the CPU drops by more than half.
- **It costs RAM headroom**: one of its four requests was stopped by Basalt's RAM guard (free RAM 1,764 MiB, "other
  programs took 2,540 MiB since the engine was ready"). Basalt computes "other programs" as the drop in available RAM
  minus the growth of its own working set, so memory the GPU driver or the kernel takes on its behalf would count
  there too; which it was isn't measured.
- **Up to ~560K the pinned copy is the better choice**: it already covers what a 556K prompt's KV takes (~2,280
  slots), and a pageable copy writes short prompts 4.5–8.5% slower (2026-12-13). So `serve.ps1` keeps the pin rule;
  for prompts well past 560K on `max` with ~21 GiB available, `-EngineArgs '--ram-reserve-mib 2048'` is the faster
  setting (TUNING §6).
- Recall at 839K over all 10 runs so far (these 7 and the 03:30 section's 3): median 65%; 2 runs reached 93–97%; the
  span 90% in was right in all 10, the span 10% in was lost (≤40%) in 6.

## 2026-12-14 (03:30): recall at 839K tokens

Raw data: [`benchmarks/2026-12-14-longctx/`](benchmarks/2026-12-14-longctx/) (`nvfp4:max@lc780`, console in
`console-7.log`). `max` with `--conversation-cache-min-free-mib 8192 --decode-timing --wait-stats`, 3 runs of
`--longctx 786432` (838,841–839,075 prompt tokens), reasoning off. 21,502 MiB available (21.0 GiB, no ballast),
1,253 MiB VRAM in use before load, RAM copy pinned (11.32 GiB, 2,252 slot copies).

| Run | read tok/s | write tok/s | recall | at 10% / 50% / 90% |
|---|---:|---:|---:|---|
| 1 | 11,589 | 272 | 67% | 0% / 100% / 100% |
| 2 | 11,411 | 268 | 33% | 0% / 0% / 100% |
| 3 | 11,956 | 282 | 33% | 0% / 0% / 100% |

- **Recall falls between 556K and 839K**: the span 10% of the way in failed in all three runs and the middle in two,
  each with invented values (no shifted copies); the span 90% in, the most recent text, was right every time. At
  556K the median was 98% (15 runs), at 1.02M 33–35%.
- **Writing at 839K: 268–282 tok/s.** The KV took ~3,510 of the expert cache's ~6,000 slots, ~1,260 more than the
  RAM copy covers even at 21.0 GiB available, so the CPU-held experts again set the pace: 8.8–10.0 ms of each
  22.6–24.2 ms window waiting for them, expert-cache hits 90.6–91.0%, one CPU expert 121–137 µs.

## 2026-12-14 (03:07): long prompts write at half speed on less free RAM

Raw data: [`benchmarks/2026-12-14-longctx/`](benchmarks/2026-12-14-longctx/) (`nvfp4:max@hist-*` and `@histdt-*`;
sweeps [`longctx-history.json`](../config/sweeps/longctx-history.json) and
[`longctx-history-dt.json`](../config/sweeps/longctx-history-dt.json), the second with `--decode-timing
--wait-stats`), 03:07–03:28. `scripts/ballast.py` held RAM at the 02:11 start's level: every start began at
17,994–18,218 MiB available (17.6–17.8 GiB), with a RAM copy of 9.6–9.8 GiB holding 1,211–1,328 slot copies (the
02:56 starts at 19.3–20.3 GiB: 2,243–2,392). 1,244–1,285 MiB VRAM in use before load; `max` (1M ceiling) with
`--conversation-cache-min-free-mib 8192`; 2 runs per prompt size. "33K, 135K, 556K" reads the sizes in the 02:11
start's order; "556K only" reads just that. 4 starts of each:

| 556K prompts | write tok/s, each run | read tok/s | decode window | CPU wait per window | one CPU expert lands after |
|---|---|---|---:|---:|---:|
| 19.3–20.3 GiB, 556K only (02:56 section, 12 runs) | 456–542, median 506 | 12,721–14,495 | 12.6–13.9 ms | 0.8–2.3 ms | 87–101 µs |
| 17.75 GiB, 556K only (7 runs) | 319–381, median 360 | 10,988–11,733 | 18.0–19.6 ms | 5.3–6.9 ms | 157–167 µs |
| 17.75 GiB, 33K, 135K, 556K (5 runs) | 250–303, median 258 | 10,817–12,288 | 23.5–28.3 ms | 8.4–11.8 ms | 221–255 µs |

Decode-timing columns: the `histdt` starts and the 02:56 starts. Expert-cache hits were 95.2–96.9% in every run that wrote a full answer.

- **The 02:11 start's slow writing is reproduced** (250–303 tok/s against its 256–285), and it is mostly free RAM:
  the same 556K prompt alone writes 29% slower at 17.75 GiB than at 19.3+ (median 360 against 506), and reads
  19% slower (median 11,331 against 13,936). Reading 33K and 135K first costs another 28% (258 against 360). At 33K and 135K themselves the
  starts at 17.75 GiB write 634–711 tok/s, as at more RAM.
- **Where the time goes: the CPU-held experts.** The GPU's share of a window hardly changes; the wait for the CPU
  grows from ~1–2 ms to 5–12 ms, and one expert takes 157–255 µs on the CPU instead of 87–101. The CPU is computing
  the same share of experts (the hit rate is the same) at under half speed, which is what reading their weights from
  the SSD instead of RAM looks like. From Basalt's source: a long prompt's KV cache takes the expert cache's last
  slots (556K: ~2,280 of ~6,000), and Basalt's RAM copy holds those slots' experts only as far as it was sized at
  start (1,211–1,328 here, 2,243–2,392 at 19.3+ GiB); the rest get RAM only if there is room above Basalt's floor at
  that moment, else the CPU reads them from the mapped model file. Why the earlier 33K and 135K requests make it worse
  isn't settled (the KV took its slots in three steps instead of one).
- **The RAM guard** stopped 2 of the 556K requests at 17.75 GiB (and the start's next one was then not sent), each
  time reporting that "other programs took 1,476–1,712 MiB since the engine was ready", with the ballast fixed. Whether that is the desktop or Basalt's
  own reads of the model file counted as someone else's isn't measured. One more run stopped writing by itself after
  one record.
- **Recall at 17.75 GiB** looked worse (8 of 13 runs lost at least one span, against 6 of 15 at 19.3+ GiB), but
  that difference is within chance at these counts (Fisher p = 0.45), and nothing in the computation differs: the
  GPU waits for every CPU expert (Basalt's doorbell spin has no timeout), and the CPU's share is the same.
- **Recall at 33K and 135K, across every saved run so far**: 33K 11 of 11 exact; 135K 9 of 11 at 97–100%, the other
  2 copied the 10% span one record off.
- `serve.ps1 -Mode max` now warns below 19.3 GiB available that prompts past ~500K tokens write at about half speed.

## 2026-12-14 (02:56): a 1M context ceiling costs nothing at 556K; how recall fails there

Raw data: [`benchmarks/2026-12-14-longctx/`](benchmarks/2026-12-14-longctx/) (`nvfp4:max@cl1m-1/-2`: `max` as
shipped, 1M ceiling; `@cl576-1/-2`: `--max-context 589824`), alternating starts 02:56–03:07, all four with
`--conversation-cache-min-free-mib 8192 --decode-timing --wait-stats`, 3 runs of `--longctx 524288` each
(555,465–555,695 prompt tokens), reasoning off. 19,722–20,820 MiB available (the second rotation 0.8–1.0 GiB more),
1,248–1,271 MiB VRAM in use before load, RAM copy pinned (11.3–11.5 GiB). Medians per start:

| Ceiling | read tok/s, starts 1 · 2 | write tok/s, starts 1 · 2 | expert-cache hits | recall, each run (start 1 · start 2) |
|---|---:|---:|---:|---|
| 1M (`max`) | 13,554 · 14,212 | 493 · 508 | 95.3–96.9% | 92, 65, 98 · 98, 67, 67% |
| 576K | 13,048 · 14,494 | 503 · 533 | 95.4–96.8% | 100, 67, 98 · 60, 98, 100% |

- **The ceiling doesn't matter**: writing 506 tok/s with either (median of 6 runs; 456–518 against 483–542), reading
  13,343–14,436 against 12,721–14,495 (576K 4% slower in one rotation, 2% faster in the other). So the 02:11 start's
  slow writing at 556K (256–285 tok/s) came from something else: the next section up.
- **A decode window at 556K** takes 12.6–13.9 ms (short prompts: ~10–12, 01:21 section), 84–86% of it the GPU's
  verify pass, 0.8–2.3 ms of it waiting for CPU-held experts, 6.3–6.9 tokens per window. The first request of a start
  waits most (1.9–2.3 ms): Basalt's adaptive tier copies 7.2–7.6 GiB of experts into the shrunken GPU cache during it,
  5.0–5.9 GiB during the later ones.
- **How recall fails at 556K**, over 15 NVFP4 runs (these 12, rebuilt from their seeds, and `@kvn`'s 3): 8 runs
  recalled ≥98%, one 92%, and 6 lost a whole span of 20 records. 3 of those spans have invented values; the other 3
  copy the right values one record off (two +1, one −1). The middle span failed most often (3 of 6), as at 1.02M. The
  answer's first record was invented in 11 of the 15 runs. Median recall 98%.

## 2026-12-14 (02:47): the prompt chunk at 19.0 GiB, and `serve.ps1`'s switch moves down

Same folder and method ([`chunk-19.json`](../config/sweeps/chunk-19.json), 2 variants × 3 rotations, 02:47–02:56,
console in `console-c19.log`). The ballast held 344–1,396 MiB; the 16K starts began at 19,328–19,440 MiB available
(18.9–19.0 GiB), the 8K starts at 19,435–19,513 (19.0–19.1); 1,244–1,299 MiB VRAM in use before load; kernel pools
5.4–5.5 GB paged / 1.8 GB nonpaged; RAM copy pinned (11.0–11.2 GiB) and nothing on the SSD in all six. Medians across
starts; write is the median of all 9 runs:

| Prompt chunk | Agent read | 4K | 32K | 128K | Agent write | Borrowed slots without a RAM copy |
|---|---:|---:|---:|---:|---:|---:|
| `--prefill 16384` | **18,741** | **13,974** | **19,151** | **18,936** | **525** | 0 (the copy holds 2,058–2,112 of 2,004) |
| `--prefill 8192` | 17,991 | 13,483 | 18,421 | 18,322 | 519 | 0 (2,152–2,205 of 1,143) |

- **16K still reads 3–4% faster at 19.0 GiB**: agent prompt +4%, 32K +4%, 128K +3%, with no overlap between starts
  (16K 18,718–18,764 / 19,122–19,363 / 18,718–18,987; 8K 17,696–18,385 / 18,216–18,489 / 18,025–18,331). 4K and
  writing overlap.
- Its copy still covered the 2,004 slots a 16K chunk borrows, by 54–108, at 18.9–19.0 GiB. The straight line from
  18.0 and 19.5 GiB had put the edge at ~19,450 MiB; the copy grows faster than that between 18.0 and 19.0.
- **`serve.ps1` now switches at 19.0 GiB** (was 19.6): `--prefill 16384` from 19.0 GiB available, 8192 below. Every
  16K start here sat under 19.0 and was covered, so the line keeps ~0.1 GiB of margin. Close to the edge the cost of
  either chunk is a few percent; well below it (18.0 GiB) 16K loses 19%. The `--ram-reserve-mib` rule (above 19.6
  GiB, for the pin limit) is unchanged.

## 2026-12-14 (02:41): int8 against NVFP4 KV cache at 556K tokens

Raw data: [`benchmarks/2026-12-14-longctx/`](benchmarks/2026-12-14-longctx/) (`nvfp4:max@kvn` and `@kvi`; answers
in `longctx/`). `max` with the context ceiling cut to 576K (`--max-context 589824`) so that int8 fits (Basalt's
cache ceiling: 4.1 GiB NVFP4, 6.7 GiB int8), and `--conversation-cache-min-free-mib 8192` so the idle slot can't
keep a finished 556K conversation in RAM (the previous section's failure). `--longctx 524288` (555,574–555,724 prompt
tokens), 3 runs each, reasoning off, greedy. Back to back at 02:41 and 02:44: 19,721 / 19,623 MiB available,
1,247–1,248 MiB VRAM in use before load, RAM copy pinned (11.3 GiB) in both. Medians of 3 runs:

| KV cache | read tok/s | write tok/s | drafts accepted | expert-cache hits | recall, each run | recall at 10% / 50% / 90%, all runs |
|---|---:|---:|---:|---:|---|---|
| NVFP4 (4-bit, the default) | **13,723** | **503** | 93% | 95.6–96.7% | 98%, 65%, 98% | 95% / 100% / 67% |
| int8 | 9,516 | 264 | 93% | 85.9–87.1% | 95%, 98%, 98% | 93% / 98% / 100% |

- **At 556K the 4-bit KV cache costs no recall**: each cache read back 98% in two of three runs. NVFP4's 65% run
  copied the 90% span one record late: every line there carried the next record's values under its own number (20
  lines). The first record of the answer was wrong in all three NVFP4 runs and two of the three int8 runs; the other
  int8 misses were single lines.
- So the cache's precision doesn't explain lost recall at 556K. Whether it does at 1.02M (a third recalled) can't be
  tested here: int8 at 1M would need ~12 GiB of the card's 16 for the cache alone.
- **int8 reads 31% and writes 47% slower**: its cache is 2.6 GiB larger at this ceiling, and the room comes out of the
  GPU's expert cache (hits 86–87% against 96–97%). NVFP4 stays the long-context cache.
- **The grader, again:** five of the six answers wrote the 60 records on one line, not one per line as asked, and the
  line-based grader scored them 0%. `bench.py` now splits an answer at each "Record N:"; all six were re-graded from
  the saved answers (the 02:20 start's saved answers grade the same as before). Answer files now begin with the
  prompt's session seed, so any record of the document can be rebuilt (`bench.longctx_record`).
- NVFP4 wrote 503 tok/s here at 556K, against 256–285 in the 02:11 start with the full 1M ceiling, at the same
  expert-cache hit rate (96%). Being tested: 1M against 576K ceiling, alternating starts.

## 2026-12-14 (02:30): the prompt chunk at 19.5 GiB available

Same folder and method as the 18.0 GiB section below ([`chunk-195.json`](../config/sweeps/chunk-195.json), 2
variants × 3 rotations, 02:30–02:39, console in `console-c195.log`). `scripts/ballast.py` held 96–680 MiB, so every
start began at 19,905–20,008 MiB available (19.4–19.5 GiB); 1,245–1,289 MiB VRAM in use before load; kernel pools
5.4 GB paged / 1.8 GB nonpaged; RAM copy pinned (11.2–11.6 GiB) and nothing on the SSD in all six. Medians across
starts; write is the median of all 9 runs:

| Prompt chunk | Agent read | 4K | 32K | 128K | Agent write | Agent wall | Borrowed slots without a RAM copy |
|---|---:|---:|---:|---:|---:|---:|---:|
| `--prefill 16384` | **18,705** | **13,615** | **19,095** | **19,259** | 515 | 7.7 s | 0 (the copy holds 2,356–2,413 of 2,004) |
| `--prefill 8192` (`serve.ps1`'s pick below 19.6 GiB) | 18,172 | 13,566 | 18,547 | 18,268 | **519** | 8.2 s | 0 (2,205 of 1,143) |

- **16K reads 3–5% faster at 19.5 GiB**: agent prompt +3%, 32K +3%, 128K +5%; 4K and writing level. The starts
  don't overlap: the three 16K starts read the agent prompt at 18,610–19,033 and 128K at 19,169–19,457, the three 8K
  starts at 17,696–18,211 and 18,068–18,342. 19,259 at 128K is the best prompt reading measured on this PC.
- With both chunks covered by the RAM copy, the larger chunk wins by a few percent, as the one-start pair at ~20 GiB
  suggested (3–4%). Below coverage it loses far more (−19% on the agent prompt at 18.0 GiB).
- **`serve.ps1`'s line at 19.6 GiB is a little high**: these starts sat at 19.4–19.5 GiB, where it would pick 8K and
  give up 3–5%, yet a 16K start's copy held 352–409 slot copies more than a 16K chunk borrows. On a straight line
  between the 18.0 GiB starts (1,148–1,189 copies) and these (2,356–2,413), a 16K start's copy reaches 2,004 at
  ~19,450 MiB (19.0 GiB). Checked at 19.0 GiB (02:47, the section above): the line moved to 19.0.

## 2026-12-14 (02:25): long context: writing speed and recall to a million tokens

Raw data: [`benchmarks/2026-12-14-longctx/`](benchmarks/2026-12-14-longctx/) (matrix.json, matrix.md, engine and
server logs, every answer of the second start in `longctx/` beside what it should have been). A new workload,
`longctx` (`bench.py --longctx`, `matrix.py --longctx`): the prompt is the prefill test's document of record lines,
but with values drawn from a hash of a fresh seed, so the model can't work them out; then it is asked to copy out 20
records from 10%, 50% and 90% of the way in, word for word. Reasoning off, greedy. It gives the writing speed with the
whole prompt in context, and recall: the share of the 60 lines written exactly (a dropped final full stop allowed).

Two starts of `max` (1M context, NVFP4 KV cache, `--prefill 8192`, RAM copy pinned): `nvfp4:max` at 02:11 with
18,176 MiB available (RAM copy 9.77 GiB), 2 runs per size; `nvfp4:max@lc2` at 02:20 with 20,007 MiB (RAM copy 11.45
GiB), 3 runs per size. 1,239–1,241 MiB of VRAM in use before load.

| Prompt | read tok/s | write tok/s | drafts accepted | recall, each run | recall at 10% / 50% / 90% |
|---|---:|---:|---:|---|---|
| 33K | 18,047 · 18,643 | 702 · 684 | 93–94% | 100%, 100%, 100% | 100% / 100% / 100% |
| 135K | 18,167 · 17,329 | 644 · 660 | 92–93% | 100%, 100%, 97% | 100% / 97% / 100% |
| 556K | – · 12,587 | – · 274 | 89% | (first start, strict grading: ≥33%, ≥67%) | – |
| 1.02M | 7,847 · 6,503 | 158 · 115 | 88–91% | 35%, 33%, 33% | 35% / 0% / 67% |

Speeds are the second start · the first (client medians); recall is the second start's.

- **Writing with the context full:** 644–702 tok/s up to 135K, 274 at 556K, 115–158 at 1.02M. The copying task
  accepts ~90% of the drafts, so these run faster than free writing; the drop with length is the point. At 1.02M the
  start with 1.7 GiB more RAM copy read 21% and wrote 37% faster.
- **Recall is exact to 135K** (2 wrong values in 180 lines; later runs, 03:07 section: 2 of 11 at 135K copied a span
  one record off). **At 1.02M it is a third:** each run copied one span
  perfectly and wrote plausible but wrong values for the other two (39–40 wrong lines, none missing), and the middle
  span failed in all three runs.
- **Not a stretched context:** the model card gives 1,048,576 tokens natively, and Basalt logs no rope scaling for
  the pack. What's left: the model itself, its sparse attention (each query reads only its top-scoring keys), or the
  4-bit NVFP4 KV cache `long` and `max` use (Basalt also offers int8 and fp16). At 556K int8 and NVFP4 recall the
  same (02:41, the section above).
- **The 556K prompt failed in the second start:** Basalt's RAM guard stopped the read at 360,448 of 555,566 tokens.
  The idle slot had kept the previous 135K conversation in RAM (1,046 MiB). Basalt does that even with the
  conversation cache off (`conversation-cache-mib 0`, its default; the idle slot's own image sits outside that budget,
  floor `conversation-cache-min-free-mib` 2560). The guard let that conversation go only after it had stopped the
  request.
- **The first start was graded strictly** (a line without its final full stop counted as a miss) and its answers
  weren't saved: its 135K runs scored 100% and 0%, and the second start's saved 0% run turned out to be every value
  right without the full stops. So its 556K (33%, 67%) and 1.02M (63%, 65%) recall are lower bounds. `bench.py` now
  allows the full stop and saves every answer.

## 2026-12-14 (02:08): every mode on today's defaults, and a million-token prompt

Raw data and report: [`benchmarks/2026-12-14-modes/`](benchmarks/2026-12-14-modes/). One start per mode through
`serve.ps1`, 01:39–02:08, the desktop as it was (Discord, Brave and Orca open; no ballast): 17,213–17,270 MiB
available, so `--prefill 8192` for every mode (the rule since 00:53); 1,183–1,222 MiB of VRAM in use before load;
every start pinned its RAM copy (8.87–9.45 GiB) and kept every expert in RAM or VRAM. Reasoning off then on, 3 runs
each, then prompt reading (2 runs after a warm-up). Output tok/s (client, median):

| Mode | Reasoning | prose | code | JSON | edit | 3D Snake | agent read | agent write | agent total | agent answer | agent wall |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `long` (256K) | off | 211 | 409 | **549** | 730 | 434 | 15,579 | **528** | **429** | **429** | **8 s** |
| `long` | on | 206 | 293 | 428 | 391 | 336 | 16,260 | 369 | 351 | 152 | 31 s |
| `fast` (64K) | off | 205 | 413 | 530 | **762** | 442 | 15,643 | 525 | 425 | 425 | **8 s** |
| `fast` | on | 209 | 274 | 430 | 382 | 326 | 16,337 | 368 | 345 | 140 | 22 s |
| `mtp` (64K) | off | **249** | 395 | 518 | 695 | **452** | 16,353 | 493 | 411 | 411 | 9 s |
| `mtp` | on | 232 | 313 | 426 | 454 | 348 | **17,267** | 351 | 340 | 107 | 45 s |
| `max` (1M) | off | 210 | **418** | 524 | 733 | 423 | 14,739 | 490 | 407 | 407 | **8 s** |
| `max` | on | 211 | 290 | 429 | 457 | 303 | 13,846 | 358 | 341 | 160 | 27 s |

All 24 games and 24 agent answers parse. With reasoning on, `mtp` thought longest on the agent task (15,254 tokens,
10,463 of them thinking, against 7,745–10,830 elsewhere), hence its 45 s.

Prompt reading, tok/s (client, median of 2):

| Mode | ~4K | ~16K | ~33K | ~61K | ~135K | ~555K | ~1.02M |
|---|---:|---:|---:|---:|---:|---:|---:|
| `fast` | **14,679** | 16,713 | 17,054 | 16,325 | – | – | – |
| `mtp` | 13,300 | **17,793** | **17,156** | **16,814** | – | – | – |
| `long` | 1,962 (RAM guard) | – | 9,888 (RAM guard) | – | **16,849** | – | – |
| `max` | 12,132 | – | – | – | 16,393 | **9,827** | **5,643** |

- **A million-token prompt, read.** `max` read 1,015,619 and 1,015,623 tokens in 179 s each (5,667 / 5,672 tok/s on
  Basalt's counter), and 555,537 tokens in 56 s, then wrote its 2 tokens. On 2026-12-13 Basalt's RAM guard stopped the
  555K prompt, and the ~1M one overflowed the context (1,069,659 tokens); `matrix.py` has asked for 950K since
  (`bench.py` overshoots by ~7%). VRAM in use stayed at 15,216–15,290 MiB.
- **`long`'s 4K and 32K figures measure the RAM guard, not reading.** During its prompt tests Basalt's free RAM sat at
  1,778–2,043 MiB, under its 2,048 MiB guard, and a request waits up to 30 s for RAM before it reads; the wait counts
  in the read time (the first 4K run took 29.7 s, the second 32K run 8.2 s). The one 32K run that didn't wait read
  at 16,292 tok/s (Basalt's counter), and both 128K runs at 17,037 / 17,253. Why RAM ran lower during `long` than
  during `fast` and `mtp` isn't measured.
- **Against 2026-12-13's run of every mode** (16K chunks, 18.1–18.8 GiB available, 1,765–1,784 MiB of VRAM in use
  before load): writing with reasoning off is level or a little ahead (`long` code 405 → 409, game 428 → 434, agent
  write 519 → 528), and reading the agent prompt is 4–16% slower (`long` 18,490 → 15,579, `fast` 17,321 → 15,643,
  `mtp` 17,059 → 16,353, `max` 15,482 → 14,739). Today's desktop left ~1.2–2.0 GiB less RAM and ~540–600 MiB more VRAM free,
  and the chunk differs, so the run doesn't split those.
- Kernel pools at the starts: 5,396–5,408 / 1,739–1,744 MiB (paged / nonpaged), about where they were at 01:19.

## 2026-12-14 (01:35): why Basalt's 15 CPU workers win

Raw data and report: [`benchmarks/2026-12-14-pool-wait/`](benchmarks/2026-12-14-pool-wait/)
([`pool-wait.json`](../config/sweeps/pool-wait.json)). The knob sweep found 8 and 23 workers slower than Basalt's own
15 and left the why open. Same three pool sizes, each with `--decode-timing --wait-stats`, two rotations, 01:25–01:35:
NVFP4 `long` on the `serve.ps1` defaults (`--prefill 8192`), `scripts/ballast.py` holding 16.0–16.2 GiB available at
every start, RAM copy pinned (8.2–8.5 GiB), every expert in RAM or VRAM, 1,172–1,225 MiB of VRAM in use before load,
6,033–6,083 cache slots. Reasoning off, 3 runs each. Output tok/s, median of all runs of both starts:

| Pool | code | 3D Snake | agent write | agent read |
|---|---:|---:|---:|---:|
| 15 (Basalt's auto: 7 P-cores + 8 E-cores) | 390 | 428 | 531 | 13,442 |
| 8 | 393 (+1%) | 405 (−5%) | 478 (−10%) | 12,665 (−6%) |
| 23 | 358 (−8%) | 392 (−8%) | 447 (−16%) | 13,532 (+1%) |

The same direction as the knob sweep at 18.0 GiB (8: −5 / −5 / −6%; 23: −8 / −10 / −12% on code / game / agent).
Basalt's counters per decode window, both starts pooled (median; the wait from 4–18 blocks of 200 windows each):

| Pool | GPU waits for the CPU (code / game / agent) | verify call (game / agent) | outside the call | CPU work lands after the doorbell: 1 expert · 4 · 7+ |
|---|---|---|---:|---|
| 15 | 0.89 / 0.83 / 1.23 ms | 8.38 / 9.71 ms | 1.77–1.86 ms | 92 · 135 · 208 µs |
| 8 | 1.98 / 1.29 / 1.82 ms | 8.85 / 10.26 ms | 1.78–1.89 ms | 99 · 176 · 287 µs |
| 23 | 1.82 / 2.07 / 2.79 ms | 9.64 / 11.10 ms | 1.70–1.76 ms | 131 · 183 · 245 µs |

- **The whole loss is the wait.** Against 15 workers the verify call grew by about what the wait grew: on the game
  +0.47 ms (wait +0.46) with 8 workers and +1.26 ms (wait +1.24) with 23; on the agent task +0.55 (+0.59) and
  +1.39 (+1.56). The time outside the call (drafting) didn't move, and the GPU's own experts finished 69–70 µs after
  the doorbell in all three.
- **8 workers queue.** One CPU expert in a layer lands almost as fast as with 15 (99 against 92 µs), but each further
  expert adds more: 287 against 208 µs at seven or more.
- **23 workers start slow.** Every layer's CPU work lands ~40 µs later even with a single expert (131 against 92 µs),
  and more experts add less than with 15 (245 µs at seven or more). Most layers carry one or two CPU experts, so the
  fixed cost dominates. Where it comes from isn't measured. One candidate in the source (`kernels/cpu/pool.hpp`): a
  waiting worker spins and gives its core away only every 50 µs (`kYieldEvery`). With 23 workers and the host thread
  on the 285K's 24 cores, any other thread that runs (the GPU driver's, the desktop's) can push a worker off its core
  mid-task, and that worker then waits up to 50 µs behind a spinning one. The extra E-cores and shared RAM bandwidth
  are other candidates.
- **The RAM guard stopped two requests.** In the second rotation the third agent request of both the 8- and the
  23-worker start sat 30 s with Basalt's free RAM at 1,839–2,043 MiB, under its 2,048 MiB guard, and was stopped;
  those two rows pool 5 runs. The desktop had freed RAM by then, so the ballast held 708–852 MiB instead of 144–528
  to bring Windows down to the same ~16,390 MiB available; why that left less room for the agent task isn't measured.

Verdict: keep Basalt's auto pool. The counters now say why the knob sweep came out as it did.

## 2026-12-14 (01:21): where a decode window's time goes

Raw data and report: [`benchmarks/2026-12-14-decode-timing/`](benchmarks/2026-12-14-decode-timing/) (the engine log
holds every counter). One start of NVFP4 `long` on the `serve.ps1` defaults with Basalt's own counters on
(`--decode-timing --wait-stats`), reasoning off, 3 runs each of code, the game and the agent task, 01:19–01:21.
16,438 MiB available, no ballast, so `--prefill 8192`; RAM copy pinned; every expert in RAM or VRAM; 1,156 MiB of
VRAM in use before load (the desktop had given back ~600 MiB since the knob sweep), so the expert cache got 6,095
slots. Speeds with the counters on: code 415, game 422, agent write 508 tok/s, agent read 13,755 tok/s (client),
level with the knob sweep's defaults (398 / 421 / 505 at 18.0 GiB). One start, no A/B for the counters' own cost.

Basalt writes the reply a window at a time: it drafts up to 8 tokens, the GPU checks them in one pass over all 40
layers (the "verify call"), and it keeps the ones that match. Per window, from Basalt's per-request lines:

| Workload | rows checked / window | tokens kept / window | ms / window | of it: the verify call | outside the call | expert-cache hits | swapped into the cache |
|---|---:|---:|---:|---:|---:|---:|---:|
| code (3 runs) | 5.01–5.32 | 3.94–4.28 | 9.92–11.00 | 8.15–9.09 (82–83%) | 1.77–1.91 ms | 95.6–97.4% | 2.3–3.1 GiB/s |
| 3D Snake (3) | 5.19–5.44 | 4.20–4.38 | 9.92–10.43 | 8.20–8.68 (83%) | 1.72–1.80 ms | 96.7–97.1% | 2.3–2.6 GiB/s |
| agent (3) | 6.62–6.74 | 5.68–5.91 | 11.22–11.75 | 9.38–9.88 (84%) | 1.84–1.87 ms | 96.4% | 2.9–3.0 GiB/s |

And inside the verify call, from `--wait-stats` (19 blocks of 200 windows):

- **Waiting on the CPU-held experts: ~1 ms a window, ~10%.** The GPU waited for the CPU pool 0.48–1.91 ms per
  window, median 0.91 ms in the code and game blocks and 1.11 ms in the agent blocks. It waited at 48–77% of the
  layers. After a layer's doorbell (the signal that its experts can run), the GPU's own experts are done in 58–89 µs;
  the CPU's land in 76–127 µs when it has one expert to run for that layer and 158–370 µs when it has seven or more.
  19–31 of a window's 40 layers had at least one expert on the CPU.
- **Layer 0 is a quarter of that wait:** 119–597 µs per window, 17–38% of the total; each of the other 39 layers
  waited 2–148 µs, 90% of them under 40. A likely reason, from the source (`decode/verify/cpu_warm.hpp`,
  `execution.cpp`): after layer l's doorbell the parked CPU workers predict layer l + 1's likeliest CPU expert and
  read it into their caches, so every layer but the first has a warm-up; layer 0 of each window starts cold. (The
  workers spin for 20 ms before they sleep, so they are awake between windows ~1.8 ms apart.) Not measured.
- **The host thread** spent 0.33–1.20 ms per window inside the call, and the graph launch 0.015–0.020 ms.
- **Outside the call, 1.72–1.91 ms (17–18%)**: mostly the drafter for the next window (the shared path doesn't time it
  on its own); sending the text took ~0.01 ms.
- **Checking 5 rows costs little more than 1.** The two 1-token windows (single windows between requests) took 6.63
  and 6.96 ms in the verify call, against 8.15–9.88 ms for 5–7 rows: 1.2–1.5× the time for 4–6× the tokens. That is
  why the drafts pay.
- **The expert cache** answered 95.6–97.4% of lookups from VRAM, and Basalt's adaptive tier copied 2.3–3.1 GiB/s into
  it while writing (and about as much out), on a PCIe 5.0 ×16 link.

What it means: writing speed here is mostly the GPU's verify pass itself (~7.2–8.8 ms a window once the CPU wait is
taken out). Moving every expert out of the CPU's hands would buy at most ~10%, which fits the +3–4% that a 550–256 MiB
VRAM reserve bought with more cache slots (00:31 below). Drafting is the other ~17%.

Kernel pools around the start (`bench.ram_free_mib()`): 5,372 / 1,734 MiB paged / nonpaged before, 5,444 / 1,762 with
the server loaded, 5,375 / 1,739 after it stopped. A start gives back what it takes, so the overnight drift (journal
2026-12-14) comes from somewhere else.

`--profile` (per-stage GPU times) prints only from Basalt's multi-slot batch round, which a single request never
reaches; not run.

## 2026-12-13/14 (midnight): Basalt's engine knobs, one at a time

Raw data and report: [`benchmarks/2026-12-13-knobs/`](benchmarks/2026-12-13-knobs/)
([`basalt-knobs.json`](../config/sweeps/basalt-knobs.json)). NVFP4 `long` on the `serve.ps1` defaults
(`--prefill 16384`), reasoning off, 3 runs per workload, 12 variants × 2 rotations, 23:35–00:21. `scripts/ballast.py`
held Windows' available RAM at 17.9–18.1 GiB at every start; Basalt pinned its RAM copy and kept every expert in RAM
or VRAM each time; 1,745–1,797 MiB of VRAM in use before load. Output tok/s, median of all runs of both starts
pooled (6 runs; `--spec 12`: one start, 3 runs), and the change against the defaults:

| Variant | Flags | prose | code | JSON | edit | 3D Snake | agent write | agent read |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| defaults | (pool of 15 workers, `--spec 8`, `--suffix-draft 3`, `--adapt-swaps 96`, 700 MiB VRAM reserve) | 204 | 398 | 517 | 725 | 421 | 505 | 15,857 |
| pool8 | `--pool-workers 8` | +2% | −5% | −2% | ±0% | −5% | −6% | −9% |
| pool11 | `--pool-workers 11` | +1% | +2% | −5% | +2% | ±0% | −3% | ±0% |
| pool19 | `--pool-workers 19` | +1% | −2% | −3% | +1% | −3% | −2% | −1% |
| pool23 | `--pool-workers 23` | ±0% | −8% | −8% | −4% | −10% | **−12%** | −2% |
| pcores | `--pool-affinity p-cores` | +1% | −7% | −1% | +1% | −6% | −8% | +1% |
| spec6 | `--spec 6` | +3% | +1% | +1% | ±0% | +2% | ±0% | +2% |
| spec12 | `--spec 12` (one start) | ±0% | +4% | ±0% | +1% | +4% | +3% | −2% |
| sfx0 | `--suffix-draft 0` | +3% | −3% | ±0% | ±0% | +2% | +1% | −1% |
| sfx2 | `--suffix-draft 2` | +1% | +3% | +1% | +1% | −1% | −2% | −3% |
| swap192 | `--adapt-swaps 192` | +3% | −5% | −3% | +1% | −2% | −2% | **−12%** |
| res400 | `--vram-reserve-mib 400` | +3% | −1% | +3% | +1% | +1% | **+3%** | **+8%** |

- **Noise floor:** the two default starts differed by up to 4% on edit and JSON (740 / 711, 530 / 509) and by under
  1% on agent writing (503 / 507). Single-digit differences on prose, code, JSON and edit are inside it.
- **The CPU pool:** Basalt's own pick (15 workers: 7 P-cores plus half the 16 E-cores) is best or level. Fewer
  workers (8, P-cores only) or more (23) cost 5–12% on code, the game and the agent task, consistently in both
  rotations.
- **`--vram-reserve-mib 400`:** the only knob ahead in both starts on the agent task (write 521 / 522 against
  503 / 507; read 16.9K / 17.3K against 16.2K / 15.7K). It leaves the expert cache 5,903–5,909 slots instead of
  5,716–5,748, ~300 MiB more VRAM in use after load (15,481–15,493 MiB against 15,173–15,201). Basalt's default on Windows is 700
  MiB (544 elsewhere) because Windows pages GPU memory; a request's scratch comes out of the reserve, and this sweep
  ran no long prompts. Follow-up with 32K and 128K prompts: [`vram-reserve.json`](../config/sweeps/vram-reserve.json).
- **`--adapt-swaps 192`** reads the agent prompt 12% slower in both starts (14.1K / 13.9K) and writes no faster.
- **`--spec 12`:** +3–4% on code, the game and the agent task from one start; the other start lost its data (below).
  Repeated in the follow-up.
- `--spec 6` and `--suffix-draft` 0 / 2 are inside the noise.
- One start lost its data: in `@kn-spec12-1` Basalt's RAM guard stopped the second agent request after a 30 s wait
  ("other programs took 1644 MiB since the engine was ready"), and the exception discarded the start's finished
  workloads. The console log had prose 209, code 397, JSON 397, edit 723, game 428 tok/s. `bench.py` now keeps
  finished runs when one fails.
- 67 of the 69 stored games and all 69 stored agent answers parse (the lost start's 3 games are on disk and parse).

## 2026-12-14 (00:54): what the VRAM reserve protects

Raw data and report: [`benchmarks/2026-12-14-vram-pressure/`](benchmarks/2026-12-14-vram-pressure/)
([`vram-pressure.json`](../config/sweeps/vram-pressure.json), then
[`vram-pressure-400.json`](../config/sweeps/vram-pressure-400.json)). NVFP4 `long` on the new chunk rule (8K below
19.6 GiB), reasoning off, one start per row. Once the server was ready, `scripts/vram_ballast.py` took 300 or 600 MiB
of VRAM (plus ~135 MiB for its CUDA context) and wrote it every 2 s, like an app's buffers, until the end. Both
sweeps were stopped after their first rotation: the lower reserves failed outright, and repeating that only
pressed the desktop's RAM. Output and prompt tok/s, median of the start's runs:

| Reserve | Taken after load | Available at start | code | 3D Snake | agent write | agent read | 128K read | What happened |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| 700 (default) | 0 | 17.96 GiB | 391 | 411 | 495 | 18,383 | 17,726 | |
| 700 | 300 | 18.01 | 377 | 424 | 494 | 16,664 | 16,452 | |
| 700 | 600 | 17.92 | **302** | **306** | 496 | 17,078 | 16,735 | short requests slow until a long prompt makes Basalt shrink its cache |
| 256 | 0 | 16.25 | 407 | 440 | 510 | 14,674 | 16,320 | the desktop had drifted down 1.7 GiB: smaller RAM copy |
| 256 | 300 | 16.68 | **206** | **257** | 422 | **7,525** | – | driver moved memory to system RAM; then the RAM guard stopped requests |
| 256 | 600 | 16.50 | – | – | – | – | – | every request stopped by the RAM guard |
| 700 | 0 | 16.35 | 404 | 433 | 519 | 13,878 | 16,586 | second sweep, at the desktop's lower RAM |
| 700 | 600 | 16.46 | **282** | **342** | 505 | 12,447 | 15,846 | as above |
| 400 | 0 | 16.46 | 405 | 441 | 523 | 15,776 | (16,802 / 3,622) | runs shown: the second 128K run waited 30 s on the RAM guard |
| 400 | 300 | 16.24 | **121** | **118** | 469 | **7,619** | – | driver moved memory to system RAM; then the RAM guard |
| 400 | 600 | 16.15 | **53** | – | – | – | – | every later request stopped by the RAM guard |

- **Keep Basalt's 700 MiB.** With 400 or 256 MiB, another program taking 300 MiB after load cut code and game
  writing by 50–70%, and the RAM guard then refused requests ("other programs took 1,063–1,275 MiB since the engine
  was ready": the driver had moved VRAM contents into system RAM). VRAM in use barely moved with the grab (e.g.
  15,644 → 15,665 MiB), which is what moving, rather than refusing, looks like.
- **With 700 MiB, a 300 MiB grab costs nothing on writing, a 600 MiB grab 21–30% on short requests.** Basalt gives
  VRAM back only when a request grows its elastic KV cache: the agent task's 23K prompt shrank the expert cache from
  5,800 to 5,448 slots and its writing was back at 464–497 tok/s. Short prompts never trigger it, so code and the
  game stayed slow. A periodic free-VRAM check in Basalt would close that gap.
- The extra speed of a smaller reserve (previous section: +3–4% writing, +10–16% agent reading) is only there while
  nothing else on the desktop wants VRAM. On this desktop (Discord, Brave, VS Code, Orca open) that can't be counted
  on: `--vram-reserve-mib 400` stays an opt-in for a quiet desktop, not a default.
- VRAM in use by other programs before load fell from 1,696 to 1,178 MiB over these 20 minutes, and available RAM
  from 18.0 to 16.2 GiB (see the journal: kernel pools).

## 2026-12-14 (00:31): the VRAM reserve, with long prompts

Raw data and report: [`benchmarks/2026-12-14-vram-reserve/`](benchmarks/2026-12-14-vram-reserve/)
([`vram-reserve.json`](../config/sweeps/vram-reserve.json)). NVFP4 `long`, `--prefill 16384` (the default until
00:53), reasoning off, 6 variants × 2 rotations, 00:31–00:53. Every start began at 17.84–18.07 GiB available (the
desktop alone was near 18.0, so the ballast held 0–232 MiB), 1,712–1,811 MiB VRAM in use before load, RAM copy pinned,
nothing on the SSD. Output and prompt tok/s, median of all runs of both starts pooled (code / game / agent: 6 runs;
32K / 128K: 4), and the change against Basalt's default:

| `--vram-reserve-mib` | VRAM in use after load | Expert-cache slots | code | 3D Snake | agent write | agent read | 32K read | 128K read |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 700 (Windows default) | 15,177–15,180 MiB | 5,723–5,759 | 407 | 416 | 504 | 15,608 | 18,058 | 17,151 |
| 550 | 15,330–15,355 | 5,797–5,837 | +3% | +4% | +3% | +3% | ±0% | +3% |
| 400 | 15,480–15,483 | 5,885–5,930 | −4% | +4% | +3% | +10% | +6% | +3% |
| 256 (Basalt's floor) | 15,567–15,629 | 5,976–6,017 | ±0% | +5% | **+4%** | **+16%** | +4% | **+5%** |
| `--spec 12` (reserve 700) | 15,179–15,180 | 5,733–5,765 | −1% | +2% | +2% | −1% | −3% | +2% |
| 400 and `--spec 12` | 15,480–15,481 | 5,915–5,941 | −2% | +7% | +3% | +13% | +8% | +4% |

- **Less reserve, more expert cache, faster.** Each step down gives the cache ~75–90 more slots, and Basalt's RAM copy
  keeps more slot copies to lend (1,140–1,254 at 700, 1,480–1,523 at 256). At 256 MiB the starts don't overlap the
  default's on agent writing (517 / 526 against 504 / 505), agent reading (18.3K / 18.0K against 15.0K / 16.2K) or the
  game (432 / 440 against 426 / 407). Code is noisy across starts (382–441) and shows no trend.
- Every 128K prompt read cleanly at every reserve (peak VRAM in use 15,647 MiB of 16,303 at 256): the request's
  scratch fits.
- **`--spec 12` does nothing** (within ±3%) and adds nothing to a 400 MiB reserve. The +3–4% in the knob sweep was
  one start.
- **Result: keep 700** (section above). The reserve is headroom for other programs' VRAM. The VRAM-pressure sweep
  ([`vram-pressure.json`](../config/sweeps/vram-pressure.json)) measures 700 against 256 while
  `scripts/vram_ballast.py` takes 300 or 600 MiB after load.

## 2026-12-14 (00:21): the prompt chunk at 18.0 GiB available

Same folder and method as the next section ([`chunk-18.json`](../config/sweeps/chunk-18.json), 2 variants × 3
rotations, 00:21–00:30). The desktop alone now left 17.9–18.1 GiB available, so the ballast held at most 80 MiB:
every start began at 17.89–18.01 GiB; 1,752–1,816 MiB VRAM in use before load; RAM copy pinned and nothing on the SSD
in all six. Medians across starts; write is the median of all 9 runs:

| Prompt chunk | Agent read | 4K | 32K | 128K | Agent write | Agent wall | Borrowed slots without a RAM copy |
|---|---:|---:|---:|---:|---:|---:|---:|
| `--prefill 16384` (default) | 15,286 | 12,838 | 17,633 | 17,388 | 499 | 8.5 s | 815–856 |
| `--prefill 8192` | **18,190** | **13,259** | **18,274** | **17,522** | **501** | 8.1 s | 0 (the copy covers all 1,143) |

- **8K reads the agent prompt 19% faster at 18.0 GiB** (all three 8K starts 17.7–18.3K; all three 16K starts
  15.0–15.4K), 32K prompts 4% faster, 128K level; writing level.
- The reason is the borrowed slots again: at 18.0 GiB Basalt's RAM copy holds 1,148–1,332 slot copies. A 16K chunk
  borrows 2,004 slots, so ~830 come back from the SSD after each chunk; an 8K chunk borrows 1,143, all covered.
- Across every start recorded so far, the copy holds 2,004 or more slot copies only from ~19.6 GiB available (e.g.
  `@newdef` at 19.70 GiB: 2,239). At ~20 GiB, with both chunks covered, 16K read 32K and 128K prompts 3–4% faster
  and the agent prompt 2% slower (`@pcs0-c16k`, whose copy was over the pin limit, against `@pcs0-c8k`; one start
  each, 2026-12-13).

## 2026-12-13 (late night): the prompt chunk on a busier desktop

Raw data: [`benchmarks/2026-12-13-chunk-by-ram/`](benchmarks/2026-12-13-chunk-by-ram/). `scripts/ballast.py` held
Windows' available RAM at 16.4–16.5 GiB at every start (the usual apps plus a locked 1.8–4.0 GiB block), so the
variants differ only in their flags. [`busy-desktop.json`](../config/sweeps/busy-desktop.json), NVFP4 `long`,
reasoning off, 4 variants × 3 rotations, 23:11–23:34. Medians across starts; write is the median of all 9 runs:

| Prompt chunk | Agent read | 4K | 32K | 128K | Agent write | Agent wall | Borrowed slots without a RAM copy |
|---|---:|---:|---:|---:|---:|---:|---:|
| `--prefill 16384` (default) | 11,498 | 6,148 | 13,089 | 11,641 | 495 | 9.1 s | 1,630–1,727 |
| `--prefill 8192` | **13,003** | **7,511** | **14,148** | **16,011** | **496** | 8.8 s | 680–756 |
| `--prefill auto:16384` | 11,570 | 6,042 | 13,001 | 11,805 | 494 | 8.8 s | 1,650–1,739 |
| `--prefill auto` (Basalt's own, ~41K) | 3,000 | 5,020 | 3,017 | 7,363 | 470 | 16.2 s | 4,226 |

- **Basalt's own chunk is the worst case on a busy desktop**: 3.8–4.7× slower on the agent prompt and at 32K, and 5%
  slower writing (its RAM copy, 7.9 GiB, holds no slot copies and falls ~0.2 GiB short of the RAM-tier experts, so a
  few are read from the SSD while writing). This is the evening's slow `@desk` reading (2,995 agent / 2,974 at 32K),
  now reproduced on purpose.
- **At 16.5 GiB, 8K chunks read best**: 13% faster on the agent prompt and 1.4× at 128K than 16K, same writing. At ~20
  GiB the order flips (one start each: 16K 3–6% faster at 32K and 128K). At 18.0 GiB 8K still reads best (section
  above); at 19.5 GiB 16K reads 3–5% faster (2026-12-14 02:30).
- `auto:16384` picks 16,384 here and matches `--prefill 16384`.

## 2026-12-13 (late night): Basalt's community preset, against other PCs

`basalt-bench --community` (preset `community-1`, Basalt v0.7.3 build fc721dec25): three decode fixtures, then a 16K
and a 64K prompt, each in a fresh engine (cold, one run each), int8 KV, 66K context, engine defaults otherwise (auto
prompt chunk; no flags allowed). Same test as the rows other people posted to Basalt's
[`docs/community/runs/`](https://github.com/jesdga95/basalt/tree/main/docs/community/runs/qwen4-35b-a3b). Here:
23:09–23:11, same apps open, 18.2 GiB available, 1,765 MiB VRAM in use before; every start pinned a 10.6–10.7 GiB RAM
copy. Raw: [`benchmarks/2026-12-13-community/`](benchmarks/2026-12-13-community/) (the row, console, engine logs).
Not submitted upstream.

| PC (all Windows, NVFP4, Basalt 0.7.3) | RAM read | prose | struct | conv | decode (token-weighted) | 16K prompt | 64K prompt |
|---|---:|---:|---:|---:|---:|---:|---:|
| **This PC**: RTX 5080 PCIe 5 ×16, Core Ultra 9 285K, 32 GB, apps open | 78.1 GB/s | 219 | 678 | 275 | 488 | 12,436 | 15,653 |
| RTX 5070 Ti PCIe 4 ×16, Ryzen 7 7800X3D, 31 GB | 58.1 GB/s | 228 | 714 | 285 | 529 | 13,204 | 16,457 |
| RTX 5070 Ti PCIe 5 ×16, Core i5-13600K, 96 GB | 76.5 GB/s | 176 | 637 | 216 | 429 | 7,408 | 13,142 |
| RTX 5060 Ti PCIe 4 ×8, Ryzen 5 9600X, 64 GB | 61.0 GB/s | 144 | 402 | 193 | 308 | 7,804 | 8,052 |
| RTX 5090 PCIe 5 ×16, Ryzen 9 9950X3D, 62 GB | 67.0 GB/s | 387 | 1,130 | 472 | 800 | 23,291 | 29,647 |
| RTX 5090 PCIe 5 ×8, Ryzen 7 9800X3D, 64 GB (added 2026-12-14) | 70.8 GB/s | 506 | 1,462 | 611 | 1,084 | 31,112 | 37,467 |

- This PC lands 3.5–8% under the 7800X3D / 5070 Ti / 31 GB box, the closest match, on every column, despite the faster
  card and RAM. Basalt computes RAM-held experts on the CPU and warns here that this CPU has no AVX-512, but its
  NVFP4 rows then run an AVX-VNNI-INT8 kernel (`vpdpbssd`, `kernels/cpu/nvfp4_avx2.cpp`), and CPUID confirms this
  285K has AVX-VNNI-INT8; the 7800X3D runs the AVX-512 build. Whether 256- vs 512-bit vectors explain the gap is not
  measured. The desktop's 1.7 GiB of app VRAM is another difference.
- Acceptance matches across PCs (struct 94.1% here, 94.3–94.6% elsewhere; prose 58.9% vs 58.9–62.4%), so the drafter
  isn't the difference.
- The two RTX 5090 rows (32 GB of VRAM: every expert fits on the card) show what Windows allows with no CPU-held
  experts: 800 and 1,084 decode. The faster one is the ×8 card on the 8-core 9800X3D at an 800 W limit (the other:
  ×16, 16 cores, 600 W); two rows can't say which of those matters.
- Against our own suite (`@nd`, 16K chunks, warm): the community prose fixture writes 219 vs our prose 203–242, and
  struct 678 vs our edit 693–747. The preset's prompts are cold single requests with the auto chunk; its 16K prompt
  (12.4K) reads below our warm 32K (16.0–19.1K with 16K chunks).

## 2026-12-13 (late night): every mode on the new defaults

Raw data: [`benchmarks/2026-12-13-modes/`](benchmarks/2026-12-13-modes/) (matrix.json with each start's placement and
engine facts, server and engine logs, games, report.html). One start per mode through `serve.ps1` (`--prefill 16384`,
no extra reserve: 18.1–18.8 GiB available, under 19.6), 22:51–23:09, same apps as the evening, 1,765–1,784 MiB VRAM
in use before load. Every start put all experts in RAM and pinned its RAM copy (10.1–10.8 GiB). Reasoning off then on, 3
runs each, then prompt reading (2 runs after a warm-up).

| Mode | Reasoning | prose | code | JSON | edit | 3D Snake | agent read | agent write | agent total | agent answer | agent wall |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `long` (256K) | off | 207 | **405** | 508 | 719 | 428 | **18,490** | **519** | **443** | **443** | **8.4 s** |
| `long` | on | 214 | 285 | 383 | 470 | 348 | 18,169 | 359 | 339 | 176 | 24.2 s |
| `fast` (64K) | off | 203 | 394 | **516** | **747** | 439 | 17,321 | 507 | 422 | 422 | 8.5 s |
| `fast` | on | 209 | 277 | 429 | 491 | 355 | 18,109 | 348 | 333 | 135 | 29.5 s |
| `mtp` (64K) | off | **242** | 404 | **516** | 693 | **447** | 17,059 | 480 | 403 | 403 | 9.3 s |
| `mtp` | on | 238 | 297 | 409 | 400 | 349 | 17,088 | 367 | 342 | 147 | 21.9 s |
| `max` (1M) | off | 204 | 400 | 476 | 736 | 419 | 15,482 | 501 | 415 | 415 | 8.8 s |
| `max` | on | 211 | 310 | 418 | 413 | 319 | 15,029 | 354 | 330 | 137 | 24.6 s |

Prompt reading, tok/s (4K / 32K / 128K): `long` 13,341 / **19,093** / **18,031**; `fast` 13,587 / 17,909 / –;
`mtp` 13,016 / 17,274 / –; `max` **13,616** / 16,026 / 17,008. `fast` and `mtp` run a 64K context, so their 128K
prompt was refused (HTTP 400). All 48 game and agent outputs parse.

- **Every mode now reads a 32K prompt at 16.0–19.1K tok/s.** The afternoon run (auto chunk, fewer apps, 17.2–21.2
  GiB free) read 32K at 7.0K (`long`), 11.8K (`fast`), 11.9K (`mtp`), and 128K at 13.3K (`long`) and 12.0K (`max`).
- `max` reads slower than `long` (agent 15.5K vs 18.5K) because its RAM copy is smaller (10.05 vs 10.82 GiB) while
  its chunk borrows more slots (2,118 vs 2,004): 955 borrowed slots without a RAM copy against `long`'s 340. `fast`
  and `mtp` borrow 1,643 and left 78 and 87 uncovered.
- Writing, reasoning off: `fast` is within 4% of `long` on every workload, `max` within −6% to +2%. Two starts of
  `long` tonight (`@newdef`, `@nd`) differ by up to 3% with reasoning off, so gaps under ~5% between single starts
  are noise. With reasoning on (sampled at temperature 1.0, so each start writes different text) the same two starts
  differ by up to 12% (JSON 433 vs 383, game 312 vs 348): compare reasoning-on rows only by large gaps. `mtp` writes
  prose 17% faster than `long` (242 vs 207) and agent output 8% slower (480 vs 519), as in the afternoon (273 vs 212
  prose).
- **`long` stays the default**: it writes as fast as `fast`, holds 4× the context and reads long prompts fastest.
  `mtp` remains the pick for prose-heavy chat.

## 2026-12-13 (night): prompt reading, the chunk size and the pin budget

Raw data: [`benchmarks/2026-12-13-tuning/`](benchmarks/2026-12-13-tuning/) (matrix.json with each start's engine
facts, server and engine logs, `perf-counters.csv`, report.html). NVFP4 `long`, reasoning off, agent task (3 runs),
then prompt reading at 4K / 32K / 128K (2 runs after a warm-up). Every start put all experts in RAM (11.7 GiB GPU,
7.8–8.0 GiB RAM). Same apps open as the evening; Windows had 19.7–20.6 GiB available at each A/B start.

**Interleaved A/B** ([`read-ab.json`](../config/sweeps/read-ab.json), 4 variants × 3 rotations), medians across
starts, tok/s:

| Variant | Agent read | 4K | 32K | 128K | Agent write (median of 9 runs) | RAM copy pinned? |
|---|---:|---:|---:|---:|---:|---|
| default | 13,625 | 12,667 | 11,971 | 9,840 | 506 | 3 of 3 |
| `--prefill 16384` | 17,803 | 11,845 | **18,332** | **18,914** | 463 | 0 of 3 |
| `--vision off` | 17,615 | 12,974 | 14,152 | 11,620 | **509** | 3 of 3 |
| `--vision off --prefill 16384` | **17,984** | 12,105 | 18,488 | 18,847 | 486 | 0 of 3 |

- **Reading.** A prompt chunk borrows GPU expert-cache slots; afterwards their experts come back from Basalt's RAM
  copy, or from the SSD where it has none (4,466–10,247 disk reads/s during auto-chunk 128K reads, 138–299 with 16K
  chunks). Across that night's starts, the more borrowed slots lack a RAM copy, the slower the 32K read: 3,866 → 3.3K
  tok/s, 3,016–3,179 → 4.0–8.9K, 2,788–2,949 → 10.9–12.4K, 2,102–2,409 → 13.5–14.8K, 65–1,466 → 16.2–19.9K, none →
  18.0–19.1K. Under ~1,500 the count no longer orders the speed: the 16K-chunk starts with a 4 GiB reserve (704–1,035
  uncovered) read 16.2–18.1K, the 32K-chunk starts (1,207–1,466) 18.9–19.9K. A 16K chunk borrows 2,004 slots, which
  the copy covered in every 16K-chunk start at the default reserve.
- **Writing.** Basalt pins its RAM copy only when it fits the GPU's DXGI non-local budget minus usage minus 1 GiB
  (~12.0 GiB in practice with vision on, 12.6–13.1 off). Starts whose copy went over were kept pageable and wrote 437–496 tok/s
  (median 462 with vision on); pinned starts 478–527 (median 505). The 16K-chunk starts had ~1 GiB more free RAM when sizing the copy (12.1–13.1 GiB),
  so they crossed the limit. [TUNING §1d](TUNING.md#1d-prompt-chunk-size-and-basalts-pinned-ram-copy).
- `--prefill-cpu-share` 0 / 0.3 / 0.9: no effect (the single-pass gains followed free RAM rising between starts).

**Chunk size** ([`chunk-mid.json`](../config/sweeps/chunk-mid.json)) and **keeping the copy pinned**
([`pin-fit.json`](../config/sweeps/pin-fit.json)), 3 interleaved starts each, Windows 19.4–20.4 GiB available:

| Variant | Agent read | 32K | 128K | Agent write (median of 9 runs) | RAM copy | Pinned |
|---|---:|---:|---:|---:|---|---|
| auto chunk (old default), chunk sweep | 12,247 | 8,469 | 9,185 | 500 | 10.8–11.1 GiB | 3/3 |
| auto chunk (old default), pin sweep | 13,188 | 10,910 | 9,462 | 503 | 10.7–11.3 GiB | 3/3 |
| `--prefill 16384` | 17,442–17,614 | 18,482–18,551 | 18,813–18,833 | 461–469 | 12.1–12.4 GiB | 0/6 |
| `--prefill 24576` | 15,135 | 19,732 | 17,956 | 510 | 11.75–11.95 GiB | 3/3 |
| `--prefill 32768` | 14,732 | 19,812 | 17,196 | 505 | 11.4–11.8 GiB | 3/3 |
| **`--prefill 16384 --ram-reserve-mib 3072`** | **18,561** | **19,107** | 18,156 | **506** | 10.7–11.3 GiB | 3/3 |
| `--prefill 16384 --ram-reserve-mib 4096` | 15,569 | 16,954 | 17,213 | 496 | 9.7–10.2 GiB | 3/3 |

(16K row: each sweep's median, low to high.) **New default** in `serve.ps1`: `--prefill 16384`, plus
`--ram-reserve-mib` 2048 + the RAM available above 19.6 GiB, which keeps the copy (available − 7.94 GiB with 16K
chunks) ~0.5 GiB under the limit without raising the RAM floor on a busy desktop
([TUNING §1d](TUNING.md#1d-prompt-chunk-size-and-basalts-pinned-ram-copy)).

### The new default, full matrix (`@newdef`, 22:37)

`.\scripts\serve.ps1 -Mode long` as it now stands (`--prefill 16384`; it read ≤19.6 GiB available, so no extra reserve), same
apps open, VRAM used before load 1.7 GB. Basalt planned with 16.1 GiB free, put every expert in RAM (11.7 GiB GPU,
7.9 GiB RAM) and pinned an 11.77 GiB RAM copy that covers all 2,004 slots a prompt chunk borrows (2,239 copies).

| Reasoning | prose | code | JSON | edit | 3D Snake | agent read | agent write | agent total | agent answer | agent wall |
|---|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|
| off | 204 | 416 | 499 | 721 | 433 tok/s, 2,179 tokens, 5 s | 18,539 | 516 | 427 | 427 | 8 s |
| on | 208 | 288 | 433 | 481 | 312 tok/s, 4,295 tokens (2,600 reasoning), 14 s | 17,615 | 366 | 346 | 165 | 23 s |
| `@desk` off (evening, 16.8 GiB, auto chunk) | 209 | 389 | 482 | 719 | 426 tok/s, 5 s | 2,995 | 491 | 242 | 242 | 16 s |
| `@desk` on | 200 | 269 | 367 | 488 | 328 tok/s, 14 s | 2,852 | 328 | 260 | 104 | 39 s |

All 3D Snake and agent outputs parse (12 of 12). Prompt reading: 4K 12,302, 32K 18,898, **128K 19,000 tok/s**
(`@desk`: 5,175 / 2,974 / 7,263; clean afternoon: 14,555 / 7,014 / 13,310).

- **The agent task takes half the time** (8 s vs 16 s reasoning off, 23 s vs 39 s on): reading its 23.4K-token
  prompt went from ~7.8 s to 1.3 s. That part is the chunk size: the A/B above holds free RAM equal.
- Writing is level with `@desk` (prose to 3D Snake within −2% to +7%) and agent writing a little higher (516 vs 491,
  366 vs 328), but `@newdef` started with 2.9 GiB more free RAM, so this run alone doesn't separate the flags from
  the RAM. The A/B above does: pinned 16K-chunk starts write like the old default (506 vs 503).
- Against the clean afternoon run (fewer apps open, 0.9 GB VRAM used before load), writing is 0.88–0.96×;
  the 128K prompt reads 1.4× faster (19,000 vs 13,310 tok/s), and the 32K prompt reads at 18.9K where the afternoon
  had one 12.4K and one 1.6K run.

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
**Explained later that night** ([below](#2026-12-13-night-prompt-reading-the-chunk-size-and-the-pin-budget)): with
less free RAM, Basalt's RAM copy covers fewer of the GPU cache slots a prompt chunk borrows, and the rest are
re-read from the SSD. Not the RAM guard, and not the CPU share.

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

```
python scripts/serve.py                               # terminal 1
python scripts/bench.py --json bench-mine.json        # terminal 2
python scripts/bench.py --workloads game --thinking
python scripts/matrix.py --configs nvfp4:long,nvfp4:mtp   # or the whole matrix, servers started for you
```

Close GPU-heavy apps first, and stop GPU jobs such as training runs. To compare against these numbers, check
`nvidia-smi` shows ~13 GB or more free.
