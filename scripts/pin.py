"""Engine versions: list what is pinned against the newest upstream release, or pin a release (URL and SHA-256 into
config/pins.json) so `make install-<engine> VERSION=...` can install it. Guide: docs/GUIDE.md

  python scripts/pin.py --list                    # make versions
  python scripts/pin.py basalt latest             # make pin-basalt VERSION=latest
  python scripts/pin.py llamacpp b13400           # a given release tag
  python scripts/pin.py basalt v0.8.1 --asset basalt-v0.8.1-windows-x64.zip   # when the file name changed
  python scripts/pin.py --hf florian862-art/Qwen4-35B-A3B-STQ-Basalt --files Qwen4-35B-A3B-STQ-4.000bpw-24GB.basalt \
      --name basalt-stq-4.0     # a model: repo, revision and each file's SHA-256 from Hugging Face (make pin-model ARGS=...)

Only engines that ship as one archive per platform (pins.json "engines" how: archive / basalt) are pinned here; Strata,
Betelgeuse (built from source), qwen4_fast and Fermion's runtime (from PyPI) are pinned by hand. The SHA-256 comes from GitHub's release API when it
publishes one, else from downloading the file. GITHUB_TOKEN, if set, lifts the API's 60 requests per hour.
"""

import argparse
import datetime
import json
import os
import re
import sys
import urllib.error
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as c  # noqa: E402

PINS_FILE = os.path.join(c.REPO, "config", "pins.json")


def api(repo, path):
    req = urllib.request.Request(f"https://api.github.com/repos/{repo}/{path}",
                                 headers={"Accept": "application/vnd.github+json", "User-Agent": "locallm-pin"})
    if os.environ.get("GITHUB_TOKEN"):
        req.add_header("Authorization", "Bearer " + os.environ["GITHUB_TOKEN"])
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def installed(stack, name):
    pin = c.PINS["runtimes"][name]
    if c.PINS["engines"][stack]["how"] in ("archive", "basalt", "pypi"):
        return c.read_stamp(os.path.join(c.RUNTIME, name)) == c.platform_pin(pin, name)["sha256"] if c.WIN or "linux" in pin else False
    if stack == "strata":
        return os.path.exists(os.path.join(c.RUNTIME, "strata", "terminal", pin["terminal"], "strata.py"))
    return None  # built from source or two archives: see `make check`


def latest_release(e):
    """The newest release. GitHub's "latest" skips pre-releases, and llama.cpp publishes every numbered build as one, so
    its "latest" is an older stable tag (v1.2.0 is b13368, older than b13569): engines marked "prereleases" in pins.json
    take the newest release of any kind."""
    if e["how"] == "pypi":
        with urllib.request.urlopen(f"https://pypi.org/pypi/{e['repo']}/json", timeout=30) as r:
            d = json.load(r)
        return {"tag_name": d["info"]["version"], "published_at": d["urls"][0]["upload_time"]}
    if e.get("prereleases"):
        return api(e["repo"], "releases?per_page=1")[0]
    return api(e["repo"], "releases/latest")


def list_versions():
    for stack, e in c.PINS["engines"].items():
        if stack.startswith("_"):
            continue
        try:
            rel = latest_release(e)
            upstream = f"{rel['tag_name']} ({rel['published_at'][:10]})"
        except (urllib.error.URLError, OSError, ValueError, KeyError) as err:
            upstream = f"unknown ({err})"
        pins = c.engine_pins(stack)
        print(f"{stack:<11} upstream {upstream}   {e['repo']}")
        for name, pin in pins.items():
            mark = {True: "installed", False: "", None: "see make check"}[installed(stack, name)]
            dflt = "default" if name == c.default_pin(stack) else ""
            print(f"  {pin['version']:<12} {name:<18} {dflt:<8} {mark}")
        if built := e.get("build"):  # the default where it has been built (common.default_pin)
            there = built == c.default_pin(stack)
            print(f"  {'main':<12} {built:<18} {'default' if there else '':<8} {'installed' if there else f'newer than the release: make build-{stack}'}")
        if pins and tag_version(upstream.split()[0]).lstrip("v") not in {p["version"].lstrip("v") for p in pins.values()} \
                and e["how"] in ("archive", "basalt") and not upstream.startswith("unknown"):
            print(f"  newer upstream: make pin-{stack} VERSION={upstream.split()[0]}")


def tag_version(tag):
    """The version in a release tag: "l0xre-v0.1.8.2" -> "v0.1.8.2" (the name its files carry); "b13569" stays."""
    return re.sub(r"^[A-Za-z][A-Za-z0-9]*-(?=v?\d)", "", tag)


def find_release(e, version):
    """The latest release, or the one whose tag or tag version is this version ("v0.1.8.2" finds "l0xre-v0.1.8.2")."""
    repo = e["repo"]
    if version in ("", "latest"):
        return latest_release(e)
    for rel in api(repo, "releases?per_page=100"):
        if version.lstrip("v") in (rel["tag_name"].lstrip("v"), tag_version(rel["tag_name"]).lstrip("v")):
            return rel
    c.die(f"no release {version} among the last 100 of {repo}")


def asset_for(release, template_url, old, new, given):
    """The release asset matching the pinned file name with the version swapped (or the one named by --asset)."""
    names = {a["name"]: a for a in release["assets"]}
    want = [given] if given else [template_url.rsplit("/", 1)[-1].replace(o, n) for o, n in ((old, new), (old.lstrip("v"), new.lstrip("v")))]
    for w in want:
        if w in names:
            return names[w]
    c.die(f"no asset named {' or '.join(want)} in {release['tag_name']}. Assets: {', '.join(names)}. Pass --asset NAME")


def sha256_of(asset):
    digest = asset.get("digest") or ""
    if digest.startswith("sha256:"):
        return digest.split(":", 1)[1]
    path = os.path.join(c.DOWNLOADS, f"asset-{asset['id']}", asset["name"])  # its own folder: names repeat across versions
    os.makedirs(os.path.dirname(path), exist_ok=True)
    c.step(f"No SHA-256 published for {asset['name']}: downloading it to hash it")
    c.run(["curl", "-L", "--fail", "--retry", "3", "-C", "-", "-o", path, asset["browser_download_url"]])
    h = c.sha256(path)
    cached = os.path.join(c.DOWNLOADS, h[:16], asset["name"])  # where common.download looks for it
    os.makedirs(os.path.dirname(cached), exist_ok=True)
    os.replace(path, cached)
    os.rmdir(os.path.dirname(path))
    return h


def pin(stack, version, asset_name, linux_asset_name):
    e = c.PINS["engines"].get(stack) or c.die(f"unknown engine {stack}")
    if e["how"] not in ("archive", "basalt"):
        c.die(f"{stack} is pinned by hand (how: {e['how']}); see its pin's _comment in config/pins.json")
    pins = c.engine_pins(stack)
    template_name, template = list(pins.items())[-1]
    release = find_release(e, version)
    tag = tag_version(release["tag_name"])
    for name, p in pins.items():
        if p["version"].lstrip("v") == tag.lstrip("v"):
            c.ok(f"{stack} {tag} is already pinned as {name}")
            return 0
    win = asset_for(release, template["url"], template["version"], tag, asset_name)
    new = {"_comment": f"Pinned {datetime.date.today()} by scripts/pin.py from {release['html_url']} "
                       f"({release['published_at'][:10]}).", "stack": stack, "version": tag,
           "url": win["browser_download_url"], "sha256": sha256_of(win)}
    if "linux" in template:
        lin = asset_for(release, template["linux"]["url"], template["version"], tag, linux_asset_name)
        new["linux"] = {"url": lin["browser_download_url"], "sha256": sha256_of(lin)}
    for sm, b in template.get("sm", {}).items():  # builds per GPU generation (L0xRE: sm86, sm89)
        a = asset_for(release, b["url"], template["version"], tag, None)
        new.setdefault("sm", {})[sm] = {"url": a["browser_download_url"], "sha256": sha256_of(a)}
    key = f"{e['base']}-{tag}"
    with open(PINS_FILE, encoding="utf-8") as f:
        data = json.load(f)
    runtimes = {}
    for k, v in data["runtimes"].items():  # the new pin goes right after the engine's newest one
        runtimes[k] = v
        if k == template_name:
            runtimes[key] = new
    data["runtimes"] = runtimes
    with open(PINS_FILE, "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(data, indent=2, ensure_ascii=False) + "\n")
    c.ok(f"pinned {key}: {win['name']} ({win['size'] / 2**20:,.0f} MiB), sha256 {new['sha256'][:16]}...")
    print(f"\nNext: make install-{stack} VERSION={tag}")
    return 0


def pin_model(repo, files, name, revision):
    """Pin model files from Hugging Face: the revision now at `revision`, and each file's SHA-256 and size as its API
    publishes them (LFS files), so install.py can download and check them."""
    req = urllib.request.Request(f"https://huggingface.co/api/models/{repo}/revision/{revision}?blobs=true",
                                 headers={"User-Agent": "locallm-pin"})
    with urllib.request.urlopen(req, timeout=30) as r:
        info = json.load(r)
    sibs = {s["rfilename"]: s for s in info["siblings"]}
    missing = [f for f in files if f not in sibs or not (sibs[f].get("lfs") or {}).get("sha256")]
    if missing:
        c.die(f"not LFS files in {repo}@{info['sha'][:10]}: {', '.join(missing)}. Files: {', '.join(sibs)}")
    entry = {"_comment": f"Pinned {datetime.date.today()} by scripts/pin.py from https://huggingface.co/{repo} "
                         f"(changed {info.get('lastModified', '')[:10]}).", "repo": repo, "revision": info["sha"],
             "files": {f: sibs[f]["lfs"]["sha256"] for f in files}, "bytes": sum(sibs[f]["size"] for f in files)}
    with open(PINS_FILE, encoding="utf-8") as f:
        data = json.load(f)
    old = data["models"].get(name)
    if old and old.get("files") == entry["files"]:
        c.ok(f"model {name} is already pinned with these files")
        return 0
    if old:
        c.die(f"a different model is pinned as {name}; pick another --name")
    data["models"][name] = entry
    with open(PINS_FILE, "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(data, indent=2, ensure_ascii=False) + "\n")
    c.ok(f"pinned model {name}: {len(files)} file(s), {entry['bytes'] / 1e9:.2f} GB, {repo}@{info['sha'][:10]}")
    print(f"\nNext: python scripts/install.py --stack <engine> --model {name}")
    return 0


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("engine", nargs="?")
    p.add_argument("version", nargs="?", default="latest", help="a release tag, or latest")
    p.add_argument("--list", action="store_true", help="pinned versions against the newest upstream release")
    p.add_argument("--asset", help="the Windows file, when its name doesn't follow the pinned one")
    p.add_argument("--linux-asset", help="the Linux file, likewise")
    p.add_argument("--hf", metavar="REPO", help="pin a model from this Hugging Face repo instead of an engine")
    p.add_argument("--files", help="--hf: comma list of the model's files")
    p.add_argument("--name", help="--hf: the pin's name in config/pins.json")
    p.add_argument("--revision", default="main", help="--hf: branch or commit (default main)")
    a = p.parse_args()
    if a.hf:
        if not (a.files and a.name):
            c.die("--hf needs --files and --name")
        return pin_model(a.hf, a.files.split(","), a.name, a.revision)
    if a.list or not a.engine:
        list_versions()
        return 0
    return pin(a.engine, a.version, a.asset, a.linux_asset)


if __name__ == "__main__":
    sys.exit(main())
