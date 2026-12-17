#!/usr/bin/env python3
"""Generate assets/top-languages.svg: most-used languages across jjuliano's own
public repos plus the kdeps org's public repos (so kdeps' Go is counted).

Uses the GitHub REST API through `gh api` (GH_TOKEN / gh auth). Standard library only.
"""
import html
import json
import os
import subprocess
import sys
from collections import Counter

OWNERS = [("users", "jjuliano"), ("orgs", "kdeps")]
TOP_N = 10
OUT = os.environ.get("OUT", "assets/top-languages.svg")

# Generated or vendored blobs that would distort the totals.
# kdeps/schema-next: HTML is committed test coverage reports (test/coverage/*.html).
EXCLUDED_REPO_LANGUAGES = {("kdeps/schema-next", "HTML")}
# Build/config files rather than programming languages (github-readme-stats
# hides Makefile by default too).
EXCLUDED_LANGUAGES = {"Makefile", "Dockerfile", "Procfile", "Batchfile"}

COLORS = {
    "Go": "#00ADD8", "Ruby": "#701516", "TypeScript": "#3178c6", "Python": "#3572A5",
    "JavaScript": "#f1e05a", "HTML": "#e34c26", "CSS": "#663399", "Emacs Lisp": "#c065db",
    "Shell": "#89e051", "Pkl": "#6b4fbb", "C": "#555555", "Jinja": "#a52a22",
    "PowerShell": "#012456", "Emacs Lisp": "#c065db", "Go Template": "#00ADD8",
}


def gh_json(path, paginate=False):
    cmd = ["gh", "api", path] + (["--paginate", "--slurp"] if paginate else [])
    out = subprocess.check_output(cmd, text=True)
    data = json.loads(out)
    if paginate:
        return [item for page in data for item in page]
    return data


def collect():
    totals = Counter()
    repos = []
    for kind, owner in OWNERS:
        for repo in gh_json(f"/{kind}/{owner}/repos?type=public&per_page=100", paginate=True):
            if repo.get("fork") or repo.get("archived") or repo.get("private"):
                continue
            full = repo["full_name"]
            repos.append(full)
            for lang, size in gh_json(f"/repos/{full}/languages").items():
                if lang in EXCLUDED_LANGUAGES or (full, lang) in EXCLUDED_REPO_LANGUAGES:
                    continue
                totals[lang] += size
    return totals, repos


def render(totals):
    total = sum(totals.values())
    ranked = sorted(totals.items(), key=lambda kv: (-kv[1], kv[0]))
    top = ranked[:TOP_N]
    shown = sum(v for _, v in top)
    rows = [(lang, v, 100.0 * v / total) for lang, v in top]

    W, bar_x, bar_w = 300, 25, 250
    per_col = (len(rows) + 1) // 2
    H = 55 + 25 + per_col * 25 + 5
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="Most used languages">',
        "<title>Most Used Languages (jjuliano + kdeps)</title>",
        "<desc>" + html.escape(", ".join(f"{l} {p:.2f}%" for l, _, p in rows)) + "</desc>",
        "<style>"
        ".header{font:600 18px 'Segoe UI',Ubuntu,Sans-Serif;fill:#2f80ed}"
        ".lang-name{font:400 11px 'Segoe UI',Ubuntu,Sans-Serif;fill:#434d58}"
        "</style>",
        f'<rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="4.5" fill="#fffefe" stroke="#d0d7de"/>',
        '<text x="25" y="35" class="header">Most Used Languages</text>',
        f'<clipPath id="bar"><rect x="{bar_x}" y="55" width="{bar_w}" height="8" rx="5"/></clipPath>',
        '<g clip-path="url(#bar)">',
    ]
    # Progress bar: top languages in order, remainder (other languages) in grey.
    x = float(bar_x)
    for lang, v, _ in rows:
        w = bar_w * v / total
        parts.append(f'<rect x="{x:.2f}" y="55" width="{w:.2f}" height="8" fill="{COLORS.get(lang, "#8b949e")}"/>')
        x += w
    if shown < total:
        parts.append(f'<rect x="{x:.2f}" y="55" width="{bar_x + bar_w - x:.2f}" height="8" fill="#d0d7de"/>')
    parts.append("</g>")
    for i, (lang, _, pct) in enumerate(rows):
        col, row = divmod(i, per_col)
        tx = 25 + col * 140
        ty = 80 + row * 25
        parts.append(f'<circle cx="{tx + 5}" cy="{ty + 6}" r="5" fill="{COLORS.get(lang, "#8b949e")}"/>')
        parts.append(f'<text x="{tx + 15}" y="{ty + 10}" class="lang-name">{html.escape(lang)} {pct:.2f}%</text>')
    parts.append("</svg>")
    return "\n".join(parts) + "\n", rows


def main():
    totals, repos = collect()
    svg, rows = render(totals)
    os.makedirs(os.path.dirname(OUT) or ".", exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(svg)
    print(f"Repos counted ({len(repos)}): " + ", ".join(repos), file=sys.stderr)
    for lang, v, pct in rows:
        print(f"{lang}\t{v}\t{pct:.2f}%", file=sys.stderr)


if __name__ == "__main__":
    main()
