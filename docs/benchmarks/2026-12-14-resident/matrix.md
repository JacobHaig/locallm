| Config | Reasoning | prose | code | struct | edit | game tok/s | game tokens (think) | game time | parses | GPU % / W (game) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|

Agent task (read a codebase, write a feature): read = prompt tokens / time to first token, write = output tok/s while streaming, total = output tokens / wall time, answer = visible (non-reasoning) tokens / wall time.

| Config | Reasoning | prompt tokens | read tok/s | write tok/s | total tok/s | answer tok/s | TTFT | wall time | tokens (think) | parses |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| nvfp4:long@rb-auto-1 | off | 23,401 | 12,774 | 508 | 404 | 404 | 1.8s | 9s | 3572 (0) | 3/3 |
| nvfp4:long@rb8-1 | off | 23,400 | 11,815 | 523 | 395 | 395 | 2.0s | 9s | 3395 (0) | 3/3 |
| nvfp4:long@rb7.6-1 | off | 23,401 | 11,545 | 497 | 392 | 392 | 2.0s | 10s | 3758 (0) | 3/3 |
| nvfp4:long@rb-auto-2 | off | 23,399 | 15,670 | 536 | 432 | 432 | 1.5s | 8s | 3206 (0) | 3/3 |
| nvfp4:long@rb8-2 | off | 23,401 | 11,907 | 516 | 399 | 399 | 2.0s | 10s | 3829 (0) | 3/3 |
| nvfp4:long@rb7.6-2 | off | 23,400 | 11,213 | 486 | 392 | 392 | 2.1s | 11s | 4143 (0) | 3/3 |

| Config | Prompt tokens | Prompt read tok/s (client) | server | TTFT |
|---|---:|---:|---:|---:|
| nvfp4:long@rb-auto-1 | 32,971 | 15,489 | 15,916 | 2.2s |
| nvfp4:long@rb-auto-1 | 135,186 | 16,189 | 16,438 | 8.4s |
| nvfp4:long@rb8-1 | 32,971 | 13,282 | 13,587 | 2.5s |
| nvfp4:long@rb8-1 | 135,185 | 16,015 | 16,261 | 8.4s |
| nvfp4:long@rb7.6-1 | 32,971 | 14,946 | 15,296 | 2.2s |
| nvfp4:long@rb7.6-1 | 135,184 | 15,637 | 15,889 | 8.6s |
| nvfp4:long@rb-auto-2 | 32,971 | 17,953 | 18,459 | 1.8s |
| nvfp4:long@rb-auto-2 | 135,186 | 17,182 | 17,381 | 7.9s |
| nvfp4:long@rb8-2 | 32,971 | 14,362 | 14,706 | 2.3s |
| nvfp4:long@rb8-2 | 135,184 | 16,293 | 16,561 | 8.3s |
| nvfp4:long@rb7.6-2 | 32,972 | 12,874 | 13,187 | 2.6s |
| nvfp4:long@rb7.6-2 | 135,185 | 15,528 | 15,760 | 8.7s |
