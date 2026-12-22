# locallm

Run **Qwen4-35B-A3B** (35B-parameter MoE, ~3B active per token) as fast as an **RTX 5080 16 GB** allows, behind an
OpenAI-compatible API at `http://127.0.0.1:8090/v1`, on native Windows 11.

This repo writes no inference engine of its own. It distills the community stacks that already produce the headline
numbers into pinned, hash-checked install and serve scripts, plus a benchmark suite.

**Want to use it? → [docs/GUIDE.md](docs/GUIDE.md)**: `gmake daily`, then chat at <http://127.0.0.1:8090>.

## Speed on this PC (best measured, as of 2026-12-21)

**In one line:** the default setup reads a **135,186-token prompt at 16,725 read tok/s** (the first word arrives after
about **8.1 s**) and then writes code at **419 write tok/s**. For scale, llama.cpp, the common engine most people run,
read a 27K-token prompt at ~870 read tok/s (31 s to the first token) and wrote code at 111 write tok/s on this PC
(2026-12-12).

**Newest, 2026-12-15** (one start, newer NVIDIA driver 617.24, 22.5 GiB of RAM free): the same default read a 135,185-token
prompt at **20,415 read tok/s** (6.6 s) and wrote code at **431 write tok/s** ([BENCHMARKS](docs/BENCHMARKS.md#2026-12-15-1935-strata-v0232-against-basalt-v080-and-v073-at-256k-context-basalt-reads-3545-faster-and-writes-415-faster)).
**Newest, 2026-12-21: Basalt v0.10.0** (median of 3 starts, 19.7–20.3 GiB of RAM free, `long`, 262,144-token context) reads a
135,184-token prompt at **19,521 read tok/s** (6.9 s to the first token). It writes code at **448 write tok/s**, and over the six tasks
(prose, code, JSON, edit, game, agent) it averages **511 write tok/s / 478 total tok/s** with reasoning off and **380 / 364** with it
on. That is 11% and 9% faster than v0.8.0 in the same session, and reading is level; since 17:14 it is what `make daily` starts
([BENCHMARKS](docs/BENCHMARKS.md#2026-12-21-0950-basalt-v0100-against-v080-11-faster-writing-with-reasoning-off-9-on-same-reading)).
It still reads its n-gram table from the SSD (~30 KiB a generated token, no writes); keeping the table in RAM puts
experts on the SSD instead on 32 GB ([2026-12-21 09:21](docs/BENCHMARKS.md#2026-12-21-0921-the-n-gram-table-in-ram-puts-experts-on-the-ssd)).
**STQ 2.5 v3 pack, 2026-12-21** (Basalt v0.10.0, 4 starts, every expert on the card): averages **590 write / 538 total tok/s** with reasoning off and **472 / 429** on, the fastest writing measured here, but it reads a 135,184-token prompt at only ~9,300 read tok/s (14.5 s to the first token) and scores a little lower on maths (MATH-500 first 50: 45 against NVFP4's 46–48). With the n-gram table in RAM it passed the no-SSD check in one start of two ([BENCHMARKS](docs/BENCHMARKS.md#2026-12-21-1042-stq-25-v3-writes-15-faster-than-nvfp4-reads-half-as-fast-and-keeps-the-table-in-ram-without-the-ssd-only-by-luck)). With the table in RAM and 4K prompt chunks (or 2K with vision off) it read **nothing** from the SSD and averaged **652 write / 519 total tok/s** with reasoning off (498 / 464 on), the fastest no-SSD setup measured, but a 135,184-token prompt then waits 20.6 s (6,574 read tok/s), and one start of three kept no RAM copy and read 206 GiB from the SSD. `make strict` runs it with a guard that stops the server instead (`scripts/ssd_guard.py`) ([BENCHMARKS 20:04](docs/BENCHMARKS.md#2026-12-21-2004-stq-25-v3-with-the-table-in-ram-and-4k-or-2k-prompt-chunks-writes-652-toks-without-the-ssd-in-2-starts-of-3)). **Live, 2026-12-22 00:06** (19.8 GiB available): about 1 MiB read from files across every test, a 135,185-token prompt read at **6,366 read tok/s (21.2 s)**, writing within 2–5% of 20:04 (**471 / 441** write / total tok/s average with reasoning on), but one request was refused at Basalt's RAM floor a minute after load (sent again, it passed); with 16K chunks the guard stopped the server, 25 s after loading ended and after two 32K prompts (its arming is fixed to stop at the end of loading) ([BENCHMARKS 00:12](docs/BENCHMARKS.md#2026-12-22-0012-make-strict-live-no-ssd-reads-a-135k-prompt-read-at-6366-toks-one-request-refused-at-basalts-ram-floor-the-guard-stops-a-16k-chunk-start)). **Larger prompt chunks, 01:08** (23.5 GiB available, guard on, nothing refused): 8K chunks read the 135K prompt at **9,349 read tok/s (14.5 s)** and 16K at **11,715 (11.5 s)**, writing **661 / 600** and **664 / 608** write / total tok/s with reasoning off; which chunk fits follows free RAM (16K from ~22 GiB available, 8K ~19.5, computed from two starts); `make strict` now picks it from free RAM and starts again with a smaller chunk when the guard finds it doesn't fit ([BENCHMARKS 01:08](docs/BENCHMARKS.md#2026-12-22-0108-make-strict-with-8k-and-16k-prompt-chunks-at-235-gib-available-a-135k-prompt-read-at-9349-and-11715-toks-writing-661--664-which-chunk-fits-follows-free-ram)); both checked live at 04:30: 8K picked at 22.3 GiB (**661 / 602**, 135K in 14.5 s, ~2 MiB read after load), and a 16K start at 20.5 GiB stopped and came back on 8K ([BENCHMARKS 04:30](docs/BENCHMARKS.md#2026-12-22-0430-make-strict-live-the-chunk-picked-from-free-ram-and-the-step-down-both-work)).
**Without the SSD at all, 2026-12-21:** the setups that seemed to read nothing from the SSD and didn't make Windows page (both undone on 2026-12-22, below) were L0xRE v0.1.8.2 (**92 write / 87 total tok/s** average, reasoning off; 32K prompt at 3,047 read tok/s) and llama.cpp b13569 (**108 / 99**; 2,216 read tok/s), both on the UD-IQ4_XS GGUF at 64K: a fifth of Basalt's writing. Betelgeuse with its table in RAM writes 163 / 155 but left 2.3 GiB of RAM and paged ([BENCHMARKS](docs/BENCHMARKS.md#2026-12-21-1210-gguf-engines-with-the-n-gram-table-in-ram-l0xre-and-llamacpp-read-nothing-from-the-ssd-at-a-fifth-of-basalts-speed-betelgeuse-and-flyx-page)). With page faults counted (2026-12-22 04:26), **L0xRE fails**: it reads ~28 KiB per generated token through its mapping of the GGUF ([BENCHMARKS 04:26](docs/BENCHMARKS.md#2026-12-22-0426-with-page-faults-counted-l0xre-reads-30-kib-per-generated-token-from-the-ssd-and-fails-full-card-or-10-gb-llamacpp-read-nothing-on-a-warm-cache)). **llama.cpp fails too** (05:47): it maps the table as well and reads it in a way its own counters never see, ~2.5 GiB of the 10.73 GiB table in one run from a cold file cache, at 117 / 110 write / total tok/s ([BENCHMARKS 05:47](docs/BENCHMARKS.md#2026-12-22-0547-llamacpps-default-reads-its-n-gram-table-from-the-ssd-with-none-of-it-in-its-counters-its-passes-are-undone)). Only `--lazy-mode off` keeps the table in RAM. **llama.cpp b13569 with `--lazy-mode off --cache-ram 0` passes from 21.5 GiB of RAM available: 118 write / 111 total tok/s** with reasoning off (99 / 94 on; 33K prompt at 2,228 read tok/s, 14.8 s to the first token), 2 starts of 2, the first GGUF setup that keeps the SSD out on this PC, at 18% of `make strict`'s writing (`python scripts/serve.py --stack llamacpp --engine-args="--lazy-mode off --cache-ram 0"`; [BENCHMARKS 06:37](docs/BENCHMARKS.md#2026-12-22-0637-with-the-n-gram-table-held-in-ram-and-its-prompt-cache-off-llamacpp-keeps-the-ssd-out-from-215-gib-available-at-118-write-toks-l0xre-needs-24)). Its 8 GiB prompt cache (`--cache-ram`'s default) made Windows page. L0xRE that way passes from 24.3 GiB (103 / 98) and pages from 21.2. `make fit ARGS='--machines'` prints, per machine, the fastest measured setup of each model. With memory held to imitate other machines (16:04), no Qwen4 setup kept the SSD out with 8.5 GiB of VRAM or 7 GiB of RAM; the one pass there is Muse Glimmer 1.5 30B STQ 3.0 on a 16 GB card with 7 GiB of RAM, **69 / 66** write / total tok/s with reasoning off ([BENCHMARKS](docs/BENCHMARKS.md#2026-12-21-1604-other-machines-memory-on-this-5080-only-muse-glimmer-stq-30-passes-at-69-toks-no-qwen4-setup-passes-with-85-gib-of-vram-or-7-gib-of-ram)). Sized from the GGUF's layer table (2026-12-22 00:54), L0xRE with `--n-cpu-moe 32` writes **70 / 67** write / total tok/s on the 10 GB-card profile (reasoning off; 32K prompt at 2,782 read tok/s) but, with page faults counted, reads ~30 KiB per generated token from the SSD (04:26), so no measured Qwen4 setup keeps the SSD out on a 10 GB card; llama.cpp the same way pages ([BENCHMARKS 00:54](docs/BENCHMARKS.md#2026-12-22-0054-qwen4-on-a-10-gb-card-memory-held-l0xre-keeps-the-ssd-out-at-70-write-toks-with---n-cpu-moe-32-llamacpp-pages)). Why the GGUF passes changed: until 2026-12-22 02:20 the check counted a program's own file reads, not pages of a mapped file read in through page faults, and both llama.cpp and L0xRE read tensors over 4 GiB (the 10.7 GiB n-gram table) on demand through a mapping by default (`--lazy-mode auto`). The check now counts those faults (B-330), and fails any llama.cpp or L0xRE start without `--lazy-mode off` whatever its counters say (B-341). **Smaller models without the SSD, on this PC (19:20):** Muse Glimmer 1.5 STQ 2.5 writes **297 / 258** (reasoning off) and Inkling 2 Mini **236 / 227**, 3.2× and 2.6× the best strict Qwen4 setup, with the same scores on the first 50 MATH-500 and HumanEval problems; they read long prompts at 2,100 and 6,600 read tok/s ([BENCHMARKS](docs/BENCHMARKS.md#2026-12-21-1920-smaller-models-keep-the-ssd-out-on-this-pc-muse-glimmer-stq-25-writes-297-toks-inkling-2-mini-236-qwen4-under-the-same-rule-92)).
The tables below are the 2026-12-14 medians of 3 starts until they have been repeated.

Every figure below links to its dated section in [docs/BENCHMARKS.md](docs/BENCHMARKS.md); every work item, kept or
dropped, is in [docs/BIBLE.md](docs/BIBLE.md).

### How to read these numbers

| Term | What it means | Unit | Better |
|---|---|---|---|
| **Prompt size** | Tokens the model was sent and had to read before answering (a token is ~¾ of an English word) | tokens | – |
| **Context window** | The most tokens (prompt plus answer) the server was started to hold | tokens | bigger lets you send more |
| **Output size** | Tokens the model wrote; with reasoning on, its thinking tokens count too | tokens | – |
| **Read speed** | Prompt size ÷ seconds until the first output token arrives | **read tok/s** | higher |
| **Time to first token** | How long you wait before anything appears: prompt size ÷ read speed | seconds | lower |
| **Write speed** | (Output size − 1) ÷ seconds from the first to the last output token | **write tok/s** | higher |
| **Total speed** | Output size ÷ the whole request's time, reading included | **total tok/s** | higher |

Reasoning off: the model answers directly, greedy (temperature 0). Reasoning on: it thinks first, with the model
card's sampling (temperature 1.0, top-p 0.95, top-k 20); its write speed includes the thinking tokens, since you wait
for them. Write speed depends on the text: the drafter (DFlash2) guesses several tokens at a time and is right more
often on code, JSON and edits than on free prose, so each task gets its own number.

### Inputs: the setup and the tests

**Setup.** Engine **Basalt v0.7.3** (the default; Basalt's unreleased main, commit 8a71034, built here, alongside) ·
weights **stock NVFP4 pack** of Qwen4-35B-A3B (34.4 GB) · drafter **DFlash2** · mode **`long`**: context window
**262,144 tokens**, NVFP4 KV cache. The desktop as used (Discord, Brave, Orca open): 15.8–17.0 GiB of RAM available at
start, ~1.3 GB of VRAM held by other apps. Median of 3 starts (v0.7.3) / 4 starts (main), each task run 3 times
([BENCHMARKS 2026-12-14 10:25](docs/BENCHMARKS.md#2026-12-14-1025-basalt-main-against-v073-110-faster-writing-same-answers-945cafc-alone-shows-nothing)).

**Tests** (prompt and output sizes as measured):

| Test | What the model gets | Prompt size | Output size | What is measured |
|---|---|---:|---:|---|
| Prose | "write a 600-word essay" | 48 tokens | 718–768 tokens (cap 768) | write speed |
| Code | "write an LRU cache module with tests" | 55 tokens | 768 tokens (the cap) | write speed |
| JSON | "return 40 employee records as JSON" | 82 tokens | 768 tokens (the cap) | write speed |
| Code edit | 24 short functions to rewrite | 1,050 tokens | 768 tokens (the cap) | write speed |
| 3D game | "write a playable 3D Snake game" | 144 tokens | 2,000–4,200 tokens | write speed; the code must parse |
| Agent | a 23,400-token codebase plus a feature to add | **23,400 tokens** | 1,100–4,300 tokens (median ~3,500) | read, write and total speed |
| MATH-500 | the first 50 competition problems | ~94 tokens each | ~200–300 tokens each (off), ~330–380 (on) | write speed and right answers |
| Long prompt | a document of numbered records | **135,186 tokens** (also 33K to 1.02M) | 1–2 tokens | read speed |
| Long context | the same document, then "copy out these 60 records" | 33K to 1.02M tokens | ~1,500 tokens | write speed with the context full; recall |

### Results: reading (how long you wait before the answer starts)

Default setup (`long`, 262,144-token context window):

| Prompt size | Read speed, v0.7.3 (default) | Read speed, main 8a71034 | Time to first token (default) |
|---|---:|---:|---:|
| **135,186 tokens** (long prompt) | **16,725 read tok/s** | 16,816 read tok/s | **8.1 s** |
| 23,400 tokens (agent codebase), reasoning off | 15,726 read tok/s | 16,044 read tok/s | 1.5 s |
| 23,400 tokens, reasoning on | 16,312 read tok/s | 16,689 read tok/s | 1.4 s |

Longer prompts need mode **`max`** (context window **1,048,576 tokens**; one start each, 18.2–20.0 GiB of RAM
available, [02:25](docs/BENCHMARKS.md#2026-12-14-0225-long-context-writing-speed-and-recall-to-a-million-tokens)):

| Prompt size | Read speed | Time to first token | Recall (records copied back exactly) |
|---|---:|---:|---:|
| 33K tokens | 18,047–18,643 read tok/s | ~1.8 s | 100% |
| 135K tokens | 17,329–18,167 read tok/s | 7.4–7.8 s | 97–100% |
| 556K tokens | 12,587 read tok/s | ~44 s | ≥33–67% (strict grading) |
| 1.02M tokens | 6,503–7,847 read tok/s | ~2.2–2.6 min | ~33% |

- Best 135K read so far: **19,259 read tok/s** (7.0 s to the first token) with 19.5 GiB of RAM free.
- Free RAM at start matters most for reading: below ~16 GiB available, Basalt reads some experts from the SSD and
  everything slows (see [AGENTS.md](AGENTS.md), machine facts).
- Recall falls past ~556K tokens (the model, not the engine: int8 and NVFP4 KV caches recall the same). For work that
  needs every detail, keep prompts under ~556K.

### Results: writing (how fast the answer comes out)

Default setup, prompt and output sizes as in the tests table:

| Test (prompt → output) | Reasoning off: v0.7.3 (default) | Reasoning off: main 8a71034 | Reasoning on: v0.7.3 | Reasoning on: main 8a71034 |
|---|---:|---:|---:|---:|
| Prose (48 → ~760 tokens) | 210 write tok/s | 214 write tok/s | 205 write tok/s | 220 write tok/s |
| Code (55 → 768) | 419 write tok/s | 423 write tok/s | 313 write tok/s | 308 write tok/s |
| JSON (82 → 768) | 491 write tok/s | **538 write tok/s** | 389 write tok/s | 401 write tok/s |
| Code edit (1,050 → 768) | 732 write tok/s | **758 write tok/s** | – | – |
| 3D game (144 → 2,000–4,200) | 428 write tok/s | **452 write tok/s** | – | – |
| Agent (23,400 → ~3,500): write | 512 write tok/s | 535 write tok/s | 350 write tok/s | 372 write tok/s |
| Agent: total, reading included | 423 total tok/s | 435 total tok/s | 338 total tok/s | 351 total tok/s |
| MATH-500 (~94 → ~250 off / ~350 on) | 477 write tok/s | 500 write tok/s | 515 write tok/s | 526 write tok/s |

Writing with a long prompt already in the context (mode `max`, the copying task; it accepts ~90% of drafts, so it
writes faster than free text would, [02:25](docs/BENCHMARKS.md#2026-12-14-0225-long-context-writing-speed-and-recall-to-a-million-tokens)):

| Prompt in context | Write speed |
|---|---:|
| 33K tokens | 684–702 write tok/s |
| **135K tokens** | **644–660 write tok/s** |
| 556K tokens | 274 write tok/s |
| 1.02M tokens | 115–158 write tok/s |

- Main is Basalt's unreleased branch, built here (`scripts/build_basalt.py`): 1–10% faster on most tasks (code with
  reasoning on: −1%), same answers. Basalt v0.8.0 (2026-12-15) is the release after it, and v0.10.0
  (2026-12-19) the one after that: `make daily` starts v0.10.0 since 2026-12-21. v0.7.3 stays `serve.py`'s default, and the
  one in these tables.
- With reasoning on, edit and game thought for very different lengths per start, so they aren't compared.
- **A whole coding task with a 137,600-token codebase** (Basalt v0.8.0, 256K context window, reasoning off, 2026-12-15): read at
  **20,950 read tok/s** (6.6 s to the first token), 3,286 tokens written at **529 write tok/s**, 12.9 s in all. With
  reasoning on: the same reading, 5,360 tokens at 365 write tok/s, 21.4 s. Strata v0.2.32 took 95 s and 311 s
  ([BENCHMARKS 2026-12-15 19:35](docs/BENCHMARKS.md#2026-12-15-1935-strata-v0232-against-basalt-v080-and-v073-at-256k-context-basalt-reads-3545-faster-and-writes-415-faster)). v0.7.3's own run of this
  task doesn't count (other programs took its RAM); the repeat hasn't run yet.

### Results: accuracy (right answers, default setup)

| Test | Reasoning off | Reasoning on |
|---|---:|---:|
| GSM8K (grade-school maths, 1,319 problems) | 1,268 right (96.1%) | 248 and 242 of the first 250 (two runs) |
| HumanEval (164 Python functions, unit tests) | 152 right (92.7%) | 159 and 158 right (one regraded 2026-12-22, B-337) |
| MATH-500 (500 competition problems) | 467 right (93.4%) | **495 right (99.0%)** |
| AIME 2025 (30 hard problems) | 12 right | **29 right** |
| *Basalt v0.10.0 (`make daily` since 2026-12-21):* HumanEval / MATH-500 / AIME | 152 / **472 (94.4%)** / 12 | 153 and 158 / **498 (99.6%)** / **29** ([BENCHMARKS 17:14](docs/BENCHMARKS.md#2026-12-21-1714-basalt-v0100-becomes-daily-40-of-40-games-without-a-loop-same-accuracy), [03:28](docs/BENCHMARKS.md#2026-12-22-0328-basalt-v0100-with-reasoning-on-run-again-aime-2025-29-of-30-humaneval-158-of-164-by-a-fixed-grader)) |

Every mode scores the same within noise, and Basalt main matched v0.7.3 on the 50-problem MATH-500 check. The NVFP4
pack keeps 93.7% of the full-precision model's top-1 choices (KLD 0.072 on Basalt's suite). These sets are public and
likely in the training data: they compare setups, not models.

### Every mode (Basalt v0.7.3 · NVFP4, one start each, 2026-12-14 01:39–02:08)

Same tests and sizes as above (agent: 23,400-token prompt, ~3,500 tokens written). Higher is better in every column.

| Mode (context window) | Reasoning | Prose write tok/s | Code write tok/s | JSON write tok/s | Edit write tok/s | 3D game write tok/s | Agent write tok/s | Agent read tok/s (23,400-token prompt) | Agent total tok/s |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `long` (262,144), default | off | 211 | 409 | **549** | 730 | 434 | **528** | 15,579 | **429** |
| `long` | on | 206 | 293 | 428 | 391 | 336 | 369 | 16,260 | 351 |
| `fast` (65,536) | off | 205 | 413 | 530 | **762** | 442 | 525 | 15,643 | 425 |
| `fast` | on | 209 | 274 | 430 | 382 | 326 | 368 | 16,337 | 345 |
| `mtp` (65,536) | off | **249** | 395 | 518 | 695 | **452** | 493 | 16,353 | 411 |
| `mtp` | on | 232 | 313 | 426 | 454 | 348 | 351 | **17,267** | 340 |
| `max` (1,048,576) | off | 210 | **418** | 524 | 733 | 423 | 490 | 14,739 | 407 |
| `max` | on | 211 | 290 | 429 | 457 | 303 | 358 | 13,846 | 341 |

`long` and `fast` write alike; `mtp` writes prose fastest but maths with reasoning on 12–13% slower (its drafts are
accepted less on thinking text); `max` is for prompts past 262K ([02:08](docs/BENCHMARKS.md#2026-12-14-0208-every-mode-on-todays-defaults-and-a-million-token-prompt)).

### Every framework and model tried (best measured, reasoning off)

Write speeds use the tests above (prompt 48–1,050 tokens, 768 written). Read speed is at the prompt size in brackets.

| Framework · weights | Measured | Prose write tok/s | Code write tok/s | JSON write tok/s | Edit write tok/s | Read tok/s (prompt size) | Status |
|---|---|---:|---:|---:|---:|---:|---|
| **Basalt main 8a71034 · NVFP4** · `long` | 2026-12-14 | 214 | 423 | 538 | 758 | 16,816 (135K) | built here; waits for a release |
| **Basalt v0.7.3 · NVFP4** · `long` | 2026-12-13, less VRAM in use (0.9 GB) | 212 | **447** | 531 | **819** | 14,878 (135K) | **default** |
| Basalt v0.7.3 · NVFP4 · `long` | 2026-12-14, apps open | 210 | 419 | 491 | 732 | 16,725 (135K) | default, today's desktop |
| **Basalt v0.10.0 · NVFP4** · `long` | 2026-12-21, median of 3 starts | **241** | 448 | 545 | 786 | 19,521 (135K) | **`make daily`** since 2026-12-21 |
| Basalt v0.8.0 · NVFP4 · `long` | 2026-12-15, driver 617.24, one start | 227 | 459 | 581 | 830 | 20,010 (135K) | installed; `make million` |
| Basalt v0.7.3 · NVFP4 · `long` | 2026-12-15, driver 617.24, one start | 215 | 431 | 573 | 818 | 20,415 (135K) | default, newest driver |
| Strata v0.2.32 · its Balanced-v3 pack · 256K context | 2026-12-15 | 59 | 59 | 67 | 55 | 4,602 (135K) | tested; same accuracy, 4–15× slower to write |
| Strata v0.2.32 · its Balanced-v3 pack · 64K context | 2026-12-15 | 83 | 82 | 111 | 107 | 4,870 (23K) | tested; faster than at 256K, still far behind Basalt |
| Basalt v0.7.3 · STQ-Trellis 3.0 bpw · `fast` | 2026-12-12 | 194 | 295 | 471 | 656 | ~7,000 (27K) | tested; slower; deleted |
| qwen4_fast v0.4.1 · IQ3_XXS (GSQ-RCO) | 2026-12-13 | 72 | 147 | 160 | 230 | ~2,100 (4K–61K) | tested; slower; deleted |
| Betelgeuse v0.10.0 (built here for sm_120) · Unsloth UD-IQ4_XS · 64K | 2026-12-15 | 84 | 137 | 175 | 230 | 5,312 (23K); 5,907 (61K) | tested; fastest GGUF engine |
| RustingStrata v1.8.5 · Unsloth UD-IQ4_XS · 64K, warmed up | 2026-12-15 | 76 | 114 | 150 | 155 | 2,123 (23K); 2,227 (33K, first pass) | tested |
| llama.cpp b12977 · Unsloth UD-IQ4_XS · 64K, no mmap | 2026-12-14 | 41 | 67 | 102 | 89 | 1,519 (23K) | tested; less RAM free than 12-12 |
| llama.cpp b12977 · Unsloth UD-IQ4_XS | 2026-12-12 | 65 | 111 | 125 | 133 | ~870 (27K) | tested |
| *Reference: a community Basalt run, Linux RTX 5080, 47 GB RAM* | – | 387 | – | 907 | – | 20,664 (16K) | not this PC |

The GGUF rows share one file and a 64K context window ([BENCHMARKS 2026-12-15 00:19](docs/BENCHMARKS.md#2026-12-15-0019-the-gguf-head-to-head-betelgeuse-is-the-fastest-gguf-engine-all-far-behind-basalt)):
Betelgeuse reads 2–4× faster than the other GGUF engines, and Basalt on its NVFP4 pack reads ~3× and writes 2.4–3.3×
faster than Betelgeuse. The display was off (Modern Standby) for all of them but llama.cpp's; clocks measured since then don't
drop in that state, so the numbers probably stand, but the planned repeat hasn't run. Strata (Basalt's main rival) on its own Balanced
pack reads 3.5–4.5× slower than Basalt and writes 4–15× slower ([BENCHMARKS 2026-12-15 19:35](docs/BENCHMARKS.md#2026-12-15-1935-strata-v0232-against-basalt-v080-and-v073-at-256k-context-basalt-reads-3545-faster-and-writes-415-faster)); its smaller Compact pack
hasn't been measured. Everything else considered (engines, packs, drafters, GPU "unlocks",
public claims) is in [docs/LANDSCAPE.md](docs/LANDSCAPE.md); what comes next is in [docs/ROADMAP.md](docs/ROADMAP.md).

## Use it

**[docs/GUIDE.md](docs/GUIDE.md)** is the walkthrough: which engine to pick, how to start and stop it, the chat page, Claude
Code and other programs, long prompts, other devices, and what to do when something goes wrong. The short version, from
this folder (`gmake` is GNU make's name on this PC; on Linux type `make`):

```
gmake check        # free RAM and video memory, and what holds them; changes nothing
gmake daily        # Basalt v0.10.0, 256K context; opens its chat page at http://127.0.0.1:8090
gmake stop         # or Ctrl+C in its window
gmake              # every command, by category: servers, everyday, measure, install and build, upkeep
```

Anything that speaks OpenAI (`http://127.0.0.1:8090/v1`) or Anthropic (`http://127.0.0.1:8090`) can connect, with any API key
and any model name. `"reasoning_effort": "none"` skips the thinking. On another PC, `make install` downloads everything first
(about 35 GB).

## What runs, and why this stack

| | Default: **Basalt + NVFP4** | Alt: **Basalt + STQ 3.0 bpw** | Fallback: **llama.cpp + UD-IQ4_XS** |
|---|---|---|---|
| Engine | [jesdga95/basalt](https://github.com/jesdga95/basalt) v0.7.3, prebuilt Windows x64, Blackwell-only | same | [ggml-org/llama.cpp](https://github.com/ggml-org/llama.cpp) b12977, CUDA 13.5, native sm_120 |
| Weights | [jesdga/Qwen4-35B-A3B-Basalt](https://huggingface.co/jesdga/Qwen4-35B-A3B-Basalt) NVFP4, 34.4 GB | [florian862-art/…-STQ-Basalt](https://huggingface.co/florian862-art/Qwen4-35B-A3B-STQ-Basalt), 28.5 GB | [unsloth/Qwen4-35B-A3B-GGUF](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF), 32.0 GB |
| Accuracy vs BF16 | **93.7% top-1** | 91.2% top-1, KLD 0.133 | not published on the same suite |
| Speculative decoding | DFlash2 block drafter (or `--mode mtp`) | same | MTP head |
| Placement here | 12.5 GiB on the GPU, ~7 GiB of experts in RAM | ~98% of experts in VRAM | CPU experts + n-gram table, via `--fit` |
| **Measured** prose / code / JSON / edit | **212 / 447 / 531 / 819 tok/s** | 200 / 249 / 405 / 559 (Dec 12: 194 / 295 / 471 / 656) | 65 / 111 / 125 / 133 |
| **Measured** 3D Snake game, one shot | **462 tok/s, 5 s** | 260 tok/s, 8 s | — |
| **Measured** prompt reading | **13–15K tok/s** at 4K and 135K tokens | 5–12K | ~870 |

Reasoning off, greedy, median of 3 runs. With reasoning on, NVFP4 `long` gives 217 / 347 / 478 / 594, and the game
takes 13 s at 333 tok/s including ~2,900 reasoning tokens. Every configuration's Snake game parsed as valid Python.

The NVFP4 pack keeps nearly half of its experts in RAM on this card (7.4–7.9 of 16.9 GiB, computed on the CPU) and
*still* beats the STQ pack, which keeps
nearly all of them in VRAM, at 2.5 points higher accuracy. Against STQ's best result on either test day it is 1.5×
faster writing code, 1.7× on the game, 1.25× on prose and edits and 1.15× on JSON. (The STQ runs had 2.4–3.1 GB of
VRAM held by other apps against ~1 GB for NVFP4; an equal rerun wasn't possible because STQ was deleted to make disk
room.) NVFP4 is the 5080's native tensor-core format, while STQ's 3-bit codes have to be decoded in the kernel, which
is the likely reason. The earlier pick of STQ was made on published numbers and on disk space.

`long` (256K context, NVFP4 KV) is the default because it measured the same speed as `fast` (64K, int8 KV) and loads
the same split; its KV cache costs +0.006 KLD. Basalt borrows expert slots for KV only above ~64K of actual context.

Why not the others (detail in [docs/STACKS.md](docs/STACKS.md)):

- **qwen4_fast** (chenwainuo, "653 tok/s on an RTX 5080"): installed and measured here at 72–230 tok/s. Its number
  is a HumanEval average with every expert resident on a headless Linux card. Here 7–12% of its experts sit in RAM,
  the GPU shows 99% busy at 108 W while it waits on PCIe, and the Windows build is greedy-only. `python scripts/install.py --stack qwen4fast` if you want
  to try it.
- **TensorFold FITQ**: Linux + CUDA 13 + Zig only, slower published 16 GB numbers, needs ≥24 GiB inside WSL. Kept as
  an optional WSL wrapper: [wsl/tensorfold.sh](wsl/tensorfold.sh).
- **LookAtMyQuant 14.7 GB**: Triton/PyTorch, no Windows support, and 14.7 GB doesn't fit beside the desktop.
- **Betelgeuse**: the fastest engine for GGUF files here, but it reads ~3× and writes 2.4–3.3× slower than Basalt
  (`make betelgeuse`; built from source, because its Windows download doesn't support this card).
- **Strata**: reads ~4× and writes 4–15× slower than Basalt at 256K (`make strata`).
- **gpu-unlock**: doesn't support RTX 50-series.
- **vLLM / SGLang**: a 35B MoE at usable precision doesn't fit in 16 GB, and neither offloads experts as well.

## Options

The presets cover everyday use. `serve.py` has every engine and mode, and without options it starts Basalt v0.7.3, the version
the benchmarks above use:

```
python scripts/serve.py                                # long: 256K context, NVFP4 KV
python scripts/serve.py --runtime basalt-v0.10.0       # the same on v0.10.0 (what `make daily` runs)
python scripts/serve.py --mode fast                    # 64K context, int8 KV
python scripts/serve.py --mode mtp                     # MTP drafter: ~0.5 GiB less VRAM, best free-prose speed (273 tok/s)
python scripts/serve.py --mode max                     # the full 1M context; needs free RAM, see docs/TUNING.md
python scripts/serve.py --stack betelgeuse             # or strata, llamacpp, rstrata, l0xre, flyx, qwen4fast
python scripts/serve.py --engine-args="--expert-cache 3500 --vram-reserve-mib 1024"
python scripts/serve.py --dry-run                      # print the command only

python scripts/install.py                              # Basalt v0.7.3 and its model
python scripts/install.py --model basalt-stq-3.0       # 28.5 GB pack: less disk, slower, 91.2% top-1
python scripts/install.py --stack llamacpp             # fallback stack; also qwen4fast, betelgeuse, strata (make install-<engine>)
python scripts/install.py --skip-model                 # engine only (~1 GB)

python scripts/bench.py --runs 5 --json bench-mine.json
python scripts/bench.py --thinking                     # reasoning on (agent-realistic)
python scripts/bench.py --workloads game               # one-shot 3D Snake game; saves the code to bench-out/
python scripts/bench.py --prefill 4096,32768,131072
python scripts/matrix.py --configs nvfp4:fast,nvfp4:long   # start each config, bench it, stop it
python scripts/report.py docs/benchmarks/2026-12-13-matrix/matrix.json --out report.html
```

## Where things go

| What | Where |
|---|---|
| Engines, CUDA 13 DLLs, models, download cache | `%LOCALAPPDATA%\locallm` (Linux: `~/.local/share/locallm`; override with `LOCALLM_HOME`) |
| Pinned versions, URLs, SHA-256 | [config/pins.json](config/pins.json) |

Models stay **out of this repo** because it lives in OneDrive: syncing a 34 GB file, or OneDrive evicting it to
the cloud, breaks the memory-mapped reads both engines rely on. Models should sit on a local NVMe drive.

Your system CUDA 12.9 toolkit isn't touched; the engines use the CUDA 13.5 runtime and cuBLAS DLLs installed next
to them (driver 610.60 runs them).

## Getting more out of the card

The published 16 GB numbers assume ~15.5 GiB of free VRAM. On this desktop the 5080 also drives the display, and
2–5 GB is taken before the model loads; `make check` lists which apps hold it (desktop compositor ~1.2 GB, Discord
~0.9 GB, Brave ~0.5 GB when measured). In order of impact (details in [docs/TUNING.md](docs/TUNING.md)):

1. **Start the server with ≥16 GiB of RAM available** (Task Manager → Performance → Memory → Available). Basalt
   places the experts once, at start; below that line it reads part of them from the SSD while generating. Measured
   with the usual apps open: 16.1 GiB available → 381 tok/s code, 433 tok/s agent writing; 13.3 GiB → 161 and 184.
   `make low-ram` (`--vision off`) lowers the line by ~1 GiB if you don't need image input. Free RAM *after* the start
   matters less, until it drops under 2 GB: then Basalt stops long requests (that ended the 512K-token test).
2. **Prompt chunks of 16K tokens (8K below 19.0 GiB available), with Basalt's RAM copy kept pinned** (`serve.py`
   does this by default). Long prompts read ~2× faster (32K and 128K prompts at 18–19K tok/s, against 5–12K and 9–10K
   with the auto chunk), because each chunk borrows fewer GPU cache slots than the RAM copy covers. When more than 19.6 GiB is
   available, `serve.py` also raises `--ram-reserve-mib` so the copy stays under the GPU's pin budget; a pageable
   copy writes ~8% slower. The presets don't: the same setting makes Basalt refuse requests sooner when RAM runs low. Details: [TUNING §1d](docs/TUNING.md#1d-prompt-chunk-size-and-basalts-pinned-ram-copy).
3. **Drive the monitor from the CPU's iGPU** (Core Ultra 9 285K has one; it's disabled right now). This frees the
   whole card: a community RTX 5080 run on Linux with 47 GB RAM got 387 prose / 907 JSON tok/s from this pack.
4. Close GPU-heavy apps, or turn off their hardware acceleration, before starting the server.
5. Raise `TdrDelay`, and keep a page file of at least 32 GB.

Expect real coding/agent traffic at roughly 60–80% of the bench's structured-output peak: drafters accept fewer
tokens on novel prose than on JSON or repetitive edits.

## Layout

```
Makefile                  everyday commands: `make` lists them by category (scripts/make_help.py)
DEPENDENCIES.md           every program the repo needs, and what it downloads itself
scripts/start.py          the presets behind `make daily` and the others
scripts/claude_local.py   Claude Code on the local server
scripts/doctor.py         read-only machine check
scripts/install.py        pinned, hash-verified install of an engine + model
scripts/serve.py          start any engine in any mode
scripts/strata_setup.py   save Strata's settings for one context size
scripts/build_basalt.py   build Basalt's main branch from source (no system CUDA install); build_betelgeuse.py: Betelgeuse
scripts/bench.py          stdlib benchmark: output tok/s, TTFT, prompt reading, GPU load, one-shot game
scripts/evals.py          accuracy: GSM8K, HumanEval, MATH-500, AIME 2025
scripts/matrix.py         run bench.py / evals across stacks x modes x reasoning, one server at a time
scripts/sweep.py          one engine flag at a time, from config/sweeps/*.json
scripts/report.py         render a matrix as a self-contained HTML report
scripts/ballast.py        hold RAM to simulate a busier desktop (vram_ballast.py: VRAM)
scripts/save_reports.py   refresh the copies of reports 1-11 (posted on PR #1) in docs/reports/
scripts/common.py         shared helpers
config/pins.json          every download, pinned
config/sweeps/            engine-flag sweeps
wsl/tensorfold.sh         optional TensorFold FITQ stack under WSL2
docs/GUIDE.md             how to use it every day
docs/ROADMAP.md           the whole plan: done, now, next, waiting on decisions, watching
docs/STACKS.md            the research, the posted claims, and what they measured here
docs/LANDSCAPE.md         every engine, quant, drafter, knob and claim considered, with status
docs/TUNING.md            Windows / VRAM / RAM tuning
docs/BENCHMARKS.md        measured results on this machine, dated
docs/journal/             one file per day: what was asked, tried, learned, decided
docs/benchmarks/          raw JSON, server logs, generated games, HTML reports
docs/reports/             the reports (1-11 were posted on PR #1, merged; later ones are written here)
docs/upstream/            bug-report drafts for upstream projects (not posted)
docs/archive/             working logs, data and helper scripts from the sessions
```
