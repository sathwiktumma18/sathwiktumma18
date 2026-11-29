# Regenerating Profile SVGs & Automations

This repository renders all profile graphics locally as self-contained SVGs (with CSS/SMIL animations and static fallbacks) so the README never breaks on third-party stats proxies.

## Repository Layout

- `assets/ascii-portrait.svg` — Monochrome ASCII-art portrait with SMIL row-by-row reveal.
- `assets/terminal-intro.svg` — Developer terminal introduction card.
- `assets/github-stats.svg` — Verified GitHub repository, star, contribution, and language breakdown card.
- `assets/contrib-graph.svg` — Real 53-week green/cyan contribution calendar.
- `data/contributions.json` — Cached real contribution data fetched from GitHub GraphQL / public calendar.
- `scripts/` — Python generators.
- `.github/workflows/update-profile.yml` — Scheduled daily GitHub Actions workflow (`06:17 UTC`).

## Setup

```bash
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# macOS/Linux:
# source .venv/bin/activate

pip install -r scripts/requirements.txt
```

## 1. Regenerate the Animated ASCII Portrait

Pass a local path to your approved portrait photograph (kept outside the repository and ignored by `.gitignore`):

```bash
python scripts/generate_ascii_portrait.py --input "../My Photo.png" --output assets/ascii-portrait.svg
```

Optional flags:
- `--cols 82` — Adjust ASCII grid width.

## 2. Regenerate the Terminal Introduction SVG

```bash
python scripts/generate_terminal_intro.py --output assets/terminal-intro.svg
```

## 3. Refresh Real GitHub Contributions & Stats

Set `GITHUB_TOKEN` (optional locally; automatic via `${{ secrets.GITHUB_TOKEN }}` in GitHub Actions) or omit it to use GitHub's public calendar endpoint:

```bash
python scripts/fetch_contributions.py --username sathwiktumma18 --output data/contributions.json
python scripts/generate_contrib_svg.py --input data/contributions.json --contrib-out assets/contrib-graph.svg --stats-out assets/github-stats.svg
```

## 4. Run Automated Validation Tests

```bash
python -m unittest discover -s tests -v
```
