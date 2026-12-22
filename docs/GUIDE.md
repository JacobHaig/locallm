# Guide: using a local model on this PC

How to start Qwen4-35B-A3B on this machine, connect things to it, and stop it. Everything below is already installed
here. Last checked: 2026-12-21.

**The short version.** Use **Basalt v0.10.0**. Open a terminal in this repo's folder and type:

```
gmake daily
```

After about 30 seconds a chat page opens at <http://127.0.0.1:8090>. Leave the terminal open while you use it, and
press Ctrl+C there to stop.

`gmake` is GNU make's name on this PC (it came with Strawberry Perl). On Linux the same commands start with `make`.

## Which engine

An *engine* is the program that runs a model. The model itself is a file, in the format its engine reads.

| | Use it when | First word after a ~121,500-token prompt | Writing code |
|---|---|---:|---:|
| **Basalt v0.10.0** | always, unless a row below applies | **6.9 s** (19,521 read tok/s, a 135,184-token prompt) | 448 write tok/s |
| **Betelgeuse v0.10.0** | the model you want exists only as a GGUF file | 82.5 s (1,474 read tok/s)* | 137 write tok/s |
| **Strata v0.2.32** | you want to compare it, or a later version catches up | 55.1 s (2,207 read tok/s)* | 59 write tok/s |

Same model, same accuracy within noise, all with room for the whole prompt (Basalt and Strata 256K of context, Betelgeuse
144K). The code column is from [BENCHMARKS](BENCHMARKS.md) (55 tokens in, 768 out, reasoning off; Betelgeuse at 64K). The
reading column is one request each while trying out this guide; * other programs kept the CPU busy for those two. In
benchmarks on a quieter PC Strata read a 135K-token prompt at 4,602 read tok/s and Betelgeuse a 61K-token one at 5,907.

Basalt v0.10.0 (2026-12-21) writes 11% faster than v0.8.0 with reasoning off and 9% faster with it on, and reads as
fast (three starts each, [BENCHMARKS](BENCHMARKS.md#2026-12-21-0950-basalt-v0100-against-v080-11-faster-writing-with-reasoning-off-9-on-same-reading)).
It wrote the test game 40 times without repeating itself (v0.8.0 looped in 1 of 3) and scores as the older versions do
on the accuracy sets ([BENCHMARKS](BENCHMARKS.md#2026-12-21-1714-basalt-v0100-becomes-daily-40-of-40-games-without-a-loop-same-accuracy)).
`gmake stable` (v0.7.3) remains the fallback.

## Start, check, stop

| Type | What it does |
|---|---|
| `gmake` | lists every command by category: servers, everyday, measure, install and build, upkeep |
| `gmake check` | free RAM and video memory, and which programs hold them |
| `gmake daily` | starts the server and opens the chat page |
| Ctrl+C in that window, or `gmake stop` in another | stops it and gives the memory back |

**Before starting, have 16 GiB of RAM available** (`gmake check` says so). Basalt decides once, at start, where every part
of the model goes. With less free RAM it leaves some of it on the SSD and writes at about half speed until you restart
it. Once it runs, 2–3 GiB of RAM is left for everything else, so close big programs first and stop the server when
you're done.

## Presets

Only one server runs at a time, always at port 8090.

| Preset | What it is | Context window | RAM to have free |
|---|---|---:|---:|
| **`daily`** | Basalt v0.10.0, with image input | 262,144 tokens | 16 GiB |
| `low-ram` | the same without image input | 262,144 | 15 GiB |
| `million` | Basalt v0.8.0 (v0.10.0 not yet run at 1M here) for prompts past 256K tokens; it forgets details past ~550K | 1,048,576 | 16 GiB, 19 for prompts past 500K |
| `strict` | Basalt v0.10.0 on the Qwen4 STQ 2.5 v3 pack, its n-gram table in RAM, no image input: reads **nothing** from the SSD (652–664 write tok/s average, reasoning off) and stops itself if it would. Its prompt chunk follows free RAM at start: 16K from 23 GiB available (a 135K prompt waits 11.5 s), 8K from 21.5 (14.5 s), 4K below (~21 s). It runs ~1–2 GiB above Basalt's RAM floor, so a request is now and then refused for RAM: send it again. Install: `gmake install PRESET=strict` (the 26.5 GB pack) | 262,144 | ~19 GiB |
| `stable` | Basalt v0.7.3, the version with the most tests here | 262,144 | 16 GiB |
| `betelgeuse` / `betelgeuse-long` | Betelgeuse on the GGUF file | 65,536 / 147,456 | 16 GiB |
| `strata` / `strata-64k` | Strata on its own pack | 262,144 / 65,536 | 16 GiB |

Extra engine flags go in `ARGS`, for example `gmake daily ARGS="--vision off"`. Basalt's flags are described in
`%LOCALAPPDATA%\locallm\runtime\basalt-v0.10.0\docs`. `gmake daily DRY=1` prints the full command without starting
anything, if you want to see what a preset does or run it yourself.

**The SSD guard.** `strict` runs `scripts/ssd_guard.py` beside the server, and
`python scripts/start.py <preset> --ssd-guard` adds it to any other preset. When the model has loaded (Basalt's log says so; other
engines: reads slow down, or two minutes pass), the guard checks that Basalt's RAM copy covers the expert slots a prompt
chunk borrows, then stops the server if it reads more than 256 MiB from files or through page faults (pages of a
mapped model file, or the page file, read back in). When the copy falls short, `strict` starts
again with the next smaller chunk (16K, 8K, 4K, 2K): starts at the same free RAM differ by 1,000–2,000 copies, so the
RAM line alone can't promise a fit. Both checked live on 2026-12-22: at 22.3 GiB available it picked 8K and read ~2 MiB
after loading; at 20.5 GiB a 16K start was stopped and came back on 8K ([BENCHMARKS 04:30](BENCHMARKS.md#2026-12-22-0430-make-strict-live-the-chunk-picked-from-free-ram-and-the-step-down-both-work)). `daily` reads its n-gram table from the SSD (~30 KiB a generated token), so with the guard it stops after a
few thousand tokens. When `strict` stops, free RAM (`gmake check` lists what holds it) and start it again.

## Use it

### In the browser

<http://127.0.0.1:8090> has a chat page (Basalt and Strata; Betelgeuse has none). In `daily` you can also give it
images.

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

- Paste or send the whole thing: `daily` starts answering a 135K-token prompt after about 7 seconds.
- **Keep the conversation going instead of starting over.** The server remembers what it has read: a second question
  about the same 121,500 tokens started answering after 0.14 s. That works as long as the beginning stays the same, so put the
  long document first and your question last.
- Requests are answered one at a time; a second one waits its turn.

### From another device

```
gmake daily LISTEN=0.0.0.0
```

The server then accepts other devices, but only with a key. The command makes one the first time and prints which file it's
in (`%LOCALAPPDATA%\locallm\api-key.txt`). Use `http://<this PC's address>:8090/v1` and that key on the other device. Windows
will probably ask whether to allow it through the firewall: allow private networks only. Do this at home or over a VPN, never
open to the internet. It works for Basalt and Betelgeuse. The key check is tested; connecting from a second device isn't.

## Other models

Basalt runs only models packed in its own `.basalt` format, and only for the model families it supports (Qwen4-35B-A3B,
Qwen3.8-27B, Gemma 4, GLM-5.3-Flash and others; the list is in its README). This repo has tried only Qwen4-35B-A3B. A
different pack is used like this:

```
python scripts/serve.py --runtime basalt-v0.10.0 --model <name in config/pins.json>
```

A pack has to be added to `config/pins.json` first: `make pin-model ARGS="--hf REPO --files FILE --name NAME"` takes the
address, revision and SHA-256 from Hugging Face, and `make install-basalt MODEL=NAME` downloads it. Pinned beside
Qwen4 on 2026-12-21: Inkling 2 Mini (`inkling2-mini-nvfp4`) and Muse Glimmer 1.5 30B (`muse15-stq-3.0`, `-2.5`; these
need Basalt main built with that family: `python scripts/build_basalt.py --commit f4f4a07 --models "qwen4exp;museglimmer"`),
being measured. Anything that exists only as a GGUF file needs Betelgeuse or llama.cpp, and tuned settings of its own: the
`betelgeuse` preset's are for this model.

## Measure it

With a server running, in a second terminal. The numbers depend on free RAM at the server's start (`gmake check`).

| Type | What it measures |
|---|---|
| `gmake bench-read` | read tok/s and time to the first word at 32K and ~135K-token prompts, 3 of each (needs a 256K preset; on `daily` each 135K read takes ~7 s) |
| `gmake bench` | read / write / total tok/s on short tasks: prose, code, JSON and an edit, 3 runs each, up to 768 tokens out |
| `gmake evals` | accuracy with reasoning off: 50 problems each of GSM8K, HumanEval and MATH-500, plus AIME 2025's 30 |

`ARGS` passes the script's own flags: `gmake bench ARGS="--thinking"` leaves reasoning on, `gmake evals ARGS="--limit 0"`
runs every problem (hours). The benchmarks still to run for this repo are `gmake queue`: they start their own servers and need
the PC to themselves for hours.

## When something is wrong

| What you see | Why | What to do |
|---|---|---|
| "GiB RAM available … reads some from the SSD" at start, or slow writing | less than 16 GiB was free when it started | Ctrl+C, close something big (`gmake check` lists them), start again |
| A request fails with "RAM … GiB free" | RAM ran out while serving; Basalt refuses rather than freezing the PC | close something; if it keeps happening, restart it, with `gmake low-ram` |
| Slow after opening a game or a video | another program took video memory | close it, restart the server |
| The answer repeats itself without end | seen once here with v0.8.0, at temperature 0 | stop the answer and ask again, or use `gmake stable` |
| "port 8090 is in use" | a server is already running | use it, or `gmake stop` |
| Image input is refused | `low-ram`, Betelgeuse and Strata run without it | `gmake daily` |
| HTTP 400 on a long prompt | it's longer than the context window | `gmake million`, or a shorter prompt |
| It doesn't start at all | | `gmake check`, then read the last lines in the server's window |

## Betelgeuse

```
gmake betelgeuse          # 64K context
gmake betelgeuse-long     # 144K context; fills the video memory almost completely
```

It's a llama.cpp fork, so its flags (and most advice you find about llama.cpp) apply. It's ready in about 30 seconds and leaves
more RAM free than Basalt (about 5 GiB). There's no web page; connect a client as above. The official Windows download
doesn't support this card, so the copy here was built from source with `gmake build-betelgeuse`. You only need that again for a
new version.

## Strata

```
gmake strata              # 256K context
gmake strata-64k          # 64K context; short answers come up to 2 times faster
```

It takes about a minute to start and leaves only about 1 GiB of RAM, so close other things first. It has its own chat page at
the same address. Its settings are saved once per context size by `gmake strata-setup`; that's done here, and only needed again
for a new version.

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
(122) ([BENCHMARKS](BENCHMARKS.md#2026-12-21-1945-on-a-10-gb-class-card-only-inkling-2-mini-loads-122-write-toks-at-64k-no-ssd-muse-needs-more-vram)).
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
strict` ([BENCHMARKS 06:37](BENCHMARKS.md#2026-12-22-0637-with-the-n-gram-table-held-in-ram-and-its-prompt-cache-off-llamacpp-keeps-the-ssd-out-from-215-gib-available-at-118-write-toks-l0xre-needs-24)):

    python scripts/serve.py --stack llamacpp --engine-args="--lazy-mode off --cache-ram 0"

With less RAM those flags make Windows page, so `serve.py` doesn't add them itself; it warns when the table is on the
SSD. L0xRE needs ~24 GiB that way. A 10 GB card puts more experts in RAM, so it needs more (not measured).
`--ssd-guard` refuses GGUF engines: it watches the same counters.

A pass has to hold: if another start of the same setup read weights from the SSD with as much memory or more, the setup
doesn't fit. A run that made Windows write to the page file (256 MiB or more during its tests) fails too: that is the SSD
taking writes because RAM ran out.

Basalt (every preset above) reads its 10.7 GiB n-gram table from the SSD in small pieces while it writes, about 30 KiB per
generated token and nothing written. That is not model weights, but it is the SSD: `make fit` counts it as a miss unless
you add `--allow-table`. Keeping that table in RAM instead pushes part of the model onto the SSD on a 32 GB PC (measured
2026-12-21, [BENCHMARKS](BENCHMARKS.md#2026-12-21-0921-the-n-gram-table-in-ram-puts-experts-on-the-ssd)).

Smaller machines are measured by holding memory on this one (a 10 GB card, a 16 GB-RAM PC); those rows say "(held)" and
their speeds are still this RTX 5080's. A card bigger than this one (a 5090) can't be imitated, so its row only lists
what fit here.

## Setting it up on another PC

Every program the repo needs, and what it downloads by itself, is in [DEPENDENCIES.md](../DEPENDENCIES.md). In short: you need an NVIDIA RTX 50-series card with 16 GB, 32 GB of RAM, driver 580 or newer, Python 3.12 or newer,
[uv](https://docs.astral.sh/uv/getting-started/installation/), git, GNU make, and an SSD with 40 GB free. Then:

```
make check
make install              # Basalt v0.10.0 and the model, about 35 GB, every file checked
make daily
```

**The newest Basalt:** `make install-basalt-latest MODEL=none` finds the newest release upstream, pins it (URL and SHA-256) and
installs it beside the others; the same works for llamacpp, rstrata, l0xre and flyx. The presets stay on the version they were
measured with. `make strict VERSION=latest` (or `daily`, `low-ram`, `million`) tries the new one.

Any engine, any pinned version: `make install-<engine> VERSION=...` (the newest pinned when left out; `MODEL=none` for the engine only).
`make install-basalt VERSION=v0.7.3 MODEL=none` adds the version `stable` runs (the model is shared); `make install-strata` then
`make strata-setup`, and `make install-betelgeuse` then `make build-betelgeuse`, add the other two. `make versions` lists every
engine's pinned versions against its newest release upstream, and `make pin-<engine> VERSION=latest` pins a new one (URL and
SHA-256) so it can be installed.
Everything goes into `%LOCALAPPDATA%\locallm` (Linux: `~/.local/share/locallm`); set `LOCALLM_HOME` to put it on another
drive.

**Linux.** The scripts run there, and on Ubuntu 24.04 (under WSL) the Basalt, llama.cpp and Strata downloads installed and
Basalt found the graphics card. Serving the model on Linux hasn't been tested: WSL here is limited to 8 GB of RAM.
Betelgeuse's build is Windows-only so far. Basalt's Linux download needs Ubuntu 24.04 or newer, and its documentation warns that
NVIDIA's 615 driver on Linux makes every answer loop before version 615.71.09.

## What was tried for this guide

On 2026-12-15 every preset was started on this PC and answered questions with and without thinking, a tool call and an
Anthropic-style request. All of them also answered a question about a 121,539-token prompt correctly, except the two 64K ones:
`betelgeuse` got a 44,804-token prompt instead, and `strata-64k` refused the long one, as it should. Image input worked in
`daily`, `million` and `stable`. Claude Code found and fixed a planted bug on `daily` in about 5 seconds. Details:
[journal](journal/2026-12-15.md#a-guide-presets-and-scripts-that-run-on-linux-too-20452200), [logs](benchmarks/2026-12-15-presets/).
