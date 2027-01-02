# Journal

One file per working day, `YYYY-MM-DD.md`, so the project can always be traced back: what was asked, what was
changed, what was tested, what it measured, what was decided, and what comes next. Times are local (UTC-5).

| Day | Headline |
|---|---|
| [2026-12-12](2026-12-12.md) | Repo built from the research report. Basalt + STQ 3.0 picked and measured at 194–656 tok/s; llama.cpp fallback at 65–133. |
| [2026-12-13](2026-12-13.md) | Full matrix with a one-shot 3D Snake game and reasoning on/off. Three posted claims checked. NVFP4 measured fastest (447 code / 819 edit tok/s) and made the default. Agent read/write/total benchmark added. Evening: what decides speed here (borrowed cache slots, the pin budget); `--prefill 16384` made the default; RAM ballast for controlled sweeps. |
| [2026-12-14](2026-12-14.md) | Basalt engine knobs swept two rotations at a fixed 18 GiB available (keep the defaults); 8K prompt chunks below 19.6 GiB; the 700 MiB VRAM reserve protects against apps taking VRAM; where a decode window's time goes (the GPU's verify pass, ~10% waiting on the CPU). Basalt main built from source (1–10% faster writing). Evening: work moved straight to `main`; the Bible and ROADMAP; README numbers all labelled (read / write / total tok/s, inputs first); the GGUF head-to-head on one shared file: llama.cpp, RustingStrata (agent 127 write tok/s), Betelgeuse built for sm_120; Strata's Balanced-v3 pack downloaded and its stack set up. |
| [2026-12-15](2026-12-15.md) | The GGUF head-to-head finishes overnight (Betelgeuse fastest, far behind Basalt). Basalt v0.8.0 and Strata v0.2.32 released and measured at 256K context: Basalt reads a 135K-token prompt in ~7 s against Strata's 29 s and writes 4–15× faster. Strata also at 64K. Benchmarks stopped at 20:28 at the user's request; what's left is `make queue`. Evening: [GUIDE](../GUIDE.md) with ready-made presets for Basalt, Betelgeuse and Strata (`make daily`), and every PowerShell script replaced by Python behind a Makefile, so the repo runs on Linux too. |
| [2026-12-17](2026-12-17.md) | The Makefile in categories (servers, everyday, measure, install and build, upkeep), listed by `make` from its own comments; new targets `bench-read`, `evals`, `install-stable`, `build-basalt`, `selftest`, `scrub`, and `DRY=1`. |
| [2026-12-21](2026-12-21.md) | Research spike: new engine versions (Basalt v0.10.0, llama.cpp b13569, L0xRE, Strata) and smaller models per memory size. `make install-<engine> VERSION=...`, `make versions`, `make pin-*`, DEPENDENCIES.md; an overall speed (average over the six tasks) and a no-SSD check per server start. Found: Basalt's default reads its n-gram table from the SSD on every token (49-74 KiB a token). |
| [2026-12-22](2026-12-22.md) | The paused queue resumed: `matrix.py` no longer passes a server restart as no SSD reads, and stops a VRAM-held run the engine overflows; the GGUF engines on a 10 GB-card profile with their GPU share set from the file; a live run of `make strict`. In the evening: nothing may read the model from the SSD any more (the user), enforced by the scripts; `daily` moved to the STQ 2.5 v3 pack; old engine versions deleted. |
| [2026-12-23](2026-12-23.md) | `make daily` with many apps open: it stops for memory, and now says so before loading. Basalt v0.11.0 is the default; `make long` (360K off the SSD); a setup for a 10 GB card; report 15. |
| [2026-12-25](2026-12-25.md) | Smaller models, so the PC stays usable: candidates picked, pinned and queued. `make check` runs before every test. |
| [2026-12-26](2026-12-26.md) | MiniCPM5 and Muse with the same number of thinking tokens: at 8,192 MiniCPM5 writes a third faster, at 2,048 Muse finishes more, and a limit helps both. Basalt main is faster than v0.11.0 on Muse. Report 17. The dashboard; Muse and Inkling in smaller files; the CPU each model takes; Basalt main 7.5% faster on Qwen4. |
| [2026-12-27](2026-12-27.md) | `make muse-l0xre`: Muse at 235 write tok/s in 11.2 GiB of the card; Inkling without thinking finishes 12 of 12 programs; Basalt main as accurate as v0.11.0; the SSD guard no longer stops a reload after an idle unload. Muse's small file doesn't get stuck; NVIDIA driver errors come from cutting a server off while it computes. |
| [2026-12-28](2026-12-28.md) | Eight models deleted by the user's choice (154 GB), with where to download each again. The new Windows build runs background programs on the slow cores; servers and benchmarks now ask for the fast ones. |
| [2026-12-29](2026-12-29.md) | The slow cores don't touch llama.cpp's speed; MiniCPM5 and Bonsai read with 5 to 6% of the CPU; Basalt v0.12.0, llama.cpp b13792 and L0xRE v0.3.1 installed. Four candidates prepared. [MODELS](../MODELS.md): one verdict per model, with a check that the record is complete; 150 GB of tested models and unused engines deleted, and the two commands that read the SSD. Neutrino-2: 277 write tok/s in 8.7 GiB of the card, but its programs don't start. |
| [2026-12-31](2026-12-31.md) | Basalt v0.12.0 measured against v0.11.0: Muse writes 17 to 22% faster and reads long prompts 1.5 to 1.6 times as fast, Qwen4 writes 12% faster, the same memory. Nest-LLM is as fast in 0.8 GiB less, not adopted. Qwen4 gets the same 626 of 694 problems right: `muse` and `daily` run on v0.12.0, `long` stays on v0.11.0 (recall missed its mark). The dashboard shows every number, by category. |
| [2027-01-02](2027-01-02.md) | Speech-to-text models looked up for another project: Nemotron Speech Streaming on NeMo-Speech.cpp, TinyASR for the browser. Nothing run. |

## How to write an entry

Append to today's file as work happens; start a new file on a new day. Keep the sections:

```markdown
# YYYY-MM-DD

## Asked          what the user asked for, in a line or two each, with time
## Changed        commits / files, and why
## Tested         each test: config, conditions (free VRAM, free RAM), result, link to raw data
## Learned        facts about the machine, the engines, the claims
## Decided        defaults or directions changed, and the evidence
## Problems       what went wrong and how it was handled
## Next           open questions and the next tests, in priority order
```

Numbers go in with their conditions (free VRAM and RAM before load, what else was running), because on this
desktop the same config can differ by 2× between runs. Raw data lives in [`../benchmarks/`](../benchmarks/); the
running summary is [`../BENCHMARKS.md`](../BENCHMARKS.md); everything considered is in [`../LANDSCAPE.md`](../LANDSCAPE.md).
