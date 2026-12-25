Overall speed: the mean over the six tasks (prose, code, JSON, edit, game, agent) of each task's median write tok/s and total tok/s (output tokens / the whole request, reading included). Configs that ran fewer tasks are left out. "lookup table" fails even at 0 KiB: the engine reads its n-gram table from the SSD as started, and llama.cpp's reads of its mapped table never reach its counters (BIBLE B-341).

| Config | Reasoning | average write tok/s | average total tok/s | tasks | no SSD (reads per token in tests: files + page faults) |
|---|---|---:|---:|---:|---|
| muse25:long@muse | off | 310 | 257 | 6/6 | yes (0 KiB/token) |
| muse25:long@muse | on | 215 | 199 | 6/6 | yes (0 KiB/token) |
| inkling-gguf3x:long@inkling-card | off | 166 | 155 | 6/6 | yes (0 KiB/token) |
| inkling-gguf3x:long@inkling-card | on | 162 | 155 | 6/6 | yes (0 KiB/token) |
| inkling-gguf3x:long@inkling-half | off | 45 | 38 | 6/6 | yes (0 KiB/token) |
| inkling-gguf3x:long@inkling-half | on | 42 | 35 | 6/6 | yes (0 KiB/token) |
| bonsai:long@bonsai | off | 229 | 206 | 6/6 | yes (0 KiB/token) |
| bonsai:long@bonsai | on | 166 | 160 | 6/6 | yes (0 KiB/token) |
| ornith:long@ornith | off | 113 | 109 | 6/6 | yes (0 KiB/token) |
| ornith:long@ornith | on | 113 | 112 | 6/6 | yes (0 KiB/token) |
| minicpm:long@minicpm | off | 420 | 388 | 6/6 | yes (0 KiB/token) |
| minicpm:long@minicpm | on | 294 | 288 | 6/6 | yes (0 KiB/token) |
| nanbeige:long@nanbeige | off | 110 | 107 | 6/6 | yes (0 KiB/token) |
| nanbeige:long@nanbeige | on | 105 | 104 | 6/6 | yes (0 KiB/token) |
| stq25:long@daily | off | 664 | 537 | 6/6 | yes (0 KiB/token) |
| stq25:long@daily | on | 508 | 443 | 6/6 | yes (0 KiB/token) |
| inkling:long@inkling-basalt | off | 264 | 238 | 6/6 | yes (0 KiB/token) |
| inkling:long@inkling-basalt | on | 247 | 224 | 6/6 | yes (0 KiB/token) |
| bonsai-q2:long@bonsai-q2 | off | 161 | 148 | 6/6 | yes (0 KiB/token) |
| bonsai-q2:long@bonsai-q2 | on | 116 | 113 | 6/6 | yes (0 KiB/token) |
| bonsai:long@bonsai-think8k | on | 169 | 161 | 6/6 | yes (0 KiB/token) |
| ornith:long@ornith-think8k | on | 114 | 113 | 6/6 | yes (0 KiB/token) |

| Config | Reasoning | prose | code | struct | edit | game tok/s | game tokens (think) | game time | parses | GPU % / W (game) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| muse25:long@muse | off | 127 | 275 | 349 | 509 | 289 | 2229 (355) | 8s | 2/2 | 94 / 319 |
| muse25:long@muse | on | 130 | 206 | 252 | 301 | 194 | 13528 (11980) | 70s | 2/2 | 98 / 337 |
| inkling-gguf3x:long@inkling-card | off | 113 | 149 | 172 | 205 | 177 | 4023 (-) | 23s | 2/2 | 84 / 257 |
| inkling-gguf3x:long@inkling-card | on | 119 | 180 | 157 | 173 | 178 | 11075 (-) | 62s | 2/2 | 84 / 261 |
| inkling-gguf3x:long@inkling-half | off | 30 | 39 | 43 | 52 | 46 | 5712 (-) | 125s | 2/2 | 17 / 78 |
| inkling-gguf3x:long@inkling-half | on | 29 | 40 | 37 | 41 | 43 | 10102 (-) | 238s | 2/2 | 17 / 79 |
| bonsai:long@bonsai | off | 153 | 221 | 255 | 276 | 238 | 1893 (-) | 8s | 2/2 | 89 / 276 |
| bonsai:long@bonsai | on | 140 | 165 | 179 | 161 | 183 | 23087 (-) | 129s | 1/2 | 91 / 299 |
| ornith:long@ornith | off | 113 | 113 | 115 | 115 | 115 | 1790 (-) | 16s | 2/2 | 93 / 276 |
| ornith:long@ornith | on | 115 | 115 | 115 | 115 | 112 | 15350 (-) | 137s | 2/2 | 94 / 287 |
| minicpm:long@minicpm | off | 201 | 418 | 439 | 678 | 421 | 2512 (-) | 6s | 1/2 | 81 / 219 |
| minicpm:long@minicpm | on | 192 | 244 | 372 | 278 | 369 | 12053 (-) | 33s | 2/2 | 85 / 245 |
| nanbeige:long@nanbeige | off | 122 | 121 | 120 | 115 | 118 | 2082 (-) | 18s | 1/2 | 93 / 272 |
| nanbeige:long@nanbeige | on | 123 | 123 | 122 | 117 | 93 | 18379 (-) | 198s | 2/2 | 96 / 309 |
| stq25:long@daily | off | 300 | 629 | 675 | 960 | 680 | 2157 (0) | 3s | 2/2 | 88 / 233 |
| stq25:long@daily | on | 309 | 429 | 564 | 748 | 481 | 5423 (3804) | 12s | 2/2 | 95 / 256 |
| inkling:long@inkling-basalt | off | 186 | 241 | 267 | 300 | 330 | 9825 (8236) | 29s | 2/2 | 97 / 236 |
| inkling:long@inkling-basalt | on | 164 | 234 | 264 | 297 | 279 | 15805 (13646) | 57s | 2/2 | 97 / 241 |
| bonsai-q2:long@bonsai-q2 | off | 109 | 167 | 174 | 194 | 168 | 1806 (-) | 11s | 2/2 | 85 / 292 |
| bonsai-q2:long@bonsai-q2 | on | 117 | 104 | 136 | 117 | 114 | 28000 (-) | 245s | 0/2 | 89 / 305 |
| bonsai:long@bonsai-think8k | on | 139 | 171 | 188 | 163 | 178 | 9708 (-) | 55s | 2/2 | 91 / 295 |
| ornith:long@ornith-think8k | on | 116 | 116 | 116 | 116 | 115 | 10050 (-) | 88s | 1/2 | 94 / 286 |

Agent task (read a codebase, write a feature): read = prompt tokens / time to first token, write = output tok/s while streaming, total = output tokens / wall time, answer = visible (non-reasoning) tokens / wall time.

| Config | Reasoning | prompt tokens | read tok/s | write tok/s | total tok/s | answer tok/s | TTFT | wall time | tokens (think) | parses |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| muse25:long@muse | off | 22,058 | 2,611 | 311 | 150 | 120 | 8.4s | 16s | 2451 (496) | 2/2 |
| muse25:long@muse | on | 22,059 | 2,610 | 208 | 184 | 47 | 8.5s | 74s | 13588 (10124) | 2/2 |
| inkling-gguf3x:long@inkling-card | off | 30,203 | 3,051 | 177 | 138 | 138 | 9.9s | 45s | 6144 (-) | 0/2 |
| inkling-gguf3x:long@inkling-card | on | 30,204 | 3,056 | 163 | 146 | 146 | 9.9s | 110s | 16413 (-) | 2/2 |
| inkling-gguf3x:long@inkling-half | off | 30,205 | 1,246 | 58 | 24 | 24 | 24.2s | 88s | 3152 (-) | 0/2 |
| inkling-gguf3x:long@inkling-half | on | 30,204 | 1,248 | 61 | 24 | 24 | 24.2s | 192s | 8025 (-) | 1/2 |
| bonsai:long@bonsai | off | 23,387 | 2,497 | 231 | 142 | 142 | 9.4s | 24s | 3437 (-) | 2/2 |
| bonsai:long@bonsai | on | 23,430 | 2,473 | 169 | 158 | 158 | 9.5s | 152s | 24000 (-) | 0/2 |
| ornith:long@ornith | off | 23,388 | 6,119 | 106 | 85 | 85 | 3.8s | 19s | 1592 (-) | 2/2 |
| ornith:long@ornith | on | 23,387 | 6,150 | 102 | 101 | 101 | 3.8s | 214s | 21567 (-) | 1/2 |
| minicpm:long@minicpm | off | 24,022 | 7,173 | 363 | 235 | 235 | 3.3s | 10s | 2304 (-) | 1/2 |
| minicpm:long@minicpm | on | 24,019 | 7,173 | 310 | 286 | 286 | 3.3s | 44s | 12622 (-) | 2/2 |
| nanbeige:long@nanbeige | off | 27,755 | 3,366 | 61 | 52 | 52 | 8.2s | 53s | 2737 (-) | 0/2 |
| nanbeige:long@nanbeige | on | 27,751 | 3,351 | 54 | 53 | 53 | 8.3s | 328s | 17276 (-) | 2/2 |
| stq25:long@daily | off | 23,399 | 3,631 | 742 | 332 | 332 | 6.4s | 12s | 3875 (0) | 2/2 |
| stq25:long@daily | on | 23,398 | 3,559 | 516 | 367 | 156 | 6.6s | 25s | 9165 (5455) | 2/2 |
| inkling:long@inkling-basalt | off | 30,203 | 8,117 | 259 | 154 | 46 | 3.7s | 14s | 3153 (2232) | 1/2 |
| inkling:long@inkling-basalt | on | 30,206 | 8,051 | 245 | 149 | 31 | 3.8s | 26s | 6771 (5466) | 1/2 |
| bonsai-q2:long@bonsai-q2 | off | 23,389 | 2,206 | 152 | 103 | 103 | 10.6s | 33s | 3381 (-) | 2/2 |
| bonsai-q2:long@bonsai-q2 | on | 23,430 | 2,192 | 108 | 103 | 103 | 10.7s | 229s | 23617 (-) | 2/2 |
| bonsai:long@bonsai-think8k | on | 23,429 | 2,488 | 174 | 151 | 151 | 9.4s | 74s | 11155 (-) | 2/2 |
| ornith:long@ornith-think8k | on | 23,388 | 6,166 | 105 | 102 | 102 | 3.8s | 109s | 11087 (-) | 2/2 |

| Config | Prompt tokens | Prompt read tok/s (client) | server | TTFT |
|---|---:|---:|---:|---:|
| muse25:long@muse | 26,013 | 2,577 | 2,591 | 10.1s |
| muse25:long@muse | 97,533 | 2,161 | 2,166 | 45.1s |
| inkling-gguf3x:long@inkling-card | 25,876 | 3,201 | 3,222 | 8.1s |
| inkling-gguf3x:long@inkling-card | 48,214 | 2,779 | 2,789 | 17.4s |
| inkling-gguf3x:long@inkling-half | 25,875 | 1,446 | 1,454 | 17.9s |
| inkling-gguf3x:long@inkling-half | 97,396 | 1,284 | 1,287 | 75.8s |
| bonsai:long@bonsai | 32,960 | 2,372 | 2,378 | 13.9s |
| bonsai:long@bonsai | 123,687 | 1,604 | 1,606 | 77.1s |
| ornith:long@ornith | 32,959 | 5,947 | 5,978 | 5.5s |
| ornith:long@ornith | 123,687 | 4,520 | 4,527 | 27.4s |
| minicpm:long@minicpm | 25,875 | 6,985 | 7,064 | 3.7s |
| minicpm:long@minicpm | 97,395 | 3,695 | 3,706 | 26.4s |
| nanbeige:long@nanbeige | 32,983 | 3,051 | 3,062 | 10.8s |
| nanbeige:long@nanbeige | 61,311 | 2,037 | 2,039 | 30.1s |
| stq25:long@daily | 32,971 | 4,287 | 4,308 | 7.7s |
| stq25:long@daily | 123,697 | 4,327 | 4,340 | 28.6s |
| inkling:long@inkling-basalt | 25,875 | 7,959 | 8,142 | 3.3s |
| inkling:long@inkling-basalt | 97,397 | 6,698 | 6,763 | 14.5s |
| bonsai-q2:long@bonsai-q2 | 32,958 | 2,042 | 2,045 | 16.1s |
| bonsai-q2:long@bonsai-q2 | 123,686 | 1,383 | 1,384 | 89.4s |
