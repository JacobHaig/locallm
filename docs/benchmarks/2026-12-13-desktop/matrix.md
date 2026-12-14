| Config | Reasoning | prose | code | struct | edit | game tok/s | game tokens (think) | game time | parses | GPU % / W (game) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| nvfp4:long@desk | off | 209 | 389 | 482 | 719 | 426 | 2197 (0) | 5s | 3/3 | 91 / 191 |
| nvfp4:long@desk | on | 200 | 269 | 367 | 488 | 328 | 4605 (3043) | 14s | 3/3 | 93 / 195 |
| nvfp4:long@base | off | 167 | 161 | 350 | 491 | 179 | 2273 (0) | 13s | 3/3 | 90 / 120 |
| nvfp4:long@novis | off | 207 | 398 | 517 | 740 | 429 | 2238 (0) | 5s | 3/3 | 92 / 195 |
| nvfp4:long@novis-rr1024 | off | 209 | 381 | 452 | 736 | 420 | 2307 (0) | 6s | 3/3 | 93 / 195 |
| nvfp4:long@base2 | off | 206 | 381 | 497 | 701 | 405 | 2223 (0) | 6s | 3/3 | 92 / 187 |

Agent task (read a codebase, write a feature): read = prompt tokens / time to first token, write = output tok/s while streaming, total = output tokens / wall time, answer = visible (non-reasoning) tokens / wall time.

| Config | Reasoning | prompt tokens | read tok/s | write tok/s | total tok/s | answer tok/s | TTFT | wall time | tokens (think) | parses |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| nvfp4:long@desk | off | 23,401 | 2,995 | 491 | 242 | 242 | 7.8s | 16s | 3819 (0) | 3/3 |
| nvfp4:long@desk | on | 23,400 | 2,852 | 328 | 260 | 104 | 8.2s | 39s | 10086 (6365) | 3/3 |
| nvfp4:long@base | off | 23,402 | 3,007 | 184 | 134 | 134 | 7.8s | 26s | 3533 (0) | 3/3 |
| nvfp4:long@novis | off | 23,399 | 3,030 | 450 | 234 | 234 | 7.7s | 16s | 3804 (0) | 3/3 |
| nvfp4:long@novis-rr1024 | off | 23,400 | 3,609 | 503 | 267 | 267 | 6.5s | 14s | 3689 (0) | 3/3 |
| nvfp4:long@base2 | off | 23,400 | 2,861 | 433 | 206 | 206 | 8.2s | 16s | 3316 (0) | 3/3 |

| Config | Prompt tokens | Prompt read tok/s (client) | server | TTFT |
|---|---:|---:|---:|---:|
| nvfp4:long@desk | 3,989 | 5,175 | 5,592 | 0.8s |
| nvfp4:long@desk | 32,971 | 2,974 | 2,989 | 11.1s |
| nvfp4:long@desk | 135,183 | 7,263 | 7,360 | 18.6s |
