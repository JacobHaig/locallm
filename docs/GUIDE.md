# Guide: using a local model on this PC

How to start Qwen4-35B-A3B on this machine, connect things to it, and stop it. Everything below is already installed
here. Last checked: 2026-12-25.

**The short version.** Open a terminal in this repo's folder and type:

```
gmake daily
```

After about 30 seconds a chat page opens at <http://127.0.0.1:8090>. Leave the terminal open while you use it, and
press Ctrl+C there to stop.

`gmake` is GNU make's name on this PC (it came with Strawberry Perl). On Linux the same commands start with `make`.

## Which engine

An *engine* is the program that runs a model. The model itself is a file, in the format its engine reads. The Qwen4 presets and `muse` run
**Basalt**, the fastest here by far; the other small models run on llama.cpp. The rest are for tests: on this PC Strata, RustingStrata and L0xRE read part of
Qwen4 from the SSD while they write, and Betelgeuse and FLYX make Windows page. llama.cpp can keep off the SSD with 21.5 GiB of
RAM available, at about a fifth of Basalt's writing speed.

## Start, check, stop

| Type | What it does |
|---|---|
| `gmake` | lists every command by category: servers, everyday, measure, install and build, upkeep |
| `gmake check` | free RAM and video memory, and which programs hold them |
| `gmake models` | every model you can start, the memory each needs, and which fit now |
| `gmake daily` | starts the server and opens the chat page |
| `gmake muse` (any preset) while another runs | stops that one and starts this one |
| Ctrl+C in that window, or `gmake stop` in another | stops it and gives the memory back |

**Before starting, have about 18.2 GiB of RAM available and most of the video memory free** (`gmake check` shows both). Basalt decides once,
at start, where every part of the model goes. When it doesn't fit in RAM and video memory, `daily` stops and says so; it
never falls back to the SSD. Voice dictation in Orca keeps 4.6 GB of video memory after you use it (seen 2026-12-22), which is
enough to stop `daily` from starting.

**When you don't use it, the model leaves memory.** After 15 minutes without a request the engine gives its RAM and video memory back. The
next request loads the model again: 2 to 5 seconds more for the first answer of the small models and 13 for `daily` (measured 2026-12-25), and the
model file is read once more, 6 to 12.5 GB, or 24 GB for `daily`. The model also has to read a long conversation again. `gmake daily IDLE=60` waits an hour; `IDLE=0` keeps the
model loaded. If another program has taken the memory meanwhile, the model can't come back until you close it.

## Presets

Only one server runs at a time, always at port 8090.

| Preset | What it is | Reads the SSD while it runs | Context window | RAM to have available |
|---|---|---|---:|---:|
| **`daily`** | Basalt on the Qwen4 STQ 2.5 v3 pack, text only | **never** | 262,144 tokens | ~18.2 GiB; 19.5, 21.5 or 23 for faster long prompts |
| `long` | the same with a 360K window, for prompts of 256K to 350K tokens; it misses more details the longer they are | **never** | 368,640 | ~20 GiB |
| **`muse`** | Muse Glimmer 1.5: the one to try when the PC has other work. 13.9 GiB of the card must be free, 14.5 for the whole window; about half of `daily`'s writing speed; ahead of Qwen4 on the public leaderboards | **never** | up to 135,168: 81,920 with 14.2 GiB of the card free, 40,960 with 13.9 (it prints which) | ~7.5 GiB |
| `minicpm` | MiniCPM5 15B: the fastest small one, low on the leaderboards; 13.2 GiB of the card | **never** | 131,072 | ~5 GiB |
| `bonsai` | Ternary Bonsai 2.5 27B; 14.5 GiB of the card. Its reasoning stops at 8,192 tokens, or it would think past any limit | **never** | 131,072 | ~5 GiB |
| `inkling` | Inkling 2 Mini: it always thinks a little; 14.5 GiB of the card | **never** | 65,536 | ~5 GiB |
| `ornith` | Ornith 1.5 9B: leaves the most of the card free (needs 10.0 GiB). Its reasoning stops at 8,192 tokens too | **never** | 131,072 | ~5 GiB |
| `low-ram-ssd` | Basalt on the Qwen4 NVFP4 pack, text only | yes, ~30 KiB per generated token | 262,144 | 15 GiB |
| `million-ssd` | the same pack with image input, for prompts past 350K tokens; it loses details in long prompts, more the longer they are | yes, the same and more on long prompts | 1,048,576 | 19 GiB |

**The rule:** nothing reads the model from the SSD while it runs unless its name ends in `-ssd`. Loading the model at start reads the
file once; that is all. `strict` is the old name of `daily`.

`daily` picks how much of a prompt it reads at a time (the chunk) from the RAM available at start: 16K tokens from 23 GiB, 8K from 21.5,
4K from 19.5, 2K below (with a smaller RAM reserve). A 135K-token prompt then waits 11.5, 14.5, ~20 or ~32 seconds; writing is equally fast. It runs
~1–2 GiB above Basalt's RAM floor, so a request is now and then refused for RAM: send it again.

Extra engine flags go in `ARGS`, for example `gmake daily ARGS="--spec 32"`: code edits 24% faster, the longest conversation
~50,000 tokens shorter. Basalt's flags are described in
`%LOCALAPPDATA%\locallm\runtime\basalt-v0.11.0\docs`. `gmake daily DRY=1` prints the full command without starting
anything, if you want to see what a preset does or run it yourself.

**The SSD guard.** `serve.py` refuses a setup that would keep part of the model on the SSD, and runs `scripts/ssd_guard.py` beside every
server that isn't a `-ssd` preset. When the model has loaded, the guard checks that all of it is in RAM and video memory and that Basalt's RAM
copy covers the expert slots a prompt chunk borrows. Then it stops the server if it reads more than 256 MiB from files or through page
faults (pages of a mapped model file, or the page file, read back in). When only the chunk is too big, `daily` starts again with the
next smaller one (16K, 8K, 4K, 2K). When it stops for good, free RAM or video memory (`gmake check` lists what holds them) and start it
again. Checked live on 2026-12-22: at 20.5 GiB a 16K start was stopped and came back on 8K
([BENCHMARKS 04:30](BENCHMARKS.md#2026-12-22-0430-make-strict-live-the-chunk-picked-from-free-ram-and-the-step-down-both-work)).

## Use it

### In the browser

<http://127.0.0.1:8090> has a chat page. `daily` is text only; `million-ssd` also takes images.

### With Claude Code

With the server running, in a second terminal:

```
gmake claude DIR=C:/path/to/your/project
```

This starts Claude Code on the local model. It changes nothing permanently: typing `claude` as usual still uses your
Anthropic account. The cost Claude Code shows is its own estimate; nothing is billed. To pass options:
`python scripts/claude_local.py --dir C:/path/to/project -p "explain this repo"`.

### With anything that speaks OpenAI or Anthropic

Most editors and chat programs have a setting for a "custom" or "OpenAI-compatible" provider:

| Setting | Value |
|---|---|
| Base URL (OpenAI) | `http://127.0.0.1:8090/v1` |
| Base URL (Anthropic) | `http://127.0.0.1:8090` |
| API key | any text, e.g. `local` |
| Model | any name, e.g. `qwen4` |
| Context length, if asked | the preset's window, e.g. `262144` |

From Python (`pip install openai`):

```python
from openai import OpenAI

client = OpenAI(base_url="http://127.0.0.1:8090/v1", api_key="local")
reply = client.chat.completions.create(
    model="qwen4",
    messages=[{"role": "user", "content": "What is a hash map? One sentence."}],
    reasoning_effort="none",   # answer at once; leave this line out to let it think first
)
print(reply.choices[0].message.content)
```

**Thinking on or off.** By default the model thinks before it answers: better on hard problems (29 of 30 right on AIME
2025, against 12 without), but you wait for the thinking. `reasoning_effort="none"` turns it off for one request.

### With long prompts (~135K tokens)

- Paste or send the whole thing: `daily` starts answering a 135K-token prompt after 11.5 to 32 seconds, by the RAM available at start.
- **Keep the conversation going instead of starting over.** The server remembers what it has read: a second question
  about the same 121,500 tokens started answering after 0.14 s. That works as long as the beginning stays the same, so put the
  long document first and your question last.
- **Check details that matter.** Asked for 60 records out of ~135K tokens, the model got 97% right on average, but in 1 run of 10 it wrote invented numbers
  for a block of 20 records from the middle, with no sign that it had (measured 2026-12-22). With `long` it got 85% at ~272K tokens and 76% at ~346K (5 runs each).
- How long a conversation can get depends on the memory free at start, and the server prints it: "Conversations up to about N tokens stay off the SSD".
  Past that it stops rather than read from the SSD. About 190,000 tokens at 18.2 GiB of RAM available; from ~21 GiB the whole window works (~243K tokens measured).
- Requests are answered one at a time; a second one waits its turn.

### From another device

```
gmake daily LISTEN=0.0.0.0
```

The server then accepts other devices, but only with a key. The command makes one the first time and prints which file it's
in (`%LOCALAPPDATA%\locallm\api-key.txt`). Use `http://<this PC's address>:8090/v1` and that key on the other device. Windows
will probably ask whether to allow it through the firewall: allow private networks only. Do this at home or over a VPN, never
open to the internet. The key check is tested; connecting from a second device isn't.

## Other models

Basalt runs only models packed in its own `.basalt` format, and only for the model families it supports (Qwen4-35B-A3B,
Qwen3.8-27B, Gemma 4, GLM-5.3-Flash and others; the list is in its README). This repo has tried only Qwen4-35B-A3B. A
different pack is used like this:

```
python scripts/serve.py --runtime basalt-v0.11.0 --model <name in config/pins.json>
```

A pack has to be added to `config/pins.json` first: `make pin-model ARGS="--hf REPO --files FILE --name NAME"` takes the
address, revision and SHA-256 from Hugging Face, and `make install-basalt MODEL=NAME` downloads it. Pinned beside
Qwen4 on 2026-12-21: Inkling 2 Mini (`inkling2-mini-nvfp4`) and Muse Glimmer 1.5 30B (`muse15-stq-3.0`, `-2.5`; these
need Basalt v0.11.0: `make install-basalt VERSION=v0.11.0 MODEL=muse15-stq-2.5`, then `--runtime basalt-v0.11.0`).
Anything that exists only as a GGUF file needs llama.cpp (`--stack llamacpp`), and tuned settings of its own.

## Measure it

With a server running, in a second terminal. The numbers depend on free RAM at the server's start (`gmake check`).

| Type | What it measures |
|---|---|
| `gmake bench-read` | read tok/s and time to the first word at 32K and ~135K-token prompts, 3 of each (needs a 256K preset; on `daily` each 135K read takes 11.5–21 s) |
| `gmake bench` | read / write / total tok/s on short tasks: prose, code, JSON and an edit, 3 runs each, up to 768 tokens out |
| `gmake evals` | accuracy with reasoning off: 50 problems each of GSM8K, HumanEval and MATH-500, plus AIME 2025's 30 |

`ARGS` passes the script's own flags: `gmake bench ARGS="--thinking"` leaves reasoning on, `gmake evals ARGS="--limit 0"`
runs every problem (hours). The benchmarks still to run for this repo are `gmake queue`: they start their own servers and need
the PC to themselves for hours.

## When something is wrong

| What you see | Why | What to do |
|---|---|---|
| "SSD guard: stopping the server" at start | the model doesn't fit in free RAM and video memory, and `daily` never uses the SSD | close something big (`gmake check` lists them), start again |
| A request fails with "RAM … GiB free" | RAM ran out while serving; Basalt refuses rather than freezing the PC | send it again; if it keeps happening, close something and restart it |
| Slow after opening a game or a video | another program took video memory | close it, restart the server |
| The answer repeats itself without end | seen here with v0.8.0 and an unreleased build, at temperature 0 | stop the answer and ask again |
| "port 8090 is in use" | a server is already running | use it, or `gmake stop` |
| Image input is refused | `daily`, `long` and `low-ram-ssd` run without it: an image needs memory the model's RAM copy uses | `gmake million-ssd` (reads the SSD) |
| HTTP 400 on a long prompt | it's longer than the context window | a shorter prompt, `gmake long` (360K tokens), or `gmake million-ssd` (1M; reads the SSD) |
| It doesn't start at all | | `gmake check`, then read the last lines in the server's window |

## Which setup fits a machine (`make fit`)

`make fit` lists the setups measured here that fit this PC as it is right now, fastest first, with the command to start
the fastest. "Fits" means a benchmark of that setup started with no more free VRAM than you have (0.25 GiB of slack: a
start can't choose what the desktop holds), you have the RAM it needed, your GPU generation is one its engine supports,
and it read **no model weights from the SSD** while writing (the files it read per generated token are measured in every
run). The RAM a run needed is all it started with when it sized itself to what it found (Basalt placing experts in RAM),
and otherwise what it took plus 2 GiB. For another machine, give its numbers:

```
make fit ARGS='--vram 8.5 --ram 7 --sm 86'   # free VRAM and available RAM in GiB; GPU: 86 = RTX 30, 89 = RTX 40, 120 = RTX 50
make fit ARGS='--all'                         # everything measured, and why each one doesn't fit
make fit ARGS='--machines'                    # per machine (a 5090, a 5080 with 32 or 16 GB of RAM, a 3080 10 GB), the fastest setup of each model
```

On 2026-12-21 the strict table ([BENCHMARKS](BENCHMARKS.md#2026-12-21-1604-other-machines-memory-on-this-5080-only-muse-glimmer-stq-30-passes-at-69-toks-no-qwen4-setup-passes-with-85-gib-of-vram-or-7-gib-of-ram))
had L0xRE (Qwen4, 92 write tok/s) and Muse Glimmer STQ 3.0 (69) for this PC, only Muse for a 5080 with 16 GB of RAM, and
nothing yet for a 3080 10 GB or a busy desktop. By 19:45 the smaller models had joined it: for this PC Muse Glimmer STQ 2.5
(297) and Inkling 2 Mini (236), for a 5080 with 16 GB of RAM Muse STQ 2.5 and 3.0, and for a 12 GB RTX 5070 Inkling at 64K
(122); v0.11.0 on 2026-12-23 wrote 298 and 267 on this PC (Inkling at its lowest reasoning effort: it can't be switched off) ([BENCHMARKS](BENCHMARKS.md#2026-12-21-1945-on-a-10-gb-class-card-only-inkling-2-mini-loads-122-write-toks-at-64k-no-ssd-muse-needs-more-vram)).
On 2026-12-22 00:54 a 3080 10 GB with 32 GB of RAM got a row: L0xRE with `--n-cpu-moe 32` (the experts of 32 layers
in RAM, sized from the GGUF's layer table) at 70 write tok/s; llama.cpp set up the same way made Windows page
([BENCHMARKS](BENCHMARKS.md#2026-12-22-0054-qwen4-on-a-10-gb-card-memory-held-l0xre-keeps-the-ssd-out-at-70-write-toks-with---n-cpu-moe-32-llamacpp-pages)).
The check then counted a program's own file reads only. Counting page faults too (04:26), L0xRE reads ~30 KiB per
generated token from the SSD there (its n-gram table, read on demand through a mapping), so the 3080 row is empty again
([BENCHMARKS 04:26](BENCHMARKS.md#2026-12-22-0426-with-page-faults-counted-l0xre-reads-30-kib-per-generated-token-from-the-ssd-and-fails-full-card-or-10-gb-llamacpp-read-nothing-on-a-warm-cache)).
llama.cpp reads its table the same way with none of it in its own counters (05:47,
[BENCHMARKS](BENCHMARKS.md#2026-12-22-0547-llamacpps-default-reads-its-n-gram-table-from-the-ssd-with-none-of-it-in-its-counters-its-passes-are-undone)),
so for llama.cpp and L0xRE only `--lazy-mode off` (the table read once at load and kept in RAM) can pass. On this PC
llama.cpp does, with its prompt cache off too, from 21.5 GiB of RAM available: 118 write tok/s, 18% of `make
daily` ([BENCHMARKS 06:37](BENCHMARKS.md#2026-12-22-0637-with-the-n-gram-table-held-in-ram-and-its-prompt-cache-off-llamacpp-keeps-the-ssd-out-from-215-gib-available-at-118-write-toks-l0xre-needs-24)):

    python scripts/serve.py --stack llamacpp

`serve.py` adds the two flags itself. With less RAM they make Windows page. L0xRE needs ~24 GiB that way. A 10 GB card puts more
experts in RAM, so it needs more (not measured).

A pass has to hold: if another start of the same setup read weights from the SSD with as much memory or more, the setup
doesn't fit. A run that made Windows write to the page file (256 MiB or more during its tests) fails too: that is the SSD
taking writes because RAM ran out.

Basalt with its 10.7 GiB n-gram table on the SSD (the `-ssd` presets) reads about 30 KiB per generated token and writes nothing. That is
not model weights, but it is the SSD: `make fit` counts it as a miss unless you add `--allow-table`. Keeping that table in RAM pushes part
of the NVFP4 pack onto the SSD on a 32 GB PC (measured 2026-12-21, [BENCHMARKS](BENCHMARKS.md#2026-12-21-0921-the-n-gram-table-in-ram-puts-experts-on-the-ssd));
`daily`'s smaller pack leaves room for it.

On 2026-12-23 the RTX 3080 10 GB with 32 GB of RAM got a row again: Inkling 2 Mini as a GGUF on llama.cpp, 63 write tok/s in 8 GiB of the card, with 18 GiB of RAM
available ([BENCHMARKS](BENCHMARKS.md#2026-12-23-1025-a-model-for-a-10-gb-card-without-basalt-inkling-2-mini-on-llamacpp-63-write-toks-in-8-gib-of-vram-nothing-off-the-ssd)). It is a smaller
model than Qwen4 and always thinks a little. One long test of it on the whole RTX 5080 ended in a blue screen in the NVIDIA driver (cause not known, BIBLE B-391). On such a PC:

```
make install-llamacpp VERSION=b13649 MODEL=inkling2-mini-gguf-iq4xs     # 16.2 GB
make fit                                                               # prints the command that starts it
```

Smaller machines are measured by holding memory on this one (a 10 GB card, a 16 GB-RAM PC); those rows say "(held)" and
their speeds are still this RTX 5080's. A card bigger than this one (a 5090) can't be imitated, so its row only lists
what fit here.

## Setting it up on another PC

Every program the repo needs, and what it downloads by itself, is in [DEPENDENCIES.md](../DEPENDENCIES.md). In short: you need an NVIDIA RTX 50-series card with 16 GB, 32 GB of RAM, driver 580 or newer, Python 3.12 or newer,
[uv](https://docs.astral.sh/uv/getting-started/installation/), git, GNU make, and an SSD with 40 GB free. Then:

```
make check
make install              # Basalt and the model, about 27 GB, every file checked
make daily
```

**The newest Basalt:** `make install-basalt-latest MODEL=none` finds the newest release upstream, pins it (URL and SHA-256) and
installs it beside the current one; the same works for llamacpp, rstrata, l0xre and flyx. `make daily` stays on the version it was
measured with, and `make daily VERSION=latest` tries the new one.

Any engine, any pinned version: `make install-<engine> VERSION=...` (the newest pinned when left out; `MODEL=none` for the engine only).
`make versions` lists every
engine's pinned versions against its newest release upstream, and `make pin-<engine> VERSION=latest` pins a new one (URL and
SHA-256) so it can be installed.
Everything goes into `%LOCALAPPDATA%\locallm` (Linux: `~/.local/share/locallm`); set `LOCALLM_HOME` to put it on another
drive.

**Linux.** The scripts run there, and on Ubuntu 24.04 (under WSL) the Basalt, llama.cpp and Strata downloads installed and
Basalt found the graphics card. Serving the model on Linux hasn't been tested: WSL here is limited to 8 GB of RAM.
Betelgeuse's build is Windows-only so far. Basalt's Linux download needs Ubuntu 24.04 or newer, and its documentation warns that
NVIDIA's 615 driver on Linux makes every answer loop before version 615.71.09.

## What was tried for this guide

On 2026-12-15 every preset of that day was started on this PC and answered questions with and without thinking, a tool call and an
Anthropic-style request. All of them also answered a question about a 121,539-token prompt correctly, except the two 64K ones. Image input worked in the
Basalt ones (`daily` ran the NVFP4 pack then). Claude Code found and fixed a planted bug on `daily` in about 5 seconds. Details:
[journal](journal/2026-12-15.md#a-guide-presets-and-scripts-that-run-on-linux-too-20452200), [logs](benchmarks/2026-12-15-presets/).
