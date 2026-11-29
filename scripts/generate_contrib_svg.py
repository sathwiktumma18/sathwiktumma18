"""Render animated green/cyan GitHub contribution heatmap and verified stats SVGs."""

from __future__ import annotations

import argparse
import json
from datetime import datetime
from html import escape
from pathlib import Path
from typing import Any

# Dark terminal palette with green -> cyan progression
CONTRIB_PALETTE = [
    "#161b22",  # level 0: none
    "#0d3b46",  # level 1: deep teal
    "#0f6e6e",  # level 2: ocean cyan-green
    "#14b8a6",  # level 3: bright emerald-teal
    "#39d353",  # level 4: vibrant GitHub emerald
]

LANG_COLORS = {
    "TypeScript": "#39c5cf",
    "Python": "#3fb950",
    "JavaScript": "#2dd4bf",
    "HTML": "#22d3ee",
    "CSS": "#34d399",
    "Jupyter Notebook": "#06b6d4",
    "TeX": "#5eead4",
}

MONTH_NAMES = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def render_contrib_graph(data: dict[str, Any], output_path: Path) -> None:
    """Render the 53-week GitHub contribution heatmap with subtle diagonal wave animation."""
    weeks = data.get("weeks", [])
    width = 860
    height = 232

    cell_size = 11.5
    cell_gap = 3.2
    step = cell_size + cell_gap
    grid_x = 46
    grid_y = 66

    cells: list[str] = []
    col_css: list[str] = []
    month_labels: list[str] = []
    last_month = None

    for w_idx, week in enumerate(weeks[-53:]):
        x = round(grid_x + w_idx * step, 2)
        delay = round(0.12 + w_idx * 0.018, 3)
        col_css.append(f".c{w_idx} {{ animation: cellPop 0.38s ease-out {delay}s both; }}")

        if week:
            first_date = datetime.strptime(week[0]["date"], "%Y-%m-%d")
            if first_date.month != last_month and (w_idx > 0 or first_date.day <= 7):
                month_labels.append(
                    f'<text x="{x}" y="{grid_y - 10}" fill="#8b949e" font-size="10">{MONTH_NAMES[first_date.month - 1]}</text>'
                )
                last_month = first_date.month

        for day in week:
            weekday = (datetime.strptime(day["date"], "%Y-%m-%d").weekday() + 1) % 7
            y = round(grid_y + weekday * step, 2)
            lvl = min(4, max(0, int(day.get("level", 0))))
            fill = CONTRIB_PALETTE[lvl]
            stroke = "#39c5cf" if lvl >= 3 else "#21262d"
            stroke_op = "0.45" if lvl >= 3 else "0.7"
            title = escape(f"{day['date']}: {day['count']} contribution(s)")
            cells.append(
                f'<rect class="c{w_idx}" x="{x}" y="{y}" width="{cell_size}" height="{cell_size}" '
                f'rx="2.5" fill="{fill}" stroke="{stroke}" stroke-opacity="{stroke_op}" stroke-width="0.6">'
                f"<title>{title}</title></rect>"
            )

    day_labels = "".join(
        f'<text x="16" y="{round(grid_y + idx * step + 9.5, 2)}" fill="#8b949e" font-size="10">{label}</text>'
        for idx, label in ((1, "Mon"), (3, "Wed"), (5, "Fri"))
    )

    legend_boxes = "".join(
        f'<rect x="{704 + idx * 15}" y="191" width="11" height="11" rx="2.5" fill="{color}" stroke="#30363d" stroke-width="0.5" />'
        for idx, color in enumerate(CONTRIB_PALETTE)
    )

    total = int(data.get("totalContributions", 0))
    active_days = int(data.get("activeDays", 0))
    longest_streak = int(data.get("longestStreak", 0))
    best_day = data.get("bestDay")
    best_str = (
        f"Best: {best_day['count']} ({best_day['date']})"
        if best_day
        else "Peak active calendar"
    )
    footer_stats = (
        f"{total} contributions in the last year  ·  "
        f"{active_days} active days  ·  Longest streak: {longest_streak}d  ·  {best_str}"
    )

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img" aria-label="GitHub Contribution Graph for {escape(data.get('username', 'sathwiktumma18'))}">
  <title>GitHub Contribution Activity — {escape(footer_stats)}</title>
  <style>
    @keyframes cellPop {{
      0% {{ opacity: 0.12; transform: scale(0.75); transform-box: fill-box; transform-origin: center; }}
      100% {{ opacity: 1; transform: scale(1); transform-box: fill-box; transform-origin: center; }}
    }}
    {' '.join(col_css)}
    @media (prefers-reduced-motion: reduce) {{
      rect {{ animation: none !important; opacity: 1 !important; transform: none !important; }}
    }}
  </style>

  <rect x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" rx="12" fill="#0d1117" stroke="#30363d" />

  <!-- Header -->
  <path d="M1 12.5 A11.5 11.5 0 0 1 12.5 1 H{width - 12.5} A11.5 11.5 0 0 1 {width - 1} 12.5 V34 H1 Z" fill="#161b22" />
  <line x1="1" y1="34" x2="{width - 1}" y2="34" stroke="#30363d" stroke-width="1" />
  <circle cx="18" cy="17.5" r="4" fill="#3fb950" />
  <text x="32" y="21" fill="#e6edf3" font-family="ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace" font-size="11.5" font-weight="600">
    contributions.calendar — @{escape(data.get('username', 'sathwiktumma18'))}
  </text>
  <text x="{width - 18}" y="21" text-anchor="end" fill="#39c5cf" font-family="ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace" font-size="10.5">
    LIVE · GITHUB ACTIONS
  </text>

  <g font-family="ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace">
    {''.join(month_labels)}
    {day_labels}
    {''.join(cells)}

    <!-- Footer Stats & Legend -->
    <line x1="16" y1="178" x2="{width - 16}" y2="178" stroke="#21262d" stroke-width="1" />
    <text x="16" y="200" fill="#8b949e" font-size="10.5">{escape(footer_stats)}</text>
    <text x="670" y="200" fill="#8b949e" font-size="10">Less</text>
    {legend_boxes}
    <text x="784" y="200" fill="#8b949e" font-size="10">More</text>
  </g>
</svg>
"""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(svg, encoding="utf-8")


def render_github_stats(data: dict[str, Any], output_path: Path) -> None:
    """Render an authentic, zero-external-dependency GitHub stats summary SVG."""
    width = 860
    height = 176

    total_contribs = int(data.get("totalContributions", 0))
    public_repos = int(data.get("publicRepos", 0))
    total_stars = int(data.get("totalStars", 0))
    active_days = int(data.get("activeDays", 0))

    langs = data.get("topLanguages", [])[:5]
    total_lang_repos = max(sum(item["count"] for item in langs), 1)

    bar_x = 24
    bar_y = 114
    bar_w = width - 48
    cur_x = bar_x
    bar_segments: list[str] = []
    legend_items: list[str] = []

    for idx, item in enumerate(langs):
        pct = item["count"] / total_lang_repos
        seg_w = round(bar_w * pct, 2) if idx < len(langs) - 1 else round(bar_x + bar_w - cur_x, 2)
        color = LANG_COLORS.get(item["name"], "#39c5cf")
        bar_segments.append(
            f'<rect x="{cur_x}" y="{bar_y}" width="{max(seg_w - 2, 4)}" height="9" rx="2" fill="{color}" />'
        )
        cur_x = round(cur_x + seg_w, 2)

        lx = 24 + idx * 165
        pct_text = f"{round(pct * 100)}%"
        legend_items.append(
            f'<circle cx="{lx + 4}" cy="144" r="4" fill="{color}" />'
            f'<text x="{lx + 14}" y="148" fill="#e6edf3" font-size="11">{escape(item["name"])} '
            f'<tspan fill="#8b949e">({pct_text})</tspan></text>'
        )

    metrics = [
        ("TOTAL CONTRIBUTIONS (1Y)", str(total_contribs), "#3fb950"),
        ("PUBLIC REPOSITORIES", str(public_repos), "#39c5cf"),
        ("REPOSITORY STARS", str(total_stars), "#e6edf3"),
        ("ACTIVE CODING DAYS", str(active_days), "#3fb950"),
    ]

    metric_blocks = []
    col_w = (width - 48) / 4
    for idx, (label, val, color) in enumerate(metrics):
        mx = round(24 + idx * col_w, 2)
        metric_blocks.append(
            f'<g class="m{idx}">'
            f'<text x="{mx}" y="58" fill="#8b949e" font-size="10">{escape(label)}</text>'
            f'<text x="{mx}" y="86" fill="{color}" font-size="24" font-weight="700">{escape(val)}</text>'
            f"</g>"
        )

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img" aria-label="GitHub Verified Statistics Summary">
  <title>GitHub Statistics — {escape(data.get('username', 'sathwiktumma18'))}</title>
  <style>
    @keyframes fadeSlide {{
      0% {{ opacity: 0; transform: translateY(6px); }}
      100% {{ opacity: 1; transform: translateY(0); }}
    }}
    .m0 {{ animation: fadeSlide 0.4s ease-out 0.1s both; }}
    .m1 {{ animation: fadeSlide 0.4s ease-out 0.2s both; }}
    .m2 {{ animation: fadeSlide 0.4s ease-out 0.3s both; }}
    .m3 {{ animation: fadeSlide 0.4s ease-out 0.4s both; }}
    @media (prefers-reduced-motion: reduce) {{
      .m0, .m1, .m2, .m3 {{ animation: none; opacity: 1; transform: none; }}
    }}
  </style>

  <rect x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" rx="12" fill="#0d1117" stroke="#30363d" />
  <g font-family="ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace">
    <text x="24" y="29" fill="#39c5cf" font-size="11.5" font-weight="600">
      github.metrics — verified live telemetry
    </text>
    <text x="{width - 24}" y="29" text-anchor="end" fill="#8b949e" font-size="10.5">
      @{escape(data.get('username', 'sathwiktumma18'))}
    </text>
    <line x1="24" y1="38" x2="{width - 24}" y2="38" stroke="#21262d" stroke-width="1" />

    {''.join(metric_blocks)}

    <!-- Top Languages Breakdown -->
    {''.join(bar_segments)}
    {''.join(legend_items)}
  </g>
</svg>
"""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(svg, encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Render GitHub contribution and stats SVGs.")
    parser.add_argument("--input", default="data/contributions.json", help="Input JSON path.")
    parser.add_argument("--contrib-out", default="assets/contrib-graph.svg", help="Contribution SVG output.")
    parser.add_argument("--stats-out", default="assets/github-stats.svg", help="GitHub stats SVG output.")
    args = parser.parse_args()

    data = json.loads(Path(args.input).read_text(encoding="utf-8"))
    render_contrib_graph(data, Path(args.contrib_out))
    render_github_stats(data, Path(args.stats_out))
    print(f"Generated {args.contrib_out} and {args.stats_out}")


if __name__ == "__main__":
    main()
