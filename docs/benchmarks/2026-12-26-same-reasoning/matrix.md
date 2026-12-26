Overall speed: the mean over the six tasks (prose, code, JSON, edit, game, agent) of each task's median write tok/s and total tok/s (output tokens / the whole request, reading included). Configs that ran fewer tasks are left out. "lookup table" fails even at 0 KiB: the engine reads its n-gram table from the SSD as started, and llama.cpp's reads of its mapped table never reach its counters (BIBLE B-341).

| Config | Reasoning | average write tok/s | average total tok/s | tasks | no SSD (reads per token in tests: files + page faults) |
|---|---|---:|---:|---:|---|
| muse25:long@muse-8k | on | 279 | 271 | 6/6 | yes (0 KiB/token) |
| minicpm:long@minicpm-8k | on | 375 | 369 | 6/6 | yes (0 KiB/token) |
| muse25:long@muse-8k-release | on | 268 | 259 | 6/6 | yes (0 KiB/token) |
| muse25:long@muse-2k | on | 288 | 270 | 6/6 | yes (0 KiB/token) |
| minicpm:long@minicpm-2k | on | 360 | 347 | 6/6 | yes (0 KiB/token) |
| muse25:long@muse-free | on | 301 | 292 | 6/6 | yes (0 KiB/token) |
| minicpm:long@minicpm-free | on | 386 | 380 | 6/6 | yes (0 KiB/token) |
| minicpm:long@minicpm-8k-said | on | 378 | 371 | 6/6 | yes (0 KiB/token) |
| minicpm:long@minicpm-2k-said | on | 353 | 343 | 6/6 | yes (0 KiB/token) |

| Config | Reasoning | prose | code | struct | edit | game tok/s | game tokens (think) | game time | parses | GPU % / W (game) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| muse25:long@muse-8k | on | 322 | 234 | 352 | 322 | 213 | 9613 (8192) | 45s | 2/2 | 98 / 355 |
| minicpm:long@minicpm-8k | on | 411 | 365 | 443 | 402 | 332 | 10366 (8190) | 31s | 2/2 | 85 / 245 |
| muse25:long@muse-8k-release | on | 335 | 189 | 327 | 340 | 202 | 9259 (7917) | 46s | 2/2 | 97 / 338 |
| muse25:long@muse-2k | on | 255 | 227 | 342 | 367 | 260 | 4048 (2048) | 16s | 2/2 | 96 / 347 |
| minicpm:long@minicpm-2k | on | 323 | 345 | 448 | 371 | 374 | 15420 (2047) | 43s | 2/2 | 86 / 250 |
| muse25:long@muse-free | on | 333 | 273 | 381 | 350 | 220 | 11796 (10198) | 54s | 2/2 | 98 / 356 |
| minicpm:long@minicpm-free | on | 442 | 401 | 453 | 395 | 318 | 23449 (22081) | 74s | 2/2 | 86 / 253 |
| minicpm:long@minicpm-8k-said | on | 417 | 344 | 454 | 382 | 348 | 9581 (8204) | 28s | 2/2 | 85 / 244 |
| minicpm:long@minicpm-2k-said | on | 321 | 312 | 383 | 387 | 404 | 8319 (2062) | 21s | 2/2 | 84 / 239 |

Agent task (read a codebase, write a feature): read = prompt tokens / time to first token, write = output tok/s while streaming, total = output tokens / wall time, answer = visible (non-reasoning) tokens / wall time.

| Config | Reasoning | prompt tokens | read tok/s | write tok/s | total tok/s | answer tok/s | TTFT | wall time | tokens (think) | parses |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| muse25:long@muse-8k | on | 22,059 | 3,635 | 231 | 206 | 61 | 6.1s | 57s | 11645 (8192) | 2/2 |
| minicpm:long@minicpm-8k | on | 24,017 | 7,210 | 301 | 272 | 55 | 3.3s | 35s | 9477 (7572) | 2/2 |
| muse25:long@muse-8k-release | on | 22,058 | 2,632 | 218 | 188 | 55 | 8.4s | 62s | 11564 (8192) | 2/2 |
| muse25:long@muse-2k | on | 22,058 | 3,642 | 278 | 204 | 115 | 6.1s | 23s | 4676 (2048) | 2/2 |
| minicpm:long@minicpm-2k | on | 24,017 | 7,233 | 297 | 230 | 92 | 3.3s | 15s | 3436 (2047) | 2/2 |
| muse25:long@muse-free | on | 22,058 | 3,627 | 245 | 223 | 55 | 6.1s | 68s | 15170 (11468) | 2/2 |
| minicpm:long@minicpm-free | on | 24,017 | 7,231 | 308 | 280 | 47 | 3.3s | 37s | 10470 (8707) | 2/2 |
| minicpm:long@minicpm-8k-said | on | 24,017 | 7,195 | 326 | 288 | 52 | 3.3s | 29s | 8440 (6928) | 2/2 |
| minicpm:long@minicpm-2k-said | on | 24,017 | 7,154 | 309 | 260 | 159 | 3.4s | 21s | 5681 (2062) | 2/2 |

| Config | Prompt tokens | Prompt read tok/s (client) | server | TTFT |
|---|---:|---:|---:|---:|
