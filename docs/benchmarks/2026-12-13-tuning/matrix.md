| Config | Reasoning | prose | code | struct | edit | game tok/s | game tokens (think) | game time | parses | GPU % / W (game) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| nvfp4:long@newdef | off | 204 | 416 | 499 | 721 | 433 | 2179 (0) | 5s | 3/3 | 93 / 198 |
| nvfp4:long@newdef | on | 208 | 288 | 433 | 481 | 312 | 4295 (2600) | 14s | 3/3 | 93 / 196 |

Agent task (read a codebase, write a feature): read = prompt tokens / time to first token, write = output tok/s while streaming, total = output tokens / wall time, answer = visible (non-reasoning) tokens / wall time.

| Config | Reasoning | prompt tokens | read tok/s | write tok/s | total tok/s | answer tok/s | TTFT | wall time | tokens (think) | parses |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| nvfp4:long@base | off | 23,401 | 3,247 | 502 | 251 | 251 | 7.2s | 15s | 3601 (0) | 3/3 |
| nvfp4:long@pcs0 | off | 23,399 | 10,178 | 499 | 367 | 367 | 2.3s | 9s | 3197 (0) | 3/3 |
| nvfp4:long@pcs03 | off | 23,401 | 11,207 | 512 | 389 | 389 | 2.1s | 9s | 3374 (0) | 3/3 |
| nvfp4:long@pcs09 | off | 23,399 | 12,868 | 500 | 404 | 404 | 1.8s | 9s | 3730 (0) | 3/3 |
| nvfp4:long@novis | off | 23,402 | 17,593 | 526 | 443 | 443 | 1.3s | 9s | 3823 (0) | 3/3 |
| nvfp4:long@novis-pcs0 | off | 23,400 | 17,310 | 514 | 432 | 432 | 1.4s | 8s | 3660 (0) | 3/3 |
| nvfp4:long@base2 | off | 23,400 | 14,075 | 511 | 402 | 402 | 1.7s | 9s | 3582 (0) | 3/3 |
| nvfp4:long@pcs0-c16k | off | 23,400 | 17,449 | 484 | 410 | 410 | 1.3s | 9s | 3577 (0) | 3/3 |
| nvfp4:long@pcs0-c8k | off | 23,399 | 17,788 | 507 | 427 | 427 | 1.3s | 8s | 3513 (0) | 3/3 |
| nvfp4:long@c16k | off | 23,400 | 18,324 | 494 | 416 | 416 | 1.3s | 8s | 3384 (0) | 3/3 |
| nvfp4:long@pcs0-2 | off | 23,400 | 12,128 | 522 | 408 | 408 | 1.9s | 9s | 3545 (0) | 3/3 |
| nvfp4:long@ab-base-1 | off | 23,401 | 12,364 | 506 | 402 | 402 | 1.9s | 9s | 3536 (0) | 3/3 |
| nvfp4:long@ab-c16k-1 | off | 23,399 | 17,971 | 459 | 398 | 398 | 1.3s | 9s | 3797 (0) | 3/3 |
| nvfp4:long@ab-novis-1 | off | 23,399 | 16,340 | 509 | 416 | 416 | 1.4s | 8s | 3370 (0) | 3/3 |
| nvfp4:long@ab-novis-c16k-1 | off | 23,401 | 17,723 | 496 | 416 | 416 | 1.3s | 8s | 3296 (0) | 3/3 |
| nvfp4:long@ab-base-2 | off | 23,401 | 13,625 | 513 | 405 | 405 | 1.7s | 9s | 3632 (0) | 3/3 |
| nvfp4:long@ab-c16k-2 | off | 23,400 | 17,477 | 463 | 397 | 397 | 1.3s | 9s | 3659 (0) | 3/3 |
| nvfp4:long@ab-novis-2 | off | 23,400 | 17,615 | 527 | 433 | 433 | 1.3s | 8s | 3402 (0) | 3/3 |
| nvfp4:long@ab-novis-c16k-2 | off | 23,400 | 17,984 | 494 | 417 | 417 | 1.3s | 8s | 3394 (0) | 3/3 |
| nvfp4:long@ab-base-3 | off | 23,398 | 13,837 | 505 | 425 | 425 | 1.7s | 11s | 4502 (0) | 3/3 |
| nvfp4:long@ab-c16k-3 | off | 23,402 | 17,803 | 470 | 396 | 396 | 1.3s | 9s | 3519 (0) | 3/3 |
| nvfp4:long@ab-novis-3 | off | 23,401 | 19,290 | 506 | 420 | 420 | 1.2s | 8s | 3450 (0) | 3/3 |
| nvfp4:long@ab-novis-c16k-3 | off | 23,400 | 18,039 | 437 | 382 | 382 | 1.3s | 8s | 3423 (0) | 3/3 |
| nvfp4:long@cm-auto-1 | off | 23,401 | 12,247 | 492 | 394 | 394 | 1.9s | 10s | 3973 (0) | 3/3 |
| nvfp4:long@cm-c16k-1 | off | 23,401 | 17,614 | 459 | 384 | 384 | 1.3s | 8s | 3400 (0) | 3/3 |
| nvfp4:long@cm-c24k-1 | off | 23,400 | 14,559 | 510 | 401 | 401 | 1.6s | 8s | 3073 (0) | 3/3 |
| nvfp4:long@cm-c32k-1 | off | 23,401 | 13,185 | 504 | 401 | 401 | 1.8s | 9s | 3325 (0) | 3/3 |
| nvfp4:long@cm-auto-2 | off | 23,400 | 12,169 | 519 | 405 | 405 | 1.9s | 9s | 3690 (0) | 3/3 |
| nvfp4:long@cm-c16k-2 | off | 23,400 | 17,925 | 461 | 392 | 392 | 1.3s | 9s | 3520 (0) | 3/3 |
| nvfp4:long@cm-c24k-2 | off | 23,401 | 15,398 | 503 | 416 | 416 | 1.5s | 8s | 3481 (0) | 3/3 |
| nvfp4:long@cm-c32k-2 | off | 23,401 | 14,732 | 505 | 414 | 414 | 1.6s | 9s | 3535 (0) | 3/3 |
| nvfp4:long@cm-auto-3 | off | 23,401 | 12,852 | 506 | 401 | 401 | 1.8s | 9s | 3401 (0) | 3/3 |
| nvfp4:long@cm-c16k-3 | off | 23,401 | 17,585 | 462 | 385 | 385 | 1.3s | 9s | 3303 (0) | 3/3 |
| nvfp4:long@cm-c24k-3 | off | 23,398 | 15,135 | 522 | 428 | 428 | 1.5s | 9s | 3652 (0) | 3/3 |
| nvfp4:long@cm-c32k-3 | off | 23,399 | 15,248 | 505 | 404 | 404 | 1.5s | 8s | 3227 (0) | 3/3 |
| nvfp4:long@pf-auto-1 | off | 23,400 | 13,301 | 503 | 402 | 402 | 1.8s | 9s | 3463 (0) | 3/3 |
| nvfp4:long@pf-c16k-1 | off | 23,401 | 17,442 | 496 | 417 | 417 | 1.3s | 9s | 3852 (0) | 3/3 |
| nvfp4:long@pf-c16k-r3k-1 | off | 23,400 | 18,408 | 506 | 442 | 442 | 1.3s | 9s | 4051 (0) | 3/3 |
| nvfp4:long@pf-c16k-r4k-1 | off | 23,399 | 16,247 | 510 | 425 | 425 | 1.4s | 9s | 3602 (0) | 3/3 |
| nvfp4:long@pf-auto-2 | off | 23,400 | 13,188 | 494 | 381 | 381 | 1.8s | 8s | 3114 (0) | 3/3 |
| nvfp4:long@pf-c16k-2 | off | 23,401 | 17,430 | 445 | 376 | 376 | 1.3s | 9s | 3358 (0) | 3/3 |
| nvfp4:long@pf-c16k-r3k-2 | off | 23,400 | 18,561 | 488 | 406 | 406 | 1.3s | 8s | 3368 (0) | 3/3 |
| nvfp4:long@pf-c16k-r4k-2 | off | 23,399 | 14,314 | 478 | 392 | 392 | 1.6s | 9s | 3521 (0) | 3/3 |
| nvfp4:long@pf-auto-3 | off | 23,400 | 11,666 | 510 | 390 | 390 | 2.0s | 9s | 3444 (0) | 3/3 |
| nvfp4:long@pf-c16k-3 | off | 23,401 | 17,651 | 469 | 391 | 391 | 1.3s | 9s | 3396 (0) | 3/3 |
| nvfp4:long@pf-c16k-r3k-3 | off | 23,400 | 18,610 | 511 | 440 | 440 | 1.3s | 8s | 3579 (0) | 3/3 |
| nvfp4:long@pf-c16k-r4k-3 | off | 23,400 | 15,569 | 496 | 411 | 411 | 1.5s | 9s | 3380 (0) | 3/3 |
| nvfp4:long@newdef | off | 23,400 | 18,539 | 516 | 427 | 427 | 1.3s | 8s | 3649 (0) | 3/3 |
| nvfp4:long@newdef | on | 23,399 | 17,615 | 366 | 346 | 165 | 1.3s | 23s | 8253 (4370) | 3/3 |

| Config | Prompt tokens | Prompt read tok/s (client) | server | TTFT |
|---|---:|---:|---:|---:|
| nvfp4:long@base | 3,989 | 10,680 | 11,880 | 0.4s |
| nvfp4:long@base | 32,970 | 3,288 | 3,305 | 10.0s |
| nvfp4:long@base | 135,185 | 7,392 | 7,459 | 18.3s |
| nvfp4:long@pcs0 | 3,991 | 12,660 | 15,418 | 0.3s |
| nvfp4:long@pcs0 | 32,972 | 4,017 | 4,048 | 8.2s |
| nvfp4:long@pcs0 | 135,184 | 8,212 | 8,257 | 16.5s |
| nvfp4:long@pcs03 | 3,990 | 13,945 | 18,114 | 0.3s |
| nvfp4:long@pcs03 | 32,971 | 4,424 | 4,454 | 7.5s |
| nvfp4:long@pcs03 | 135,186 | 8,802 | 8,856 | 15.4s |
| nvfp4:long@pcs09 | 3,991 | 13,099 | 16,734 | 0.3s |
| nvfp4:long@pcs09 | 32,972 | 8,929 | 9,061 | 4.2s |
| nvfp4:long@pcs09 | 135,183 | 9,258 | 9,312 | 14.6s |
| nvfp4:long@novis | 3,990 | 13,303 | 16,007 | 0.3s |
| nvfp4:long@novis | 32,971 | 14,460 | 14,744 | 2.3s |
| nvfp4:long@novis | 135,186 | 13,723 | 13,870 | 9.9s |
| nvfp4:long@novis-pcs0 | 3,990 | 13,643 | 16,751 | 0.3s |
| nvfp4:long@novis-pcs0 | 32,971 | 13,671 | 13,976 | 2.4s |
| nvfp4:long@novis-pcs0 | 135,185 | 11,601 | 11,682 | 11.7s |
| nvfp4:long@base2 | 3,991 | 12,388 | 15,501 | 0.3s |
| nvfp4:long@base2 | 32,970 | 12,401 | 12,622 | 2.7s |
| nvfp4:long@base2 | 135,185 | 9,798 | 9,874 | 13.8s |
| nvfp4:long@pcs0-c16k | 3,990 | 12,313 | 13,804 | 0.3s |
| nvfp4:long@pcs0-c16k | 32,971 | 18,547 | 19,113 | 1.8s |
| nvfp4:long@pcs0-c16k | 135,186 | 18,833 | 19,088 | 7.2s |
| nvfp4:long@pcs0-c8k | 3,989 | 12,396 | 15,570 | 0.3s |
| nvfp4:long@pcs0-c8k | 32,971 | 17,980 | 18,514 | 1.8s |
| nvfp4:long@pcs0-c8k | 135,186 | 18,094 | 18,357 | 7.5s |
| nvfp4:long@c16k | 3,990 | 12,596 | 15,994 | 0.3s |
| nvfp4:long@c16k | 32,972 | 19,059 | 19,855 | 1.7s |
| nvfp4:long@c16k | 135,184 | 18,990 | 19,238 | 7.1s |
| nvfp4:long@pcs0-2 | 3,990 | 14,023 | 17,427 | 0.3s |
| nvfp4:long@pcs0-2 | 32,971 | 5,862 | 5,905 | 5.7s |
| nvfp4:long@pcs0-2 | 135,185 | 9,186 | 9,249 | 14.7s |
| nvfp4:long@ab-base-1 | 3,991 | 12,667 | 15,922 | 0.3s |
| nvfp4:long@ab-base-1 | 32,971 | 8,282 | 8,387 | 4.6s |
| nvfp4:long@ab-base-1 | 135,185 | 9,152 | 9,230 | 14.8s |
| nvfp4:long@ab-c16k-1 | 3,989 | 11,648 | 13,581 | 0.3s |
| nvfp4:long@ab-c16k-1 | 32,971 | 18,379 | 19,057 | 1.8s |
| nvfp4:long@ab-c16k-1 | 135,185 | 19,005 | 19,261 | 7.1s |
| nvfp4:long@ab-novis-1 | 3,990 | 13,483 | 16,425 | 0.3s |
| nvfp4:long@ab-novis-1 | 32,971 | 13,540 | 13,762 | 2.4s |
| nvfp4:long@ab-novis-1 | 135,184 | 11,235 | 11,329 | 12.1s |
| nvfp4:long@ab-novis-c16k-1 | 3,990 | 12,105 | 13,865 | 0.3s |
| nvfp4:long@ab-novis-c16k-1 | 32,971 | 18,488 | 19,132 | 1.8s |
| nvfp4:long@ab-novis-c16k-1 | 135,185 | 19,069 | 19,334 | 7.1s |
| nvfp4:long@ab-base-2 | 3,990 | 12,819 | 16,550 | 0.3s |
| nvfp4:long@ab-base-2 | 32,971 | 11,971 | 12,322 | 2.8s |
| nvfp4:long@ab-base-2 | 135,185 | 9,840 | 9,908 | 13.7s |
| nvfp4:long@ab-c16k-2 | 3,990 | 11,907 | 13,517 | 0.3s |
| nvfp4:long@ab-c16k-2 | 32,971 | 18,332 | 18,973 | 1.8s |
| nvfp4:long@ab-c16k-2 | 135,185 | 18,885 | 19,143 | 7.2s |
| nvfp4:long@ab-novis-2 | 3,990 | 12,370 | 15,808 | 0.3s |
| nvfp4:long@ab-novis-2 | 32,968 | 14,152 | 14,513 | 2.3s |
| nvfp4:long@ab-novis-2 | 135,185 | 11,620 | 11,714 | 11.6s |
| nvfp4:long@ab-novis-c16k-2 | 3,990 | 11,588 | 13,448 | 0.3s |
| nvfp4:long@ab-novis-c16k-2 | 32,972 | 18,683 | 19,235 | 1.8s |
| nvfp4:long@ab-novis-c16k-2 | 135,184 | 18,696 | 18,954 | 7.2s |
| nvfp4:long@ab-base-3 | 3,989 | 12,295 | 15,233 | 0.3s |
| nvfp4:long@ab-base-3 | 32,971 | 12,117 | 12,363 | 2.7s |
| nvfp4:long@ab-base-3 | 135,185 | 9,901 | 9,972 | 13.7s |
| nvfp4:long@ab-c16k-3 | 3,990 | 11,845 | 13,623 | 0.3s |
| nvfp4:long@ab-c16k-3 | 32,972 | 18,322 | 18,904 | 1.8s |
| nvfp4:long@ab-c16k-3 | 135,185 | 18,914 | 19,170 | 7.1s |
| nvfp4:long@ab-novis-3 | 3,991 | 12,974 | 15,850 | 0.3s |
| nvfp4:long@ab-novis-3 | 32,972 | 14,832 | 15,174 | 2.2s |
| nvfp4:long@ab-novis-3 | 135,186 | 14,130 | 14,239 | 9.6s |
| nvfp4:long@ab-novis-c16k-3 | 3,990 | 12,310 | 13,776 | 0.3s |
| nvfp4:long@ab-novis-c16k-3 | 32,971 | 18,391 | 19,126 | 1.8s |
| nvfp4:long@ab-novis-c16k-3 | 135,185 | 18,847 | 19,088 | 7.2s |
| nvfp4:long@cm-auto-1 | 3,990 | 13,704 | 17,259 | 0.3s |
| nvfp4:long@cm-auto-1 | 32,971 | 8,557 | 8,680 | 4.4s |
| nvfp4:long@cm-auto-1 | 135,184 | 9,185 | 9,261 | 14.7s |
| nvfp4:long@cm-c16k-1 | 3,990 | 12,247 | 14,292 | 0.3s |
| nvfp4:long@cm-c16k-1 | 32,970 | 18,687 | 19,199 | 1.8s |
| nvfp4:long@cm-c16k-1 | 135,185 | 18,822 | 19,071 | 7.2s |
| nvfp4:long@cm-c24k-1 | 3,990 | 13,568 | 16,817 | 0.3s |
| nvfp4:long@cm-c24k-1 | 32,970 | 19,732 | 20,640 | 1.7s |
| nvfp4:long@cm-c24k-1 | 135,184 | 17,642 | 17,981 | 7.7s |
| nvfp4:long@cm-c32k-1 | 3,990 | 13,544 | 17,285 | 0.3s |
| nvfp4:long@cm-c32k-1 | 32,970 | 18,928 | 19,521 | 1.7s |
| nvfp4:long@cm-c32k-1 | 135,185 | 15,953 | 16,131 | 8.5s |
| nvfp4:long@cm-auto-2 | 3,989 | 13,918 | 17,639 | 0.3s |
| nvfp4:long@cm-auto-2 | 32,971 | 4,819 | 4,872 | 6.8s |
| nvfp4:long@cm-auto-2 | 135,183 | 9,073 | 9,135 | 14.9s |
| nvfp4:long@cm-c16k-2 | 3,990 | 12,289 | 14,031 | 0.3s |
| nvfp4:long@cm-c16k-2 | 32,972 | 18,476 | 19,121 | 1.8s |
| nvfp4:long@cm-c16k-2 | 135,185 | 18,833 | 19,106 | 7.2s |
| nvfp4:long@cm-c24k-2 | 3,991 | 12,527 | 15,093 | 0.3s |
| nvfp4:long@cm-c24k-2 | 32,972 | 19,698 | 20,640 | 1.7s |
| nvfp4:long@cm-c24k-2 | 135,186 | 17,993 | 18,221 | 7.5s |
| nvfp4:long@cm-c32k-2 | 3,990 | 13,183 | 16,508 | 0.3s |
| nvfp4:long@cm-c32k-2 | 32,971 | 19,859 | 20,667 | 1.7s |
| nvfp4:long@cm-c32k-2 | 135,185 | 17,196 | 17,369 | 7.9s |
| nvfp4:long@cm-auto-3 | 3,990 | 13,157 | 16,084 | 0.3s |
| nvfp4:long@cm-auto-3 | 32,972 | 8,469 | 8,576 | 4.0s |
| nvfp4:long@cm-auto-3 | 135,186 | 9,259 | 9,321 | 14.6s |
| nvfp4:long@cm-c16k-3 | 3,989 | 11,808 | 13,296 | 0.3s |
| nvfp4:long@cm-c16k-3 | 32,972 | 18,551 | 19,067 | 1.8s |
| nvfp4:long@cm-c16k-3 | 135,185 | 18,841 | 19,056 | 7.2s |
| nvfp4:long@cm-c24k-3 | 3,990 | 12,655 | 16,501 | 0.3s |
| nvfp4:long@cm-c24k-3 | 32,971 | 19,820 | 20,900 | 1.7s |
| nvfp4:long@cm-c24k-3 | 135,183 | 17,956 | 18,175 | 7.5s |
| nvfp4:long@cm-c32k-3 | 3,991 | 12,202 | 15,535 | 0.3s |
| nvfp4:long@cm-c32k-3 | 32,972 | 19,812 | 20,793 | 1.7s |
| nvfp4:long@cm-c32k-3 | 135,184 | 17,363 | 17,569 | 7.8s |
| nvfp4:long@pf-auto-1 | 3,990 | 13,056 | 16,503 | 0.3s |
| nvfp4:long@pf-auto-1 | 32,970 | 11,876 | 12,086 | 2.8s |
| nvfp4:long@pf-auto-1 | 135,185 | 9,462 | 9,530 | 14.3s |
| nvfp4:long@pf-c16k-1 | 3,990 | 11,697 | 13,921 | 0.3s |
| nvfp4:long@pf-c16k-1 | 32,972 | 18,388 | 19,054 | 1.8s |
| nvfp4:long@pf-c16k-1 | 135,185 | 18,861 | 19,084 | 7.2s |
| nvfp4:long@pf-c16k-r3k-1 | 3,990 | 13,299 | 16,783 | 0.3s |
| nvfp4:long@pf-c16k-r3k-1 | 32,971 | 18,913 | 19,787 | 1.7s |
| nvfp4:long@pf-c16k-r3k-1 | 135,185 | 18,403 | 18,610 | 7.3s |
| nvfp4:long@pf-c16k-r4k-1 | 3,991 | 13,358 | 16,446 | 0.3s |
| nvfp4:long@pf-c16k-r4k-1 | 32,972 | 18,115 | 18,622 | 1.8s |
| nvfp4:long@pf-c16k-r4k-1 | 135,184 | 17,434 | 17,703 | 7.8s |
| nvfp4:long@pf-auto-2 | 3,990 | 13,900 | 16,457 | 0.3s |
| nvfp4:long@pf-auto-2 | 32,971 | 10,910 | 11,167 | 3.1s |
| nvfp4:long@pf-auto-2 | 135,185 | 9,481 | 9,554 | 14.3s |
| nvfp4:long@pf-c16k-2 | 3,991 | 12,331 | 14,012 | 0.3s |
| nvfp4:long@pf-c16k-2 | 32,970 | 18,482 | 19,074 | 1.8s |
| nvfp4:long@pf-c16k-2 | 135,186 | 18,813 | 19,042 | 7.2s |
| nvfp4:long@pf-c16k-r3k-2 | 3,991 | 13,141 | 16,922 | 0.3s |
| nvfp4:long@pf-c16k-r3k-2 | 32,971 | 19,107 | 19,908 | 1.7s |
| nvfp4:long@pf-c16k-r3k-2 | 135,184 | 17,992 | 18,229 | 7.5s |
| nvfp4:long@pf-c16k-r4k-2 | 3,990 | 12,544 | 15,719 | 0.3s |
| nvfp4:long@pf-c16k-r4k-2 | 32,971 | 16,227 | 16,642 | 2.0s |
| nvfp4:long@pf-c16k-r4k-2 | 135,185 | 16,910 | 17,124 | 8.0s |
| nvfp4:long@pf-auto-3 | 3,988 | 13,908 | 16,863 | 0.3s |
| nvfp4:long@pf-auto-3 | 32,968 | 5,759 | 5,813 | 5.8s |
| nvfp4:long@pf-auto-3 | 135,185 | 8,992 | 9,051 | 15.0s |
| nvfp4:long@pf-c16k-3 | 3,989 | 11,679 | 13,538 | 0.3s |
| nvfp4:long@pf-c16k-3 | 32,970 | 18,491 | 19,095 | 1.8s |
| nvfp4:long@pf-c16k-3 | 135,186 | 18,805 | 19,080 | 7.2s |
| nvfp4:long@pf-c16k-r3k-3 | 3,989 | 13,803 | 17,328 | 0.3s |
| nvfp4:long@pf-c16k-r3k-3 | 32,972 | 19,114 | 19,932 | 1.7s |
| nvfp4:long@pf-c16k-r3k-3 | 135,185 | 18,156 | 18,370 | 7.4s |
| nvfp4:long@pf-c16k-r4k-3 | 3,989 | 13,121 | 16,538 | 0.3s |
| nvfp4:long@pf-c16k-r4k-3 | 32,972 | 16,954 | 17,635 | 1.9s |
| nvfp4:long@pf-c16k-r4k-3 | 135,185 | 17,213 | 17,425 | 7.9s |
| nvfp4:long@newdef | 3,991 | 12,302 | 15,656 | 0.3s |
| nvfp4:long@newdef | 32,969 | 18,898 | 19,742 | 1.7s |
| nvfp4:long@newdef | 135,184 | 19,000 | 19,239 | 7.1s |
