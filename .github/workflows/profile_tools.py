"""Rebuilds the "Tools I've built" table in README.md from the public repositories.

A repository is listed when it is public, not a fork, not archived and has a release.
To keep one out, give it the topic "not-on-profile".
The text is the repository's description on GitHub, unless profile_tools.json has its own text.
If GitHub cannot be read completely, README.md is left as it is and the run fails.
"""
import json
import os
import sys
import urllib.error
import urllib.request

USER = os.environ.get("GH_USER", "adinternalshub")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
START = "<!-- tools:start (this table is updated automatically, see .github/workflows/profile_tools.py) -->"
END = "<!-- tools:end -->"
HIDE = "not-on-profile"


def api(path):
    req = urllib.request.Request("https://api.github.com" + path)
    req.add_header("Accept", "application/vnd.github+json")
    if TOKEN:
        req.add_header("Authorization", "Bearer " + TOKEN)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def latest_release(full_name):
    try:
        return api("/repos/%s/releases/latest" % full_name)
    except urllib.error.HTTPError as e:
        if e.code == 404:       # no published release yet
            return None
        raise


def all_repos():
    repos, page = [], 1
    while True:
        batch = api("/users/%s/repos?type=owner&per_page=100&page=%d" % (USER, page))
        repos += batch
        if len(batch) < 100:
            return repos
        page += 1


def plain(text):
    text = " ".join((text or "").split())
    for a, b in (("&", "&amp;"), ("<", "&lt;"), (">", "&gt;"), ("|", "&#124;")):
        text = text.replace(a, b)
    return text


def table(repos, own_text):
    rows = []
    for r in sorted(repos, key=lambda r: r["created_at"], reverse=True):
        if (r.get("private") or r.get("fork") or r.get("archived") or HIDE in (r.get("topics") or [])
                or r["name"].lower() == USER.lower()):
            continue
        release = latest_release(r["full_name"])
        if not release:
            continue
        own = own_text.get(r["name"], {})
        name = "**[%s](%s)**" % (r["name"], r["html_url"])
        if own.get("subtitle"):
            name += " · *%s*" % own["subtitle"]
        text = own.get("text") or plain(r.get("description")) or "See the project page."
        rows.append("| %s | %s | [%s](%s) |" % (name, text, plain(release["tag_name"]), release["html_url"]))
    if not rows:
        raise SystemExit("No tool was found, README.md is left as it is.")
    return "\n".join(["| Tool | What it does | Latest |", "|---|---|---|"] + rows)


def put(readme, new_table):
    if readme.count(START) != 1 or readme.count(END) != 1 or readme.index(START) > readme.index(END):
        raise SystemExit("The tools:start / tools:end marks are missing in README.md, nothing was changed.")
    before, rest = readme.split(START)
    return before + START + "\n" + new_table + "\n" + END + rest.split(END)[1]


def main(path="README.md"):
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "profile_tools.json"), encoding="utf-8") as f:
        own_text = json.load(f)
    with open(path, encoding="utf-8") as f:
        old = f.read()
    new = put(old, table(all_repos(), own_text))
    if new == old:
        print("The tools list is up to date.")
        return
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(new)
    print("The tools list was updated.")


if __name__ == "__main__":
    main(*sys.argv[1:])
