#!/usr/bin/env python3
"""Generate light/dark GitHub stats card SVGs from the public GitHub GraphQL API.

Stdlib only. Requires GITHUB_TOKEN (or GH_TOKEN) in the environment.
Usage: python3 generate_stats.py [output_dir] [username]
Outputs: stats-light.svg, stats-dark.svg in output_dir (default: dist).
"""
import json
import os
import sys
import urllib.request

QUERY = """
query($login: String!) {
  user(login: $login) {
    name
    login
    followers { totalCount }
    pullRequests { totalCount }
    issues { totalCount }
    contributionsCollection {
      totalCommitContributions
      totalIssueContributions
      totalPullRequestContributions
      totalPullRequestReviewContributions
      totalRepositoryContributions
    }
    repositories(first: 100, privacy: PUBLIC, ownerAffiliations: OWNER) {
      nodes { stargazerCount }
    }
  }
}
"""

THEMES = {
    "light": {
        "bg": "#FFFFFF", "border": "#D0D7DE", "title": "#1F2328",
        "label": "#57606A", "value": "#3776AB", "dot_a": "#3776AB", "dot_b": "#FFD21E",
        "divider": "#EAEEF2",
    },
    "dark": {
        "bg": "#0D1117", "border": "#30363D", "title": "#E6EDF3",
        "label": "#8B949E", "value": "#4493F8", "dot_a": "#4493F8", "dot_b": "#FFD21E",
        "divider": "#21262D",
    },
}

W, H = 460, 184


def fmt(n):
    return f"{n:,}"


def fetch_stats(token, login):
    payload = json.dumps({"query": QUERY, "variables": {"login": login}}).encode()
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=payload,
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "Content-Type": "application/json",
            "User-Agent": "generate-stats",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.load(resp)
    if data.get("errors"):
        raise SystemExit(f"GraphQL errors: {data['errors']}")
    user = data["data"]["user"]
    coll = user["contributionsCollection"]
    contributions = (
        coll["totalCommitContributions"]
        + coll["totalIssueContributions"]
        + coll["totalPullRequestContributions"]
        + coll["totalPullRequestReviewContributions"]
        + coll["totalRepositoryContributions"]
    )
    stars = sum(node["stargazerCount"] for node in user["repositories"]["nodes"])
    return {
        "name": user.get("name") or user["login"],
        "rows": [
            ("Total Stars Earned", stars),
            ("Total Contributions (last year)", contributions),
            ("Total Pull Requests", user["pullRequests"]["totalCount"]),
            ("Total Issues", user["issues"]["totalCount"]),
            ("Followers", user["followers"]["totalCount"]),
        ],
    }


def render_svg(stats, theme):
    t = THEMES[theme]
    title = f"{stats['name']}'s GitHub Stats"
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="{title}">',
        f"<title>{title}</title>",
        f'<rect x="0.5" y="0.5" width="{W-1}" height="{H-1}" rx="6" fill="{t["bg"]}" stroke="{t["border"]}"/>',
        f'<text x="24" y="34" font-family="Segoe UI, Arial, sans-serif" font-size="16" font-weight="600" fill="{t["title"]}">{title}</text>',
    ]
    y = 66
    for i, (label, value) in enumerate(stats["rows"]):
        dot = t["dot_a"] if i % 2 == 0 else t["dot_b"]
        parts.append(f'<circle cx="30" cy="{y-4}" r="4" fill="{dot}"/>')
        parts.append(
            f'<text x="44" y="{y}" font-family="Segoe UI, Arial, sans-serif" font-size="14" fill="{t["label"]}">{label}:</text>'
        )
        parts.append(
            f'<text x="{W-24}" y="{y}" text-anchor="end" font-family="Segoe UI, Arial, sans-serif" font-size="14" font-weight="600" fill="{t["value"]}">{fmt(value)}</text>'
        )
        if i < len(stats["rows"]) - 1:
            parts.append(f'<line x1="24" y1="{y+10}" x2="{W-24}" y2="{y+10}" stroke="{t["divider"]}"/>')
        y += 26
    parts.append("</svg>")
    return "".join(parts)


def main():
    out_dir = sys.argv[1] if len(sys.argv) > 1 else "dist"
    login = sys.argv[2] if len(sys.argv) > 2 else "SantiagoSuarezL"
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if not token:
        raise SystemExit("GITHUB_TOKEN (or GH_TOKEN) environment variable is required")
    stats = fetch_stats(token, login)
    os.makedirs(out_dir, exist_ok=True)
    for theme in ("light", "dark"):
        path = os.path.join(out_dir, f"stats-{theme}.svg")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(render_svg(stats, theme))
        print(f"wrote {path}")


if __name__ == "__main__":
    main()
