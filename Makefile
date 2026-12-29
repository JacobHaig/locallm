# Run `make` for the targets by category (scripts/make_help.py prints them). Guide: docs/GUIDE.md
#
# On Windows, GNU make comes with Strawberry Perl as `gmake` (or mingw32-make): `gmake daily`.
# `make help` reads this file: `##@ Name -- note` starts a category, `target: ## text` lists a target in it (a rule for
# $(PRESETS) lists scripts/start.py's presets), and `## text` on the line above `NAME ?= value` lists a setting. Keep
# comments off the assignment lines: make would keep the space before the `#` in the value.
#
# Recipes that start a program use single quotes, never double: for a double quote, make on Windows starts Git's sh, and Ctrl+C then no longer
# reaches the server.

ifeq ($(OS),Windows_NT)
PY ?= python
else
PY ?= python3
endif
## extra flags: the engine's for a server (ARGS="--vision off"), the script's own for the other targets
ARGS ?=
## 0.0.0.0 lets other devices connect, with the API key it makes (127.0.0.1: this PC only)
LISTEN ?= 127.0.0.1
## a folder: the project for `claude`, the run for `scrub`
DIR ?= .
## parts of the benchmark queue: ONLY="cpu new"
ONLY ?=
## DRY=1 prints the command instead of running it (servers, queue)
DRY ?=
## an engine version for install-<engine> / pin-<engine>, or for a preset (make daily VERSION=latest): v0.10.0, or latest
VERSION ?= latest
## minutes without a request before a preset's model leaves memory; the next request loads it again (0: never)
IDLE ?= 15
## how long a model may think before it answers: off, free, or a number of tokens (THINK=8192); left out: the preset's own
THINK ?=
## what `fit` may use: GiB of video memory and of RAM (VRAM=10 RAM=12; left out: what is free now), REASONING=off or on, CARD=rtx50, older or amd
VRAM ?=
RAM ?=
REASONING ?=
CARD ?=
## the preset `make install` installs for: daily (long runs the same), or low-ram-ssd / million-ssd (another model, 34.4 GB)
PRESET ?= daily
## the model for install-<engine>: a pin from config/pins.json, or none for the engine only (default: the engine's own)
MODEL ?=
# only a preset named *-ssd may read the model from the SSD while it runs (scripts/start.py)
PRESETS := daily long muse muse-gguf muse-l0xre minicpm bonsai inkling ornith low-ram-ssd million-ssd
DRYRUN = $(if $(DRY),--dry-run)
# only a VERSION given to make itself: the default above is for the install targets, and a preset has its own version
PRESETVERSION = $(if $(filter command,$(origin VERSION)),--version '$(VERSION)')
MODELARG = $(if $(filter none,$(MODEL)),--skip-model,$(if $(MODEL),--model $(MODEL)))

.DEFAULT_GOAL := help
.PHONY: help $(PRESETS) qwen4 strict models dashboard stop check claude fit bench bench-read evals averages queue install versions pin-model build-basalt build-betelgeuse \
	selftest scrub records disk

help:
	@$(PY) scripts/make_help.py '$(MAKE)'

##@ Servers -- one model at a time, at http://127.0.0.1:8090; starting another takes its place; Ctrl+C or `make stop` ends it

$(PRESETS): ##
	@$(PY) scripts/start.py $@ --listen $(LISTEN) --idle $(IDLE) --think '$(THINK)' --engine-args='$(ARGS)' $(PRESETVERSION) $(DRYRUN)

qwen4: daily ## Qwen4 35B, the same as daily

strict: daily ## the old name of daily

##@ Everyday

dashboard: ## every measured model in the browser: say what video memory, RAM, speed and score you accept, see what fits
	@$(PY) scripts/dashboard.py --open

fit: ## the same as a list here: make fit VRAM=10 RAM=12 REASONING=off (left out: what is free on this PC now)
	@$(PY) scripts/fit.py --vram '$(VRAM)' --ram '$(RAM)' --reasoning '$(REASONING)' --card '$(CARD)' $(ARGS)

models: ## every model you can start, the memory each needs, and which fit now
	@$(PY) scripts/start.py --list

stop: ## stop a server this repo started (nothing else)
	@$(PY) scripts/start.py --stop

check: ## free VRAM, RAM and disk, which apps hold them, what is installed
	@$(PY) scripts/doctor.py $(ARGS)

claude: ## Claude Code on the running server: make claude DIR=path
	@$(PY) scripts/claude_local.py --dir '$(DIR)' $(ARGS)

##@ Measure -- against the running server; numbers depend on free RAM, see `make check`

bench: ## read / write / total tok/s on short tasks, 3 runs each
	@$(PY) scripts/bench.py $(ARGS)

bench-read: ## read tok/s and time to first token at 32K and ~135K-token prompts (needs a 256K server)
	@$(PY) scripts/bench.py --workloads= --prefill 32768,131072 $(ARGS)

evals: ## accuracy, reasoning off: 50 problems each of GSM8K, HumanEval, MATH-500, AIME 2025 (ARGS="--limit 0": all)
	@$(PY) scripts/evals.py --limit 50 $(ARGS)

averages: ## overall speed of every committed benchmark: mean write and total tok/s over the six tasks
	@$(PY) scripts/averages.py

queue: ## the benchmarks still to run: starts its own servers, hours, only while nobody uses the PC and `make check` passes
	@$(PY) docs/benchmarks/2026-12-26-all-models/queue.py $(ONLY) $(DRYRUN)

##@ Install and build -- downloads pinned in config/pins.json, into %LOCALAPPDATA%\locallm (~/.local/share/locallm on Linux)

install: ## everything a preset runs (PRESET=daily: Basalt, its CUDA libraries and the STQ 2.5 v3 pack, about 27 GB)
	@$(PY) scripts/install.py --preset $(PRESET)

install-%: ## an engine (basalt, strata, llamacpp, betelgeuse, rstrata, l0xre, qwen4fast, flyx, fermion) and its model; VERSION=, MODEL=none
	@$(PY) scripts/install.py --stack $* --version $(VERSION) $(MODELARG)

install-%-latest: ## an engine's newest upstream release: pins it (URL and SHA-256), then installs it; MODEL=none for the engine only
	@$(PY) scripts/pin.py $* latest
	@$(PY) scripts/install.py --stack $* --version latest $(MODELARG)

versions: ## every engine's pinned versions against its newest upstream release
	@$(PY) scripts/pin.py --list

pin-model: ## pin model files from Hugging Face: ARGS="--hf REPO --files FILE --name NAME"
	@$(PY) scripts/pin.py $(ARGS)

pin-%: ## pin an engine release (URL and SHA-256 into config/pins.json) so install can fetch it: VERSION=latest
	@$(PY) scripts/pin.py $* $(VERSION) $(ARGS)

build-basalt: ## Basalt main from source at the pinned commit, ~3 min (Windows; testing only)
	@$(PY) scripts/build_basalt.py $(ARGS)

build-betelgeuse: ## the Betelgeuse engine, built from source (Windows)
	@$(PY) scripts/build_betelgeuse.py

##@ Upkeep -- for the records in docs/, and the disk

records: ## is the record complete? every day, work item, report and link, and a verdict in docs/MODELS.md for every model
	@$(PY) scripts/records.py

disk: ## what the models and engines take, which command uses each, and what may go
	@$(PY) scripts/records.py disk

selftest: ## check the accuracy graders, the no-SSD verdicts and the SSD guard against committed data (no server)
	@$(PY) scripts/evals.py --selftest
	@$(PY) scripts/matrix.py --selftest
	@$(PY) scripts/ssd_guard.py --selftest
	@$(PY) scripts/memcheck.py --selftest

scrub: ## user paths out of a run's logs before committing: make scrub DIR=docs/benchmarks/<run>
	@$(if $(filter . ./,$(DIR)),$(error make scrub needs DIR=docs/benchmarks/<run>))
	@$(PY) scripts/scrub.py '$(DIR)'
