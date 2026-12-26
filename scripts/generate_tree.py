import datetime
import json
import os
import urllib.request

USERNAME = os.environ.get("GITHUB_USERNAME", "apkgap")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
OUT_PATH = os.environ.get("OUT_PATH", "assets/commit-tree.svg")


def fetch_contributions(username: str, token: str) -> tuple[int, list[int]]:
    query = """
    query($login: String!) {
      user(login: $login) {
        contributionsCollection {
          contributionCalendar {
            totalContributions
            weeks {
              contributionDays {
                contributionCount
              }
            }
          }
        }
      }
    }
    """
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": {"login": username}}).encode(),
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "apkgap-commit-tree",
        },
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = json.loads(resp.read().decode())

    cal = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    total = cal["totalContributions"]
    days = [d["contributionCount"] for w in cal["weeks"] for d in w["contributionDays"]]
    return total, days


def level_color(count: int) -> str:
    if count == 0:
        return "#24283b"
    if count <= 2:
        return "#1f6f50"
    if count <= 5:
        return "#2ea043"
    if count <= 9:
        return "#73daca"
    return "#ff9e64"


def build_svg(username: str, total: int, days: list[int]) -> str:
    rows = 12
    needed = rows * rows
    recent = (
        days[-needed:] if len(days) >= needed else [0] * (needed - len(days)) + days
    )

    width, height = 560, 390
    cx = width // 2
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" rx="14" fill="#1a1b27" stroke="#2f3549" stroke-width="1.5"/>',
        '<text x="24" y="34" fill="#7aa2f7" font-family="Segoe UI, sans-serif" font-size="16" font-weight="700">'
        f"🎄 {username}'s Commit Tree</text>",
        '<text x="536" y="34" text-anchor="end" fill="#a9b1d6" font-family="Segoe UI, sans-serif" font-size="12">'
        f"{total:,} contributions (last 12m)</text>",
        f'<polygon points="{cx},54 {cx+6},68 {cx+21},68 {cx+9},77 {cx+14},91 {cx},82 {cx-14},91 {cx-9},77 {cx-21},68 {cx-6},68" fill="#e0af68"/>',
    ]

    idx = 0
    cell, gap = 14, 5
    step = cell + gap
    start_y = 98
    for r in range(rows):
        cols = 2 * r + 1
        row_w = cols * step - gap
        start_x = cx - row_w // 2
        y = start_y + r * step
        for c in range(cols):
            x = start_x + c * step
            color = level_color(recent[idx])
            idx += 1
            parts.append(
                f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" rx="3.5" fill="{color}"/>'
            )

    trunk_y = start_y + rows * step + 4
    parts.append(
        f'<rect x="{cx - 18}" y="{trunk_y}" width="36" height="30" rx="5" fill="#8b5a2b"/>'
    )

    updated = datetime.datetime.now(
        datetime.timezone(datetime.timedelta(hours=7))
    ).strftime("%Y-%m-%d %H:%M +07")
    parts.append(
        f'<text x="{cx}" y="{height - 16}" text-anchor="middle" fill="#565f89" font-family="Segoe UI, sans-serif" font-size="11">'
        f"Updated daily · {updated}</text>"
    )
    parts.append("</svg>")
    return "\n".join(parts)


def main() -> None:
    if not TOKEN:
        raise SystemExit("GITHUB_TOKEN is required")
    total, days = fetch_contributions(USERNAME, TOKEN)
    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        f.write(build_svg(USERNAME, total, days))
    print(f"Generated {OUT_PATH} ({total} contributions)")


if __name__ == "__main__":
    main()
