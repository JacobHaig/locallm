Overall speed: the mean over the six tasks (prose, code, JSON, edit, game, agent) of each task's median write tok/s and total tok/s (output tokens / the whole request, reading included). Configs that ran fewer tasks are left out. "lookup table" fails even at 0 KiB: the engine reads its n-gram table from the SSD as started, and llama.cpp's reads of its mapped table never reach its counters (BIBLE B-341).

| Config | Reasoning | average write tok/s | average total tok/s | tasks | no SSD (reads per token in tests: files + page faults) |
|---|---|---:|---:|---:|---|
| neutrino:64k@neutrino-check | off | 277 | 214 | 6/6 | **no**: paging (0 KiB/token) |

| Config | Reasoning | prose | code | struct | edit | game tok/s | game tokens (think) | game time | parses | GPU % / W (game) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| neutrino:64k@neutrino-check | off | 177 | 292 | 301 | 412 | 240 | 343 (0) | 2s | 0/1 | 57 / 117 |

Agent task (read a codebase, write a feature): read = prompt tokens / time to first token, write = output tok/s while streaming, total = output tokens / wall time, answer = visible (non-reasoning) tokens / wall time.

| Config | Reasoning | prompt tokens | read tok/s | write tok/s | total tok/s | answer tok/s | TTFT | wall time | tokens (think) | parses |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| neutrino:64k@neutrino-check | off | 30,224 | 4,795 | 241 | 97 | 97 | 6.3s | 11s | 1023 (0) | 1/1 |
| neutrino:64k@neutrino-think | on | 30,226 | 6,233 | 186 | 172 | 42 | 4.8s | 63s | 10854 (8190) | 1/1 |

| Config | Prompt tokens | Prompt read tok/s (client) | server | TTFT |
|---|---:|---:|---:|---:|
| neutrino:64k@neutrino-check | 25,898 | 6,418 | - | 4.0s |
