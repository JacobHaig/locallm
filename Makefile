# Run `make` for the list of targets. Guide: docs/GUIDE.md
#
# On Windows, GNU make comes with Strawberry Perl as `gmake` (or mingw32-make): `gmake daily`.
# Variables you can set on the command line:
#   ARGS="..."       extra engine flags, e.g. make daily ARGS="--vision off"
#   LISTEN=0.0.0.0   let other devices connect, with the API key it makes (default 127.0.0.1: this PC only)
#   DIR=path         project folder for `make claude` (default: here)
#   ONLY="..."       parts of the benchmark queue for `make queue`
#
# Recipes that start a program use single quotes, never double: for a double quote, make on Windows starts Git's sh, and Ctrl+C then no longer
# reaches the server.

ifeq ($(OS),Windows_NT)
PY    ?= python
else
PY    ?= python3
endif
ARGS   ?=
LISTEN ?= 127.0.0.1
DIR    ?= .
ONLY   ?=
PRESETS := daily low-ram million stable betelgeuse betelgeuse-long strata strata-64k

.DEFAULT_GOAL := help
.PHONY: help stop check claude bench queue install install-betelgeuse install-strata build-betelgeuse strata-setup $(PRESETS)

help:
	@echo "Servers, one at a time, at http://127.0.0.1:8090 (stop with Ctrl+C or make stop):"
	@$(PY) scripts/start.py --list
	@echo "Tools:"
	@echo "stop             stop a server this repo started"
	@echo "check            free VRAM, RAM and disk, which apps hold them, what is installed"
	@echo "claude           Claude Code on the running local server: make claude DIR=path"
	@echo "bench            measure the running server"
	@echo "queue            the benchmarks still to run (hours, needs the PC to itself)"
	@echo "Setting up another PC:"
	@echo "install          Basalt v0.8.0, its CUDA libraries and the NVFP4 pack (about 35 GB)"
	@echo "install-strata   Strata and its Balanced pack (34 GB), then strata-setup once"
	@echo "install-betelgeuse, then build-betelgeuse   its GGUF files (30 GB) and the engine, built from source"

$(PRESETS):
	@$(PY) scripts/start.py $@ --listen $(LISTEN) --engine-args='$(ARGS)'

stop:
	@$(PY) scripts/start.py --stop

check:
	@$(PY) scripts/doctor.py

claude:
	@$(PY) scripts/claude_local.py --dir '$(DIR)'

bench:
	@$(PY) scripts/bench.py

queue:
	@$(PY) docs/benchmarks/2026-12-15-strata-basalt/queue_rest.py $(ONLY)

install:
	@$(PY) scripts/install.py --runtime-pin basalt-v0.8.0

install-betelgeuse:
	@$(PY) scripts/install.py --stack betelgeuse

build-betelgeuse:
	@$(PY) scripts/build_betelgeuse.py

install-strata:
	@$(PY) scripts/install.py --stack strata

strata-setup:
	@$(PY) scripts/strata_setup.py --mode long
	@$(PY) scripts/strata_setup.py --mode fast
