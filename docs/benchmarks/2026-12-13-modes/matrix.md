| Config | Reasoning | prose | code | struct | edit | game tok/s | game tokens (think) | game time | parses | GPU % / W (game) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| nvfp4:long@nd | off | 207 | 405 | 508 | 719 | 428 | 2598 (0) | 6s | 3/3 | 92 / 194 |
| nvfp4:long@nd | on | 214 | 285 | 383 | 470 | 348 | 2240 (468) | 6s | 3/3 | 93 / 199 |
| nvfp4:fast@nd | off | 203 | 394 | 516 | 747 | 439 | 2904 (0) | 7s | 3/3 | 93 / 202 |
| nvfp4:fast@nd | on | 209 | 277 | 429 | 491 | 355 | 2438 (1000) | 7s | 3/3 | 93 / 198 |
| nvfp4:mtp@nd | off | 242 | 404 | 516 | 693 | 447 | 2216 (0) | 5s | 3/3 | 98 / 213 |
| nvfp4:mtp@nd | on | 238 | 297 | 409 | 400 | 349 | 4586 (2688) | 13s | 3/3 | 97 / 208 |
| nvfp4:max@nd | off | 204 | 400 | 476 | 736 | 419 | 2479 (0) | 6s | 3/3 | 94 / 202 |
| nvfp4:max@nd | on | 211 | 310 | 418 | 413 | 319 | 3719 (2138) | 12s | 3/3 | 93 / 198 |

Agent task (read a codebase, write a feature): read = prompt tokens / time to first token, write = output tok/s while streaming, total = output tokens / wall time, answer = visible (non-reasoning) tokens / wall time.

| Config | Reasoning | prompt tokens | read tok/s | write tok/s | total tok/s | answer tok/s | TTFT | wall time | tokens (think) | parses |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| nvfp4:long@nd | off | 23,400 | 18,490 | 519 | 443 | 443 | 1.3s | 8s | 3628 (0) | 3/3 |
| nvfp4:long@nd | on | 23,399 | 18,169 | 359 | 339 | 176 | 1.3s | 24s | 8946 (3858) | 3/3 |
| nvfp4:fast@nd | off | 23,398 | 17,321 | 507 | 422 | 422 | 1.4s | 9s | 3666 (0) | 3/3 |
| nvfp4:fast@nd | on | 23,399 | 18,109 | 348 | 333 | 135 | 1.3s | 29s | 9802 (5813) | 3/3 |
| nvfp4:mtp@nd | off | 23,399 | 17,059 | 480 | 403 | 403 | 1.4s | 9s | 3787 (0) | 3/3 |
| nvfp4:mtp@nd | on | 23,399 | 17,088 | 367 | 342 | 147 | 1.4s | 22s | 7370 (4164) | 3/3 |
| nvfp4:max@nd | off | 23,401 | 15,482 | 501 | 415 | 415 | 1.5s | 9s | 3649 (0) | 3/3 |
| nvfp4:max@nd | on | 23,400 | 15,029 | 354 | 330 | 137 | 1.6s | 25s | 8657 (4992) | 3/3 |

| Config | Prompt tokens | Prompt read tok/s (client) | server | TTFT |
|---|---:|---:|---:|---:|
| nvfp4:long@nd | 3,990 | 13,341 | 16,656 | 0.3s |
| nvfp4:long@nd | 32,969 | 19,093 | 19,872 | 1.7s |
| nvfp4:long@nd | 135,184 | 18,031 | 18,221 | 7.5s |
| nvfp4:fast@nd | 3,990 | 13,587 | 17,083 | 0.3s |
| nvfp4:fast@nd | 32,971 | 17,909 | 18,631 | 1.8s |
| nvfp4:fast@nd | prefill_128k | failed: HTTPError: HTTP Error 400: Bad Request | | |
| nvfp4:mtp@nd | 3,991 | 13,016 | 14,450 | 0.3s |
| nvfp4:mtp@nd | 32,972 | 17,274 | 17,666 | 1.9s |
| nvfp4:mtp@nd | prefill_128k | failed: HTTPError: HTTP Error 400: Bad Request | | |
| nvfp4:max@nd | 3,989 | 13,616 | 17,291 | 0.3s |
| nvfp4:max@nd | 32,972 | 16,026 | 16,615 | 2.1s |
| nvfp4:max@nd | 135,187 | 17,008 | 17,307 | 7.9s |
