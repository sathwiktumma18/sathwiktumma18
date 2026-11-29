"""Convert an approved portrait image into a monochrome animated ASCII-art SVG."""

from __future__ import annotations

import argparse
from collections import deque
from html import escape
from pathlib import Path
from typing import Tuple

import numpy as np
from PIL import Image, ImageFilter, ImageOps

# Clean classic 10-step ASCII ramp reads noticeably crisper at small font sizes
ASCII_RAMP = " .:-=+*#%@"

DEFAULT_COLS = 82
CHAR_ASPECT = 0.54


def detect_background_mask(rgb: np.ndarray, threshold: int = 228) -> np.ndarray:
    """Flood-fill from image borders to isolate uniform bright studio backdrop."""
    h, w, _ = rgb.shape
    bright = np.all(rgb >= threshold, axis=2)
    bg_mask = np.zeros((h, w), dtype=bool)
    queue: deque[Tuple[int, int]] = deque()

    for x in range(w):
        if bright[0, x]:
            bg_mask[0, x] = True
            queue.append((0, x))
        if bright[h - 1, x] and not bg_mask[h - 1, x]:
            bg_mask[h - 1, x] = True
            queue.append((h - 1, x))
    for y in range(h):
        if bright[y, 0] and not bg_mask[y, 0]:
            bg_mask[y, 0] = True
            queue.append((y, 0))
        if bright[y, w - 1] and not bg_mask[y, w - 1]:
            bg_mask[y, w - 1] = True
            queue.append((y, w - 1))

    while queue:
        cy, cx = queue.popleft()
        for ny, nx in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)):
            if 0 <= ny < h and 0 <= nx < w and not bg_mask[ny, nx] and bright[ny, nx]:
                bg_mask[ny, nx] = True
                queue.append((ny, nx))

    return bg_mask


def crop_to_subject(img: Image.Image, bg_mask: np.ndarray) -> Tuple[Image.Image, np.ndarray]:
    """Frame head and upper shoulders with balanced proportions."""
    fg_points = np.argwhere(~bg_mask)
    if fg_points.size == 0:
        return img, bg_mask

    y_min, x_min = fg_points.min(axis=0)
    y_max, x_max = fg_points.max(axis=0)
    h, w = bg_mask.shape

    pad_x = int((x_max - x_min) * 0.06)
    pad_top = int((y_max - y_min) * 0.05)

    left = max(0, x_min - pad_x)
    right = min(w, x_max + pad_x)
    top = max(0, y_min - pad_top)
    bottom = min(h, y_max)

    return img.crop((left, top, right, bottom)), bg_mask[top:bottom, left:right]


def build_ascii_grid(image_path: Path, cols: int = DEFAULT_COLS) -> list[str]:
    """Convert portrait using foreground-only normalized local contrast (zero backdrop halo)."""
    raw = Image.open(image_path).convert("RGB")
    rgb_full = np.asarray(raw)
    bg_mask_full = detect_background_mask(rgb_full)

    cropped_rgb, fg_bg_mask = crop_to_subject(raw, bg_mask_full)
    w, h = cropped_rgb.size
    rows = max(24, min(56, int(cols * (h / w) * CHAR_ASPECT)))

    fg_full = (~fg_bg_mask).astype(np.float32)
    gray_full = np.asarray(ImageOps.autocontrast(cropped_rgb.convert("L"), cutoff=1), dtype=np.float32)

    # Normalized Gaussian convolution strictly within foreground pixels avoids white rim halos
    blur_radius = max(8, w // 22)
    num_blur = np.asarray(
        Image.fromarray((gray_full * fg_full).astype(np.uint8)).filter(
            ImageFilter.GaussianBlur(radius=blur_radius)
        ),
        dtype=np.float32,
    )
    den_blur = np.asarray(
        Image.fromarray((fg_full * 255.0).astype(np.uint8)).filter(
            ImageFilter.GaussianBlur(radius=blur_radius)
        ),
        dtype=np.float32,
    ) / 255.0
    local_mean_full = num_blur / np.maximum(den_blur, 1e-3)

    grid_gray = np.asarray(
        Image.fromarray(gray_full).resize((cols, rows), Image.Resampling.LANCZOS), dtype=np.float32
    )
    grid_local = np.asarray(
        Image.fromarray(local_mean_full).resize((cols, rows), Image.Resampling.BILINEAR),
        dtype=np.float32,
    )
    mask_grid = np.asarray(
        Image.fromarray((fg_full * 255).astype(np.uint8)).resize((cols, rows), Image.Resampling.BILINEAR),
        dtype=np.float32,
    )
    fg_mask = mask_grid > 195

    fg_vals = grid_gray[fg_mask]
    if fg_vals.size > 0:
        lo, hi = np.percentile(fg_vals, (4, 97))
        span = max(hi - lo, 1.0)
        global_norm = np.clip((grid_gray - lo) / span, 0.0, 1.0)
    else:
        global_norm = grid_gray / 255.0

    local_detail = (grid_gray - grid_local) / 48.0
    combined = np.clip(global_norm * 0.78 + 0.12 + local_detail * 0.55, 0.08, 0.98)

    ramp_len = len(ASCII_RAMP) - 1
    lines: list[str] = []
    for r in range(rows):
        row_chars = []
        for c in range(cols):
            if not fg_mask[r, c]:
                row_chars.append(" ")
            else:
                idx = min(ramp_len, max(1, int(round(combined[r, c] * ramp_len))))
                row_chars.append(ASCII_RAMP[idx])
        lines.append("".join(row_chars))

    return lines


def render_ascii_svg(lines: list[str], output_path: Path, title: str = "Sathwik Tumma ASCII Portrait") -> None:
    """Write a monochrome ASCII portrait SVG with SMIL row reveal and clean static fallback."""
    rows = len(lines)
    cols = max((len(line) for line in lines), default=DEFAULT_COLS)

    font_size = 5.9
    line_height = 6.3
    pad_x = 18
    pad_top = 34

    width = 350
    height = 396

    clip_defs: list[str] = []
    fallback_rows: list[str] = []
    animated_rows: list[str] = []

    row_step = 0.025
    wipe_dur = 0.12

    for idx, line in enumerate(lines):
        y = round(pad_top + (idx + 1) * line_height, 2)
        rect_y = round(pad_top + idx * line_height + 0.8, 2)
        delay = round(0.12 + idx * row_step, 3)
        safe_line = escape(line)

        clip_defs.append(
            f'<clipPath id="r{idx}">'
            f'<rect x="{pad_x}" y="{rect_y}" width="0" height="{round(line_height + 1.1, 2)}">'
            f'<animate attributeName="width" from="0" to="{width - pad_x}" dur="{wipe_dur}s" begin="{delay}s" fill="freeze" />'
            f"</rect></clipPath>"
        )

        fallback_rows.append(
            f'<text x="{pad_x}" y="{y}" xml:space="preserve">{safe_line}</text>'
        )
        animated_rows.append(
            f'<text x="{pad_x}" y="{y}" clip-path="url(#r{idx})" xml:space="preserve">{safe_line}</text>'
        )

    total_reveal = round(0.12 + rows * row_step + wipe_dur, 2)
    sweep_top = pad_top
    sweep_bottom = round(pad_top + rows * line_height)

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img" aria-label="{escape(title)}">
  <title>{escape(title)}</title>
  <defs>
    <clipPath id="frame-clip">
      <rect x="1" y="1" width="{width - 2}" height="{height - 2}" rx="12" />
    </clipPath>
    {''.join(clip_defs)}
  </defs>

  <g clip-path="url(#frame-clip)">
    <rect width="{width}" height="{height}" rx="12" fill="#0d1117" />

    <!-- Terminal Title Bar -->
    <rect width="{width}" height="24" fill="#161b22" />
    <line x1="0" y1="24" x2="{width}" y2="24" stroke="#30363d" stroke-width="1" />
    <circle cx="16" cy="12" r="4" fill="#ff5f56" />
    <circle cx="30" cy="12" r="4" fill="#ffbd2e" />
    <circle cx="44" cy="12" r="4" fill="#27c93f" />
    <text x="{width / 2}" y="15.5" text-anchor="middle" fill="#8b949e" font-family="ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace" font-size="9.5">portrait.ascii — {cols}x{rows}</text>

    <!-- Visible Base Layer (ensures immediate legibility + static fallback) -->
    <g fill="#9ca3af" opacity="0.65" font-family="ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace" font-size="{font_size}" letter-spacing="0.06">
      {''.join(fallback_rows)}
    </g>

    <!-- Animated Crisp Monochrome Reveal Layer -->
    <g fill="#f0f6fc" font-family="ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace" font-size="{font_size}" letter-spacing="0.06">
      {''.join(animated_rows)}
    </g>

    <!-- Scanning Terminal Line Cursor -->
    <line x1="{pad_x}" y1="{sweep_top}" x2="{width - pad_x}" y2="{sweep_top}" stroke="#39c5cf" stroke-width="1.3" opacity="0">
      <animate attributeName="opacity" values="0;0.9;0.9;0" keyTimes="0;0.05;0.92;1" dur="{total_reveal}s" begin="0.1s" fill="freeze" />
      <animate attributeName="y1" from="{sweep_top}" to="{sweep_bottom}" dur="{total_reveal}s" begin="0.1s" fill="freeze" />
      <animate attributeName="y2" from="{sweep_top}" to="{sweep_bottom}" dur="{total_reveal}s" begin="0.1s" fill="freeze" />
    </line>
  </g>

  <rect x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" rx="12" fill="none" stroke="#30363d" stroke-width="1" />
</svg>
"""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(svg, encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate monochrome animated ASCII portrait SVG.")
    parser.add_argument("--input", required=True, help="Path to approved source portrait image (kept outside repo).")
    parser.add_argument("--output", default="assets/ascii-portrait.svg", help="Output SVG path.")
    parser.add_argument("--cols", type=int, default=DEFAULT_COLS, help="Character grid width.")
    args = parser.parse_args()

    lines = build_ascii_grid(Path(args.input), cols=args.cols)
    render_ascii_svg(lines, Path(args.output))
    print(f"Generated ASCII portrait SVG: {args.output} ({len(lines)} rows x {args.cols} cols)")


if __name__ == "__main__":
    main()
