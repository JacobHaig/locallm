Overall speed: the mean over the six tasks (prose, code, JSON, edit, game, agent) of each task's median write tok/s and total tok/s (output tokens / the whole request, reading included). Configs that ran fewer tasks are left out. "lookup table" fails even at 0 KiB: the engine reads its n-gram table from the SSD as started, and llama.cpp's reads of its mapped table never reach its counters (BIBLE B-341).

| Config | Reasoning | average write tok/s | average total tok/s | tasks | no SSD (reads per token in tests: files + page faults) |
|---|---|---:|---:|---:|---|
| stq25:long@v0.11.0-daily-1 | off | 680 | 600 | 6/6 | yes (0 KiB/token) |
| stq25:long@v0.11.0-daily-1 | on | 490 | 461 | 6/6 | yes (0 KiB/token) |
| stq25:long@v0.10.0-daily-1 | off | 663 | 592 | 6/6 | yes (0 KiB/token) |
| stq25:long@v0.10.0-daily-1 | on | 508 | 438 | 6/6 | yes (0 KiB/token) |
| stq25:long@v0.11.0-daily-2 | off | 676 | 601 | 6/6 | yes (0 KiB/token) |
| stq25:long@v0.11.0-daily-2 | on | 509 | 460 | 6/6 | yes (0 KiB/token) |
| stq25:long@v0.10.0-daily-2 | off | 665 | 588 | 6/6 | yes (0 KiB/token) |
| stq25:long@v0.10.0-daily-2 | on | 501 | 474 | 6/6 | yes (0 KiB/token) |
| stq25:long@v0.11.0-daily-3 | off | 681 | 603 | 6/6 | yes (0 KiB/token) |
| stq25:long@v0.11.0-daily-3 | on | 498 | 468 | 6/6 | yes (0 KiB/token) |
| stq25:long@v0.10.0-daily-3 | off | 665 | 593 | 6/6 | yes (0 KiB/token) |
| stq25:long@v0.10.0-daily-3 | on | 502 | 473 | 6/6 | yes (0 KiB/token) |

| Config | Reasoning | prose | code | struct | edit | game tok/s | game tokens (think) | game time | parses | GPU % / W (game) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| stq25:long@v0.11.0-daily-1 | off | 307 | 651 | 701 | 990 | 666 | 2157 (0) | 3s | 3/3 | 90 / 248 |
| stq25:long@v0.11.0-daily-1 | on | 303 | 420 | 565 | 727 | 417 | 22800 (21000) | 56s | 3/3 | 96 / 266 |
| stq25:long@v0.10.0-daily-1 | off | 297 | 631 | 685 | 981 | 647 | 2157 (0) | 3s | 3/3 | 92 / 252 |
| stq25:long@v0.10.0-daily-1 | on | 291 | 407 | 553 | 848 | 433 | 22314 (19987) | 52s | 3/3 | 97 / 267 |
| stq25:long@v0.11.0-daily-2 | off | 307 | 649 | 700 | 986 | 665 | 2157 (0) | 3s | 3/3 | 94 / 252 |
| stq25:long@v0.11.0-daily-2 | on | 293 | 426 | 615 | 701 | 495 | 6378 (5033) | 13s | 3/3 | 96 / 265 |
| stq25:long@v0.10.0-daily-2 | off | 297 | 630 | 684 | 982 | 648 | 2157 (0) | 3s | 3/3 | 92 / 253 |
| stq25:long@v0.10.0-daily-2 | on | 295 | 384 | 566 | 780 | 475 | 5182 (3667) | 11s | 3/3 | 95 / 263 |
| stq25:long@v0.11.0-daily-3 | off | 308 | 651 | 700 | 989 | 666 | 2157 (0) | 3s | 3/3 | 92 / 257 |
| stq25:long@v0.11.0-daily-3 | on | 308 | 400 | 558 | 760 | 456 | 6145 (4584) | 13s | 3/3 | 95 / 263 |
| stq25:long@v0.10.0-daily-3 | off | 298 | 630 | 684 | 984 | 647 | 2157 (0) | 3s | 3/3 | 92 / 253 |
| stq25:long@v0.10.0-daily-3 | on | 308 | 417 | 611 | 709 | 454 | 7498 (5211) | 17s | 3/3 | 96 / 266 |

Agent task (read a codebase, write a feature): read = prompt tokens / time to first token, write = output tok/s while streaming, total = output tokens / wall time, answer = visible (non-reasoning) tokens / wall time.

| Config | Reasoning | prompt tokens | read tok/s | write tok/s | total tok/s | answer tok/s | TTFT | wall time | tokens (think) | parses |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| stq25:long@v0.11.0-daily-1 | off | 23,400 | 5,618 | 763 | 373 | 373 | 4.2s | 8s | 3086 (0) | 3/3 |
| stq25:long@v0.11.0-daily-1 | on | 23,400 | 5,684 | 506 | 431 | 158 | 4.1s | 26s | 11390 (7541) | 3/3 |
| stq25:long@v0.10.0-daily-1 | off | 23,399 | 5,632 | 734 | 394 | 394 | 4.2s | 9s | 3464 (0) | 3/3 |
| stq25:long@v0.10.0-daily-1 | on | 23,400 | 5,423 | 516 | 421 | 176 | 4.3s | 25s | 10314 (5999) | 3/3 |
| stq25:long@v0.11.0-daily-2 | off | 23,400 | 5,719 | 748 | 407 | 407 | 4.1s | 9s | 3607 (0) | 3/3 |
| stq25:long@v0.11.0-daily-2 | on | 23,398 | 5,652 | 522 | 434 | 180 | 4.1s | 24s | 10632 (5768) | 3/3 |
| stq25:long@v0.10.0-daily-2 | off | 23,400 | 5,528 | 749 | 383 | 383 | 4.2s | 9s | 3304 (0) | 3/3 |
| stq25:long@v0.10.0-daily-2 | on | 23,399 | 5,632 | 506 | 415 | 172 | 4.2s | 23s | 9595 (5610) | 3/3 |
| stq25:long@v0.11.0-daily-3 | off | 23,401 | 5,675 | 770 | 404 | 404 | 4.1s | 9s | 3443 (0) | 3/3 |
| stq25:long@v0.11.0-daily-3 | on | 23,398 | 5,687 | 508 | 430 | 189 | 4.1s | 27s | 11473 (6441) | 3/3 |
| stq25:long@v0.10.0-daily-3 | off | 23,400 | 5,629 | 748 | 406 | 406 | 4.2s | 9s | 3681 (0) | 3/3 |
| stq25:long@v0.10.0-daily-3 | on | 23,399 | 5,443 | 515 | 413 | 165 | 4.3s | 24s | 9883 (5938) | 3/3 |

| Config | Prompt tokens | Prompt read tok/s (client) | server | TTFT |
|---|---:|---:|---:|---:|
| stq25:long@v0.11.0-daily-1 | 32,971 | 6,123 | 6,163 | 5.4s |
| stq25:long@v0.11.0-daily-1 | 135,184 | 6,558 | 6,580 | 20.6s |
| stq25:long@v0.10.0-daily-1 | 32,972 | 6,074 | 6,117 | 5.4s |
| stq25:long@v0.10.0-daily-1 | 135,185 | 6,653 | 6,686 | 20.3s |
| stq25:long@v0.11.0-daily-2 | 32,971 | 6,171 | 6,222 | 5.3s |
| stq25:long@v0.11.0-daily-2 | 135,185 | 6,570 | 6,595 | 20.6s |
| stq25:long@v0.10.0-daily-2 | 32,971 | 6,137 | 6,169 | 5.4s |
| stq25:long@v0.10.0-daily-2 | 135,185 | 6,667 | 6,691 | 20.3s |
| stq25:long@v0.11.0-daily-3 | 32,968 | 6,151 | 6,191 | 5.4s |
| stq25:long@v0.11.0-daily-3 | 135,184 | 6,726 | 6,758 | 20.1s |
| stq25:long@v0.10.0-daily-3 | 32,971 | 6,159 | 6,197 | 5.4s |
| stq25:long@v0.10.0-daily-3 | 135,184 | 6,693 | 6,718 | 20.2s |

Long context (reasoning off): read the prompt, then copy out 60 of its records from 10%, 50% and 90% of the way in. Recall = share of those 60 lines written word for word.

| Config | Prompt tokens | read tok/s | TTFT | write tok/s (client) | server | drafts accepted | tokens | recall (median) | each run | by place, all runs (10% / 50% / 90%) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| stq25:long@v0.11.0-recall | 135,278 | 6,955 | 19.4s | 804 | 797 | 89% | 1561 | 100% | 100% 98% 73% 100% 100% 100% 100% 100% 97% 100% | 100% / 91% / 99% |

Accuracy (scripts/evals.py): GSM8K graded on the final number, HumanEval by running its tests on the function written, MATH-500 and AIME 2025 on the last \boxed{} answer. Public sets, likely in the training data: compare modes, not models. Write = median output tok/s per answer; overall = all output tokens / wall time.

| Config | Reasoning | Set | right | accuracy | write tok/s | overall tok/s | tokens / answer (think) | hit max_tokens | failed |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| stq25:long@v0.11.0-evals-off | off | humaneval | 148/164 | 90.2% | 952 | 260 | 174 (0) | 0 | 0 |
| stq25:long@v0.11.0-evals-off | off | math500 | 462/500 | 92.4% | 701 | 451 | 323 (0) | 9 | 0 |
| stq25:long@v0.11.0-evals-off | off | aime25 | 16/30 | 53.3% | 674 | 579 | 1368 (0) | 1 | 0 |
| stq25:long@v0.10.0-evals-off | off | humaneval | 148/164 | 90.2% | 963 | 264 | 174 (0) | 0 | 0 |
| stq25:long@v0.10.0-evals-off | off | math500 | 462/500 | 92.4% | 681 | 441 | 323 (0) | 9 | 0 |
| stq25:long@v0.10.0-evals-off | off | aime25 | 16/30 | 53.3% | 654 | 562 | 1368 (0) | 1 | 0 |
| stq25:long@v0.11.0-evals-on | on | humaneval | 160/164 | 97.6% | 777 | 369 | 264 (56) | 0 | 0 |
| stq25:long@v0.11.0-evals-on | on | math500 | 494/500 | 98.8% | 722 | 491 | 407 (164) | 0 | 0 |
| stq25:long@v0.11.0-evals-on | on | aime25 | 24/30 | 80.0% | 594 | 543 | 3102 (2384) | 0 | 0 |
