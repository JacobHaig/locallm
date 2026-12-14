| Config | Reasoning | prose | code | struct | edit | game tok/s | game tokens (think) | game time | parses | GPU % / W (game) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|

Agent task (read a codebase, write a feature): read = prompt tokens / time to first token, write = output tok/s while streaming, total = output tokens / wall time, answer = visible (non-reasoning) tokens / wall time.

| Config | Reasoning | prompt tokens | read tok/s | write tok/s | total tok/s | answer tok/s | TTFT | wall time | tokens (think) | parses |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| nvfp4:long@c8k-1 | off | 23,400 | 16,211 | 512 | 420 | 420 | 1.4s | 8s | 3208 (0) | 3/3 |
| nvfp4:long@c4k-1 | off | 23,401 | 16,423 | 531 | 433 | 433 | 1.4s | 9s | 3711 (0) | 3/3 |
| nvfp4:long@c6k-1 | off | 23,400 | 16,073 | 503 | 423 | 423 | 1.5s | 9s | 3644 (0) | 3/3 |
| nvfp4:long@c8k-2 | off | 23,400 | 16,664 | 515 | 429 | 429 | 1.4s | 8s | 3543 (0) | 3/3 |
| nvfp4:long@c4k-2 | off | 23,399 | 16,005 | 521 | 423 | 423 | 1.5s | 9s | 3585 (0) | 3/3 |
| nvfp4:long@c6k-2 | off | 23,401 | 16,452 | 506 | 419 | 419 | 1.4s | 8s | 3452 (0) | 3/3 |
| nvfp4:long@c8k-3 | off | 23,399 | 16,318 | 512 | 428 | 428 | 1.4s | 8s | 3404 (0) | 3/3 |
| nvfp4:long@c4k-3 | off | 23,401 | 15,639 | 514 | 419 | 419 | 1.5s | 9s | 3873 (0) | 3/3 |
| nvfp4:long@c6k-3 | off | 23,401 | 15,803 | 520 | 426 | 426 | 1.5s | 8s | 3444 (0) | 3/3 |

| Config | Prompt tokens | Prompt read tok/s (client) | server | TTFT |
|---|---:|---:|---:|---:|
| nvfp4:long@c8k-1 | 32,971 | 18,563 | 18,946 | 1.8s |
| nvfp4:long@c8k-1 | 135,186 | 12,259 | 12,394 | 12.8s |
| nvfp4:long@c4k-1 | 32,969 | 15,884 | 16,449 | 2.1s |
| nvfp4:long@c4k-1 | 135,184 | 15,886 | 16,059 | 8.5s |
| nvfp4:long@c6k-1 | 32,972 | 16,551 | 17,013 | 2.0s |
| nvfp4:long@c6k-1 | 135,185 | 16,619 | 16,960 | 8.1s |
| nvfp4:long@c8k-2 | 32,970 | 18,403 | 18,845 | 1.8s |
| nvfp4:long@c8k-2 | 135,185 | 15,934 | 16,143 | 8.5s |
| nvfp4:long@c4k-2 | 32,972 | 15,831 | 16,322 | 2.1s |
| nvfp4:long@c4k-2 | 135,184 | 15,734 | 15,903 | 8.6s |
| nvfp4:long@c6k-2 | 32,970 | 17,063 | 17,434 | 1.9s |
| nvfp4:long@c6k-2 | 135,186 | 16,508 | 16,682 | 8.2s |
| nvfp4:long@c8k-3 | 32,971 | 17,843 | 18,385 | 1.8s |
| nvfp4:long@c8k-3 | 135,184 | 17,212 | 17,407 | 7.9s |
| nvfp4:long@c4k-3 | 32,970 | 15,679 | 16,049 | 2.1s |
| nvfp4:long@c4k-3 | 135,185 | 15,052 | 15,206 | 9.0s |
| nvfp4:long@c6k-3 | 32,972 | 16,080 | 16,477 | 2.1s |
| nvfp4:long@c6k-3 | 135,186 | 16,439 | 16,609 | 8.2s |
