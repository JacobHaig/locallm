| Config | Reasoning | prose | code | struct | edit | game tok/s | game tokens (think) | game time | parses | GPU % / W (game) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| nvfp4:fast | off | 205 | 413 | 530 | 762 | 442 | 2320 (0) | 5s | 3/3 | 92 / 199 |
| nvfp4:fast | on | 209 | 274 | 430 | 382 | 326 | 4807 (3025) | 15s | 3/3 | 93 / 201 |
| nvfp4:mtp | off | 249 | 395 | 518 | 695 | 452 | 1934 (0) | 5s | 3/3 | 94 / 216 |
| nvfp4:mtp | on | 232 | 313 | 426 | 454 | 348 | 3209 (1506) | 9s | 3/3 | 96 / 212 |
| nvfp4:long | off | 211 | 409 | 549 | 730 | 434 | 2480 (0) | 6s | 3/3 | 92 / 206 |
| nvfp4:long | on | 206 | 293 | 428 | 391 | 336 | 4847 (3412) | 14s | 3/3 | 93 / 201 |
| nvfp4:max | off | 210 | 418 | 524 | 733 | 423 | 2315 (0) | 6s | 3/3 | 94 / 202 |
| nvfp4:max | on | 211 | 290 | 429 | 457 | 303 | 5440 (3927) | 18s | 3/3 | 93 / 200 |

Agent task (read a codebase, write a feature): read = prompt tokens / time to first token, write = output tok/s while streaming, total = output tokens / wall time, answer = visible (non-reasoning) tokens / wall time.

| Config | Reasoning | prompt tokens | read tok/s | write tok/s | total tok/s | answer tok/s | TTFT | wall time | tokens (think) | parses |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| nvfp4:fast | off | 23,400 | 15,643 | 525 | 425 | 425 | 1.5s | 8s | 3413 (0) | 3/3 |
| nvfp4:fast | on | 23,400 | 16,337 | 368 | 345 | 140 | 1.4s | 22s | 7745 (4845) | 3/3 |
| nvfp4:mtp | off | 23,401 | 16,353 | 493 | 411 | 411 | 1.4s | 9s | 3511 (0) | 3/3 |
| nvfp4:mtp | on | 23,398 | 17,267 | 351 | 340 | 107 | 1.4s | 45s | 15254 (10463) | 3/3 |
| nvfp4:long | off | 23,401 | 15,579 | 528 | 429 | 429 | 1.5s | 8s | 3453 (0) | 3/3 |
| nvfp4:long | on | 23,398 | 16,260 | 369 | 351 | 152 | 1.4s | 31s | 10830 (6094) | 3/3 |
| nvfp4:max | off | 23,401 | 14,739 | 490 | 407 | 407 | 1.6s | 8s | 3460 (0) | 3/3 |
| nvfp4:max | on | 23,399 | 13,846 | 358 | 341 | 160 | 1.7s | 27s | 8913 (4662) | 3/3 |

| Config | Prompt tokens | Prompt read tok/s (client) | server | TTFT |
|---|---:|---:|---:|---:|
| nvfp4:fast | 3,991 | 14,679 | 19,153 | 0.3s |
| nvfp4:fast | 16,284 | 16,713 | 17,603 | 1.0s |
| nvfp4:fast | 32,969 | 17,054 | 17,485 | 1.9s |
| nvfp4:fast | 61,297 | 16,325 | 16,550 | 3.8s |
| nvfp4:mtp | 3,991 | 13,300 | 14,902 | 0.3s |
| nvfp4:mtp | 16,283 | 17,793 | 18,392 | 0.9s |
| nvfp4:mtp | 32,972 | 17,156 | 17,576 | 1.9s |
| nvfp4:mtp | 61,300 | 16,814 | 17,003 | 3.6s |
| nvfp4:long | 3,990 | 1,962 | 2,087 | 15.4s |
| nvfp4:long | 32,970 | 9,888 | 10,172 | 5.1s |
| nvfp4:long | 135,186 | 16,849 | 17,145 | 8.0s |
| nvfp4:max | 3,990 | 12,132 | 14,251 | 0.3s |
| nvfp4:max | 135,185 | 16,393 | 16,614 | 8.2s |
| nvfp4:max | 555,537 | 9,827 | 9,906 | 56.5s |
| nvfp4:max | 1,015,621 | 5,643 | 5,669 | 180.0s |
