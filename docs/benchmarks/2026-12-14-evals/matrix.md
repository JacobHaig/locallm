Overall speed: the mean over the six tasks (prose, code, JSON, edit, game, agent) of each task's median write tok/s and total tok/s (output tokens / the whole request, reading included). Configs that ran fewer tasks are left out. "lookup table" fails even at 0 KiB: the engine reads its n-gram table from the SSD as started, and llama.cpp's reads of its mapped table never reach its counters (BIBLE B-341).

| Config | Reasoning | average write tok/s | average total tok/s | tasks | no SSD (reads per token in tests: files + page faults) |
|---|---|---:|---:|---:|---|

| Config | Reasoning | prose | code | struct | edit | game tok/s | game tokens (think) | game time | parses | GPU % / W (game) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|

Agent task (read a codebase, write a feature): read = prompt tokens / time to first token, write = output tok/s while streaming, total = output tokens / wall time, answer = visible (non-reasoning) tokens / wall time.

| Config | Reasoning | prompt tokens | read tok/s | write tok/s | total tok/s | answer tok/s | TTFT | wall time | tokens (think) | parses |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|

| Config | Prompt tokens | Prompt read tok/s (client) | server | TTFT |
|---|---:|---:|---:|---:|

Accuracy (scripts/evals.py): GSM8K graded on the final number, HumanEval by running its tests on the function written, MATH-500 and AIME 2025 on the last \boxed{} answer. Public sets, likely in the training data: compare modes, not models. Write = median output tok/s per answer; overall = all output tokens / wall time.

| Config | Reasoning | Set | right | accuracy | write tok/s | overall tok/s | tokens / answer (think) | hit max_tokens | failed |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| nvfp4:long@guard-stop | off | gsm8k | 314/1319 | 23.8% | 521 | 160 | 81 (0) | 1 | 992 |
| nvfp4:long@guard-stop | off | humaneval | 0/164 | 0.0% | - | 0 | - (-) | 0 | 164 |
| nvfp4:long@soak-def | off | gsm8k | 677/700 | 96.7% | 531 | 301 | 77 (0) | 0 | 0 |
| nvfp4:long | off | gsm8k | 1268/1319 | 96.1% | 540 | 306 | 78 (0) | 1 | 0 |
| nvfp4:long | off | humaneval | 152/164 | 92.7% | 629 | 350 | 161 (0) | 0 | 0 |
| nvfp4:long | off | math500 | 467/500 | 93.4% | 484 | 408 | 302 (0) | 4 | 0 |
| nvfp4:long | off | aime25 | 12/30 | 40.0% | 456 | 416 | 1355 (0) | 0 | 0 |
| nvfp4:long | on | gsm8k | 248/250 | 99.2% | 516 | 358 | 158 (56) | 0 | 0 |
| nvfp4:long | on | humaneval | 159/164 | 97.0% | 492 | 324 | 319 (75) | 0 | 0 |
| nvfp4:long | on | math500 | 495/500 | 99.0% | 509 | 407 | 415 (164) | 0 | 0 |
| nvfp4:long | on | aime25 | 29/30 | 96.7% | 434 | 397 | 4219 (3571) | 0 | 0 |
| nvfp4:fast | off | gsm8k | 1273/1319 | 96.5% | 543 | 306 | 78 (0) | 0 | 0 |
| nvfp4:fast | off | humaneval | 153/164 | 93.3% | 625 | 348 | 159 (0) | 0 | 0 |
| nvfp4:fast | off | math500 | 464/500 | 92.8% | 489 | 411 | 301 (0) | 8 | 0 |
| nvfp4:fast | off | aime25 | 14/30 | 46.7% | 451 | 432 | 1238 (0) | 0 | 0 |
| nvfp4:fast | on | gsm8k | 243/250 | 97.2% | 516 | 359 | 150 (55) | 0 | 0 |
| nvfp4:fast | on | humaneval | 155/164 | 94.5% | 495 | 347 | 303 (72) | 0 | 0 |
| nvfp4:fast | on | math500 | 495/500 | 99.0% | 506 | 410 | 418 (166) | 0 | 0 |
| nvfp4:fast | on | aime25 | 27/30 | 90.0% | 427 | 392 | 4970 (4292) | 0 | 0 |
| nvfp4:mtp | off | gsm8k | 1269/1319 | 96.2% | 430 | 274 | 78 (0) | 1 | 0 |
| nvfp4:mtp | off | humaneval | 153/164 | 93.3% | 562 | 331 | 160 (0) | 0 | 0 |
| nvfp4:mtp | off | math500 | 469/500 | 93.8% | 457 | 415 | 304 (0) | 9 | 0 |
| nvfp4:mtp | off | aime25 | 14/30 | 46.7% | 458 | 451 | 1186 (0) | 3 | 0 |
| nvfp4:mtp | on | gsm8k | 243/250 | 97.2% | 435 | 329 | 150 (54) | 0 | 0 |
| nvfp4:mtp | on | humaneval | 157/164 | 95.7% | 450 | 331 | 282 (55) | 0 | 0 |
| nvfp4:mtp | on | math500 | 495/500 | 99.0% | 443 | 374 | 416 (162) | 0 | 0 |
| nvfp4:mtp | on | aime25 | 28/30 | 93.3% | 416 | 383 | 5484 (4660) | 0 | 0 |
| nvfp4:long@r2 | on | gsm8k | 242/250 | 96.8% | 522 | 367 | 150 (50) | 0 | 0 |
| nvfp4:long@r2 | on | humaneval | 158/164 | 96.3% | 488 | 344 | 282 (73) | 0 | 0 |
| nvfp4:fast@r2 | on | gsm8k | 245/250 | 98.0% | 523 | 361 | 156 (53) | 0 | 0 |
| nvfp4:fast@r2 | on | humaneval | 160/164 | 97.6% | 494 | 353 | 292 (70) | 0 | 0 |
