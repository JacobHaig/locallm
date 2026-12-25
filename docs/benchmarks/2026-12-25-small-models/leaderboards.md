# What the leaderboards say about these models

A research agent read these pages on 2026-12-25 between 00:25 and 00:33. "Mirror" is benchleader.com's copy of a board. The scores are other people's, for hosted or
full-size models, mostly at high reasoning effort. The packs tested here are smaller copies. Nothing in this file was measured on this PC.

All pages were read on 2026-12-25. "On" means reasoning on, "n/s" means the board doesn't state it, and "mirror" means I read benchleader.com's copy, not the original board.

**Corrections to what this repo had**
- Meta's blog post, AA's article and Vals all date Muse Glimmer 1.5 to 2026-12-18, not 12-10.
- MiniCPM5's 11 is also AA's own number, from its 2 December article. AA's current page shows the index as N/A.
- Inkling 2 Mini scored 20 at launch (20 November) and scores 19 now.

## Independent results

| Model | Leaderboard (board date) | Score | Rank | Reasoning | URL |
|---|---|---|---|---|---|
| **Muse Glimmer 1.5** | AA model page | Index 31; Terminal-Bench 4.1 34.8%; FrontierCode-AA 2.0 26.2%; 74.5k output tokens/task | not read | on (xhigh) | https://artificialanalysis.ai/models/muse-glimmer-1-5 |
| | AA Coding Agent Index v2.1, in Meta's Muse Code | 36 (FrontierCode 25, Terminal-Bench 28, SWE-Atlas-QnA 54) | 68 of 79 on a mirror (24 Dec) | on (xhigh) | https://artificialanalysis.ai/agents/coding-agents/comparisons/codex-vs-muse-code ; rank: https://benchlm.ai/benchmarks/aacodingagents |
| | LiveBench 2.0 (16 Dec) | coding 55.6; long_agentic 37.0; design 66.3 | coding 28 of 37 (my count) | on (xhigh, per mirror) | https://livebench.ai/data/20261216/table.csv |
| | Vals AI | Terminal-Bench 4.1 37.37% ±4.64; Code Migration v1.1 53.50% ±3.17; Vibe Code Bench v1.1.1 61.09% ±4.46; IOI 44.61% ±10.04 | #30/50; #17/36; #52/64; #38/52 | on (xhigh) | https://www.vals.ai/models/meta_muse-glimmer-1.5-30b |
| | Design Arena Code; GameBench 2 (mirror) | 1361; 51.4 | #38; #148 | n/s; on (xhigh) | https://www.benchleader.com/models/muse-glimmer-1-5 |
| **Qwen4-35B-A3B** | AA model page | Index 24; Terminal-Bench 4.1 21.7% (AA's 18 Dec article says 21.2%); FrontierCode-AA 2.0 16.1%; 278k output tokens/task | not read | on (xhigh) | https://artificialanalysis.ai/models/qwen4-35b-a3b |
| | AA comparison page | Index 14; Terminal-Bench 4.1 0.5%; FrontierCode-AA 2.0 7.4%; 101k output tokens/task (from the model page) | not read | **off** | https://artificialanalysis.ai/models/comparisons/muse-glimmer-1-5-vs-qwen4-35b-a3b-non-reasoning |
| | same page, low / high effort | Terminal-Bench 4.1 11.6% / 11.1%; FrontierCode-AA 2.0 16.9% / 15.9% | not read | on (low / high) | same |
| | LiveBench 2.0 (16 Dec) | coding 53.1; long_agentic 24.7; design 73.2 | coding 30 of 37 (my count) | on (max, per mirror) | https://livebench.ai/data/20261216/table.csv |
| | Arena WebDev (23 Dec) | 1,564 ±19 | #69 of 178 | n/s | https://arena.ai/leaderboard/code/webdev/models/qwen4-35b-a3b-i3mi |
| | Arena Agent, Coding Index (23 Dec) | 1,101 ±28 | #52 of 82 | n/s | https://arena.ai/leaderboard/agent/code/models/qwen4-35b-a3b-i3mi |
| | SWE-rebench (15 Dec) | 29.7% ±2.40%; Pass@3 49.0% | 10, last of the 10 scored | on (xhigh) | https://swe-rebench.com/ |
| | Design Arena Code; GameBench 2 (mirror) | 1302; 55.1 | #80; #130 | n/s; on (xhigh) | https://www.benchleader.com/models/qwen4-35b-a3b |
| **Inkling 2 Mini** | AA model page | Index 19; Terminal-Bench 4.1 5.6%; FrontierCode-AA 2.0 15.1%; 221k output tokens/task | not read | n/s | https://artificialanalysis.ai/models/inkling-2-mini |
| | LiveBench 2.0 (16 Dec) | coding 46.4; long_agentic 18.9; design 73.8 | coding 34 of 37 (my count) | on (xhigh, per mirror) | https://livebench.ai/data/20261216/table.csv |
| | Vals AI | Terminal-Bench 4.1 6.57% ±2.30; Code Migration v1.1 23.16% ±3.87; Vibe Code Bench v1.1.1 58.00% ±4.48; IOI 11.61% ±4.96 | #43/50; #31/36; #54/64; #50/52 | on (effort 0.99) | https://www.vals.ai/models/thinkingmachines_inkling-2-mini |
| | Arena WebDev (23 Dec) | 1,559 ±11 | #70 of 178 | n/s | https://arena.ai/leaderboard/code/webdev/models/inkling-2-mini-ez3a |
| | Arena Agent, Coding Index (23 Dec) | 1,055 ±24 | #64 of 82 | n/s | https://arena.ai/leaderboard/agent/code/models/inkling-2-mini-ez3a |
| | Arena Text (24 Dec) | 1,368 ±7; coding 1,451 | #218 of 436; #175 of 430 | n/s | https://arena.ai/leaderboard/chat/text/models/inkling-2-mini-ez3a |
| | Design Arena Code; GameBench 2 (mirror) | 1332; 40.8 | #57; #209 | n/s; on (high) | https://www.benchleader.com/models/inkling-2-mini |
| **Qwen3.8-27B** (Bonsai's base) | AA model page | Index N/A; Terminal-Bench 4.1 5.6%; FrontierCode-AA 2.0 14.9%; SciCode 46.6%; Terminal-Bench 2.1 79.8% | not read | on (xhigh) | https://artificialanalysis.ai/models/qwen3-8-27b |
| | AA (mirror) | Progress Index 298.3 on / 256 off; Terminal-Bench 4.1 0.0% off; FrontierCode-AA 2.0 3.7% off | #211 / #343; #263; #184 | on (xhigh) / off | https://www.benchleader.com/models/qwen3-8-27b |
| | LiveBench 2.0 (6 Nov, easier tasks) | coding 69.3; Qwen4 scored 77.8 and Inkling 59.0 on that release | not counted | n/s | https://livebench.ai/data/20261106/table.csv |
| | Vals AI | SWE-bench 86.00% ±1.55; LiveCodeBench 84.00% ±1.03; Terminal-Bench 2.1 58.43% ±5.25 | #15/88; #43/143; #42/75 | on (xhigh) | https://www.vals.ai/models/alibaba_qwen3.8-27b |
| | Arena WebDev (23 Dec) | 1,591 ±6 | #58 of 178 | n/s | https://arena.ai/leaderboard/code/webdev/models/qwen3.8-27b-ebux |
| | Arena Agent, Coding Index (23 Dec) | 1,054 | #65 of 82 | n/s | listed on Inkling's Coding Index page |
| | Arena Text (24 Dec) | 1,435 ±4; coding 1,499 | #121 of 436; #98 of 430 | n/s | https://arena.ai/leaderboard/chat/text/models/qwen3.8-27b-at81 |
| **MiniCPM5-15B-A2.5B** | AA model page | Index N/A now (11 on 2 Dec); Terminal-Bench 4.1 0.0%; FrontierCode-AA 2.0 2.8% | not read | n/s | https://artificialanalysis.ai/models/minicpm5-15b-a2-5b |
| **Nanbeige4.3-3B** | AA model page | Index N/A; Terminal-Bench 4.1 9.6%; FrontierCode-AA 2.0 3.9%; Progress Index 280.9 (mirror) | not read | n/s | https://artificialanalysis.ai/models/nanbeige4-3-3b |
| **Ternary Bonsai 2.5 27B** | llm-bench.io, a community site (26 Nov) | code generation 77.0: 4 runs, LLM-judged, weak evidence | none | n/s | https://llm-bench.io/models/ternary-bonsai-2-5-27b-gguf-ptq1-0 |
| **Ornith 1.5 9B** | none found | | | | |

**One community test on local hardware:** akitaonrails ran quantized models on an RTX 5090. On its 18-task benchmark-v3, Muse scored 100.0, Qwen4 99.9 and Inkling 94.3. The top scores are at the ceiling, so it hardly separates the first two. No test date is given. https://github.com/akitaonrails/llm-opensource-benchmark/blob/main/docs/results.md

## Makers' own claims (not independent)
- **Meta, DeepSWE v1.1:** Muse 74.1, Qwen4 63.0, Qwen3.8-27B 49.1, Inkling 48.2. Its page doesn't say who ran these. https://research.meta.ai/blog/muse-glimmer-1-5
- **PrismML, Bonsai 2.5 against its base:**
  - SWE-bench Verified: 75.6 vs 80.6
  - Terminal-Bench 2.1: 60.1 vs 70.8
  - DeepSWE v1.1: 27 vs 30.1 (Meta gives the same base model 49.1)
  - LiveCodeBench v6: 83.0 vs 87.6
  - https://prismml.com/news/bonsai-2-5-27b
- **Ornith 1.5 9B:** SWE-bench Verified 70.6, SWE-bench Pro 47.5, Terminal-Bench 2.1 46.2. https://huggingface.co/ornith-ai/Ornith-1.5-9B
- **MiniCPM5:** SWE-Bench Verified 68.4, Terminal-Bench v2.1 50.2, LiveCodeBench v6 82.1. https://huggingface.co/openbmb/MiniCPM5-15B-A2.5B
- **Nanbeige4.3-3B:** SWE-bench Pro 67.85, Terminal-Bench 2.1 68.57, Terminal-Bench 4.1 12.15 (AA measured 9.6%). https://huggingface.co/Nanbeige/Nanbeige4.3-3B

## Not found
- **Muse 1.5:** no Arena entry. The "Muse Glimmer" there (WebDev 1,352, #147) has no version label. Arena's changelog doesn't mention Muse Glimmer in November or December, so it is probably the August model. It also has no SWE-rebench result.
- **Qwen4:** no Vals page, no Arena Text page, and no AA Coding Agent Index entry.
- **Inkling, Qwen3.8-27B:** no AA Coding Agent Index entry and no current SWE-rebench score.
- **Bonsai 2.5, Ornith:** nothing on AA, Arena, LiveBench or Vals.
- **MiniCPM5, Nanbeige4.3-3B:** AA only.
- **AA for all models:** no separate Coding or Agentic index on the pages I read, and no LiveCodeBench. SciCode appears only for Qwen3.8-27B.
- **Official Terminal-Bench (tbench.ai):** the table came back empty. Snorkel's Terminal-Bench board lists none of these models.
- **Official SWE-bench:** I couldn't read the full table, so absence there is unconfirmed.
- **Other boards:**
  - Aider polyglot was last updated 2025-11-20 and has none of them.
  - DeepSWE's official board dates from 22 September and shows none in its 21 visible rows of 28.
  - Scale's SWE-Bench Pro lists none.

## Is Muse clearly better for coding?
On agentic, terminal-style coding, yes: Muse leads Qwen4 and Inkling on AA's Terminal-Bench 4.1 and FrontierCode and on LiveBench's long_agentic score, and it beats Inkling by a wide margin on Vals' Terminal-Bench and Code Migration. On other coding it is not clear: LiveBench coding is close (55.6 / 53.1 / 46.4), Vals' Vibe Code Bench is within error bars against Inkling, Qwen4 leads GameBench 2, and Arena hasn't ranked Muse 1.5. These are mostly high-effort reasoning scores from hosted or full-size models, so they don't show how a quantized copy will do on this PC; with reasoning off, Qwen4 falls to 0.5% on Terminal-Bench 4.1.
