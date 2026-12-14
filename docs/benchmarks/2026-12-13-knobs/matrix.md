| Config | Reasoning | prose | code | struct | edit | game tok/s | game tokens (think) | game time | parses | GPU % / W (game) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| nvfp4:long@kn-base-1 | off | 205 | 400 | 530 | 740 | 420 | 2191 (0) | 5s | 2/3 | 93 / 212 |
| nvfp4:long@kn-pool8-1 | off | 212 | 386 | 515 | 744 | 399 | 2288 (0) | 6s | 2/3 | 93 / 192 |
| nvfp4:long@kn-pool11-1 | off | 204 | 405 | 471 | 737 | 422 | 2594 (0) | 6s | 3/3 | 93 / 198 |
| nvfp4:long@kn-pool19-1 | off | 210 | 415 | 514 | 741 | 401 | 2328 (0) | 6s | 3/3 | 94 / 197 |
| nvfp4:long@kn-pool23-1 | off | 205 | 374 | 470 | 697 | 383 | 2175 (0) | 6s | 3/3 | 94 / 186 |
| nvfp4:long@kn-pcores-1 | off | 206 | 380 | 511 | 736 | 397 | 2609 (0) | 7s | 3/3 | 93 / 190 |
| nvfp4:long@kn-spec6-1 | off | 208 | 399 | 524 | 726 | 423 | 2338 (0) | 6s | 3/3 | 94 / 198 |
| nvfp4:long@kn-sfx0-1 | off | 212 | 406 | 515 | 744 | 412 | 2351 (0) | 6s | 3/3 | 93 / 197 |
| nvfp4:long@kn-sfx2-1 | off | 203 | 420 | 514 | 733 | 407 | 2431 (0) | 6s | 3/3 | 94 / 198 |
| nvfp4:long@kn-swap192-1 | off | 207 | 385 | 491 | 731 | 413 | 2061 (0) | 5s | 3/3 | 94 / 198 |
| nvfp4:long@kn-res400-1 | off | 210 | 402 | 522 | 726 | 429 | 2509 (0) | 6s | 3/3 | 94 / 200 |
| nvfp4:long@kn-base-2 | off | 202 | 398 | 509 | 711 | 422 | 2227 (0) | 5s | 3/3 | 94 / 200 |
| nvfp4:long@kn-pool8-2 | off | 203 | 368 | 503 | 704 | 396 | 2276 (0) | 6s | 3/3 | 94 / 194 |
| nvfp4:long@kn-pool11-2 | off | 215 | 408 | 512 | 738 | 420 | 2046 (0) | 5s | 3/3 | 93 / 197 |
| nvfp4:long@kn-pool19-2 | off | 202 | 384 | 489 | 728 | 409 | 2233 (0) | 6s | 3/3 | 93 / 198 |
| nvfp4:long@kn-pool23-2 | off | 200 | 363 | 486 | 701 | 378 | 2173 (0) | 6s | 3/3 | 95 / 187 |
| nvfp4:long@kn-pcores-2 | off | 205 | 363 | 518 | 730 | 395 | 2405 (0) | 7s | 3/3 | 94 / 191 |
| nvfp4:long@kn-spec6-2 | off | 212 | 408 | 515 | 730 | 440 | 2303 (0) | 5s | 3/3 | 94 / 198 |
| nvfp4:long@kn-spec12-2 | off | 204 | 415 | 517 | 735 | 436 | 2245 (0) | 5s | 3/3 | 92 / 201 |
| nvfp4:long@kn-sfx0-2 | off | 209 | 372 | 530 | 712 | 439 | 2130 (0) | 5s | 3/3 | 94 / 202 |
| nvfp4:long@kn-sfx2-2 | off | 206 | 405 | 536 | 726 | 424 | 2146 (0) | 5s | 3/3 | 94 / 201 |
| nvfp4:long@kn-swap192-2 | off | 210 | 364 | 517 | 727 | 426 | 2289 (0) | 6s | 3/3 | 94 / 200 |
| nvfp4:long@kn-res400-2 | off | 210 | 390 | 540 | 754 | 417 | 2091 (0) | 5s | 3/3 | 94 / 202 |

Agent task (read a codebase, write a feature): read = prompt tokens / time to first token, write = output tok/s while streaming, total = output tokens / wall time, answer = visible (non-reasoning) tokens / wall time.

| Config | Reasoning | prompt tokens | read tok/s | write tok/s | total tok/s | answer tok/s | TTFT | wall time | tokens (think) | parses |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| nvfp4:long@kn-base-1 | off | 23,400 | 16,233 | 503 | 419 | 419 | 1.4s | 9s | 3690 (0) | 3/3 |
| nvfp4:long@kn-pool8-1 | off | 23,400 | 16,328 | 476 | 403 | 403 | 1.4s | 10s | 3773 (0) | 3/3 |
| nvfp4:long@kn-pool11-1 | off | 23,400 | 16,625 | 502 | 419 | 419 | 1.4s | 8s | 3387 (0) | 3/3 |
| nvfp4:long@kn-pool19-1 | off | 23,401 | 15,671 | 494 | 411 | 411 | 1.5s | 8s | 3492 (0) | 3/3 |
| nvfp4:long@kn-pool23-1 | off | 23,400 | 15,466 | 446 | 375 | 375 | 1.5s | 9s | 3433 (0) | 3/3 |
| nvfp4:long@kn-pcores-1 | off | 23,400 | 15,733 | 453 | 372 | 372 | 1.5s | 8s | 3262 (0) | 3/3 |
| nvfp4:long@kn-spec6-1 | off | 23,399 | 16,421 | 506 | 419 | 419 | 1.4s | 8s | 3529 (0) | 3/3 |
| nvfp4:long@kn-sfx0-1 | off | 23,401 | 15,557 | 507 | 421 | 421 | 1.5s | 8s | 3343 (0) | 3/3 |
| nvfp4:long@kn-sfx2-1 | off | 23,400 | 15,379 | 504 | 413 | 413 | 1.5s | 8s | 3459 (0) | 3/3 |
| nvfp4:long@kn-swap192-1 | off | 23,400 | 14,101 | 499 | 397 | 397 | 1.7s | 9s | 3466 (0) | 3/3 |
| nvfp4:long@kn-res400-1 | off | 23,401 | 16,891 | 521 | 429 | 429 | 1.4s | 8s | 3364 (0) | 3/3 |
| nvfp4:long@kn-base-2 | off | 23,398 | 15,718 | 507 | 416 | 416 | 1.5s | 9s | 3704 (0) | 3/3 |
| nvfp4:long@kn-pool8-2 | off | 23,400 | 13,900 | 472 | 383 | 383 | 1.7s | 9s | 3381 (0) | 3/3 |
| nvfp4:long@kn-pool11-2 | off | 23,400 | 15,754 | 481 | 401 | 401 | 1.5s | 9s | 3497 (0) | 3/3 |
| nvfp4:long@kn-pool19-2 | off | 23,400 | 15,757 | 496 | 422 | 422 | 1.5s | 9s | 3944 (0) | 3/3 |
| nvfp4:long@kn-pool23-2 | off | 23,401 | 15,868 | 445 | 377 | 377 | 1.5s | 9s | 3498 (0) | 3/3 |
| nvfp4:long@kn-pcores-2 | off | 23,399 | 16,202 | 473 | 392 | 392 | 1.4s | 9s | 3493 (0) | 3/3 |
| nvfp4:long@kn-spec6-2 | off | 23,399 | 15,957 | 520 | 438 | 438 | 1.5s | 9s | 3907 (0) | 3/3 |
| nvfp4:long@kn-spec12-2 | off | 23,401 | 15,465 | 522 | 425 | 425 | 1.5s | 9s | 3674 (0) | 3/3 |
| nvfp4:long@kn-sfx0-2 | off | 23,399 | 15,724 | 511 | 404 | 404 | 1.5s | 8s | 3488 (0) | 3/3 |
| nvfp4:long@kn-sfx2-2 | off | 23,399 | 15,417 | 492 | 394 | 394 | 1.5s | 8s | 3213 (0) | 3/3 |
| nvfp4:long@kn-swap192-2 | off | 23,400 | 13,860 | 495 | 391 | 391 | 1.7s | 8s | 2984 (0) | 3/3 |
| nvfp4:long@kn-res400-2 | off | 23,400 | 17,292 | 522 | 443 | 443 | 1.4s | 9s | 3799 (0) | 3/3 |

| Config | Prompt tokens | Prompt read tok/s (client) | server | TTFT |
|---|---:|---:|---:|---:|
