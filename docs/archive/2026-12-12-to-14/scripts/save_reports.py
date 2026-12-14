import json, sys, pathlib, datetime as dt
src, body, out = map(pathlib.Path, sys.argv[1:4])
out.mkdir(parents=True, exist_ok=True)
(out / "00-pr-description.md").write_text(
    "<!-- PR #1 description, saved from GitHub -->\n\n" + body.read_text(encoding="utf-8").replace("\r\n", "\n"),
    encoding="utf-8", newline="\n")
rows = []
for n, line in enumerate(src.read_text(encoding="utf-8").splitlines(), 1):
    c = json.loads(line); c["body"] = c["body"].replace("\r\n", "\n")
    t = dt.datetime.fromisoformat(c["created_at"].replace("Z", "+00:00"))
    local = t - dt.timedelta(hours=5)  # Eastern (UTC-5)
    url = f"https://github.com/JacobHaig/locallm/pull/1#issuecomment-{c['id']}"
    first = next((l.strip("# ").strip() for l in c["body"].splitlines() if l.strip()), "")
    name = f"{n:02d}-{local:%Y-%m-%d-%H%M}.md"
    (out / name).write_text(
        f"<!-- PR #1 comment {n}, posted {local:%Y-%m-%d %H:%M} Eastern ({c['created_at']}), saved from GitHub: {url} -->\n\n"
        + c["body"] + ("\n" if not c["body"].endswith("\n") else ""),
        encoding="utf-8", newline="\n")
    rows.append(f"| {n} | {local:%Y-%m-%d %H:%M} | [{name}]({name}) | [comment]({url}) | {first.replace("|", "\\|")} |")
(out / "README.md").write_text(
    "# Reports posted on PR #1\n\n"
    "Copies of every report comment on [PR #1](https://github.com/JacobHaig/locallm/pull/1), saved from GitHub so the\n"
    "record doesn't depend on the PR page. The PR is the original; the dated sections in\n"
    "[`../BENCHMARKS.md`](../BENCHMARKS.md) hold the data. Times are Eastern (UTC−5). Refresh with\n"
    "`gh api repos/JacobHaig/locallm/issues/1/comments --paginate` after a new report.\n\n"
    "| # | Posted | File | On GitHub | Opens with |\n|---:|---|---|---|---|\n"
    "| – | 2026-12-13 16:25 | [00-pr-description.md](00-pr-description.md) | [PR](https://github.com/JacobHaig/locallm/pull/1) | the PR description |\n"
    + "\n".join(rows) + "\n", encoding="utf-8", newline="\n")
print("\n".join(rows))
