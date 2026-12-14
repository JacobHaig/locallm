<!-- PR #1 description, saved from GitHub -->

Toolkit for running Qwen4-35B-A3B as fast as possible on this machine (RTX 5080 16 GB driving the desktop, Core Ultra 9 285K, 32 GB RAM, Windows 11), plus the measurements that decide which stack is the default.

## What's here

- `scripts/install.ps1`: installs Basalt, llama.cpp or qwen4_fast and a model, every download pinned by version and SHA-256 (`config/pins.json`).
- `scripts/serve.ps1`: starts an OpenAI-compatible server on `127.0.0.1:8090` (`-Stack`, `-Model`, `-Mode fast|long|mtp`).
- `scripts/bench.py`: client and server tok/s, prompt-read speed, a one-shot 3D Snake game workload, and GPU telemetry sampled every 250 ms per workload.
- `scripts/matrix.py`: runs every stack × mode × reasoning setting unattended and writes `matrix.json` / `matrix.md`.
- `docs/`: stack notes, tuning, and benchmark reports under `docs/benchmarks/`.

## Status

- [x] Basalt + STQ 3.0 bpw: fast / mtp / long, reasoning off and on (2026-12-13 matrix)
- [ ] Basalt + stock NVFP4 pack (a community RTX 5080 run reports ~684 tok/s average on Linux)
- [ ] qwen4_fast v0.4.1 + IQ3_XXS
- [ ] GPU utilization review and tuning
- [ ] Pick the default and update the README

Benchmark reports are posted as comments on this PR as each stack finishes.

🤖 Generated with [Claude Code](https://claude.com/claude-code)
