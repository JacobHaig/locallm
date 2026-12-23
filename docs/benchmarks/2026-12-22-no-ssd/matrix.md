Overall speed: the mean over the six tasks (prose, code, JSON, edit, game, agent) of each task's median write tok/s and total tok/s (output tokens / the whole request, reading included). Configs that ran fewer tasks are left out. "lookup table" fails even at 0 KiB: the engine reads its n-gram table from the SSD as started, and llama.cpp's reads of its mapped table never reach its counters (BIBLE B-341).

| Config | Reasoning | average write tok/s | average total tok/s | tasks | no SSD (reads per token in tests: files + page faults) |
|---|---|---:|---:|---:|---|
| stq25:long@v0.10.0-daily-1 | off | 597 | 545 | 6/6 | yes (0 KiB/token) |
| stq25:long@807657b-daily-1 | off | 645 | 579 | 6/6 | yes (0 KiB/token) |
| stq25:long@807657b-daily-1 | on | 441 | 390 | 6/6 | yes (0 KiB/token) |
| stq25:long@v0.10.0-daily-2 | off | 638 | 560 | 6/6 | yes (0 KiB/token) |
| stq25:long@v0.10.0-daily-2 | on | 455 | 427 | 6/6 | yes (0 KiB/token) |
| stq25:long@807657b-daily-2 | off | 651 | 583 | 6/6 | yes (0 KiB/token) |
| stq25:long@807657b-daily-2 | on | 480 | 449 | 6/6 | yes (0 KiB/token) |
| stq25:long@v0.10.0-daily-3 | off | 635 | 567 | 6/6 | yes (0 KiB/token) |
| stq25:long@v0.10.0-daily-3 | on | 489 | 455 | 6/6 | yes (0 KiB/token) |
| stq25:long@807657b-daily-3 | off | 653 | 573 | 6/6 | yes (0 KiB/token) |
| stq25:long@807657b-daily-3 | on | 473 | 421 | 6/6 | yes (0 KiB/token) |
| stq25:long@v0.10.0-daily-4 | off | 640 | 568 | 6/6 | yes (0 KiB/token) |
| stq25:long@v0.10.0-daily-4 | on | 456 | 436 | 6/6 | yes (0 KiB/token) |
| stq25:long@807657b-daily-4 | off | 647 | 579 | 6/6 | yes (0 KiB/token) |
| stq25:long@807657b-daily-4 | on | 494 | 465 | 6/6 | yes (0 KiB/token) |
| stq25:long@v0.10.0-margin-1 | off | 632 | 559 | 6/6 | yes (0 KiB/token) |
| stq25:long@v0.10.0-margin-1 | on | 438 | 417 | 6/6 | yes (0 KiB/token) |
| stq25:long@v0.10.0-margin1.9-1 | off | 629 | 559 | 6/6 | yes (0 KiB/token) |
| stq25:long@v0.10.0-margin1.9-1 | on | 471 | 433 | 6/6 | yes (0 KiB/token) |
| stq25:long@v0.10.0-margin1.9-2 | off | 625 | 559 | 6/6 | yes (0 KiB/token) |
| stq25:long@v0.10.0-margin1.9-2 | on | 506 | 469 | 6/6 | yes (0 KiB/token) |

| Config | Reasoning | prose | code | struct | edit | game tok/s | game tokens (think) | game time | parses | GPU % / W (game) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| stq25:long@v0.10.0-daily-1 | off | 263 | 559 | 608 | 871 | 573 | 2157 (0) | 4s | 3/3 | 92 / 232 |
| stq25:long@v0.10.0-daily-1 | on | 284 | 402 | 488 | 742 | 418 | 5267 (3674) | 13s | 2/2 | 46 / 138 |
| stq25:long@807657b-daily-1 | off | 268 | 613 | 643 | 970 | 640 | 2157 (0) | 3s | 3/3 | 94 / 243 |
| stq25:long@807657b-daily-1 | on | 271 | 373 | 531 | 629 | 404 | 9457 (7614) | 26s | 2/2 | 58 / 165 |
| stq25:long@v0.10.0-daily-2 | off | 290 | 597 | 649 | 918 | 645 | 2157 (0) | 4s | 3/3 | 92 / 238 |
| stq25:long@v0.10.0-daily-2 | on | 280 | 401 | 567 | 553 | 449 | 3936 (2526) | 9s | 3/3 | 96 / 254 |
| stq25:long@807657b-daily-2 | off | 296 | 612 | 654 | 978 | 632 | 2157 (0) | 3s | 3/3 | 93 / 251 |
| stq25:long@807657b-daily-2 | on | 287 | 385 | 545 | 723 | 421 | 5867 (4375) | 13s | 3/3 | 96 / 261 |
| stq25:long@v0.10.0-daily-3 | off | 284 | 598 | 682 | 924 | 618 | 2157 (0) | 4s | 3/3 | 95 / 252 |
| stq25:long@v0.10.0-daily-3 | on | 286 | 406 | 641 | 634 | 461 | 5506 (4066) | 12s | 3/3 | 96 / 260 |
| stq25:long@807657b-daily-3 | off | 292 | 624 | 661 | 957 | 650 | 2157 (0) | 3s | 3/3 | 91 / 248 |
| stq25:long@807657b-daily-3 | on | 283 | 412 | 598 | 600 | 443 | 5235 (3584) | 12s | 3/3 | 96 / 259 |
| stq25:long@v0.10.0-daily-4 | off | 289 | 592 | 642 | 980 | 628 | 2157 (0) | 4s | 3/3 | 92 / 248 |
| stq25:long@v0.10.0-daily-4 | on | 291 | 393 | 499 | 638 | 434 | 9321 (7353) | 22s | 3/3 | 96 / 260 |
| stq25:long@807657b-daily-4 | off | 292 | 632 | 650 | 925 | 649 | 2157 (0) | 3s | 3/3 | 92 / 252 |
| stq25:long@807657b-daily-4 | on | 293 | 409 | 583 | 739 | 427 | 17561 (15555) | 42s | 3/3 | 96 / 263 |
| stq25:long@v0.10.0-margin-1 | off | 282 | 596 | 657 | 957 | 615 | 2157 (0) | 4s | 3/3 | 92 / 247 |
| stq25:long@v0.10.0-margin-1 | on | 292 | 366 | 528 | 609 | 366 | 22759 (21000) | 62s | 3/3 | 96 / 257 |
| stq25:long@v0.10.0-margin1.9-1 | off | 280 | 588 | 642 | 942 | 615 | 2157 (0) | 4s | 3/3 | 92 / 247 |
| stq25:long@v0.10.0-margin1.9-1 | on | 274 | 408 | 566 | 661 | 443 | 8969 (7413) | 21s | 3/3 | 96 / 259 |
| stq25:long@v0.10.0-margin1.9-2 | off | 285 | 604 | 634 | 904 | 617 | 2157 (0) | 4s | 3/3 | 93 / 250 |
| stq25:long@v0.10.0-margin1.9-2 | on | 283 | 398 | 584 | 832 | 451 | 3907 (2401) | 9s | 3/3 | 96 / 258 |

Agent task (read a codebase, write a feature): read = prompt tokens / time to first token, write = output tok/s while streaming, total = output tokens / wall time, answer = visible (non-reasoning) tokens / wall time.

| Config | Reasoning | prompt tokens | read tok/s | write tok/s | total tok/s | answer tok/s | TTFT | wall time | tokens (think) | parses |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| stq25:long@v0.10.0-daily-1 | off | 23,401 | 8,270 | 711 | 459 | 459 | 2.8s | 8s | 3838 (0) | 3/3 |
| stq25:long@807657b-daily-1 | off | 23,402 | 8,194 | 736 | 457 | 457 | 2.9s | 8s | 3437 (0) | 3/3 |
| stq25:long@807657b-daily-1 | on | 23,400 | 7,633 | 439 | 379 | 175 | 3.1s | 21s | 8674 (4452) | 3/3 |
| stq25:long@v0.10.0-daily-2 | off | 23,401 | 5,727 | 730 | 362 | 362 | 4.1s | 8s | 2895 (0) | 3/3 |
| stq25:long@v0.10.0-daily-2 | on | 23,401 | 5,596 | 479 | 394 | 166 | 4.2s | 25s | 9905 (5736) | 3/3 |
| stq25:long@807657b-daily-2 | off | 23,400 | 5,713 | 733 | 412 | 412 | 4.1s | 10s | 3950 (0) | 3/3 |
| stq25:long@807657b-daily-2 | on | 23,401 | 5,646 | 519 | 392 | 213 | 4.1s | 17s | 6461 (2855) | 3/3 |
| stq25:long@v0.10.0-daily-3 | off | 23,399 | 5,744 | 705 | 370 | 370 | 4.1s | 9s | 3258 (0) | 3/3 |
| stq25:long@v0.10.0-daily-3 | on | 23,400 | 5,634 | 504 | 420 | 175 | 4.2s | 24s | 10224 (6044) | 3/3 |
| stq25:long@807657b-daily-3 | off | 23,401 | 5,735 | 733 | 392 | 392 | 4.1s | 9s | 3501 (0) | 3/3 |
| stq25:long@807657b-daily-3 | on | 23,399 | 5,601 | 505 | 407 | 199 | 4.2s | 20s | 8121 (4313) | 3/3 |
| stq25:long@v0.10.0-daily-4 | off | 23,400 | 5,663 | 708 | 378 | 378 | 4.1s | 9s | 3288 (0) | 3/3 |
| stq25:long@v0.10.0-daily-4 | on | 23,399 | 5,653 | 480 | 393 | 201 | 4.1s | 24s | 9480 (4636) | 3/3 |
| stq25:long@807657b-daily-4 | off | 23,402 | 5,666 | 733 | 415 | 415 | 4.1s | 9s | 4018 (0) | 3/3 |
| stq25:long@807657b-daily-4 | on | 23,400 | 5,598 | 511 | 422 | 193 | 4.2s | 24s | 9871 (5291) | 3/3 |
| stq25:long@v0.10.0-margin-1 | off | 23,401 | 5,601 | 687 | 378 | 378 | 4.2s | 9s | 3477 (0) | 3/3 |
| stq25:long@v0.10.0-margin-1 | on | 23,399 | 5,536 | 467 | 371 | 173 | 4.2s | 21s | 7848 (4183) | 3/3 |
| stq25:long@v0.10.0-margin1.9-1 | off | 23,401 | 5,687 | 710 | 391 | 391 | 4.1s | 9s | 3588 (0) | 3/3 |
| stq25:long@v0.10.0-margin1.9-1 | on | 23,400 | 5,688 | 473 | 417 | 150 | 4.1s | 30s | 12873 (7570) | 3/3 |
| stq25:long@v0.10.0-margin1.9-2 | off | 23,401 | 5,675 | 708 | 396 | 396 | 4.1s | 9s | 3745 (0) | 3/3 |
| stq25:long@v0.10.0-margin1.9-2 | on | 23,399 | 5,538 | 488 | 414 | 168 | 4.2s | 26s | 10552 (6257) | 3/3 |

| Config | Prompt tokens | Prompt read tok/s (client) | server | TTFT |
|---|---:|---:|---:|---:|
| stq25:long@807657b-daily-1 | 32,972 | 7,725 | 7,777 | 4.3s |
| stq25:long@807657b-daily-1 | 135,186 | 8,363 | 8,396 | 16.2s |
| stq25:long@v0.10.0-daily-2 | 32,971 | 6,065 | 6,099 | 5.4s |
| stq25:long@v0.10.0-daily-2 | 135,185 | 6,514 | 6,535 | 20.8s |
| stq25:long@807657b-daily-2 | 32,972 | 6,112 | 6,154 | 5.4s |
| stq25:long@807657b-daily-2 | 135,185 | 6,578 | 6,595 | 20.6s |
| stq25:long@v0.10.0-daily-3 | 32,972 | 6,020 | 6,054 | 5.5s |
| stq25:long@v0.10.0-daily-3 | 135,186 | 6,514 | 6,534 | 20.8s |
| stq25:long@807657b-daily-3 | 32,972 | 6,068 | 6,099 | 5.4s |
| stq25:long@807657b-daily-3 | 135,184 | 6,492 | 6,513 | 20.8s |
| stq25:long@v0.10.0-daily-4 | 32,971 | 6,067 | 6,102 | 5.4s |
| stq25:long@v0.10.0-daily-4 | 135,184 | 6,493 | 6,512 | 20.8s |
| stq25:long@807657b-daily-4 | 32,971 | 6,016 | 6,039 | 5.5s |
| stq25:long@807657b-daily-4 | 135,185 | 6,471 | 6,491 | 20.9s |
| stq25:long@v0.10.0-margin-1 | 32,969 | 5,989 | 6,023 | 5.5s |
| stq25:long@v0.10.0-margin-1 | 135,187 | 6,444 | 6,460 | 21.0s |
| stq25:long@v0.10.0-margin1.9-1 | 32,970 | 6,055 | 6,086 | 5.4s |
| stq25:long@v0.10.0-margin1.9-1 | 135,185 | 6,498 | 6,515 | 20.8s |
| stq25:long@v0.10.0-margin1.9-2 | 32,970 | 6,013 | 6,056 | 5.5s |
| stq25:long@v0.10.0-margin1.9-2 | 135,186 | 6,487 | 6,506 | 20.8s |
| stq25:long@v0.10.0-full-base | 135,185 | 6,469 | 6,482 | 20.9s |
| stq25:long@v0.10.0-full-base | 243,259 | 6,344 | 6,363 | 38.3s |
| stq25:long@v0.10.0-full-cap1.9 | 135,185 | 6,510 | 6,524 | 20.8s |
| stq25:long@v0.10.0-full-cap1.9 | prefill_229k | failed: ConnectionResetError: [WinError 10054] An existing connection was forcibly closed by the remote host | | |
| stq25:long@v0.10.0-full-8k-cap2.9 | 135,185 | 8,949 | 8,970 | 15.1s |
| stq25:long@v0.10.0-full-8k-cap2.9 | prefill_229k | failed: ConnectionResetError: [WinError 10054] An existing connection was forcibly closed by the remote host | | |
| stq25:max@v0.10.0-million | 135,186 | 4,153 | 4,158 | 32.6s |
| stq25:max@v0.10.0-million | 272,214 | 4,042 | 4,049 | 67.3s |
| stq25:max@v0.10.0-million | 413,877 | 3,845 | 3,850 | 107.6s |
| stq25:max@v0.10.0-million | prefill_512k | failed: ConnectionResetError: [WinError 10054] An existing connection was forcibly closed by the remote host | | |

Long context (reasoning off): read the prompt, then copy out 60 of its records from 10%, 50% and 90% of the way in. Recall = share of those 60 lines written word for word.

| Config | Prompt tokens | read tok/s | TTFT | write tok/s (client) | server | drafts accepted | tokens | recall (median) | each run | by place, all runs (10% / 50% / 90%) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| stq25:long@v0.10.0-recall | 135,252 | 6,669 | 20.3s | 793 | 788 | 89% | 1560 | 100% | 100% 100% 100% 100% 100% 100% 100% 100% 67% 100% | 100% / 90% / 100% |
| stq25:long@807657b-recall | 135,268 | 6,695 | 20.2s | 801 | 796 | 89% | 1561 | 100% | 98% 100% 100% 100% 100% 67% 97% 100% 100% 100% | 100% / 88% / 100% |
