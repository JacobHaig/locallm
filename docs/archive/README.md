# Archive

Working logs, data, helper scripts and research reports that back the record but belong to no one benchmark folder.
User paths are replaced with `<LOCALLM_HOME>`, `<repo>`, `<scratch>` and `<user>`. Every engine, pack and model a
research report names is catalogued in [`LANDSCAPE.md`](../LANDSCAPE.md).

| Path | Date | What |
|---|---|---|
| [`2026-12-12-to-14/`](2026-12-12-to-14/) | 2026-12-12 to 2026-12-14 | Console logs, data and helper scripts from the agent's scratch folder, saved on 2026-12-14. Its own [README](2026-12-12-to-14/README.md) indexes them. |
| [`2026-12-21-research-engines.md`](2026-12-21-research-engines.md) | 2026-12-21 | Research, nothing measured: the newest version of every engine in LANDSCAPE and the new engines found, with Windows assets, checksums, and whether each can keep every weight in VRAM + RAM. Found that Basalt as `serve.py` starts it (`--ple-io direct`) reads Qwen4's n-gram table from the SSD. |
| [`2026-12-21-research-models.md`](2026-12-21-research-models.md) | 2026-12-21 | Research, computed: which models and packs fit an RTX 3080 10 GB, this RTX 5080 16 GB with 32 GB, and an RTX 5090 32 GB with 64 GB, with every weight in VRAM + RAM; the best picks per machine; the fit calculator (appendix). |
