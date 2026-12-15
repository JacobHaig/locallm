| Config | Reasoning | prose | code | struct | edit | game tok/s | game tokens (think) | game time | parses | GPU % / W (game) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| llamacpp:h2h | off | 41 | 67 | 102 | 89 | 81 | 2433 (-) | 30s | 3/3 | 29 / 89 |
| llamacpp:h2h | on | 29 | 59 | 77 | 44 | 54 | 3528 (-) | 74s | 3/3 | 25 / 81 |

Agent task (read a codebase, write a feature): read = prompt tokens / time to first token, write = output tok/s while streaming, total = output tokens / wall time, answer = visible (non-reasoning) tokens / wall time.

| Config | Reasoning | prompt tokens | read tok/s | write tok/s | total tok/s | answer tok/s | TTFT | wall time | tokens (think) | parses |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| llamacpp:h2h | off | 23,400 | 1,519 | 41 | 34 | 34 | 15.4s | 93s | 3783 (-) | 3/3 |
| llamacpp:h2h | on | 23,399 | 1,567 | 34 | 32 | 32 | 14.9s | 248s | 7685 (-) | 3/3 |

| Config | Prompt tokens | Prompt read tok/s (client) | server | TTFT |
|---|---:|---:|---:|---:|
| llamacpp:h2h | 3,989 | 1,329 | 1,377 | 3.0s |
| llamacpp:h2h | prefill_32k | failed: ConnectionResetError: [WinError 10054] An existing connection was forcibly closed by the remote host | | |
| llamacpp:h2h | prefill_58k | failed: URLError: <urlopen error [WinError 10061] No connection could be made because the target machine actively refused it> | | |

Accuracy (scripts/evals.py): GSM8K graded on the final number, HumanEval by running its tests on the function written, MATH-500 and AIME 2025 on the last \boxed{} answer. Public sets, likely in the training data: compare modes, not models. Write = median output tok/s per answer; overall = all output tokens / wall time.

| Config | Reasoning | Set | right | accuracy | write tok/s | overall tok/s | tokens / answer (think) | hit max_tokens | failed |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| llamacpp:h2h | off | math500 | 48/50 | 96.0% | 67 | 60 | 214 (-) | 1 | 0 |
| llamacpp:h2h | on | math500 | 50/50 | 100.0% | 47 | 41 | 366 (-) | 0 | 0 |
