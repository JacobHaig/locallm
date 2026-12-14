| Config | Reasoning | prose | code | struct | edit | game tok/s | game tokens (think) | game time | parses | GPU % / W (game) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|

Agent task (read a codebase, write a feature): read = prompt tokens / time to first token, write = output tok/s while streaming, total = output tokens / wall time, answer = visible (non-reasoning) tokens / wall time.

| Config | Reasoning | prompt tokens | read tok/s | write tok/s | total tok/s | answer tok/s | TTFT | wall time | tokens (think) | parses |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|

| Config | Prompt tokens | Prompt read tok/s (client) | server | TTFT |
|---|---:|---:|---:|---:|

Long context (reasoning off): read the prompt, then copy out 60 of its records from 10%, 50% and 90% of the way in. Recall = share of those 60 lines written word for word.

| Config | Prompt tokens | read tok/s | TTFT | write tok/s (client) | server | drafts accepted | tokens | recall (median) | each run | by place, all runs (10% / 50% / 90%) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| nvfp4:max | 33,007 | 18,643 | 1.8s | 684 | 675 | 93% | 1540 | 100% | 100% 100% | - |
| nvfp4:max | 135,179 | 17,329 | 7.8s | 660 | 653 | 92% | 1534 | 50% | 100% 0% | - |
| nvfp4:max | 555,683 | 12,587 | 44.2s | 274 | 270 | 89% | 1619 | 50% | 33% 67% | - |
| nvfp4:max | 1,015,636 | 6,503 | 156.2s | 115 | 113 | 91% | 1621 | 64% | 63% 65% | - |
| nvfp4:max@lc2 | 33,052 | 18,047 | 1.8s | 702 | 694 | 94% | 1540 | 100% | 100% 100% 100% | 100% / 100% / 100% |
| nvfp4:max@lc2 | 135,267 | 18,167 | 7.4s | 644 | 636 | 93% | 1562 | 100% | 100% 100% 97% | 100% / 97% / 100% |
| nvfp4:max@lc2 | longctx_512k | failed: RuntimeError: server returned no tokens | | | | | | | | |
| nvfp4:max@lc2 | 1,015,714 | 7,847 | 129.4s | 158 | 156 | 88% | 1620 | 33% | 35% 33% 33% | 35% / 0% / 67% |
| nvfp4:max@kvn | 555,701 | 13,723 | 40.5s | 503 | 497 | 93% | 1562 | 98% | 98% 65% 98% | 95% / 100% / 67% |
| nvfp4:max@kvi | 555,640 | 9,516 | 58.4s | 264 | 261 | 93% | 1567 | 98% | 95% 98% 98% | 93% / 98% / 100% |
| nvfp4:max@cl1m-1 | 555,525 | 13,554 | 41.0s | 493 | 488 | 91% | 1564 | 92% | 92% 65% 98% | 95% / 60% / 100% |
| nvfp4:max@cl576-1 | 555,641 | 13,048 | 42.6s | 503 | 498 | 93% | 1625 | 98% | 100% 67% 98% | 98% / 67% / 100% |
| nvfp4:max@cl1m-2 | 555,512 | 14,212 | 39.1s | 508 | 503 | 92% | 1620 | 67% | 98% 67% 67% | 65% / 67% / 100% |
| nvfp4:max@cl576-2 | 555,517 | 14,494 | 38.3s | 533 | 528 | 93% | 1567 | 98% | 60% 98% 100% | 92% / 100% / 67% |
| nvfp4:max@hist-seq-1 | 33,014 | 18,561 | 1.8s | 684 | 675 | 95% | 1538 | 100% | 100% 100% | 100% / 100% / 100% |
| nvfp4:max@hist-seq-1 | 135,288 | 17,278 | 7.8s | 649 | 644 | 93% | 1561 | 83% | 100% 67% | 100% / 50% / 100% |
| nvfp4:max@hist-seq-1 | 555,663 | 11,912 | 46.7s | 201 | 166 | 75% | 824 | 17% | 33% 0% | 0% / 0% / 50% |
| nvfp4:max@hist-solo-1 | 555,640 | 11,571 | 48.0s | 371 | 362 | 93% | 1597 | 82% | 97% 68% | 92% / 55% / 100% |
| nvfp4:max@hist-seq-2 | 33,006 | 18,563 | 1.8s | 678 | 673 | 93% | 1541 | 100% | 100% 100% | 100% / 100% / 100% |
| nvfp4:max@hist-seq-2 | 135,213 | 17,322 | 7.8s | 647 | 641 | 93% | 1560 | 83% | 67% 100% | 100% / 50% / 100% |
| nvfp4:max@hist-seq-2 | longctx_512k | failed: RuntimeError: server returned no tokens | | | | | | | | |
| nvfp4:max@hist-solo-2 | 555,551 | 11,159 | 49.8s | 346 | 340 | 91% | 1593 | 94% | 98% 90% | 82% / 100% / 100% |
| nvfp4:max@histdt-seq-1 | 33,037 | 18,609 | 1.8s | 684 | 674 | 94% | 1539 | 100% | 100% 100% | 100% / 100% / 100% |
| nvfp4:max@histdt-seq-1 | 135,274 | 17,389 | 7.8s | 666 | 660 | 95% | 1559 | 100% | 100% 100% | 100% / 100% / 100% |
| nvfp4:max@histdt-seq-1 | 555,581 | 11,198 | 49.7s | 273 | 267 | 92% | 1614 | 82% | 67% 98% | 98% / 100% / 50% |
| nvfp4:max@histdt-solo-1 | 555,709 | 11,149 | 49.8s | 329 | 323 | 92% | 1629 | 63% | 63% | 90% / 0% / 100% |
| nvfp4:max@histdt-seq-2 | 33,030 | 18,383 | 1.8s | 680 | 675 | 95% | 1545 | 100% | 100% 100% | 100% / 100% / 100% |
| nvfp4:max@histdt-seq-2 | 135,255 | 17,016 | 7.9s | 668 | 659 | 95% | 1567 | 100% | 100% 100% | 100% / 100% / 100% |
| nvfp4:max@histdt-seq-2 | 555,673 | 11,148 | 49.8s | 277 | 268 | 94% | 1560 | 66% | 98% 33% | 48% / 50% / 100% |
| nvfp4:max@histdt-solo-2 | 555,573 | 11,331 | 49.0s | 360 | 355 | 93% | 1600 | 64% | 65% 63% | 92% / 0% / 100% |
| nvfp4:max@lc780 | 838,862 | 11,589 | 72.4s | 272 | 268 | 90% | 1624 | 33% | 67% 33% 33% | 0% / 33% / 100% |
| nvfp4:max@pin-rule-1 | 838,812 | 11,643 | 72.0s | 263 | 260 | 91% | 1578 | 65% | 33% 97% | 48% / 48% / 100% |
| nvfp4:max@pin-2048-1 | 838,835 | 11,668 | 71.9s | 318 | 311 | 91% | 1628 | 63% | 63% | 90% / 0% / 100% |
| nvfp4:max@pin-rule-2 | 838,823 | 11,548 | 72.6s | 272 | 267 | 92% | 1589 | 78% | 93% 63% | 85% / 50% / 100% |
| nvfp4:max@pin-2048-2 | 838,940 | 12,092 | 69.4s | 323 | 318 | 88% | 1626 | 52% | 33% 72% | 20% / 38% / 100% |
| nvfp4:max@lc695-1 | 697,353 | 12,546 | 55.6s | 379 | 372 | 90% | 1620 | 82% | 97% 67% | 45% / 100% / 100% |
| nvfp4:max@lc695-2 | 697,319 | 13,122 | 53.1s | 375 | 371 | 91% | 1627 | 82% | 67% 97% | 45% / 100% / 100% |
| nvfp4:max@lc695-3 | longctx_640k | failed: RuntimeError: server returned no tokens | | | | | | | | |
