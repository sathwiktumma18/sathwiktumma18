"""Validation and unit tests for the GitHub profile README and SVG generators."""

from __future__ import annotations

import json
import re
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"


class ProfileAssetsTests(unittest.TestCase):
    def test_svgs_exist_are_valid_xml_and_sanitized(self) -> None:
        expected = [
            "ascii-portrait.svg",
            "terminal-intro.svg",
            "contrib-graph.svg",
            "github-stats.svg",
        ]
        for filename in expected:
            path = ASSETS / filename
            self.assertTrue(path.exists(), f"Missing generated SVG: {path}")
            content = path.read_text(encoding="utf-8")
            self.assertNotIn("<script", content.lower(), f"Disallowed script tag in {filename}")
            self.assertNotIn("<iframe", content.lower(), f"Disallowed iframe tag in {filename}")

            root = ET.fromstring(content)
            self.assertTrue(root.tag.endswith("svg"), f"Root tag is not <svg> in {filename}")
            self.assertIn("viewBox", root.attrib, f"Missing viewBox on {filename}")
            self.assertLess(path.stat().st_size, 250_000, f"SVG too large: {filename}")

    def test_contributions_json_contains_real_calendar_structure(self) -> None:
        data_path = ROOT / "data" / "contributions.json"
        self.assertTrue(data_path.exists())
        data = json.loads(data_path.read_text(encoding="utf-8"))

        self.assertEqual(data["username"], "sathwiktumma18")
        self.assertGreaterEqual(data["totalContributions"], 0)
        self.assertGreaterEqual(len(data["weeks"]), 52)
        for week in data["weeks"]:
            for day in week:
                self.assertRegex(day["date"], r"^\d{4}-\d{2}-\d{2}$")
                self.assertGreaterEqual(day["count"], 0)

    def test_readme_references_exist_and_no_disallowed_tags(self) -> None:
        readme_path = ROOT / "README.md"
        self.assertTrue(readme_path.exists())
        readme = readme_path.read_text(encoding="utf-8")

        self.assertNotIn("<script", readme.lower())
        self.assertNotIn("<iframe", readme.lower())

        local_refs = re.findall(r'(?:src|href)="(\./[^"]+)"', readme)
        self.assertGreaterEqual(len(local_refs), 4)
        for ref in local_refs:
            resolved = ROOT / ref.removeprefix("./")
            self.assertTrue(resolved.exists(), f"Broken local README reference: {ref}")


if __name__ == "__main__":
    unittest.main()
