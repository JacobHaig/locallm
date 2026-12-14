| Config | Reasoning | prose | code | struct | edit | game tok/s | game tokens (think) | game time | parses | GPU % / W (game) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|

Agent task (read a codebase, write a feature): read = prompt tokens / time to first token, write = output tok/s while streaming, total = output tokens / wall time, answer = visible (non-reasoning) tokens / wall time.

| Config | Reasoning | prompt tokens | read tok/s | write tok/s | total tok/s | answer tok/s | TTFT | wall time | tokens (think) | parses |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| nvfp4:long@m945-main-1 | off | 23,400 | 14,467 | 512 | 423 | 423 | 1.6s | 9s | 3833 (0) | 3/3 |
| nvfp4:long@m945-no945-1 | off | 23,402 | 15,667 | 548 | 441 | 441 | 1.5s | 8s | 3378 (0) | 3/3 |
| nvfp4:long@m945-main-2 | off | 23,400 | 14,805 | 534 | 425 | 425 | 1.6s | 8s | 3528 (0) | 3/3 |
| nvfp4:long@m945-no945-2 | off | 23,400 | 14,444 | 539 | 426 | 426 | 1.6s | 8s | 3328 (0) | 3/3 |
| nvfp4:long@m945-main-3 | off | 23,400 | 15,661 | 536 | 436 | 436 | 1.5s | 8s | 3314 (0) | 3/3 |
| nvfp4:long@m945-no945-3 | off | 23,400 | 15,412 | 526 | 428 | 428 | 1.5s | 8s | 3361 (0) | 3/3 |

| Config | Prompt tokens | Prompt read tok/s (client) | server | TTFT |
|---|---:|---:|---:|---:|
