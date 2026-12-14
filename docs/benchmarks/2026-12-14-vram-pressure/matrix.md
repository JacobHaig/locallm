| Config | Reasoning | prose | code | struct | edit | game tok/s | game tokens (think) | game time | parses | GPU % / W (game) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|

Agent task (read a codebase, write a feature): read = prompt tokens / time to first token, write = output tok/s while streaming, total = output tokens / wall time, answer = visible (non-reasoning) tokens / wall time.

| Config | Reasoning | prompt tokens | read tok/s | write tok/s | total tok/s | answer tok/s | TTFT | wall time | tokens (think) | parses |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| nvfp4:long@vp-r700-0-1 | off | 23,399 | 18,383 | 495 | 409 | 409 | 1.3s | 8s | 3250 (0) | 3/3 |
| nvfp4:long@vp-r700-300-1 | off | 23,400 | 16,664 | 494 | 408 | 408 | 1.4s | 8s | 3449 (0) | 3/3 |
| nvfp4:long@vp-r700-600-1 | off | 23,401 | 17,078 | 496 | 406 | 406 | 1.4s | 9s | 3643 (0) | 3/3 |
| nvfp4:long@vp-r256-0-1 | off | 23,400 | 14,674 | 510 | 409 | 409 | 1.6s | 8s | 3344 (0) | 3/3 |
| nvfp4:long@vp-r256-300-1 | off | 23,400 | 7,525 | 422 | 312 | 312 | 3.1s | 12s | 3715 (0) | 2/2 |
| nvfp4:long@vq-r700-0-1 | off | 23,402 | 13,878 | 519 | 415 | 415 | 1.7s | 8s | 3322 (0) | 3/3 |
| nvfp4:long@vq-r700-600-1 | off | 23,401 | 12,447 | 505 | 402 | 402 | 1.9s | 9s | 3533 (0) | 3/3 |
| nvfp4:long@vq-r400-0-1 | off | 23,400 | 15,776 | 523 | 424 | 424 | 1.5s | 8s | 3623 (0) | 3/3 |
| nvfp4:long@vq-r400-300-1 | off | 23,402 | 7,619 | 469 | 332 | 332 | 3.1s | 11s | 3504 (0) | 1/1 |

| Config | Prompt tokens | Prompt read tok/s (client) | server | TTFT |
|---|---:|---:|---:|---:|
| nvfp4:long@vp-r700-0-1 | 32,971 | 18,073 | 18,658 | 1.8s |
| nvfp4:long@vp-r700-0-1 | 135,185 | 17,726 | 17,943 | 7.6s |
| nvfp4:long@vp-r700-300-1 | 32,972 | 18,137 | 18,729 | 1.8s |
| nvfp4:long@vp-r700-300-1 | 135,184 | 16,452 | 16,644 | 8.2s |
| nvfp4:long@vp-r700-600-1 | 32,969 | 15,264 | 15,681 | 2.2s |
| nvfp4:long@vp-r700-600-1 | 135,185 | 16,735 | 17,027 | 8.1s |
| nvfp4:long@vp-r256-0-1 | 32,971 | 15,499 | 15,850 | 2.1s |
| nvfp4:long@vp-r256-0-1 | 135,186 | 16,320 | 16,566 | 8.3s |
| nvfp4:long@vq-r700-0-1 | 32,972 | 15,418 | 15,846 | 2.1s |
| nvfp4:long@vq-r700-0-1 | 135,186 | 16,586 | 16,770 | 8.2s |
| nvfp4:long@vq-r700-600-1 | 32,970 | 13,173 | 13,439 | 2.5s |
| nvfp4:long@vq-r700-600-1 | 135,184 | 15,846 | 16,043 | 8.5s |
| nvfp4:long@vq-r400-0-1 | 32,972 | 18,259 | 18,757 | 1.8s |
| nvfp4:long@vq-r400-0-1 | 135,184 | 10,212 | 10,366 | 22.7s |
