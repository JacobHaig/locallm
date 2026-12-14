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
