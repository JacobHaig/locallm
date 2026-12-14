| Config | Reasoning | prose | code | struct | edit | game tok/s | game tokens (think) | game time | parses | GPU % / W (game) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|

Agent task (read a codebase, write a feature): read = prompt tokens / time to first token, write = output tok/s while streaming, total = output tokens / wall time, answer = visible (non-reasoning) tokens / wall time.

| Config | Reasoning | prompt tokens | read tok/s | write tok/s | total tok/s | answer tok/s | TTFT | wall time | tokens (think) | parses |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| nvfp4:long@pw-pool15-1 | off | 23,401 | 13,481 | 539 | 431 | 431 | 1.7s | 9s | 3758 (0) | 3/3 |
| nvfp4:long@pw-pool8-1 | off | 23,401 | 12,573 | 478 | 381 | 381 | 1.9s | 9s | 3509 (0) | 3/3 |
| nvfp4:long@pw-pool23-1 | off | 23,400 | 13,939 | 471 | 374 | 374 | 1.7s | 10s | 3775 (0) | 3/3 |
| nvfp4:long@pw-pool15-2 | off | 23,401 | 13,402 | 525 | 402 | 402 | 1.7s | 8s | 3452 (0) | 3/3 |
| nvfp4:long@pw-pool8-2 | off | 23,401 | 13,067 | 489 | 404 | 404 | 1.8s | 10s | 4197 (0) | 2/2 |
| nvfp4:long@pw-pool23-2 | off | 23,400 | 13,185 | 434 | 353 | 353 | 1.8s | 10s | 3382 (0) | 2/2 |

| Config | Prompt tokens | Prompt read tok/s (client) | server | TTFT |
|---|---:|---:|---:|---:|
