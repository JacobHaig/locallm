# llama.cpp memory probe (2026-12-14 21:49–21:53)

Why the head-to-head runs llama.cpp-based engines with `--load-mode none`.

The first `llamacpp:h2h` start (21:47, mmap, the default) wrote prose at 35.5 tok/s with the GPU 24% busy
([console](console-llamacpp-mmap-stopped.log), [server log](server-llamacpp-mmap-stopped.log)); stopped. Then
[`memprobe.ps1`](memprobe.ps1) started the same server alone and sampled `\Memory\Page Reads/sec`,
`\Memory\Pages Input/sec`, disk read bytes and CPU every 2 s while `bench.py` ran one prose and one code request
(reasoning off, 768 tokens):

| Load mode | Available before start | Available when ready / after | Working set / private | Prose / code tok/s | Disk reads while writing |
|---|---|---|---|---|---|
| mmap (default) | ~10.6 GB (doctor, 21:45) | 1.6 / 0.6 GB | 15.6 / 17.4 GB | 39.3 / 40.5 | 50–230 MB/s, 13K–55K pages in/s, CPU 95–99% |
| `--load-mode none` | 16.9 GB (mostly the file's standby pages from the run before) | 6.1 / 4.5 GB | 9.8 / 24.9 GB | 57.9 / 93.5 | 8–33 MB/s, CPU 98–100% |

Private bytes include the driver's system-memory backing for the VRAM allocations (WDDM). With mmap the mapped
file stays in the server's working set and the rest of the desktop pages; without it only the CPU-held experts stay
resident. On 2026-12-12 the same file wrote prose 65 / code 111 at 32K context ([BENCHMARKS](../../../BENCHMARKS.md#2026-12-12)).

Same flags otherwise: `-c 65536 -fa on -ctk q8_0 -ctv q8_0 --spec-type draft-mtp --spec-draft-n-max 3`, `--fit` on
(it places the experts that don't fit in VRAM on the CPU), 2,452 MiB of VRAM held by other apps.

## Then (21:54–22:16)

- The full `llamacpp:h2h` run with `--load-mode none` (started 21:54 with 4.0 GB free after load) wrote prose 46.9,
  code 55.4, struct 53.8 tok/s with the GPU 14–31% busy. Windows had trimmed the server's working set from 9.8 to 4.7 GB
  as the desktop took its RAM back (2.8 GB available, 35K pages/s and 35–130 MB/s read from disk). Stopped:
  [console](console-llamacpp-loadmode-none-paging-stopped.log), [server log](server-llamacpp-loadmode-none-paging-stopped.log).
- `--load-mode mlock` (no mmap, locked in RAM, 13.1 GB available at start): the server reported ready, then the first
  request failed with `CUDA error: shared object initialization failed` in `MUL_MAT` and the server exited
  ([server log](server-llamacpp-mlock-crash.log), [console](console-llamacpp-mlock-crash.log)). Not usable here.
- So the llama.cpp-based engines run with `--load-mode none`, and each start waits for enough available RAM (as the
  Basalt sweeps do) instead of measuring the page file.
