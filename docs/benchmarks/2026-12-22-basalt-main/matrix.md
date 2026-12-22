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
| nvfp4:long@431e079-daily-1 | off | 609 | 573 | 6/6 | **no**: lookup table (26 KiB/token) |
| nvfp4:long@431e079-daily-1 | on | 496 | 472 | 6/6 | **no**: lookup table (26 KiB/token) |
| nvfp4:long@v0.10.0-daily-1 | off | 568 | 540 | 6/6 | **no**: lookup table (27 KiB/token) |
| nvfp4:long@v0.10.0-daily-1 | on | 416 | 405 | 6/6 | **no**: lookup table (27 KiB/token) |
| nvfp4:long@431e079-daily-2 | off | 626 | 586 | 6/6 | **no**: lookup table (31 KiB/token) |
| nvfp4:long@431e079-daily-2 | on | 466 | 450 | 6/6 | **no**: lookup table (31 KiB/token) |
| nvfp4:long@v0.10.0-daily-2 | off | 575 | 546 | 6/6 | **no**: lookup table (30 KiB/token) |
| nvfp4:long@v0.10.0-daily-2 | on | 418 | 410 | 6/6 | **no**: lookup table (30 KiB/token) |
| nvfp4:long@v0.10.0-reserve2304-1 | off | 575 | 547 | 6/6 | **no**: lookup table (30 KiB/token) |
| nvfp4:long@v0.10.0-reserve2304-1 | on | 424 | 405 | 6/6 | **no**: lookup table (30 KiB/token) |
| nvfp4:long@v0.10.0-reserve2048-3 | off | 572 | 541 | 6/6 | **no**: lookup table (29 KiB/token) |
| nvfp4:long@v0.10.0-reserve2048-3 | on | 447 | 436 | 6/6 | **no**: lookup table (29 KiB/token) |
| nvfp4:long@v0.10.0-reserve2304-2 | off | 573 | 543 | 6/6 | **no**: lookup table (29 KiB/token) |
| nvfp4:long@v0.10.0-reserve2304-2 | on | 411 | 399 | 6/6 | **no**: lookup table (29 KiB/token) |
| nvfp4:long@v0.10.0-budget11.5-1 | off | 531 | 503 | 6/6 | **no**: lookup table (31 KiB/token) |
| nvfp4:long@v0.10.0-budget11.5-1 | on | 397 | 386 | 6/6 | **no**: lookup table (31 KiB/token) |
| nvfp4:long@v0.10.0-reserve2048-4 | off | 513 | 490 | 6/6 | **no**: lookup table (32 KiB/token) |
| nvfp4:long@v0.10.0-reserve2048-4 | on | 373 | 357 | 6/6 | **no**: lookup table (32 KiB/token) |
| nvfp4:long@v0.10.0-budget11.5-2 | off | 554 | 526 | 6/6 | **no**: lookup table (31 KiB/token) |
| nvfp4:long@v0.10.0-budget11.5-2 | on | 430 | 420 | 6/6 | **no**: lookup table (31 KiB/token) |
| nvfp4:long@v0.10.0-reserve2048-5 | off | 531 | 505 | 6/6 | **no**: lookup table (29 KiB/token) |
| nvfp4:long@v0.10.0-reserve2048-5 | on | 441 | 408 | 6/6 | **no**: lookup table (29 KiB/token) |
| nvfp4:long@v0.10.0-budget11.5-3 | off | 583 | 555 | 6/6 | **no**: lookup table (30 KiB/token) |
| nvfp4:long@v0.10.0-budget11.5-3 | on | 475 | 449 | 6/6 | **no**: lookup table (30 KiB/token) |
| llamacpp:h2h@b13633-lazyoff-cr0-ram21-1 | off | 90 | 85 | 6/6 | **no**: paging (0 KiB/token) |
| llamacpp:h2h@b13633-lazyoff-cr0-ram21-1 | on | 74 | 71 | 6/6 | **no**: paging (0 KiB/token) |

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
| nvfp4:long@431e079-daily-1 | off | 282 | 533 | 663 | 920 | 572 | 2887 (0) | 5s | 2/3 | 94 / 223 |
| nvfp4:long@431e079-daily-1 | on | 284 | 418 | 562 | 818 | 416 | 3941 (2322) | 10s | 3/3 | 95 / 218 |
| nvfp4:long@v0.10.0-daily-1 | off | 274 | 496 | 583 | 907 | 542 | 2472 (0) | 5s | 3/3 | 93 / 212 |
| nvfp4:long@v0.10.0-daily-1 | on | 276 | 359 | 470 | 530 | 424 | 2427 (530) | 6s | 3/3 | 94 / 215 |
| nvfp4:long@431e079-daily-2 | off | 286 | 560 | 674 | 929 | 623 | 2300 (0) | 4s | 3/3 | 94 / 208 |
| nvfp4:long@431e079-daily-2 | on | 286 | 390 | 598 | 582 | 455 | 3783 (2263) | 8s | 3/3 | 94 / 214 |
| nvfp4:long@v0.10.0-daily-2 | off | 279 | 523 | 638 | 884 | 527 | 2404 (0) | 5s | 3/3 | 92 / 209 |
| nvfp4:long@v0.10.0-daily-2 | on | 288 | 345 | 452 | 583 | 411 | 6761 (5126) | 17s | 3/3 | 94 / 215 |
| nvfp4:long@v0.10.0-reserve2304-1 | off | 279 | 521 | 636 | 885 | 529 | 2404 (0) | 5s | 3/3 | 91 / 206 |
| nvfp4:long@v0.10.0-reserve2304-1 | on | 278 | 386 | 528 | 547 | 363 | 5351 (3607) | 15s | 3/3 | 95 / 223 |
| nvfp4:long@v0.10.0-reserve2048-3 | off | 279 | 501 | 625 | 880 | 547 | 2226 (0) | 4s | 3/3 | 91 / 212 |
| nvfp4:long@v0.10.0-reserve2048-3 | on | 280 | 368 | 506 | 655 | 422 | 3853 (2311) | 10s | 3/3 | 93 / 215 |
| nvfp4:long@v0.10.0-reserve2304-2 | off | 276 | 491 | 629 | 877 | 540 | 2226 (0) | 4s | 3/3 | 90 / 210 |
| nvfp4:long@v0.10.0-reserve2304-2 | on | 274 | 378 | 469 | 483 | 413 | 4571 (2828) | 10s | 3/3 | 94 / 215 |
| nvfp4:long@v0.10.0-budget11.5-1 | off | 241 | 471 | 575 | 838 | 490 | 2309 (0) | 5s | 3/3 | 92 / 210 |
| nvfp4:long@v0.10.0-budget11.5-1 | on | 262 | 373 | 430 | 531 | 390 | 2749 (1089) | 7s | 3/3 | 95 / 209 |
| nvfp4:long@v0.10.0-reserve2048-4 | off | 253 | 465 | 553 | 795 | 477 | 2682 (0) | 6s | 3/3 | 94 / 197 |
| nvfp4:long@v0.10.0-reserve2048-4 | on | 239 | 332 | 392 | 547 | 335 | 4795 (3441) | 15s | 3/3 | 95 / 210 |
| nvfp4:long@v0.10.0-budget11.5-2 | off | 257 | 510 | 571 | 794 | 539 | 2615 (0) | 5s | 3/3 | 92 / 212 |
| nvfp4:long@v0.10.0-budget11.5-2 | on | 283 | 358 | 480 | 659 | 387 | 4271 (2716) | 11s | 3/3 | 96 / 218 |
| nvfp4:long@v0.10.0-reserve2048-5 | off | 250 | 416 | 609 | 809 | 494 | 2094 (0) | 4s | 3/3 | 88 / 205 |
| nvfp4:long@v0.10.0-reserve2048-5 | on | 268 | 362 | 503 | 670 | 396 | 4281 (2660) | 11s | 3/3 | 93 / 209 |
| nvfp4:long@v0.10.0-budget11.5-3 | off | 279 | 513 | 625 | 879 | 564 | 2497 (0) | 5s | 3/3 | 93 / 219 |
| nvfp4:long@v0.10.0-budget11.5-3 | on | 287 | 366 | 557 | 759 | 439 | 4738 (3178) | 10s | 3/3 | 95 / 219 |
| llamacpp:h2h@b13633-lazyoff-cr0-ram21-1 | off | 58 | 92 | 98 | 103 | 94 | 1960 (-) | 21s | 3/3 | 54 / 139 |
| llamacpp:h2h@b13633-lazyoff-cr0-ram21-1 | on | 47 | 62 | 74 | 95 | 74 | 6124 (-) | 83s | 3/3 | 54 / 140 |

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
| nvfp4:long@431e079-daily-1 | off | 23,399 | 21,253 | 680 | 571 | 571 | 1.1s | 7s | 3877 (0) | 3/3 |
| nvfp4:long@431e079-daily-1 | on | 23,400 | 20,848 | 480 | 457 | 202 | 1.1s | 23s | 10975 (6265) | 3/3 |
| nvfp4:long@v0.10.0-daily-1 | off | 23,399 | 20,964 | 607 | 511 | 511 | 1.1s | 7s | 3535 (0) | 3/3 |
| nvfp4:long@v0.10.0-daily-1 | on | 23,400 | 20,575 | 438 | 416 | 180 | 1.1s | 22s | 9164 (5170) | 3/3 |
| nvfp4:long@431e079-daily-2 | off | 23,400 | 21,441 | 683 | 559 | 559 | 1.1s | 6s | 3292 (0) | 3/3 |
| nvfp4:long@431e079-daily-2 | on | 23,398 | 21,799 | 488 | 458 | 220 | 1.1s | 17s | 7778 (4098) | 3/3 |
| nvfp4:long@v0.10.0-daily-2 | off | 23,399 | 20,737 | 600 | 500 | 500 | 1.1s | 7s | 3651 (0) | 3/3 |
| nvfp4:long@v0.10.0-daily-2 | on | 23,399 | 20,732 | 427 | 408 | 173 | 1.1s | 25s | 10061 (5798) | 3/3 |
| nvfp4:long@v0.10.0-reserve2304-1 | off | 23,399 | 21,066 | 600 | 510 | 510 | 1.1s | 7s | 3710 (0) | 3/3 |
| nvfp4:long@v0.10.0-reserve2304-1 | on | 23,399 | 20,927 | 446 | 426 | 148 | 1.1s | 24s | 10628 (7145) | 3/3 |
| nvfp4:long@v0.10.0-reserve2048-3 | off | 23,400 | 21,219 | 597 | 499 | 499 | 1.1s | 7s | 3354 (0) | 3/3 |
| nvfp4:long@v0.10.0-reserve2048-3 | on | 23,399 | 21,079 | 449 | 432 | 168 | 1.1s | 23s | 9481 (5661) | 3/3 |
| nvfp4:long@v0.10.0-reserve2304-2 | off | 23,401 | 21,071 | 627 | 528 | 528 | 1.1s | 7s | 3643 (0) | 3/3 |
| nvfp4:long@v0.10.0-reserve2304-2 | on | 23,398 | 20,872 | 447 | 424 | 153 | 1.1s | 25s | 9365 (5727) | 2/3 |
| nvfp4:long@v0.10.0-budget11.5-1 | off | 23,400 | 19,441 | 567 | 473 | 473 | 1.2s | 7s | 3446 (0) | 3/3 |
| nvfp4:long@v0.10.0-budget11.5-1 | on | 23,400 | 19,562 | 398 | 376 | 169 | 1.2s | 21s | 7949 (4379) | 3/3 |
| nvfp4:long@v0.10.0-reserve2048-4 | off | 23,402 | 18,629 | 535 | 448 | 448 | 1.3s | 8s | 3409 (0) | 3/3 |
| nvfp4:long@v0.10.0-reserve2048-4 | on | 23,399 | 19,259 | 392 | 366 | 157 | 1.2s | 18s | 7097 (3509) | 3/3 |
| nvfp4:long@v0.10.0-budget11.5-2 | off | 23,400 | 21,855 | 654 | 542 | 542 | 1.1s | 6s | 3630 (0) | 3/3 |
| nvfp4:long@v0.10.0-budget11.5-2 | on | 23,400 | 20,151 | 415 | 398 | 131 | 1.2s | 29s | 11668 (8054) | 3/3 |
| nvfp4:long@v0.10.0-reserve2048-5 | off | 23,401 | 20,994 | 607 | 518 | 518 | 1.1s | 8s | 3832 (0) | 3/3 |
| nvfp4:long@v0.10.0-reserve2048-5 | on | 23,400 | 20,717 | 445 | 422 | 193 | 1.1s | 20s | 8374 (4236) | 3/3 |
| nvfp4:long@v0.10.0-budget11.5-3 | off | 23,400 | 21,940 | 639 | 545 | 545 | 1.1s | 7s | 3700 (0) | 3/3 |
| nvfp4:long@v0.10.0-budget11.5-3 | on | 23,399 | 21,546 | 444 | 422 | 191 | 1.1s | 22s | 9034 (5103) | 3/3 |
| llamacpp:h2h@b13633-lazyoff-cr0-ram21-1 | off | 23,401 | 1,843 | 96 | 70 | 70 | 12.7s | 47s | 3269 (-) | 3/3 |
| llamacpp:h2h@b13633-lazyoff-cr0-ram21-1 | on | 23,400 | 1,707 | 90 | 80 | 80 | 13.7s | 133s | 10150 (-) | 3/3 |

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
| nvfp4:long@431e079-daily-1 | 32,972 | 21,861 | 22,414 | 1.5s |
| nvfp4:long@431e079-daily-1 | 135,186 | 22,519 | 22,886 | 6.0s |
| nvfp4:long@v0.10.0-daily-1 | 32,970 | 21,114 | 21,742 | 1.6s |
| nvfp4:long@v0.10.0-daily-1 | 135,184 | 21,638 | 21,916 | 6.2s |
| nvfp4:long@431e079-daily-2 | 32,971 | 21,956 | 22,697 | 1.5s |
| nvfp4:long@431e079-daily-2 | 135,185 | 22,642 | 22,987 | 6.0s |
| nvfp4:long@v0.10.0-daily-2 | 32,972 | 21,458 | 22,049 | 1.5s |
| nvfp4:long@v0.10.0-daily-2 | 135,184 | 21,657 | 21,955 | 6.2s |
| nvfp4:long@v0.10.0-reserve2304-1 | 32,971 | 21,467 | 22,152 | 1.5s |
| nvfp4:long@v0.10.0-reserve2304-1 | 135,186 | 21,676 | 21,980 | 6.2s |
| nvfp4:long@v0.10.0-reserve2048-3 | 32,969 | 21,487 | 22,190 | 1.5s |
| nvfp4:long@v0.10.0-reserve2048-3 | 135,186 | 21,771 | 22,067 | 6.2s |
| nvfp4:long@v0.10.0-reserve2304-2 | 32,971 | 21,690 | 22,212 | 1.5s |
| nvfp4:long@v0.10.0-reserve2304-2 | 135,184 | 21,803 | 22,094 | 6.2s |
| nvfp4:max@v0.10.0-million | 135,185 | 22,449 | 22,624 | 6.0s |
| nvfp4:max@v0.10.0-million | 555,536 | 16,591 | 16,721 | 33.5s |
| nvfp4:max@v0.10.0-million | prefill_927k | failed: RuntimeError: server error: {'type': 'server_error', 'message': 'RAM low (1608 MiB free < 2048 MiB guard): request stopped; other programs took 2504 MiB since the engine was ready'} | | |
| nvfp4:max@v0.8.0-million | 135,186 | 20,615 | 20,769 | 6.6s |
| nvfp4:max@v0.8.0-million | 555,537 | 15,605 | 15,730 | 35.6s |
| nvfp4:max@v0.8.0-million | 1,015,621 | 11,488 | 11,551 | 88.4s |
| nvfp4:long@v0.10.0-budget11.5-1 | 32,970 | 18,999 | 19,701 | 1.7s |
| nvfp4:long@v0.10.0-budget11.5-1 | 135,186 | 20,116 | 20,409 | 6.7s |
| nvfp4:long@v0.10.0-reserve2048-4 | 32,968 | 17,569 | 17,951 | 1.9s |
| nvfp4:long@v0.10.0-reserve2048-4 | 135,185 | 17,565 | 17,768 | 7.7s |
| nvfp4:long@v0.10.0-budget11.5-2 | 32,970 | 20,545 | 21,187 | 1.6s |
| nvfp4:long@v0.10.0-budget11.5-2 | 135,183 | 20,339 | 20,666 | 6.7s |
| nvfp4:long@v0.10.0-reserve2048-5 | 32,971 | 21,497 | 22,108 | 1.5s |
| nvfp4:long@v0.10.0-reserve2048-5 | 135,185 | 21,807 | 22,061 | 6.2s |
| nvfp4:long@v0.10.0-budget11.5-3 | 32,971 | 22,190 | 22,988 | 1.5s |
| nvfp4:long@v0.10.0-budget11.5-3 | 135,185 | 22,000 | 22,378 | 6.1s |
| nvfp4:max@v0.10.0-million-budget10 | 135,185 | 22,027 | 22,206 | 6.1s |
| nvfp4:max@v0.10.0-million-budget10 | 555,537 | 16,832 | 16,955 | 33.0s |
| nvfp4:max@v0.10.0-million-budget10 | 1,015,621 | 10,341 | 10,382 | 98.2s |
| nvfp4:max@v0.10.0-million-2 | 135,185 | 22,294 | 22,518 | 6.1s |
| nvfp4:max@v0.10.0-million-2 | 555,536 | 17,381 | 17,510 | 32.0s |
| nvfp4:max@v0.10.0-million-2 | 1,015,621 | 11,084 | 11,127 | 91.6s |
| llamacpp:h2h@b13633-lazyoff-cr0-ram21-1 | 32,970 | 2,195 | 2,196 | 15.0s |
| llamacpp:h2h@b13633-lazyoff-cr0-ram21-1 | 62,350 | 2,184 | 2,186 | 28.6s |

Long context (reasoning off): read the prompt, then copy out 60 of its records from 10%, 50% and 90% of the way in. Recall = share of those 60 lines written word for word.

| Config | Prompt tokens | read tok/s | TTFT | write tok/s (client) | server | drafts accepted | tokens | recall (median) | each run | by place, all runs (10% / 50% / 90%) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| nvfp4:max@v0.8.0-million | 555,529 | 14,680 | 37.8s | 459 | 454 | 87% | 1563 | 66% | 33% 98% | 48% / 50% / 100% |
| nvfp4:max@v0.10.0-million-budget10 | 555,715 | 16,533 | 33.6s | 550 | 542 | 90% | 1565 | 48% | 30% 65% | 92% / 0% / 50% |
| nvfp4:max@v0.10.0-million-2 | 555,595 | 16,500 | 33.8s | 623 | 616 | 92% | 1564 | 62% | 63% 62% | 48% / 90% / 50% |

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
| nvfp4:long@431e079-daily-1 | off | math500 | 45/50 | 90.0% | 670 | 490 | 227 (0) | 1 | 0 |
| nvfp4:long@431e079-daily-1 | off | humaneval | 49/50 | 98.0% | 868 | 361 | 148 (0) | 0 | 0 |
| nvfp4:long@431e079-daily-1 | on | math500 | 50/50 | 100.0% | 676 | 520 | 344 (122) | 0 | 0 |
| nvfp4:long@431e079-daily-1 | on | humaneval | 49/50 | 98.0% | 729 | 425 | 188 (12) | 0 | 0 |
| nvfp4:long@v0.10.0-daily-1 | off | math500 | 46/50 | 92.0% | 579 | 458 | 238 (0) | 0 | 0 |
| nvfp4:long@v0.10.0-daily-1 | off | humaneval | 49/50 | 98.0% | 783 | 345 | 144 (0) | 0 | 0 |
| nvfp4:long@v0.10.0-daily-1 | on | math500 | 50/50 | 100.0% | 631 | 480 | 380 (145) | 0 | 0 |
| nvfp4:long@v0.10.0-daily-1 | on | humaneval | 49/50 | 98.0% | 644 | 383 | 180 (11) | 0 | 0 |
