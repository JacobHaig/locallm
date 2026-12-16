| Config | Reasoning | prose | code | struct | edit | game tok/s | game tokens (think) | game time | parses | GPU % / W (game) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| strata:long@v0.2.32 | off | 59 | 59 | 67 | 55 | 62 | 2413 (0) | 39s | 3/3 | 97 / 111 |
| strata:long@v0.2.32 | on | 65 | 59 | 86 | 95 | 52 | 6818 (5005) | 128s | 3/3 | 97 / 108 |
| nvfp4:long@v0.8.0 | off | 227 | 459 | 581 | 830 | 479 | 2130 (0) | 4s | 2/3 | 97 / 232 |
| nvfp4:long@v0.8.0 | on | 236 | 352 | 449 | 490 | 356 | 3944 (2218) | 12s | 3/3 | 94 / 210 |
| nvfp4:long@v0.7.3 | off | 215 | 431 | 573 | 818 | 494 | 2367 (0) | 5s | 3/3 | 94 / 214 |
| nvfp4:long@v0.7.3 | on | 218 | 239 | 396 | 452 | 329 | 3222 (1596) | 10s | 3/3 | 93 / 200 |
| strata:fast@v0.2.32 | off | 83 | 82 | 111 | 107 | 84 | 2850 (0) | 34s | 3/3 | 99 / 114 |
| strata:fast@v0.2.32 | on | 72 | 56 | 69 | 76 | 54 | 4346 (2812) | 80s | 3/3 | 99 / 103 |

Agent task (read a codebase, write a feature): read = prompt tokens / time to first token, write = output tok/s while streaming, total = output tokens / wall time, answer = visible (non-reasoning) tokens / wall time.

| Config | Reasoning | prompt tokens | read tok/s | write tok/s | total tok/s | answer tok/s | TTFT | wall time | tokens (think) | parses |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| strata:long@v0.2.32 | off | 23,400 | 4,795 | 59 | 55 | 55 | 4.9s | 64s | 3763 (0) | 3/3 |
| strata:long@v0.2.32 | on | 23,400 | 4,783 | 64 | 63 | 21 | 4.9s | 183s | 9550 (5674) | 3/3 |
| nvfp4:long@v0.8.0 | off | 23,401 | 17,499 | 584 | 483 | 483 | 1.3s | 8s | 3709 (0) | 3/3 |
| nvfp4:long@v0.8.0 | on | 23,399 | 15,442 | 381 | 355 | 179 | 1.5s | 23s | 8252 (4048) | 3/3 |
| nvfp4:long@v0.7.3 | off | 23,401 | 9,975 | 502 | 371 | 371 | 2.3s | 9s | 3493 (0) | 3/3 |
| nvfp4:long@v0.7.3 | on | 23,399 | 20,341 | 377 | 362 | 169 | 1.2s | 30s | 10699 (5578) | 3/3 |
| strata:long@v0.2.32-agent135k | off | 137,600 | 4,576 | 58 | 38 | 38 | 30.1s | 95s | 3627 (0) | 3/3 |
| strata:long@v0.2.32-agent135k | on | 137,599 | 4,654 | 34 | 31 | 12 | 29.6s | 311s | 8767 (4944) | 3/3 |
| nvfp4:long@v0.8.0-agent135k | off | 137,599 | 20,950 | 529 | 257 | 257 | 6.6s | 13s | 3286 (0) | 3/3 |
| nvfp4:long@v0.8.0-agent135k | on | 137,598 | 20,967 | 365 | 251 | 145 | 6.6s | 21s | 5360 (2395) | 3/3 |
| nvfp4:long@v0.7.3-agent135k | off | 137,600 | 5,042 | 98 | 67 | 67 | 27.3s | 52s | 3331 (0) | 3/3 |
| nvfp4:long@v0.7.3-agent135k | on | 137,599 | 14,144 | 307 | 220 | 109 | 9.7s | 35s | 7607 (3855) | 1/1 |
| strata:fast@v0.2.32 | off | 23,401 | 4,870 | 62 | 57 | 57 | 4.8s | 55s | 3108 (0) | 3/3 |
| strata:fast@v0.2.32 | on | 23,399 | 3,983 | 33 | 32 | 20 | 5.9s | 239s | 9150 (4734) | 3/3 |

| Config | Prompt tokens | Prompt read tok/s (client) | server | TTFT |
|---|---:|---:|---:|---:|
| strata:long@v0.2.32 | 3,991 | 4,067 | 4,212 | 1.0s |
| strata:long@v0.2.32 | 32,969 | 4,690 | 4,713 | 7.0s |
| strata:long@v0.2.32 | 135,184 | 4,602 | 4,616 | 29.4s |
| nvfp4:long@v0.8.0 | 3,990 | 14,212 | 16,624 | 0.3s |
| nvfp4:long@v0.8.0 | 32,971 | 19,137 | 19,724 | 1.7s |
| nvfp4:long@v0.8.0 | 135,184 | 20,010 | 20,261 | 6.8s |
| nvfp4:long@v0.7.3 | 3,991 | 15,740 | 18,867 | 0.3s |
| nvfp4:long@v0.7.3 | 32,970 | 21,391 | 22,399 | 1.5s |
| nvfp4:long@v0.7.3 | 135,185 | 20,415 | 20,944 | 6.6s |

Accuracy (scripts/evals.py): GSM8K graded on the final number, HumanEval by running its tests on the function written, MATH-500 and AIME 2025 on the last \boxed{} answer. Public sets, likely in the training data: compare modes, not models. Write = median output tok/s per answer; overall = all output tokens / wall time.

| Config | Reasoning | Set | right | accuracy | write tok/s | overall tok/s | tokens / answer (think) | hit max_tokens | failed |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| strata:long@v0.2.32 | off | math500 | 49/50 | 98.0% | 85 | 71 | 262 (0) | 0 | 0 |
| strata:long@v0.2.32 | on | math500 | 49/50 | 98.0% | 75 | 60 | 410 (130) | 0 | 0 |
| nvfp4:long@v0.8.0 | off | math500 | 48/50 | 96.0% | 531 | 415 | 222 (0) | 0 | 0 |
| nvfp4:long@v0.8.0 | on | math500 | 50/50 | 100.0% | 524 | 412 | 344 (128) | 0 | 0 |
| nvfp4:long@v0.7.3 | off | math500 | 5/50 | 10.0% | 500 | 23 | 166 (0) | 0 | 5 |
| nvfp4:long@v0.7.3 | on | math500 | 50/50 | 100.0% | 575 | 455 | 342 (128) | 0 | 0 |
| strata:fast@v0.2.32 | off | math500 | 48/50 | 96.0% | 67 | 52 | 257 (0) | 0 | 0 |
