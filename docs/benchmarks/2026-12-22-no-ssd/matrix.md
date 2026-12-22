Overall speed: the mean over the six tasks (prose, code, JSON, edit, game, agent) of each task's median write tok/s and total tok/s (output tokens / the whole request, reading included). Configs that ran fewer tasks are left out. "lookup table" fails even at 0 KiB: the engine reads its n-gram table from the SSD as started, and llama.cpp's reads of its mapped table never reach its counters (BIBLE B-341).

| Config | Reasoning | average write tok/s | average total tok/s | tasks | no SSD (reads per token in tests: files + page faults) |
|---|---|---:|---:|---:|---|
| stq25:long@v0.10.0-daily-1 | off | 597 | 545 | 6/6 | yes (0 KiB/token) |
| stq25:long@807657b-daily-1 | off | 645 | 579 | 6/6 | yes (0 KiB/token) |
| stq25:long@807657b-daily-1 | on | 441 | 390 | 6/6 | yes (0 KiB/token) |

| Config | Reasoning | prose | code | struct | edit | game tok/s | game tokens (think) | game time | parses | GPU % / W (game) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| stq25:long@v0.10.0-daily-1 | off | 263 | 559 | 608 | 871 | 573 | 2157 (0) | 4s | 3/3 | 92 / 232 |
| stq25:long@v0.10.0-daily-1 | on | 284 | 402 | 488 | 742 | 418 | 5267 (3674) | 13s | 2/2 | 46 / 138 |
| stq25:long@807657b-daily-1 | off | 268 | 613 | 643 | 970 | 640 | 2157 (0) | 3s | 3/3 | 94 / 243 |
| stq25:long@807657b-daily-1 | on | 271 | 373 | 531 | 629 | 404 | 9457 (7614) | 26s | 2/2 | 58 / 165 |

Agent task (read a codebase, write a feature): read = prompt tokens / time to first token, write = output tok/s while streaming, total = output tokens / wall time, answer = visible (non-reasoning) tokens / wall time.

| Config | Reasoning | prompt tokens | read tok/s | write tok/s | total tok/s | answer tok/s | TTFT | wall time | tokens (think) | parses |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| stq25:long@v0.10.0-daily-1 | off | 23,401 | 8,270 | 711 | 459 | 459 | 2.8s | 8s | 3838 (0) | 3/3 |
| stq25:long@807657b-daily-1 | off | 23,402 | 8,194 | 736 | 457 | 457 | 2.9s | 8s | 3437 (0) | 3/3 |
| stq25:long@807657b-daily-1 | on | 23,400 | 7,633 | 439 | 379 | 175 | 3.1s | 21s | 8674 (4452) | 3/3 |

| Config | Prompt tokens | Prompt read tok/s (client) | server | TTFT |
|---|---:|---:|---:|---:|
| stq25:long@807657b-daily-1 | 32,972 | 7,725 | 7,777 | 4.3s |
| stq25:long@807657b-daily-1 | 135,186 | 8,363 | 8,396 | 16.2s |
