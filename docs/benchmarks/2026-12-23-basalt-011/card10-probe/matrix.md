Overall speed: the mean over the six tasks (prose, code, JSON, edit, game, agent) of each task's median write tok/s and total tok/s (output tokens / the whole request, reading included). Configs that ran fewer tasks are left out. "lookup table" fails even at 0 KiB: the engine reads its n-gram table from the SSD as started, and llama.cpp's reads of its mapped table never reach its counters (BIBLE B-341).

| Config | Reasoning | average write tok/s | average total tok/s | tasks | no SSD (reads per token in tests: files + page faults) |
|---|---|---:|---:|---:|---|

| Config | Reasoning | prose | code | struct | edit | game tok/s | game tokens (think) | game time | parses | GPU % / W (game) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|

Agent task (read a codebase, write a feature): read = prompt tokens / time to first token, write = output tok/s while streaming, total = output tokens / wall time, answer = visible (non-reasoning) tokens / wall time.

| Config | Reasoning | prompt tokens | read tok/s | write tok/s | total tok/s | answer tok/s | TTFT | wall time | tokens (think) | parses |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| inkling-gguf:64k@moe | off | 30,206 | 1,299 | 37 | 33 | 33 | 23.3s | 188s | 6144 (-) | 0/1 |
| inkling-gguf:64k@t8 | off | 30,206 | 915 | 27 | 24 | 24 | 33.0s | 256s | 6144 (-) | 0/1 |

| Config | Prompt tokens | Prompt read tok/s (client) | server | TTFT |
|---|---:|---:|---:|---:|
| inkling-gguf:64k@moe | 25,877 | 1,301 | 1,306 | 19.9s |
| inkling-gguf:64k@t8 | 25,874 | 982 | 987 | 26.3s |
| inkling-gguf:64k@np1 | 25,878 | 1,177 | 1,181 | 22.0s |
| inkling-gguf:64k@np1-moe | 25,877 | 2,392 | 2,421 | 10.8s |
| inkling-gguf:64k@np1-moe-share | 25,879 | 2,387 | 2,404 | 10.8s |
| inkling-gguf:64k@np1-moe-share75 | 25,879 | 2,381 | 2,400 | 10.9s |
| inkling-gguf:64k@full | 25,877 | 2,449 | 2,461 | 10.6s |
| inkling-gguf:64k@full-moe | 25,879 | 2,843 | 2,864 | 9.1s |
| inkling-gguf:64k@np1-moe-share95 | 25,880 | 2,403 | 2,425 | 10.8s |
| inkling-gguf:64k@full-moe-share75 | 25,880 | 2,815 | 2,839 | 9.2s |
