| Config | Reasoning | prose | code | struct | edit | game tok/s | game tokens (think) | game time | parses | GPU % / W (game) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|

Agent task (read a codebase, write a feature): read = prompt tokens / time to first token, write = output tok/s while streaming, total = output tokens / wall time, answer = visible (non-reasoning) tokens / wall time.

| Config | Reasoning | prompt tokens | read tok/s | write tok/s | total tok/s | answer tok/s | TTFT | wall time | tokens (think) | parses |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| nvfp4:long@sp8-1 | on | 23,400 | 14,696 | 358 | 343 | 150 | 1.6s | 22s | 7306 (4059) | 3/3 |
| nvfp4:long@sp4-1 | on | 23,399 | 15,078 | 343 | 323 | 155 | 1.6s | 26s | 8523 (4448) | 3/3 |
| nvfp4:long@sp12-1 | on | 23,400 | 15,230 | 343 | 331 | 123 | 1.5s | 42s | 13896 (8743) | 3/3 |
| nvfp4:long@sp16-1 | on | 23,398 | 14,839 | 360 | 337 | 156 | 1.6s | 26s | 8704 (4666) | 3/3 |
| nvfp4:long@sfx0-1 | on | 23,400 | 15,593 | 360 | 333 | 129 | 1.5s | 29s | 9484 (6107) | 3/3 |
| nvfp4:long@sp8-2 | on | 23,399 | 14,985 | 346 | 328 | 137 | 1.6s | 26s | 8636 (4474) | 3/3 |
| nvfp4:long@sp4-2 | on | 23,400 | 15,247 | 326 | 318 | 133 | 1.5s | 26s | 7990 (4507) | 3/3 |
| nvfp4:long@sp12-2 | on | 23,398 | 15,027 | 351 | 327 | 124 | 1.6s | 26s | 8773 (5531) | 3/3 |
| nvfp4:long@sp16-2 | on | 23,399 | 15,293 | 362 | 331 | 182 | 1.5s | 19s | 6257 (3030) | 3/3 |
| nvfp4:long@sfx0-2 | on | 23,399 | 15,372 | 353 | 334 | 113 | 1.5s | 32s | 10462 (6790) | 3/3 |

| Config | Prompt tokens | Prompt read tok/s (client) | server | TTFT |
|---|---:|---:|---:|---:|

Accuracy (scripts/evals.py): GSM8K graded on the final number, HumanEval by running its tests on the function written, MATH-500 and AIME 2025 on the last \boxed{} answer. Public sets, likely in the training data: compare modes, not models. Write = median output tok/s per answer; overall = all output tokens / wall time.

| Config | Reasoning | Set | right | accuracy | write tok/s | overall tok/s | tokens / answer (think) | hit max_tokens | failed |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| nvfp4:long@sp8-1 | on | math500 | 50/50 | 100.0% | 503 | 395 | 372 (152) | 0 | 0 |
| nvfp4:long@sp4-1 | on | math500 | 50/50 | 100.0% | 438 | 372 | 348 (142) | 0 | 0 |
| nvfp4:long@sp12-1 | on | math500 | 49/50 | 98.0% | 507 | 378 | 358 (140) | 0 | 0 |
| nvfp4:long@sp16-1 | on | math500 | 50/50 | 100.0% | 513 | 401 | 369 (140) | 0 | 0 |
| nvfp4:long@sfx0-1 | on | math500 | 50/50 | 100.0% | 481 | 400 | 378 (158) | 0 | 0 |
| nvfp4:long@sp8-2 | on | math500 | 50/50 | 100.0% | 481 | 378 | 392 (131) | 0 | 0 |
| nvfp4:long@sp4-2 | on | math500 | 50/50 | 100.0% | 453 | 378 | 376 (140) | 0 | 0 |
| nvfp4:long@sp12-2 | on | math500 | 50/50 | 100.0% | 505 | 379 | 318 (120) | 0 | 0 |
| nvfp4:long@sp16-2 | on | math500 | 50/50 | 100.0% | 508 | 392 | 388 (150) | 0 | 0 |
| nvfp4:long@sfx0-2 | on | math500 | 50/50 | 100.0% | 487 | 380 | 380 (136) | 0 | 0 |
