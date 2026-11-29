"""Generate an original animated terminal introduction SVG for Sathwik Tumma."""

from __future__ import annotations

import argparse
from html import escape
from pathlib import Path


def build_terminal_intro_svg(output_path: Path) -> None:
    """Render an animated developer terminal profile card compatible with GitHub README."""
    width = 500
    height = 396

    rows = [
        ("NAME", "Sathwik Tumma", "#e6edf3", True),
        ("ROLE", "Creative Developer · Full-Stack · AI Explorer", "#39c5cf", False),
        ("FOCUS", "Web Apps · UI/UX · 3D Web · AI/ML · Analytics", "#e6edf3", False),
        ("LOCALE", "Vijayawada, Andhra Pradesh, India", "#8b949e", False),
        ("CORE", "Python · TypeScript · React · Next.js · FastAPI", "#3fb950", False),
        ("VISUAL", "Three.js · Framer Motion · Tailwind · Power BI", "#e6edf3", False),
        ("BOTS", "AI Agents · Workflow Automation · WhatsApp/TG", "#39c5cf", False),
        ("SITE", "sathwiktumma.vercel.app", "#3fb950", False),
        ("GITHUB", "github.com/sathwiktumma18", "#8b949e", False),
    ]

    styles = []
    line_nodes = []
    y_start = 104
    row_gap = 24

    for idx, (key, value, val_color, is_bold) in enumerate(rows):
        y = y_start + idx * row_gap
        delay = round(0.25 + idx * 0.14, 2)
        weight = "700" if is_bold else "500"
        styles.append(
            f".l{idx} {{ animation: typeReveal 0.45s cubic-bezier(0.22,1,0.36,1) {delay}s both; }}"
        )
        line_nodes.append(
            f'<g class="l{idx}">'
            f'<text x="24" y="{y}" fill="#3fb950" font-weight="700">{escape(key)}</text>'
            f'<text x="98" y="{y}" fill="#484f58">:</text>'
            f'<text x="114" y="{y}" fill="{val_color}" font-weight="{weight}">{escape(value)}</text>'
            f"</g>"
        )

    prompt_y = y_start + len(rows) * row_gap + 14

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img" aria-label="Sathwik Tumma Terminal Profile Introduction">
  <title>Sathwik Tumma — Terminal Introduction</title>
  <style>
    @keyframes typeReveal {{
      0% {{ opacity: 0; transform: translateX(-8px); }}
      100% {{ opacity: 1; transform: translateX(0); }}
    }}
    @keyframes cursorBlink {{
      0%, 49% {{ opacity: 1; }}
      50%, 100% {{ opacity: 0; }}
    }}
    .cmd {{ animation: typeReveal 0.4s ease-out 0.1s both; }}
    .cursor {{ animation: cursorBlink 1.05s steps(1, end) infinite; }}
    {' '.join(styles)}
    @media (prefers-reduced-motion: reduce) {{
      .cmd, .cursor, .l0, .l1, .l2, .l3, .l4, .l5, .l6, .l7, .l8 {{ animation: none; opacity: 1; transform: none; }}
    }}
  </style>

  <rect x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" rx="12" fill="#0d1117" stroke="#30363d" />

  <!-- Terminal Header -->
  <path d="M1 12.5 A11.5 11.5 0 0 1 12.5 1 H{width - 12.5} A11.5 11.5 0 0 1 {width - 1} 12.5 V28 H1 Z" fill="#161b22" />
  <line x1="1" y1="28" x2="{width - 1}" y2="28" stroke="#30363d" stroke-width="1" />
  <circle cx="18" cy="14.5" r="4.5" fill="#ff5f56" />
  <circle cx="33" cy="14.5" r="4.5" fill="#ffbd2e" />
  <circle cx="48" cy="14.5" r="4.5" fill="#27c93f" />
  <text x="{width / 2}" y="18" text-anchor="middle" fill="#8b949e" font-family="ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace" font-size="11">sathwik@vijayawada: ~/whoami</text>

  <g font-family="ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace" font-size="12.5">
    <!-- Command Line -->
    <g class="cmd">
      <text x="24" y="64" fill="#3fb950" font-weight="700">sathwik@dev</text>
      <text x="110" y="64" fill="#8b949e">:~$</text>
      <text x="140" y="64" fill="#e6edf3">neofetch --profile --live</text>
    </g>
    <line x1="24" y1="78" x2="{width - 24}" y2="78" stroke="#21262d" stroke-width="1" />

    <!-- Profile Key-Value Rows -->
    {''.join(line_nodes)}

    <!-- Interactive Prompt + Blinking Cursor -->
    <text x="24" y="{prompt_y}" fill="#3fb950" font-weight="700">sathwik@dev</text>
    <text x="110" y="{prompt_y}" fill="#8b949e">:~$</text>
    <text x="140" y="{prompt_y}" fill="#8b949e">open to full-time, freelance &amp; OSS</text>
    <rect class="cursor" x="404" y="{prompt_y - 11}" width="8" height="14" rx="1.5" fill="#39c5cf" />
  </g>
</svg>
"""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(svg, encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate animated terminal intro SVG.")
    parser.add_argument("--output", default="assets/terminal-intro.svg", help="Output SVG path.")
    args = parser.parse_args()
    build_terminal_intro_svg(Path(args.output))
    print(f"Generated terminal intro SVG: {args.output}")


if __name__ == "__main__":
    main()
