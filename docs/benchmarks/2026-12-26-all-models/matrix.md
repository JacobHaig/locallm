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
