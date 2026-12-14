| Config | Reasoning | prose | code | struct | edit | game tok/s | game tokens (think) | game time | parses | GPU % / W (game) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| nvfp4:long@rel-1 | off | 204 | 366 | 488 | 698 | 373 | 2323 (0) | 7s | 3/3 | 93 / 174 |
| nvfp4:long@rel-1 | on | 190 | 249 | 304 | 477 | 265 | 7506 (5856) | 28s | 3/3 | 93 / 180 |
| nvfp4:long@main-1 | off | 212 | 396 | 554 | 736 | 449 | 2461 (0) | 6s | 3/3 | 92 / 205 |
| nvfp4:long@main-1 | on | 225 | 309 | 450 | 581 | 342 | 3069 (1512) | 10s | 3/3 | 93 / 203 |
| nvfp4:long@no945-1 | off | 225 | 451 | 518 | 762 | 454 | 2129 (0) | 5s | 3/3 | 92 / 205 |
| nvfp4:long@no945-1 | on | 223 | 306 | 394 | 546 | 347 | 5756 (4334) | 17s | 3/3 | 93 / 206 |
| nvfp4:long@rel-2 | off | 210 | 421 | 487 | 711 | 428 | 2653 (0) | 6s | 3/3 | 94 / 203 |
| nvfp4:long@rel-2 | on | 209 | 294 | 389 | 479 | 300 | 4482 (3046) | 13s | 3/3 | 93 / 200 |
| nvfp4:long@main-2 | off | 214 | 422 | 531 | 756 | 462 | 2173 (0) | 5s | 3/3 | 92 / 209 |
| nvfp4:long@main-2 | on | 217 | 298 | 399 | 447 | 369 | 2264 (400) | 6s | 3/3 | 93 / 203 |
| nvfp4:long@no945-2 | off | 215 | 417 | 470 | 766 | 459 | 2106 (0) | 5s | 3/3 | 90 / 206 |
| nvfp4:long@no945-2 | on | 226 | 290 | 432 | 430 | 344 | 3218 (1840) | 9s | 3/3 | 93 / 205 |
| nvfp4:long@rel-3 | off | 210 | 419 | 491 | 732 | 433 | 2518 (0) | 6s | 3/3 | 94 / 203 |
| nvfp4:long@rel-3 | on | 202 | 317 | 397 | 539 | 328 | 4500 (3019) | 14s | 3/3 | 93 / 202 |
| nvfp4:long@main-3 | off | 215 | 423 | 546 | 771 | 439 | 2036 (0) | 5s | 3/3 | 92 / 206 |
| nvfp4:long@main-3 | on | 215 | 310 | 403 | 626 | 341 | 3235 (1781) | 10s | 3/3 | 93 / 203 |
| nvfp4:long@rel-4 | off | 213 | 399 | 511 | 748 | 423 | 2195 (0) | 5s | 3/3 | 92 / 196 |
| nvfp4:long@rel-4 | on | 205 | 313 | 388 | 484 | 330 | 4560 (2920) | 14s | 3/3 | 93 / 201 |
| nvfp4:long@main-4 | off | 224 | 451 | 530 | 761 | 455 | 2535 (0) | 6s | 3/3 | 93 / 207 |
| nvfp4:long@main-4 | on | 222 | 308 | 390 | 453 | 335 | 3842 (2202) | 11s | 3/3 | 93 / 204 |

Agent task (read a codebase, write a feature): read = prompt tokens / time to first token, write = output tok/s while streaming, total = output tokens / wall time, answer = visible (non-reasoning) tokens / wall time.

| Config | Reasoning | prompt tokens | read tok/s | write tok/s | total tok/s | answer tok/s | TTFT | wall time | tokens (think) | parses |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| nvfp4:long@rel-1 | off | 23,402 | 11,206 | 418 | 333 | 333 | 2.1s | 10s | 3317 (0) | 3/3 |
| nvfp4:long@rel-1 | on | 23,398 | 11,152 | 308 | 284 | 119 | 2.1s | 27s | 7800 (4575) | 2/3 |
| nvfp4:long@main-1 | off | 23,401 | 15,931 | 548 | 445 | 445 | 1.5s | 8s | 3546 (0) | 3/3 |
| nvfp4:long@main-1 | on | 23,400 | 16,218 | 382 | 356 | 164 | 1.4s | 24s | 8695 (4750) | 3/3 |
| nvfp4:long@no945-1 | off | 23,399 | 14,457 | 522 | 434 | 434 | 1.6s | 9s | 3751 (0) | 3/3 |
| nvfp4:long@no945-1 | on | 23,400 | 15,406 | 370 | 348 | 173 | 1.5s | 21s | 7235 (3919) | 3/3 |
| nvfp4:long@rel-2 | off | 23,399 | 14,943 | 510 | 434 | 434 | 1.6s | 9s | 4006 (0) | 3/3 |
| nvfp4:long@rel-2 | on | 23,400 | 15,016 | 364 | 338 | 163 | 1.6s | 22s | 7518 (3622) | 3/3 |
| nvfp4:long@main-2 | off | 23,400 | 16,058 | 536 | 431 | 431 | 1.5s | 8s | 3638 (0) | 3/3 |
| nvfp4:long@main-2 | on | 23,400 | 17,261 | 363 | 345 | 135 | 1.4s | 27s | 9442 (5513) | 3/3 |
| nvfp4:long@no945-2 | off | 23,399 | 15,876 | 507 | 419 | 419 | 1.5s | 8s | 3327 (0) | 3/3 |
| nvfp4:long@no945-2 | on | 23,399 | 16,432 | 369 | 353 | 179 | 1.4s | 18s | 6230 (2942) | 3/3 |
| nvfp4:long@rel-3 | off | 23,401 | 15,726 | 512 | 423 | 423 | 1.5s | 9s | 3903 (0) | 3/3 |
| nvfp4:long@rel-3 | on | 23,399 | 16,312 | 350 | 331 | 148 | 1.4s | 28s | 9359 (5171) | 3/3 |
| nvfp4:long@main-3 | off | 23,399 | 16,030 | 519 | 416 | 416 | 1.5s | 8s | 3675 (0) | 3/3 |
| nvfp4:long@main-3 | on | 23,399 | 16,417 | 374 | 351 | 131 | 1.4s | 23s | 8091 (5084) | 3/3 |
| nvfp4:long@rel-4 | off | 23,401 | 16,562 | 518 | 419 | 419 | 1.4s | 9s | 3852 (0) | 3/3 |
| nvfp4:long@rel-4 | on | 23,399 | 16,380 | 350 | 339 | 107 | 1.4s | 61s | 20641 (14269) | 3/3 |
| nvfp4:long@main-4 | off | 23,401 | 16,602 | 533 | 438 | 438 | 1.4s | 8s | 3346 (0) | 3/3 |
| nvfp4:long@main-4 | on | 23,399 | 16,960 | 369 | 351 | 133 | 1.4s | 30s | 10615 (6570) | 3/3 |

| Config | Prompt tokens | Prompt read tok/s (client) | server | TTFT |
|---|---:|---:|---:|---:|
| nvfp4:long@rel-1 | 32,970 | 12,635 | 12,889 | 2.6s |
| nvfp4:long@rel-1 | 135,184 | 16,883 | 17,057 | 8.0s |
| nvfp4:long@main-1 | 32,971 | 12,602 | 12,821 | 3.3s |
| nvfp4:long@main-1 | 135,187 | 16,753 | 16,992 | 8.1s |
| nvfp4:long@no945-1 | 32,970 | 16,340 | 16,602 | 2.0s |
| nvfp4:long@no945-1 | 135,182 | 16,420 | 16,651 | 8.2s |
| nvfp4:long@rel-2 | 32,972 | 11,870 | 12,070 | 3.4s |
| nvfp4:long@rel-2 | 135,186 | 16,606 | 16,790 | 8.1s |
| nvfp4:long@main-2 | 32,973 | 18,339 | 18,861 | 1.8s |
| nvfp4:long@main-2 | 135,186 | 16,842 | 17,083 | 8.0s |
| nvfp4:long@no945-2 | 32,971 | 9,711 | 9,892 | 8.7s |
| nvfp4:long@no945-2 | 135,186 | 16,766 | 17,109 | 8.1s |
| nvfp4:long@rel-3 | 32,971 | 11,753 | 11,925 | 4.1s |
| nvfp4:long@rel-3 | 135,185 | 16,682 | 16,904 | 8.1s |
| nvfp4:long@main-3 | prefill_32k | failed: RuntimeError: server returned no tokens | | |
| nvfp4:long@main-3 | prefill_128k | failed: RuntimeError: server returned no tokens | | |
| nvfp4:long@rel-4 | 32,971 | 8,228 | 8,353 | 11.9s |
| nvfp4:long@rel-4 | 135,185 | 10,923 | 11,005 | 17.9s |
| nvfp4:long@main-4 | 32,971 | 10,492 | 10,730 | 7.7s |
| nvfp4:long@main-4 | 135,184 | 17,011 | 17,264 | 7.9s |

Accuracy (scripts/evals.py): GSM8K graded on the final number, HumanEval by running its tests on the function written, MATH-500 and AIME 2025 on the last \boxed{} answer. Public sets, likely in the training data: compare modes, not models. Write = median output tok/s per answer; overall = all output tokens / wall time.

| Config | Reasoning | Set | right | accuracy | write tok/s | overall tok/s | tokens / answer (think) | hit max_tokens | failed |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| nvfp4:long@rel-1 | off | math500 | 47/50 | 94.0% | 390 | 280 | 246 (0) | 0 | 0 |
| nvfp4:long@rel-1 | on | math500 | 49/50 | 98.0% | 432 | 330 | 360 (116) | 0 | 0 |
| nvfp4:long@main-1 | off | math500 | 47/50 | 94.0% | 503 | 406 | 244 (0) | 1 | 0 |
| nvfp4:long@main-1 | on | math500 | 50/50 | 100.0% | 537 | 380 | 332 (151) | 0 | 0 |
| nvfp4:long@no945-1 | off | math500 | 47/50 | 94.0% | 504 | 413 | 236 (0) | 1 | 0 |
| nvfp4:long@no945-1 | on | math500 | 50/50 | 100.0% | 537 | 426 | 329 (116) | 0 | 0 |
| nvfp4:long@rel-2 | off | math500 | 47/50 | 94.0% | 477 | 373 | 204 (0) | 1 | 0 |
| nvfp4:long@rel-2 | on | math500 | 50/50 | 100.0% | 515 | 354 | 338 (119) | 0 | 0 |
| nvfp4:long@main-2 | off | math500 | 46/50 | 92.0% | 499 | 404 | 234 (0) | 1 | 0 |
| nvfp4:long@main-2 | on | math500 | 50/50 | 100.0% | 531 | 349 | 346 (126) | 0 | 0 |
| nvfp4:long@no945-2 | off | math500 | 48/50 | 96.0% | 493 | 398 | 247 (0) | 0 | 0 |
| nvfp4:long@no945-2 | on | math500 | 50/50 | 100.0% | 496 | 399 | 347 (130) | 0 | 0 |
| nvfp4:long@rel-3 | off | math500 | 48/50 | 96.0% | 480 | 387 | 300 (0) | 2 | 0 |
| nvfp4:long@rel-3 | on | math500 | 50/50 | 100.0% | 517 | 409 | 341 (118) | 0 | 0 |
| nvfp4:long@main-3 | off | math500 | 46/50 | 92.0% | 500 | 383 | 271 (0) | 1 | 0 |
| nvfp4:long@main-3 | on | math500 | 50/50 | 100.0% | 520 | 371 | 338 (125) | 0 | 0 |
| nvfp4:long@rel-4 | off | math500 | 46/50 | 92.0% | 471 | 395 | 263 (0) | 1 | 0 |
| nvfp4:long@rel-4 | on | math500 | 50/50 | 100.0% | 494 | 345 | 377 (141) | 0 | 0 |
| nvfp4:long@main-4 | off | math500 | 48/50 | 96.0% | 478 | 410 | 266 (0) | 2 | 0 |
| nvfp4:long@main-4 | on | math500 | 50/50 | 100.0% | 514 | 407 | 350 (124) | 0 | 0 |
