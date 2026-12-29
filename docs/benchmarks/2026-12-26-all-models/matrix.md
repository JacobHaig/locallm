Overall speed: the mean over the six tasks (prose, code, JSON, edit, game, agent) of each task's median write tok/s and total tok/s (output tokens / the whole request, reading included). Configs that ran fewer tasks are left out. "lookup table" fails even at 0 KiB: the engine reads its n-gram table from the SSD as started, and llama.cpp's reads of its mapped table never reach its counters (BIBLE B-341).

| Config | Reasoning | average write tok/s | average total tok/s | tasks | no SSD (reads per token in tests: files + page faults) |
|---|---|---:|---:|---:|---|
| muse-gguf2:long@muse-iq2s-64k-off | off | 180 | 159 | 6/6 | yes (0 KiB/token) |
| muse-gguf2:long@muse-iq2s-64k-8k | on | 144 | 141 | 6/6 | yes (0 KiB/token) |
| inkling-ora:64k@inkling-ora-off | off | 175 | 163 | 6/6 | yes (0 KiB/token) |
| muse25:long@muse-off | off | 333 | 285 | 6/6 | yes (0 KiB/token) |
| inkling-ora:64k@inkling-ora-8k | on | 170 | 164 | 6/6 | yes (0 KiB/token) |
| muse-gguf2:long@muse-iq2s-nodraft-off | off | 72 | 68 | 6/6 | yes (0 KiB/token) |
| muse-gguf2:long@muse-iq2s-nodraft-2k | on | 71 | 69 | 6/6 | yes (0 KiB/token) |
| muse25:long@muse-8k | on | 301 | 293 | 6/6 | yes (0 KiB/token) |
| muse-gguf3:long@muse-iq3xxs-off | off | 194 | 174 | 6/6 | yes (0 KiB/token) |
| stq25:long@daily-main-1 | off | 667 | 532 | 6/6 | yes (0 KiB/token) |
| stq25:long@daily-main-1 | on | 479 | 419 | 6/6 | yes (0 KiB/token) |
| stq25:long@daily-release-1 | off | 625 | 505 | 6/6 | yes (0 KiB/token) |
| stq25:long@daily-release-1 | on | 453 | 410 | 6/6 | yes (0 KiB/token) |
| stq25:long@daily-main-2 | off | 671 | 534 | 6/6 | yes (0 KiB/token) |
| stq25:long@daily-main-2 | on | 474 | 419 | 6/6 | yes (0 KiB/token) |
| stq25:long@daily-release-2 | off | 618 | 497 | 6/6 | yes (0 KiB/token) |
| stq25:long@daily-release-2 | on | 462 | 415 | 6/6 | yes (0 KiB/token) |
| inkling-ora:64k@inkling-ora-quiet-off | off | 178 | 166 | 6/6 | yes (0 KiB/token) |
| inkling-q2:64k@inkling-q2kxl-off | off | 177 | 165 | 6/6 | yes (0 KiB/token) |
| muse-gguf2:long@muse-iq2s-128k-off | off | 197 | 174 | 6/6 | yes (0 KiB/token) |
| muse-gguf2:long@muse-iq2s-64k-quiet-off | off | 201 | 177 | 6/6 | yes (0 KiB/token) |
| muse-gguf2:long@muse-iq2s-nodraft-quiet-off | off | 75 | 71 | 6/6 | yes (0 KiB/token) |
| muse-l0xre:64k@muse-l0xre-off | off | 235 | 202 | 6/6 | yes (0 KiB/token) |
| muse-l0xre:64k@muse-l0xre-low-off | off | 234 | 196 | 6/6 | **no**: weights (5 KiB/token) |
| inkling-ora:64k@inkling-ora-budget0-off | off | 178 | 157 | 6/6 | yes (0 KiB/token) |
| muse-l0xre:64k@muse-l0xre-8k | on | 186 | 182 | 6/6 | yes (1 KiB/token) |
| muse-l0xre2:64k@muse-l0xre2-off | off | 260 | 232 | 6/6 | yes (4 KiB/token) |
| muse-l0xre2:64k@muse-l0xre2-8k | on | 213 | 208 | 6/6 | yes (1 KiB/token) |
| muse-gguf2:long@muse-iq2s-budget0-off | off | 236 | 189 | 6/6 | yes (0 KiB/token) |

| Config | Reasoning | prose | code | struct | edit | game tok/s | game tokens (think) | game time | parses | GPU % / W (game) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| muse-gguf2:long@muse-iq2s-64k-off | off | 64 | 143 | 221 | 302 | 170 | 1820 (320) | 11s | 2/2 | 88 / 250 |
| muse-gguf2:long@muse-iq2s-64k-8k | on | 182 | 108 | 189 | 164 | 102 | 9032 (7416) | 90s | 2/2 | 89 / 267 |
| inkling-ora:64k@inkling-ora-off | off | 129 | 181 | 163 | 213 | 179 | 4470 (3058) | 25s | 2/2 | 78 / 233 |
| muse25:long@muse-off | off | 141 | 271 | 428 | 525 | 306 | 1929 (503) | 7s | 2/2 | 96 / 334 |
| inkling-ora:64k@inkling-ora-8k | on | 114 | 179 | 198 | 207 | 164 | 10262 (8208) | 63s | 2/2 | 79 / 231 |
| muse-gguf2:long@muse-iq2s-nodraft-off | off | 75 | 75 | 71 | 70 | 73 | 2074 (384) | 29s | 2/2 | 94 / 338 |
| muse-gguf2:long@muse-iq2s-nodraft-2k | on | 72 | 72 | 72 | 72 | 73 | 3570 (2062) | 49s | 2/2 | 94 / 343 |
| muse25:long@muse-8k | on | 380 | 226 | 383 | 354 | 235 | 9667 (8193) | 41s | 2/2 | 98 / 354 |
| muse-gguf3:long@muse-iq3xxs-off | off | 102 | 164 | 253 | 300 | 170 | 1959 (353) | 12s | 2/2 | 90 / 265 |
| stq25:long@daily-main-1 | off | 287 | 614 | 688 | 989 | 679 | 2157 (0) | 3s | 2/2 | 89 / 216 |
| stq25:long@daily-main-1 | on | 289 | 382 | 602 | 697 | 404 | 20590 (18450) | 51s | 2/2 | 96 / 243 |
| stq25:long@daily-release-1 | off | 278 | 581 | 643 | 914 | 633 | 2157 (0) | 4s | 2/2 | 93 / 234 |
| stq25:long@daily-release-1 | on | 268 | 356 | 568 | 602 | 446 | 12874 (10872) | 31s | 2/2 | 96 / 252 |
| stq25:long@daily-main-2 | off | 287 | 623 | 688 | 991 | 680 | 2157 (0) | 3s | 2/2 | 88 / 224 |
| stq25:long@daily-main-2 | on | 286 | 369 | 601 | 644 | 458 | 4599 (3023) | 10s | 2/2 | 94 / 235 |
| stq25:long@daily-release-2 | off | 275 | 574 | 639 | 904 | 628 | 2157 (0) | 4s | 2/2 | 92 / 234 |
| stq25:long@daily-release-2 | on | 268 | 396 | 577 | 668 | 401 | 10099 (7961) | 25s | 2/2 | 95 / 249 |
| inkling-ora:64k@inkling-ora-quiet-off | off | 128 | 185 | 165 | 218 | 182 | 4470 (3058) | 25s | 2/2 | 82 / 237 |
| inkling-q2:64k@inkling-q2kxl-off | off | 128 | 174 | 178 | 219 | 195 | 3857 (2548) | 20s | 2/2 | 80 / 237 |
| muse-gguf2:long@muse-iq2s-128k-off | off | 70 | 158 | 246 | 332 | 187 | 1820 (320) | 10s | 2/2 | 86 / 261 |
| muse-gguf2:long@muse-iq2s-64k-quiet-off | off | 71 | 161 | 250 | 342 | 191 | 1820 (320) | 10s | 2/2 | 88 / 261 |
| muse-gguf2:long@muse-iq2s-nodraft-quiet-off | off | 77 | 77 | 77 | 76 | 75 | 2074 (384) | 28s | 2/2 | 96 / 347 |
| muse-l0xre:64k@muse-l0xre-off | off | 118 | 226 | 285 | 327 | 233 | 2139 (666) | 9s | 2/2 | 93 / 272 |
| muse-l0xre:64k@muse-l0xre-low-off | off | 112 | 225 | 281 | 331 | 228 | 1962 (735) | 9s | 1/1 | 91 / 251 |
| inkling-ora:64k@inkling-ora-budget0-off | off | 103 | 195 | 184 | 211 | 188 | 1963 (16) | 11s | 2/2 | 82 / 135 |
| muse-l0xre:64k@muse-l0xre-8k | on | 156 | 170 | 230 | 233 | 161 | 12958 (11476) | 81s | 2/2 | 91 / 184 |
| muse-l0xre2:64k@muse-l0xre2-off | off | 125 | 243 | 314 | 366 | 288 | 1740 (88) | 6s | 2/2 | 91 / 293 |
| muse-l0xre2:64k@muse-l0xre2-8k | on | 180 | 171 | 271 | 290 | 181 | 9739 (8207) | 54s | 2/2 | 90 / 301 |
| muse-gguf2:long@muse-iq2s-budget0-off | off | 68 | 182 | 242 | 389 | 207 | 1761 (15) | 9s | 2/2 | 94 / 272 |

Agent task (read a codebase, write a feature): read = prompt tokens / time to first token, write = output tok/s while streaming, total = output tokens / wall time, answer = visible (non-reasoning) tokens / wall time.

| Config | Reasoning | prompt tokens | read tok/s | write tok/s | total tok/s | answer tok/s | TTFT | wall time | tokens (think) | parses |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| ornith:long@ornith-beside-builds | off | 23,388 | 5,728 | 94 | 85 | 85 | 4.1s | 49s | 4237 (-) | 1/2 |
| muse-gguf2:long@muse-iq2s-64k-off | off | 22,058 | 2,241 | 179 | 96 | 77 | 9.8s | 21s | 2047 (406) | 2/2 |
| muse-gguf2:long@muse-iq2s-64k-8k | on | 22,060 | 2,414 | 118 | 108 | 31 | 9.1s | 102s | 10986 (7812) | 2/2 |
| muse-gguf2:long@fit-draftkv8 | off | 22,057 | 2,398 | 178 | 92 | 74 | 9.2s | 19s | 1752 (354) | 1/1 |
| muse-gguf2:long@fit-ub256 | off | 22,059 | 2,248 | 195 | 103 | 79 | 9.8s | 21s | 2153 (510) | 1/1 |
| muse-gguf2:long@fit-32k | off | 22,058 | 2,246 | 200 | 109 | 85 | 9.8s | 22s | 2349 (518) | 1/1 |
| muse-gguf2:long@fit-nodraft | off | 22,061 | 2,473 | 64 | 51 | 42 | 8.9s | 44s | 2265 (403) | 1/1 |
| inkling-ora:64k@inkling-ora-off | off | 30,202 | 3,054 | 185 | 142 | 24 | 9.9s | 43s | 6144 (5136) | 1/2 |
| muse-gguf2:long@fit-ngl46 | off | 22,058 | 1,743 | 60 | 43 | 33 | 12.7s | 43s | 1857 (418) | 1/1 |
| muse25:long@muse-off | off | 22,059 | 3,927 | 326 | 187 | 137 | 5.6s | 13s | 2460 (656) | 2/2 |
| inkling-ora:64k@inkling-ora-8k | on | 30,204 | 2,818 | 159 | 132 | 24 | 10.7s | 64s | 8520 (6902) | 2/2 |
| muse-gguf2:long@muse-iq2s-nodraft-off | off | 22,059 | 2,485 | 66 | 49 | 38 | 8.9s | 36s | 1754 (404) | 2/2 |
| muse-gguf2:long@muse-iq2s-nodraft-2k | on | 22,058 | 2,409 | 65 | 57 | 32 | 9.2s | 80s | 4602 (2062) | 2/2 |
| muse25:long@muse-8k | on | 22,059 | 3,965 | 228 | 206 | 63 | 5.6s | 57s | 11770 (8192) | 2/2 |
| muse-gguf3:long@muse-iq3xxs-off | off | 22,058 | 2,389 | 177 | 102 | 78 | 9.2s | 22s | 2227 (524) | 2/2 |
| ornith:long@cpu-ornith | off | 23,388 | 5,946 | 101 | 82 | 82 | 3.9s | 21s | 1728 (-) | 1/1 |
| nanbeige:long@cpu-nanbeige | off | 27,757 | 3,304 | 59 | 50 | 50 | 8.4s | 53s | 2660 (-) | 0/1 |
| minicpm:long@cpu-minicpm | off | 24,020 | 7,013 | 363 | 240 | 240 | 3.4s | 10s | 2412 (-) | 1/1 |
| inkling-gguf3x:long@cpu-inkling | off | 30,203 | 2,940 | 172 | 134 | 0 | 10.3s | 46s | 6144 (6142) | 0/1 |
| bonsai:long@cpu-bonsai | off | 23,389 | 2,416 | 225 | 138 | 138 | 9.7s | 25s | 3414 (-) | 1/1 |
| inkling:long@cpu-inkling-basalt | off | 30,202 | 7,051 | 286 | 238 | 60 | 4.3s | 26s | 6144 (4608) | 1/1 |
| muse-gguf2:long@cpu-muse-iq2s | off | 22,061 | 2,385 | 184 | 95 | 77 | 9.2s | 19s | 1820 (352) | 1/1 |
| stq25:long@daily-main-1 | off | 23,400 | 3,674 | 746 | 304 | 304 | 6.4s | 11s | 3296 (0) | 2/2 |
| stq25:long@daily-main-1 | on | 23,400 | 3,525 | 497 | 361 | 158 | 6.6s | 25s | 8962 (5070) | 2/2 |
| stq25:long@daily-release-1 | off | 23,401 | 3,590 | 703 | 314 | 314 | 6.5s | 12s | 3714 (0) | 2/2 |
| stq25:long@daily-release-1 | on | 23,400 | 3,461 | 478 | 389 | 131 | 6.8s | 37s | 14551 (9725) | 2/2 |
| stq25:long@daily-main-2 | off | 23,400 | 3,601 | 757 | 314 | 314 | 6.5s | 11s | 3491 (0) | 2/2 |
| stq25:long@daily-main-2 | on | 23,399 | 3,533 | 490 | 355 | 180 | 6.6s | 24s | 8564 (4221) | 2/2 |
| stq25:long@daily-release-2 | off | 23,400 | 3,545 | 686 | 298 | 298 | 6.6s | 12s | 3480 (0) | 2/2 |
| stq25:long@daily-release-2 | on | 23,399 | 3,471 | 461 | 348 | 144 | 6.7s | 28s | 9634 (5652) | 2/2 |
| inkling-ora:64k@inkling-ora-quiet-off | off | 30,203 | 3,045 | 192 | 147 | 36 | 9.9s | 42s | 6144 (4624) | 2/2 |
| muse-gguf2:long@cpu-muse-iq2s-nodraft | off | 22,060 | 2,437 | 65 | 50 | 39 | 9.1s | 40s | 2017 (471) | 1/1 |
| inkling-ora:64k@cpu-inkling-ora | off | 30,205 | 3,001 | 184 | 142 | 0 | 10.1s | 43s | 6144 (6142) | 0/1 |
| inkling-q2:64k@inkling-q2kxl-off | off | 30,204 | 2,772 | 167 | 129 | 8 | 10.9s | 48s | 6144 (5764) | 0/2 |
| muse-gguf2:long@muse-iq2s-128k-off | off | 22,058 | 2,433 | 186 | 98 | 78 | 9.1s | 19s | 1903 (382) | 2/2 |
| muse-gguf2:long@cpu-muse-iq2s-nodraft-128k | off | 22,059 | 2,528 | 68 | 53 | 39 | 8.7s | 41s | 2181 (587) | 1/1 |
| muse-gguf2:long@cpu-muse-iq2s-tb2 | off | 22,056 | 2,463 | 206 | 115 | 93 | 9.0s | 20s | 2313 (441) | 1/1 |
| muse-gguf2:long@cpu-muse-iq2s-poll0 | off | 22,058 | 2,462 | 190 | 107 | 83 | 9.0s | 20s | 2172 (484) | 1/1 |
| ornith:long@cpu-ornith-tb2 | off | 23,390 | 6,197 | 107 | 92 | 92 | 3.8s | 27s | 2435 (-) | 1/1 |
| inkling-ora:64k@cpu-inkling-ora-tb2 | off | 30,202 | 3,082 | 200 | 152 | 0 | 9.8s | 40s | 6144 (6142) | 0/1 |
| muse25:long@cpu-muse | off | 22,059 | 4,077 | 332 | 176 | 132 | 5.4s | 12s | 2024 (506) | 1/1 |
| stq25:long@cpu-daily | off | 23,401 | 3,632 | 834 | 333 | 333 | 6.4s | 11s | 3575 (0) | 1/1 |
| muse-gguf2:long@muse-iq2s-64k-quiet-off | off | 22,057 | 2,451 | 193 | 100 | 78 | 9.0s | 19s | 1880 (416) | 2/2 |
| muse-gguf2:long@muse-iq2s-nodraft-quiet-off | off | 22,057 | 2,495 | 68 | 52 | 42 | 8.8s | 38s | 1991 (402) | 2/2 |
| nanbeige:long@cpu-nanbeige-tb2 | off | 27,756 | 3,320 | 62 | 50 | 50 | 8.4s | 44s | 2241 (-) | 0/1 |
| muse-gguf2:long@cpu-muse-iq2s-nodraft-tb2 | off | 22,059 | 2,455 | 68 | 53 | 41 | 9.0s | 40s | 2138 (492) | 1/1 |
| muse-l0xre:64k@muse-l0xre-off | off | 22,058 | 1,955 | 220 | 97 | 74 | 12.4s | 22s | 2011 (499) | 2/2 |
| muse-l0xre:64k@muse-l0xre-low-off | off | 22,058 | 1,732 | 227 | 98 | 74 | 12.7s | 22s | 2196 (530) | 1/1 |
| inkling-ora:64k@inkling-ora-budget0-off | off | 30,204 | 2,432 | 186 | 101 | 100 | 12.4s | 27s | 2756 (16) | 2/2 |
| muse-l0xre:64k@cpu-muse-l0xre-tb2 | off | 22,059 | 2,286 | 222 | 111 | 96 | 9.7s | 19s | 2160 (296) | 1/1 |
| muse-l0xre:64k@muse-l0xre-8k | on | 22,058 | 2,526 | 168 | 151 | 33 | 8.8s | 87s | 13190 (10340) | 2/2 |
| ornith:long@cores-ornith-asked-1 | off | 23,388 | 6,178 | 107 | 93 | 93 | 3.8s | 29s | 2677 (-) | 1/1 |
| ornith:long@cores-ornith-windows-1 | off | 23,390 | 6,164 | 107 | 86 | 86 | 3.8s | 19s | 1629 (-) | 1/1 |
| ornith:long@cores-ornith-asked-2 | off | 23,390 | 6,168 | 107 | 92 | 92 | 3.8s | 28s | 2575 (-) | 1/1 |
| ornith:long@cores-ornith-windows-2 | off | 23,390 | 6,159 | 107 | 91 | 91 | 3.8s | 26s | 2337 (-) | 1/1 |
| muse-gguf2:long@cores-muse46-asked-1 | off | 22,059 | 1,689 | 16 | 15 | 12 | 13.1s | 131s | 1931 (374) | 1/1 |
| muse-gguf2:long@cores-muse46-windows-1 | off | 22,061 | 1,698 | 16 | 14 | 11 | 13.0s | 129s | 1835 (418) | 1/1 |
| muse-gguf2:long@cores-muse46-asked-2 | off | 22,059 | 1,692 | 17 | 16 | 13 | 13.0s | 124s | 1927 (339) | 1/1 |
| muse-gguf2:long@cores-muse46-windows-2 | off | 22,058 | 1,687 | 16 | 14 | 10 | 13.1s | 131s | 1827 (470) | 1/1 |
| muse-gguf2:long@cores-muse46-15t-asked-1 | off | 22,060 | 1,791 | 62 | 45 | 36 | 12.3s | 45s | 2012 (401) | 1/1 |
| muse-gguf2:long@cores-muse46-15t-windows-1 | off | 22,060 | 1,785 | 58 | 41 | 32 | 12.4s | 42s | 1727 (385) | 1/1 |
| muse-gguf2:long@cores-muse46-15t-asked-2 | off | 22,062 | 1,792 | 57 | 43 | 32 | 12.3s | 48s | 2045 (521) | 1/1 |
| muse-gguf2:long@cores-muse46-15t-windows-2 | off | 22,058 | 1,787 | 57 | 43 | 34 | 12.3s | 49s | 2110 (429) | 1/1 |
| muse-gguf2:long@cores-muse46-24t-asked-1 | off | 22,060 | 1,788 | 69 | 49 | 39 | 12.3s | 42s | 2054 (410) | 1/1 |
| muse-gguf2:long@cores-muse46-24t-windows-1 | off | 22,058 | 1,787 | 72 | 50 | 41 | 12.3s | 40s | 1993 (356) | 1/1 |
| minicpm:long@cores-minicpm64-asked-1 | off | 24,019 | 7,209 | 370 | 229 | 229 | 3.3s | 9s | 1991 (-) | 1/1 |
| minicpm:long@cores-minicpm64-windows-1 | off | 24,020 | 7,166 | 404 | 277 | 277 | 3.4s | 11s | 2946 (-) | 1/1 |
| minicpm:long@cores-minicpm64-asked-2 | off | 24,018 | 7,170 | 450 | 311 | 311 | 3.3s | 11s | 3349 (-) | 1/1 |
| minicpm:long@cores-minicpm64-windows-2 | off | 24,019 | 7,222 | 436 | 324 | 324 | 3.3s | 13s | 4179 (-) | 1/1 |
| bonsai:long@cpu-bonsai-tb2-64k | off | 23,390 | 2,465 | 231 | 140 | 140 | 9.5s | 24s | 3389 (-) | 1/1 |
| muse-l0xre2:64k@muse-l0xre2-off | off | 22,061 | 3,040 | 228 | 133 | 98 | 7.3s | 17s | 2310 (598) | 2/2 |
| ornith:long@b13792-ornith | off | 23,390 | 6,149 | 109 | 87 | 87 | 3.8s | 19s | 1641 (-) | 1/1 |
| minicpm:long@b13792-minicpm-64k | off | 24,020 | 7,176 | 363 | 240 | 240 | 3.3s | 10s | 2374 (-) | 1/1 |
| muse-gguf2:long@b13792-muse-iq2s | off | 22,058 | 2,453 | 187 | 98 | 76 | 9.0s | 19s | 1850 (423) | 1/1 |
| muse-l0xre2:64k@muse-l0xre2-8k | on | 22,059 | 3,040 | 188 | 169 | 51 | 7.3s | 70s | 11784 (8206) | 2/2 |
| inkling-ora:64k@b13792-inkling-ora | off | 30,204 | 3,092 | 202 | 153 | 0 | 9.8s | 40s | 6144 (6142) | 0/1 |
| muse-gguf2:long@muse-iq2s-budget0-off | off | 22,059 | 2,429 | 326 | 124 | 123 | 9.1s | 15s | 1819 (15) | 2/2 |

| Config | Prompt tokens | Prompt read tok/s (client) | server | TTFT |
|---|---:|---:|---:|---:|
| muse-gguf2:long@muse-iq2s-64k-off | 26,012 | 2,314 | 2,322 | 11.2s |
| muse-gguf2:long@muse-iq2s-64k-off | 48,352 | 2,296 | 2,304 | 21.1s |
| muse-gguf2:long@fit-draftkv8 | 26,011 | 2,376 | 2,384 | 10.9s |
| muse-gguf2:long@fit-ub256 | 26,012 | 2,153 | 2,160 | 12.1s |
| muse-gguf2:long@fit-32k | 26,013 | 2,226 | 2,232 | 11.7s |
| muse-gguf2:long@fit-nodraft | 26,012 | 2,453 | 2,465 | 10.6s |
| inkling-ora:64k@inkling-ora-off | 25,877 | 3,030 | 3,055 | 8.5s |
| inkling-ora:64k@inkling-ora-off | 48,215 | 2,789 | 2,804 | 17.3s |
| muse-gguf2:long@fit-ngl46 | 26,014 | 1,735 | 1,746 | 15.0s |
| muse25:long@muse-off | 26,012 | 3,734 | 3,772 | 7.0s |
| muse25:long@muse-off | 97,534 | 3,074 | 3,080 | 31.7s |
| muse-gguf2:long@muse-iq2s-nodraft-off | 26,013 | 2,468 | 2,480 | 10.5s |
| muse-gguf2:long@muse-iq2s-nodraft-off | 48,351 | 2,371 | 2,381 | 20.4s |
| muse-gguf3:long@muse-iq3xxs-off | 26,011 | 2,376 | 2,384 | 10.9s |
| muse-gguf3:long@muse-iq3xxs-off | 97,532 | 2,091 | 2,097 | 46.6s |
| stq25:long@daily-main-1 | 32,971 | 4,179 | 4,193 | 7.9s |
| stq25:long@daily-main-1 | 123,697 | 4,431 | 4,443 | 27.9s |
| stq25:long@daily-release-1 | 32,972 | 4,111 | 4,127 | 8.0s |
| stq25:long@daily-release-1 | 123,697 | 4,292 | 4,301 | 28.8s |
| stq25:long@daily-main-2 | 32,971 | 4,201 | 4,211 | 7.8s |
| stq25:long@daily-main-2 | 123,697 | 4,491 | 4,502 | 27.5s |
| stq25:long@daily-release-2 | 32,970 | 4,101 | 4,115 | 8.0s |
| stq25:long@daily-release-2 | 123,697 | 4,290 | 4,300 | 28.8s |
| inkling-ora:64k@inkling-ora-quiet-off | 25,875 | 3,100 | 3,120 | 8.3s |
| inkling-ora:64k@inkling-ora-quiet-off | 48,214 | 2,816 | 2,827 | 17.1s |
| inkling-q2:64k@inkling-q2kxl-off | 25,876 | 3,020 | 3,042 | 8.6s |
| inkling-q2:64k@inkling-q2kxl-off | 48,214 | 2,767 | 2,777 | 17.4s |
| muse-gguf2:long@muse-iq2s-128k-off | 26,011 | 2,418 | 2,426 | 10.8s |
| muse-gguf2:long@muse-iq2s-128k-off | 97,532 | 2,120 | 2,127 | 46.0s |
| muse-gguf2:long@muse-iq2s-64k-quiet-off | 26,013 | 2,430 | 2,439 | 10.7s |
| muse-gguf2:long@muse-iq2s-64k-quiet-off | 48,352 | 2,337 | 2,345 | 20.7s |
| muse-gguf2:long@muse-iq2s-nodraft-quiet-off | 26,012 | 2,481 | 2,492 | 10.5s |
| muse-gguf2:long@muse-iq2s-nodraft-quiet-off | 48,353 | 2,384 | 2,392 | 20.3s |
| muse-l0xre:64k@muse-l0xre-off | 26,012 | 2,533 | 2,539 | 10.3s |
| muse-l0xre:64k@muse-l0xre-off | 48,352 | 2,581 | 2,588 | 18.8s |
| muse-l0xre:64k@muse-l0xre-low-off | 48,352 | 2,746 | 2,755 | 17.6s |
| inkling-ora:64k@inkling-ora-budget0-off | 25,876 | 2,620 | 2,640 | 9.9s |
| muse-l0xre2:64k@muse-l0xre2-off | 26,012 | 3,115 | 3,129 | 8.3s |
| muse-l0xre2:64k@muse-l0xre2-off | 48,354 | 3,078 | 3,090 | 15.7s |
| ornith:long@b13792-ornith | 32,961 | 5,976 | 6,004 | 5.5s |
| minicpm:long@b13792-minicpm-64k | 25,875 | 6,989 | 7,059 | 3.7s |
| muse-gguf2:long@b13792-muse-iq2s | 26,013 | 2,430 | 2,437 | 10.7s |
| inkling-ora:64k@b13792-inkling-ora | 25,876 | 3,112 | 3,136 | 8.3s |
| muse-gguf2:long@muse-iq2s-budget0-off | 26,013 | 2,420 | 2,432 | 10.7s |

Long context (reasoning off): read the prompt, then copy out 60 of its records from 10%, 50% and 90% of the way in. Recall = share of those 60 lines written word for word.

| Config | Prompt tokens | read tok/s | TTFT | write tok/s (client) | server | drafts accepted | tokens | recall (median) | each run | by place, all runs (10% / 50% / 90%) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| stq25:long@main-recall | longctx_128k | failed: ConnectionResetError: [WinError 10054] An existing connection was forcibly closed by the remote host | | | | | | | | |

Accuracy (scripts/evals.py): GSM8K graded on the final number, HumanEval by running its tests on the function written, MATH-500 and AIME 2025 on the last \boxed{} answer. Public sets, likely in the training data: compare modes, not models. Write = median output tok/s per answer; overall = all output tokens / wall time.

| Config | Reasoning | Set | right | accuracy | write tok/s | overall tok/s | tokens / answer (think) | hit max_tokens | failed |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| stq25:long@main-evals-off | off | humaneval | 153/164 | 93.3% | 754 | 239 | 166 (0) | 0 | 0 |
| stq25:long@main-evals-off | off | math500 | 462/500 | 92.4% | 662 | 457 | 302 (0) | 11 | 0 |
| stq25:long@main-evals-off | off | aime25 | 12/30 | 40.0% | 651 | 586 | 1456 (0) | 4 | 0 |
