"""Downloads this run's models slowly enough to work beside (curl, 15 MB/s in all), then checks and links them as `make install-<engine> MODEL=<pin>` does.

  python docs/benchmarks/2026-12-26-all-models/fetch.py [pins]
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(HERE))), "scripts"))
import common  # noqa: E402

MODELS = ["muse15-gguf-iq2s", "muse15-gguf-iq3xxs", "inkling2-mini-ora-2.6", "inkling2-mini-gguf-q2kxl", "mistral5-nano-gguf-iq2xxs"]
have = {h for name, m in common.PINS["models"].items() for f, h in m["files"].items() if os.path.exists(os.path.join(common.MODELS, name, *f.split("/")))}

for name in sys.argv[1:] or MODELS:
    m = common.PINS["models"][name]
    os.makedirs(os.path.join(common.MODELS, name), exist_ok=True)
    for f, sha in m["files"].items():
        path = os.path.join(common.MODELS, name, *f.split("/"))
        if sha in have or os.path.exists(path):  # install_model links a file another model has
            continue
        common.run(["curl", "-fsSL", "--limit-rate", "15M", "-C", "-", "--retry", "20", "--retry-delay", "10", "--retry-all-errors", "-o", path + ".part",
                    f"https://huggingface.co/{m['repo']}/resolve/{m['revision']}/{f}"])
        os.replace(path + ".part", path)
    common.install_model(name)
    print(f"READY {name}", flush=True)
