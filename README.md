# locallm

Run **Qwen4-35B-A3B** (35B-parameter MoE, ~3B active per token) as fast as an **RTX 5080 16 GB** allows, behind an
OpenAI-compatible API at `http://127.0.0.1:8090/v1`, on native Windows 11.

This repo writes no inference engine of its own. It distills the community stacks that already produce the headline
numbers into pinned, hash-checked install and serve scripts, plus a benchmark suite.

**Want to use it? → [docs/GUIDE.md](docs/GUIDE.md)**: `gmake daily`, then chat at <http://127.0.0.1:8090>.

**Every number, and which model? → `gmake dashboard`** ([docs/dashboard.html](docs/dashboard.html)): speed, long prompts, memory, accuracy, engine versions and every run by category. Under "Pick a model", say how much video memory, RAM and CPU you are willing to give, how fast it must write, which leaderboard
score it needs and whether it may reason, and see what fits, with the command that starts it. `gmake fit VRAM=10 RAM=12` is the same in the terminal.

## Speed on this PC (as of 2026-12-31)

**In one line:** `gmake daily` writes at **679 write tok/s / 601 total tok/s** with reasoning off and **499 / 463** with it on (average
of six tasks), reads a **135,186-token prompt in 11.5 to 32 s** (the more RAM is free, the faster), and **never reads the model from the SSD** while it runs. For scale,
llama.cpp, the common engine most people run, writes at 118 / 111 here under the same rule.

**Faster since 2026-12-31:** `daily` runs on Basalt v0.12.0. On the same day and the same six tasks it wrote **752 / 538** against 667 / 487 on v0.11.0 with reasoning off, and 619 / 487 against 489 / 402 with it on
(one run each, 2K prompt chunks), and it gets as many problems right: 626 of 694 on both ([BENCHMARKS](docs/BENCHMARKS.md#2026-12-31-1256-qwen4-answers-as-many-problems-right-on-basalt-v0120-daily-moves-to-it-recall-missed-its-mark-so-long-stays)). The line above and the detailed
tables below are v0.11.0's three starts of 2026-12-23. `long` stays on v0.11.0.

**The rule since 2026-12-22:** nothing reads the model from the SSD after it has loaded: no weights, no lookup table, no paging. `serve.py`
refuses a setup that would, a guard stops a server that does, and every benchmark runs under both. The two presets that
were allowed to are gone since 2026-12-29. The default changed because of it: the NVFP4 pack that `daily` ran before
reads ~30 KiB from the SSD per generated token, and has no room for that table in 32 GB of RAM
([BENCHMARKS](docs/BENCHMARKS.md#2026-12-21-0921-the-n-gram-table-in-ram-puts-experts-on-the-ssd)).

Every figure links to its dated section in [docs/BENCHMARKS.md](docs/BENCHMARKS.md); every work item, kept or dropped, is in
[docs/BIBLE.md](docs/BIBLE.md). What each model came to, and why it was kept or dropped, is in [docs/MODELS.md](docs/MODELS.md).

### Smaller models, for a PC you also use

`daily` takes 31.2 GiB of memory (13.6 of the card, 17.6 of RAM). These take 11 to 18, almost all of it on the card. Same ten coding prompts for each, 2026-12-25, two runs a task; averages
are over the six usual tasks. `gmake models` shows which fit right now, and starting one takes the place of the one that runs
([BENCHMARKS](docs/BENCHMARKS.md#2026-12-25-0755-six-smaller-models-on-the-same-ten-coding-prompts-muse-writes-310-toks-in-13-gib-of-the-card-minicpm5-420-and-only-two-finish-their-programs-with-reasoning-on)).

| Start it with | Model | Card / RAM it takes | Write / total tok/s, reasoning off | Write / total tok/s, reasoning on | Read tok/s (prompt size) | Programs finished, off / on (of 12) | Leaderboard index (AA) |
|---|---|---:|---:|---:|---:|---:|---:|
| **`gmake muse`** | Muse Glimmer 1.5 STQ 2.5, 132K context | 12.9 / 3.7 GiB | 381 / 320 (lowest effort) | 310 / 301 (at most 8,192 thinking tokens, `THINK=8192`) | 3,295 (98K) | **12 / 12** | **31** |
| `gmake minicpm` | MiniCPM5 15B Q4_K_M, 128K | 12.7 / 1.3 | **420 / 388** | **294 / 288** | 3,695 (97K) | 9 / 11 | 11 (2 December) |
| `gmake bonsai` | Ternary Bonsai 2.5 27B, 128K; thinks 8,192 tokens at most | 14.2 / 2.1 | 229 / 206 | 169 / 161 | 1,604 (124K) | **12 / 12** | – |
| **`gmake muse-gguf`** | the same Muse in a smaller file (IQ2_S), 128K, on any NVIDIA card; 64K takes 12.2 | 12.7 / 4.1 | 197 / 174 (lowest effort) | 144 / 141 (at most 8,192 thinking tokens) | 2,120 (98K) | 11 / **12** | **31** |
| **`gmake muse-l0xre`** | the same Muse in L0xRE's file and engine, 64K, RTX 30 cards and newer | 11.3 / 3.1 | 260 / 232 (lowest effort) | 213 / 208 (at most 8,192 thinking tokens) | 3,078 (48K) | **12 / 12** | **31** |
| `muse-gguf` when less than 13 GiB are free | without its drafter, 64K; 128K takes 10.4 | 9.8 / 3.5 | 75 / 71 (lowest effort) | 71 / 69 (at most 2,048) | 2,384 (48K) | **12 / 12** | **31** |
| `gmake inkling` | Inkling 2 Mini Ora 2.6bpw, 64K | 10.9 / 1.9 | 178 / 157 (`THINK=off`) | 170 / 164 (at most 8,192) | 2,816 (48K) | **12 / 12** | 19 |
| `gmake ornith` | Ornith 1.5 9B Q6_K, 128K; thinks 8,192 tokens at most | **9.2 / 1.7** | 113 / 109 | 114 / 113 | **4,520** (124K) | **12 / 11** | – |
| `gmake daily` | Qwen4-35B-A3B STQ 2.5, 256K | 13.6 / 17.6 | **752 / 538** | **619 / 487** | 4,479 (124K) | 6 / 6 (of 6) | 24 |

The `muse-gguf` rows are from 2026-12-26, `inkling` without thinking from 2026-12-27, `muse-l0xre` from [2026-12-29](docs/BENCHMARKS.md). Each model here uses 4 to 5% of the CPU (about one of its 24 cores) while it writes, and 2 to 8% while it reads a long prompt.

`muse` and `daily` run on Basalt v0.12.0 since 2026-12-31, and their rows are from that day (`daily`: one run a task). Without a thinking limit it was last measured on v0.11.0: 215 / 199, 10 of 12 programs. v0.12.0 writes `daily` 12% faster than v0.11.0; `long` stays on v0.11.0
([BENCHMARKS](docs/BENCHMARKS.md), BIBLE B-464 to B-471).

Finished doesn't mean working: 8 of the 21 web pages MiniCPM5 finished have a JavaScript error and can't start; of the other models' pages 1 of 184 (2026-12-29, BIBLE B-461). Nobody played them.

Muse and MiniCPM5 did not think equally long in this table. With the same limit, 2026-12-26 ([BENCHMARKS](docs/BENCHMARKS.md)), averages over the four whole programs:

| Thinking tokens, at most | Muse: write / total tok/s, seconds a code answer, finished | MiniCPM5: the same |
|---|---:|---:|
| 2,048 | 364 / 360, **23 s, 12 of 12** | 374 / 373, 25 s, 9 of 12 |
| 8,192 | 294 / 293, 52 s, **12 of 12** | **387 / 387, 36 s, 12 of 12** |
| no limit | 272 / 271, 68 s, 10 of 12 | 358 / 358, 64 s, 7 of 12 |

"Finished" means the code was complete, not that anyone ran it. The index is Artificial Analysis' score for the full-size model at high reasoning effort.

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

**Setup** of the tables below. Engine **Basalt v0.11.0** (`daily` runs on v0.12.0 since 2026-12-31) · weights **STQ 2.5 v3 pack** of Qwen4-35B-A3B (26.5 GB: every expert on the card, the 10.7 GiB
lookup table in RAM) · drafter **DFlash2** · mode **`long`**: context window **262,144 tokens**, NVFP4 KV cache · image input off · prompt chunks of 4K
tokens. Three starts on 2026-12-23 with 20.2 GiB of RAM available and 1.5 GB of VRAM held by other apps; each task run 3 times,
the median taken, then the mean of the three starts ([BENCHMARKS](docs/BENCHMARKS.md#2026-12-23-0514-basalt-v0110-writes-2-faster-than-v0100-with-the-same-answers-the-default-packs-full-accuracy-what-it-needs-in-memory)).

**Tests** (prompt and output sizes as measured):

| Test | What the model gets | Prompt size | Output size | What is measured |
|---|---|---:|---:|---|
| Prose | "write a 600-word essay" | 48 tokens | 768 tokens (the cap) | write, total |
| Code | "write an LRU cache module with tests" | 55 tokens | 768 tokens (the cap) | write, total |
| JSON | "return 40 employee records as JSON" | 82 tokens | 768 tokens (the cap) | write, total |
| Code edit | 24 short functions to rewrite | 1,050 tokens | 768 tokens (the cap) | write, total |
| 3D game | "write a playable 3D Snake game" | 144 tokens | 2,157 tokens (off) | write, total; the code must parse |
| Agent | a 23,400-token codebase plus a feature to add | **23,400 tokens** | ~3,400 tokens (off), ~11,200 (on) | read, write, total |
| Long prompt | a document of numbered records | **135,186 tokens** (also 32,971) | 1–2 tokens | read |
| MATH-500, HumanEval | competition maths, Python functions with unit tests | ~94 tokens each (maths) | – | right answers |

### Results: reading (how long you wait before the answer starts)

`daily` picks its prompt chunk (how much of a prompt it reads at a time) from the RAM available at start. The last column is how long a conversation
can get before the guard stops the server to keep it off the SSD:

| RAM available at start | Prompt chunk | 135,186-token prompt | Time to first token | 32,971-token prompt | Longest conversation |
|---|---:|---:|---:|---:|---:|
| from 23 GiB | 16K tokens | **11,715 read tok/s** | **11.5 s** | 10,520 read tok/s | the server prints it |
| from 21.5 GiB | 8K | 9,349 read tok/s | 14.5 s | 8,464–8,575 read tok/s | the server prints it |
| from 19.5 GiB | 4K | 6,618 read tok/s | 20.4 s | 6,148 read tok/s (5.4 s) | ~200,000 tokens at 19.7 GiB, ~250,000 at 20 |
| from ~18.2 GiB | 2K, smaller RAM reserve | 4,176 read tok/s | 32.4 s | 4,027 read tok/s (8.2 s) | ~190,000 tokens |

- The longest conversations are the guard's estimates, not measured lengths; it errs on the low side.
- 4K: the three starts above; 2K: one start, 2026-12-23. 16K: one start; 8K: three; both on v0.10.0, 2026-12-22 ([01:08](docs/BENCHMARKS.md#2026-12-22-0108-make-strict-with-8k-and-16k-prompt-chunks-at-235-gib-available-a-135k-prompt-read-at-9349-and-11715-toks-writing-661--664-which-chunk-fits-follows-free-ram), [04:30](docs/BENCHMARKS.md#2026-12-22-0430-make-strict-live-the-chunk-picked-from-free-ram-and-the-step-down-both-work)).
- The price of staying off the SSD is here: the NVFP4 pack, deleted since, read the same prompt in ~6 s with 21 GiB of RAM available.
- A ~243K-token prompt, close to the whole window: 6,344 read tok/s, 38.3 s, nothing read from the SSD (v0.10.0, 4K chunks, 21.4 GiB available).
- **Past 256K tokens:** `gmake long` has a 360K window and writes as fast; 345,551 tokens: 6,348 read tok/s, 54.4 s, nothing read from the SSD (two starts, 20 GiB available).
- **Details in long prompts:** asked for 60 records out of ~135K tokens, it copied back 97% on average on v0.10.0 and v0.11.0, where in 1 run of 10 the middle 20 came back with
  invented numbers, and 94% on v0.12.0, 1 run of 6 (too few to tell the versions apart). At ~272K tokens it was 85%, at ~346K 76% (v0.11.0) and 70% (v0.12.0).
  Check details that matter ([BENCHMARKS 20:20](docs/BENCHMARKS.md#2026-12-22-2020-at-135k-tokens-the-default-finds-97-of-the-records-and-invents-a-block-in-1-run-of-10-a-smaller-ram-copy-fails-near-the-full-window)).

### Results: writing (how fast the answer comes out)

Write tok/s / total tok/s; higher is better:

| Test (prompt → output) | Reasoning off | Reasoning on |
|---|---:|---:|
| Prose (48 → 768 tokens) | 307 / 303 | 301 / 295 |
| Code (55 → 768) | 650 / 631 | 416 / 408 |
| JSON (82 → 768) | 701 / 676 | 579 / 545 |
| Code edit (1,050 → 768) | **988 / 945** | 729 / 650 |
| 3D game (144 → 2,157 off) | 666 / 659 | 456 / 449 |
| Agent (23,400 → ~3,400 off, ~11,200 on) | 760 / 395 | 512 / 432 |
| **Average** | **679 / 601** | **499 / 463** |

The agent task's total includes reading its 23,400 tokens (about 4 s with 4K chunks), so more RAM at start raises it. The writing speed is the
same down to 18.2 GiB of RAM available (679 / 590, one start). `gmake daily ARGS="--spec 32"` rewrites code 24% faster (1,227 write tok/s) and leaves the other
tasks about level, but shortens the longest conversation by ~50,000 tokens.
With reasoning on, this pack sometimes thinks for very long: 15 of 58 games reached the 21,000-token thinking limit (~50 s before the answer),
against 5 of 60 on the NVFP4 pack ([19:32](docs/BENCHMARKS.md#2026-12-22-1932-on-the-no-ssd-default-basalt-main-807657b-writes-2-faster-than-v0100-and-reads-the-same-with-reasoning-on-this-pack-thinks-to-the-limit-in-a-quarter-of-the-games)).

### Results: accuracy (right answers)

| Test | `daily` (STQ 2.5 v3), off | on | NVFP4 pack, off | on |
|---|---:|---:|---:|---:|
| MATH-500, first 50 | 45 (5 of 5 starts) | 47–50 (5 starts) | 46 | 50 |
| HumanEval, first 50 | 48 | 49 | 49 | 49 |
| MATH-500, all 500 | 464 (92.8%) | **497 (99.4%)** | 472 (94.4%) | **498 (99.6%)** |
| HumanEval, all 164 | 148 (90.2%) | **160 (97.6%)** | 152 (92.7%) | 153 and 158 |
| AIME 2025, 30 hard problems | 14 | 24, 26, 28 (3 runs) | 12 | **29** (1 run) |

The full sets for `daily`: off on v0.12.0, 2026-12-31 (626 of 694; v0.10.0 and v0.11.0 also 626, with 462, 148 and 16), on on v0.11.0, 2026-12-23. The rest is v0.10.0.
The STQ 2.5 v3 pack is more compressed: its answers sit further from the full-precision model's (KLD 0.166 against 0.072 for NVFP4). That costs about 2
points on MATH-500 and HumanEval with reasoning off, nothing measurable on them with it on, and perhaps some of the hardest maths problems (AIME: 26 on average against 29). These sets are public and likely in the training data: they
compare setups, not models.

### Every framework and model tried

Average of the six tasks, reasoning off. "Off the SSD" means the server read nothing from it while running and Windows didn't page.

| Framework · weights | Measured | Write / total tok/s | Read tok/s (prompt size) | Off the SSD | Status |
|---|---|---:|---:|---|---|
| **Basalt v0.12.0 · STQ 2.5 v3** · 256K, 2K chunks | 2026-12-31, 1 run | **752 / 538** | 4,587 (135K) | **yes** | **`gmake daily`** |
| Basalt v0.11.0 · the same, right after it | 2026-12-31, 1 run | 667 / 487 | 4,341 (124K) | yes | the comparison |
| Basalt v0.11.0 · STQ 2.5 v3 · 256K, 4K chunks | 2026-12-23, 3 starts | 679 / 601 | 4,176–11,715 (135K) | yes | runs `gmake long`; `daily` until 2026-12-31 |
| Basalt v0.10.0 · STQ 2.5 v3 · 256K | 2026-12-23, 3 starts | 664 / 591 | 6,671 (135K) | yes | replaced by v0.11.0, deleted |
| Basalt main 807657b · STQ 2.5 v3 · 256K | 2026-12-22, 3 starts | 650 / 578 | 6,513 (135K) | yes | replaced by v0.11.0, deleted |
| Basalt v0.10.0 · NVFP4 · 256K | 2026-12-22, 5 starts | 573 / 544 | ~21,800 (135K) | no: lookup table | deleted 2026-12-29 |
| Basalt v0.11.0 · Muse Glimmer 1.5 STQ 2.5 · 135K | 2026-12-23 | 298 / 256 | 2,127 (107K) | yes | smaller model, leaves 17 GiB of RAM free; tested |
| Basalt v0.11.0 · Inkling 2 Mini · 256K | 2026-12-23 | 267 / 256 (lowest effort: its reasoning can't be switched off) | 6,568 (106K) | yes | smaller model; tested |
| llama.cpp b13649 · Inkling 2 Mini UD-IQ4_XS · 64K, **in 8 GiB of the card** | 2026-12-23 | 63 / 60 (lowest effort) | 2,252 (48K) | yes | for a 10 GB card Basalt doesn't run on (RTX 3080); needs 18 GiB of RAM |
| llama.cpp b13569 · UD-IQ4_XS · 64K, table in RAM | 2026-12-22, 2 starts | 116–118 / 108–111 | 2,228 (33K) | yes, from 21.5 GiB of RAM | the fallback |
| L0xRE v0.1.8.2 · UD-IQ4_XS · 64K, table in RAM | 2026-12-22 | 103 / 98 | 3,348 (33K) | only from ~24 GiB of RAM | tested |
| Betelgeuse c4a4d2f · UD-IQ4_XS · 64K, table in RAM | 2026-12-21 | 163 / 155 | 6,112 (61K) | no: Windows paged | tested |
| RustingStrata v1.8.7 · UD-IQ4_XS · 64K | 2026-12-22 | 153 / 145 | 2,893 (33K) | no: lookup table | tested |
| FLYX v0.4.2 · UD-IQ4_XS · 64K | 2026-12-22 | 119 / 109 | – | no: Windows paged | tested |
| Strata v0.2.37 · its Balanced-v3 pack · 256K | 2026-12-22 | 107 / 106 | – | no: lookup table | tested |

Older versions, the qwen4_fast and STQ 3.0 / 4.0 tests, every mode and the per-task figures are in the
[progress table](docs/BENCHMARKS.md#progress). Everything else considered (engines, packs, drafters, GPU "unlocks", public claims) is in
[docs/LANDSCAPE.md](docs/LANDSCAPE.md); what comes next is in [docs/ROADMAP.md](docs/ROADMAP.md).

## Use it

**[docs/GUIDE.md](docs/GUIDE.md)** is the walkthrough: which engine to pick, how to start and stop it, the chat page, Claude
Code and other programs, long prompts, other devices, and what to do when something goes wrong. The short version, from
this folder (`gmake` is GNU make's name on this PC; on Linux type `make`):

```
gmake check        # free RAM and video memory, and what holds them; changes nothing
gmake daily        # Basalt v0.12.0, 256K context, text only; opens its chat page at http://127.0.0.1:8090
gmake long         # the same with a 360K context, for prompts past 256K tokens; needs ~20 GiB of RAM available
gmake stop         # or Ctrl+C in its window
gmake              # every command, by category: servers, everyday, measure, install and build, upkeep
```

Anything that speaks OpenAI (`http://127.0.0.1:8090/v1`) or Anthropic (`http://127.0.0.1:8090`) can connect, with any API key
and any model name. `"reasoning_effort": "none"` skips the thinking. On another PC, `make install` downloads everything first
(about 27 GB).

## What runs, and why this stack

| | Default: **Basalt + STQ 2.5 v3** | Fallback: **llama.cpp + UD-IQ4_XS** |
|---|---|---|
| Engine | [jesdga95/basalt](https://github.com/jesdga95/basalt) v0.12.0 (`long`: v0.11.0), prebuilt Windows x64, RTX 50 only | [ggml-org/llama.cpp](https://github.com/ggml-org/llama.cpp) b13638 (measured on b13569) |
| Weights | [florian862-art/…-STQ-Basalt](https://huggingface.co/florian862-art/Qwen4-35B-A3B-STQ-Basalt) 2.5 v3, 26.5 GB | [unsloth/Qwen4-35B-A3B-GGUF](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF), 32.0 GB; deleted here on 2026-12-29, `make install-llamacpp` fetches it |
| Speculative decoding | DFlash2 block drafter | MTP head |
| Placement here | every expert on the card, the lookup table and a copy of the experts in RAM | experts and the lookup table in RAM, the rest on the card |
| RAM available at start | ~18.2 GiB | 21.5 GiB |

- **Why STQ 2.5 v3 and not NVFP4:** Qwen4 comes with a 10.7 GiB lookup table (the n-gram table) beside its experts. NVFP4's experts fill
  the RAM on this PC, so its table stays on the SSD. STQ 2.5 v3 is small enough to put every expert on the card, which leaves the RAM to
  the table. It also writes about 11–16% faster, and pays with slower reading of long prompts and more compression.
- **Why Basalt:** under the no-SSD rule it writes over 5 times as fast as the next engine that passes, llama.cpp.
- **Strata, RustingStrata, L0xRE, Betelgeuse, FLYX:** each reads the lookup table from the SSD or makes Windows page on 32 GB of RAM, and
  the fastest writes at a quarter of Basalt's speed.
- **qwen4_fast** ("653 tok/s on an RTX 5080"): 72–230 write tok/s here; its number is a headless Linux card with every expert on it.
- **vLLM, SGLang, TensorFold FITQ, LookAtMyQuant, gpu-unlock:** don't fit in 16 GB, have no Windows support, or don't support RTX 50.

Detail: [docs/STACKS.md](docs/STACKS.md).

## Options

The presets cover everyday use. `serve.py` has every engine and mode, under the same no-SSD rule:

```
python scripts/serve.py                                # long: 256K context, NVFP4 KV, on the default pack
python scripts/serve.py --mode fast                    # 64K context, int8 KV
python scripts/serve.py --stack llamacpp               # or l0xre, betelgeuse, flyx (rstrata, strata and qwen4fast read the SSD: refused without --allow-ssd)
python scripts/serve.py --engine-args="--vram-reserve-mib 1024"
python scripts/serve.py --dry-run                      # print the command only

python scripts/install.py                              # Basalt and the default pack
python scripts/install.py --stack llamacpp             # another engine and its model (make install-<engine>)
python scripts/install.py --skip-model                 # engine only (~1 GB)

python scripts/bench.py --runs 5 --json bench-mine.json
python scripts/bench.py --thinking                     # reasoning on (agent-realistic)
python scripts/bench.py --workloads game               # one-shot 3D Snake game; saves the code to bench-out/
python scripts/bench.py --prefill 4096,32768,131072
python scripts/matrix.py --configs stq25:long          # start each config, bench it, stop it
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
to them.

## Getting more out of the card

The model needs ~18.2 GiB of RAM available and most of the card at start, and the desktop takes its share first; `gmake check` lists
which apps hold it. In order of impact (details in [docs/TUNING.md](docs/TUNING.md)):

1. **Free video memory first.** `daily` keeps every expert on the card, so another app's VRAM decides whether it starts at all. It has started
   with up to ~1.9 GB held by other apps, and was stopped by the guard with 5.5 GB held (2026-12-22: 4.6 GB of it was Orca's voice dictation,
   which keeps its model loaded after use).
2. **Then RAM.** From 21.5 and 23 GiB available, `daily` reads long prompts in bigger chunks: a 135K-token prompt starts answering after
   14.5 or 11.5 s instead of 20.8. If RAM drops under 2 GB while it serves, Basalt refuses requests rather than freezing the PC, and `daily` leaves other
   programs only ~1.3–1.8 GB before that.
3. **Drive the monitor from the CPU's iGPU** (Core Ultra 9 285K has one; it's disabled right now): frees the whole card. Not tried.
4. Close GPU-heavy apps, or turn off their hardware acceleration, before starting the server.

Expect real coding and agent traffic below the JSON and edit figures: drafters accept fewer tokens on novel text.

## Layout

```
Makefile                  everyday commands: `make` lists them by category (scripts/make_help.py)
DEPENDENCIES.md           every program the repo needs, and what it downloads itself
scripts/start.py          the presets behind `make daily` and the others
scripts/claude_local.py   Claude Code on the local server
scripts/doctor.py         read-only machine check
scripts/install.py        pinned, hash-verified install of an engine + model
scripts/serve.py          start any engine in any mode
scripts/ssd_guard.py      stops a server that reads its model from the SSD
scripts/setups.py         the measured setups to choose from (config/setups.json); fit.py: the same as a list
scripts/dashboard.py      writes docs/dashboard.html; figures.py: every stored number for it
scripts/pin.py            pin a new engine release or model (URL and SHA-256)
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
config/setups.json        the setups on the dashboard, and the result each comes from
config/sweeps/            engine-flag sweeps
docs/MODELS.md            one verdict per model: what it measured, where it stands, why it was kept or dropped
docs/MODEL-RUNS.md        every benchmark run by model, and the command that downloads each file again
docs/GUIDE.md             how to use it every day
docs/dashboard.html       every number measured here, by category, and the setups that fit the memory, speed and score you accept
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
