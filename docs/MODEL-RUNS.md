# Every benchmark run, by model

Written by `python scripts/records.py runs` from the committed results; don't edit it. What to think of each model is in [MODELS.md](MODELS.md).

**How to read it.** Write and total tok/s: the mean over the six usual tasks (prose, code, JSON, edit, game, agent), reasoning off and on; higher is better. Write counts from the first to the last output token, total the whole request. Whole programs: of six prompts that ask for one, two answers each. Read tok/s: prompt tokens to the first output token, by prompt size. Card / RAM: the most the server took, in GiB. Accuracy: problems solved. "–": not measured in that run. **stopped**: a guard or an error ended the run early. A folder's `games/`, `evals/` and logs hold the answers themselves.

## basalt-nvfp4

34.4 GB, [jesdga/Qwen4-35B-A3B-Basalt](https://huggingface.co/jesdga/Qwen4-35B-A3B-Basalt/tree/fde27ca96fb02865c677d689a453ae23e826ddfb) at `fde27ca9`: `Qwen4-35B-A3B-NVFP4.basalt`. Bring it back: `python scripts/install.py --stack basalt --model basalt-nvfp4`

| Date | Run | Engine | Off: write / total tok/s | On: write / total tok/s | Off: whole programs | On: whole programs | Read tok/s | Card / RAM GiB | Accuracy |
|---|---|---|---:|---:|---:|---:|---|---:|---|
| 2026-12-13 | [nvfp4:long@base](benchmarks/2026-12-13-desktop/matrix.json) | – | 256 / 242 | – | – | – | – | – | – |
| 2026-12-13 | [nvfp4:long@novis](benchmarks/2026-12-13-desktop/matrix.json) | – | 457 / 408 | – | – | – | – | – | – |
| 2026-12-13 | [nvfp4:long@rr1024](benchmarks/2026-12-13-desktop/matrix.json) **stopped** | – | – | – | – | – | – | – | – |
| 2026-12-13 | [nvfp4:long@novis-rr1024](benchmarks/2026-12-13-desktop/matrix.json) | – | 450 / 400 | – | – | – | – | – | – |
| 2026-12-13 | [nvfp4:long@base2](benchmarks/2026-12-13-desktop/matrix.json) | – | 437 / 389 | – | – | – | – | – | – |
| 2026-12-13 | [nvfp4:long@base-1](benchmarks/2026-12-13-desktop/matrix.json) | – | – | – | – | – | – | – | – |
| 2026-12-13 | [nvfp4:long@novis-1](benchmarks/2026-12-13-desktop/matrix.json) | – | – | – | – | – | – | – | – |
| 2026-12-13 | [nvfp4:long@base-2](benchmarks/2026-12-13-desktop/matrix.json) | – | – | – | – | – | – | – | – |
| 2026-12-13 | [nvfp4:long@novis-2](benchmarks/2026-12-13-desktop/matrix.json) | – | – | – | – | – | – | – | – |
| 2026-12-13 | [nvfp4:long@base-3](benchmarks/2026-12-13-desktop/matrix.json) | – | – | – | – | – | – | – | – |
| 2026-12-13 | [nvfp4:long@novis-3](benchmarks/2026-12-13-desktop/matrix.json) | – | – | – | – | – | – | – | – |
| 2026-12-13 | [nvfp4:long@desk](benchmarks/2026-12-13-desktop/matrix.json) | – | 453 / 399 | 330 / 291 | – | – | 33K: 2,974; 135K: 7,262 | – | – |
| 2026-12-13 | [nvfp4:long@base](benchmarks/2026-12-13-tuning/matrix.json) | – | 502 / 251 (1 of 6 tasks) | – | – | – | 33K: 3,282; 135K: 7,392 | – | – |
| 2026-12-13 | [nvfp4:long@pcs0](benchmarks/2026-12-13-tuning/matrix.json) | – | 499 / 367 (1 of 6 tasks) | – | – | – | 33K: 4,013; 135K: 8,212 | – | – |
| 2026-12-13 | [nvfp4:long@pcs03](benchmarks/2026-12-13-tuning/matrix.json) | – | 512 / 389 (1 of 6 tasks) | – | – | – | 33K: 4,423; 135K: 8,802 | – | – |
| 2026-12-13 | [nvfp4:long@pcs09](benchmarks/2026-12-13-tuning/matrix.json) | – | 500 / 404 (1 of 6 tasks) | – | – | – | 33K: 7,815; 135K: 9,257 | – | – |
| 2026-12-13 | [nvfp4:long@novis](benchmarks/2026-12-13-tuning/matrix.json) | – | 526 / 443 (1 of 6 tasks) | – | – | – | 33K: 14,445; 135K: 13,703 | – | – |
| 2026-12-13 | [nvfp4:long@novis-pcs0](benchmarks/2026-12-13-tuning/matrix.json) | – | 514 / 432 (1 of 6 tasks) | – | – | – | 33K: 13,667; 135K: 11,593 | – | – |
| 2026-12-13 | [nvfp4:long@base2](benchmarks/2026-12-13-tuning/matrix.json) | – | 511 / 402 (1 of 6 tasks) | – | – | – | 33K: 12,400; 135K: 9,798 | – | – |
| 2026-12-13 | [nvfp4:long@pcs0-c16k](benchmarks/2026-12-13-tuning/matrix.json) | – | 484 / 410 (1 of 6 tasks) | – | – | – | 33K: 18,547; 135K: 18,830 | – | – |
| 2026-12-13 | [nvfp4:long@pcs0-c8k](benchmarks/2026-12-13-tuning/matrix.json) | – | 507 / 427 (1 of 6 tasks) | – | – | – | 33K: 17,964; 135K: 18,093 | – | – |
| 2026-12-13 | [nvfp4:long@c16k](benchmarks/2026-12-13-tuning/matrix.json) | – | 494 / 416 (1 of 6 tasks) | – | – | – | 33K: 19,059; 135K: 18,987 | – | – |
| 2026-12-13 | [nvfp4:long@pcs0-2](benchmarks/2026-12-13-tuning/matrix.json) | – | 522 / 408 (1 of 6 tasks) | – | – | – | 33K: 5,782; 135K: 9,186 | – | – |
| 2026-12-13 | [nvfp4:long@ab-base-1](benchmarks/2026-12-13-tuning/matrix.json) | – | 506 / 402 (1 of 6 tasks) | – | – | – | 33K: 7,137; 135K: 9,152 | – | – |
| 2026-12-13 | [nvfp4:long@ab-c16k-1](benchmarks/2026-12-13-tuning/matrix.json) | – | 459 / 398 (1 of 6 tasks) | – | – | – | 33K: 18,377; 135K: 19,004 | – | – |
| 2026-12-13 | [nvfp4:long@ab-novis-1](benchmarks/2026-12-13-tuning/matrix.json) | – | 509 / 416 (1 of 6 tasks) | – | – | – | 33K: 13,539; 135K: 11,210 | – | – |
| 2026-12-13 | [nvfp4:long@ab-novis-c16k-1](benchmarks/2026-12-13-tuning/matrix.json) | – | 496 / 416 (1 of 6 tasks) | – | – | – | 33K: 18,487; 135K: 19,068 | – | – |
| 2026-12-13 | [nvfp4:long@ab-base-2](benchmarks/2026-12-13-tuning/matrix.json) | – | 513 / 405 (1 of 6 tasks) | – | – | – | 33K: 11,927; 135K: 9,838 | – | – |
| 2026-12-13 | [nvfp4:long@ab-c16k-2](benchmarks/2026-12-13-tuning/matrix.json) | – | 463 / 397 (1 of 6 tasks) | – | – | – | 33K: 18,325; 135K: 18,883 | – | – |
| 2026-12-13 | [nvfp4:long@ab-novis-2](benchmarks/2026-12-13-tuning/matrix.json) | – | 527 / 433 (1 of 6 tasks) | – | – | – | 33K: 14,136; 135K: 11,612 | – | – |
| 2026-12-13 | [nvfp4:long@ab-novis-c16k-2](benchmarks/2026-12-13-tuning/matrix.json) | – | 494 / 417 (1 of 6 tasks) | – | – | – | 33K: 18,679; 135K: 18,694 | – | – |
| 2026-12-13 | [nvfp4:long@ab-base-3](benchmarks/2026-12-13-tuning/matrix.json) | – | 505 / 425 (1 of 6 tasks) | – | – | – | 33K: 12,117; 135K: 9,899 | – | – |
| 2026-12-13 | [nvfp4:long@ab-c16k-3](benchmarks/2026-12-13-tuning/matrix.json) | – | 470 / 396 (1 of 6 tasks) | – | – | – | 33K: 18,320; 135K: 18,910 | – | – |
| 2026-12-13 | [nvfp4:long@ab-novis-3](benchmarks/2026-12-13-tuning/matrix.json) | – | 506 / 420 (1 of 6 tasks) | – | – | – | 33K: 14,832; 135K: 14,025 | – | – |
| 2026-12-13 | [nvfp4:long@ab-novis-c16k-3](benchmarks/2026-12-13-tuning/matrix.json) | – | 437 / 382 (1 of 6 tasks) | – | – | – | 33K: 18,391; 135K: 18,845 | – | – |
| 2026-12-13 | [nvfp4:long@cm-auto-1](benchmarks/2026-12-13-tuning/matrix.json) | – | 492 / 394 (1 of 6 tasks) | – | – | – | 33K: 7,572; 135K: 9,184 | – | – |
| 2026-12-13 | [nvfp4:long@cm-c16k-1](benchmarks/2026-12-13-tuning/matrix.json) | – | 459 / 384 (1 of 6 tasks) | – | – | – | 33K: 18,683; 135K: 18,821 | – | – |
| 2026-12-13 | [nvfp4:long@cm-c24k-1](benchmarks/2026-12-13-tuning/matrix.json) | – | 510 / 401 (1 of 6 tasks) | – | – | – | 33K: 19,732; 135K: 17,640 | – | – |
| 2026-12-13 | [nvfp4:long@cm-c32k-1](benchmarks/2026-12-13-tuning/matrix.json) | – | 504 / 401 (1 of 6 tasks) | – | – | – | 33K: 18,918; 135K: 15,952 | – | – |
| 2026-12-13 | [nvfp4:long@cm-auto-2](benchmarks/2026-12-13-tuning/matrix.json) | – | 519 / 405 (1 of 6 tasks) | – | – | – | 33K: 4,817; 135K: 9,070 | – | – |
| 2026-12-13 | [nvfp4:long@cm-c16k-2](benchmarks/2026-12-13-tuning/matrix.json) | – | 461 / 392 (1 of 6 tasks) | – | – | – | 33K: 18,475; 135K: 18,830 | – | – |
| 2026-12-13 | [nvfp4:long@cm-c24k-2](benchmarks/2026-12-13-tuning/matrix.json) | – | 503 / 416 (1 of 6 tasks) | – | – | – | 33K: 19,690; 135K: 17,991 | – | – |
| 2026-12-13 | [nvfp4:long@cm-c32k-2](benchmarks/2026-12-13-tuning/matrix.json) | – | 505 / 414 (1 of 6 tasks) | – | – | – | 33K: 19,850; 135K: 17,196 | – | – |
| 2026-12-13 | [nvfp4:long@cm-auto-3](benchmarks/2026-12-13-tuning/matrix.json) | – | 506 / 401 (1 of 6 tasks) | – | – | – | 33K: 8,251; 135K: 9,247 | – | – |
| 2026-12-13 | [nvfp4:long@cm-c16k-3](benchmarks/2026-12-13-tuning/matrix.json) | – | 462 / 385 (1 of 6 tasks) | – | – | – | 33K: 18,550; 135K: 18,839 | – | – |
| 2026-12-13 | [nvfp4:long@cm-c24k-3](benchmarks/2026-12-13-tuning/matrix.json) | – | 522 / 428 (1 of 6 tasks) | – | – | – | 33K: 19,815; 135K: 17,955 | – | – |
| 2026-12-13 | [nvfp4:long@cm-c32k-3](benchmarks/2026-12-13-tuning/matrix.json) | – | 505 / 404 (1 of 6 tasks) | – | – | – | 33K: 19,811; 135K: 17,363 | – | – |
| 2026-12-13 | [nvfp4:long@pf-auto-1](benchmarks/2026-12-13-tuning/matrix.json) | – | 503 / 402 (1 of 6 tasks) | – | – | – | 33K: 11,841; 135K: 9,462 | – | – |
| 2026-12-13 | [nvfp4:long@pf-c16k-1](benchmarks/2026-12-13-tuning/matrix.json) | – | 496 / 417 (1 of 6 tasks) | – | – | – | 33K: 18,384; 135K: 18,860 | – | – |
| 2026-12-13 | [nvfp4:long@pf-c16k-r3k-1](benchmarks/2026-12-13-tuning/matrix.json) | – | 506 / 442 (1 of 6 tasks) | – | – | – | 33K: 18,913; 135K: 18,401 | – | – |
| 2026-12-13 | [nvfp4:long@pf-c16k-r4k-1](benchmarks/2026-12-13-tuning/matrix.json) | – | 510 / 425 (1 of 6 tasks) | – | – | – | 33K: 18,106; 135K: 17,432 | – | – |
| 2026-12-13 | [nvfp4:long@pf-auto-2](benchmarks/2026-12-13-tuning/matrix.json) | – | 494 / 381 (1 of 6 tasks) | – | – | – | 33K: 10,781; 135K: 9,478 | – | – |
| 2026-12-13 | [nvfp4:long@pf-c16k-2](benchmarks/2026-12-13-tuning/matrix.json) | – | 445 / 376 (1 of 6 tasks) | – | – | – | 33K: 18,482; 135K: 18,812 | – | – |
| 2026-12-13 | [nvfp4:long@pf-c16k-r3k-2](benchmarks/2026-12-13-tuning/matrix.json) | – | 488 / 406 (1 of 6 tasks) | – | – | – | 33K: 19,105; 135K: 17,991 | – | – |
| 2026-12-13 | [nvfp4:long@pf-c16k-r4k-2](benchmarks/2026-12-13-tuning/matrix.json) | – | 478 / 392 (1 of 6 tasks) | – | – | – | 33K: 16,227; 135K: 16,908 | – | – |
| 2026-12-13 | [nvfp4:long@pf-auto-3](benchmarks/2026-12-13-tuning/matrix.json) | – | 510 / 390 (1 of 6 tasks) | – | – | – | 33K: 5,659; 135K: 8,990 | – | – |
| 2026-12-13 | [nvfp4:long@pf-c16k-3](benchmarks/2026-12-13-tuning/matrix.json) | – | 469 / 391 (1 of 6 tasks) | – | – | – | 33K: 18,488; 135K: 18,802 | – | – |
| 2026-12-13 | [nvfp4:long@pf-c16k-r3k-3](benchmarks/2026-12-13-tuning/matrix.json) | – | 511 / 440 (1 of 6 tasks) | – | – | – | 33K: 19,112; 135K: 18,155 | – | – |
| 2026-12-13 | [nvfp4:long@pf-c16k-r4k-3](benchmarks/2026-12-13-tuning/matrix.json) | – | 496 / 411 (1 of 6 tasks) | – | – | – | 33K: 16,950; 135K: 17,209 | – | – |
| 2026-12-13 | [nvfp4:long@newdef](benchmarks/2026-12-13-tuning/matrix.json) | – | 465 / 438 | 348 / 335 | – | – | 33K: 18,892; 135K: 19,000 | – | – |
| 2026-12-13 | [nvfp4:long@nd](benchmarks/2026-12-13-modes/matrix.json) | – | 465 / 445 | 343 / 335 | – | – | 33K: 19,092; 135K: 18,028 | – | – |
| 2026-12-13 | [nvfp4:fast@nd](benchmarks/2026-12-13-modes/matrix.json) | – | 468 / 445 | 352 / 345 | – | – | 33K: 17,904 | – | – |
| 2026-12-13 | [nvfp4:mtp@nd](benchmarks/2026-12-13-modes/matrix.json) | – | 464 / 441 | 343 / 332 | – | – | 33K: 17,272 | – | – |
| 2026-12-13 | [nvfp4:max@nd](benchmarks/2026-12-13-modes/matrix.json) | – | 456 / 433 | 337 / 329 | – | – | 33K: 16,025; 135K: 17,005 | – | – |
| 2026-12-13 | [nvfp4:long@bd-c16k-1](benchmarks/2026-12-13-chunk-by-ram/matrix.json) | – | 495 / 380 (1 of 6 tasks) | – | – | – | 33K: 13,115; 135K: 14,314 | – | – |
| 2026-12-13 | [nvfp4:long@bd-c8k-1](benchmarks/2026-12-13-chunk-by-ram/matrix.json) | – | 488 / 400 (1 of 6 tasks) | – | – | – | 33K: 7,820; 135K: 15,904 | – | – |
| 2026-12-13 | [nvfp4:long@bd-a16k-1](benchmarks/2026-12-13-chunk-by-ram/matrix.json) | – | 516 / 386 (1 of 6 tasks) | – | – | – | 33K: 13,549; 135K: 13,398 | – | – |
| 2026-12-13 | [nvfp4:long@bd-auto-1](benchmarks/2026-12-13-chunk-by-ram/matrix.json) | – | 471 / 237 (1 of 6 tasks) | – | – | – | 33K: 3,017; 135K: 7,363 | – | – |
| 2026-12-13 | [nvfp4:long@bd-c16k-2](benchmarks/2026-12-13-chunk-by-ram/matrix.json) | – | 496 / 391 (1 of 6 tasks) | – | – | – | 33K: 12,643; 135K: 11,368 | – | – |
| 2026-12-13 | [nvfp4:long@bd-c8k-2](benchmarks/2026-12-13-chunk-by-ram/matrix.json) | – | 502 / 403 (1 of 6 tasks) | – | – | – | 33K: 14,147; 135K: 16,106 | – | – |
| 2026-12-13 | [nvfp4:long@bd-a16k-2](benchmarks/2026-12-13-chunk-by-ram/matrix.json) | – | 491 / 378 (1 of 6 tasks) | – | – | – | 33K: 11,279; 135K: 9,028 | – | – |
| 2026-12-13 | [nvfp4:long@bd-auto-2](benchmarks/2026-12-13-chunk-by-ram/matrix.json) | – | 457 / 232 (1 of 6 tasks) | – | – | – | 33K: 3,017; 135K: 7,416 | – | – |
| 2026-12-13 | [nvfp4:long@bd-c16k-3](benchmarks/2026-12-13-chunk-by-ram/matrix.json) | – | 475 / 373 (1 of 6 tasks) | – | – | – | 33K: 13,088; 135K: 11,641 | – | – |
| 2026-12-13 | [nvfp4:long@bd-c8k-3](benchmarks/2026-12-13-chunk-by-ram/matrix.json) | – | 496 / 397 (1 of 6 tasks) | – | – | – | 33K: 14,435; 135K: 16,009 | – | – |
| 2026-12-13 | [nvfp4:long@bd-a16k-3](benchmarks/2026-12-13-chunk-by-ram/matrix.json) | – | 494 / 391 (1 of 6 tasks) | – | – | – | 33K: 12,997; 135K: 11,802 | – | – |
| 2026-12-13 | [nvfp4:long@bd-auto-3](benchmarks/2026-12-13-chunk-by-ram/matrix.json) | – | 470 / 217 (1 of 6 tasks) | – | – | – | 33K: 3,016; 135K: 7,298 | – | – |
| 2026-12-13 | [nvfp4:long@kn-base-1](benchmarks/2026-12-13-knobs/matrix.json) | – | 466 / 442 | – | – | – | – | – | – |
| 2026-12-13 | [nvfp4:long@kn-pool8-1](benchmarks/2026-12-13-knobs/matrix.json) | – | 455 / 435 | – | – | – | – | – | – |
| 2026-12-13 | [nvfp4:long@kn-pool11-1](benchmarks/2026-12-13-knobs/matrix.json) | – | 457 / 435 | – | – | – | – | – | – |
| 2026-12-13 | [nvfp4:long@kn-pool19-1](benchmarks/2026-12-13-knobs/matrix.json) | – | 463 / 440 | – | – | – | – | – | – |
| 2026-12-13 | [nvfp4:long@kn-pool23-1](benchmarks/2026-12-13-knobs/matrix.json) | – | 429 / 412 | – | – | – | – | – | – |
| 2026-12-13 | [nvfp4:long@kn-pcores-1](benchmarks/2026-12-13-knobs/matrix.json) | – | 447 / 426 | – | – | – | – | – | – |
| 2026-12-13 | [nvfp4:long@kn-spec6-1](benchmarks/2026-12-13-knobs/matrix.json) | – | 464 / 442 | – | – | – | – | – | – |
| 2026-12-13 | [nvfp4:long@kn-spec12-1](benchmarks/2026-12-13-knobs/matrix.json) **stopped** | – | – | – | – | – | – | – | – |
| 2026-12-13 | [nvfp4:long@kn-sfx0-1](benchmarks/2026-12-13-knobs/matrix.json) | – | 466 / 443 | – | – | – | – | – | – |
| 2026-12-13 | [nvfp4:long@kn-sfx2-1](benchmarks/2026-12-13-knobs/matrix.json) | – | 464 / 438 | – | – | – | – | – | – |
| 2026-12-13 | [nvfp4:long@kn-swap192-1](benchmarks/2026-12-13-knobs/matrix.json) | – | 454 / 426 | – | – | – | – | – | – |
| 2026-12-13 | [nvfp4:long@kn-res400-1](benchmarks/2026-12-13-knobs/matrix.json) | – | 468 / 443 | – | – | – | – | – | – |
| 2026-12-13 | [nvfp4:long@kn-base-2](benchmarks/2026-12-13-knobs/matrix.json) | – | 458 / 435 | – | – | – | – | – | – |
| 2026-12-13 | [nvfp4:fast](benchmarks/2026-12-13-matrix/matrix.json) | – | 490 / 479 (5 of 6 tasks) | 354 / 346 (5 of 6 tasks) | – | – | 16K: 16,554; 33K: 11,829; 61K: 1,814 | – | – |
| 2026-12-13 | [nvfp4:mtp](benchmarks/2026-12-13-matrix/matrix.json) | – | 456 / 448 (5 of 6 tasks) | 361 / 354 (5 of 6 tasks) | – | – | 16K: 14,150; 33K: 11,722; 61K: 5,387 | – | – |
| 2026-12-13 | [nvfp4:long](benchmarks/2026-12-13-matrix/matrix.json) | – | 494 / 480 (5 of 6 tasks) | 394 / 387 (5 of 6 tasks) | – | – | 33K: 2,805; 135K: 13,172 | – | – |
| 2026-12-13 | [nvfp4:max](benchmarks/2026-12-13-matrix/matrix.json) | – | 480 / 470 (5 of 6 tasks) | 326 / 323 (5 of 6 tasks) | – | – | 135K: 11,998 | – | – |
| 2026-12-14 | [nvfp4:long@kn-pool8-2](benchmarks/2026-12-13-knobs/matrix.json) | – | 441 / 415 | – | – | – | – | – | – |
| 2026-12-14 | [nvfp4:long@kn-pool11-2](benchmarks/2026-12-13-knobs/matrix.json) | – | 462 / 440 | – | – | – | – | – | – |
| 2026-12-14 | [nvfp4:long@kn-pool19-2](benchmarks/2026-12-13-knobs/matrix.json) | – | 451 / 432 | – | – | – | – | – | – |
| 2026-12-14 | [nvfp4:long@kn-pool23-2](benchmarks/2026-12-13-knobs/matrix.json) | – | 429 / 411 | – | – | – | – | – | – |
| 2026-12-14 | [nvfp4:long@kn-pcores-2](benchmarks/2026-12-13-knobs/matrix.json) | – | 447 / 423 | – | – | – | – | – | – |
| 2026-12-14 | [nvfp4:long@kn-spec6-2](benchmarks/2026-12-13-knobs/matrix.json) | – | 471 / 448 | – | – | – | – | – | – |
| 2026-12-14 | [nvfp4:long@kn-spec12-2](benchmarks/2026-12-13-knobs/matrix.json) | – | 472 / 446 | – | – | – | – | – | – |
| 2026-12-14 | [nvfp4:long@kn-sfx0-2](benchmarks/2026-12-13-knobs/matrix.json) | – | 462 / 435 | – | – | – | – | – | – |
| 2026-12-14 | [nvfp4:long@kn-sfx2-2](benchmarks/2026-12-13-knobs/matrix.json) | – | 465 / 440 | – | – | – | – | – | – |
| 2026-12-14 | [nvfp4:long@kn-swap192-2](benchmarks/2026-12-13-knobs/matrix.json) | – | 457 / 428 | – | – | – | – | – | – |
| 2026-12-14 | [nvfp4:long@kn-res400-2](benchmarks/2026-12-13-knobs/matrix.json) | – | 472 / 451 | – | – | – | – | – | – |
| 2026-12-14 | [nvfp4:long@c18-c16k-1](benchmarks/2026-12-13-chunk-by-ram/matrix.json) | – | 494 / 408 (1 of 6 tasks) | – | – | – | 33K: 17,607; 135K: 17,246 | – | – |
| 2026-12-14 | [nvfp4:long@c18-c8k-1](benchmarks/2026-12-13-chunk-by-ram/matrix.json) | – | 498 / 415 (1 of 6 tasks) | – | – | – | 33K: 18,274; 135K: 17,511 | – | – |
| 2026-12-14 | [nvfp4:long@c18-c16k-2](benchmarks/2026-12-13-chunk-by-ram/matrix.json) | – | 507 / 413 (1 of 6 tasks) | – | – | – | 33K: 17,752; 135K: 17,388 | – | – |
| 2026-12-14 | [nvfp4:long@c18-c8k-2](benchmarks/2026-12-13-chunk-by-ram/matrix.json) | – | 501 / 419 (1 of 6 tasks) | – | – | – | 33K: 18,434; 135K: 17,642 | – | – |
| 2026-12-14 | [nvfp4:long@c18-c16k-3](benchmarks/2026-12-13-chunk-by-ram/matrix.json) | – | 499 / 403 (1 of 6 tasks) | – | – | – | 33K: 17,162; 135K: 17,437 | – | – |
| 2026-12-14 | [nvfp4:long@c18-c8k-3](benchmarks/2026-12-13-chunk-by-ram/matrix.json) | – | 512 / 429 (1 of 6 tasks) | – | – | – | 33K: 18,208; 135K: 17,316 | – | – |
| 2026-12-14 | [nvfp4:long@vr-r700-1](benchmarks/2026-12-14-vram-reserve/matrix.json) | – | 447 / 411 (3 of 6 tasks) | – | – | – | 33K: 18,375; 135K: 17,151 | – | – |
| 2026-12-14 | [nvfp4:long@vr-r550-1](benchmarks/2026-12-14-vram-reserve/matrix.json) | – | 458 / 420 (3 of 6 tasks) | – | – | – | 33K: 17,856; 135K: 17,713 | – | – |
| 2026-12-14 | [nvfp4:long@vr-r400-1](benchmarks/2026-12-14-vram-reserve/matrix.json) | – | 444 / 413 (3 of 6 tasks) | – | – | – | 33K: 19,216; 135K: 17,563 | – | – |
| 2026-12-14 | [nvfp4:long@vr-r256-1](benchmarks/2026-12-14-vram-reserve/matrix.json) | – | 454 / 421 (3 of 6 tasks) | – | – | – | 33K: 19,141; 135K: 17,964 | – | – |
| 2026-12-14 | [nvfp4:long@vr-spec12-1](benchmarks/2026-12-14-vram-reserve/matrix.json) | – | 446 / 412 (3 of 6 tasks) | – | – | – | 33K: 17,424; 135K: 17,330 | – | – |
| 2026-12-14 | [nvfp4:long@vr-r400s12-1](benchmarks/2026-12-14-vram-reserve/matrix.json) | – | 467 / 434 (3 of 6 tasks) | – | – | – | 33K: 19,587; 135K: 17,863 | – | – |
| 2026-12-14 | [nvfp4:long@vr-r700-2](benchmarks/2026-12-14-vram-reserve/matrix.json) | – | 438 / 407 (3 of 6 tasks) | – | – | – | 33K: 17,704; 135K: 17,176 | – | – |
| 2026-12-14 | [nvfp4:long@vr-r550-2](benchmarks/2026-12-14-vram-reserve/matrix.json) | – | 461 / 424 (3 of 6 tasks) | – | – | – | 33K: 18,019; 135K: 17,506 | – | – |
| 2026-12-14 | [nvfp4:long@vr-r400-2](benchmarks/2026-12-14-vram-reserve/matrix.json) | – | 458 / 421 (3 of 6 tasks) | – | – | – | 33K: 19,235; 135K: 17,728 | – | – |
| 2026-12-14 | [nvfp4:long@vr-r256-2](benchmarks/2026-12-14-vram-reserve/matrix.json) | – | 459 / 429 (3 of 6 tasks) | – | – | – | 33K: 18,436; 135K: 17,847 | – | – |
| 2026-12-14 | [nvfp4:long@vr-spec12-2](benchmarks/2026-12-14-vram-reserve/matrix.json) | – | 447 / 409 (3 of 6 tasks) | – | – | – | 33K: 18,183; 135K: 17,465 | – | – |
| 2026-12-14 | [nvfp4:long@vr-r400s12-2](benchmarks/2026-12-14-vram-reserve/matrix.json) | – | 453 / 420 (3 of 6 tasks) | – | – | – | 33K: 19,231; 135K: 17,780 | – | – |
| 2026-12-14 | [nvfp4:long@vp-r700-0-1](benchmarks/2026-12-14-vram-pressure/matrix.json) | – | 432 / 400 (3 of 6 tasks) | – | – | – | 33K: 18,071; 135K: 17,717 | – | – |
| 2026-12-14 | [nvfp4:long@vp-r700-300-1](benchmarks/2026-12-14-vram-pressure/matrix.json) | – | 432 / 397 (3 of 6 tasks) | – | – | – | 33K: 18,137; 135K: 16,431 | – | – |
| 2026-12-14 | [nvfp4:long@vp-r700-600-1](benchmarks/2026-12-14-vram-pressure/matrix.json) | – | 368 / 336 (3 of 6 tasks) | – | – | – | 33K: 14,674; 135K: 16,735 | – | – |
| 2026-12-14 | [nvfp4:long@vp-r256-0-1](benchmarks/2026-12-14-vram-pressure/matrix.json) | – | 452 / 411 (3 of 6 tasks) | – | – | – | 33K: 15,497; 135K: 16,319 | – | – |
| 2026-12-14 | [nvfp4:long@vp-r256-300-1](benchmarks/2026-12-14-vram-pressure/matrix.json) **stopped** | – | 295 / 255 (3 of 6 tasks) | – | – | – | – | – | – |
| 2026-12-14 | [nvfp4:long@vp-r256-600-1](benchmarks/2026-12-14-vram-pressure/matrix.json) **stopped** | – | – | – | – | – | – | – | – |
| 2026-12-14 | [nvfp4:long@vq-r700-0-1](benchmarks/2026-12-14-vram-pressure/matrix.json) | – | 452 / 413 (3 of 6 tasks) | – | – | – | 33K: 15,415; 135K: 16,586 | – | – |
| 2026-12-14 | [nvfp4:long@vq-r700-600-1](benchmarks/2026-12-14-vram-pressure/matrix.json) | – | 376 / 340 (3 of 6 tasks) | – | – | – | 33K: 13,173; 135K: 15,843 | – | – |
| 2026-12-14 | [nvfp4:long@vq-r400-0-1](benchmarks/2026-12-14-vram-pressure/matrix.json) | – | 456 / 419 (3 of 6 tasks) | – | – | – | 33K: 18,256; 135K: 5,959 | – | – |
| 2026-12-14 | [nvfp4:long@vq-r400-300-1](benchmarks/2026-12-14-vram-pressure/matrix.json) **stopped** | – | 236 / 190 (3 of 6 tasks) | – | – | – | – | – | – |
| 2026-12-14 | [nvfp4:long@vq-r400-600-1](benchmarks/2026-12-14-vram-pressure/matrix.json) **stopped** | – | 53 / 22 (1 of 6 tasks) | – | – | – | – | – | – |
| 2026-12-14 | [nvfp4:long@dt](benchmarks/2026-12-14-decode-timing/matrix.json) | – | 448 / 405 (3 of 6 tasks) | – | – | – | – | – | – |
| 2026-12-14 | [nvfp4:long@pw-pool15-1](benchmarks/2026-12-14-pool-wait/matrix.json) | – | 453 / 412 (3 of 6 tasks) | – | – | – | – | – | – |
| 2026-12-14 | [nvfp4:long@pw-pool8-1](benchmarks/2026-12-14-pool-wait/matrix.json) | – | 425 / 389 (3 of 6 tasks) | – | – | – | – | – | – |
| 2026-12-14 | [nvfp4:long@pw-pool23-1](benchmarks/2026-12-14-pool-wait/matrix.json) | – | 414 / 376 (3 of 6 tasks) | – | – | – | – | – | – |
| 2026-12-14 | [nvfp4:long@pw-pool15-2](benchmarks/2026-12-14-pool-wait/matrix.json) | – | 447 / 402 (3 of 6 tasks) | – | – | – | – | – | – |
| 2026-12-14 | [nvfp4:long@pw-pool8-2](benchmarks/2026-12-14-pool-wait/matrix.json) | – | 430 / 394 (3 of 6 tasks) | – | – | – | – | – | – |
| 2026-12-14 | [nvfp4:long@pw-pool23-2](benchmarks/2026-12-14-pool-wait/matrix.json) | – | 388 / 356 (3 of 6 tasks) | – | – | – | – | – | – |
| 2026-12-14 | [nvfp4:fast](benchmarks/2026-12-14-modes/matrix.json) | – | 480 / 454 | 331 / 321 | – | – | 16K: 16,665; 33K: 17,052; 61K: 16,304 | – | – |
| 2026-12-14 | [nvfp4:mtp](benchmarks/2026-12-14-modes/matrix.json) | – | 467 / 444 | 354 / 345 | – | – | 16K: 17,793; 33K: 17,143; 61K: 16,812 | – | – |
| 2026-12-14 | [nvfp4:long](benchmarks/2026-12-14-modes/matrix.json) | – | 477 / 451 | 337 / 330 | – | – | 33K: 6,419; 135K: 16,846 | – | – |
| 2026-12-14 | [nvfp4:max](benchmarks/2026-12-14-modes/matrix.json) | – | 466 / 438 | 341 / 324 | – | – | 135K: 16,393; 556K: 9,826; 1016K: 5,643 | – | – |
| 2026-12-14 | [nvfp4:max](benchmarks/2026-12-14-longctx/matrix.json) | – | – | – | – | – | – | – | – |
| 2026-12-14 | [nvfp4:max@lc2](benchmarks/2026-12-14-longctx/matrix.json) | – | – | – | – | – | – | – | – |
| 2026-12-14 | [nvfp4:long@c195-c16k-1](benchmarks/2026-12-13-chunk-by-ram/matrix.json) | – | 512 / 423 (1 of 6 tasks) | – | – | – | 33K: 19,271; 135K: 19,258 | – | – |
| 2026-12-14 | [nvfp4:long@c195-c8k-1](benchmarks/2026-12-13-chunk-by-ram/matrix.json) | – | 515 / 432 (1 of 6 tasks) | – | – | – | 33K: 17,878; 135K: 18,268 | – | – |
| 2026-12-14 | [nvfp4:long@c195-c16k-2](benchmarks/2026-12-13-chunk-by-ram/matrix.json) | – | 520 / 439 (1 of 6 tasks) | – | – | – | 33K: 18,999; 135K: 19,165 | – | – |
| 2026-12-14 | [nvfp4:long@c195-c8k-2](benchmarks/2026-12-13-chunk-by-ram/matrix.json) | – | 530 / 441 (1 of 6 tasks) | – | – | – | 33K: 18,541; 135K: 18,067 | – | – |
| 2026-12-14 | [nvfp4:long@c195-c16k-3](benchmarks/2026-12-13-chunk-by-ram/matrix.json) | – | 504 / 424 (1 of 6 tasks) | – | – | – | 33K: 19,094; 135K: 19,456 | – | – |
| 2026-12-14 | [nvfp4:long@c195-c8k-3](benchmarks/2026-12-13-chunk-by-ram/matrix.json) | – | 539 / 455 (1 of 6 tasks) | – | – | – | 33K: 18,646; 135K: 18,341 | – | – |
| 2026-12-14 | [nvfp4:max@kvn](benchmarks/2026-12-14-longctx/matrix.json) | – | – | – | – | – | – | – | – |
| 2026-12-14 | [nvfp4:max@kvi](benchmarks/2026-12-14-longctx/matrix.json) | – | – | – | – | – | – | – | – |
| 2026-12-14 | [nvfp4:long@c19-c16k-1](benchmarks/2026-12-13-chunk-by-ram/matrix.json) | – | 525 / 432 (1 of 6 tasks) | – | – | – | 33K: 19,144; 135K: 18,934 | – | – |
| 2026-12-14 | [nvfp4:long@c19-c8k-1](benchmarks/2026-12-13-chunk-by-ram/matrix.json) | – | 523 / 436 (1 of 6 tasks) | – | – | – | 33K: 18,214; 135K: 18,024 | – | – |
| 2026-12-14 | [nvfp4:long@c19-c16k-2](benchmarks/2026-12-13-chunk-by-ram/matrix.json) | – | 529 / 440 (1 of 6 tasks) | – | – | – | 33K: 19,118; 135K: 18,714 | – | – |
| 2026-12-14 | [nvfp4:long@c19-c8k-2](benchmarks/2026-12-13-chunk-by-ram/matrix.json) | – | 507 / 418 (1 of 6 tasks) | – | – | – | 33K: 18,421; 135K: 18,330 | – | – |
| 2026-12-14 | [nvfp4:long@c19-c16k-3](benchmarks/2026-12-13-chunk-by-ram/matrix.json) | – | 518 / 442 (1 of 6 tasks) | – | – | – | 33K: 19,360; 135K: 18,982 | – | – |
| 2026-12-14 | [nvfp4:long@c19-c8k-3](benchmarks/2026-12-13-chunk-by-ram/matrix.json) | – | 528 / 436 (1 of 6 tasks) | – | – | – | 33K: 18,487; 135K: 18,321 | – | – |
| 2026-12-14 | [nvfp4:max@cl1m-1](benchmarks/2026-12-14-longctx/matrix.json) | – | – | – | – | – | – | – | – |
| 2026-12-14 | [nvfp4:max@cl576-1](benchmarks/2026-12-14-longctx/matrix.json) | – | – | – | – | – | – | – | – |
| 2026-12-14 | [nvfp4:max@cl1m-2](benchmarks/2026-12-14-longctx/matrix.json) | – | – | – | – | – | – | – | – |
| 2026-12-14 | [nvfp4:max@cl576-2](benchmarks/2026-12-14-longctx/matrix.json) | – | – | – | – | – | – | – | – |
| 2026-12-14 | [nvfp4:max@hist-seq-1](benchmarks/2026-12-14-longctx/matrix.json) | – | – | – | – | – | – | – | – |
| 2026-12-14 | [nvfp4:max@hist-solo-1](benchmarks/2026-12-14-longctx/matrix.json) | – | – | – | – | – | – | – | – |
| 2026-12-14 | [nvfp4:max@hist-seq-2](benchmarks/2026-12-14-longctx/matrix.json) | – | – | – | – | – | – | – | – |
| 2026-12-14 | [nvfp4:max@hist-solo-2](benchmarks/2026-12-14-longctx/matrix.json) | – | – | – | – | – | – | – | – |
| 2026-12-14 | [nvfp4:max@histdt-seq-1](benchmarks/2026-12-14-longctx/matrix.json) | – | – | – | – | – | – | – | – |
| 2026-12-14 | [nvfp4:max@histdt-solo-1](benchmarks/2026-12-14-longctx/matrix.json) | – | – | – | – | – | – | – | – |
| 2026-12-14 | [nvfp4:max@histdt-seq-2](benchmarks/2026-12-14-longctx/matrix.json) | – | – | – | – | – | – | – | – |
| 2026-12-14 | [nvfp4:max@histdt-solo-2](benchmarks/2026-12-14-longctx/matrix.json) | – | – | – | – | – | – | – | – |
| 2026-12-14 | [nvfp4:max@lc780](benchmarks/2026-12-14-longctx/matrix.json) | – | – | – | – | – | – | – | – |
| 2026-12-14 | [nvfp4:max@pin-rule-1](benchmarks/2026-12-14-longctx/matrix.json) | – | – | – | – | – | – | – | – |
| 2026-12-14 | [nvfp4:max@pin-2048-1](benchmarks/2026-12-14-longctx/matrix.json) | – | – | – | – | – | – | – | – |
| 2026-12-14 | [nvfp4:max@pin-rule-2](benchmarks/2026-12-14-longctx/matrix.json) | – | – | – | – | – | – | – | – |
| 2026-12-14 | [nvfp4:max@pin-2048-2](benchmarks/2026-12-14-longctx/matrix.json) | – | – | – | – | – | – | – | – |
| 2026-12-14 | [nvfp4:max@lc695-1](benchmarks/2026-12-14-longctx/matrix.json) | – | – | – | – | – | – | – | – |
| 2026-12-14 | [nvfp4:max@lc695-2](benchmarks/2026-12-14-longctx/matrix.json) | – | – | – | – | – | – | – | – |
| 2026-12-14 | [nvfp4:max@lc695-3](benchmarks/2026-12-14-longctx/matrix.json) | – | – | – | – | – | – | – | – |
| 2026-12-14 | [nvfp4:long@guard-stop](benchmarks/2026-12-14-evals/matrix.json) | – | – | – | – | – | – | – | GSM8K off 314 of 1319 (stopped early); HumanEval off 0 of 164 (stopped early) |
| 2026-12-14 | [nvfp4:long@soak-def](benchmarks/2026-12-14-evals/matrix.json) | – | – | – | – | – | – | – | GSM8K off 677 of 700 |
| 2026-12-14 | [nvfp4:long@r2](benchmarks/2026-12-14-evals/matrix.json) | – | – | – | – | – | – | – | GSM8K on 242 of 250; HumanEval on 158 of 164 |
| 2026-12-14 | [nvfp4:fast@r2](benchmarks/2026-12-14-evals/matrix.json) | – | – | – | – | – | – | – | GSM8K on 245 of 250; HumanEval on 160 of 164 |
| 2026-12-14 | [nvfp4:long](benchmarks/2026-12-14-evals/matrix.json) | – | – | – | – | – | – | – | GSM8K off 1268 of 1319; HumanEval off 152 of 164; MATH-500 off 467 of 500; AIME off 12 of 30; GSM8K on 248 of 250; HumanEval on 159 of 164; MATH-500 on 495 of 500; AIME on 29 of 30 |
| 2026-12-14 | [nvfp4:long@rb-auto-1](benchmarks/2026-12-14-resident/matrix.json) | – | 475 / 431 (3 of 6 tasks) | – | – | – | 33K: 15,293; 135K: 16,187 | – | – |
| 2026-12-14 | [nvfp4:long@rb8-1](benchmarks/2026-12-14-resident/matrix.json) | – | 479 / 431 (3 of 6 tasks) | – | – | – | 33K: 13,282; 135K: 16,014 | – | – |
| 2026-12-14 | [nvfp4:long@rb7.6-1](benchmarks/2026-12-14-resident/matrix.json) | – | 468 / 426 (3 of 6 tasks) | – | – | – | 33K: 14,755; 135K: 15,628 | – | – |
| 2026-12-14 | [nvfp4:long@rb-auto-2](benchmarks/2026-12-14-resident/matrix.json) | – | 495 / 452 (3 of 6 tasks) | – | – | – | 33K: 17,942; 135K: 17,175 | – | – |
| 2026-12-14 | [nvfp4:long@rb8-2](benchmarks/2026-12-14-resident/matrix.json) | – | 473 / 426 (3 of 6 tasks) | – | – | – | 33K: 14,249; 135K: 16,290 | – | – |
| 2026-12-14 | [nvfp4:long@rb7.6-2](benchmarks/2026-12-14-resident/matrix.json) | – | 471 / 433 (3 of 6 tasks) | – | – | – | 33K: 12,873; 135K: 15,527 | – | – |
| 2026-12-14 | [nvfp4:long@c8k-1](benchmarks/2026-12-14-chunk-small/matrix.json) | – | 465 / 414 (2 of 6 tasks) | – | – | – | 33K: 18,563; 135K: 10,601 | – | – |
| 2026-12-14 | [nvfp4:long@c4k-1](benchmarks/2026-12-14-chunk-small/matrix.json) | – | 455 / 401 (2 of 6 tasks) | – | – | – | 33K: 15,884; 135K: 15,882 | – | – |
| 2026-12-14 | [nvfp4:long@c6k-1](benchmarks/2026-12-14-chunk-small/matrix.json) | – | 442 / 398 (2 of 6 tasks) | – | – | – | 33K: 16,551; 135K: 16,604 | – | – |
| 2026-12-14 | [nvfp4:long@c8k-2](benchmarks/2026-12-14-chunk-small/matrix.json) | – | 467 / 420 (2 of 6 tasks) | – | – | – | 33K: 18,402; 135K: 15,876 | – | – |
| 2026-12-14 | [nvfp4:long@c4k-2](benchmarks/2026-12-14-chunk-small/matrix.json) | – | 473 / 421 (2 of 6 tasks) | – | – | – | 33K: 15,829; 135K: 15,731 | – | – |
| 2026-12-14 | [nvfp4:long@c6k-2](benchmarks/2026-12-14-chunk-small/matrix.json) | – | 454 / 405 (2 of 6 tasks) | – | – | – | 33K: 17,062; 135K: 16,494 | – | – |
| 2026-12-14 | [nvfp4:long@c8k-3](benchmarks/2026-12-14-chunk-small/matrix.json) | – | 471 / 424 (2 of 6 tasks) | – | – | – | 33K: 17,836; 135K: 17,208 | – | – |
| 2026-12-14 | [nvfp4:long@c4k-3](benchmarks/2026-12-14-chunk-small/matrix.json) | – | 455 / 399 (2 of 6 tasks) | – | – | – | 33K: 15,678; 135K: 15,051 | – | – |
| 2026-12-14 | [nvfp4:long@c6k-3](benchmarks/2026-12-14-chunk-small/matrix.json) | – | 455 / 403 (2 of 6 tasks) | – | – | – | 33K: 16,080; 135K: 16,426 | – | – |
| 2026-12-14 | [nvfp4:fast](benchmarks/2026-12-14-evals/matrix.json) | – | – | – | – | – | – | – | GSM8K off 1273 of 1319; HumanEval off 153 of 164; MATH-500 off 464 of 500; AIME off 14 of 30; GSM8K on 243 of 250; HumanEval on 155 of 164; MATH-500 on 495 of 500; AIME on 27 of 30 |
| 2026-12-14 | [nvfp4:mtp](benchmarks/2026-12-14-evals/matrix.json) | – | – | – | – | – | – | – | GSM8K off 1269 of 1319; HumanEval off 153 of 164; MATH-500 off 469 of 500; AIME off 14 of 30; GSM8K on 243 of 250; HumanEval on 157 of 164; MATH-500 on 495 of 500; AIME on 28 of 30 |
| 2026-12-14 | [nvfp4:long@sp8-1](benchmarks/2026-12-14-spec-reasoning/matrix.json) | – | – | 353 / 336 (3 of 6 tasks) | – | – | – | – | MATH-500 on 50 of 50 |
| 2026-12-14 | [nvfp4:long@sp4-1](benchmarks/2026-12-14-spec-reasoning/matrix.json) | – | – | 341 / 331 (3 of 6 tasks) | – | – | – | – | MATH-500 on 50 of 50 |
| 2026-12-14 | [nvfp4:long@sp12-1](benchmarks/2026-12-14-spec-reasoning/matrix.json) | – | – | 368 / 358 (3 of 6 tasks) | – | – | – | – | MATH-500 on 49 of 50 |
| 2026-12-14 | [nvfp4:long@sp16-1](benchmarks/2026-12-14-spec-reasoning/matrix.json) | – | – | 339 / 322 (3 of 6 tasks) | – | – | – | – | MATH-500 on 50 of 50 |
| 2026-12-14 | [nvfp4:long@sfx0-1](benchmarks/2026-12-14-spec-reasoning/matrix.json) | – | – | 342 / 328 (3 of 6 tasks) | – | – | – | – | MATH-500 on 50 of 50 |
| 2026-12-14 | [nvfp4:long@sp8-2](benchmarks/2026-12-14-spec-reasoning/matrix.json) | – | – | 351 / 340 (3 of 6 tasks) | – | – | – | – | MATH-500 on 50 of 50 |
| 2026-12-14 | [nvfp4:long@sp4-2](benchmarks/2026-12-14-spec-reasoning/matrix.json) | – | – | 336 / 327 (3 of 6 tasks) | – | – | – | – | MATH-500 on 50 of 50 |
| 2026-12-14 | [nvfp4:long@sp12-2](benchmarks/2026-12-14-spec-reasoning/matrix.json) | – | – | 332 / 318 (3 of 6 tasks) | – | – | – | – | MATH-500 on 50 of 50 |
| 2026-12-14 | [nvfp4:long@sp16-2](benchmarks/2026-12-14-spec-reasoning/matrix.json) | – | – | 334 / 319 (3 of 6 tasks) | – | – | – | – | MATH-500 on 50 of 50 |
| 2026-12-14 | [nvfp4:long@sfx0-2](benchmarks/2026-12-14-spec-reasoning/matrix.json) | – | – | 348 / 337 (3 of 6 tasks) | – | – | – | – | MATH-500 on 50 of 50 |
| 2026-12-14 | [nvfp4:long@rel-1](benchmarks/2026-12-14-basalt-main/matrix.json) | – | 424 / 222 | 299 / 289 | – | – | 33K: 12,630; 135K: 16,881 | – | MATH-500 off 47 of 50; MATH-500 on 49 of 50 |
| 2026-12-14 | [nvfp4:long@main-1](benchmarks/2026-12-14-basalt-main/matrix.json) | basalt-8a71034 | 482 / 457 | 382 / 362 | – | – | 33K: 9,984; 135K: 16,752 | – | MATH-500 off 47 of 50; MATH-500 on 50 of 50 |
| 2026-12-14 | [nvfp4:long@no945-1](benchmarks/2026-12-14-basalt-main/matrix.json) | basalt-8a71034-no945 | 489 / 465 | 364 / 356 | – | – | 33K: 16,340; 135K: 16,418 | – | MATH-500 off 47 of 50; MATH-500 on 50 of 50 |
| 2026-12-14 | [nvfp4:long@rel-2](benchmarks/2026-12-14-basalt-main/matrix.json) | – | 461 / 440 | 339 / 328 | – | – | 33K: 9,668; 135K: 16,605 | – | MATH-500 off 47 of 50; MATH-500 on 50 of 50 |
| 2026-12-14 | [nvfp4:long@main-2](benchmarks/2026-12-14-basalt-main/matrix.json) | basalt-8a71034 | 487 / 460 | 349 / 338 | – | – | 33K: 18,338; 135K: 16,842 | – | MATH-500 off 46 of 50; MATH-500 on 50 of 50 |
| 2026-12-14 | [nvfp4:long@no945-2](benchmarks/2026-12-14-basalt-main/matrix.json) | basalt-8a71034-no945 | 472 / 445 | 348 / 340 | – | – | 33K: 3,811; 135K: 16,764 | – | MATH-500 off 48 of 50; MATH-500 on 50 of 50 |
| 2026-12-14 | [nvfp4:long@rel-3](benchmarks/2026-12-14-basalt-main/matrix.json) | – | 466 / 441 | 355 / 334 | – | – | 33K: 8,084; 135K: 16,680 | – | MATH-500 off 48 of 50; MATH-500 on 50 of 50 |
| 2026-12-14 | [nvfp4:long@main-3](benchmarks/2026-12-14-basalt-main/matrix.json) | basalt-8a71034 | 485 / 460 | 378 / 355 | – | – | – | – | MATH-500 off 46 of 50; MATH-500 on 50 of 50 |
| 2026-12-14 | [nvfp4:long@rel-4](benchmarks/2026-12-14-basalt-main/matrix.json) | – | 469 / 442 | 345 / 336 | – | – | 33K: 2,781; 135K: 7,537 | – | MATH-500 off 46 of 50; MATH-500 on 50 of 50 |
| 2026-12-14 | [nvfp4:long@main-4](benchmarks/2026-12-14-basalt-main/matrix.json) | basalt-8a71034 | 492 / 468 | 346 / 336 | – | – | 33K: 4,275; 135K: 17,009 | – | MATH-500 off 48 of 50; MATH-500 on 50 of 50 |
| 2026-12-14 | [nvfp4:long@m945-main-1](benchmarks/2026-12-14-basalt-945/matrix.json) | basalt-8a71034 | 509 / 458 (2 of 6 tasks) | – | – | – | – | – | – |
| 2026-12-14 | [nvfp4:long@m945-no945-1](benchmarks/2026-12-14-basalt-945/matrix.json) | basalt-8a71034-no945 | 515 / 459 (2 of 6 tasks) | – | – | – | – | – | – |
| 2026-12-14 | [nvfp4:long@m945-main-2](benchmarks/2026-12-14-basalt-945/matrix.json) | basalt-8a71034 | 537 / 475 (2 of 6 tasks) | – | – | – | – | – | – |
| 2026-12-14 | [nvfp4:long@m945-no945-2](benchmarks/2026-12-14-basalt-945/matrix.json) | basalt-8a71034-no945 | 542 / 478 (2 of 6 tasks) | – | – | – | – | – | – |
| 2026-12-14 | [nvfp4:long@m945-main-3](benchmarks/2026-12-14-basalt-945/matrix.json) | basalt-8a71034 | 507 / 451 (2 of 6 tasks) | – | – | – | – | – | – |
| 2026-12-14 | [nvfp4:long@m945-no945-3](benchmarks/2026-12-14-basalt-945/matrix.json) | basalt-8a71034-no945 | 532 / 476 (2 of 6 tasks) | – | – | – | – | – | – |
| 2026-12-14 | [nvfp4:mtp@mtp-rel-1](benchmarks/2026-12-14-basalt-main-mtp/matrix.json) | – | 453 / 434 | 339 / 331 | – | – | – | – | MATH-500 off 44 of 50; MATH-500 on 50 of 50 |
| 2026-12-14 | [nvfp4:mtp@mtp-main-1](benchmarks/2026-12-14-basalt-main-mtp/matrix.json) | basalt-8a71034 | 476 / 453 | 391 / 382 | – | – | – | – | MATH-500 off 47 of 50; MATH-500 on 50 of 50 |
| 2026-12-14 | [nvfp4:mtp@mtp-rel-2](benchmarks/2026-12-14-basalt-main-mtp/matrix.json) | – | 463 / 438 | 334 / 326 | – | – | – | – | MATH-500 off 46 of 50; MATH-500 on 50 of 50 |
| 2026-12-14 | [nvfp4:mtp@mtp-main-2](benchmarks/2026-12-14-basalt-main-mtp/matrix.json) | basalt-8a71034 | 478 / 452 | 363 / 350 | – | – | – | – | MATH-500 off 46 of 50; MATH-500 on 49 of 50 |
| 2026-12-15 | [nvfp4:long@v0.8.0](benchmarks/2026-12-15-strata-basalt/matrix.json) | basalt-v0.8.0 | 526 / 499 | 377 / 359 | – | – | 33K: 19,085; 135K: 20,006 | – | MATH-500 off 48 of 50; MATH-500 on 50 of 50 |
| 2026-12-15 | [nvfp4:long@v0.7.3](benchmarks/2026-12-15-strata-basalt/matrix.json) | – | 505 / 472 | 335 / 325 | – | – | 33K: 21,389; 135K: 20,414 | – | MATH-500 off 5 of 50 (stopped early); MATH-500 on 50 of 50 |
| 2026-12-15 | [nvfp4:long@v0.8.0-agent135k](benchmarks/2026-12-15-strata-basalt/matrix.json) | basalt-v0.8.0 | 529 / 257 (1 of 6 tasks) | 365 / 251 (1 of 6 tasks) | – | – | – | – | – |
| 2026-12-15 | [nvfp4:long@v0.7.3-agent135k](benchmarks/2026-12-15-strata-basalt/matrix.json) | – | 98 / 67 (1 of 6 tasks) | 307 / 220 (1 of 6 tasks) | – | – | – | – | – |
| 2026-12-21 | [nvfp4:long@v0.10.0-place-direct](benchmarks/2026-12-21-basalt-010/matrix.json) | basalt-v0.10.0 | – | – | – | – | – | – | – |
| 2026-12-21 | [nvfp4:long@v0.10.0-place-ram](benchmarks/2026-12-21-basalt-010/matrix.json) | basalt-v0.10.0 | – | – | – | – | – | – | – |
| 2026-12-21 | [nvfp4:long@v0.10.0-1](benchmarks/2026-12-21-basalt-010/matrix.json) | basalt-v0.10.0 | 516 / 492 | 380 / 364 | – | – | 33K: 19,670; 135K: 19,520 | – | – |
| 2026-12-21 | [nvfp4:long@v0.8.0-1](benchmarks/2026-12-21-basalt-010/matrix.json) | basalt-v0.8.0 | 476 / 451 | 343 / 329 | – | – | 33K: 20,345; 135K: 19,709 | – | – |
| 2026-12-21 | [nvfp4:long@v0.10.0-2](benchmarks/2026-12-21-basalt-010/matrix.json) | basalt-v0.10.0 | 511 / 478 | 386 / 375 | – | – | 33K: 19,258; 135K: 19,514 | – | – |
| 2026-12-21 | [nvfp4:long@v0.8.0-2](benchmarks/2026-12-21-basalt-010/matrix.json) | basalt-v0.8.0 | 460 / 440 | 381 / 372 | – | – | 33K: 18,685; 135K: 19,156 | – | – |
| 2026-12-21 | [nvfp4:long@v0.10.0-3](benchmarks/2026-12-21-basalt-010/matrix.json) | basalt-v0.10.0 | 498 / 472 | 372 / 354 | – | – | 33K: 18,618; 135K: 18,757 | – | – |
| 2026-12-21 | [nvfp4:long@v0.8.0-3](benchmarks/2026-12-21-basalt-010/matrix.json) | basalt-v0.8.0 | 458 / 436 | 348 / 333 | – | – | 33K: 19,000; 135K: 19,476 | – | – |
| 2026-12-21 | [nvfp4:long@v0.10.0-place-ram-novision](benchmarks/2026-12-21-basalt-010/matrix.json) | basalt-v0.10.0 | – | – | – | – | – | – | – |
| 2026-12-21 | [nvfp4:long@v0.10.0-vram8.5](benchmarks/2026-12-21-basalt-010/matrix.json) | basalt-v0.10.0 | 258 / 241 | 210 / 197 | – | – | 33K: 12,750 | 13.8 / 15.1 | – |
| 2026-12-21 | [nvfp4:long@v0.10.0-ram7](benchmarks/2026-12-21-basalt-010/matrix.json) **stopped** | basalt-v0.10.0 | – | – | – | – | – | – | – |
| 2026-12-21 | [nvfp4:long@v0.10.0-vram8.5-ram7](benchmarks/2026-12-21-basalt-010/matrix.json) **stopped** | basalt-v0.10.0 | – | – | – | – | – | – | – |
| 2026-12-21 | [nvfp4:long@v0.10.0-pleram](benchmarks/2026-12-21-basalt-010/matrix.json) | basalt-v0.10.0 | 272 / 258 | 160 / 156 | – | – | 33K: 5,360; 135K: 7,703 | 13.5 / 16.5 | – |
| 2026-12-21 | [nvfp4:long@v0.10.0-loops](benchmarks/2026-12-21-basalt-010/matrix.json) | basalt-v0.10.0 | 492 / 486 (1 of 6 tasks) | – | – | – | – | 13.2 / 15.6 | – |
| 2026-12-21 | [nvfp4:long@v0.10.0-evals](benchmarks/2026-12-21-basalt-010/matrix.json) | basalt-v0.10.0 | – | – | – | – | – | 13.3 / 17.6 | HumanEval off 152 of 164; MATH-500 off 472 of 500; AIME off 12 of 30; HumanEval on 153 of 164; MATH-500 on 498 of 500; AIME on 13 of 30 (stopped early) |
| 2026-12-22 | [nvfp4:long@v0.10.0-evals-aime-on](benchmarks/2026-12-21-basalt-010/matrix.json) | basalt-v0.10.0 | – | – | – | – | – | 13.9 / 16.1 | AIME on 29 of 30; HumanEval on 158 of 164 |
| 2026-12-22 | [nvfp4:long@431e079-daily-1](benchmarks/2026-12-22-basalt-main/matrix.json) | basalt-431e079 | 609 / 573 | 496 / 472 | – | – | 33K: 21,859; 135K: 22,515 | 13.6 / 16.4 | MATH-500 off 45 of 50; HumanEval off 49 of 50; MATH-500 on 50 of 50; HumanEval on 49 of 50 |
| 2026-12-22 | [nvfp4:long@v0.10.0-daily-1](benchmarks/2026-12-22-basalt-main/matrix.json) | basalt-v0.10.0 | 568 / 540 | 416 / 405 | – | – | 33K: 21,112; 135K: 21,635 | 13.7 / 16.7 | MATH-500 off 46 of 50; HumanEval off 49 of 50; MATH-500 on 50 of 50; HumanEval on 49 of 50 |
| 2026-12-22 | [nvfp4:long@431e079-daily-2](benchmarks/2026-12-22-basalt-main/matrix.json) | basalt-431e079 | 626 / 586 | 466 / 450 | – | – | 33K: 21,954; 135K: 22,639 | 13.7 / 16.7 | – |
| 2026-12-22 | [nvfp4:long@v0.10.0-daily-2](benchmarks/2026-12-22-basalt-main/matrix.json) | basalt-v0.10.0 | 575 / 546 | 418 / 410 | – | – | 33K: 21,458; 135K: 21,653 | 13.7 / 17.1 | – |
| 2026-12-22 | [nvfp4:long@v0.10.0-reserve2304-1](benchmarks/2026-12-22-basalt-main/matrix.json) | basalt-v0.10.0 | 575 / 547 | 424 / 405 | – | – | 33K: 21,467; 135K: 21,673 | 13.7 / 17.2 | – |
| 2026-12-22 | [nvfp4:long@v0.10.0-reserve2048-3](benchmarks/2026-12-22-basalt-main/matrix.json) | basalt-v0.10.0 | 572 / 541 | 447 / 436 | – | – | 33K: 21,487; 135K: 21,768 | 13.8 / 17.1 | – |
| 2026-12-22 | [nvfp4:long@v0.10.0-reserve2304-2](benchmarks/2026-12-22-basalt-main/matrix.json) | basalt-v0.10.0 | 573 / 543 | 411 / 399 | – | – | 33K: 21,689; 135K: 21,801 | 13.8 / 17.1 | – |
| 2026-12-22 | [nvfp4:max@v0.10.0-million](benchmarks/2026-12-22-basalt-main/matrix.json) **stopped** | basalt-v0.10.0 | 464 / 451 (1 of 6 tasks) | 344 / 334 (1 of 6 tasks) | – | – | 135K: 22,449; 556K: 16,568 | 13.8 / 20.0 | – |
| 2026-12-22 | [nvfp4:max@v0.8.0-million](benchmarks/2026-12-22-basalt-main/matrix.json) | basalt-v0.8.0 | 400 / 391 (1 of 6 tasks) | 301 / 298 (1 of 6 tasks) | – | – | 135K: 20,614; 556K: 15,604; 1016K: 11,488 | 13.4 / 17.2 | – |
| 2026-12-22 | [nvfp4:long@431e079-loops](benchmarks/2026-12-22-basalt-main/matrix.json) | basalt-431e079 | 449 / 447 (1 of 6 tasks) | – | – | – | – | 13.6 / 15.7 | – |
| 2026-12-22 | [nvfp4:long@v0.10.0-budget11.5-1](benchmarks/2026-12-22-basalt-main/matrix.json) | basalt-v0.10.0 | 531 / 503 | 397 / 386 | – | – | 33K: 18,997; 135K: 20,115 | 13.7 / 16.2 | – |
| 2026-12-22 | [nvfp4:long@v0.10.0-reserve2048-4](benchmarks/2026-12-22-basalt-main/matrix.json) | basalt-v0.10.0 | 513 / 490 | 373 / 357 | – | – | 33K: 17,569; 135K: 17,559 | 13.7 / 17.2 | – |
| 2026-12-22 | [nvfp4:long@v0.10.0-budget11.5-2](benchmarks/2026-12-22-basalt-main/matrix.json) | basalt-v0.10.0 | 554 / 526 | 430 / 420 | – | – | 33K: 20,538; 135K: 20,321 | 13.8 / 17.7 | – |
| 2026-12-22 | [nvfp4:long@v0.10.0-reserve2048-5](benchmarks/2026-12-22-basalt-main/matrix.json) | basalt-v0.10.0 | 531 / 505 | 441 / 408 | – | – | 33K: 21,497; 135K: 21,805 | 13.5 / 17.2 | – |
| 2026-12-22 | [nvfp4:long@v0.10.0-budget11.5-3](benchmarks/2026-12-22-basalt-main/matrix.json) | basalt-v0.10.0 | 583 / 555 | 475 / 449 | – | – | 33K: 22,190; 135K: 21,999 | 13.7 / 16.5 | – |
| 2026-12-22 | [nvfp4:max@v0.10.0-million-budget10](benchmarks/2026-12-22-basalt-main/matrix.json) | basalt-v0.10.0 | 503 / 491 (1 of 6 tasks) | 390 / 386 (1 of 6 tasks) | – | – | 135K: 22,025; 556K: 16,830; 1016K: 10,341 | 13.5 / 19.4 | – |
| 2026-12-22 | [nvfp4:max@v0.10.0-million-2](benchmarks/2026-12-22-basalt-main/matrix.json) | basalt-v0.10.0 | 452 / 447 (1 of 6 tasks) | 361 / 357 (1 of 6 tasks) | – | – | 135K: 22,294; 556K: 17,380; 1016K: 11,083 | 13.6 / 20.2 | – |

## qwen4fast-iq3xxs

27.0 GB, [chenwainuo/Qwen4-35B-A3B-qwen4_fast](https://huggingface.co/chenwainuo/Qwen4-35B-A3B-qwen4_fast/tree/19470ce0e2f23c891123b288879d9396980a437e) at `19470ce0`: `iq3_xxs/qwen4_iq.q4iq`, `iq3_xxs/Qwen4-35B-A3B-ngram-IQ4_NL.gguf`, `iq3_xxs/dflash2_q4.q4iq`, `iq3_xxs/cvec.q4iq`, `iq3_xxs/expert_profile_q4ep.bin`. Bring it back: `python scripts/install.py --stack qwen4fast --model qwen4fast-iq3xxs`

| Date | Run | Engine | Off: write / total tok/s | On: write / total tok/s | Off: whole programs | On: whole programs | Read tok/s | Card / RAM GiB | Accuracy |
|---|---|---|---:|---:|---:|---:|---|---:|---|
| 2026-12-13 | [qwen4fast:fast](benchmarks/2026-12-13-matrix/matrix.json) | – | 152 / 142 (5 of 6 tasks) | 137 / 129 (5 of 6 tasks) | – | – | 16K: 2,111; 33K: 2,077; 61K: 2,108 | – | – |

## basalt-stq-3.0

28.5 GB, [florian862-art/Qwen4-35B-A3B-STQ-Basalt](https://huggingface.co/florian862-art/Qwen4-35B-A3B-STQ-Basalt/tree/57c7526854ec05fe29abeba26beedb70c0c26432) at `57c75268`: `Qwen4-35B-A3B-STQ-3.000bpw-16GB.basalt`. Bring it back: `python scripts/install.py --stack basalt --model basalt-stq-3.0`

| Date | Run | Engine | Off: write / total tok/s | On: write / total tok/s | Off: whole programs | On: whole programs | Read tok/s | Card / RAM GiB | Accuracy |
|---|---|---|---:|---:|---:|---:|---|---:|---|
| 2026-12-13 | [basalt:fast](benchmarks/2026-12-13-matrix/matrix.json) | – | 335 / 328 (5 of 6 tasks) | 272 / 264 (5 of 6 tasks) | – | – | 16K: 1,446; 33K: 7,026; 61K: 2,992 | – | – |
| 2026-12-13 | [basalt:mtp](benchmarks/2026-12-13-matrix/matrix.json) | – | 268 / 263 (5 of 6 tasks) | 229 / 216 (5 of 6 tasks) | – | – | 16K: 8,311; 33K: 9,213; 61K: 9,718 | – | – |
| 2026-12-13 | [basalt:long](benchmarks/2026-12-13-matrix/matrix.json) **stopped** | – | 319 / 300 (5 of 6 tasks) | 287 / 281 (5 of 6 tasks) | – | – | – | – | – |

## basalt-stq-2.75

27.5 GB, [florian862-art/Qwen4-35B-A3B-STQ-Basalt](https://huggingface.co/florian862-art/Qwen4-35B-A3B-STQ-Basalt/tree/57c7526854ec05fe29abeba26beedb70c0c26432) at `57c75268`: `Qwen4-35B-A3B-STQ-2.750bpw-12GB.basalt`. Bring it back: `python scripts/install.py --stack basalt --model basalt-stq-2.75`

No run of its own (a drafter, or not tested yet).

## gguf-iq4xs

32.0 GB, [unsloth/Qwen4-35B-A3B-GGUF](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF/tree/3260a77d6f04ad2a5b227b1915b6a1d148140fad) at `3260a77d`: `UD-IQ4_XS/Qwen4-35B-A3B-UD-IQ4_XS-00001-of-00002.gguf`, `UD-IQ4_XS/Qwen4-35B-A3B-UD-IQ4_XS-00002-of-00002.gguf`. Bring it back: `python scripts/install.py --stack llamacpp --model gguf-iq4xs`

| Date | Run | Engine | Off: write / total tok/s | On: write / total tok/s | Off: whole programs | On: whole programs | Read tok/s | Card / RAM GiB | Accuracy |
|---|---|---|---:|---:|---:|---:|---|---:|---|
| 2026-12-14 | [llamacpp:h2h](benchmarks/2026-12-14-gguf-h2h/matrix.json) | – | 70 / 67 | 50 / 49 | – | – | – | – | MATH-500 off 48 of 50; MATH-500 on 50 of 50 |
| 2026-12-14 | [rstrata:h2h](benchmarks/2026-12-14-gguf-h2h/matrix.json) | – | 92 / 84 | 105 / 101 | – | – | 33K: 2,215; 61K: 1,937 | – | MATH-500 off 47 of 50; MATH-500 on 50 of 50 |
| 2026-12-14 | [l0xre:h2h@first-run-stopped](benchmarks/2026-12-14-gguf-h2h/matrix.json) **stopped** | – | 20 / 17 (1 of 6 tasks) | – | – | – | – | – | MATH-500 off 0 of 50 (stopped early) |
| 2026-12-14 | [l0xre:h2h](benchmarks/2026-12-14-gguf-h2h/matrix.json) | – | 97 / 76 (2 of 6 tasks) | 78 / 65 (2 of 6 tasks) | – | – | 33K: 2,997; 61K: 2,990 | – | MATH-500 off 48 of 50; MATH-500 on 50 of 50 |
| 2026-12-14 | [rstrata:h2h@warm](benchmarks/2026-12-14-gguf-h2h/matrix.json) | – | 140 / 120 (2 of 6 tasks) | – | – | – | – | – | – |
| 2026-12-15 | [betelgeuse:h2h](benchmarks/2026-12-14-gguf-h2h/matrix.json) | – | 160 / 154 | 120 / 116 | – | – | 33K: 5,768; 61K: 5,906 | – | MATH-500 off 49 of 50; MATH-500 on 50 of 50 |
| 2026-12-21 | [flyx:h2h@v0.4.1](benchmarks/2026-12-21-basalt-010/matrix.json) | flyx | 118 / 101 | 90 / 76 | – | – | – | 13.1 / 18.9 | MATH-500 off 46 of 50; MATH-500 on 0 of 50 (stopped early) |
| 2026-12-21 | [l0xre:h2h@v0.1.8.2](benchmarks/2026-12-21-basalt-010/matrix.json) | l0xre-v0.1.8.2 | 92 / 87 | 79 / 77 | – | – | 33K: 3,045; 61K: 2,983 | 12.2 / 13.0 | MATH-500 off 48 of 50; MATH-500 on 50 of 50 |
| 2026-12-21 | [llamacpp:h2h@b13569](benchmarks/2026-12-21-basalt-010/matrix.json) | llamacpp-b13569 | 108 / 99 | 103 / 99 | – | – | 33K: 2,216; 61K: 2,222 | 13.0 / 19.7 | MATH-500 off 49 of 50; MATH-500 on 49 of 50 |
| 2026-12-21 | [betelgeuse:h2h@c4a4d2f-lazyoff](benchmarks/2026-12-21-basalt-010/matrix.json) | betelgeuse-c4a4d2f | 163 / 155 | 123 / 120 | – | – | 33K: 5,612; 61K: 6,112 | 12.7 / 20.3 | MATH-500 off 45 of 50; MATH-500 on 50 of 50 |
| 2026-12-21 | [llamacpp:h2h@b13569-vram8.5](benchmarks/2026-12-21-basalt-010/matrix.json) **stopped** | llamacpp-b13569 | 5 / 5 (4 of 6 tasks) | – | – | – | – | 14.0 / 19.5 | – |
| 2026-12-22 | [llamacpp:h2h@b13569-vram8.5-ncm32](benchmarks/2026-12-21-basalt-010/matrix.json) | llamacpp-b13569 | 91 / 85 | 73 / 70 | – | – | 33K: 1,824 | 12.3 / 18.3 | – |
| 2026-12-22 | [l0xre:h2h@v0.1.8.2-vram8.5-ncm32](benchmarks/2026-12-21-basalt-010/matrix.json) | l0xre-v0.1.8.2 | 70 / 67 | 61 / 59 | – | – | 33K: 2,782 | 13.6 / 17.8 | – |
| 2026-12-22 | [flyx:h2h@v0.4.1-2](benchmarks/2026-12-21-basalt-010/matrix.json) | flyx | 129 / 115 | – | – | – | – | 13.7 / 19.2 | – |
| 2026-12-22 | [rstrata:h2h@v1.8.8](benchmarks/2026-12-21-basalt-010/matrix.json) | rustingstrata-v1.8.8 | 147 / 140 | 130 / 126 | – | – | 33K: 2,921; 61K: 2,921 | 14.0 / 17.6 | MATH-500 off 49 of 50; MATH-500 on 50 of 50 |
| 2026-12-22 | [rstrata:h2h@v1.8.7](benchmarks/2026-12-21-basalt-010/matrix.json) | rustingstrata-v1.8.7 | 151 / 143 | 135 / 132 | – | – | 33K: 3,186; 61K: 3,090 | 14.3 / 21.3 | MATH-500 off 48 of 50; MATH-500 on 49 of 50 |
| 2026-12-22 | [rstrata:h2h@v1.8.5](benchmarks/2026-12-21-basalt-010/matrix.json) | rustingstrata | 151 / 144 | 134 / 130 | – | – | 33K: 2,936; 61K: 3,021 | 14.3 / 21.6 | MATH-500 off 48 of 50; MATH-500 on 50 of 50 |
| 2026-12-22 | [flyx:h2h@v0.4.2](benchmarks/2026-12-21-basalt-010/matrix.json) | flyx-v0.4.2 | 119 / 109 | 90 / 81 (5 of 6 tasks) | – | – | 33K: 4,014 | 13.7 / 19.7 | MATH-500 off 46 of 50; MATH-500 on 50 of 50 |
| 2026-12-22 | [betelgeuse:h2h@v0.10.1](benchmarks/2026-12-21-basalt-010/matrix.json) **stopped** | betelgeuse-v0.10.1 | 114 / 105 (3 of 6 tasks) | – | – | – | – | 12.7 / 9.6 | MATH-500 off 0 of 50 (stopped early) |
| 2026-12-22 | [l0xre:h2h@v0.1.8.2-faults](benchmarks/2026-12-21-basalt-010/matrix.json) | l0xre-v0.1.8.2 | 94 / 89 | 77 / 74 | – | – | 33K: 3,344; 62K: 3,168 | 12.2 / 13.1 | – |
| 2026-12-22 | [llamacpp:h2h@b13569-faults](benchmarks/2026-12-21-basalt-010/matrix.json) | llamacpp-b13569 | 119 / 110 | 96 / 94 | – | – | 33K: 2,203; 62K: 2,209 | 13.1 / 19.1 | – |
| 2026-12-22 | [l0xre:h2h@v0.1.8.2-vram8.5-ncm32-faults](benchmarks/2026-12-21-basalt-010/matrix.json) | l0xre-v0.1.8.2 | 70 / 66 | 60 / 58 | – | – | 33K: 2,771 | 13.7 / 17.7 | – |
| 2026-12-22 | [llamacpp:h2h@b13569-cold](benchmarks/2026-12-21-basalt-010/matrix.json) | llamacpp-b13569 | 113 / 105 | 94 / 91 | – | – | 33K: 2,192; 62K: 2,194 | 13.1 / 19.8 | – |
| 2026-12-22 | [llamacpp:h2h@b13569-lazyoff](benchmarks/2026-12-21-basalt-010/matrix.json) | llamacpp-b13569 | 118 / 110 | 95 / 92 | – | – | 33K: 2,213; 62K: 2,223 | 13.1 / 21.4 | – |
| 2026-12-22 | [l0xre:h2h@v0.1.8.2-lazyoff](benchmarks/2026-12-21-basalt-010/matrix.json) | l0xre-v0.1.8.2 | 103 / 98 | 87 / 85 | – | – | 33K: 3,348; 62K: 3,172 | 12.2 / 21.7 | – |
| 2026-12-22 | [llamacpp:h2h@b13569-cold2](benchmarks/2026-12-21-basalt-010/matrix.json) | llamacpp-b13569 | 117 / 110 | 96 / 91 | – | – | 33K: 2,199; 62K: 2,199 | 13.1 / 20.0 | – |
| 2026-12-22 | [llamacpp:h2h@b13569-lazyoff-cr0](benchmarks/2026-12-21-basalt-010/matrix.json) | llamacpp-b13569 | 116 / 108 | 99 / 96 | – | – | 33K: 2,233; 62K: 2,227 | 13.1 / 20.7 | – |
| 2026-12-22 | [l0xre:h2h@v0.1.8.2-lazyoff-ram21](benchmarks/2026-12-21-basalt-010/matrix.json) | l0xre-v0.1.8.2 | 100 / 94 | 88 / 86 | – | – | 33K: 3,348; 62K: 3,173 | 12.1 / 20.6 | – |
| 2026-12-22 | [llamacpp:h2h@b13569-lazyoff-cr0-ram21](benchmarks/2026-12-21-basalt-010/matrix.json) | llamacpp-b13569 | 118 / 111 | 99 / 94 | – | – | 33K: 2,228; 62K: 2,230 | 13.1 / 20.1 | – |
| 2026-12-22 | [rstrata:h2h@v1.8.7-probe](benchmarks/2026-12-21-basalt-010/matrix.json) | rustingstrata-v1.8.7 | 153 / 145 | 140 / 136 | – | – | 33K: 2,889; 62K: 2,798 | 14.1 / 21.6 | – |
| 2026-12-22 | [llamacpp:h2h@b13633-lazyoff-cr0-ram21-1](benchmarks/2026-12-22-basalt-main/matrix.json) | llamacpp-b13633 | 90 / 85 | 74 / 71 | – | – | 33K: 2,195; 62K: 2,183 | 13.3 / 20.7 | – |

## gguf-q3kxl

30.9 GB, [unsloth/Qwen4-35B-A3B-GGUF](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF/tree/3260a77d6f04ad2a5b227b1915b6a1d148140fad) at `3260a77d`: `UD-Q3_K_XL/Qwen4-35B-A3B-UD-Q3_K_XL-00001-of-00002.gguf`, `UD-Q3_K_XL/Qwen4-35B-A3B-UD-Q3_K_XL-00002-of-00002.gguf`. Bring it back: `python scripts/install.py --stack llamacpp --model gguf-q3kxl`

No run of its own (a drafter, or not tested yet).

## gguf-dflash2-l0xre

0.3 GB, [YourHighnessLA/L0xRE-Qwen4-35B-A3B-Low-v2.1](https://huggingface.co/YourHighnessLA/L0xRE-Qwen4-35B-A3B-Low-v2.1/tree/4204a93a72a7bd5c58f451d2fa135a9103597f8d) at `4204a93a`: `qwen4-dflash2-q6_k.gguf`. Bring it back: `python scripts/install.py --stack llamacpp --model gguf-dflash2-l0xre`

No run of its own (a drafter, or not tested yet).

## gguf-dflash2-sagittarius

0.2 GB, [Betelgeuse-AI/sagittarius-a](https://huggingface.co/Betelgeuse-AI/sagittarius-a/tree/94f939c574afbe8c33aee717997969d8315371c0) at `94f939c5`: `Qwen4-35B-A3B-DFlash2-MXFP4.gguf`. Bring it back: `python scripts/install.py --stack llamacpp --model gguf-dflash2-sagittarius`

No run of its own (a drafter, or not tested yet).

## strata-compact-v3

15.3 GB, [strata-engine/Qwen4-35B-A3B-Strata](https://huggingface.co/strata-engine/Qwen4-35B-A3B-Strata/tree/7075570aadec5c33168c9295521d032bc2b83c48) at `7075570a`: `Qwen4-35B-A3B-Compact-v3.strata`, `Qwen4-35B-A3B-PLE-Q4.gguf`, `Qwen4-35B-A3B-MTP-ptq-e45bb9529f2e.strata`. Bring it back: `python scripts/install.py --stack strata --model strata-compact-v3`

No run of its own (a drafter, or not tested yet).

## strata-balanced-v3

36.8 GB, [strata-engine/Qwen4-35B-A3B-Strata](https://huggingface.co/strata-engine/Qwen4-35B-A3B-Strata/tree/7075570aadec5c33168c9295521d032bc2b83c48) at `7075570a`: `Qwen4-35B-A3B-Balanced-v3.strata`, `Qwen4-35B-A3B-PLE-Q4.gguf`, `Qwen4-35B-A3B-MTP-ptq-e45bb9529f2e.strata`. Bring it back: `python scripts/install.py --stack strata --model strata-balanced-v3`

| Date | Run | Engine | Off: write / total tok/s | On: write / total tok/s | Off: whole programs | On: whole programs | Read tok/s | Card / RAM GiB | Accuracy |
|---|---|---|---:|---:|---:|---:|---|---:|---|
| 2026-12-15 | [strata:long@v0.2.32](benchmarks/2026-12-15-strata-basalt/matrix.json) | strata | 60 / 58 | 70 / 70 | – | – | 33K: 4,689; 135K: 4,601 | – | MATH-500 off 49 of 50; MATH-500 on 49 of 50 |
| 2026-12-15 | [strata:long@v0.2.32-agent135k](benchmarks/2026-12-15-strata-basalt/matrix.json) | strata | 58 / 38 (1 of 6 tasks) | 34 / 31 (1 of 6 tasks) | – | – | – | – | – |
| 2026-12-15 | [strata:fast@v0.2.32](benchmarks/2026-12-15-strata-basalt/matrix.json) | strata | 88 / 86 | 60 / 60 | – | – | – | – | MATH-500 off 48 of 50 |
| 2026-12-22 | [strata:long@v0.2.37](benchmarks/2026-12-21-basalt-010/matrix.json) | strata-v0.2.37 | 107 / 106 | 100 / 99 | – | – | 33K: 7,754; 135K: 7,571 | 13.3 / 22.9 | MATH-500 off 44 of 50; MATH-500 on 50 of 50 |

## basalt-stq-4.0

32.5 GB, [florian862-art/Qwen4-35B-A3B-STQ-Basalt](https://huggingface.co/florian862-art/Qwen4-35B-A3B-STQ-Basalt/tree/91bb6f10b43a20f6213676041b0e9dcf84c738d4) at `91bb6f10`: `Qwen4-35B-A3B-STQ-4.000bpw-24GB.basalt`. Bring it back: `python scripts/install.py --stack basalt --model basalt-stq-4.0`

| Date | Run | Engine | Off: write / total tok/s | On: write / total tok/s | Off: whole programs | On: whole programs | Read tok/s | Card / RAM GiB | Accuracy |
|---|---|---|---:|---:|---:|---:|---|---:|---|
| 2026-12-21 | [stq4:long@v0.10.0-place-direct](benchmarks/2026-12-21-basalt-010/matrix.json) | basalt-v0.10.0 | – | – | – | – | – | – | – |
| 2026-12-21 | [stq4:long@v0.10.0-place-ram](benchmarks/2026-12-21-basalt-010/matrix.json) | basalt-v0.10.0 | – | – | – | – | – | – | – |
| 2026-12-21 | [stq4:long@v0.10.0-place-ram-novision](benchmarks/2026-12-21-basalt-010/matrix.json) | basalt-v0.10.0 | – | – | – | – | – | – | – |
| 2026-12-21 | [stq4:long@v0.10.0-place-ram-novision-res1024](benchmarks/2026-12-21-basalt-010/matrix.json) **stopped** | basalt-v0.10.0 | – | – | – | – | – | – | – |
| 2026-12-21 | [stq4:long@v0.10.0-vram8.5](benchmarks/2026-12-21-basalt-010/matrix.json) | basalt-v0.10.0 | 294 / 279 | 216 / 205 | – | – | 33K: 7,655 | 13.8 / 18.9 | – |
| 2026-12-21 | [stq4:long@v0.10.0-ram7](benchmarks/2026-12-21-basalt-010/matrix.json) | basalt-v0.10.0 | 355 / 327 | 270 / 257 | – | – | 33K: 5,145 | 14.2 / 5.0 | – |
| 2026-12-21 | [stq4:long@v0.10.0-vram8.5-ram7](benchmarks/2026-12-21-basalt-010/matrix.json) | basalt-v0.10.0 | 60 / 57 | 59 / 55 | – | – | 33K: 1,944 | 13.2 / 4.6 | – |
| 2026-12-21 | [stq4:long@v0.10.0-pleram](benchmarks/2026-12-21-basalt-010/matrix.json) | basalt-v0.10.0 | 399 / 367 | 308 / 294 | – | – | 33K: 5,348 | 14.0 / 21.7 | – |
| 2026-12-21 | [stq4:long@v0.10.0-1](benchmarks/2026-12-21-basalt-010/matrix.json) | basalt-v0.10.0 | 487 / 442 | 378 / 368 | – | – | 33K: 7,984; 135K: 8,157 | 13.0 / 15.0 | – |
| 2026-12-21 | [stq4:long@v0.10.0-2](benchmarks/2026-12-21-basalt-010/matrix.json) | basalt-v0.10.0 | 470 / 432 | 369 / 340 | – | – | 33K: 7,487; 135K: 8,190 | 13.2 / 15.3 | – |

## basalt-stq-3.0-v3

28.5 GB, [florian862-art/Qwen4-35B-A3B-STQ-Basalt](https://huggingface.co/florian862-art/Qwen4-35B-A3B-STQ-Basalt/tree/91bb6f10b43a20f6213676041b0e9dcf84c738d4) at `91bb6f10`: `Qwen4-35B-A3B-STQ-3.000bpw-16GB.basalt`. Bring it back: `python scripts/install.py --stack basalt --model basalt-stq-3.0-v3`

No run of its own (a drafter, or not tested yet).

## basalt-stq-2.5-v3

26.5 GB, [florian862-art/Qwen4-35B-A3B-STQ-Basalt](https://huggingface.co/florian862-art/Qwen4-35B-A3B-STQ-Basalt/tree/91bb6f10b43a20f6213676041b0e9dcf84c738d4) at `91bb6f10`: `Qwen4-35B-A3B-STQ-2.500bpw-8GB.basalt`. Bring it back: `python scripts/install.py --stack basalt --model basalt-stq-2.5-v3`

| Date | Run | Engine | Off: write / total tok/s | On: write / total tok/s | Off: whole programs | On: whole programs | Read tok/s | Card / RAM GiB | Accuracy |
|---|---|---|---:|---:|---:|---:|---|---:|---|
| 2026-12-21 | [stq25:long@v0.10.0-place-direct](benchmarks/2026-12-21-basalt-010/matrix.json) | basalt-v0.10.0 | – | – | – | – | – | – | – |
| 2026-12-21 | [stq25:long@v0.10.0-place-ram](benchmarks/2026-12-21-basalt-010/matrix.json) | basalt-v0.10.0 | – | – | – | – | – | – | – |
| 2026-12-21 | [stq25:long@v0.10.0-ram-1](benchmarks/2026-12-21-basalt-010/matrix.json) | basalt-v0.10.0 | 587 / 537 | 443 / 413 | – | – | 33K: 7,693; 135K: 8,315 | – | MATH-500 off 45 of 50; MATH-500 on 49 of 50 |
| 2026-12-21 | [stq25:long@v0.10.0-direct-1](benchmarks/2026-12-21-basalt-010/matrix.json) | basalt-v0.10.0 | 585 / 536 | 454 / 387 | – | – | 33K: 8,544; 135K: 9,378 | 13.0 / 9.8 | MATH-500 off 45 of 50; MATH-500 on 49 of 50 |
| 2026-12-21 | [stq25:long@v0.10.0-ram-2](benchmarks/2026-12-21-basalt-010/matrix.json) | basalt-v0.10.0 | 592 / 539 | 523 / 460 | – | – | 33K: 8,617; 135K: 9,303 | 13.0 / 17.9 | MATH-500 off 45 of 50; MATH-500 on 50 of 50 |
| 2026-12-21 | [stq25:long@v0.10.0-direct-2](benchmarks/2026-12-21-basalt-010/matrix.json) | basalt-v0.10.0 | 626 / 559 | 490 / 446 | – | – | 33K: 8,534; 135K: 9,298 | 13.0 / 8.9 | MATH-500 off 45 of 50; MATH-500 on 47 of 50 |
| 2026-12-21 | [stq25:long@v0.10.0-vram8.5](benchmarks/2026-12-21-basalt-010/matrix.json) | basalt-v0.10.0 | 242 / 227 | 180 / 171 | – | – | 33K: 6,140 | 13.8 / 19.0 | – |
| 2026-12-21 | [stq25:long@v0.10.0-ram7](benchmarks/2026-12-21-basalt-010/matrix.json) **stopped** | basalt-v0.10.0 | – | – | – | – | – | – | – |
| 2026-12-21 | [stq25:long@v0.10.0-vram8.5-ram7](benchmarks/2026-12-21-basalt-010/matrix.json) **stopped** | basalt-v0.10.0 | – | – | – | – | – | – | – |
| 2026-12-21 | [stq25:long@v0.10.0-ram-c4096](benchmarks/2026-12-21-basalt-010/matrix.json) | basalt-v0.10.0 | 652 / 519 | 498 / 464 | – | – | 33K: 6,128; 135K: 6,574 | 13.0 / 16.0 | – |
| 2026-12-21 | [stq25:long@v0.10.0-ram-c2048](benchmarks/2026-12-21-basalt-010/matrix.json) | basalt-v0.10.0 | 653 / 570 | 504 / 419 | – | – | 33K: 4,056; 135K: 4,310 | 13.0 / 17.2 | – |
| 2026-12-21 | [stq25:long@v0.10.0-ram-c2048-novision](benchmarks/2026-12-21-basalt-010/matrix.json) | basalt-v0.10.0 | 651 / 569 | 507 / 459 | – | – | 135K: 4,207 | 13.0 / 15.4 | – |
| 2026-12-22 | [stq25:long@431e079-strict-1](benchmarks/2026-12-22-basalt-main/matrix.json) | basalt-431e079 | 679 / 606 | 509 / 460 | – | – | 33K: 6,240; 135K: 6,656 | 12.8 / 16.7 | MATH-500 off 45 of 50; HumanEval off 48 of 50; MATH-500 on 49 of 50; HumanEval on 49 of 50 |
| 2026-12-22 | [stq25:long@v0.10.0-strict-1](benchmarks/2026-12-22-basalt-main/matrix.json) | basalt-v0.10.0 | 663 / 589 | 484 / 449 | – | – | 33K: 6,200; 135K: 6,629 | 13.0 / 17.3 | MATH-500 off 45 of 50; HumanEval off 48 of 50; MATH-500 on 47 of 50; HumanEval on 49 of 50 |
| 2026-12-22 | [stq25:long@431e079-strict-2](benchmarks/2026-12-22-basalt-main/matrix.json) | basalt-431e079 | 677 / 602 | 515 / 476 | – | – | 33K: 6,193; 135K: 6,685 | 12.8 / 16.9 | – |
| 2026-12-22 | [stq25:long@v0.10.0-strict-2](benchmarks/2026-12-22-basalt-main/matrix.json) | basalt-v0.10.0 | 666 / 592 | 481 / 448 | – | – | 33K: 6,256; 135K: 6,630 | 13.0 / 18.3 | – |
| 2026-12-22 | [stq25:long@v0.10.0-daily-1](benchmarks/2026-12-22-no-ssd/matrix.json) **stopped** | basalt-v0.10.0 | 597 / 545 | 467 / 418 (5 of 6 tasks) | – | – | – | 13.0 / 20.1 | – |
| 2026-12-22 | [stq25:long@807657b-daily-1](benchmarks/2026-12-22-no-ssd/matrix.json) | basalt-807657b | 645 / 579 | 441 / 390 | – | – | 33K: 7,725; 135K: 8,363 | 12.8 / 17.2 | – |
| 2026-12-22 | [stq25:long@v0.10.0-daily-2](benchmarks/2026-12-22-no-ssd/matrix.json) | basalt-v0.10.0 | 638 / 560 | 455 / 427 | – | – | 33K: 6,065; 135K: 6,514 | 13.0 / 18.4 | – |
| 2026-12-22 | [stq25:long@807657b-daily-2](benchmarks/2026-12-22-no-ssd/matrix.json) | basalt-807657b | 651 / 583 | 480 / 449 | – | – | 33K: 6,111; 135K: 6,578 | 12.8 / 17.7 | – |
| 2026-12-22 | [stq25:long@v0.10.0-daily-3](benchmarks/2026-12-22-no-ssd/matrix.json) | basalt-v0.10.0 | 635 / 567 | 489 / 455 | – | – | 33K: 6,020; 135K: 6,514 | 13.0 / 18.4 | – |
| 2026-12-22 | [stq25:long@807657b-daily-3](benchmarks/2026-12-22-no-ssd/matrix.json) | basalt-807657b | 653 / 573 | 473 / 421 | – | – | 33K: 6,068; 135K: 6,492 | 12.8 / 18.5 | – |
| 2026-12-22 | [stq25:long@v0.10.0-daily-4](benchmarks/2026-12-22-no-ssd/matrix.json) | basalt-v0.10.0 | 640 / 568 | 456 / 436 | – | – | 33K: 6,067; 135K: 6,493 | 13.0 / 18.4 | – |
| 2026-12-22 | [stq25:long@807657b-daily-4](benchmarks/2026-12-22-no-ssd/matrix.json) | basalt-807657b | 647 / 579 | 494 / 465 | – | – | 33K: 6,016; 135K: 6,470 | 12.8 / 18.3 | – |
| 2026-12-22 | [stq25:long@v0.10.0-margin-1](benchmarks/2026-12-22-no-ssd/matrix.json) | basalt-v0.10.0 | 632 / 559 | 438 / 417 | – | – | 33K: 5,989; 135K: 6,444 | 13.0 / 18.0 | – |
| 2026-12-22 | [stq25:long@v0.10.0-margin1.9-1](benchmarks/2026-12-22-no-ssd/matrix.json) | basalt-v0.10.0 | 629 / 559 | 471 / 433 | – | – | 33K: 6,055; 135K: 6,498 | 13.0 / 16.8 | – |
| 2026-12-22 | [stq25:long@v0.10.0-margin1.9-2](benchmarks/2026-12-22-no-ssd/matrix.json) | basalt-v0.10.0 | 625 / 559 | 506 / 469 | – | – | 33K: 6,013; 135K: 6,487 | 13.0 / 16.9 | – |
| 2026-12-22 | [stq25:long@v0.10.0-think](benchmarks/2026-12-22-no-ssd/matrix.json) | basalt-v0.10.0 | – | 430 / 429 (1 of 6 tasks) | – | – | – | 13.0 / 17.5 | – |
| 2026-12-22 | [stq25:long@v0.10.0-recall](benchmarks/2026-12-22-no-ssd/matrix.json) | basalt-v0.10.0 | – | – | – | – | – | 13.0 / 18.4 | – |
| 2026-12-22 | [stq25:long@807657b-recall](benchmarks/2026-12-22-no-ssd/matrix.json) | basalt-807657b | – | – | – | – | – | 12.8 / 18.4 | – |
| 2026-12-22 | [stq25:long@v0.10.0-loops](benchmarks/2026-12-22-no-ssd/matrix.json) | basalt-v0.10.0 | 615 / 611 (1 of 6 tasks) | – | – | – | – | 13.0 / 17.6 | – |
| 2026-12-22 | [stq25:long@v0.10.0-full-base](benchmarks/2026-12-22-no-ssd/matrix.json) | basalt-v0.10.0 | – | – | – | – | 135K: 6,468; 243K: 6,344 | 13.0 / 17.6 | – |
| 2026-12-22 | [stq25:long@v0.10.0-full-cap1.9](benchmarks/2026-12-22-no-ssd/matrix.json) **stopped** | basalt-v0.10.0 | – | – | – | – | 135K: 6,510 | 13.0 / 16.0 | – |
| 2026-12-22 | [stq25:long@v0.10.0-full-8k-cap2.9](benchmarks/2026-12-22-no-ssd/matrix.json) **stopped** | basalt-v0.10.0 | – | – | – | – | 135K: 8,949 | 13.0 / 17.1 | – |
| 2026-12-22 | [stq25:long@807657b-loops](benchmarks/2026-12-22-no-ssd/matrix.json) | basalt-807657b | 630 / 625 (1 of 6 tasks) | – | – | – | – | 12.8 / 17.2 | – |
| 2026-12-22 | [stq25:max@v0.10.0-million](benchmarks/2026-12-22-no-ssd/matrix.json) **stopped** | basalt-v0.10.0 | 594 / 582 (1 of 6 tasks) | 403 / 397 (1 of 6 tasks) | – | – | 135K: 4,153; 272K: 4,042; 414K: 3,845 | 13.0 / 18.3 | – |
| 2026-12-22 | [stq25:long@v0.10.0-evals](benchmarks/2026-12-22-no-ssd/matrix.json) **stopped** | basalt-v0.10.0 | – | – | – | – | – | – | – |
| 2026-12-23 | [stq25:long@v0.11.0-daily-1](benchmarks/2026-12-23-basalt-011/matrix.json) | basalt-v0.11.0 | 680 / 600 | 490 / 461 | – | – | 33K: 6,123; 135K: 6,555 | 12.8 / 17.0 | – |
| 2026-12-23 | [stq25:long@v0.10.0-daily-1](benchmarks/2026-12-23-basalt-011/matrix.json) | basalt-v0.10.0 | 663 / 592 | 508 / 438 | – | – | 33K: 6,072; 135K: 6,653 | 13.0 / 17.3 | – |
| 2026-12-23 | [stq25:long@v0.11.0-daily-2](benchmarks/2026-12-23-basalt-011/matrix.json) | basalt-v0.11.0 | 676 / 601 | 509 / 460 | – | – | 33K: 6,170; 135K: 6,570 | 12.8 / 17.2 | – |
| 2026-12-23 | [stq25:long@v0.10.0-daily-2](benchmarks/2026-12-23-basalt-011/matrix.json) | basalt-v0.10.0 | 665 / 588 | 501 / 474 | – | – | 33K: 6,136; 135K: 6,667 | 13.0 / 17.3 | – |
| 2026-12-23 | [stq25:long@v0.11.0-daily-3](benchmarks/2026-12-23-basalt-011/matrix.json) | basalt-v0.11.0 | 681 / 603 | 498 / 468 | – | – | 33K: 6,150; 135K: 6,726 | 12.8 / 17.1 | – |
| 2026-12-23 | [stq25:long@v0.10.0-daily-3](benchmarks/2026-12-23-basalt-011/matrix.json) | basalt-v0.10.0 | 665 / 593 | 502 / 473 | – | – | 33K: 6,159; 135K: 6,692 | 13.0 / 17.3 | – |
| 2026-12-23 | [stq25:long@v0.11.0-evals-off](benchmarks/2026-12-23-basalt-011/matrix.json) | basalt-v0.11.0 | – | – | – | – | – | 12.8 / 17.0 | HumanEval off 148 of 164; MATH-500 off 462 of 500; AIME off 16 of 30 |
| 2026-12-23 | [stq25:long@v0.10.0-evals-off](benchmarks/2026-12-23-basalt-011/matrix.json) | basalt-v0.10.0 | – | – | – | – | – | 13.0 / 17.0 | HumanEval off 148 of 164; MATH-500 off 462 of 500; AIME off 16 of 30 |
| 2026-12-23 | [stq25:long@v0.11.0-evals-on](benchmarks/2026-12-23-basalt-011/matrix.json) | basalt-v0.11.0 | – | – | – | – | – | 12.8 / 17.0 | HumanEval on 160 of 164; MATH-500 on 497 of 500; AIME on 24 of 30 |
| 2026-12-23 | [stq25:long@v0.11.0-recall](benchmarks/2026-12-23-basalt-011/matrix.json) | basalt-v0.11.0 | – | – | – | – | – | 12.8 / 17.6 | – |
| 2026-12-23 | [stq25:long@v0.11.0-spec32](benchmarks/2026-12-23-basalt-011/matrix.json) | basalt-v0.11.0 | 710 / 627 | 518 / 450 | – | – | 33K: 6,182; 135K: 6,473 | 13.2 / 17.4 | – |
| 2026-12-23 | [stq25:long@v0.11.0-tight-4k](benchmarks/2026-12-23-basalt-011/matrix.json) **stopped** | basalt-v0.11.0 | – | – | – | – | – | – | – |
| 2026-12-23 | [stq25:long@v0.11.0-tight-4k-r1024](benchmarks/2026-12-23-basalt-011/matrix.json) **stopped** | basalt-v0.11.0 | 677 / 598 | 503 / 453 | – | – | 33K: 6,257 | 12.8 / 15.8 | – |
| 2026-12-23 | [stq25:long@v0.11.0-tight-2k-r1536](benchmarks/2026-12-23-basalt-011/matrix.json) **stopped** | basalt-v0.11.0 | 679 / 585 | 511 / 432 | – | – | 33K: 3,953 | 12.8 / 15.5 | – |
| 2026-12-23 | [stq25:long@v0.11.0-aime-on-2](benchmarks/2026-12-23-basalt-011/matrix.json) | basalt-v0.11.0 | – | – | – | – | – | 12.8 / 16.4 | AIME on 26 of 30 |
| 2026-12-23 | [stq25:long@v0.11.0-aime-on-3](benchmarks/2026-12-23-basalt-011/matrix.json) | basalt-v0.11.0 | – | – | – | – | – | 12.8 / 16.8 | AIME on 28 of 30 |
| 2026-12-23 | [stq25:long@v0.11.0-spec32-2](benchmarks/2026-12-23-basalt-011/matrix.json) | basalt-v0.11.0 | 714 / 635 | 540 / 447 | – | – | 33K: 6,372; 135K: 6,751 | 13.2 / 17.4 | – |
| 2026-12-23 | [stq25:long@v0.11.0-spec32-3](benchmarks/2026-12-23-basalt-011/matrix.json) | basalt-v0.11.0 | 712 / 637 | 496 / 457 | – | – | 33K: 6,248; 135K: 6,817 | 13.2 / 17.4 | – |
| 2026-12-23 | [stq25:long@v0.11.0-tight-2k-r1024](benchmarks/2026-12-23-basalt-011/matrix.json) | basalt-v0.11.0 | 679 / 590 | 523 / 452 | – | – | 33K: 4,026; 135K: 4,176 | 12.8 / 16.0 | – |
| 2026-12-23 | [stq25:max@v0.11.0-long360-1](benchmarks/2026-12-23-basalt-011/matrix.json) | basalt-v0.11.0 | 681 / 605 | 500 / 464 | – | – | 135K: 6,666; 346K: 6,345 | 12.8 / 18.0 | – |
| 2026-12-23 | [stq25:max@v0.11.0-long360-2](benchmarks/2026-12-23-basalt-011/matrix.json) | basalt-v0.11.0 | 677 / 600 | 505 / 470 | – | – | 135K: 6,744; 346K: 6,350 | 12.8 / 17.6 | – |
| 2026-12-23 | [stq25:max@v0.11.0-long360-recall](benchmarks/2026-12-23-basalt-011/matrix.json) | basalt-v0.11.0 | – | – | – | – | – | 12.8 / 17.7 | – |
| 2026-12-23 | [stq25:long@v0.11.0-floor-17.7](benchmarks/2026-12-23-basalt-011/matrix.json) **stopped** | basalt-v0.11.0 | 679 / 593 | 487 / 447 | – | – | 33K: 4,135 | 12.8 / 15.4 | – |
| 2026-12-25 | [stq25:long@daily](benchmarks/2026-12-25-small-models/matrix.json) | basalt-v0.11.0 | 664 / 537 | 508 / 443 | 12 of 12 | 12 of 12 | 33K: 4,287; 124K: 4,326 | 13.4 / 17.1 | – |
| 2026-12-26 | [stq25:long@daily-main-1](benchmarks/2026-12-26-all-models/matrix.json) | basalt-cd8df28 | 667 / 532 | 479 / 419 | 12 of 12 | 11 of 12 | 33K: 4,179; 124K: 4,431 | 13.7 / 16.5 | – |
| 2026-12-26 | [stq25:long@daily-release-1](benchmarks/2026-12-26-all-models/matrix.json) | basalt-v0.11.0 | 625 / 505 | 453 / 410 | 12 of 12 | 12 of 12 | 33K: 4,111; 124K: 4,288 | 13.7 / 17.0 | – |
| 2026-12-26 | [stq25:long@daily-main-2](benchmarks/2026-12-26-all-models/matrix.json) | basalt-cd8df28 | 671 / 534 | 474 / 419 | 12 of 12 | 11 of 12 | 33K: 4,201; 124K: 4,491 | 13.7 / 17.2 | – |
| 2026-12-26 | [stq25:long@daily-release-2](benchmarks/2026-12-26-all-models/matrix.json) | basalt-v0.11.0 | 618 / 497 | 462 / 415 | 12 of 12 | 11 of 12 | 33K: 4,101; 124K: 4,289 | 13.7 / 17.0 | – |
| 2026-12-26 | [stq25:long@cpu-daily](benchmarks/2026-12-26-all-models/matrix.json) | basalt-cd8df28 | 753 / 549 (3 of 6 tasks) | – | – | – | – | 13.0 / 15.9 | – |
| 2026-12-27 | [stq25:long@main-recall](benchmarks/2026-12-26-all-models/matrix.json) **stopped** | basalt-cd8df28 | – | – | – | – | – | 11.3 / 16.8 | – |
| 2026-12-27 | [stq25:long@main-evals-off](benchmarks/2026-12-26-all-models/matrix.json) | basalt-cd8df28 | – | – | – | – | – | 11.4 / 17.1 | HumanEval off 153 of 164; MATH-500 off 462 of 500; AIME off 12 of 30 |
| 2026-12-31 | [stq25:long@v012-daily](benchmarks/2026-12-29-candidates/matrix.json) | basalt-v0.12.0 | 752 / 538 | 619 / 487 | 6 of 6 | 6 of 6 | 33K: 4,353; 124K: 4,479 | 13.6 / 17.6 | – |
| 2026-12-31 | [stq25:long@v011-daily](benchmarks/2026-12-29-candidates/matrix.json) | basalt-v0.11.0 | 667 / 487 | 489 / 402 | 6 of 6 | 6 of 6 | 33K: 4,209; 124K: 4,341 | 13.6 / 17.8 | – |
| 2026-12-31 | [stq25:long@v012-evals-off](benchmarks/2026-12-29-candidates/matrix.json) | basalt-v0.12.0 | – | – | – | – | – | 13.3 / 16.8 | HumanEval off 148 of 164; MATH-500 off 464 of 500; AIME off 14 of 30 |
| 2026-12-31 | [stq25:long@v012-recall](benchmarks/2026-12-29-candidates/matrix.json) | basalt-v0.12.0 | – | – | – | – | – | 13.6 / 17.7 | – |
| 2026-12-31 | [stq25:max@v012-long360](benchmarks/2026-12-29-candidates/matrix.json) | basalt-v0.12.0 | – | – | – | – | – | 13.6 / 19.9 | – |

## inkling2-mini-nvfp4

19.6 GB, [jesdga/Inkling-2-Mini-Basalt](https://huggingface.co/jesdga/Inkling-2-Mini-Basalt/tree/98f097d09dc22378360ed83602ecf41d7cad417a) at `98f097d0`: `Inkling-2-Mini-NVFP4-MX8.basalt`. Bring it back: `python scripts/install.py --stack basalt --model inkling2-mini-nvfp4`

| Date | Run | Engine | Off: write / total tok/s | On: write / total tok/s | Off: whole programs | On: whole programs | Read tok/s | Card / RAM GiB | Accuracy |
|---|---|---|---:|---:|---:|---:|---|---:|---|
| 2026-12-21 | [inkling:long@v0.10.0-vram8.5](benchmarks/2026-12-21-basalt-010/matrix.json) **stopped** | basalt-v0.10.0 | – | – | – | – | – | – | – |
| 2026-12-21 | [inkling:long@v0.10.0-ram7](benchmarks/2026-12-21-basalt-010/matrix.json) **stopped** | basalt-v0.10.0 | – | – | – | – | – | – | – |
| 2026-12-21 | [inkling:long@v0.10.0-vram8.5-ram7](benchmarks/2026-12-21-basalt-010/matrix.json) **stopped** | basalt-v0.10.0 | – | – | – | – | – | – | – |
| 2026-12-21 | [inkling:long@v0.10.0-place](benchmarks/2026-12-21-basalt-010/matrix.json) | basalt-v0.10.0 | – | – | – | – | – | 13.2 / 13.7 | – |
| 2026-12-21 | [inkling:long@v0.10.0](benchmarks/2026-12-21-basalt-010/matrix.json) | basalt-v0.10.0 | 236 / 227 | 239 / 234 | – | – | 26K: 8,041; 106K: 6,617 | 13.3 / 14.4 | MATH-500 off 49 of 50; HumanEval off 48 of 50; MATH-500 on 50 of 50; HumanEval on 50 of 50 |
| 2026-12-21 | [inkling:long@v0.10.0-vram8.5-small-ctx](benchmarks/2026-12-21-basalt-010/matrix.json) | basalt-v0.10.0 | 122 / 106 | 111 / 110 | – | – | 26K: 7,219 | 14.0 / 16.4 | – |
| 2026-12-21 | [inkling:long@v0.10.0-vram8.5-ram7-small-ctx](benchmarks/2026-12-21-basalt-010/matrix.json) **stopped** | basalt-v0.10.0 | – | – | – | – | – | – | – |
| 2026-12-23 | [inkling:long@v0.11.0-inkling](benchmarks/2026-12-23-basalt-011/matrix.json) | basalt-v0.11.0 | 267 / 256 | 263 / 257 | – | – | 26K: 7,858; 106K: 6,567 | 13.6 / 15.8 | MATH-500 off 49 of 50; HumanEval off 47 of 50; MATH-500 on 50 of 50; HumanEval on 50 of 50 |
| 2026-12-25 | [inkling:long@inkling-basalt](benchmarks/2026-12-25-small-models/matrix.json) | basalt-v0.11.0 | 264 / 238 | 247 / 224 | 9 of 12 | 7 of 12 | 26K: 7,959; 97K: 6,697 | 14.4 / 14.6 | – |
| 2026-12-26 | [inkling:long@cpu-inkling-basalt](benchmarks/2026-12-26-all-models/matrix.json) | basalt-cd8df28 | 250 / 228 (3 of 6 tasks) | – | – | – | – | 14.4 / 12.9 | – |

## muse15-stq-3.0

14.9 GB, [florian862-art/Muse-Glimmer-1.5-30B-STQ-Basalt](https://huggingface.co/florian862-art/Muse-Glimmer-1.5-30B-STQ-Basalt/tree/d5770e49bf31f828133bd43682afb75e03c47867) at `d5770e49`: `Muse-Glimmer-1.5-30B-STQ-3.00bpw-Attn3.50.basalt`. Bring it back: `python scripts/install.py --stack basalt --model muse15-stq-3.0`

| Date | Run | Engine | Off: write / total tok/s | On: write / total tok/s | Off: whole programs | On: whole programs | Read tok/s | Card / RAM GiB | Accuracy |
|---|---|---|---:|---:|---:|---:|---|---:|---|
| 2026-12-21 | [muse3:long@f4f4a07-vram8.5](benchmarks/2026-12-21-basalt-010/matrix.json) **stopped** | basalt-f4f4a07 | – | – | – | – | – | – | – |
| 2026-12-21 | [muse3:long@f4f4a07-ram7](benchmarks/2026-12-21-basalt-010/matrix.json) **stopped** | basalt-f4f4a07 | 69 / 66 | 68 / 67 | – | – | – | 11.4 / 3.4 | – |
| 2026-12-21 | [muse3:long@f4f4a07-vram8.5-ram7](benchmarks/2026-12-21-basalt-010/matrix.json) **stopped** | basalt-f4f4a07 | – | – | – | – | – | – | – |
| 2026-12-21 | [muse3:long@f4f4a07-place](benchmarks/2026-12-21-basalt-010/matrix.json) | basalt-f4f4a07 | – | – | – | – | – | 11.4 / 2.9 | – |
| 2026-12-21 | [muse3:long@f4f4a07](benchmarks/2026-12-21-basalt-010/matrix.json) | basalt-f4f4a07 | 69 / 65 | 68 / 66 | – | – | 26K: 2,595; 107K: 2,122 | 11.4 / 4.0 | MATH-500 off 48 of 50; HumanEval off 50 of 50; MATH-500 on 49 of 50; HumanEval on 50 of 50 |
| 2026-12-21 | [muse3:long@f4f4a07-vram8.5-small-ctx](benchmarks/2026-12-21-basalt-010/matrix.json) **stopped** | basalt-f4f4a07 | – | – | – | – | – | – | – |
| 2026-12-21 | [muse3:long@f4f4a07-vram8.5-ram7-small-ctx](benchmarks/2026-12-21-basalt-010/matrix.json) **stopped** | basalt-f4f4a07 | – | – | – | – | – | – | – |
| 2026-12-23 | [muse3:long@v0.11.0-muse3](benchmarks/2026-12-23-basalt-011/matrix.json) | basalt-v0.11.0 | 69 / 66 | 70 / 68 | – | – | 26K: 2,639; 107K: 2,155 | 11.4 / 3.7 | MATH-500 off 48 of 50; HumanEval off 50 of 50; MATH-500 on 49 of 50; HumanEval on 50 of 50 |

## muse15-stq-2.5

13.3 GB, [florian862-art/Muse-Glimmer-1.5-30B-STQ-Basalt](https://huggingface.co/florian862-art/Muse-Glimmer-1.5-30B-STQ-Basalt/tree/d5770e49bf31f828133bd43682afb75e03c47867) at `d5770e49`: `Muse-Glimmer-1.5-30B-STQ-2.50bpw-Attn3.00.basalt`. Bring it back: `python scripts/install.py --stack basalt --model muse15-stq-2.5`

| Date | Run | Engine | Off: write / total tok/s | On: write / total tok/s | Off: whole programs | On: whole programs | Read tok/s | Card / RAM GiB | Accuracy |
|---|---|---|---:|---:|---:|---:|---|---:|---|
| 2026-12-21 | [muse25:long@f4f4a07-vram8.5](benchmarks/2026-12-21-basalt-010/matrix.json) **stopped** | basalt-f4f4a07 | – | – | – | – | – | – | – |
| 2026-12-21 | [muse25:long@f4f4a07-ram7](benchmarks/2026-12-21-basalt-010/matrix.json) **stopped** | basalt-f4f4a07 | – | – | – | – | – | – | – |
| 2026-12-21 | [muse25:long@f4f4a07-vram8.5-ram7](benchmarks/2026-12-21-basalt-010/matrix.json) **stopped** | basalt-f4f4a07 | – | – | – | – | – | – | – |
| 2026-12-21 | [muse25:long@f4f4a07-place](benchmarks/2026-12-21-basalt-010/matrix.json) | basalt-f4f4a07 | – | – | – | – | – | 12.0 / 3.1 | – |
| 2026-12-21 | [muse25:long@f4f4a07](benchmarks/2026-12-21-basalt-010/matrix.json) | basalt-f4f4a07 | 297 / 258 | 209 / 201 | – | – | 26K: 2,562; 107K: 2,097 | 12.0 / 4.7 | MATH-500 off 49 of 50; HumanEval off 49 of 50; MATH-500 on 49 of 50; HumanEval on 49 of 50 |
| 2026-12-21 | [muse25:long@f4f4a07-vram8.5-small-ctx](benchmarks/2026-12-21-basalt-010/matrix.json) **stopped** | basalt-f4f4a07 | – | – | – | – | – | – | – |
| 2026-12-21 | [muse25:long@f4f4a07-vram8.5-ram7-small-ctx](benchmarks/2026-12-21-basalt-010/matrix.json) **stopped** | basalt-f4f4a07 | – | – | – | – | – | – | – |
| 2026-12-23 | [muse25:long@v0.11.0-muse25](benchmarks/2026-12-23-basalt-011/matrix.json) | basalt-v0.11.0 | 298 / 256 | 224 / 209 | – | – | 26K: 2,604; 107K: 2,127 | 12.0 / 4.8 | MATH-500 off 48 of 50; HumanEval off 49 of 50; MATH-500 on 50 of 50; HumanEval on 49 of 50 |
| 2026-12-25 | [muse25:long@muse](benchmarks/2026-12-25-small-models/matrix.json) | basalt-v0.11.0 | 310 / 257 | 215 / 199 | 12 of 12 | 10 of 12 | 26K: 2,577; 98K: 2,161 | 13.2 / 4.4 | – |
| 2026-12-26 | [muse25:long@muse-8k](benchmarks/2026-12-26-same-reasoning/matrix.json) | basalt-1ba35fe | – | 279 / 271 | – | 12 of 12 | – | 12.2 / 3.3 | – |
| 2026-12-26 | [muse25:long@muse-8k-release](benchmarks/2026-12-26-same-reasoning/matrix.json) | basalt-v0.11.0 | – | 268 / 259 | – | 11 of 12 | – | 12.6 / 3.8 | – |
| 2026-12-26 | [muse25:long@muse-2k](benchmarks/2026-12-26-same-reasoning/matrix.json) | basalt-1ba35fe | – | 288 / 270 | – | 12 of 12 | – | 12.2 / 3.2 | – |
| 2026-12-26 | [muse25:long@muse-free](benchmarks/2026-12-26-same-reasoning/matrix.json) | basalt-1ba35fe | – | 301 / 292 | – | 10 of 12 | – | 12.3 / 3.3 | – |
| 2026-12-26 | [muse25:long@muse-off](benchmarks/2026-12-26-all-models/matrix.json) | basalt-cd8df28 | 333 / 285 | – | 12 of 12 | – | 26K: 3,733; 98K: 3,073 | 13.6 / 3.7 | – |
| 2026-12-26 | [muse25:long@muse-8k](benchmarks/2026-12-26-all-models/matrix.json) | basalt-cd8df28 | – | 301 / 293 | – | 12 of 12 | – | 12.8 / 3.4 | – |
| 2026-12-26 | [muse25:long@cpu-muse](benchmarks/2026-12-26-all-models/matrix.json) | basalt-cd8df28 | 309 / 247 (3 of 6 tasks) | – | – | – | – | 12.6 / 2.9 | – |
| 2026-12-31 | [muse25:long@nest-muse-check](benchmarks/2026-12-29-candidates/matrix.json) | nest-62af63b | 371 / 310 | – | – | – | 26K: 4,248 | 11.6 / 3.4 | – |
| 2026-12-31 | [muse25:long@v012-muse-check](benchmarks/2026-12-29-candidates/matrix.json) | basalt-v0.12.0 | 371 / 309 | – | – | – | 26K: 4,111 | 12.4 / 3.2 | – |
| 2026-12-31 | [muse25:long@v011-muse-check](benchmarks/2026-12-29-candidates/matrix.json) | basalt-v0.11.0 | 317 / 257 | – | – | – | 26K: 2,586 | 12.3 / 3.2 | – |
| 2026-12-31 | [muse25:long@v012-muse-off](benchmarks/2026-12-29-candidates/matrix.json) | basalt-v0.12.0 | 381 / 320 | – | 12 of 12 | – | 26K: 4,151; 98K: 3,295 | 12.9 / 3.7 | – |
| 2026-12-31 | [muse25:long@v012-muse-8k](benchmarks/2026-12-29-candidates/matrix.json) | basalt-v0.12.0 | – | 310 / 301 | – | 12 of 12 | – | 12.5 / 3.4 | – |

## inkling2-mini-gguf-iq4xs

16.2 GB, [unsloth/Inkling-2-Mini-GGUF](https://huggingface.co/unsloth/Inkling-2-Mini-GGUF/tree/8078d149286eec7193795413b9e0643da6d11fa1) at `8078d149`: `Inkling-2-Mini-UD-IQ4_XS.gguf`, `dspark-Inkling-2-Mini-Q8_0.gguf`. Bring it back: `python scripts/install.py --stack llamacpp --model inkling2-mini-gguf-iq4xs`

| Date | Run | Engine | Off: write / total tok/s | On: write / total tok/s | Off: whole programs | On: whole programs | Read tok/s | Card / RAM GiB | Accuracy |
|---|---|---|---:|---:|---:|---:|---|---:|---|
| 2026-12-23 | [inkling-gguf:64k@b13649-card10-effort09](benchmarks/2026-12-23-basalt-011/matrix.json) | llamacpp-b13649 | – | 58 / 51 | – | – | 26K: 2,394; 48K: 2,258 | 8.0 / 15.6 | – |
| 2026-12-23 | [inkling-gguf:64k@b13649-card10](benchmarks/2026-12-23-basalt-011/matrix.json) | llamacpp-b13649 | 63 / 60 | 60 / 58 | – | – | 26K: 2,390; 48K: 2,252 | 8.0 / 16.0 | – |
| 2026-12-23 | [inkling-gguf:64k@b13649-card16](benchmarks/2026-12-23-basalt-011/matrix.json) | llamacpp-b13649 | 97 / 91 | 92 / 89 | – | – | – | 13.6 / 15.1 | MATH-500 off 49 of 50; HumanEval off 48 of 50 |

## inkling2-mini-gguf-iq3s

12.2 GB, [ISTA-DASLab/Inkling-2-Mini-GSQ-RCO-GGUF](https://huggingface.co/ISTA-DASLab/Inkling-2-Mini-GSQ-RCO-GGUF/tree/8b0c21abbd86a247864dfe7053506a0cd05441bb) at `8b0c21ab`: `Inkling-2-Mini-GSQ-RCO-IQ3_S.gguf`, `dspark-Inkling-2-Mini-BF16.gguf`. Bring it back: `python scripts/install.py --stack llamacpp --model inkling2-mini-gguf-iq3s`

| Date | Run | Engine | Off: write / total tok/s | On: write / total tok/s | Off: whole programs | On: whole programs | Read tok/s | Card / RAM GiB | Accuracy |
|---|---|---|---:|---:|---:|---:|---|---:|---|
| 2026-12-23 | [inkling-gguf3:64k@b13649-card10-iq3-effort09](benchmarks/2026-12-23-basalt-011/matrix.json) | llamacpp-b13649 | – | 63 / 61 | – | – | 26K: 2,466; 48K: 2,323 | 8.0 / 12.4 | – |

## bonsai25-ptq1

6.2 GB, [prism-ml/Ternary-Bonsai-2.5-27B-GGUF](https://huggingface.co/prism-ml/Ternary-Bonsai-2.5-27B-GGUF/tree/28a7093cc25bc151cc2b284c5570f12ce343fdcf) at `28a7093c`: `Ternary-Bonsai-2.5-27B-PTQ1_0-mtp.gguf`. Bring it back: `python scripts/install.py --stack prism --model bonsai25-ptq1`

| Date | Run | Engine | Off: write / total tok/s | On: write / total tok/s | Off: whole programs | On: whole programs | Read tok/s | Card / RAM GiB | Accuracy |
|---|---|---|---:|---:|---:|---:|---|---:|---|
| 2026-12-25 | [bonsai:long@bonsai-graphs-on](benchmarks/2026-12-25-small-models/matrix.json) | prism-b12397-30256a2 | 215 / 202 (3 of 6 tasks) | – | – | – | – | 14.1 / 1.8 | – |
| 2026-12-25 | [bonsai:long@bonsai-graphs-off](benchmarks/2026-12-25-small-models/matrix.json) | prism-b12397-30256a2 | 160 / 153 (3 of 6 tasks) | – | – | – | – | 14.1 / 1.8 | – |
| 2026-12-25 | [bonsai:long@bonsai](benchmarks/2026-12-25-small-models/matrix.json) | prism-b12397-30256a2 | 229 / 206 | 166 / 160 | 12 of 12 | 3 of 12 | 33K: 2,372; 124K: 1,604 | 14.2 / 2.1 | – |
| 2026-12-25 | [bonsai:long@bonsai-think8k](benchmarks/2026-12-25-small-models/matrix.json) | prism-b12397-30256a2 | – | 169 / 161 | – | 12 of 12 | – | 14.2 / 2.1 | – |
| 2026-12-26 | [bonsai:long@cpu-bonsai](benchmarks/2026-12-26-all-models/matrix.json) | prism-b12397-30256a2 | 225 / 192 (3 of 6 tasks) | – | – | – | – | 14.1 / 1.9 | – |
| 2026-12-29 | [bonsai:long@cpu-bonsai-tb2-64k](benchmarks/2026-12-26-all-models/matrix.json) | prism-b12397-30256a2 | 231 / 196 (3 of 6 tasks) | – | – | – | – | 11.6 / 1.8 | – |

## bonsai25-q2

7.9 GB, [prism-ml/Ternary-Bonsai-2.5-27B-GGUF](https://huggingface.co/prism-ml/Ternary-Bonsai-2.5-27B-GGUF/tree/28a7093cc25bc151cc2b284c5570f12ce343fdcf) at `28a7093c`: `Ternary-Bonsai-2.5-27B-Q2_0-mtp.gguf`. Bring it back: `python scripts/install.py --stack llamacpp --model bonsai25-q2`

| Date | Run | Engine | Off: write / total tok/s | On: write / total tok/s | Off: whole programs | On: whole programs | Read tok/s | Card / RAM GiB | Accuracy |
|---|---|---|---:|---:|---:|---:|---|---:|---|
| 2026-12-25 | [bonsai-q2:long@bonsai-q2](benchmarks/2026-12-25-small-models/matrix.json) | llamacpp-b13709 | 161 / 148 | 116 / 113 | 12 of 12 | 3 of 12 | 33K: 2,042; 124K: 1,383 | 13.1 / 2.0 | – |

## ornith15-9b-q6k

7.6 GB, [ornith-ai/Ornith-1.5-9B-GGUF](https://huggingface.co/ornith-ai/Ornith-1.5-9B-GGUF/tree/abdd624b12ebf020b767fff532ff44fe552b28c3) at `abdd624b`: `Ornith-1.5-9B-Q6_K.gguf`. Bring it back: `python scripts/install.py --stack llamacpp --model ornith15-9b-q6k`

| Date | Run | Engine | Off: write / total tok/s | On: write / total tok/s | Off: whole programs | On: whole programs | Read tok/s | Card / RAM GiB | Accuracy |
|---|---|---|---:|---:|---:|---:|---|---:|---|
| 2026-12-25 | [ornith:long@ornith](benchmarks/2026-12-25-small-models/matrix.json) | llamacpp-b13709 | 113 / 109 | 113 / 112 | 12 of 12 | 5 of 12 | 33K: 5,947; 124K: 4,520 | 9.2 / 1.7 | – |
| 2026-12-25 | [ornith:long@ornith-think8k](benchmarks/2026-12-25-small-models/matrix.json) | llamacpp-b13709 | – | 114 / 113 | – | 11 of 12 | – | 9.2 / 1.7 | – |
| 2026-12-26 | [ornith:long@ornith-beside-builds](benchmarks/2026-12-26-all-models/matrix.json) | llamacpp-b13709 | 105 / 101 (3 of 6 tasks) | – | – | – | – | 9.2 / 1.6 | – |
| 2026-12-26 | [ornith:long@cpu-ornith](benchmarks/2026-12-26-all-models/matrix.json) | llamacpp-b13721 | 107 / 100 (3 of 6 tasks) | – | – | – | – | 9.2 / 1.6 | – |
| 2026-12-26 | [ornith:long@cpu-ornith-tb2](benchmarks/2026-12-26-all-models/matrix.json) | llamacpp-b13721 | 113 / 108 (3 of 6 tasks) | – | – | – | – | 9.2 / 1.6 | – |
| 2026-12-29 | [ornith:long@cores-ornith-asked-1](benchmarks/2026-12-26-all-models/matrix.json) | llamacpp-b13721 | 113 / 108 (3 of 6 tasks) | – | – | – | – | 9.2 / 1.6 | – |
| 2026-12-29 | [ornith:long@cores-ornith-windows-1](benchmarks/2026-12-26-all-models/matrix.json) | llamacpp-b13721 | 113 / 105 (3 of 6 tasks) | – | – | – | – | 9.2 / 1.6 | – |
| 2026-12-29 | [ornith:long@cores-ornith-asked-2](benchmarks/2026-12-26-all-models/matrix.json) | llamacpp-b13721 | 113 / 108 (3 of 6 tasks) | – | – | – | – | 9.2 / 1.6 | – |
| 2026-12-29 | [ornith:long@cores-ornith-windows-2](benchmarks/2026-12-26-all-models/matrix.json) | llamacpp-b13721 | 113 / 107 (3 of 6 tasks) | – | – | – | – | 9.2 / 1.6 | – |
| 2026-12-29 | [ornith:long@b13792-ornith](benchmarks/2026-12-26-all-models/matrix.json) | llamacpp-b13792 | 116 / 108 (3 of 6 tasks) | – | – | – | 33K: 5,976 | 9.2 / 1.6 | – |

## minicpm5-15b-q4km

9.1 GB, [openbmb/MiniCPM5-15B-A2.5B-GGUF](https://huggingface.co/openbmb/MiniCPM5-15B-A2.5B-GGUF/tree/b88a7997e986940c7c55bb6f584ff73d2322ae66) at `b88a7997`: `MiniCPM5-15B-A2.5B-Q4_K_M.gguf`. Bring it back: `python scripts/install.py --stack llamacpp --model minicpm5-15b-q4km`

| Date | Run | Engine | Off: write / total tok/s | On: write / total tok/s | Off: whole programs | On: whole programs | Read tok/s | Card / RAM GiB | Accuracy |
|---|---|---|---:|---:|---:|---:|---|---:|---|
| 2026-12-25 | [minicpm:long@minicpm](benchmarks/2026-12-25-small-models/matrix.json) | llamacpp-b13709 | 420 / 388 | 294 / 288 | 9 of 12 | 11 of 12 | 26K: 6,985; 97K: 3,695 | 12.7 / 1.3 | – |
| 2026-12-26 | [minicpm:long@minicpm-8k](benchmarks/2026-12-26-same-reasoning/matrix.json) | llamacpp-b13718 | – | 375 / 369 | – | 12 of 12 | – | 12.7 / 1.3 | – |
| 2026-12-26 | [minicpm:long@minicpm-2k](benchmarks/2026-12-26-same-reasoning/matrix.json) | llamacpp-b13718 | – | 360 / 347 | – | 9 of 12 | – | 12.7 / 1.3 | – |
| 2026-12-26 | [minicpm:long@minicpm-free](benchmarks/2026-12-26-same-reasoning/matrix.json) | llamacpp-b13718 | – | 386 / 380 | – | 7 of 12 | – | 12.7 / 1.3 | – |
| 2026-12-26 | [minicpm:long@minicpm-8k-said](benchmarks/2026-12-26-same-reasoning/matrix.json) | llamacpp-b13718 | – | 378 / 371 | – | 12 of 12 | – | 12.7 / 1.3 | – |
| 2026-12-26 | [minicpm:long@minicpm-2k-said](benchmarks/2026-12-26-same-reasoning/matrix.json) | llamacpp-b13718 | – | 353 / 343 | – | 11 of 12 | – | 12.7 / 1.3 | – |
| 2026-12-26 | [minicpm:long@cpu-minicpm](benchmarks/2026-12-26-all-models/matrix.json) | llamacpp-b13721 | 371 / 312 (3 of 6 tasks) | – | – | – | – | 12.7 / 1.2 | – |
| 2026-12-29 | [minicpm:long@cores-minicpm64-asked-1](benchmarks/2026-12-26-all-models/matrix.json) | llamacpp-b13721 | 381 / 317 (3 of 6 tasks) | – | – | – | – | 11.5 / 1.2 | – |
| 2026-12-29 | [minicpm:long@cores-minicpm64-windows-1](benchmarks/2026-12-26-all-models/matrix.json) | llamacpp-b13721 | 392 / 339 (3 of 6 tasks) | – | – | – | – | 11.5 / 1.2 | – |
| 2026-12-29 | [minicpm:long@cores-minicpm64-asked-2](benchmarks/2026-12-26-all-models/matrix.json) | llamacpp-b13721 | 410 / 349 (3 of 6 tasks) | – | – | – | – | 11.5 / 1.2 | – |
| 2026-12-29 | [minicpm:long@cores-minicpm64-windows-2](benchmarks/2026-12-26-all-models/matrix.json) | llamacpp-b13721 | 402 / 351 (3 of 6 tasks) | – | – | – | – | 11.5 / 1.2 | – |
| 2026-12-29 | [minicpm:long@b13792-minicpm-64k](benchmarks/2026-12-26-all-models/matrix.json) | llamacpp-b13792 | 399 / 336 (3 of 6 tasks) | – | – | – | 26K: 6,989 | 11.5 / 1.2 | – |

## minicpm5-15b-dspark

0.9 GB, [openbmb/MiniCPM5-15B-A2.5B-DSpark-GGUF](https://huggingface.co/openbmb/MiniCPM5-15B-A2.5B-DSpark-GGUF/tree/fbb7871fae0a29ca526185497e6aafe15e024e99) at `fbb7871f`: `MiniCPM5-15B-A2.5B-DSpark.gguf`. Bring it back: `python scripts/install.py --stack llamacpp --model minicpm5-15b-dspark`

No run of its own (a drafter, or not tested yet).

## nanbeige43-3b-q6k

3.7 GB, [Nanbeige/Nanbeige4.3-3B-GGUF](https://huggingface.co/Nanbeige/Nanbeige4.3-3B-GGUF/tree/fe50591c889c2beeb957f0bc39a9bec23783846f) at `fe50591c`: `Nanbeige4.3-3B-Q6_K.gguf`. Bring it back: `python scripts/install.py --stack llamacpp --model nanbeige43-3b-q6k`

| Date | Run | Engine | Off: write / total tok/s | On: write / total tok/s | Off: whole programs | On: whole programs | Read tok/s | Card / RAM GiB | Accuracy |
|---|---|---|---:|---:|---:|---:|---|---:|---|
| 2026-12-25 | [nanbeige:long@nanbeige-graphs-on](benchmarks/2026-12-25-small-models/matrix.json) | llamacpp-b13709 | 120 / 119 (3 of 6 tasks) | – | – | – | – | 9.5 / 1.1 | – |
| 2026-12-25 | [nanbeige:long@nanbeige-graphs-off](benchmarks/2026-12-25-small-models/matrix.json) | llamacpp-b13709 | 87 / 87 (3 of 6 tasks) | – | – | – | – | 9.5 / 1.1 | – |
| 2026-12-25 | [nanbeige:long@nanbeige](benchmarks/2026-12-25-small-models/matrix.json) | llamacpp-b13709 | 110 / 107 | 105 / 104 | 7 of 12 | 7 of 12 | 33K: 3,051; 61K: 2,037 | 9.5 / 1.1 | – |
| 2026-12-26 | [nanbeige:long@cpu-nanbeige](benchmarks/2026-12-26-all-models/matrix.json) | llamacpp-b13721 | 98 / 95 (3 of 6 tasks) | – | – | – | – | 9.4 / 1.1 | – |
| 2026-12-27 | [nanbeige:long@cpu-nanbeige-tb2](benchmarks/2026-12-26-all-models/matrix.json) | llamacpp-b13721 | 98 / 94 (3 of 6 tasks) | – | – | – | – | 9.5 / 1.1 | – |

## inkling2-mini-gguf-iq3xxs

12.2 GB, [unsloth/Inkling-2-Mini-GGUF](https://huggingface.co/unsloth/Inkling-2-Mini-GGUF/tree/8078d149286eec7193795413b9e0643da6d11fa1) at `8078d149`: `Inkling-2-Mini-UD-IQ3_XXS.gguf`, `dspark-Inkling-2-Mini-Q8_0.gguf`. Bring it back: `python scripts/install.py --stack llamacpp --model inkling2-mini-gguf-iq3xxs`

| Date | Run | Engine | Off: write / total tok/s | On: write / total tok/s | Off: whole programs | On: whole programs | Read tok/s | Card / RAM GiB | Accuracy |
|---|---|---|---:|---:|---:|---:|---|---:|---|
| 2026-12-25 | [inkling-gguf3x:long@inkling-card](benchmarks/2026-12-25-small-models/matrix.json) | llamacpp-b13709 | 166 / 155 | 162 / 155 | 8 of 12 | 6 of 12 | 26K: 3,201; 48K: 2,778 | 13.9 / 1.9 | – |
| 2026-12-25 | [inkling-gguf3x:long@inkling-half](benchmarks/2026-12-25-small-models/matrix.json) | llamacpp-b13709 | 45 / 38 | 42 / 35 | 8 of 12 | 7 of 12 | 26K: 1,446; 97K: 1,284 | 9.1 / 8.5 | – |
| 2026-12-26 | [inkling-gguf3x:long@cpu-inkling](benchmarks/2026-12-26-all-models/matrix.json) | llamacpp-b13721 | 164 / 149 (3 of 6 tasks) | – | – | – | – | 13.9 / 1.9 | – |

## inkling2-mini-ora-2.6

8.9 GB, [oracomputing/Inkling-2-Mini-Ora-GGUF](https://huggingface.co/oracomputing/Inkling-2-Mini-Ora-GGUF/tree/bb3f8842fbaa865e000796de404d737b604b2728) at `bb3f8842`: `Inkling-2-Mini-Ora-2.6bpw.gguf`, `dspark-Inkling-2-Mini-Q8_0.gguf`. Bring it back: `python scripts/install.py --stack llamacpp --model inkling2-mini-ora-2.6`

| Date | Run | Engine | Off: write / total tok/s | On: write / total tok/s | Off: whole programs | On: whole programs | Read tok/s | Card / RAM GiB | Accuracy |
|---|---|---|---:|---:|---:|---:|---|---:|---|
| 2026-12-26 | [inkling-ora:64k@inkling-ora-off](benchmarks/2026-12-26-all-models/matrix.json) | llamacpp-b13721 | 175 / 163 | – | 9 of 12 | – | 26K: 3,029; 48K: 2,789 | 10.9 / 1.9 | – |
| 2026-12-26 | [inkling-ora:64k@inkling-ora-8k](benchmarks/2026-12-26-all-models/matrix.json) | llamacpp-b13721 | – | 170 / 164 | – | 12 of 12 | – | 10.9 / 1.9 | – |
| 2026-12-26 | [inkling-ora:64k@inkling-ora-quiet-off](benchmarks/2026-12-26-all-models/matrix.json) | llamacpp-b13721 | 178 / 166 | – | 10 of 12 | – | 26K: 3,100; 48K: 2,816 | 10.9 / 1.9 | – |
| 2026-12-26 | [inkling-ora:64k@cpu-inkling-ora](benchmarks/2026-12-26-all-models/matrix.json) | llamacpp-b13721 | 185 / 167 (3 of 6 tasks) | – | – | – | – | 10.9 / 1.9 | – |
| 2026-12-26 | [inkling-ora:64k@cpu-inkling-ora-tb2](benchmarks/2026-12-26-all-models/matrix.json) | llamacpp-b13721 | 194 / 175 (3 of 6 tasks) | – | – | – | – | 10.9 / 1.9 | – |
| 2026-12-27 | [inkling-ora:64k@inkling-ora-budget0-off](benchmarks/2026-12-26-all-models/matrix.json) | llamacpp-b13721 | 178 / 157 | – | 12 of 12 | – | 26K: 2,620 | 10.9 / 1.9 | – |
| 2026-12-29 | [inkling-ora:64k@b13792-inkling-ora](benchmarks/2026-12-26-all-models/matrix.json) | llamacpp-b13792 | 209 / 187 (3 of 6 tasks) | – | – | – | 26K: 3,112 | 10.9 / 1.9 | – |

## inkling2-mini-gguf-q2kxl

10.2 GB, [ISTA-DASLab/Inkling-2-Mini-GSQ-RCO-GGUF](https://huggingface.co/ISTA-DASLab/Inkling-2-Mini-GSQ-RCO-GGUF/tree/8b0c21abbd86a247864dfe7053506a0cd05441bb) at `8b0c21ab`: `Inkling-2-Mini-GSQ-RCO-Q2_K_XL.gguf`, `dspark-Inkling-2-Mini-Q8_0.gguf`. Bring it back: `python scripts/install.py --stack llamacpp --model inkling2-mini-gguf-q2kxl`

| Date | Run | Engine | Off: write / total tok/s | On: write / total tok/s | Off: whole programs | On: whole programs | Read tok/s | Card / RAM GiB | Accuracy |
|---|---|---|---:|---:|---:|---:|---|---:|---|
| 2026-12-26 | [inkling-q2:64k@inkling-q2kxl-off](benchmarks/2026-12-26-all-models/matrix.json) | llamacpp-b13721 | 177 / 165 | – | 8 of 12 | – | 26K: 3,020; 48K: 2,767 | 11.6 / 2.6 | – |

## mistral5-nano-gguf-iq2xxs

26.8 GB, [unsloth/NemoChonk-Nano-95B-A7B-Preview-GGUF](https://huggingface.co/unsloth/NemoChonk-Nano-95B-A7B-Preview-GGUF/tree/230bd63684ec5070de38c6feecec8ce2767de429) at `230bd636`: `NemoChonk-Nano-95B-A7B-Preview-UD-IQ2_XXS.gguf`. Bring it back: `python scripts/install.py --stack llamacpp --model mistral5-nano-gguf-iq2xxs`

| Date | Run | Engine | Off: write / total tok/s | On: write / total tok/s | Off: whole programs | On: whole programs | Read tok/s | Card / RAM GiB | Accuracy |
|---|---|---|---:|---:|---:|---:|---|---:|---|
| 2026-12-26 | [mistral5:64k@mistral5-off](benchmarks/2026-12-26-all-models/matrix.json) **stopped** | llamacpp-b13721 | 56 / 55 (4 of 6 tasks) | – | – | – | – | 13.8 / 14.7 | – |

## muse15-gguf-iq2s

13.7 GB, [ISTA-DASLab/Muse-Glimmer-1.5-30B-GSQ-RCO-GGUF](https://huggingface.co/ISTA-DASLab/Muse-Glimmer-1.5-30B-GSQ-RCO-GGUF/tree/910b6e20c9764098ef08b708df2e2be98a3c8394) at `910b6e20`: `Muse-Glimmer-1.5-30B-GSQ-RCO-IQ2_S.gguf`, `dflash-Muse-Glimmer-1.5-30B-Q4_K.gguf`. Bring it back: `python scripts/install.py --stack llamacpp --model muse15-gguf-iq2s`

| Date | Run | Engine | Off: write / total tok/s | On: write / total tok/s | Off: whole programs | On: whole programs | Read tok/s | Card / RAM GiB | Accuracy |
|---|---|---|---:|---:|---:|---:|---|---:|---|
| 2026-12-26 | [muse-gguf2:long@muse-iq2s-64k-off](benchmarks/2026-12-26-all-models/matrix.json) | llamacpp-b13721 | 180 / 159 | – | 11 of 12 | – | 26K: 2,314; 48K: 2,296 | 12.2 / 4.0 | – |
| 2026-12-26 | [muse-gguf2:long@muse-iq2s-64k-8k](benchmarks/2026-12-26-all-models/matrix.json) | llamacpp-b13721 | – | 144 / 141 | – | 12 of 12 | – | 12.2 / 4.0 | – |
| 2026-12-26 | [muse-gguf2:long@fit-draftkv8](benchmarks/2026-12-26-all-models/matrix.json) | llamacpp-b13721 | 174 / 142 (3 of 6 tasks) | – | – | – | 26K: 2,376 | 12.2 / 3.9 | – |
| 2026-12-26 | [muse-gguf2:long@fit-ub256](benchmarks/2026-12-26-all-models/matrix.json) | llamacpp-b13721 | 175 / 142 (3 of 6 tasks) | – | – | – | 26K: 2,153 | 11.9 / 3.9 | – |
| 2026-12-26 | [muse-gguf2:long@fit-32k](benchmarks/2026-12-26-all-models/matrix.json) | llamacpp-b13721 | 182 / 149 (3 of 6 tasks) | – | – | – | 26K: 2,226 | 11.7 / 3.9 | – |
| 2026-12-26 | [muse-gguf2:long@fit-nodraft](benchmarks/2026-12-26-all-models/matrix.json) | llamacpp-b13721 | 70 / 65 (3 of 6 tasks) | – | – | – | 26K: 2,453 | 9.8 / 3.5 | – |
| 2026-12-26 | [muse-gguf2:long@fit-ngl46](benchmarks/2026-12-26-all-models/matrix.json) | llamacpp-b13721 | 54 / 48 (3 of 6 tasks) | – | – | – | 26K: 1,735 | 10.9 / 5.0 | – |
| 2026-12-26 | [muse-gguf2:long@muse-iq2s-nodraft-off](benchmarks/2026-12-26-all-models/matrix.json) | llamacpp-b13721 | 72 / 68 | – | 12 of 12 | – | 26K: 2,468; 48K: 2,371 | 9.8 / 3.5 | – |
| 2026-12-26 | [muse-gguf2:long@muse-iq2s-nodraft-2k](benchmarks/2026-12-26-all-models/matrix.json) | llamacpp-b13721 | – | 71 / 69 | – | 12 of 12 | – | 9.8 / 3.5 | – |
| 2026-12-26 | [muse-gguf2:long@cpu-muse-iq2s](benchmarks/2026-12-26-all-models/matrix.json) | llamacpp-b13721 | 178 / 146 (3 of 6 tasks) | – | – | – | – | 12.2 / 4.0 | – |
| 2026-12-26 | [muse-gguf2:long@cpu-muse-iq2s-nodraft](benchmarks/2026-12-26-all-models/matrix.json) | llamacpp-b13721 | 71 / 65 (3 of 6 tasks) | – | – | – | – | 9.8 / 3.5 | – |
| 2026-12-26 | [muse-gguf2:long@muse-iq2s-128k-off](benchmarks/2026-12-26-all-models/matrix.json) | llamacpp-b13721 | 197 / 174 | – | 11 of 12 | – | 26K: 2,418; 98K: 2,120 | 12.7 / 4.1 | – |
| 2026-12-26 | [muse-gguf2:long@cpu-muse-iq2s-nodraft-128k](benchmarks/2026-12-26-all-models/matrix.json) | llamacpp-b13721 | 73 / 68 (3 of 6 tasks) | – | – | – | – | 10.4 / 3.6 | – |
| 2026-12-26 | [muse-gguf2:long@cpu-muse-iq2s-tb2](benchmarks/2026-12-26-all-models/matrix.json) | llamacpp-b13721 | 190 / 157 (3 of 6 tasks) | – | – | – | – | 12.2 / 4.0 | – |
| 2026-12-26 | [muse-gguf2:long@cpu-muse-iq2s-poll0](benchmarks/2026-12-26-all-models/matrix.json) | llamacpp-b13721 | 184 / 154 (3 of 6 tasks) | – | – | – | – | 12.2 / 4.0 | – |
| 2026-12-26 | [muse-gguf2:long@muse-iq2s-64k-quiet-off](benchmarks/2026-12-26-all-models/matrix.json) | llamacpp-b13721 | 201 / 177 | – | 11 of 12 | – | 26K: 2,430; 48K: 2,337 | 12.2 / 4.0 | – |
| 2026-12-26 | [muse-gguf2:long@muse-iq2s-nodraft-quiet-off](benchmarks/2026-12-26-all-models/matrix.json) | llamacpp-b13721 | 75 / 71 | – | 12 of 12 | – | 26K: 2,481; 48K: 2,384 | 9.8 / 3.5 | – |
| 2026-12-27 | [muse-gguf2:long@cpu-muse-iq2s-nodraft-tb2](benchmarks/2026-12-26-all-models/matrix.json) | llamacpp-b13721 | 72 / 67 (3 of 6 tasks) | – | – | – | – | 9.8 / 3.5 | – |
| 2026-12-29 | [muse-gguf2:long@cores-muse46-asked-1](benchmarks/2026-12-26-all-models/matrix.json) | llamacpp-b13721 | 14 / 14 (3 of 6 tasks) | – | – | – | – | 11.0 / 5.0 | – |
| 2026-12-29 | [muse-gguf2:long@cores-muse46-windows-1](benchmarks/2026-12-26-all-models/matrix.json) | llamacpp-b13721 | 14 / 13 (3 of 6 tasks) | – | – | – | – | 10.9 / 5.0 | – |
| 2026-12-29 | [muse-gguf2:long@cores-muse46-asked-2](benchmarks/2026-12-26-all-models/matrix.json) | llamacpp-b13721 | 15 / 14 (3 of 6 tasks) | – | – | – | – | 10.9 / 5.0 | – |
| 2026-12-29 | [muse-gguf2:long@cores-muse46-windows-2](benchmarks/2026-12-26-all-models/matrix.json) | llamacpp-b13721 | 14 / 13 (3 of 6 tasks) | – | – | – | – | 10.9 / 5.0 | – |
| 2026-12-29 | [muse-gguf2:long@cores-muse46-15t-asked-1](benchmarks/2026-12-26-all-models/matrix.json) | llamacpp-b13721 | 54 / 48 (3 of 6 tasks) | – | – | – | – | 10.9 / 5.0 | – |
| 2026-12-29 | [muse-gguf2:long@cores-muse46-15t-windows-1](benchmarks/2026-12-26-all-models/matrix.json) | llamacpp-b13721 | 52 / 46 (3 of 6 tasks) | – | – | – | – | 10.9 / 5.0 | – |
| 2026-12-29 | [muse-gguf2:long@cores-muse46-15t-asked-2](benchmarks/2026-12-26-all-models/matrix.json) | llamacpp-b13721 | 52 / 47 (3 of 6 tasks) | – | – | – | – | 10.9 / 5.0 | – |
| 2026-12-29 | [muse-gguf2:long@cores-muse46-15t-windows-2](benchmarks/2026-12-26-all-models/matrix.json) | llamacpp-b13721 | 52 / 47 (3 of 6 tasks) | – | – | – | – | 10.9 / 5.0 | – |
| 2026-12-29 | [muse-gguf2:long@cores-muse46-24t-asked-1](benchmarks/2026-12-26-all-models/matrix.json) | llamacpp-b13721 | 61 / 54 (3 of 6 tasks) | – | – | – | – | 10.9 / 5.0 | – |
| 2026-12-29 | [muse-gguf2:long@cores-muse46-24t-windows-1](benchmarks/2026-12-26-all-models/matrix.json) | llamacpp-b13721 | 62 / 54 (3 of 6 tasks) | – | – | – | – | 10.9 / 5.0 | – |
| 2026-12-29 | [muse-gguf2:long@b13792-muse-iq2s](benchmarks/2026-12-26-all-models/matrix.json) | llamacpp-b13792 | 188 / 155 (3 of 6 tasks) | – | – | – | 26K: 2,430 | 12.2 / 4.0 | – |
| 2026-12-29 | [muse-gguf2:long@muse-iq2s-budget0-off](benchmarks/2026-12-26-all-models/matrix.json) | llamacpp-b13792 | 236 / 189 | – | 12 of 12 | – | 26K: 2,420 | 12.2 / 4.0 | – |

## muse15-gguf-iq3xxs

12.6 GB, [ISTA-DASLab/Muse-Glimmer-1.5-30B-GSQ-RCO-GGUF](https://huggingface.co/ISTA-DASLab/Muse-Glimmer-1.5-30B-GSQ-RCO-GGUF/tree/910b6e20c9764098ef08b708df2e2be98a3c8394) at `910b6e20`: `Muse-Glimmer-1.5-30B-GSQ-RCO-IQ3_XXS.gguf`. Bring it back: `python scripts/install.py --stack llamacpp --model muse15-gguf-iq3xxs`

| Date | Run | Engine | Off: write / total tok/s | On: write / total tok/s | Off: whole programs | On: whole programs | Read tok/s | Card / RAM GiB | Accuracy |
|---|---|---|---:|---:|---:|---:|---|---:|---|
| 2026-12-26 | [muse-gguf3:long@muse-iq3xxs-off](benchmarks/2026-12-26-all-models/matrix.json) | llamacpp-b13721 | 194 / 174 | – | 12 of 12 | – | 26K: 2,376; 98K: 2,091 | 13.4 / 4.1 | – |
| 2026-12-26 | [muse-gguf3:long@muse-iq3xxs-8k](benchmarks/2026-12-26-all-models/matrix.json) **stopped** | llamacpp-b13721 | – | 142 / 142 (1 of 6 tasks) | – | – | – | 13.3 / 4.0 | – |

## muse15-l0xre-low

12.4 GB, [YourHighnessLA/L0xRE-Muse-Glimmer-1.5-30B-Low-QSA](https://huggingface.co/YourHighnessLA/L0xRE-Muse-Glimmer-1.5-30B-Low-QSA/tree/fa18ae2f5ecea6c2ada95b828ce485e6683e60e3) at `fa18ae2f`: `L0xRE-Muse-Glimmer-1.5-30B-Low-QSA.gguf`, `dflash-Muse-Glimmer-1.5-30B-INT4-Q4_K-v2.gguf`, `draft-head-Muse-Glimmer-1.5-30B.gguf`. Bring it back: `python scripts/install.py --stack l0xre --model muse15-l0xre-low`

| Date | Run | Engine | Off: write / total tok/s | On: write / total tok/s | Off: whole programs | On: whole programs | Read tok/s | Card / RAM GiB | Accuracy |
|---|---|---|---:|---:|---:|---:|---|---:|---|
| 2026-12-27 | [muse-l0xre:64k@muse-l0xre-off](benchmarks/2026-12-26-all-models/matrix.json) | l0xre-v0.2.3 | 235 / 202 | – | 12 of 12 | – | 26K: 2,533; 48K: 2,574 | 11.2 / 3.1 | – |
| 2026-12-27 | [muse-l0xre:64k@muse-l0xre-low-off](benchmarks/2026-12-26-all-models/matrix.json) | l0xre-v0.2.3 | 234 / 196 | – | 6 of 6 | – | 48K: 2,744 | 11.2 / 3.0 | – |
| 2026-12-27 | [muse-l0xre:64k@cpu-muse-l0xre-tb2](benchmarks/2026-12-26-all-models/matrix.json) | l0xre-v0.2.3 | 229 / 186 (3 of 6 tasks) | – | – | – | – | 11.1 / 3.0 | – |
| 2026-12-27 | [muse-l0xre:64k@muse-l0xre-8k](benchmarks/2026-12-26-all-models/matrix.json) | l0xre-v0.2.3 | – | 186 / 182 | – | 9 of 12 | – | 11.2 / 3.1 | – |
| 2026-12-29 | [muse-l0xre:64k@muse-l0xre-limit](benchmarks/2026-12-26-all-models/matrix.json) | l0xre-v0.2.3 | – | 176 / 175 (2 of 6 tasks) | – | – | – | 11.1 / 2.7 | – |

## muse15-l0xre-low-v2

12.6 GB, [YourHighnessLA/L0xRE-Muse-Glimmer-1.5-30B-Low-QSA](https://huggingface.co/YourHighnessLA/L0xRE-Muse-Glimmer-1.5-30B-Low-QSA/tree/67d73159e5fa934b9468f979dc02de7c1b92e0a5) at `67d73159`: `L0xRE-Muse-Glimmer-1.5-30B-V2-Low-QSA.gguf`, `dflash-Muse-Glimmer-1.5-30B-INT4-Q4_K-v2.gguf`, `draft-head-Muse-Glimmer-1.5-30B.gguf`. Bring it back: `python scripts/install.py --stack l0xre --model muse15-l0xre-low-v2`

| Date | Run | Engine | Off: write / total tok/s | On: write / total tok/s | Off: whole programs | On: whole programs | Read tok/s | Card / RAM GiB | Accuracy |
|---|---|---|---:|---:|---:|---:|---|---:|---|
| 2026-12-29 | [muse-l0xre2:64k@muse-l0xre2-off](benchmarks/2026-12-26-all-models/matrix.json) | l0xre-v0.3.1 | 260 / 232 | – | 12 of 12 | – | 26K: 3,115; 48K: 3,078 | 11.3 / 3.1 | – |
| 2026-12-29 | [muse-l0xre2:64k@muse-l0xre2-limit](benchmarks/2026-12-26-all-models/matrix.json) | l0xre-v0.3.1 | – | 199 / 197 (2 of 6 tasks) | – | – | – | 11.2 / 2.7 | – |
| 2026-12-29 | [muse-l0xre2:64k@muse-l0xre2-8k](benchmarks/2026-12-26-all-models/matrix.json) | l0xre-v0.3.1 | – | 213 / 208 | – | 12 of 12 | – | 11.3 / 3.1 | – |

## cascade3-q2

9.7 GB, [netprojects/Nemotron-Labs-Cascade-3-30B-A3B-GGUF](https://huggingface.co/netprojects/Nemotron-Labs-Cascade-3-30B-A3B-GGUF/tree/d83fd8ffaac91569c9858c6eca4c7d6092be2bd7) at `d83fd8ff`: `Nemotron-Labs-Cascade-3-30B-A3B-LayerFit-Q2_0.gguf`. Bring it back: `python scripts/install.py --stack llamacpp --model cascade3-q2`

No run of its own (a drafter, or not tested yet).

## cascade3-dflash2-m

0.3 GB, [ARRANCORE/DFlash2-Cascade-3-30B-A3B-SWIM-VRAMfree-M-GGUF](https://huggingface.co/ARRANCORE/DFlash2-Cascade-3-30B-A3B-SWIM-VRAMfree-M-GGUF/tree/cb747da278db357430647aa59606251acac34eac) at `cb747da2`: `DFlash2-Cascade-3-30B-A3B-SWIM-VRAMfree-M-GGUF.gguf`. Bring it back: `python scripts/install.py --stack llamacpp --model cascade3-dflash2-m`

No run of its own (a drafter, or not tested yet).

## neutrino-2

4.8 GB, [FermionResearch/Neutrino-2](https://huggingface.co/FermionResearch/Neutrino-2/tree/1c3d929300a9c4629a469b33ca6c247f81939990) at `1c3d9293`: `neutrino-2-server.weights`. Bring it back: `python scripts/install.py --stack fermion --model neutrino-2`

| Date | Run | Engine | Off: write / total tok/s | On: write / total tok/s | Off: whole programs | On: whole programs | Read tok/s | Card / RAM GiB | Accuracy |
|---|---|---|---:|---:|---:|---:|---|---:|---|
| 2026-12-29 | [neutrino:64k@neutrino-check](benchmarks/2026-12-29-candidates/matrix.json) | fermion-0.3.46 | 277 / 214 | – | – | – | 26K: 6,418 | 8.7 / 5.9 | – |
| 2026-12-29 | [neutrino:64k@neutrino-think](benchmarks/2026-12-29-candidates/matrix.json) | fermion-0.3.46 | – | 188 / 181 (2 of 6 tasks) | – | – | – | 6.4 / 4.7 | – |

## swift-qwen4-iq2s

29.1 GB, [Numaro/Swift-Qwen4-35B-A3B-NumaroQ-Basalt](https://huggingface.co/Numaro/Swift-Qwen4-35B-A3B-NumaroQ-Basalt/tree/fe6dd19e6fb708d6fd06cac8981680c3aaea16e2) at `fe6dd19e`: `Swift-Qwen4-35B-A3B-NumaroQ-IQ2_S.basalt`. Bring it back: `python scripts/install.py --stack basalt --model swift-qwen4-iq2s`

No run of its own (a drafter, or not tested yet).

## neutrino-2-draft

0.1 GB, [FermionResearch/Neutrino-2-Draft](https://huggingface.co/FermionResearch/Neutrino-2-Draft/tree/bb1409883069258c9da17ad459ef881312be34a0) at `bb140988`: `neutrino-2-draft-server.weights`. Bring it back: `python scripts/install.py --stack fermion --model neutrino-2-draft`

No run of its own (a drafter, or not tested yet).
