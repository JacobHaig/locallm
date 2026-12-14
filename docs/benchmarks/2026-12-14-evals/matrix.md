| Config | Reasoning | prose | code | struct | edit | game tok/s | game tokens (think) | game time | parses | GPU % / W (game) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|

Agent task (read a codebase, write a feature): read = prompt tokens / time to first token, write = output tok/s while streaming, total = output tokens / wall time, answer = visible (non-reasoning) tokens / wall time.

| Config | Reasoning | prompt tokens | read tok/s | write tok/s | total tok/s | answer tok/s | TTFT | wall time | tokens (think) | parses |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|

| Config | Prompt tokens | Prompt read tok/s (client) | server | TTFT |
|---|---:|---:|---:|---:|

Accuracy (scripts/evals.py): GSM8K graded on the final number, HumanEval by running its tests on the function written. Old sets, likely in the training data: compare modes, not models. Write = median output tok/s per answer; overall = all output tokens / wall time.

| Config | Reasoning | Set | right | accuracy | write tok/s | overall tok/s | tokens / answer (think) | hit max_tokens | failed |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| nvfp4:long@guard-stop | off | gsm8k | 314/1319 | 23.8% | 521 | 160 | 81 (0) | 1 | 992 |
| nvfp4:long@guard-stop | off | humaneval | 0/164 | 0.0% | - | 0 | - (-) | 0 | 164 |
| nvfp4:long@soak-def | off | gsm8k | 677/700 | 96.7% | 531 | 301 | 77 (0) | 0 | 0 |
| nvfp4:long | off | gsm8k | 1268/1319 | 96.1% | 540 | 306 | 78 (0) | 1 | 0 |
| nvfp4:long | off | humaneval | 152/164 | 92.7% | 629 | 350 | 161 (0) | 0 | 0 |
| nvfp4:long | on | gsm8k | 248/250 | 99.2% | 516 | 358 | 158 (56) | 0 | 0 |
| nvfp4:long | on | humaneval | 159/164 | 97.0% | 492 | 324 | 319 (75) | 0 | 0 |
| nvfp4:fast | off | gsm8k | 1273/1319 | 96.5% | 543 | 306 | 78 (0) | 0 | 0 |
| nvfp4:fast | off | humaneval | 153/164 | 93.3% | 625 | 348 | 159 (0) | 0 | 0 |
| nvfp4:fast | on | gsm8k | 243/250 | 97.2% | 516 | 359 | 150 (55) | 0 | 0 |
| nvfp4:fast | on | humaneval | 155/164 | 94.5% | 495 | 347 | 303 (72) | 0 | 0 |
| nvfp4:mtp | off | gsm8k | 1269/1319 | 96.2% | 430 | 274 | 78 (0) | 1 | 0 |
| nvfp4:mtp | off | humaneval | 153/164 | 93.3% | 562 | 331 | 160 (0) | 0 | 0 |
| nvfp4:mtp | on | gsm8k | 243/250 | 97.2% | 435 | 329 | 150 (54) | 0 | 0 |
| nvfp4:mtp | on | humaneval | 157/164 | 95.7% | 450 | 331 | 282 (55) | 0 | 0 |
