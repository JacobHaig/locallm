Overall speed: the mean over the six tasks (prose, code, JSON, edit, game, agent) of each task's median write tok/s and total tok/s (output tokens / the whole request, reading included). Configs that ran fewer tasks are left out. "lookup table" fails even at 0 KiB: the engine reads its n-gram table from the SSD as started, and llama.cpp's reads of its mapped table never reach its counters (BIBLE B-341).

| Config | Reasoning | average write tok/s | average total tok/s | tasks | no SSD (reads per token in tests: files + page faults) |
|---|---|---:|---:|---:|---|
| muse25:long@muse | off | 310 | 257 | 6/6 | yes (0 KiB/token) |
| muse25:long@muse | on | 215 | 199 | 6/6 | yes (0 KiB/token) |

| Config | Reasoning | prose | code | struct | edit | game tok/s | game tokens (think) | game time | parses | GPU % / W (game) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| muse25:long@muse | off | 127 | 275 | 349 | 509 | 289 | 2229 (355) | 8s | 2/2 | 94 / 319 |
| muse25:long@muse | on | 130 | 206 | 252 | 301 | 194 | 13528 (11980) | 70s | 2/2 | 98 / 337 |

Agent task (read a codebase, write a feature): read = prompt tokens / time to first token, write = output tok/s while streaming, total = output tokens / wall time, answer = visible (non-reasoning) tokens / wall time.

| Config | Reasoning | prompt tokens | read tok/s | write tok/s | total tok/s | answer tok/s | TTFT | wall time | tokens (think) | parses |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| muse25:long@muse | off | 22,058 | 2,611 | 311 | 150 | 120 | 8.4s | 16s | 2451 (496) | 2/2 |
| muse25:long@muse | on | 22,059 | 2,610 | 208 | 184 | 47 | 8.5s | 74s | 13588 (10124) | 2/2 |

| Config | Prompt tokens | Prompt read tok/s (client) | server | TTFT |
|---|---:|---:|---:|---:|
| muse25:long@muse | 26,013 | 2,577 | 2,591 | 10.1s |
| muse25:long@muse | 97,533 | 2,161 | 2,166 | 45.1s |
