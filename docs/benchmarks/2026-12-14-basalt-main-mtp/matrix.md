| Config | Reasoning | prose | code | struct | edit | game tok/s | game tokens (think) | game time | parses | GPU % / W (game) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| nvfp4:mtp@mtp-rel-1 | off | 244 | 386 | 526 | 638 | 450 | 2136 (0) | 5s | 3/3 | 97 / 210 |
| nvfp4:mtp@mtp-rel-1 | on | 231 | 293 | 402 | 425 | 332 | 3346 (1939) | 10s | 3/3 | 98 / 213 |
| nvfp4:mtp@mtp-main-1 | off | 251 | 408 | 534 | 697 | 469 | 2356 (0) | 5s | 3/3 | 97 / 216 |
| nvfp4:mtp@mtp-main-1 | on | 244 | 324 | 481 | 568 | 364 | 3701 (2211) | 11s | 3/3 | 97 / 213 |
| nvfp4:mtp@mtp-rel-2 | off | 243 | 387 | 529 | 673 | 458 | 2577 (0) | 6s | 3/3 | 97 / 215 |
| nvfp4:mtp@mtp-rel-2 | on | 237 | 310 | 377 | 374 | 356 | 5882 (4242) | 17s | 3/3 | 97 / 210 |
| nvfp4:mtp@mtp-main-2 | off | 251 | 398 | 530 | 713 | 478 | 2352 (0) | 5s | 3/3 | 96 / 218 |
| nvfp4:mtp@mtp-main-2 | on | 247 | 329 | 408 | 460 | 376 | 2028 (323) | 6s | 3/3 | 96 / 213 |

Agent task (read a codebase, write a feature): read = prompt tokens / time to first token, write = output tok/s while streaming, total = output tokens / wall time, answer = visible (non-reasoning) tokens / wall time.

| Config | Reasoning | prompt tokens | read tok/s | write tok/s | total tok/s | answer tok/s | TTFT | wall time | tokens (think) | parses |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| nvfp4:mtp@mtp-rel-1 | off | 23,400 | 16,098 | 476 | 398 | 398 | 1.5s | 9s | 3527 (0) | 3/3 |
| nvfp4:mtp@mtp-rel-1 | on | 23,399 | 15,957 | 350 | 328 | 152 | 1.5s | 23s | 7607 (4071) | 3/3 |
| nvfp4:mtp@mtp-main-1 | off | 23,400 | 16,660 | 495 | 413 | 413 | 1.4s | 8s | 3398 (0) | 3/3 |
| nvfp4:mtp@mtp-main-1 | on | 23,399 | 16,268 | 367 | 342 | 149 | 1.4s | 21s | 7349 (4143) | 3/3 |
| nvfp4:mtp@mtp-rel-2 | off | 23,401 | 14,844 | 487 | 402 | 402 | 1.6s | 9s | 3795 (0) | 3/3 |
| nvfp4:mtp@mtp-rel-2 | on | 23,399 | 15,636 | 352 | 323 | 179 | 1.5s | 22s | 7512 (2610) | 3/3 |
| nvfp4:mtp@mtp-main-2 | off | 23,399 | 15,745 | 495 | 410 | 410 | 1.5s | 9s | 3465 (0) | 3/3 |
| nvfp4:mtp@mtp-main-2 | on | 23,400 | 17,329 | 359 | 342 | 142 | 1.4s | 29s | 9839 (5598) | 3/3 |

| Config | Prompt tokens | Prompt read tok/s (client) | server | TTFT |
|---|---:|---:|---:|---:|

Accuracy (scripts/evals.py): GSM8K graded on the final number, HumanEval by running its tests on the function written, MATH-500 and AIME 2025 on the last \boxed{} answer. Public sets, likely in the training data: compare modes, not models. Write = median output tok/s per answer; overall = all output tokens / wall time.

| Config | Reasoning | Set | right | accuracy | write tok/s | overall tok/s | tokens / answer (think) | hit max_tokens | failed |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| nvfp4:mtp@mtp-rel-1 | off | math500 | 44/50 | 88.0% | 439 | 404 | 277 (0) | 1 | 0 |
| nvfp4:mtp@mtp-rel-1 | on | math500 | 50/50 | 100.0% | 438 | 365 | 384 (136) | 0 | 0 |
| nvfp4:mtp@mtp-main-1 | off | math500 | 47/50 | 94.0% | 462 | 390 | 228 (0) | 0 | 0 |
| nvfp4:mtp@mtp-main-1 | on | math500 | 50/50 | 100.0% | 441 | 366 | 370 (121) | 0 | 0 |
| nvfp4:mtp@mtp-rel-2 | off | math500 | 46/50 | 92.0% | 428 | 379 | 264 (0) | 1 | 0 |
| nvfp4:mtp@mtp-rel-2 | on | math500 | 50/50 | 100.0% | 434 | 367 | 362 (144) | 0 | 0 |
| nvfp4:mtp@mtp-main-2 | off | math500 | 46/50 | 92.0% | 460 | 405 | 220 (0) | 1 | 0 |
| nvfp4:mtp@mtp-main-2 | on | math500 | 49/50 | 98.0% | 453 | 375 | 330 (115) | 0 | 0 |
