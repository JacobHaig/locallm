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
| stq25:long@v0.11.0-spec32 | off | 710 | 627 | 6/6 | yes (0 KiB/token) |
| stq25:long@v0.11.0-spec32 | on | 518 | 450 | 6/6 | yes (0 KiB/token) |
| stq25:long@v0.11.0-tight-4k-r1024 | off | 677 | 598 | 6/6 | yes (0 KiB/token) |
| stq25:long@v0.11.0-tight-4k-r1024 | on | 503 | 453 | 6/6 | yes (0 KiB/token) |
| stq25:long@v0.11.0-tight-2k-r1536 | off | 679 | 585 | 6/6 | yes (0 KiB/token) |
| stq25:long@v0.11.0-tight-2k-r1536 | on | 511 | 432 | 6/6 | yes (0 KiB/token) |
| inkling:long@v0.11.0-inkling | off | 267 | 256 | 6/6 | yes (0 KiB/token) |
| inkling:long@v0.11.0-inkling | on | 263 | 257 | 6/6 | yes (0 KiB/token) |
| muse25:long@v0.11.0-muse25 | off | 298 | 256 | 6/6 | yes (0 KiB/token) |
| muse25:long@v0.11.0-muse25 | on | 224 | 209 | 6/6 | yes (0 KiB/token) |
| muse3:long@v0.11.0-muse3 | off | 69 | 66 | 6/6 | yes (0 KiB/token) |
| muse3:long@v0.11.0-muse3 | on | 70 | 68 | 6/6 | yes (0 KiB/token) |
| stq25:long@v0.11.0-spec32-2 | off | 714 | 635 | 6/6 | yes (0 KiB/token) |
| stq25:long@v0.11.0-spec32-2 | on | 540 | 447 | 6/6 | yes (0 KiB/token) |
| stq25:long@v0.11.0-spec32-3 | off | 712 | 637 | 6/6 | yes (0 KiB/token) |
| stq25:long@v0.11.0-spec32-3 | on | 496 | 457 | 6/6 | yes (0 KiB/token) |
| stq25:long@v0.11.0-tight-2k-r1024 | off | 679 | 590 | 6/6 | yes (0 KiB/token) |
| stq25:long@v0.11.0-tight-2k-r1024 | on | 523 | 452 | 6/6 | yes (0 KiB/token) |
| stq25:max@v0.11.0-long360-1 | off | 681 | 605 | 6/6 | yes (0 KiB/token) |
| stq25:max@v0.11.0-long360-1 | on | 500 | 464 | 6/6 | yes (0 KiB/token) |
| stq25:max@v0.11.0-long360-2 | off | 677 | 600 | 6/6 | yes (0 KiB/token) |
| stq25:max@v0.11.0-long360-2 | on | 505 | 470 | 6/6 | yes (0 KiB/token) |
| stq25:long@v0.11.0-floor-17.7 | off | 679 | 593 | 6/6 | yes (0 KiB/token) |
| stq25:long@v0.11.0-floor-17.7 | on | 487 | 447 | 6/6 | yes (0 KiB/token) |
| inkling-gguf:64k@b13649-card10-effort09 | on | 58 | 51 | 6/6 | yes (0 KiB/token) |
| inkling-gguf3:64k@b13649-card10-iq3-effort09 | on | 63 | 61 | 6/6 | yes (0 KiB/token) |
| inkling-gguf:64k@b13649-card10 | off | 63 | 60 | 6/6 | yes (0 KiB/token) |
| inkling-gguf:64k@b13649-card10 | on | 60 | 58 | 6/6 | yes (0 KiB/token) |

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
| stq25:long@v0.11.0-spec32 | off | 306 | 646 | 698 | 1228 | 659 | 2157 (0) | 3s | 3/3 | 90 / 254 |
| stq25:long@v0.11.0-spec32 | on | 306 | 401 | 548 | 790 | 517 | 5725 (4406) | 11s | 3/3 | 95 / 263 |
| stq25:long@v0.11.0-tight-4k-r1024 | off | 307 | 652 | 703 | 988 | 665 | 2157 (0) | 3s | 3/3 | 92 / 252 |
| stq25:long@v0.11.0-tight-4k-r1024 | on | 295 | 418 | 566 | 778 | 437 | 13475 (11255) | 31s | 3/3 | 96 / 267 |
| stq25:long@v0.11.0-tight-2k-r1536 | off | 306 | 647 | 700 | 984 | 666 | 2157 (0) | 3s | 3/3 | 94 / 256 |
| stq25:long@v0.11.0-tight-2k-r1536 | on | 303 | 434 | 539 | 820 | 465 | 7716 (6109) | 17s | 3/3 | 96 / 267 |
| inkling:long@v0.11.0-inkling | off | 192 | 251 | 283 | 310 | 270 | 7601 (5913) | 28s | 3/3 | 96 / 233 |
| inkling:long@v0.11.0-inkling | on | 178 | 224 | 270 | 329 | 271 | 14108 (11878) | 51s | 3/3 | 97 / 236 |
| muse25:long@v0.11.0-muse25 | off | 133 | 251 | 344 | 454 | 310 | 2121 (205) | 7s | 3/3 | 96 / 329 |
| muse25:long@v0.11.0-muse25 | on | 136 | 206 | 283 | 318 | 199 | 13611 (11951) | 65s | 3/3 | 98 / 342 |
| muse3:long@v0.11.0-muse3 | off | 70 | 70 | 70 | 69 | 70 | 1857 (336) | 27s | 3/3 | 99 / 345 |
| muse3:long@v0.11.0-muse3 | on | 71 | 71 | 71 | 70 | 68 | 9301 (7869) | 137s | 3/3 | 99 / 343 |
| stq25:long@v0.11.0-spec32-2 | off | 306 | 647 | 699 | 1226 | 662 | 2157 (0) | 3s | 3/3 | 92 / 254 |
| stq25:long@v0.11.0-spec32-2 | on | 301 | 428 | 626 | 862 | 457 | 4476 (2829) | 10s | 3/3 | 94 / 260 |
| stq25:long@v0.11.0-spec32-3 | off | 305 | 648 | 699 | 1227 | 659 | 2157 (0) | 3s | 3/3 | 92 / 253 |
| stq25:long@v0.11.0-spec32-3 | on | 297 | 404 | 622 | 686 | 434 | 13744 (11746) | 32s | 3/3 | 96 / 267 |
| stq25:long@v0.11.0-tight-2k-r1024 | off | 307 | 650 | 702 | 987 | 666 | 2157 (0) | 3s | 3/3 | 94 / 256 |
| stq25:long@v0.11.0-tight-2k-r1024 | on | 303 | 415 | 621 | 743 | 507 | 4609 (3235) | 9s | 3/3 | 94 / 263 |
| stq25:max@v0.11.0-long360-1 | off | 308 | 652 | 703 | 988 | 667 | 2157 (0) | 3s | 3/3 | 94 / 254 |
| stq25:max@v0.11.0-long360-1 | on | 289 | 400 | 562 | 741 | 482 | 4015 (2694) | 8s | 3/3 | 94 / 261 |
| stq25:max@v0.11.0-long360-2 | off | 308 | 652 | 702 | 989 | 666 | 2157 (0) | 3s | 3/3 | 92 / 258 |
| stq25:max@v0.11.0-long360-2 | on | 297 | 421 | 557 | 806 | 433 | 17768 (15103) | 38s | 3/3 | 96 / 267 |
| stq25:long@v0.11.0-floor-17.7 | off | 308 | 653 | 702 | 987 | 665 | 2157 (0) | 3s | 3/3 | 92 / 254 |
| stq25:long@v0.11.0-floor-17.7 | on | 306 | 441 | 541 | 664 | 452 | 13900 (11464) | 31s | 3/3 | 96 / 268 |
| inkling-gguf:64k@b13649-card10-effort09 | on | 46 | 64 | 59 | 60 | 63 | 10744 (-) | 172s | 2/2 | 40 / 124 |
| inkling-gguf3:64k@b13649-card10-iq3-effort09 | on | 49 | 64 | 61 | 72 | 63 | 11158 (-) | 176s | 1/2 | 38 / 127 |
| inkling-gguf:64k@b13649-card10 | off | 48 | 56 | 62 | 72 | 67 | 3888 (-) | 57s | 3/3 | 40 / 121 |
| inkling-gguf:64k@b13649-card10 | on | 44 | 65 | 60 | 59 | 64 | 15567 (-) | 244s | 3/3 | 40 / 125 |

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
| stq25:long@v0.11.0-spec32 | off | 23,400 | 5,965 | 721 | 365 | 365 | 3.9s | 8s | 2913 (0) | 3/3 |
| stq25:long@v0.11.0-spec32 | on | 23,400 | 5,890 | 544 | 413 | 242 | 4.0s | 16s | 6807 (2811) | 3/3 |
| stq25:long@v0.11.0-tight-4k-r1024 | off | 23,401 | 5,812 | 746 | 369 | 369 | 4.0s | 8s | 2913 (0) | 3/3 |
| stq25:long@v0.11.0-tight-4k-r1024 | on | 23,399 | 5,679 | 525 | 432 | 183 | 4.1s | 22s | 9573 (5410) | 3/3 |
| stq25:long@v0.11.0-tight-2k-r1536 | off | 23,402 | 3,421 | 771 | 297 | 297 | 6.8s | 11s | 3306 (0) | 3/3 |
| stq25:long@v0.11.0-tight-2k-r1536 | on | 23,399 | 3,401 | 505 | 372 | 149 | 6.9s | 26s | 9926 (5827) | 3/3 |
| inkling:long@v0.11.0-inkling | off | 30,204 | 7,923 | 293 | 247 | 62 | 3.8s | 24s | 6144 (4608) | 2/3 |
| inkling:long@v0.11.0-inkling | on | 30,205 | 7,748 | 309 | 288 | 55 | 3.9s | 53s | 15189 (11856) | 3/3 |
| muse25:long@v0.11.0-muse25 | off | 22,060 | 2,636 | 295 | 153 | 117 | 8.4s | 17s | 2660 (632) | 3/3 |
| muse25:long@v0.11.0-muse25 | on | 22,059 | 2,629 | 205 | 180 | 50 | 8.4s | 80s | 14581 (10805) | 3/3 |
| muse3:long@v0.11.0-muse3 | off | 22,058 | 2,664 | 67 | 53 | 41 | 8.3s | 41s | 2187 (558) | 3/3 |
| muse3:long@v0.11.0-muse3 | on | 22,058 | 2,647 | 66 | 63 | 15 | 8.3s | 195s | 12304 (9190) | 3/3 |
| stq25:long@v0.11.0-spec32-2 | off | 23,399 | 5,891 | 743 | 430 | 430 | 4.0s | 9s | 3957 (0) | 3/3 |
| stq25:long@v0.11.0-spec32-2 | on | 23,400 | 5,479 | 563 | 404 | 203 | 4.3s | 16s | 6122 (2879) | 2/3 |
| stq25:long@v0.11.0-spec32-3 | off | 23,402 | 5,638 | 736 | 419 | 419 | 4.2s | 10s | 4074 (0) | 3/3 |
| stq25:long@v0.11.0-spec32-3 | on | 23,398 | 5,652 | 533 | 398 | 223 | 4.1s | 16s | 6410 (2650) | 3/3 |
| stq25:long@v0.11.0-tight-2k-r1024 | off | 23,401 | 3,535 | 764 | 317 | 317 | 6.6s | 11s | 3526 (0) | 3/3 |
| stq25:long@v0.11.0-tight-2k-r1024 | on | 23,400 | 3,424 | 547 | 358 | 195 | 6.8s | 20s | 7215 (3571) | 3/3 |
| stq25:max@v0.11.0-long360-1 | off | 23,399 | 5,764 | 765 | 405 | 405 | 4.1s | 9s | 3481 (0) | 3/3 |
| stq25:max@v0.11.0-long360-1 | on | 23,400 | 5,764 | 523 | 400 | 203 | 4.1s | 17s | 6740 (3102) | 3/3 |
| stq25:max@v0.11.0-long360-2 | off | 23,398 | 5,820 | 746 | 383 | 383 | 4.0s | 8s | 3056 (0) | 3/3 |
| stq25:max@v0.11.0-long360-2 | on | 23,399 | 5,821 | 515 | 407 | 170 | 4.0s | 25s | 10028 (5851) | 3/3 |
| stq25:long@v0.11.0-floor-17.7 | off | 23,401 | 3,583 | 762 | 331 | 331 | 6.5s | 12s | 3872 (0) | 3/3 |
| stq25:long@v0.11.0-floor-17.7 | on | 23,398 | 3,444 | 520 | 370 | 155 | 6.8s | 25s | 9487 (5600) | 3/3 |
| inkling-gguf:64k@b13649-card10-effort09 | on | 30,206 | 2,124 | 58 | 23 | 584 | 14.2s | 369s | 12101 (-) | 0/2 |
| inkling-gguf3:64k@b13649-card10-iq3-effort09 | on | 30,208 | 2,234 | 70 | 65 | 65 | 13.5s | 235s | 15488 (-) | 2/2 |
| inkling-gguf:64k@b13649-card10 | off | 30,203 | 2,129 | 72 | 61 | 61 | 14.2s | 100s | 6144 (-) | 0/3 |
| inkling-gguf:64k@b13649-card10 | on | 30,206 | 2,125 | 67 | 63 | 63 | 14.2s | 267s | 16743 (-) | 3/3 |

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
| stq25:long@v0.11.0-spec32 | 32,972 | 6,182 | 6,248 | 5.3s |
| stq25:long@v0.11.0-spec32 | 135,186 | 6,473 | 6,502 | 20.9s |
| stq25:long@v0.11.0-tight-4k-r1024 | 32,970 | 6,257 | 6,298 | 5.3s |
| stq25:long@v0.11.0-tight-4k-r1024 | prefill_128k | failed: ConnectionResetError: [WinError 10054] An existing connection was forcibly closed by the remote host | | |
| stq25:long@v0.11.0-tight-2k-r1536 | 32,971 | 3,953 | 3,974 | 8.3s |
| stq25:long@v0.11.0-tight-2k-r1536 | prefill_128k | failed: ConnectionResetError: [WinError 10054] An existing connection was forcibly closed by the remote host | | |
| inkling:long@v0.11.0-inkling | 25,876 | 7,858 | 8,031 | 3.3s |
| inkling:long@v0.11.0-inkling | 106,455 | 6,568 | 6,623 | 16.2s |
| muse25:long@v0.11.0-muse25 | 26,013 | 2,604 | 2,620 | 10.0s |
| muse25:long@v0.11.0-muse25 | 106,591 | 2,127 | 2,132 | 50.1s |
| muse3:long@v0.11.0-muse3 | 26,011 | 2,639 | 2,659 | 9.9s |
| muse3:long@v0.11.0-muse3 | 106,593 | 2,155 | 2,159 | 49.5s |
| stq25:long@v0.11.0-spec32-2 | 32,970 | 6,372 | 6,427 | 5.2s |
| stq25:long@v0.11.0-spec32-2 | 135,185 | 6,752 | 6,780 | 20.0s |
| stq25:long@v0.11.0-spec32-3 | 32,972 | 6,249 | 6,285 | 5.3s |
| stq25:long@v0.11.0-spec32-3 | 135,185 | 6,817 | 6,844 | 19.8s |
| stq25:long@v0.11.0-tight-2k-r1024 | 32,972 | 4,027 | 4,047 | 8.2s |
| stq25:long@v0.11.0-tight-2k-r1024 | 135,185 | 4,176 | 4,186 | 32.4s |
| stq25:max@v0.11.0-long360-1 | 135,184 | 6,666 | 6,689 | 20.3s |
| stq25:max@v0.11.0-long360-1 | 345,551 | 6,345 | 6,364 | 54.5s |
| stq25:max@v0.11.0-long360-2 | 135,184 | 6,744 | 6,761 | 20.0s |
| stq25:max@v0.11.0-long360-2 | 345,553 | 6,350 | 6,368 | 54.4s |
| stq25:long@v0.11.0-floor-17.7 | 32,971 | 4,135 | 4,149 | 8.0s |
| stq25:long@v0.11.0-floor-17.7 | prefill_128k | failed: ConnectionResetError: [WinError 10054] An existing connection was forcibly closed by the remote host | | |
| inkling-gguf:64k@b13649-card10-effort09 | 25,877 | 2,394 | 2,409 | 10.8s |
| inkling-gguf:64k@b13649-card10-effort09 | 48,217 | 2,258 | 2,268 | 21.4s |
| inkling-gguf3:64k@b13649-card10-iq3-effort09 | 25,877 | 2,466 | 2,488 | 10.5s |
| inkling-gguf3:64k@b13649-card10-iq3-effort09 | 48,218 | 2,323 | 2,333 | 20.8s |
| inkling-gguf:64k@b13649-card10 | 25,875 | 2,390 | 2,410 | 10.8s |
| inkling-gguf:64k@b13649-card10 | 48,217 | 2,252 | 2,264 | 21.4s |

Long context (reasoning off): read the prompt, then copy out 60 of its records from 10%, 50% and 90% of the way in. Recall = share of those 60 lines written word for word.

| Config | Prompt tokens | read tok/s | TTFT | write tok/s (client) | server | drafts accepted | tokens | recall (median) | each run | by place, all runs (10% / 50% / 90%) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| stq25:long@v0.11.0-recall | 135,278 | 6,955 | 19.4s | 804 | 797 | 89% | 1561 | 100% | 100% 98% 73% 100% 100% 100% 100% 100% 97% 100% | 100% / 91% / 99% |
| stq25:max@v0.11.0-long360-recall | 272,193 | 6,579 | 41.4s | 750 | 742 | 90% | 1582 | 97% | 67% 63% 100% 97% 98% | 95% / 60% / 100% |
| stq25:max@v0.11.0-long360-recall | 345,581 | 6,520 | 53.0s | 679 | 675 | 90% | 1597 | 67% | 97% 83% 67% 67% 65% | 76% / 51% / 100% |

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
| stq25:long@v0.11.0-evals-on | on | math500 | 497/500 | 99.4% | 722 | 491 | 407 (164) | 0 | 0 |
| stq25:long@v0.11.0-evals-on | on | aime25 | 24/30 | 80.0% | 594 | 543 | 3102 (2384) | 0 | 0 |
| inkling:long@v0.11.0-inkling | off | math500 | 49/50 | 98.0% | 292 | 266 | 470 (388) | 0 | 0 |
| inkling:long@v0.11.0-inkling | off | humaneval | 47/50 | 94.0% | 319 | 256 | 440 (266) | 1 | 0 |
| inkling:long@v0.11.0-inkling | on | math500 | 50/50 | 100.0% | 278 | 264 | 622 (484) | 0 | 0 |
| inkling:long@v0.11.0-inkling | on | humaneval | 50/50 | 100.0% | 298 | 245 | 625 (419) | 0 | 0 |
| muse25:long@v0.11.0-muse25 | off | math500 | 48/50 | 96.0% | 407 | 256 | 222 (132) | 0 | 0 |
| muse25:long@v0.11.0-muse25 | off | humaneval | 49/50 | 98.0% | 411 | 247 | 238 (79) | 0 | 0 |
| muse25:long@v0.11.0-muse25 | on | math500 | 50/50 | 100.0% | 281 | 233 | 752 (689) | 0 | 0 |
| muse25:long@v0.11.0-muse25 | on | humaneval | 49/50 | 98.0% | 270 | 202 | 1116 (916) | 0 | 0 |
| muse3:long@v0.11.0-muse3 | off | math500 | 48/50 | 96.0% | 72 | 66 | 228 (126) | 0 | 0 |
| muse3:long@v0.11.0-muse3 | off | humaneval | 50/50 | 100.0% | 71 | 65 | 232 (71) | 0 | 0 |
| muse3:long@v0.11.0-muse3 | on | math500 | 49/50 | 98.0% | 70 | 68 | 802 (736) | 0 | 0 |
| muse3:long@v0.11.0-muse3 | on | humaneval | 50/50 | 100.0% | 70 | 68 | 878 (721) | 0 | 0 |
| stq25:long@v0.11.0-aime-on-2 | on | aime25 | 26/30 | 86.7% | 600 | 546 | 3882 (3162) | 0 | 0 |
| stq25:long@v0.11.0-aime-on-3 | on | aime25 | 28/30 | 93.3% | 606 | 546 | 2422 (1790) | 0 | 0 |
