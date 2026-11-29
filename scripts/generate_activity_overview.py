import json
import os
import urllib.request

USERNAME = "Asg1223"
TOKEN = os.environ["METRICS_TOKEN"]

QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      totalCommitContributions
      totalIssueContributions
      totalPullRequestContributions
      totalPullRequestReviewContributions
    }
  }
}
"""


def fetch_contributions():
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": USERNAME}}).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {TOKEN}",
            "Content-Type": "application/json",
            "User-Agent": "activity-overview-generator",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=15) as res:
        data = json.loads(res.read().decode("utf-8"))
    if "errors" in data:
        raise RuntimeError(f"GraphQL error: {data['errors']}")
    return data["data"]["user"]["contributionsCollection"]


def make_svg(commits, issues, prs, reviews, theme="light"):
    total = commits + issues + prs + reviews
    if total == 0:
        p_commits = p_issues = p_prs = p_reviews = 0
    else:
        p_commits = round(commits / total * 100)
        p_issues = round(issues / total * 100)
        p_prs = round(prs / total * 100)
        p_reviews = round(reviews / total * 100)

    # 中心座標と最大半径
    cx, cy = 220, 120
    max_r = 75

    # 各軸の長さ（最大値を基準にスケーリング、0でも中心点として描画）
    max_val = max(commits, issues, prs, reviews, 1)
    r_top = (reviews / max_val) * max_r
    r_right = (issues / max_val) * max_r
    r_bottom = (prs / max_val) * max_r
    r_left = (commits / max_val) * max_r

    # ポリゴン頂点（上: Code review, 右: Issues, 下: Pull requests, 左: Commits）
    pt_top = (cx, cy - r_top)
    pt_right = (cx + r_right, cy)
    pt_bottom = (cx, cy + r_bottom)
    pt_left = (cx - r_left, cy)

    if theme == "dark":
        axis_color = "#30363d"
        line_color = "#39d353"
        fill_color = "rgba(57, 211, 83, 0.25)"
        dot_bg = "#0d1117"
        text_color = "#8b949e"
        pct_color = "#c9d1d9"
    else:
        axis_color = "#d0d7de"
        line_color = "#40c463"
        fill_color = "rgba(64, 196, 99, 0.25)"
        dot_bg = "#ffffff"
        text_color = "#57606a"
        pct_color = "#24292f"

    points = f"{pt_top[0]},{pt_top[1]} {pt_right[0]},{pt_right[1]} {pt_bottom[0]},{pt_bottom[1]} {pt_left[0]},{pt_left[1]}"

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="440" height="240" viewBox="0 0 440 240">
  <style>
    .label {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif; font-size: 12px; fill: {text_color}; }}
    .pct {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif; font-size: 12px; font-weight: 600; fill: {pct_color}; }}
  </style>

  <!-- 十字軸 -->
  <line x1="{cx}" y1="{cy - max_r}" x2="{cx}" y2="{cy + max_r}" stroke="{axis_color}" stroke-width="2" />
  <line x1="{cx - max_r}" y1="{cy}" x2="{cx + max_r}" y2="{cy}" stroke="{axis_color}" stroke-width="2" />

  <!-- データ領域（ポリゴン） -->
  <polygon points="{points}" fill="{fill_color}" stroke="{line_color}" stroke-width="2" />

  <!-- 各軸の強調ライン -->
  <line x1="{cx}" y1="{cy}" x2="{pt_top[0]}" y2="{pt_top[1]}" stroke="{line_color}" stroke-width="3" />
  <line x1="{cx}" y1="{cy}" x2="{pt_right[0]}" y2="{pt_right[1]}" stroke="{line_color}" stroke-width="3" />
  <line x1="{cx}" y1="{cy}" x2="{pt_bottom[0]}" y2="{pt_bottom[1]}" stroke="{line_color}" stroke-width="3" />
  <line x1="{cx}" y1="{cy}" x2="{pt_left[0]}" y2="{pt_left[1]}" stroke="{line_color}" stroke-width="3" />

  <!-- 各頂点の白抜きドット -->
  <circle cx="{pt_top[0]}" cy="{pt_top[1]}" r="3.5" fill="{dot_bg}" stroke="{line_color}" stroke-width="2" />
  <circle cx="{pt_right[0]}" cy="{pt_right[1]}" r="3.5" fill="{dot_bg}" stroke="{line_color}" stroke-width="2" />
  <circle cx="{pt_bottom[0]}" cy="{pt_bottom[1]}" r="3.5" fill="{dot_bg}" stroke="{line_color}" stroke-width="2" />
  <circle cx="{pt_left[0]}" cy="{pt_left[1]}" r="3.5" fill="{dot_bg}" stroke="{line_color}" stroke-width="2" />

  <!-- 上: Code review -->
  <text x="{cx}" y="{cy - max_r - 22}" text-anchor="middle" class="pct">{p_reviews}%</text>
  <text x="{cx}" y="{cy - max_r - 8}" text-anchor="middle" class="label">Code review</text>

  <!-- 右: Issues -->
  <text x="{cx + max_r + 12}" y="{cy - 4}" text-anchor="start" class="pct">{p_issues}%</text>
  <text x="{cx + max_r + 12}" y="{cy + 11}" text-anchor="start" class="label">Issues</text>

  <!-- 下: Pull requests -->
  <text x="{cx}" y="{cy + max_r + 18}" text-anchor="middle" class="pct">{p_prs}%</text>
  <text x="{cx}" y="{cy + max_r + 32}" text-anchor="middle" class="label">Pull requests</text>

  <!-- 左: Commits -->
  <text x="{cx - max_r - 12}" y="{cy - 4}" text-anchor="end" class="pct">{p_commits}%</text>
  <text x="{cx - max_r - 12}" y="{cy + 11}" text-anchor="end" class="label">Commits</text>
</svg>
"""


def main():
    c = fetch_contributions()
    commits = c["totalCommitContributions"]
    issues = c["totalIssueContributions"]
    prs = c["totalPullRequestContributions"]
    reviews = c["totalPullRequestReviewContributions"]

    with open("activity-overview-light.svg", "w", encoding="utf-8") as f:
        f.write(make_svg(commits, issues, prs, reviews, theme="light"))
    with open("activity-overview-dark.svg", "w", encoding="utf-8") as f:
        f.write(make_svg(commits, issues, prs, reviews, theme="dark"))


if __name__ == "__main__":
    main()
