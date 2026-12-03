"""Draws assets/github-stats.svg and assets/top-langs.svg for the profile README.

Uses only the GitHub REST API with the workflow's own GITHUB_TOKEN (public data),
and only the Python standard library.
"""
import json
import os
import urllib.request
from xml.sax.saxutils import escape

USER = os.environ.get("GH_USER", "adinternalshub")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
TITLE = "#0f6cbd"   # brand blue, same as before
TEXT = "#8b949e"    # readable on both light and dark GitHub themes
VALUE = "#2f81f7"
FONT = "font-family:'Segoe UI',Ubuntu,'Helvetica Neue',sans-serif"

LANG_COLORS = {
    "C#": "#178600", "PowerShell": "#3f7ad6", "Batchfile": "#C1F12E",
    "HTML": "#e34c26", "CSS": "#663399", "JavaScript": "#f1e05a",
    "TypeScript": "#3178c6", "Python": "#3572A5", "Shell": "#89e051",
    "C++": "#f34b7d", "C": "#555555", "Go": "#00ADD8",
}


def api(path):
    req = urllib.request.Request("https://api.github.com" + path)
    req.add_header("Accept", "application/vnd.github+json")
    if TOKEN:
        req.add_header("Authorization", "Bearer " + TOKEN)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def search_count(kind, query):
    try:
        return api("/search/%s?per_page=1&q=%s" % (kind, urllib.request.quote(query)))["total_count"]
    except Exception:
        return None


def short(n):
    if n is None:
        return "-"
    if n >= 1000:
        return "%.1fk" % (n / 1000.0)
    return str(n)


def main():
    user = api("/users/" + USER)
    repos, page = [], 1
    while True:
        batch = api("/users/%s/repos?type=owner&per_page=100&page=%d" % (USER, page))
        repos += batch
        if len(batch) < 100:
            break
        page += 1
    own = [r for r in repos if not r.get("fork")]

    stars = sum(r.get("stargazers_count", 0) for r in own)
    forks = sum(r.get("forks_count", 0) for r in own)
    commits = search_count("commits", "author:" + USER)
    prs = search_count("issues", "author:%s type:pr" % USER)

    langs = {}
    for r in own:
        try:
            for name, size in api("/repos/%s/languages" % r["full_name"]).items():
                langs[name] = langs.get(name, 0) + size
        except Exception:
            pass

    os.makedirs("assets", exist_ok=True)
    write_stats([
        ("Public repositories", short(len(own))),
        ("Total stars", short(stars)),
        ("Total forks", short(forks)),
        ("Commits", short(commits)),
        ("Pull requests", short(prs)),
        ("Followers", short(user.get("followers", 0))),
    ])
    write_langs(langs)


def write_stats(rows):
    w, h = 400, 195
    out = ['<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d">' % (w, h, w, h),
           '<text x="20" y="32" style="%s;font-size:18px;font-weight:600" fill="%s">%s</text>'
           % (FONT, TITLE, escape("%s's GitHub stats" % USER))]
    y = 66
    for label, value in rows:
        out.append('<circle cx="26" cy="%d" r="4" fill="%s"/>' % (y - 5, TITLE))
        out.append('<text x="40" y="%d" style="%s;font-size:14px" fill="%s">%s:</text>' % (y, FONT, TEXT, escape(label)))
        out.append('<text x="250" y="%d" style="%s;font-size:14px;font-weight:700" fill="%s">%s</text>' % (y, FONT, VALUE, escape(value)))
        y += 22
    out.append("</svg>")
    save("assets/github-stats.svg", out)


def write_langs(langs):
    total = float(sum(langs.values())) or 1.0
    top = sorted(langs.items(), key=lambda kv: -kv[1])[:6]
    w, h = 320, 195
    out = ['<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d">' % (w, h, w, h),
           '<text x="20" y="32" style="%s;font-size:18px;font-weight:600" fill="%s">Top languages</text>' % (FONT, TITLE),
           '<clipPath id="bar"><rect x="20" y="50" width="280" height="8" rx="4"/></clipPath>']
    x = 20.0
    for name, size in top:
        part = 280 * size / total
        out.append('<rect x="%.2f" y="50" width="%.2f" height="8" fill="%s" clip-path="url(#bar)"/>'
                   % (x, part, LANG_COLORS.get(name, "#8b949e")))
        x += part
    for i, (name, size) in enumerate(top):
        cx = 26 + (i % 2) * 145
        cy = 88 + (i // 2) * 26
        out.append('<circle cx="%d" cy="%d" r="5" fill="%s"/>' % (cx, cy - 4, LANG_COLORS.get(name, "#8b949e")))
        out.append('<text x="%d" y="%d" style="%s;font-size:13px" fill="%s">%s %.1f%%</text>'
                   % (cx + 12, cy, FONT, TEXT, escape(name), 100 * size / total))
    if not top:
        out.append('<text x="20" y="90" style="%s;font-size:13px" fill="%s">No public code yet</text>' % (FONT, TEXT))
    out.append("</svg>")
    save("assets/top-langs.svg", out)


def save(path, lines):
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("wrote", path)


if __name__ == "__main__":
    main()
