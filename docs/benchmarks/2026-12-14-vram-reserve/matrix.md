| Config | Reasoning | prose | code | struct | edit | game tok/s | game tokens (think) | game time | parses | GPU % / W (game) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|

Agent task (read a codebase, write a feature): read = prompt tokens / time to first token, write = output tok/s while streaming, total = output tokens / wall time, answer = visible (non-reasoning) tokens / wall time.

| Config | Reasoning | prompt tokens | read tok/s | write tok/s | total tok/s | answer tok/s | TTFT | wall time | tokens (think) | parses |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| nvfp4:long@vr-r700-1 | off | 23,399 | 15,006 | 504 | 407 | 407 | 1.6s | 8s | 3312 (0) | 3/3 |
| nvfp4:long@vr-r550-1 | off | 23,400 | 15,895 | 523 | 422 | 422 | 1.5s | 8s | 3213 (0) | 3/3 |
| nvfp4:long@vr-r400-1 | off | 23,398 | 17,504 | 517 | 431 | 431 | 1.3s | 8s | 3533 (0) | 3/3 |
| nvfp4:long@vr-r256-1 | off | 23,401 | 18,266 | 526 | 441 | 441 | 1.3s | 8s | 3495 (0) | 3/3 |
| nvfp4:long@vr-spec12-1 | off | 23,401 | 15,487 | 510 | 415 | 415 | 1.5s | 8s | 3353 (0) | 3/3 |
| nvfp4:long@vr-r400s12-1 | off | 23,401 | 17,413 | 531 | 444 | 444 | 1.3s | 8s | 3512 (0) | 3/3 |
| nvfp4:long@vr-r700-2 | off | 23,401 | 16,209 | 505 | 425 | 425 | 1.4s | 9s | 3643 (0) | 3/3 |
| nvfp4:long@vr-r550-2 | off | 23,399 | 16,261 | 514 | 415 | 415 | 1.4s | 8s | 3302 (0) | 3/3 |
| nvfp4:long@vr-r400-2 | off | 23,401 | 16,801 | 526 | 438 | 438 | 1.4s | 8s | 3618 (0) | 3/3 |
| nvfp4:long@vr-r256-2 | off | 23,400 | 18,039 | 517 | 437 | 437 | 1.3s | 9s | 3636 (0) | 3/3 |
| nvfp4:long@vr-spec12-2 | off | 23,401 | 15,353 | 514 | 417 | 417 | 1.5s | 8s | 3353 (0) | 3/3 |
| nvfp4:long@vr-r400s12-2 | off | 23,401 | 17,857 | 515 | 425 | 425 | 1.3s | 8s | 3149 (0) | 3/3 |

| Config | Prompt tokens | Prompt read tok/s (client) | server | TTFT |
|---|---:|---:|---:|---:|
| nvfp4:long@vr-r700-1 | 32,970 | 18,375 | 19,083 | 1.8s |
| nvfp4:long@vr-r700-1 | 135,187 | 17,151 | 17,422 | 7.9s |
| nvfp4:long@vr-r550-1 | 32,970 | 17,917 | 18,428 | 1.8s |
| nvfp4:long@vr-r550-1 | 135,186 | 17,713 | 17,938 | 7.6s |
| nvfp4:long@vr-r400-1 | 32,972 | 19,216 | 19,872 | 1.7s |
| nvfp4:long@vr-r400-1 | 135,186 | 17,566 | 17,899 | 7.7s |
| nvfp4:long@vr-r256-1 | 32,971 | 19,141 | 19,683 | 1.7s |
| nvfp4:long@vr-r256-1 | 135,185 | 17,965 | 18,215 | 7.5s |
| nvfp4:long@vr-spec12-1 | 32,971 | 17,426 | 17,945 | 1.9s |
| nvfp4:long@vr-spec12-1 | 135,183 | 17,333 | 17,568 | 7.8s |
| nvfp4:long@vr-r400s12-1 | 32,970 | 19,587 | 19,965 | 1.7s |
| nvfp4:long@vr-r400s12-1 | 135,186 | 17,863 | 18,130 | 7.6s |
| nvfp4:long@vr-r700-2 | 32,971 | 17,704 | 18,098 | 1.9s |
| nvfp4:long@vr-r700-2 | 135,185 | 17,177 | 17,391 | 7.9s |
| nvfp4:long@vr-r550-2 | 32,972 | 18,020 | 18,426 | 1.8s |
| nvfp4:long@vr-r550-2 | 135,185 | 17,507 | 17,692 | 7.7s |
| nvfp4:long@vr-r400-2 | 32,971 | 19,235 | 19,870 | 1.7s |
| nvfp4:long@vr-r400-2 | 135,185 | 17,729 | 17,956 | 7.6s |
| nvfp4:long@vr-r256-2 | 32,972 | 18,436 | 19,031 | 1.8s |
| nvfp4:long@vr-r256-2 | 135,186 | 17,850 | 18,066 | 7.6s |
| nvfp4:long@vr-spec12-2 | 32,972 | 18,204 | 18,759 | 1.8s |
| nvfp4:long@vr-spec12-2 | 135,186 | 17,465 | 17,683 | 7.7s |
| nvfp4:long@vr-r400s12-2 | 32,971 | 19,233 | 19,738 | 1.7s |
| nvfp4:long@vr-r400s12-2 | 135,186 | 17,782 | 18,027 | 7.6s |
