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
**Basalt**, the fastest here by far; the other small models run on llama.cpp, `muse-l0xre` on L0xRE. The rest are for tests: with Qwen4 on this PC Strata, RustingStrata and L0xRE read part of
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
| **`muse-gguf`** | Muse in a smaller file, for when other programs hold the card, and for NVIDIA cards older than the RTX 50. It takes 9.8 GiB of the card and writes 75 tok/s; with 13 GiB free it adds its drafter and writes about 200 | **never** | 65,536; 131,072 from 11.1 GiB free without the drafter, from 13.4 with it | ~7 GiB |
| **`muse-l0xre`** | Muse in L0xRE's own file and engine, made for 12 GB cards: 11.7 GiB of the card must be free, and it writes about 260 tok/s where `muse-gguf` has no room for its drafter. RTX 30 cards and newer. `THINK=8192` limits its thinking; with that it finished 12 of 12 test programs. The engine comes as a finished program only. Install both with `gmake install-l0xre MODEL=muse15-l0xre-low-v2` | **never** | 65,536 | ~5 GiB |
| `minicpm` | MiniCPM5 15B: the fastest small one, low on the leaderboards; 8 of the 21 web pages it finished here have an error that keeps them from starting (Muse: none of 84); 13.2 GiB of the card | **never** | 131,072 | ~5 GiB |
| `bonsai` | Ternary Bonsai 2.5 27B; 14.5 GiB of the card. Its reasoning stops at 8,192 tokens, or it would think past any limit | **never** | 131,072 | ~5 GiB |
| `inkling` | Inkling 2 Mini (the Ora 2.6bpw file since 2026-12-26): it thinks unless started with `THINK=off`; 11.5 GiB of the card must be free | **never** | 65,536 | ~5 GiB |
| `ornith` | Ornith 1.5 9B: takes the least of the card (needs 10.0 GiB free). Its reasoning stops at 8,192 tokens too | **never** | 131,072 | ~5 GiB |

**The rule:** nothing reads the model from the SSD while it runs. Loading the model at start reads the
file once; that is all. `strict` is the old name of `daily`.

`daily` picks how much of a prompt it reads at a time (the chunk) from the RAM available at start: 16K tokens from 23 GiB, 8K from 21.5,
4K from 19.5, 2K below (with a smaller RAM reserve). A 135K-token prompt then waits 11.5, 14.5, ~20 or ~32 seconds; writing is equally fast. It runs
~1–2 GiB above Basalt's RAM floor, so a request is now and then refused for RAM: send it again.

Extra engine flags go in `ARGS`, for example `gmake daily ARGS="--spec 32"`: code edits 24% faster, the longest conversation
~50,000 tokens shorter. Basalt's flags are described in
`%LOCALAPPDATA%\locallm\runtime\basalt-v0.12.0\docs`. `gmake daily DRY=1` prints the full command without starting
anything, if you want to see what a preset does or run it yourself.

**The SSD guard.** `serve.py` refuses a setup that would keep part of the model on the SSD, and runs `scripts/ssd_guard.py` beside every
server. When the model has loaded, the guard checks that all of it is in RAM and video memory and that Basalt's RAM
copy covers the expert slots a prompt chunk borrows. Then it stops the server if it reads more than 256 MiB from files or through page
faults (pages of a mapped model file, or the page file, read back in). When only the chunk is too big, `daily` starts again with the
next smaller one (16K, 8K, 4K, 2K). When it stops for good, free RAM or video memory (`gmake check` lists what holds them) and start it
again. Checked live on 2026-12-22: at 20.5 GiB a 16K start was stopped and came back on 8K
([BENCHMARKS 04:30](BENCHMARKS.md#2026-12-22-0430-make-strict-live-the-chunk-picked-from-free-ram-and-the-step-down-both-work)).

## Use it

### In the browser

<http://127.0.0.1:8090> has a chat page. The presets are set up for text; none takes images.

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
need Basalt v0.11.0 or newer: `make install-basalt MODEL=muse15-stq-2.5` installs v0.12.0, the default). `long` runs on v0.11.0: `make install-basalt VERSION=v0.11.0 MODEL=none`.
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
| Image input is refused | no preset is set up for images; for Qwen4 an image needs memory that the model's RAM copy uses | – |
| HTTP 400 on a long prompt | it's longer than the context window | a shorter prompt, or `gmake long` (360K tokens) |
| It doesn't start at all | | `gmake check`, then read the last lines in the server's window |

## Every number, and which model for what you can spare (`make dashboard`, `make fit`)

`gmake dashboard` opens a page with everything measured on this PC, in nine sections: **Overview** (the best of your commands in each category), **Pick a model**,
**Writing speed**, **Long prompts** (reading speed, what free RAM buys, recall), **Memory and CPU**, **Accuracy** (leaderboards, problem sets, whole programs),
**Engine versions** (new against old), **Model files** (the verdict on each, dropped ones too) and **All runs** (searchable). Tables sort by any column.

Under **Pick a model**, say what you accept and the setups that don't fit disappear:

- how much **video memory**, **RAM** and **CPU** it may take (while it writes: about one core for every model that sits on the card);
- how fast it must write, and which leaderboard score it needs;
- reasoning on, off, or either; how many of 12 whole programs it must finish; how long a prompt it must hold;
- the card: RTX 50, an older RTX, or AMD.

The memory is what the setup **takes** at its peak, so 13.5 GiB allowed leaves out one that takes 13.6. The four boxes name the fastest, the highest scored, the
quickest to a whole program and the smallest of what is left, each with the command that starts it. "Free right now" fills in what this PC has free at that moment.
The list at the bottom says what each other setup misses by. The filters are in the page's address, so a view can be bookmarked. The same page without this PC's free memory is
[docs/dashboard.html](dashboard.html).

`gmake fit` is the same list in the terminal:

```
gmake fit                                  # what this PC has free now
gmake fit VRAM=10 RAM=12 REASONING=off     # at most 10 GiB of the card and 12 GiB of RAM, answers without reasoning
gmake fit VRAM=8.5 RAM=16 CARD=older       # an RTX 20, 30 or 40; CARD=amd for an AMD card
```

**What the numbers can and can't say.** Every speed is from this PC (RTX 5080 16 GB, Core Ultra 9 285K, 32 GB of RAM). The memory a setup takes is about the same on another card; the speed isn't. Nothing
was measured on an AMD card, and the install targets fetch only the NVIDIA builds so far. Models too big for 16 GB are missing, so a 24 or 32 GB card could run more than the page shows. None of
the setups reads the SSD while it runs. The scores are Artificial Analysis' for the full-size models, thinking without a limit.

**How long it may think** is a setting of every preset: `gmake muse THINK=off`, `THINK=2048`, `THINK=8192` or `THINK=free`. Muse can't stop thinking completely: `off` is its lowest level. Inkling thinks on at its lowest level too, so `THINK=off` cuts it off at once, for every request; its answers are weaker then.

To add a setup: measure it with `matrix.py`, then name the run in `config/setups.json`. `python scripts/setups.py` lists the results no setup uses yet.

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

**Linux.** The scripts are written to run there too. In December 2026 the Basalt, llama.cpp and Strata downloads installed on Ubuntu 24.04 and
Basalt found the graphics card; nothing newer has been tried, and serving a model on Linux never was. On Windows nothing here needs WSL.
Betelgeuse's build is Windows-only so far. Basalt's Linux download needs Ubuntu 24.04 or newer, and its documentation warns that
NVIDIA's 615 driver on Linux makes every answer loop before version 615.71.09.

## What was tried for this guide

On 2026-12-15 every preset of that day was started on this PC and answered questions with and without thinking, a tool call and an
Anthropic-style request. All of them also answered a question about a 121,539-token prompt correctly, except the two 64K ones. Image input worked in the
Basalt ones (`daily` ran the NVFP4 pack then). Claude Code found and fixed a planted bug on `daily` in about 5 seconds. Details:
[journal](journal/2026-12-15.md#a-guide-presets-and-scripts-that-run-on-linux-too-20452200), [logs](benchmarks/2026-12-15-presets/).
