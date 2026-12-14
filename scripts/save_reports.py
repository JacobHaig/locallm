"""Save PR #1's description and every report comment into docs/reports/, one Markdown file each, plus an index.

    python scripts/save_reports.py            # after posting a report, then commit docs/reports/

Uses the `gh` CLI (logged in). GitHub stays the original; this keeps a copy in the repo. Times are Eastern (UTC-5).
"""
import datetime as dt
import json
import pathlib
import subprocess

REPO, PR = "JacobHaig/locallm", 1
OUT = pathlib.Path(__file__).resolve().parent.parent / "docs" / "reports"
EASTERN = dt.timezone(dt.timedelta(hours=-5))


def gh(*args):
    return subprocess.run(["gh", *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout


def local(stamp):
    return dt.datetime.fromisoformat(stamp.replace("Z", "+00:00")).astimezone(EASTERN)


def main():
    pr = json.loads(gh("pr", "view", str(PR), "--repo", REPO, "--json", "body,createdAt,url"))
    pages = json.loads(gh("api", f"repos/{REPO}/issues/{PR}/comments", "--paginate", "--slurp"))
    comments = [c for page in pages for c in page]
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "00-pr-description.md").write_text(
        "<!-- PR #1 description, saved from GitHub -->\n\n" + pr["body"].replace("\r\n", "\n").rstrip("\n") + "\n",
        encoding="utf-8", newline="\n")
    rows = [f"| – | {local(pr['createdAt']):%Y-%m-%d %H:%M} | [00-pr-description.md](00-pr-description.md) "
            f"| [PR]({pr['url']}) | the PR description |"]
    for n, c in enumerate(comments, 1):
        body = c["body"].replace("\r\n", "\n").rstrip("\n") + "\n"
        when = local(c["created_at"])
        url = c["html_url"]
        name = f"{n:02d}-{when:%Y-%m-%d-%H%M}.md"
        (OUT / name).write_text(
            f"<!-- PR #1 comment {n}, posted {when:%Y-%m-%d %H:%M} Eastern ({c['created_at']}), saved from GitHub: "
            f"{url} -->\n\n" + body, encoding="utf-8", newline="\n")
        first = next((line.strip("# ").strip() for line in body.splitlines() if line.strip()), "")
        rows.append(f"| {n} | {when:%Y-%m-%d %H:%M} | [{name}]({name}) | [comment]({url}) "
                    f"| {first.replace('|', chr(92) + '|')} |")
    (OUT / "README.md").write_text(
        "# Reports posted on PR #1\n\n"
        f"Copies of every report comment on [PR #1]({pr['url']}), saved from GitHub so the record doesn't depend on\n"
        "the PR page. The PR is the original; the dated sections in [`../BENCHMARKS.md`](../BENCHMARKS.md) hold the\n"
        "data. Times are Eastern (UTC−5). After posting a report, refresh with `python scripts/save_reports.py`.\n\n"
        "| # | Posted | File | On GitHub | Opens with |\n|---:|---|---|---|---|\n" + "\n".join(rows) + "\n",
        encoding="utf-8", newline="\n")
    print(f"{len(comments)} comments -> {OUT}")


if __name__ == "__main__":
    main()
