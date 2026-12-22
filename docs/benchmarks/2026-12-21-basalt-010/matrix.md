Overall speed: the mean over the six tasks (prose, code, JSON, edit, game, agent) of each task's median write tok/s and total tok/s (output tokens / the whole request, reading included). Configs that ran fewer tasks are left out. "lookup table" fails even at 0 KiB: the engine reads its n-gram table from the SSD as started, and llama.cpp's reads of its mapped table never reach its counters (BIBLE B-341).

| Config | Reasoning | average write tok/s | average total tok/s | tasks | no SSD (reads per token in tests: files + page faults) |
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
| flyx:h2h@v0.4.1 | off | 118 | 101 | 6/6 | **no**: paging (0 KiB/token) |
| flyx:h2h@v0.4.1 | on | 90 | 76 | 6/6 | **no**: paging (0 KiB/token) |
| l0xre:h2h@v0.1.8.2 | off | 92 | 87 | 6/6 | **no**: lookup table (0 KiB/token) |
| l0xre:h2h@v0.1.8.2 | on | 79 | 77 | 6/6 | **no**: lookup table (0 KiB/token) |
| llamacpp:h2h@b13569 | off | 108 | 99 | 6/6 | **no**: lookup table (0 KiB/token) |
| llamacpp:h2h@b13569 | on | 103 | 99 | 6/6 | **no**: lookup table (0 KiB/token) |
| betelgeuse:h2h@c4a4d2f-lazyoff | off | 163 | 155 | 6/6 | **no**: paging (0 KiB/token) |
| betelgeuse:h2h@c4a4d2f-lazyoff | on | 123 | 120 | 6/6 | **no**: paging (0 KiB/token) |
| inkling:long@v0.10.0 | off | 236 | 227 | 6/6 | yes (0 KiB/token) |
| inkling:long@v0.10.0 | on | 239 | 234 | 6/6 | yes (0 KiB/token) |
| muse3:long@f4f4a07 | off | 69 | 65 | 6/6 | yes (0 KiB/token) |
| muse3:long@f4f4a07 | on | 68 | 66 | 6/6 | yes (0 KiB/token) |
| muse25:long@f4f4a07 | off | 297 | 258 | 6/6 | yes (0 KiB/token) |
| muse25:long@f4f4a07 | on | 209 | 201 | 6/6 | yes (0 KiB/token) |
| nvfp4:long@v0.10.0-vram8.5 | off | 258 | 241 | 6/6 | **no**: weights (788 KiB/token) |
| nvfp4:long@v0.10.0-vram8.5 | on | 210 | 197 | 6/6 | **no**: weights (788 KiB/token) |
| stq4:long@v0.10.0-vram8.5 | off | 294 | 279 | 6/6 | **no**: weights (77 KiB/token) |
| stq4:long@v0.10.0-vram8.5 | on | 216 | 205 | 6/6 | **no**: weights (77 KiB/token) |
| stq25:long@v0.10.0-vram8.5 | off | 242 | 227 | 6/6 | **no**: weights (1238 KiB/token) |
| stq25:long@v0.10.0-vram8.5 | on | 180 | 171 | 6/6 | **no**: weights (1238 KiB/token) |
| stq4:long@v0.10.0-ram7 | off | 355 | 327 | 6/6 | **no**: weights (2078 KiB/token) |
| stq4:long@v0.10.0-ram7 | on | 270 | 257 | 6/6 | **no**: weights (2078 KiB/token) |
| muse3:long@f4f4a07-ram7 | off | 69 | 66 | 6/6 | yes (0 KiB/token) |
| muse3:long@f4f4a07-ram7 | on | 68 | 67 | 6/6 | yes (0 KiB/token) |
| stq4:long@v0.10.0-vram8.5-ram7 | off | 60 | 57 | 6/6 | **no**: weights (4052 KiB/token) |
| stq4:long@v0.10.0-vram8.5-ram7 | on | 59 | 55 | 6/6 | **no**: weights (4052 KiB/token) |
| nvfp4:long@v0.10.0-pleram | off | 272 | 258 | 6/6 | **no**: weights (1776 KiB/token) |
| nvfp4:long@v0.10.0-pleram | on | 160 | 156 | 6/6 | **no**: weights (1776 KiB/token) |
| stq4:long@v0.10.0-pleram | off | 399 | 367 | 6/6 | **no**: weights (1016 KiB/token) |
| stq4:long@v0.10.0-pleram | on | 308 | 294 | 6/6 | **no**: weights (1016 KiB/token) |
| stq4:long@v0.10.0-1 | off | 487 | 442 | 6/6 | **no**: lookup table (30 KiB/token) |
| stq4:long@v0.10.0-1 | on | 378 | 368 | 6/6 | **no**: lookup table (30 KiB/token) |
| stq4:long@v0.10.0-2 | off | 470 | 432 | 6/6 | **no**: lookup table (30 KiB/token) |
| stq4:long@v0.10.0-2 | on | 369 | 340 | 6/6 | **no**: lookup table (30 KiB/token) |
| inkling:long@v0.10.0-vram8.5-small-ctx | off | 122 | 106 | 6/6 | yes (0 KiB/token) |
| inkling:long@v0.10.0-vram8.5-small-ctx | on | 111 | 110 | 6/6 | yes (0 KiB/token) |
| stq25:long@v0.10.0-ram-c4096 | off | 652 | 519 | 6/6 | yes (0 KiB/token) |
| stq25:long@v0.10.0-ram-c4096 | on | 498 | 464 | 6/6 | yes (0 KiB/token) |
| stq25:long@v0.10.0-ram-c2048 | off | 653 | 570 | 6/6 | **no**: weights (598 KiB/token) |
| stq25:long@v0.10.0-ram-c2048 | on | 504 | 419 | 6/6 | **no**: weights (598 KiB/token) |
| stq25:long@v0.10.0-ram-c2048-novision | off | 651 | 569 | 6/6 | yes (0 KiB/token) |
| stq25:long@v0.10.0-ram-c2048-novision | on | 507 | 459 | 6/6 | yes (0 KiB/token) |
| llamacpp:h2h@b13569-vram8.5-ncm32 | off | 91 | 85 | 6/6 | **no**: paging (0 KiB/token) |
| llamacpp:h2h@b13569-vram8.5-ncm32 | on | 73 | 70 | 6/6 | **no**: paging (0 KiB/token) |
| l0xre:h2h@v0.1.8.2-vram8.5-ncm32 | off | 70 | 67 | 6/6 | **no**: lookup table (1 KiB/token) |
| l0xre:h2h@v0.1.8.2-vram8.5-ncm32 | on | 61 | 59 | 6/6 | **no**: lookup table (1 KiB/token) |
| flyx:h2h@v0.4.1-2 | off | 129 | 115 | 6/6 | not measured |
| rstrata:h2h@v1.8.8 | off | 147 | 140 | 6/6 | **no**: paging (0 KiB/token) |
| rstrata:h2h@v1.8.8 | on | 130 | 126 | 6/6 | **no**: paging (0 KiB/token) |
| rstrata:h2h@v1.8.7 | off | 151 | 143 | 6/6 | **no**: lookup table (0 KiB/token) |
| rstrata:h2h@v1.8.7 | on | 135 | 132 | 6/6 | **no**: lookup table (0 KiB/token) |
| rstrata:h2h@v1.8.5 | off | 151 | 144 | 6/6 | **no**: lookup table (0 KiB/token) |
| rstrata:h2h@v1.8.5 | on | 134 | 130 | 6/6 | **no**: lookup table (0 KiB/token) |
| flyx:h2h@v0.4.2 | off | 119 | 109 | 6/6 | **no**: paging (0 KiB/token) |
| strata:long@v0.2.37 | off | 107 | 106 | 6/6 | **no**: unexplained reads (29 KiB/token) |
| strata:long@v0.2.37 | on | 100 | 99 | 6/6 | **no**: unexplained reads (29 KiB/token) |
| l0xre:h2h@v0.1.8.2-faults | off | 94 | 89 | 6/6 | **no**: lookup table (28 KiB/token) |
| l0xre:h2h@v0.1.8.2-faults | on | 77 | 74 | 6/6 | **no**: lookup table (28 KiB/token) |
| llamacpp:h2h@b13569-faults | off | 119 | 110 | 6/6 | **no**: lookup table (0 KiB/token) |
| llamacpp:h2h@b13569-faults | on | 96 | 94 | 6/6 | **no**: lookup table (0 KiB/token) |
| l0xre:h2h@v0.1.8.2-vram8.5-ncm32-faults | off | 70 | 66 | 6/6 | **no**: lookup table (30 KiB/token) |
| l0xre:h2h@v0.1.8.2-vram8.5-ncm32-faults | on | 60 | 58 | 6/6 | **no**: lookup table (30 KiB/token) |
| llamacpp:h2h@b13569-cold | off | 113 | 105 | 6/6 | **no**: lookup table (0 KiB/token) |
| llamacpp:h2h@b13569-cold | on | 94 | 91 | 6/6 | **no**: lookup table (0 KiB/token) |
| llamacpp:h2h@b13569-lazyoff | off | 118 | 110 | 6/6 | **no**: paging (0 KiB/token) |
| llamacpp:h2h@b13569-lazyoff | on | 95 | 92 | 6/6 | **no**: paging (0 KiB/token) |
| l0xre:h2h@v0.1.8.2-lazyoff | off | 103 | 98 | 6/6 | yes (1 KiB/token) |
| l0xre:h2h@v0.1.8.2-lazyoff | on | 87 | 85 | 6/6 | yes (1 KiB/token) |
| llamacpp:h2h@b13569-cold2 | off | 117 | 110 | 6/6 | **no**: lookup table (0 KiB/token) |
| llamacpp:h2h@b13569-cold2 | on | 96 | 91 | 6/6 | **no**: lookup table (0 KiB/token) |
| llamacpp:h2h@b13569-lazyoff-cr0 | off | 116 | 108 | 6/6 | yes (0 KiB/token) |
| llamacpp:h2h@b13569-lazyoff-cr0 | on | 99 | 96 | 6/6 | yes (0 KiB/token) |
| l0xre:h2h@v0.1.8.2-lazyoff-ram21 | off | 100 | 94 | 6/6 | **no**: paging (1 KiB/token) |
| l0xre:h2h@v0.1.8.2-lazyoff-ram21 | on | 88 | 86 | 6/6 | **no**: paging (1 KiB/token) |
| llamacpp:h2h@b13569-lazyoff-cr0-ram21 | off | 118 | 111 | 6/6 | yes (0 KiB/token) |
| llamacpp:h2h@b13569-lazyoff-cr0-ram21 | on | 99 | 94 | 6/6 | yes (0 KiB/token) |
| rstrata:h2h@v1.8.7-probe | off | 153 | 145 | 6/6 | **no**: lookup table (20 KiB/token) |
| rstrata:h2h@v1.8.7-probe | on | 140 | 136 | 6/6 | **no**: lookup table (20 KiB/token) |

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
| flyx:h2h@v0.4.1 | off | 90 | 100 | 120 | 167 | 113 | 2161 (-) | 20s | 3/3 | 59 / 108 |
| flyx:h2h@v0.4.1 | on | 57 | 76 | 92 | 114 | 106 | 4382 (-) | 47s | 3/3 | 58 / 108 |
| l0xre:h2h@v0.1.8.2 | off | 44 | 95 | 86 | 121 | 99 | 2370 (0) | 24s | 3/3 | 30 / 101 |
| l0xre:h2h@v0.1.8.2 | on | 48 | 67 | 95 | 101 | 75 | 3740 (1973) | 47s | 3/3 | 29 / 101 |
| llamacpp:h2h@b13569 | off | 68 | 108 | 108 | 126 | 109 | 1960 (-) | 18s | 3/3 | 39 / 107 |
| llamacpp:h2h@b13569 | on | 69 | 90 | 115 | 127 | 108 | 2784 (-) | 26s | 3/3 | 37 / 112 |
| betelgeuse:h2h@c4a4d2f-lazyoff | off | 90 | 132 | 160 | 252 | 166 | 2287 (-) | 14s | 3/3 | 70 / 125 |
| betelgeuse:h2h@c4a4d2f-lazyoff | on | 97 | 107 | 111 | 169 | 127 | 3492 (-) | 28s | 3/3 | 70 / 130 |
| inkling:long@v0.10.0 | off | 166 | 233 | 266 | 252 | 239 | 5804 (4100) | 23s | 2/3 | 96 / 211 |
| inkling:long@v0.10.0 | on | 152 | 239 | 243 | 279 | 233 | 11521 (9913) | 50s | 3/3 | 97 / 225 |
| muse3:long@f4f4a07 | off | 70 | 69 | 69 | 69 | 68 | 2175 (178) | 32s | 3/3 | 98 / 337 |
| muse3:long@f4f4a07 | on | 69 | 68 | 69 | 68 | 67 | 9647 (8302) | 144s | 3/3 | 99 / 340 |
| muse25:long@f4f4a07 | off | 124 | 275 | 353 | 428 | 293 | 1898 (343) | 7s | 3/3 | 97 / 323 |
| muse25:long@f4f4a07 | on | 127 | 188 | 258 | 277 | 199 | 13452 (11718) | 64s | 3/3 | 98 / 337 |
| nvfp4:long@v0.10.0-vram8.5 | off | 185 | 218 | 265 | 418 | 220 | 2307 (0) | 11s | 3/3 | 92 / 123 |
| nvfp4:long@v0.10.0-vram8.5 | on | 155 | 200 | 198 | 281 | 194 | 5282 (3647) | 27s | 3/3 | 93 / 136 |
| stq4:long@v0.10.0-vram8.5 | off | 186 | 230 | 328 | 462 | 266 | 2010 (0) | 8s | 2/3 | 94 / 148 |
| stq4:long@v0.10.0-vram8.5 | on | 158 | 194 | 229 | 273 | 210 | 2844 (1222) | 14s | 3/3 | 94 / 152 |
| stq25:long@v0.10.0-vram8.5 | off | 197 | 177 | 280 | 408 | 174 | 2190 (0) | 14s | 3/3 | 94 / 117 |
| stq25:long@v0.10.0-vram8.5 | on | 136 | 151 | 188 | 241 | 160 | 11660 (9675) | 74s | 3/3 | 95 / 140 |
| stq4:long@v0.10.0-ram7 | off | 228 | 278 | 452 | 670 | 234 | 2131 (0) | 9s | 3/3 | 92 / 143 |
| stq4:long@v0.10.0-ram7 | on | 230 | 260 | 298 | 376 | 205 | 2768 (1281) | 14s | 3/3 | 93 / 154 |
| muse3:long@f4f4a07-ram7 | off | 70 | 70 | 70 | 69 | 69 | 2175 (178) | 32s | 3/3 | 98 / 339 |
| muse3:long@f4f4a07-ram7 | on | 69 | 69 | 69 | 69 | 67 | 10048 (8520) | 148s | 3/3 | 99 / 339 |
| stq4:long@v0.10.0-vram8.5-ram7 | off | 49 | 37 | 62 | 96 | 56 | 2310 (0) | 49s | 3/3 | 92 / 85 |
| stq4:long@v0.10.0-vram8.5-ram7 | on | 69 | 53 | 54 | 76 | 48 | 2637 (1169) | 59s | 2/3 | 93 / 89 |
| nvfp4:long@v0.10.0-pleram | off | 195 | 159 | 395 | 555 | 164 | 2333 (0) | 15s | 3/3 | 89 / 112 |
| nvfp4:long@v0.10.0-pleram | on | 155 | 144 | 154 | 228 | 127 | 4017 (2319) | 33s | 3/3 | 89 / 113 |
| stq4:long@v0.10.0-pleram | off | 230 | 356 | 458 | 624 | 337 | 2176 (0) | 6s | 3/3 | 92 / 186 |
| stq4:long@v0.10.0-pleram | on | 220 | 264 | 335 | 450 | 274 | 3326 (1919) | 13s | 3/3 | 94 / 192 |
| stq4:long@v0.10.0-1 | off | 235 | 409 | 534 | 752 | 439 | 2388 (0) | 5s | 3/3 | 93 / 216 |
| stq4:long@v0.10.0-1 | on | 252 | 315 | 451 | 481 | 361 | 9252 (7820) | 26s | 3/3 | 97 / 241 |
| stq4:long@v0.10.0-2 | off | 226 | 409 | 487 | 723 | 445 | 2234 (0) | 5s | 3/3 | 95 / 219 |
| stq4:long@v0.10.0-2 | on | 217 | 299 | 431 | 541 | 338 | 5507 (3724) | 15s | 3/3 | 96 / 223 |
| inkling:long@v0.10.0-vram8.5-small-ctx | off | 114 | 120 | 121 | 114 | 120 | 4788 (3144) | 40s | 3/3 | 96 / 128 |
| inkling:long@v0.10.0-vram8.5-small-ctx | on | 85 | 105 | 110 | 119 | 113 | 16581 (14893) | 140s | 3/3 | 98 / 130 |
| stq25:long@v0.10.0-ram-c4096 | off | 293 | 619 | 679 | 962 | 640 | 2157 (0) | 4s | 3/3 | 89 / 234 |
| stq25:long@v0.10.0-ram-c4096 | on | 303 | 406 | 626 | 717 | 450 | 5466 (3885) | 12s | 3/3 | 96 / 260 |
| stq25:long@v0.10.0-ram-c2048 | off | 293 | 621 | 678 | 972 | 635 | 2157 (0) | 3s | 3/3 | 94 / 252 |
| stq25:long@v0.10.0-ram-c2048 | on | 291 | 418 | 553 | 831 | 439 | 11149 (9205) | 25s | 3/3 | 96 / 264 |
| stq25:long@v0.10.0-ram-c2048-novision | off | 293 | 621 | 676 | 964 | 638 | 2157 (0) | 3s | 3/3 | 94 / 251 |
| stq25:long@v0.10.0-ram-c2048-novision | on | 298 | 404 | 615 | 791 | 432 | 14853 (12417) | 34s | 3/3 | 96 / 266 |
| llamacpp:h2h@b13569-vram8.5-ncm32 | off | 52 | 87 | 106 | 110 | 94 | 1919 (-) | 20s | 3/3 | 29 / 93 |
| llamacpp:h2h@b13569-vram8.5-ncm32 | on | 49 | 59 | 74 | 90 | 81 | 2940 (-) | 37s | 3/3 | 28 / 94 |
| l0xre:h2h@v0.1.8.2-vram8.5-ncm32 | off | 37 | 73 | 72 | 85 | 73 | 2542 (0) | 33s | 3/3 | 21 / 85 |
| l0xre:h2h@v0.1.8.2-vram8.5-ncm32 | on | 38 | 54 | 75 | 78 | 59 | 4768 (3268) | 82s | 3/3 | 21 / 86 |
| flyx:h2h@v0.4.1-2 | off | 97 | 101 | 132 | 191 | 124 | 2161 (-) | 18s | 3/3 | 58 / 109 |
| rstrata:h2h@v1.8.8 | off | 122 | 142 | 161 | 173 | 142 | 2095 (-) | 15s | 3/3 | 64 / 147 |
| rstrata:h2h@v1.8.8 | on | 112 | 121 | 139 | 145 | 128 | 4684 (-) | 36s | 3/3 | 68 / 151 |
| rstrata:h2h@v1.8.7 | off | 125 | 144 | 167 | 176 | 142 | 2095 (-) | 15s | 3/3 | 65 / 149 |
| rstrata:h2h@v1.8.7 | on | 112 | 129 | 132 | 163 | 133 | 4813 (-) | 36s | 3/3 | 68 / 155 |
| rstrata:h2h@v1.8.5 | off | 126 | 144 | 166 | 174 | 145 | 2095 (-) | 15s | 3/3 | 66 / 153 |
| rstrata:h2h@v1.8.5 | on | 120 | 135 | 135 | 143 | 130 | 3489 (-) | 27s | 3/3 | 68 / 154 |
| flyx:h2h@v0.4.2 | off | 85 | 104 | 132 | 143 | 131 | 2161 (-) | 17s | 3/3 | 59 / 113 |
| flyx:h2h@v0.4.2 | on | 68 | 82 | 96 | 103 | 101 | 4253 (-) | 40s | 3/3 | 61 / 115 |
| strata:long@v0.2.37 | off | 111 | 99 | 122 | 125 | 99 | 2089 (0) | 21s | 3/3 | 98 / 130 |
| strata:long@v0.2.37 | on | 93 | 82 | 110 | 132 | 90 | 4338 (2797) | 47s | 3/3 | 99 / 145 |
| l0xre:h2h@v0.1.8.2-faults | off | 46 | 98 | 93 | 117 | 101 | 2370 (0) | 24s | 3/3 | 28 / 102 |
| l0xre:h2h@v0.1.8.2-faults | on | 48 | 64 | 74 | 106 | 81 | 3640 (1900) | 43s | 3/3 | 28 / 101 |
| llamacpp:h2h@b13569-faults | off | 74 | 122 | 127 | 139 | 125 | 1960 (-) | 16s | 3/3 | 36 / 111 |
| llamacpp:h2h@b13569-faults | on | 70 | 81 | 93 | 125 | 107 | 2337 (-) | 22s | 2/3 | 37 / 112 |
| l0xre:h2h@v0.1.8.2-vram8.5-ncm32-faults | off | 37 | 73 | 72 | 85 | 74 | 2542 (0) | 33s | 3/3 | 22 / 86 |
| l0xre:h2h@v0.1.8.2-vram8.5-ncm32-faults | on | 37 | 50 | 68 | 79 | 62 | 3257 (1785) | 52s | 3/3 | 22 / 86 |
| llamacpp:h2h@b13569-cold | off | 72 | 118 | 115 | 130 | 118 | 1960 (-) | 17s | 3/3 | 34 / 107 |
| llamacpp:h2h@b13569-cold | on | 73 | 84 | 93 | 117 | 94 | 9888 (-) | 105s | 3/3 | 38 / 113 |
| llamacpp:h2h@b13569-lazyoff | off | 74 | 122 | 121 | 137 | 125 | 1960 (-) | 16s | 3/3 | 37 / 111 |
| llamacpp:h2h@b13569-lazyoff | on | 66 | 79 | 101 | 132 | 92 | 5417 (-) | 55s | 3/3 | 36 / 111 |
| l0xre:h2h@v0.1.8.2-lazyoff | off | 59 | 108 | 106 | 119 | 109 | 2370 (0) | 22s | 3/3 | 31 / 108 |
| l0xre:h2h@v0.1.8.2-lazyoff | on | 60 | 82 | 91 | 105 | 93 | 4170 (2702) | 49s | 3/3 | 32 / 109 |
| llamacpp:h2h@b13569-cold2 | off | 74 | 121 | 123 | 134 | 125 | 1960 (-) | 16s | 3/3 | 37 / 111 |
| llamacpp:h2h@b13569-cold2 | on | 70 | 85 | 93 | 129 | 99 | 4839 (-) | 49s | 2/3 | 37 / 113 |
| llamacpp:h2h@b13569-lazyoff-cr0 | off | 71 | 120 | 129 | 138 | 117 | 1960 (-) | 17s | 3/3 | 34 / 106 |
| llamacpp:h2h@b13569-lazyoff-cr0 | on | 70 | 80 | 109 | 129 | 104 | 4708 (-) | 46s | 3/3 | 38 / 114 |
| l0xre:h2h@v0.1.8.2-lazyoff-ram21 | off | 58 | 102 | 102 | 116 | 105 | 2370 (0) | 23s | 3/3 | 30 / 105 |
| l0xre:h2h@v0.1.8.2-lazyoff-ram21 | on | 58 | 81 | 100 | 112 | 90 | 3335 (1586) | 40s | 3/3 | 30 / 107 |
| llamacpp:h2h@b13569-lazyoff-cr0-ram21 | off | 73 | 120 | 128 | 136 | 125 | 1960 (-) | 16s | 3/3 | 37 / 110 |
| llamacpp:h2h@b13569-lazyoff-cr0-ram21 | on | 72 | 90 | 98 | 125 | 102 | 3456 (-) | 36s | 3/3 | 38 / 113 |
| rstrata:h2h@v1.8.7-probe | off | 126 | 146 | 166 | 173 | 155 | 2095 (-) | 14s | 3/3 | 66 / 151 |
| rstrata:h2h@v1.8.7-probe | on | 124 | 136 | 158 | 143 | 137 | 5094 (-) | 38s | 3/3 | 68 / 154 |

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
| flyx:h2h@v0.4.1 | off | 23,401 | 3,681 | 118 | 97 | 97 | 6.4s | 38s | 4122 (-) | 3/3 |
| flyx:h2h@v0.4.1 | on | 23,399 | 1,941 | 97 | 86 | 86 | 12.1s | 111s | 9604 (-) | 1/1 |
| l0xre:h2h@v0.1.8.2 | off | 23,400 | 3,195 | 107 | 88 | 88 | 7.3s | 47s | 3627 (0) | 3/3 |
| l0xre:h2h@v0.1.8.2 | on | 23,398 | 3,326 | 87 | 82 | 37 | 7.0s | 117s | 9608 (6005) | 3/3 |
| llamacpp:h2h@b13569 | off | 23,401 | 2,168 | 131 | 92 | 92 | 10.8s | 36s | 3352 (-) | 3/3 |
| llamacpp:h2h@b13569 | on | 23,398 | 2,100 | 109 | 94 | 94 | 11.1s | 86s | 8017 (-) | 3/3 |
| betelgeuse:h2h@c4a4d2f-lazyoff | off | 23,399 | 5,957 | 176 | 141 | 141 | 3.9s | 22s | 3256 (-) | 3/3 |
| betelgeuse:h2h@c4a4d2f-lazyoff | on | 23,400 | 5,939 | 127 | 121 | 121 | 3.9s | 106s | 12156 (-) | 3/3 |
| inkling:long@v0.10.0 | off | 30,204 | 7,964 | 262 | 224 | 56 | 3.8s | 27s | 6144 (4608) | 2/3 |
| inkling:long@v0.10.0 | on | 30,205 | 7,938 | 291 | 276 | 42 | 3.8s | 76s | 21142 (18000) | 3/3 |
| muse3:long@f4f4a07 | off | 22,058 | 2,621 | 66 | 53 | 41 | 8.4s | 44s | 2311 (506) | 3/3 |
| muse3:long@f4f4a07 | on | 22,061 | 2,617 | 65 | 63 | 18 | 8.4s | 204s | 12774 (9199) | 3/3 |
| muse25:long@f4f4a07 | off | 22,059 | 2,584 | 307 | 146 | 118 | 8.5s | 16s | 2285 (491) | 3/3 |
| muse25:long@f4f4a07 | on | 22,058 | 2,586 | 208 | 185 | 46 | 8.5s | 84s | 16951 (12766) | 3/3 |
| nvfp4:long@v0.10.0-vram8.5 | off | 23,399 | 10,426 | 245 | 217 | 217 | 2.2s | 16s | 3295 (0) | 3/3 |
| nvfp4:long@v0.10.0-vram8.5 | on | 23,399 | 10,913 | 232 | 217 | 109 | 2.1s | 34s | 7288 (3639) | 3/3 |
| stq4:long@v0.10.0-vram8.5 | off | 23,401 | 7,726 | 292 | 233 | 233 | 3.0s | 15s | 3519 (0) | 3/3 |
| stq4:long@v0.10.0-vram8.5 | on | 23,399 | 7,470 | 233 | 220 | 85 | 3.1s | 55s | 12063 (7629) | 3/3 |
| stq25:long@v0.10.0-vram8.5 | off | 23,401 | 4,251 | 218 | 165 | 165 | 5.5s | 23s | 3745 (0) | 3/3 |
| stq25:long@v0.10.0-vram8.5 | on | 23,401 | 5,503 | 203 | 181 | 80 | 4.3s | 40s | 7157 (3978) | 3/3 |
| stq4:long@v0.10.0-ram7 | off | 23,400 | 3,151 | 267 | 164 | 164 | 7.4s | 20s | 3257 (0) | 3/3 |
| stq4:long@v0.10.0-ram7 | on | 23,400 | 3,469 | 248 | 202 | 93 | 6.7s | 36s | 7159 (3818) | 3/3 |
| muse3:long@f4f4a07-ram7 | off | 22,058 | 2,644 | 66 | 53 | 39 | 8.3s | 40s | 2102 (597) | 3/3 |
| muse3:long@f4f4a07-ram7 | on | 22,059 | 2,580 | 66 | 63 | 17 | 8.5s | 196s | 12393 (8947) | 3/3 |
| stq4:long@v0.10.0-vram8.5-ram7 | off | 23,401 | 1,976 | 61 | 50 | 50 | 11.8s | 66s | 3479 (0) | 3/3 |
| stq4:long@v0.10.0-vram8.5-ram7 | on | 23,397 | 1,908 | 54 | 51 | 20 | 12.3s | 207s | 10470 (5406) | 3/3 |
| nvfp4:long@v0.10.0-pleram | off | 23,401 | 4,314 | 161 | 129 | 129 | 5.4s | 27s | 3532 (0) | 3/3 |
| nvfp4:long@v0.10.0-pleram | on | 23,399 | 5,016 | 149 | 140 | 64 | 4.7s | 73s | 11113 (6447) | 3/3 |
| stq4:long@v0.10.0-pleram | off | 23,399 | 5,011 | 392 | 244 | 244 | 4.7s | 14s | 3298 (0) | 3/3 |
| stq4:long@v0.10.0-pleram | on | 23,398 | 5,431 | 302 | 264 | 87 | 4.3s | 46s | 11482 (7249) | 3/3 |
| stq4:long@v0.10.0-1 | off | 23,401 | 7,566 | 552 | 365 | 365 | 3.1s | 9s | 3366 (0) | 3/3 |
| stq4:long@v0.10.0-1 | on | 23,401 | 7,866 | 409 | 380 | 147 | 3.0s | 28s | 9959 (5851) | 3/3 |
| stq4:long@v0.10.0-2 | off | 23,401 | 7,372 | 528 | 346 | 346 | 3.2s | 10s | 3395 (0) | 3/3 |
| stq4:long@v0.10.0-2 | on | 23,399 | 7,421 | 389 | 346 | 148 | 3.2s | 28s | 9722 (5555) | 3/3 |
| inkling:long@v0.10.0-vram8.5-small-ctx | off | 30,203 | 7,520 | 143 | 131 | 33 | 4.0s | 47s | 6144 (4608) | 3/3 |
| inkling:long@v0.10.0-vram8.5-small-ctx | on | 30,206 | 6,988 | 135 | 131 | 21 | 4.3s | 127s | 17410 (14614) | 2/3 |
| stq25:long@v0.10.0-ram-c4096 | off | 23,400 | 5,740 | 716 | 373 | 373 | 4.1s | 8s | 3121 (0) | 3/3 |
| stq25:long@v0.10.0-ram-c4096 | on | 23,399 | 5,585 | 485 | 396 | 200 | 4.2s | 22s | 9608 (4755) | 2/3 |
| stq25:long@v0.10.0-ram-c2048 | off | 23,400 | 3,570 | 722 | 291 | 291 | 6.6s | 11s | 3243 (0) | 3/3 |
| stq25:long@v0.10.0-ram-c2048 | on | 23,397 | 3,469 | 495 | 354 | 155 | 6.7s | 25s | 8814 (4959) | 3/3 |
| stq25:long@v0.10.0-ram-c2048-novision | off | 23,399 | 3,571 | 716 | 299 | 299 | 6.6s | 11s | 3379 (0) | 3/3 |
| stq25:long@v0.10.0-ram-c2048-novision | on | 23,398 | 3,471 | 500 | 364 | 186 | 6.7s | 25s | 9039 (5243) | 2/3 |
| llamacpp:h2h@b13569-vram8.5-ncm32 | off | 23,401 | 1,551 | 99 | 67 | 67 | 15.1s | 47s | 3186 (-) | 3/3 |
| llamacpp:h2h@b13569-vram8.5-ncm32 | on | 23,401 | 1,537 | 85 | 74 | 74 | 15.2s | 141s | 10488 (-) | 1/3 |
| l0xre:h2h@v0.1.8.2-vram8.5-ncm32 | off | 23,400 | 2,780 | 80 | 68 | 68 | 8.4s | 58s | 3581 (0) | 3/3 |
| l0xre:h2h@v0.1.8.2-vram8.5-ncm32 | on | 23,400 | 2,771 | 62 | 59 | 29 | 8.4s | 172s | 10165 (5247) | 3/3 |
| flyx:h2h@v0.4.1-2 | off | 23,399 | 5,372 | 131 | 111 | 111 | 4.4s | 28s | 3158 (-) | 3/3 |
| rstrata:h2h@v1.8.8 | off | 23,400 | 2,713 | 143 | 106 | 106 | 8.6s | 37s | 3596 (-) | 3/3 |
| rstrata:h2h@v1.8.8 | on | 23,399 | 3,029 | 134 | 118 | 118 | 7.7s | 72s | 8633 (-) | 3/3 |
| rstrata:h2h@v1.8.7 | off | 23,401 | 3,097 | 151 | 113 | 113 | 7.6s | 29s | 3187 (-) | 3/3 |
| rstrata:h2h@v1.8.7 | on | 23,399 | 3,154 | 139 | 126 | 126 | 7.4s | 65s | 8153 (-) | 3/3 |
| rstrata:h2h@v1.8.5 | off | 23,400 | 3,001 | 151 | 115 | 115 | 7.8s | 33s | 3767 (-) | 3/3 |
| rstrata:h2h@v1.8.5 | on | 23,400 | 3,043 | 139 | 126 | 126 | 7.7s | 71s | 9026 (-) | 3/3 |
| flyx:h2h@v0.4.2 | off | 23,400 | 5,963 | 118 | 100 | 100 | 3.9s | 34s | 3551 (-) | 3/3 |
| strata:long@v0.2.37 | off | 23,400 | 7,772 | 89 | 82 | 82 | 3.0s | 39s | 3236 (0) | 3/3 |
| strata:long@v0.2.37 | on | 23,398 | 7,717 | 93 | 91 | 31 | 3.0s | 150s | 13633 (9006) | 3/3 |
| l0xre:h2h@v0.1.8.2-faults | off | 23,400 | 3,338 | 108 | 87 | 87 | 7.0s | 38s | 3463 (0) | 3/3 |
| l0xre:h2h@v0.1.8.2-faults | on | 23,397 | 3,324 | 85 | 79 | 41 | 7.0s | 91s | 7146 (3462) | 3/3 |
| llamacpp:h2h@b13569-faults | off | 23,401 | 2,161 | 127 | 87 | 87 | 10.8s | 35s | 3047 (-) | 3/3 |
| llamacpp:h2h@b13569-faults | on | 23,398 | 2,091 | 102 | 91 | 91 | 11.2s | 127s | 11627 (-) | 3/3 |
| l0xre:h2h@v0.1.8.2-vram8.5-ncm32-faults | off | 23,400 | 2,788 | 80 | 64 | 64 | 8.4s | 52s | 3276 (0) | 3/3 |
| l0xre:h2h@v0.1.8.2-vram8.5-ncm32-faults | on | 23,400 | 2,774 | 62 | 58 | 26 | 8.4s | 161s | 9298 (5093) | 3/3 |
| llamacpp:h2h@b13569-cold | off | 23,401 | 2,146 | 126 | 92 | 92 | 10.9s | 41s | 3794 (-) | 3/3 |
| llamacpp:h2h@b13569-cold | on | 23,400 | 2,080 | 105 | 93 | 93 | 11.2s | 97s | 8906 (-) | 3/3 |
| llamacpp:h2h@b13569-lazyoff | off | 23,398 | 2,171 | 127 | 91 | 91 | 10.8s | 42s | 3934 (-) | 3/3 |
| llamacpp:h2h@b13569-lazyoff | on | 23,400 | 2,079 | 101 | 90 | 90 | 11.3s | 105s | 9509 (-) | 3/3 |
| l0xre:h2h@v0.1.8.2-lazyoff | off | 23,401 | 3,347 | 114 | 94 | 94 | 7.0s | 40s | 3790 (0) | 3/3 |
| l0xre:h2h@v0.1.8.2-lazyoff | on | 23,400 | 3,331 | 93 | 87 | 36 | 7.0s | 99s | 8475 (4872) | 3/3 |
| llamacpp:h2h@b13569-cold2 | off | 23,401 | 2,139 | 125 | 91 | 91 | 10.9s | 41s | 3709 (-) | 3/3 |
| llamacpp:h2h@b13569-cold2 | on | 23,399 | 2,087 | 102 | 88 | 88 | 11.2s | 101s | 9013 (-) | 3/3 |
| llamacpp:h2h@b13569-lazyoff-cr0 | off | 23,401 | 2,180 | 120 | 87 | 87 | 10.7s | 40s | 3444 (-) | 3/3 |
| llamacpp:h2h@b13569-lazyoff-cr0 | on | 23,399 | 2,110 | 103 | 91 | 91 | 11.1s | 94s | 8533 (-) | 2/3 |
| l0xre:h2h@v0.1.8.2-lazyoff-ram21 | off | 23,400 | 3,324 | 114 | 92 | 92 | 7.0s | 40s | 3667 (0) | 3/3 |
| l0xre:h2h@v0.1.8.2-lazyoff-ram21 | on | 23,399 | 3,321 | 91 | 84 | 33 | 7.0s | 136s | 11559 (7037) | 3/3 |
| llamacpp:h2h@b13569-lazyoff-cr0-ram21 | off | 23,401 | 2,188 | 127 | 92 | 92 | 10.7s | 39s | 3584 (-) | 3/3 |
| llamacpp:h2h@b13569-lazyoff-cr0-ram21 | on | 23,399 | 2,120 | 104 | 95 | 95 | 11.0s | 100s | 9498 (-) | 3/3 |
| rstrata:h2h@v1.8.7-probe | off | 23,398 | 2,999 | 153 | 112 | 112 | 7.8s | 33s | 3683 (-) | 3/3 |
| rstrata:h2h@v1.8.7-probe | on | 23,399 | 2,867 | 142 | 128 | 128 | 8.2s | 90s | 11578 (-) | 3/3 |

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
| flyx:h2h@v0.4.1 | 3,990 | 1,117 | - | 3.6s |
| flyx:h2h@v0.4.1 | prefill_32k | failed: RuntimeError: server returned no tokens | | |
| flyx:h2h@v0.4.1 | prefill_58k | failed: RuntimeError: server returned no tokens | | |
| l0xre:h2h@v0.1.8.2 | 3,991 | 2,762 | 2,787 | 1.4s |
| l0xre:h2h@v0.1.8.2 | 32,969 | 3,047 | 3,051 | 10.8s |
| l0xre:h2h@v0.1.8.2 | 61,296 | 2,983 | 2,987 | 20.5s |
| llamacpp:h2h@b13569 | 3,991 | 2,030 | 2,094 | 2.0s |
| llamacpp:h2h@b13569 | 32,970 | 2,216 | 2,235 | 14.9s |
| llamacpp:h2h@b13569 | 61,298 | 2,222 | 2,242 | 27.6s |
| betelgeuse:h2h@c4a4d2f-lazyoff | 3,991 | 5,098 | 5,499 | 0.8s |
| betelgeuse:h2h@c4a4d2f-lazyoff | 32,971 | 5,613 | 5,775 | 5.9s |
| betelgeuse:h2h@c4a4d2f-lazyoff | 61,298 | 6,112 | 6,154 | 10.0s |
| inkling:long@v0.10.0 | 25,876 | 8,041 | 8,217 | 3.2s |
| inkling:long@v0.10.0 | 106,455 | 6,617 | 6,680 | 16.1s |
| muse3:long@f4f4a07 | 26,014 | 2,595 | 2,617 | 10.0s |
| muse3:long@f4f4a07 | 106,593 | 2,122 | 2,125 | 50.2s |
| muse25:long@f4f4a07 | 26,012 | 2,562 | 2,577 | 10.2s |
| muse25:long@f4f4a07 | 106,595 | 2,097 | 2,100 | 50.8s |
| nvfp4:long@v0.10.0-vram8.5 | 32,971 | 12,814 | 13,157 | 2.6s |
| stq4:long@v0.10.0-vram8.5 | 32,972 | 7,658 | 7,775 | 4.3s |
| stq25:long@v0.10.0-vram8.5 | 32,972 | 6,211 | 6,311 | 5.4s |
| stq4:long@v0.10.0-ram7 | 32,971 | 5,430 | 5,545 | 6.4s |
| stq4:long@v0.10.0-vram8.5-ram7 | 32,970 | 1,944 | 1,992 | 17.0s |
| nvfp4:long@v0.10.0-pleram | 32,971 | 5,418 | 5,616 | 6.2s |
| nvfp4:long@v0.10.0-pleram | 135,185 | 7,705 | 7,893 | 17.5s |
| stq4:long@v0.10.0-pleram | 32,972 | 5,362 | 5,438 | 6.2s |
| stq4:long@v0.10.0-pleram | prefill_128k | failed: RuntimeError: server error: {'type': 'server_error', 'message': 'RAM low (2006 MiB free < 2048 MiB guard): request stopped; other programs took 93 MiB since the engine was ready'} | | |
| stq4:long@v0.10.0-1 | 32,970 | 7,984 | 8,096 | 4.1s |
| stq4:long@v0.10.0-1 | 135,185 | 8,200 | 8,269 | 16.6s |
| stq4:long@v0.10.0-2 | 32,972 | 7,487 | 7,602 | 4.4s |
| stq4:long@v0.10.0-2 | 135,186 | 8,190 | 8,247 | 16.5s |
| inkling:long@v0.10.0-vram8.5-small-ctx | 25,875 | 7,219 | 7,452 | 3.6s |
| stq25:long@v0.10.0-ram-c4096 | 32,970 | 6,128 | 6,171 | 5.4s |
| stq25:long@v0.10.0-ram-c4096 | 135,185 | 6,574 | 6,598 | 20.6s |
| stq25:long@v0.10.0-ram-c2048 | 32,971 | 4,058 | 4,071 | 8.1s |
| stq25:long@v0.10.0-ram-c2048 | 135,183 | 4,310 | 4,319 | 31.4s |
| stq25:long@v0.10.0-ram-c2048-novision | prefill_32k | failed: RuntimeError: server error: {'type': 'server_error', 'message': 'RAM critical (970 MiB free < 1024 MiB hard floor): request stopped; other programs took 2678 MiB since the engine was ready'} | | |
| stq25:long@v0.10.0-ram-c2048-novision | 135,184 | 4,207 | 4,216 | 32.1s |
| llamacpp:h2h@b13569-vram8.5-ncm32 | 32,971 | 1,824 | 1,842 | 18.1s |
| l0xre:h2h@v0.1.8.2-vram8.5-ncm32 | 32,969 | 2,782 | 2,789 | 11.9s |
| rstrata:h2h@v1.8.8 | 3,990 | 3,317 | 3,376 | 1.2s |
| rstrata:h2h@v1.8.8 | 32,971 | 2,924 | 2,936 | 11.3s |
| rstrata:h2h@v1.8.8 | 61,299 | 2,921 | 2,932 | 21.0s |
| rstrata:h2h@v1.8.7 | 3,988 | 2,510 | 2,546 | 1.7s |
| rstrata:h2h@v1.8.7 | 32,971 | 3,188 | 3,204 | 10.3s |
| rstrata:h2h@v1.8.7 | 61,297 | 3,091 | 3,102 | 19.8s |
| rstrata:h2h@v1.8.5 | 3,991 | 3,337 | 3,367 | 1.2s |
| rstrata:h2h@v1.8.5 | 32,972 | 2,937 | 2,949 | 11.2s |
| rstrata:h2h@v1.8.5 | 61,298 | 3,021 | 3,032 | 20.3s |
| flyx:h2h@v0.4.2 | 3,990 | 2,148 | - | 1.9s |
| flyx:h2h@v0.4.2 | 32,970 | 4,014 | - | 8.2s |
| flyx:h2h@v0.4.2 | prefill_58k | failed: RuntimeError: server error: {'message': "solve_prefill_residency: no feasible plan found for any candidate shape (a shape was not budgeted, built or priced, or its search was restricted: not a proof that none fits) (solve_prefill_residency: no feasible plan found by analytical in its restricted domain (not a proof that none fi | | |
| strata:long@v0.2.37 | 32,971 | 7,755 | 7,839 | 4.3s |
| strata:long@v0.2.37 | 135,185 | 7,571 | 7,611 | 17.9s |
| l0xre:h2h@v0.1.8.2-faults | 32,972 | 3,344 | 3,354 | 9.9s |
| l0xre:h2h@v0.1.8.2-faults | 62,350 | 3,168 | 3,174 | 19.7s |
| llamacpp:h2h@b13569-faults | 32,969 | 2,203 | 2,239 | 15.0s |
| llamacpp:h2h@b13569-faults | 62,348 | 2,209 | 2,234 | 28.2s |
| l0xre:h2h@v0.1.8.2-vram8.5-ncm32-faults | 32,970 | 2,771 | 2,778 | 11.9s |
| llamacpp:h2h@b13569-cold | 32,971 | 2,192 | 2,225 | 15.0s |
| llamacpp:h2h@b13569-cold | 62,351 | 2,194 | 2,220 | 28.4s |
| llamacpp:h2h@b13569-lazyoff | 32,971 | 2,213 | 2,244 | 14.9s |
| llamacpp:h2h@b13569-lazyoff | 62,351 | 2,223 | 2,245 | 28.1s |
| l0xre:h2h@v0.1.8.2-lazyoff | 32,971 | 3,348 | 3,358 | 9.8s |
| l0xre:h2h@v0.1.8.2-lazyoff | 62,350 | 3,172 | 3,177 | 19.7s |
| llamacpp:h2h@b13569-cold2 | 32,970 | 2,199 | 2,230 | 15.0s |
| llamacpp:h2h@b13569-cold2 | 62,350 | 2,199 | 2,223 | 28.4s |
| llamacpp:h2h@b13569-lazyoff-cr0 | 32,972 | 2,233 | 2,235 | 14.8s |
| llamacpp:h2h@b13569-lazyoff-cr0 | 62,350 | 2,227 | 2,227 | 28.0s |
| l0xre:h2h@v0.1.8.2-lazyoff-ram21 | 32,972 | 3,348 | 3,356 | 9.8s |
| l0xre:h2h@v0.1.8.2-lazyoff-ram21 | 62,351 | 3,173 | 3,178 | 19.7s |
| llamacpp:h2h@b13569-lazyoff-cr0-ram21 | 32,970 | 2,228 | 2,232 | 14.8s |
| llamacpp:h2h@b13569-lazyoff-cr0-ram21 | 62,350 | 2,230 | 2,232 | 28.0s |
| rstrata:h2h@v1.8.7-probe | 32,971 | 2,893 | 2,903 | 11.4s |
| rstrata:h2h@v1.8.7-probe | 62,351 | 2,799 | 2,809 | 22.3s |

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
| flyx:h2h@v0.4.1 | off | math500 | 46/50 | 92.0% | 122 | 85 | 204 (-) | 3 | 0 |
| flyx:h2h@v0.4.1 | on | math500 | 0/50 | 0.0% | - | 0 | - (-) | 0 | 5 |
| l0xre:h2h@v0.1.8.2 | off | math500 | 48/50 | 96.0% | 98 | 92 | 240 (0) | 1 | 0 |
| l0xre:h2h@v0.1.8.2 | on | math500 | 50/50 | 100.0% | 108 | 94 | 356 (118) | 0 | 0 |
| llamacpp:h2h@b13569 | off | math500 | 49/50 | 98.0% | 130 | 114 | 203 (-) | 0 | 0 |
| llamacpp:h2h@b13569 | on | math500 | 49/50 | 98.0% | 128 | 109 | 347 (-) | 0 | 0 |
| betelgeuse:h2h@c4a4d2f-lazyoff | off | math500 | 45/50 | 90.0% | 186 | 151 | 233 (-) | 1 | 0 |
| betelgeuse:h2h@c4a4d2f-lazyoff | on | math500 | 50/50 | 100.0% | 182 | 147 | 360 (-) | 0 | 0 |
| inkling:long@v0.10.0 | off | math500 | 49/50 | 98.0% | 270 | 243 | 454 (363) | 0 | 0 |
| inkling:long@v0.10.0 | off | humaneval | 48/50 | 96.0% | 310 | 236 | 470 (306) | 1 | 0 |
| inkling:long@v0.10.0 | on | math500 | 50/50 | 100.0% | 275 | 255 | 608 (512) | 0 | 0 |
| inkling:long@v0.10.0 | on | humaneval | 50/50 | 100.0% | 271 | 235 | 640 (454) | 0 | 0 |
| muse3:long@f4f4a07 | off | math500 | 48/50 | 96.0% | 70 | 65 | 243 (132) | 0 | 0 |
| muse3:long@f4f4a07 | off | humaneval | 50/50 | 100.0% | 70 | 64 | 238 (71) | 0 | 0 |
| muse3:long@f4f4a07 | on | math500 | 49/50 | 98.0% | 69 | 67 | 798 (720) | 0 | 0 |
| muse3:long@f4f4a07 | on | humaneval | 50/50 | 100.0% | 69 | 67 | 900 (762) | 0 | 0 |
| muse25:long@f4f4a07 | off | math500 | 49/50 | 98.0% | 396 | 250 | 226 (136) | 0 | 0 |
| muse25:long@f4f4a07 | off | humaneval | 49/50 | 98.0% | 416 | 252 | 241 (72) | 0 | 0 |
| muse25:long@f4f4a07 | on | math500 | 49/50 | 98.0% | 276 | 228 | 804 (729) | 0 | 0 |
| muse25:long@f4f4a07 | on | humaneval | 49/50 | 98.0% | 292 | 210 | 817 (685) | 0 | 0 |
| nvfp4:long@v0.10.0-evals | off | humaneval | 152/164 | 92.7% | 752 | 354 | 161 (0) | 0 | 0 |
| nvfp4:long@v0.10.0-evals | off | math500 | 472/500 | 94.4% | 595 | 478 | 333 (0) | 9 | 0 |
| nvfp4:long@v0.10.0-evals | off | aime25 | 12/30 | 40.0% | 568 | 536 | 1506 (0) | 2 | 0 |
| nvfp4:long@v0.10.0-evals | on | humaneval | 153/164 | 93.3% | 611 | 402 | 301 (57) | 0 | 0 |
| nvfp4:long@v0.10.0-evals | on | math500 | 498/500 | 99.6% | 629 | 491 | 396 (152) | 0 | 0 |
| nvfp4:long@v0.10.0-evals | on | aime25 | 13/30 | 43.3% | 509 | 397 | 5287 (4624) | 0 | 5 |
| rstrata:h2h@v1.8.8 | off | math500 | 49/50 | 98.0% | 140 | 124 | 238 (-) | 0 | 0 |
| rstrata:h2h@v1.8.8 | on | math500 | 50/50 | 100.0% | 142 | 127 | 340 (-) | 0 | 0 |
| rstrata:h2h@v1.8.7 | off | math500 | 48/50 | 96.0% | 147 | 130 | 248 (-) | 1 | 0 |
| rstrata:h2h@v1.8.7 | on | math500 | 49/50 | 98.0% | 148 | 137 | 356 (-) | 0 | 0 |
| rstrata:h2h@v1.8.5 | off | math500 | 48/50 | 96.0% | 146 | 130 | 226 (-) | 1 | 0 |
| rstrata:h2h@v1.8.5 | on | math500 | 50/50 | 100.0% | 146 | 130 | 339 (-) | 0 | 0 |
| flyx:h2h@v0.4.2 | off | math500 | 46/50 | 92.0% | 84 | 84 | 204 (-) | 3 | 0 |
| flyx:h2h@v0.4.2 | on | math500 | 50/50 | 100.0% | 96 | 89 | 358 (-) | 0 | 0 |
| betelgeuse:h2h@v0.10.1 | off | math500 | 0/50 | 0.0% | - | 0 | - (-) | 0 | 5 |
| strata:long@v0.2.37 | off | math500 | 44/50 | 88.0% | 116 | 103 | 214 (0) | 3 | 0 |
| strata:long@v0.2.37 | on | math500 | 50/50 | 100.0% | 118 | 103 | 372 (126) | 0 | 0 |
| nvfp4:long@v0.10.0-evals-aime-on | on | aime25 | 29/30 | 96.7% | 546 | 508 | 3840 (3210) | 0 | 0 |
| nvfp4:long@v0.10.0-evals-aime-on | on | humaneval | 158/164 | 96.3% | 661 | 422 | 266 (60) | 0 | 0 |
