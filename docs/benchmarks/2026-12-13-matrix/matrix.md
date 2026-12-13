| Config | Reasoning | prose | code | struct | edit | game tok/s | game tokens (think) | game time | parses | GPU % / W (game) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| basalt:fast | off | 200 | 249 | 405 | 559 | 260 | 1968 (0) | 8s | 3/3 | - / - |
| basalt:fast | on | 196 | 184 | 324 | 443 | 213 | 3498 (2208) | 16s | 3/3 | - / - |
| basalt:mtp | off | 219 | 175 | 304 | 439 | 206 | 2207 (0) | 11s | 3/3 | - / - |
| basalt:mtp | on | 201 | 138 | 242 | 319 | 244 | 4435 (2707) | 23s | 3/3 | - / - |
| basalt:long | off | 212 | 216 | 408 | 482 | 278 | 2286 (0) | 8s | 3/3 | - / - |
| basalt:long | on | 194 | 166 | 385 | 451 | 239 | 4234 (2788) | 19s | 3/3 | - / - |
| qwen4fast:fast | off | 72 | 147 | 160 | 230 | 149 | 1872 (-) | 13s | 3/3 | 99 / 108 |
| qwen4fast:fast | on | 80 | 117 | 157 | 198 | 133 | 4137 (-) | 31s | 3/3 | 99 / 109 |

| Config | Prompt tokens | Prompt read tok/s (client) | server | TTFT |
|---|---:|---:|---:|---:|
| basalt:fast | 3,991 | 2,191 | 2,363 | 9.3s |
| basalt:fast | 16,283 | 1,512 | 1,528 | 11.3s |
| basalt:fast | 32,970 | 7,191 | 7,331 | 4.7s |
| basalt:fast | 61,296 | 3,699 | 3,714 | 20.5s |
| basalt:mtp | 3,988 | 5,219 | 5,348 | 0.8s |
| basalt:mtp | 16,284 | 8,357 | 8,533 | 2.0s |
| basalt:mtp | 32,971 | 9,213 | 9,319 | 3.6s |
| basalt:mtp | 61,298 | 9,724 | 9,810 | 6.3s |
| qwen4fast:fast | 3,989 | 2,088 | - | 1.9s |
| qwen4fast:fast | 16,284 | 2,111 | - | 7.7s |
| qwen4fast:fast | 32,971 | 2,077 | - | 15.9s |
| qwen4fast:fast | 61,298 | 2,108 | - | 29.1s |
