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
| stq25:long@v0.10.0-ram-1 | off | 587 | 537 | 6/6 | **no**: weights (119 KiB/token) |
| stq25:long@v0.10.0-ram-1 | on | 443 | 413 | 6/6 | **no**: weights (119 KiB/token) |
| stq25:long@v0.10.0-direct-1 | off | 585 | 536 | 6/6 | **no**: lookup table (28 KiB/token) |
| stq25:long@v0.10.0-direct-1 | on | 454 | 387 | 6/6 | **no**: lookup table (28 KiB/token) |
| stq25:long@v0.10.0-ram-2 | off | 592 | 539 | 6/6 | yes (2 KiB/token) |
| stq25:long@v0.10.0-ram-2 | on | 523 | 460 | 6/6 | yes (2 KiB/token) |
| stq25:long@v0.10.0-direct-2 | off | 626 | 559 | 6/6 | **no**: lookup table (26 KiB/token) |
| stq25:long@v0.10.0-direct-2 | on | 490 | 446 | 6/6 | **no**: lookup table (26 KiB/token) |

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
| stq25:long@v0.10.0-ram-1 | off | 263 | 554 | 606 | 867 | 573 | 2157 (0) | 4s | 3/3 | 96 / 248 |
| stq25:long@v0.10.0-ram-1 | on | 262 | 391 | 509 | 647 | 396 | 6389 (4990) | 16s | 3/3 | 96 / 250 |
| stq25:long@v0.10.0-direct-1 | off | 263 | 557 | 605 | 872 | 571 | 2157 (0) | 4s | 3/3 | 92 / 235 |
| stq25:long@v0.10.0-direct-1 | on | 257 | 354 | 508 | 765 | 377 | 21484 (18764) | 57s | 3/3 | 96 / 244 |
| stq25:long@v0.10.0-ram-2 | off | 262 | 558 | 607 | 873 | 574 | 2157 (0) | 4s | 3/3 | 92 / 238 |
| stq25:long@v0.10.0-ram-2 | on | 303 | 432 | 541 | 884 | 474 | 4044 (2585) | 9s | 3/3 | 96 / 262 |
| stq25:long@v0.10.0-direct-2 | off | 263 | 558 | 674 | 932 | 599 | 2157 (0) | 4s | 3/3 | 91 / 237 |
| stq25:long@v0.10.0-direct-2 | on | 289 | 381 | 534 | 749 | 471 | 4380 (3032) | 10s | 3/3 | 94 / 252 |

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
| stq25:long@v0.10.0-ram-1 | off | 23,399 | 7,043 | 662 | 424 | 424 | 3.3s | 8s | 3566 (0) | 3/3 |
| stq25:long@v0.10.0-ram-1 | on | 23,400 | 7,046 | 451 | 395 | 179 | 3.3s | 21s | 8680 (4739) | 3/3 |
| stq25:long@v0.10.0-direct-1 | off | 23,400 | 7,679 | 644 | 421 | 421 | 3.0s | 9s | 3559 (0) | 3/3 |
| stq25:long@v0.10.0-direct-1 | on | 23,399 | 7,652 | 464 | 383 | 227 | 3.1s | 16s | 6398 (2375) | 3/3 |
| stq25:long@v0.10.0-ram-2 | off | 23,400 | 7,658 | 679 | 420 | 420 | 3.1s | 9s | 3532 (0) | 3/3 |
| stq25:long@v0.10.0-ram-2 | on | 23,398 | 8,455 | 502 | 420 | 223 | 2.8s | 17s | 7074 (3179) | 3/3 |
| stq25:long@v0.10.0-direct-2 | off | 23,400 | 8,506 | 731 | 475 | 475 | 2.8s | 8s | 3692 (0) | 3/3 |
| stq25:long@v0.10.0-direct-2 | on | 23,399 | 8,560 | 519 | 424 | 197 | 2.7s | 19s | 8024 (4286) | 3/3 |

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
| stq25:long@v0.10.0-ram-1 | 32,972 | 7,693 | 7,767 | 4.3s |
| stq25:long@v0.10.0-ram-1 | 135,185 | 8,317 | 8,354 | 16.3s |
| stq25:long@v0.10.0-direct-1 | 32,973 | 8,544 | 8,611 | 3.9s |
| stq25:long@v0.10.0-direct-1 | 135,184 | 9,379 | 9,428 | 14.4s |
| stq25:long@v0.10.0-ram-2 | 32,969 | 8,618 | 8,718 | 3.8s |
| stq25:long@v0.10.0-ram-2 | 135,185 | 9,303 | 9,359 | 14.5s |
| stq25:long@v0.10.0-direct-2 | 32,971 | 8,534 | 8,643 | 3.9s |
| stq25:long@v0.10.0-direct-2 | 135,184 | 9,298 | 9,361 | 14.5s |

Accuracy (scripts/evals.py): GSM8K graded on the final number, HumanEval by running its tests on the function written, MATH-500 and AIME 2025 on the last \boxed{} answer. Public sets, likely in the training data: compare modes, not models. Write = median output tok/s per answer; overall = all output tokens / wall time.

| Config | Reasoning | Set | right | accuracy | write tok/s | overall tok/s | tokens / answer (think) | hit max_tokens | failed |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| stq25:long@v0.10.0-ram-1 | off | math500 | 45/50 | 90.0% | 602 | 386 | 301 (0) | 0 | 0 |
| stq25:long@v0.10.0-ram-1 | on | math500 | 49/50 | 98.0% | 652 | 440 | 401 (146) | 0 | 0 |
| stq25:long@v0.10.0-direct-1 | off | math500 | 45/50 | 90.0% | 574 | 353 | 301 (0) | 0 | 0 |
| stq25:long@v0.10.0-direct-1 | on | math500 | 49/50 | 98.0% | 655 | 428 | 338 (146) | 0 | 0 |
| stq25:long@v0.10.0-ram-2 | off | math500 | 45/50 | 90.0% | 656 | 393 | 301 (0) | 0 | 0 |
| stq25:long@v0.10.0-ram-2 | on | math500 | 50/50 | 100.0% | 718 | 472 | 344 (132) | 0 | 0 |
| stq25:long@v0.10.0-direct-2 | off | math500 | 45/50 | 90.0% | 640 | 398 | 301 (0) | 0 | 0 |
| stq25:long@v0.10.0-direct-2 | on | math500 | 47/50 | 94.0% | 678 | 445 | 335 (120) | 0 | 0 |
