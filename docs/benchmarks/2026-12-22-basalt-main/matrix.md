Overall speed: the mean over the six tasks (prose, code, JSON, edit, game, agent) of each task's median write tok/s and total tok/s (output tokens / the whole request, reading included). Configs that ran fewer tasks are left out. "lookup table" fails even at 0 KiB: the engine reads its n-gram table from the SSD as started, and llama.cpp's reads of its mapped table never reach its counters (BIBLE B-341).

| Config | Reasoning | average write tok/s | average total tok/s | tasks | no SSD (reads per token in tests: files + page faults) |
|---|---|---:|---:|---:|---|
| stq25:long@431e079-strict-1 | off | 679 | 606 | 6/6 | yes (0 KiB/token) |
| stq25:long@431e079-strict-1 | on | 509 | 460 | 6/6 | yes (0 KiB/token) |
| stq25:long@v0.10.0-strict-1 | off | 663 | 589 | 6/6 | yes (0 KiB/token) |
| stq25:long@v0.10.0-strict-1 | on | 484 | 449 | 6/6 | yes (0 KiB/token) |
| stq25:long@431e079-strict-2 | off | 677 | 602 | 6/6 | yes (0 KiB/token) |
| stq25:long@431e079-strict-2 | on | 515 | 476 | 6/6 | yes (0 KiB/token) |
| stq25:long@v0.10.0-strict-2 | off | 666 | 592 | 6/6 | yes (0 KiB/token) |
| stq25:long@v0.10.0-strict-2 | on | 481 | 448 | 6/6 | yes (0 KiB/token) |

| Config | Reasoning | prose | code | struct | edit | game tok/s | game tokens (think) | game time | parses | GPU % / W (game) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| stq25:long@431e079-strict-1 | off | 306 | 649 | 702 | 986 | 664 | 2157 (0) | 3s | 3/3 | 92 / 252 |
| stq25:long@431e079-strict-1 | on | 299 | 427 | 593 | 777 | 435 | 12074 (9610) | 28s | 3/3 | 96 / 269 |
| stq25:long@v0.10.0-strict-1 | off | 298 | 631 | 686 | 984 | 648 | 2157 (0) | 3s | 3/3 | 95 / 255 |
| stq25:long@v0.10.0-strict-1 | on | 298 | 423 | 580 | 658 | 439 | 8401 (6550) | 19s | 3/3 | 96 / 267 |
| stq25:long@431e079-strict-2 | off | 306 | 648 | 699 | 983 | 663 | 2157 (0) | 3s | 3/3 | 94 / 256 |
| stq25:long@431e079-strict-2 | on | 293 | 406 | 620 | 766 | 473 | 6436 (5058) | 14s | 3/3 | 96 / 267 |
| stq25:long@v0.10.0-strict-2 | off | 299 | 630 | 687 | 983 | 649 | 2157 (0) | 3s | 3/3 | 94 / 256 |
| stq25:long@v0.10.0-strict-2 | on | 296 | 400 | 572 | 657 | 436 | 23356 (21000) | 54s | 3/3 | 96 / 268 |

Agent task (read a codebase, write a feature): read = prompt tokens / time to first token, write = output tok/s while streaming, total = output tokens / wall time, answer = visible (non-reasoning) tokens / wall time.

| Config | Reasoning | prompt tokens | read tok/s | write tok/s | total tok/s | answer tok/s | TTFT | wall time | tokens (think) | parses |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| stq25:long@431e079-strict-1 | off | 23,401 | 5,800 | 768 | 416 | 416 | 4.0s | 9s | 3734 (0) | 2/3 |
| stq25:long@431e079-strict-1 | on | 23,398 | 5,627 | 520 | 438 | 135 | 4.2s | 27s | 12485 (8782) | 3/3 |
| stq25:long@v0.10.0-strict-1 | off | 23,399 | 5,769 | 732 | 373 | 373 | 4.1s | 8s | 3228 (0) | 3/3 |
| stq25:long@v0.10.0-strict-1 | on | 23,400 | 5,697 | 503 | 395 | 180 | 4.1s | 20s | 7740 (4472) | 3/3 |
| stq25:long@431e079-strict-2 | off | 23,402 | 5,719 | 761 | 404 | 404 | 4.1s | 9s | 3529 (0) | 3/3 |
| stq25:long@431e079-strict-2 | on | 23,399 | 5,698 | 529 | 410 | 228 | 4.1s | 18s | 7401 (3284) | 3/3 |
| stq25:long@v0.10.0-strict-2 | off | 23,399 | 5,888 | 749 | 392 | 392 | 4.0s | 8s | 3232 (0) | 3/3 |
| stq25:long@v0.10.0-strict-2 | on | 23,399 | 5,752 | 526 | 396 | 195 | 4.1s | 18s | 7083 (3600) | 3/3 |

| Config | Prompt tokens | Prompt read tok/s (client) | server | TTFT |
|---|---:|---:|---:|---:|
| stq25:long@431e079-strict-1 | 32,971 | 6,240 | 6,278 | 5.3s |
| stq25:long@431e079-strict-1 | 135,186 | 6,657 | 6,675 | 20.3s |
| stq25:long@v0.10.0-strict-1 | 32,972 | 6,201 | 6,247 | 5.3s |
| stq25:long@v0.10.0-strict-1 | 135,185 | 6,629 | 6,658 | 20.4s |
| stq25:long@431e079-strict-2 | 32,970 | 6,193 | 6,238 | 5.3s |
| stq25:long@431e079-strict-2 | 135,185 | 6,685 | 6,710 | 20.2s |
| stq25:long@v0.10.0-strict-2 | 32,973 | 6,256 | 6,303 | 5.3s |
| stq25:long@v0.10.0-strict-2 | 135,185 | 6,630 | 6,653 | 20.4s |

Accuracy (scripts/evals.py): GSM8K graded on the final number, HumanEval by running its tests on the function written, MATH-500 and AIME 2025 on the last \boxed{} answer. Public sets, likely in the training data: compare modes, not models. Write = median output tok/s per answer; overall = all output tokens / wall time.

| Config | Reasoning | Set | right | accuracy | write tok/s | overall tok/s | tokens / answer (think) | hit max_tokens | failed |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| stq25:long@431e079-strict-1 | off | math500 | 45/50 | 90.0% | 683 | 411 | 301 (0) | 0 | 0 |
| stq25:long@431e079-strict-1 | off | humaneval | 48/50 | 96.0% | 950 | 225 | 147 (0) | 0 | 0 |
| stq25:long@431e079-strict-1 | on | math500 | 49/50 | 98.0% | 699 | 495 | 422 (156) | 0 | 0 |
| stq25:long@431e079-strict-1 | on | humaneval | 49/50 | 98.0% | 810 | 306 | 176 (6) | 0 | 0 |
| stq25:long@v0.10.0-strict-1 | off | math500 | 45/50 | 90.0% | 664 | 406 | 301 (0) | 0 | 0 |
| stq25:long@v0.10.0-strict-1 | off | humaneval | 48/50 | 96.0% | 935 | 227 | 147 (0) | 0 | 0 |
| stq25:long@v0.10.0-strict-1 | on | math500 | 47/50 | 94.0% | 735 | 447 | 370 (138) | 0 | 0 |
| stq25:long@v0.10.0-strict-1 | on | humaneval | 49/50 | 98.0% | 835 | 318 | 194 (6) | 0 | 0 |
