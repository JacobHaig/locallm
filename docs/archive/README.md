# Archive

Working logs, data, helper scripts and research reports that back the record but belong to no one benchmark folder.
User paths are replaced with `<LOCALLM_HOME>`, `<repo>`, `<scratch>` and `<user>`. Every engine, pack and model a
research report names is catalogued in [`LANDSCAPE.md`](../LANDSCAPE.md).

| Path | Date | What |
|---|---|---|
| [`2026-12-12-to-14/`](2026-12-12-to-14/) | 2026-12-12 to 2026-12-14 | Console logs, data and helper scripts from the agent's scratch folder, saved on 2026-12-14. Its own [README](2026-12-12-to-14/README.md) indexes them. |
| [`2026-12-21-research-engines.md`](2026-12-21-research-engines.md) | 2026-12-21 | Research, nothing measured: the newest version of every engine in LANDSCAPE and the new engines found, with Windows assets, checksums, and whether each can keep every weight in VRAM + RAM. Found that Basalt as `serve.py` starts it (`--ple-io direct`) reads Qwen4's n-gram table from the SSD. |
| [`2026-12-21-research-models.md`](2026-12-21-research-models.md) | 2026-12-21 | Research, computed: which models and packs fit an RTX 3080 10 GB, this RTX 5080 16 GB with 32 GB, and an RTX 5090 32 GB with 64 GB, with every weight in VRAM + RAM; the best picks per machine; the fit calculator (appendix). |
| [`2026-12-21-decisions.tsv`](2026-12-21-decisions.tsv) | 2026-12-21 to 2026-12-22 | The agent's log of 71 decisions in the research and testing run of those two days: when, what, why, evidence, result. The Bible holds the outcomes. |
| [`2026-12-22-fatbin_scan.py`](2026-12-22-fatbin_scan.py) | 2026-12-22 | Helper script: lists the CUDA code a Windows DLL or EXE carries (SASS per sm, PTX and its ISA version), from a local file or a remote zip by HTTP range requests, without running it. It found that Betelgeuse v0.10.1's Windows zips hold sm_86 code and PTX only, ISA 9.5 in the CUDA 13.5 zip (driver 620+) and 8.4 in the CUDA 12.4 one (BIBLE B-326). `python -I` it. |
