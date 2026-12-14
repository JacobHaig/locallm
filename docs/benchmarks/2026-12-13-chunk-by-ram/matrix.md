| Config | Reasoning | prose | code | struct | edit | game tok/s | game tokens (think) | game time | parses | GPU % / W (game) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|

Agent task (read a codebase, write a feature): read = prompt tokens / time to first token, write = output tok/s while streaming, total = output tokens / wall time, answer = visible (non-reasoning) tokens / wall time.

| Config | Reasoning | prompt tokens | read tok/s | write tok/s | total tok/s | answer tok/s | TTFT | wall time | tokens (think) | parses |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| nvfp4:long@bd-c16k-1 | off | 23,401 | 11,237 | 495 | 380 | 380 | 2.1s | 9s | 3417 (0) | 3/3 |
| nvfp4:long@bd-c8k-1 | off | 23,400 | 13,265 | 488 | 400 | 400 | 1.8s | 9s | 3511 (0) | 3/3 |
| nvfp4:long@bd-a16k-1 | off | 23,400 | 11,649 | 516 | 386 | 386 | 2.0s | 9s | 3319 (0) | 3/3 |
| nvfp4:long@bd-auto-1 | off | 23,400 | 2,901 | 471 | 237 | 237 | 8.1s | 16s | 3853 (0) | 3/3 |
| nvfp4:long@bd-c16k-2 | off | 23,400 | 11,498 | 496 | 391 | 391 | 2.0s | 9s | 3558 (0) | 3/3 |
| nvfp4:long@bd-c8k-2 | off | 23,400 | 13,003 | 502 | 403 | 403 | 1.8s | 9s | 3320 (0) | 3/3 |
| nvfp4:long@bd-a16k-2 | off | 23,399 | 11,570 | 491 | 378 | 378 | 2.0s | 9s | 3304 (0) | 3/3 |
| nvfp4:long@bd-auto-2 | off | 23,401 | 3,000 | 457 | 232 | 232 | 7.8s | 16s | 3801 (0) | 3/3 |
| nvfp4:long@bd-c16k-3 | off | 23,401 | 11,933 | 475 | 373 | 373 | 2.0s | 8s | 3302 (0) | 3/3 |
| nvfp4:long@bd-c8k-3 | off | 23,399 | 12,980 | 496 | 397 | 397 | 1.8s | 9s | 3557 (0) | 3/3 |
| nvfp4:long@bd-a16k-3 | off | 23,400 | 11,501 | 494 | 391 | 391 | 2.0s | 10s | 3717 (0) | 3/3 |
| nvfp4:long@bd-auto-3 | off | 23,399 | 3,066 | 470 | 217 | 217 | 7.6s | 15s | 3265 (0) | 3/3 |
| nvfp4:long@c18-c16k-1 | off | 23,402 | 15,426 | 494 | 408 | 408 | 1.5s | 9s | 3536 (0) | 3/3 |
| nvfp4:long@c18-c8k-1 | off | 23,401 | 17,680 | 498 | 415 | 415 | 1.3s | 8s | 3161 (0) | 3/3 |
| nvfp4:long@c18-c16k-2 | off | 23,401 | 15,286 | 507 | 413 | 413 | 1.5s | 8s | 3272 (0) | 3/3 |
| nvfp4:long@c18-c8k-2 | off | 23,401 | 18,190 | 501 | 419 | 419 | 1.3s | 8s | 3432 (0) | 3/3 |
| nvfp4:long@c18-c16k-3 | off | 23,401 | 14,961 | 499 | 403 | 403 | 1.6s | 8s | 3486 (0) | 3/3 |
| nvfp4:long@c18-c8k-3 | off | 23,399 | 18,261 | 512 | 429 | 429 | 1.3s | 8s | 3402 (0) | 3/3 |

| Config | Prompt tokens | Prompt read tok/s (client) | server | TTFT |
|---|---:|---:|---:|---:|
| nvfp4:long@bd-c16k-1 | 3,991 | 6,148 | 6,524 | 0.6s |
| nvfp4:long@bd-c16k-1 | 32,971 | 13,117 | 13,340 | 2.5s |
| nvfp4:long@bd-c16k-1 | 135,185 | 14,373 | 14,631 | 9.4s |
| nvfp4:long@bd-c8k-1 | 3,990 | 7,511 | 8,327 | 0.5s |
| nvfp4:long@bd-c8k-1 | 32,971 | 10,141 | 10,376 | 4.2s |
| nvfp4:long@bd-c8k-1 | 135,185 | 15,904 | 16,150 | 8.5s |
| nvfp4:long@bd-a16k-1 | 3,991 | 6,354 | 6,957 | 0.6s |
| nvfp4:long@bd-a16k-1 | 32,971 | 13,550 | 13,894 | 2.4s |
| nvfp4:long@bd-a16k-1 | 135,185 | 13,463 | 13,654 | 10.1s |
| nvfp4:long@bd-auto-1 | 3,990 | 5,020 | 5,399 | 0.8s |
| nvfp4:long@bd-auto-1 | 32,970 | 3,017 | 3,037 | 10.9s |
| nvfp4:long@bd-auto-1 | 135,187 | 7,363 | 7,462 | 18.4s |
| nvfp4:long@bd-c16k-2 | 3,992 | 5,285 | 5,638 | 0.8s |
| nvfp4:long@bd-c16k-2 | 32,970 | 12,670 | 12,901 | 2.6s |
| nvfp4:long@bd-c16k-2 | 135,186 | 11,368 | 11,536 | 11.9s |
| nvfp4:long@bd-c8k-2 | 3,988 | 7,028 | 7,759 | 0.6s |
| nvfp4:long@bd-c8k-2 | 32,972 | 14,148 | 14,469 | 2.3s |
| nvfp4:long@bd-c8k-2 | 135,186 | 16,108 | 16,363 | 8.4s |
| nvfp4:long@bd-a16k-2 | 3,991 | 5,128 | 5,392 | 0.8s |
| nvfp4:long@bd-a16k-2 | 32,972 | 11,335 | 11,542 | 2.9s |
| nvfp4:long@bd-a16k-2 | 135,185 | 9,419 | 9,595 | 15.0s |
| nvfp4:long@bd-auto-2 | 3,991 | 5,048 | 5,350 | 0.8s |
| nvfp4:long@bd-auto-2 | 32,971 | 3,017 | 3,047 | 10.9s |
| nvfp4:long@bd-auto-2 | 135,184 | 7,416 | 7,513 | 18.2s |
| nvfp4:long@bd-c16k-3 | 3,990 | 7,058 | 7,645 | 0.6s |
| nvfp4:long@bd-c16k-3 | 32,970 | 13,089 | 13,364 | 2.5s |
| nvfp4:long@bd-c16k-3 | 135,184 | 11,641 | 11,784 | 11.6s |
| nvfp4:long@bd-c8k-3 | 3,990 | 7,619 | 8,129 | 0.5s |
| nvfp4:long@bd-c8k-3 | 32,970 | 14,443 | 14,919 | 2.3s |
| nvfp4:long@bd-c8k-3 | 135,185 | 16,011 | 16,275 | 8.4s |
| nvfp4:long@bd-a16k-3 | 3,989 | 6,042 | 6,498 | 0.7s |
| nvfp4:long@bd-a16k-3 | 32,971 | 13,001 | 13,302 | 2.5s |
| nvfp4:long@bd-a16k-3 | 135,185 | 11,805 | 12,002 | 11.5s |
| nvfp4:long@bd-auto-3 | 3,990 | 4,985 | 5,355 | 0.8s |
| nvfp4:long@bd-auto-3 | 32,970 | 3,017 | 3,036 | 10.9s |
| nvfp4:long@bd-auto-3 | 135,186 | 7,298 | 7,402 | 18.5s |
| nvfp4:long@c18-c16k-1 | 3,990 | 13,592 | 16,856 | 0.3s |
| nvfp4:long@c18-c16k-1 | 32,970 | 17,633 | 18,228 | 1.9s |
| nvfp4:long@c18-c16k-1 | 135,186 | 17,246 | 17,493 | 7.8s |
| nvfp4:long@c18-c8k-1 | 3,991 | 12,876 | 16,103 | 0.3s |
| nvfp4:long@c18-c8k-1 | 32,971 | 18,274 | 18,960 | 1.8s |
| nvfp4:long@c18-c8k-1 | 135,183 | 17,522 | 17,685 | 7.7s |
| nvfp4:long@c18-c16k-2 | 3,990 | 12,203 | 16,166 | 0.3s |
| nvfp4:long@c18-c16k-2 | 32,971 | 17,816 | 18,382 | 1.9s |
| nvfp4:long@c18-c16k-2 | 135,187 | 17,388 | 17,580 | 7.8s |
| nvfp4:long@c18-c8k-2 | 3,991 | 13,687 | 16,820 | 0.3s |
| nvfp4:long@c18-c8k-2 | 32,972 | 18,435 | 19,075 | 1.8s |
| nvfp4:long@c18-c8k-2 | 135,185 | 17,650 | 17,841 | 7.7s |
| nvfp4:long@c18-c16k-3 | 3,989 | 12,838 | 15,954 | 0.3s |
| nvfp4:long@c18-c16k-3 | 32,970 | 17,163 | 17,576 | 1.9s |
| nvfp4:long@c18-c16k-3 | 135,185 | 17,437 | 17,631 | 7.8s |
| nvfp4:long@c18-c8k-3 | 3,990 | 13,259 | 16,710 | 0.3s |
| nvfp4:long@c18-c8k-3 | 32,971 | 18,217 | 18,892 | 1.8s |
| nvfp4:long@c18-c8k-3 | 135,184 | 17,320 | 17,515 | 7.8s |
