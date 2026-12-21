Overall speed: the mean over the six tasks (prose, code, JSON, edit, game, agent) of each task's median write tok/s and total tok/s (output tokens / the whole request, reading included). Configs that ran fewer tasks are left out.

| Config | Reasoning | average write tok/s | average total tok/s | tasks | no SSD (file reads per token in tests) |
|---|---|---:|---:|---:|---|
| nvfp4:long@v0.10.0-1 | off | 516 | 492 | 6/6 | **no**: lookup table (31 KiB/token) |
| nvfp4:long@v0.10.0-1 | on | 380 | 364 | 6/6 | **no**: lookup table (31 KiB/token) |
| nvfp4:long@v0.8.0-1 | off | 476 | 451 | 6/6 | **no**: lookup table (30 KiB/token) |
| nvfp4:long@v0.8.0-1 | on | 343 | 329 | 6/6 | **no**: lookup table (30 KiB/token) |
| nvfp4:long@v0.10.0-2 | off | 511 | 478 | 6/6 | **no**: lookup table (31 KiB/token) |
| nvfp4:long@v0.10.0-2 | on | 386 | 375 | 6/6 | **no**: lookup table (31 KiB/token) |
| nvfp4:long@v0.8.0-2 | off | 460 | 440 | 6/6 | **no**: lookup table (30 KiB/token) |
| nvfp4:long@v0.8.0-2 | on | 381 | 372 | 6/6 | **no**: lookup table (30 KiB/token) |
| nvfp4:long@v0.10.0-3 | off | 498 | 472 | 6/6 | **no**: lookup table (30 KiB/token) |
| nvfp4:long@v0.10.0-3 | on | 372 | 354 | 6/6 | **no**: lookup table (30 KiB/token) |
| nvfp4:long@v0.8.0-3 | off | 458 | 436 | 6/6 | **no**: lookup table (30 KiB/token) |
| nvfp4:long@v0.8.0-3 | on | 348 | 333 | 6/6 | **no**: lookup table (30 KiB/token) |

| Config | Reasoning | prose | code | struct | edit | game tok/s | game tokens (think) | game time | parses | GPU % / W (game) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| nvfp4:long@v0.10.0-1 | off | 234 | 508 | 551 | 776 | 489 | 2383 (0) | 5s | 3/3 | 96 / 205 |
| nvfp4:long@v0.10.0-1 | on | 231 | 326 | 468 | 466 | 377 | 3415 (1590) | 9s | 3/3 | 96 / 209 |
| nvfp4:long@v0.8.0-1 | off | 205 | 469 | 511 | 698 | 430 | 2482 (0) | 6s | 3/3 | 93 / 204 |
| nvfp4:long@v0.8.0-1 | on | 215 | 288 | 385 | 477 | 334 | 4512 (3037) | 14s | 3/3 | 94 / 202 |
| nvfp4:long@v0.10.0-2 | off | 249 | 448 | 545 | 786 | 472 | 2453 (0) | 5s | 3/3 | 96 / 210 |
| nvfp4:long@v0.10.0-2 | on | 250 | 334 | 431 | 560 | 337 | 4593 (2963) | 14s | 3/3 | 96 / 213 |
| nvfp4:long@v0.8.0-2 | off | 205 | 413 | 506 | 723 | 419 | 2142 (0) | 5s | 3/3 | 94 / 199 |
| nvfp4:long@v0.8.0-2 | on | 230 | 284 | 435 | 664 | 320 | 4094 (2438) | 13s | 3/3 | 94 / 197 |
| nvfp4:long@v0.10.0-3 | off | 241 | 433 | 515 | 795 | 470 | 2472 (0) | 5s | 3/3 | 95 / 204 |
| nvfp4:long@v0.10.0-3 | on | 224 | 336 | 449 | 484 | 352 | 4808 (3215) | 14s | 3/3 | 95 / 203 |
| nvfp4:long@v0.8.0-3 | off | 208 | 404 | 475 | 751 | 404 | 2310 (0) | 6s | 3/3 | 94 / 201 |
| nvfp4:long@v0.8.0-3 | on | 206 | 311 | 402 | 466 | 339 | 5234 (3639) | 16s | 3/3 | 94 / 195 |

Agent task (read a codebase, write a feature): read = prompt tokens / time to first token, write = output tok/s while streaming, total = output tokens / wall time, answer = visible (non-reasoning) tokens / wall time.

| Config | Reasoning | prompt tokens | read tok/s | write tok/s | total tok/s | answer tok/s | TTFT | wall time | tokens (think) | parses |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| nvfp4:long@v0.10.0-1 | off | 23,400 | 19,148 | 535 | 449 | 449 | 1.2s | 8s | 3471 (0) | 3/3 |
| nvfp4:long@v0.10.0-1 | on | 23,398 | 20,370 | 415 | 389 | 185 | 1.1s | 22s | 8690 (4623) | 3/3 |
| nvfp4:long@v0.8.0-1 | off | 23,399 | 19,009 | 543 | 454 | 454 | 1.2s | 9s | 3718 (0) | 3/3 |
| nvfp4:long@v0.8.0-1 | on | 23,399 | 19,041 | 356 | 342 | 152 | 1.2s | 30s | 10360 (5750) | 3/3 |
| nvfp4:long@v0.10.0-2 | off | 23,400 | 15,428 | 567 | 424 | 424 | 1.5s | 8s | 3866 (0) | 3/3 |
| nvfp4:long@v0.10.0-2 | on | 23,399 | 18,927 | 406 | 377 | 211 | 1.2s | 18s | 6779 (3085) | 3/3 |
| nvfp4:long@v0.8.0-2 | off | 23,401 | 18,498 | 496 | 419 | 419 | 1.3s | 8s | 3381 (0) | 3/3 |
| nvfp4:long@v0.8.0-2 | on | 23,398 | 18,405 | 350 | 327 | 170 | 1.3s | 23s | 7901 (4039) | 3/3 |
| nvfp4:long@v0.10.0-3 | off | 23,402 | 18,435 | 534 | 447 | 447 | 1.3s | 8s | 3440 (0) | 3/3 |
| nvfp4:long@v0.10.0-3 | on | 23,399 | 18,310 | 390 | 365 | 187 | 1.3s | 21s | 7824 (3899) | 3/3 |
| nvfp4:long@v0.8.0-3 | off | 23,399 | 18,618 | 506 | 425 | 425 | 1.3s | 8s | 3297 (0) | 3/3 |
| nvfp4:long@v0.8.0-3 | on | 23,401 | 18,498 | 362 | 342 | 173 | 1.3s | 23s | 7997 (3964) | 3/3 |

| Config | Prompt tokens | Prompt read tok/s (client) | server | TTFT |
|---|---:|---:|---:|---:|
| nvfp4:long@v0.10.0-1 | 32,970 | 19,671 | 20,399 | 1.7s |
| nvfp4:long@v0.10.0-1 | 135,184 | 19,521 | 19,869 | 6.9s |
| nvfp4:long@v0.8.0-1 | 32,972 | 20,386 | 21,176 | 1.6s |
| nvfp4:long@v0.8.0-1 | 135,186 | 19,710 | 20,013 | 6.9s |
| nvfp4:long@v0.10.0-2 | 32,970 | 19,259 | 19,876 | 1.7s |
| nvfp4:long@v0.10.0-2 | 135,186 | 19,522 | 19,827 | 6.9s |
| nvfp4:long@v0.8.0-2 | 32,972 | 18,686 | 19,210 | 1.8s |
| nvfp4:long@v0.8.0-2 | 135,185 | 19,160 | 19,408 | 7.1s |
| nvfp4:long@v0.10.0-3 | 32,972 | 18,618 | 19,135 | 1.8s |
| nvfp4:long@v0.10.0-3 | 135,185 | 18,758 | 18,982 | 7.2s |
| nvfp4:long@v0.8.0-3 | 32,972 | 19,001 | 19,511 | 1.7s |
| nvfp4:long@v0.8.0-3 | 135,186 | 19,476 | 19,739 | 6.9s |
