"""Fetch real GitHub contribution calendar and repository statistics for a user."""

from __future__ import annotations

import argparse
import json
import os
import re
from collections import Counter
from datetime import date, datetime
from pathlib import Path
from typing import Any

import requests

GRAPHQL_QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays {
            contributionCount
            date
            contributionLevel
          }
        }
      }
    }
    repositories(first: 100, ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC) {
      totalCount
      nodes {
        name
        stargazerCount
        forkCount
        primaryLanguage {
          name
          color
        }
      }
    }
  }
}
"""

LEVEL_MAP = {
    "NONE": 0,
    "FIRST_QUARTILE": 1,
    "SECOND_QUARTILE": 2,
    "THIRD_QUARTILE": 3,
    "FOURTH_QUARTILE": 4,
}


def compute_streaks(days: list[dict[str, Any]]) -> tuple[int, int, int, dict[str, Any] | None]:
    """Derive active day count, longest streak, current streak, and best day from real calendar rows."""
    sorted_days = sorted(days, key=lambda d: d["date"])
    active_days = sum(1 for d in sorted_days if d["count"] > 0)

    longest = 0
    running = 0
    prev_dt: date | None = None

    for item in sorted_days:
        cur_dt = datetime.strptime(item["date"], "%Y-%m-%d").date()
        if item["count"] > 0:
            if prev_dt is not None and (cur_dt - prev_dt).days == 1:
                running += 1
            else:
                running = 1
            longest = max(longest, running)
        else:
            running = 0
        prev_dt = cur_dt

    # Current streak ending at latest day (or yesterday if today has 0 commits yet)
    current = 0
    if sorted_days:
        idx = len(sorted_days) - 1
        if sorted_days[idx]["count"] == 0 and idx > 0 and sorted_days[idx - 1]["count"] > 0:
            idx -= 1
        while idx >= 0 and sorted_days[idx]["count"] > 0:
            current += 1
            if idx == 0:
                break
            cur_d = datetime.strptime(sorted_days[idx]["date"], "%Y-%m-%d").date()
            prev_d = datetime.strptime(sorted_days[idx - 1]["date"], "%Y-%m-%d").date()
            if (cur_d - prev_d).days != 1:
                break
            idx -= 1

    best_day = max(sorted_days, key=lambda d: d["count"], default=None)
    if best_day and best_day["count"] == 0:
        best_day = None
    return active_days, longest, current, best_day


def fetch_via_graphql(username: str, token: str) -> dict[str, Any]:
    """Query GitHub GraphQL API using a token from environment / Actions secrets."""
    resp = requests.post(
        "https://api.github.com/graphql",
        json={"query": GRAPHQL_QUERY, "variables": {"login": username}},
        headers={
            "Authorization": f"Bearer {token}",
            "User-Agent": f"{username}-profile-updater",
        },
        timeout=20,
    )
    resp.raise_for_status()
    payload = resp.json()
    if "errors" in payload:
        raise RuntimeError(f"GitHub GraphQL error: {payload['errors']}")

    user = payload["data"]["user"]
    cal = user["contributionsCollection"]["contributionCalendar"]

    weeks_out: list[list[dict[str, Any]]] = []
    flat_days: list[dict[str, Any]] = []
    for week in cal["weeks"]:
        week_days = []
        for day in week["contributionDays"]:
            entry = {
                "date": day["date"],
                "count": int(day["contributionCount"]),
                "level": LEVEL_MAP.get(day.get("contributionLevel", "NONE"), 0),
            }
            week_days.append(entry)
            flat_days.append(entry)
        weeks_out.append(week_days)

    repos = user["repositories"]["nodes"]
    lang_counts: Counter[str] = Counter()
    total_stars = 0
    for repo in repos:
        total_stars += int(repo.get("stargazerCount", 0))
        lang = repo.get("primaryLanguage")
        if lang and lang.get("name"):
            lang_counts[lang["name"]] += 1

    active_days, longest_streak, current_streak, best_day = compute_streaks(flat_days)

    return {
        "username": username,
        "source": "github_graphql",
        "fetchedAt": datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"),
        "totalContributions": int(cal["totalContributions"]),
        "activeDays": active_days,
        "longestStreak": longest_streak,
        "currentStreak": current_streak,
        "bestDay": best_day,
        "publicRepos": int(user["repositories"]["totalCount"]),
        "totalStars": total_stars,
        "topLanguages": [
            {"name": name, "count": count} for name, count in lang_counts.most_common(5)
        ],
        "weeks": weeks_out,
    }


def fetch_via_public_fallback(username: str) -> dict[str, Any]:
    """Fallback using GitHub's public contributions HTML fragment and public REST repos API."""
    cal_resp = requests.get(
        f"https://github.com/users/{username}/contributions",
        headers={"User-Agent": f"{username}-profile-updater"},
        timeout=20,
    )
    cal_resp.raise_for_status()
    html_text = cal_resp.text

    total_match = re.search(r"([\d,]+)\s+contributions?\s+in\s+the\s+last\s+year", html_text)
    total_contributions = int(total_match.group(1).replace(",", "")) if total_match else 0

    cell_pattern = re.compile(
        r'data-date="(\d{4}-\d{2}-\d{2})"[^>]*data-level="(\d)"[^>]*>.*?<tool-tip[^>]*>([^<]*)</tool-tip>',
        re.DOTALL,
    )
    matches = cell_pattern.findall(html_text)
    if not matches:
        # Simpler pattern without tooltip pairing
        raw_cells = re.findall(r'data-date="(\d{4}-\d{2}-\d{2})"[^>]*data-level="(\d)"', html_text)
        matches = [(d, lvl, "") for d, lvl in raw_cells]

    flat_days: list[dict[str, Any]] = []
    for dt_str, lvl_str, tip in sorted(matches, key=lambda x: x[0]):
        cnt_match = re.search(r"(\d+)\s+contribution", tip)
        if cnt_match:
            cnt = int(cnt_match.group(1))
        else:
            lvl_num = int(lvl_str)
            cnt = 1 if lvl_num > 0 else 0
        flat_days.append({"date": dt_str, "count": cnt, "level": int(lvl_str)})

    # Group flat days into 7-day weeks aligned to Sunday
    weeks_out: list[list[dict[str, Any]]] = []
    current_week: list[dict[str, Any]] = []
    for day in flat_days:
        weekday = (datetime.strptime(day["date"], "%Y-%m-%d").weekday() + 1) % 7
        if weekday == 0 and current_week:
            weeks_out.append(current_week)
            current_week = []
        current_week.append(day)
    if current_week:
        weeks_out.append(current_week)

    # Fetch public repository summary via GitHub REST API
    repos_resp = requests.get(
        f"https://api.github.com/users/{username}/repos?per_page=100&type=owner",
        headers={"User-Agent": f"{username}-profile-updater"},
        timeout=20,
    )
    repos_resp.raise_for_status()
    repos = [r for r in repos_resp.json() if not r.get("fork")]

    lang_counts: Counter[str] = Counter()
    total_stars = 0
    for repo in repos:
        total_stars += int(repo.get("stargazers_count", 0))
        if repo.get("language"):
            lang_counts[repo["language"]] += 1

    active_days, longest_streak, current_streak, best_day = compute_streaks(flat_days)
    if total_contributions == 0:
        total_contributions = sum(d["count"] for d in flat_days)

    return {
        "username": username,
        "source": "github_public_html",
        "fetchedAt": datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"),
        "totalContributions": total_contributions,
        "activeDays": active_days,
        "longestStreak": longest_streak,
        "currentStreak": current_streak,
        "bestDay": best_day,
        "publicRepos": len(repos),
        "totalStars": total_stars,
        "topLanguages": [
            {"name": name, "count": count} for name, count in lang_counts.most_common(5)
        ],
        "weeks": weeks_out,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Fetch real GitHub contribution and repo data.")
    parser.add_argument("--username", default="sathwiktumma18", help="GitHub username.")
    parser.add_argument("--output", default="data/contributions.json", help="Output JSON file.")
    args = parser.parse_args()

    token = os.environ.get("GITHUB_TOKEN", "").strip()
    if token:
        data = fetch_via_graphql(args.username, token)
    else:
        data = fetch_via_public_fallback(args.username)

    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(data, indent=2), encoding="utf-8")
    print(
        f"Saved {args.output}: {data['totalContributions']} contributions, "
        f"{data['publicRepos']} repos (source={data['source']})"
    )


if __name__ == "__main__":
    main()
