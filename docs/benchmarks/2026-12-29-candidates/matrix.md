Overall speed: the mean over the six tasks (prose, code, JSON, edit, game, agent) of each task's median write tok/s and total tok/s (output tokens / the whole request, reading included). Configs that ran fewer tasks are left out. "lookup table" fails even at 0 KiB: the engine reads its n-gram table from the SSD as started, and llama.cpp's reads of its mapped table never reach its counters (BIBLE B-341).

| Config | Reasoning | average write tok/s | average total tok/s | tasks | no SSD (reads per token in tests: files + page faults) |
|---|---|---:|---:|---:|---|
| neutrino:64k@neutrino-check | off | 277 | 214 | 6/6 | **no**: paging (0 KiB/token) |
| muse25:long@nest-muse-check | off | 371 | 310 | 6/6 | yes (0 KiB/token) |
| muse25:long@v012-muse-check | off | 371 | 309 | 6/6 | yes (0 KiB/token) |
| muse25:long@v011-muse-check | off | 317 | 257 | 6/6 | yes (0 KiB/token) |
| muse25:long@v012-muse-off | off | 381 | 320 | 6/6 | yes (0 KiB/token) |
| muse25:long@v012-muse-8k | on | 310 | 301 | 6/6 | yes (0 KiB/token) |
| stq25:long@v012-daily | off | 752 | 538 | 6/6 | yes (0 KiB/token) |
| stq25:long@v012-daily | on | 619 | 487 | 6/6 | yes (0 KiB/token) |
| stq25:long@v011-daily | off | 667 | 487 | 6/6 | yes (0 KiB/token) |
| stq25:long@v011-daily | on | 489 | 402 | 6/6 | yes (0 KiB/token) |

| Config | Reasoning | prose | code | struct | edit | game tok/s | game tokens (think) | game time | parses | GPU % / W (game) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| neutrino:64k@neutrino-check | off | 177 | 292 | 301 | 412 | 240 | 343 (0) | 2s | 0/1 | 57 / 117 |
| muse25:long@nest-muse-check | off | 200 | 328 | 407 | 609 | 330 | 2030 (497) | 6s | 1/1 | 91 / 308 |
| muse25:long@v012-muse-check | off | 202 | 331 | 416 | 608 | 334 | 2030 (497) | 6s | 1/1 | 87 / 307 |
| muse25:long@v011-muse-check | off | 175 | 284 | 366 | 484 | 289 | 2030 (497) | 7s | 1/1 | 91 / 299 |
| muse25:long@v012-muse-off | off | 203 | 334 | 421 | 639 | 328 | 2030 (497) | 6s | 2/2 | 94 / 335 |
| muse25:long@v012-muse-8k | on | 382 | 217 | 397 | 411 | 228 | 9686 (8192) | 43s | 2/2 | 98 / 355 |
| stq25:long@v012-daily | off | 322 | 688 | 745 | 1100 | 808 | 2149 (0) | 3s | 1/1 | 81 / 193 |
| stq25:long@v012-daily | on | 342 | 493 | 672 | 979 | 559 | 6694 (5095) | 12s | 1/1 | 95 / 241 |
| stq25:long@v011-daily | off | 303 | 623 | 673 | 965 | 717 | 2157 (0) | 3s | 1/1 | 82 / 200 |
| stq25:long@v011-daily | on | 307 | 499 | 518 | 584 | 432 | 18566 (16373) | 43s | 1/1 | 96 / 262 |

Agent task (read a codebase, write a feature): read = prompt tokens / time to first token, write = output tok/s while streaming, total = output tokens / wall time, answer = visible (non-reasoning) tokens / wall time.

| Config | Reasoning | prompt tokens | read tok/s | write tok/s | total tok/s | answer tok/s | TTFT | wall time | tokens (think) | parses |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| neutrino:64k@neutrino-check | off | 30,224 | 4,795 | 241 | 97 | 97 | 6.3s | 11s | 1023 (0) | 1/1 |
| neutrino:64k@neutrino-think | on | 30,226 | 6,233 | 186 | 172 | 42 | 4.8s | 63s | 10854 (8190) | 1/1 |
| muse25:long@nest-muse-check | off | 22,056 | 4,333 | 352 | 196 | 148 | 5.1s | 12s | 2260 (557) | 1/1 |
| muse25:long@v012-muse-check | off | 22,059 | 4,188 | 334 | 189 | 137 | 5.3s | 12s | 2301 (636) | 1/1 |
| muse25:long@v011-muse-check | off | 22,060 | 2,635 | 306 | 138 | 106 | 8.4s | 15s | 2097 (488) | 1/1 |
| muse25:long@v012-muse-off | off | 22,061 | 4,217 | 357 | 193 | 149 | 5.2s | 11s | 2189 (494) | 2/2 |
| muse25:long@v012-muse-8k | on | 22,057 | 4,185 | 226 | 205 | 57 | 5.3s | 56s | 11382 (8192) | 2/2 |
| stq25:long@v012-daily | off | 23,401 | 3,750 | 847 | 346 | 346 | 6.2s | 11s | 3653 (0) | 1/1 |
| stq25:long@v012-daily | on | 23,399 | 3,593 | 673 | 427 | 242 | 6.5s | 18s | 7605 (3299) | 1/1 |
| stq25:long@v011-daily | off | 23,402 | 3,732 | 723 | 289 | 289 | 6.3s | 10s | 3026 (0) | 1/1 |
| stq25:long@v011-daily | on | 23,399 | 3,578 | 593 | 361 | 257 | 6.5s | 17s | 6058 (1753) | 1/1 |

| Config | Prompt tokens | Prompt read tok/s (client) | server | TTFT |
|---|---:|---:|---:|---:|
| neutrino:64k@neutrino-check | 25,898 | 6,418 | - | 4.0s |
| muse25:long@nest-muse-check | 26,012 | 4,248 | 4,288 | 6.1s |
| muse25:long@v012-muse-check | 26,013 | 4,111 | 4,146 | 6.3s |
| muse25:long@v011-muse-check | 26,011 | 2,586 | 2,602 | 10.1s |
| muse25:long@v012-muse-off | 26,013 | 4,151 | 4,188 | 6.3s |
| muse25:long@v012-muse-off | 97,532 | 3,295 | 3,303 | 29.6s |
| stq25:long@v012-daily | 32,972 | 4,353 | 4,370 | 7.6s |
| stq25:long@v012-daily | 123,698 | 4,479 | 4,487 | 27.6s |
| stq25:long@v011-daily | 32,971 | 4,209 | 4,225 | 7.8s |
| stq25:long@v011-daily | 123,694 | 4,341 | 4,349 | 28.5s |

Long context (reasoning off): read the prompt, then copy out 60 of its records from 10%, 50% and 90% of the way in. Recall = share of those 60 lines written word for word.

| Config | Prompt tokens | read tok/s | TTFT | write tok/s (client) | server | drafts accepted | tokens | recall (median) | each run | by place, all runs (10% / 50% / 90%) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| stq25:long@v012-recall | 135,278 | 4,583 | 29.5s | 832 | 827 | 89% | 1563 | 100% | 67% 100% 100% 100% 100% 98% | 100% / 82% / 100% |
| stq25:max@v012-long360 | 345,572 | 6,606 | 52.3s | 655 | 651 | 89% | 1601 | 75% | 100% 30% 85% 65% | 96% / 39% / 75% |

Accuracy (scripts/evals.py): GSM8K graded on the final number, HumanEval by running its tests on the function written, MATH-500 and AIME 2025 on the last \boxed{} answer. Public sets, likely in the training data: compare modes, not models. Write = median output tok/s per answer; overall = all output tokens / wall time.

| Config | Reasoning | Set | right | accuracy | write tok/s | overall tok/s | tokens / answer (think) | hit max_tokens | failed |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| stq25:long@v012-evals-off | off | humaneval | 148/164 | 90.2% | 1041 | 281 | 174 (0) | 0 | 0 |
| stq25:long@v012-evals-off | off | math500 | 464/500 | 92.8% | 744 | 474 | 323 (0) | 8 | 0 |
| stq25:long@v012-evals-off | off | aime25 | 14/30 | 46.7% | 699 | 604 | 1368 (0) | 2 | 0 |
