| Config | Reasoning | prose | code | struct | edit | game tok/s | game tokens (think) | game time | parses | GPU % / W (game) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| llamacpp:h2h | off | 41 | 67 | 102 | 89 | 81 | 2433 (-) | 30s | 3/3 | 29 / 89 |
| llamacpp:h2h | on | 29 | 59 | 77 | 44 | 54 | 3528 (-) | 74s | 3/3 | 25 / 81 |
| rstrata:h2h | off | 80 | 57 | 123 | 65 | 102 | 2095 (-) | 18s | 3/3 | 70 / 119 |
| rstrata:h2h | on | 86 | 107 | 108 | 117 | 112 | 4034 (-) | 37s | 3/3 | 71 / 139 |
| l0xre:h2h | off | 36 | 94 | 85 | 105 | 92 | 2229 (0) | 25s | 3/3 | 26 / 94 |
| l0xre:h2h | on | 51 | 67 | 68 | 95 | 78 | 3977 (2554) | 69s | 3/3 | 26 / 88 |
| betelgeuse:h2h | off | 84 | 137 | 175 | 230 | 179 | 2291 (-) | 14s | 3/3 | 70 / 129 |
| betelgeuse:h2h | on | 81 | 97 | 107 | 183 | 132 | 3908 (-) | 30s | 3/3 | 73 / 130 |
| rstrata:h2h@warm | off | 76 | 114 | 150 | 155 | 140 | 2095 (-) | 15s | 3/3 | 70 / 143 |

Agent task (read a codebase, write a feature): read = prompt tokens / time to first token, write = output tok/s while streaming, total = output tokens / wall time, answer = visible (non-reasoning) tokens / wall time.

| Config | Reasoning | prompt tokens | read tok/s | write tok/s | total tok/s | answer tok/s | TTFT | wall time | tokens (think) | parses |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| llamacpp:h2h | off | 23,400 | 1,519 | 41 | 34 | 34 | 15.4s | 93s | 3783 (-) | 3/3 |
| llamacpp:h2h | on | 23,399 | 1,567 | 34 | 32 | 32 | 14.9s | 248s | 7685 (-) | 3/3 |
| rstrata:h2h | off | 23,400 | 1,942 | 127 | 85 | 85 | 12.0s | 37s | 3126 (-) | 3/3 |
| rstrata:h2h | on | 23,400 | 1,534 | 102 | 86 | 86 | 15.3s | 108s | 9684 (-) | 3/3 |
| l0xre:h2h | off | 23,401 | 2,612 | 101 | 78 | 78 | 9.0s | 53s | 3281 (0) | 3/3 |
| l0xre:h2h | on | 23,400 | 2,366 | 78 | 72 | 29 | 9.9s | 137s | 9807 (5643) | 3/3 |
| betelgeuse:h2h | off | 23,401 | 5,312 | 156 | 131 | 131 | 4.4s | 26s | 3378 (-) | 3/3 |
| betelgeuse:h2h | on | 23,399 | 5,292 | 121 | 112 | 112 | 4.4s | 65s | 6582 (-) | 3/3 |
| rstrata:h2h@warm | off | 23,401 | 2,123 | 140 | 99 | 99 | 11.0s | 38s | 3789 (-) | 3/3 |

| Config | Prompt tokens | Prompt read tok/s (client) | server | TTFT |
|---|---:|---:|---:|---:|
| llamacpp:h2h | 3,989 | 1,329 | 1,377 | 3.0s |
| llamacpp:h2h | prefill_32k | failed: ConnectionResetError: [WinError 10054] An existing connection was forcibly closed by the remote host | | |
| llamacpp:h2h | prefill_58k | failed: URLError: <urlopen error [WinError 10061] No connection could be made because the target machine actively refused it> | | |
| rstrata:h2h | 3,989 | 2,322 | 2,351 | 1.7s |
| rstrata:h2h | 32,971 | 2,227 | 2,236 | 14.9s |
| rstrata:h2h | 61,298 | 1,939 | 1,946 | 31.6s |
| l0xre:h2h | 3,991 | 1,547 | 1,558 | 2.6s |
| l0xre:h2h | 32,971 | 3,000 | 3,006 | 11.0s |
| l0xre:h2h | 61,298 | 2,990 | 2,995 | 20.5s |
| betelgeuse:h2h | 3,989 | 4,881 | 5,308 | 0.8s |
| betelgeuse:h2h | 32,971 | 5,768 | 5,840 | 5.7s |
| betelgeuse:h2h | 61,298 | 5,907 | 5,945 | 10.4s |

Accuracy (scripts/evals.py): GSM8K graded on the final number, HumanEval by running its tests on the function written, MATH-500 and AIME 2025 on the last \boxed{} answer. Public sets, likely in the training data: compare modes, not models. Write = median output tok/s per answer; overall = all output tokens / wall time.

| Config | Reasoning | Set | right | accuracy | write tok/s | overall tok/s | tokens / answer (think) | hit max_tokens | failed |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| llamacpp:h2h | off | math500 | 48/50 | 96.0% | 67 | 60 | 214 (-) | 1 | 0 |
| llamacpp:h2h | on | math500 | 50/50 | 100.0% | 47 | 41 | 366 (-) | 0 | 0 |
| rstrata:h2h | off | math500 | 47/50 | 94.0% | 111 | 93 | 264 (-) | 1 | 0 |
| rstrata:h2h | on | math500 | 50/50 | 100.0% | 129 | 109 | 350 (-) | 0 | 0 |
| l0xre:h2h | off | math500 | 48/50 | 96.0% | 96 | 81 | 193 (0) | 0 | 0 |
| l0xre:h2h | on | math500 | 50/50 | 100.0% | 99 | 84 | 380 (138) | 0 | 0 |
| betelgeuse:h2h | off | math500 | 49/50 | 98.0% | 163 | 137 | 242 (-) | 0 | 0 |
| betelgeuse:h2h | on | math500 | 50/50 | 100.0% | 178 | 143 | 328 (-) | 0 | 0 |
