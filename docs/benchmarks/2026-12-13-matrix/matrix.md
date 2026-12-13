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
| nvfp4:fast | off | 204 | 437 | 544 | 801 | 464 | 2675 (0) | 6s | 3/3 | 93 / 208 |
| nvfp4:fast | on | 227 | 316 | 434 | 447 | 347 | 3998 (2331) | 12s | 3/3 | 92 / 208 |
| nvfp4:mtp | off | 273 | 426 | 513 | 687 | 383 | 2246 (0) | 6s | 3/3 | 95 / 192 |
| nvfp4:mtp | on | 245 | 296 | 430 | 443 | 390 | 4201 (2714) | 11s | 3/3 | 97 / 220 |
| nvfp4:long | off | 212 | 447 | 531 | 819 | 462 | 2256 (0) | 5s | 3/3 | 92 / 214 |
| nvfp4:long | on | 217 | 347 | 478 | 594 | 333 | 4397 (2913) | 13s | 3/3 | 93 / 208 |
| nvfp4:max | off | 218 | 420 | 544 | 782 | 437 | 2379 (0) | 6s | 3/3 | 91 / 204 |
| nvfp4:max | on | 210 | 213 | 406 | 460 | 342 | 2888 (594) | 8s | 3/3 | 92 / 205 |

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
| nvfp4:fast | 3,991 | 14,641 | 18,567 | 0.3s |
| nvfp4:fast | 16,283 | 16,741 | 17,358 | 1.0s |
| nvfp4:fast | 32,970 | 11,829 | 12,096 | 2.8s |
| nvfp4:fast | 61,297 | 1,814 | 1,836 | 33.8s |
| nvfp4:mtp | 3,991 | 14,656 | 16,558 | 0.3s |
| nvfp4:mtp | 16,285 | 14,361 | 14,699 | 1.2s |
| nvfp4:mtp | 32,971 | 11,861 | 12,050 | 2.8s |
| nvfp4:mtp | 61,298 | 5,668 | 5,693 | 11.4s |
| nvfp4:long | 3,990 | 14,555 | 18,026 | 0.3s |
| nvfp4:long | 32,973 | 7,014 | 7,180 | 11.8s |
| nvfp4:long | 135,186 | 13,310 | 14,878 | 10.3s |
| nvfp4:max | 3,989 | 12,858 | 15,763 | 0.3s |
| nvfp4:max | 135,184 | 12,008 | 12,113 | 11.3s |
| nvfp4:max | prefill_512k | failed: RuntimeError: server returned no tokens | | |
| nvfp4:max | prefill_976k | failed: HTTPError: HTTP Error 400: Bad Request | | |
