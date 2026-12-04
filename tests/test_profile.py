import importlib.util
import os
import pathlib
import re
import tempfile
import unittest
import xml.etree.ElementTree as ET
from unittest.mock import patch

ROOT = pathlib.Path(__file__).resolve().parents[1]

class ProfileTests(unittest.TestCase):
    def test_static_assets(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        paths = re.findall(r'src="(assets/[^"]+)"', readme)
        self.assertEqual(len(paths), 8)
        for path in paths:
            root = ET.parse(ROOT / path).getroot()
            self.assertEqual(root.tag, "{http://www.w3.org/2000/svg}svg")
            for node in root.iter():
                self.assertNotIn(node.tag.split("}")[-1], {"script", "foreignObject"})
                self.assertFalse(any(k.lower().startswith("on") for k in node.attrib))

    def test_mocked_analytics(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {"OUTPUT_DIR": tmp, "GITHUB_TOKEN": "mock"}):
            spec = importlib.util.spec_from_file_location("stats", ROOT / "scripts/generate_stats.py")
            stats = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(stats)
            fixture = {"data":{"user":{"contributionsCollection":{"totalCommitContributions":3,"totalPullRequestContributions":1,"contributionCalendar":{"totalContributions":4,"weeks":[{"contributionDays":[{"date":"2026-12-01","contributionCount":4}]}]}},"repositories":{"nodes":[]}}}}
            with patch.object(stats, "request", return_value=fixture):
                stats.github()
            lc = {"data":{"matchedUser":{"profile":{"ranking":123},"submitStatsGlobal":{"acSubmissionNum":[{"difficulty":n,"count":v} for n,v in [("All",10),("Easy",4),("Medium",5),("Hard",1)]]},"userCalendar":{}}}}
            with patch.object(stats, "request", return_value=lc):
                stats.leetcode()
            for name in ("github-stats.svg","contribution-3d.svg","leetcode-stats.svg"):
                ET.parse(pathlib.Path(tmp)/name)
            self.assertIn("Submission activity unavailable",(pathlib.Path(tmp)/"leetcode-stats.svg").read_text())
            previous = (pathlib.Path(tmp)/"github-stats.svg").read_bytes()
            with patch.object(stats,"request",side_effect=OSError("offline")):
                with self.assertRaises(OSError):
                    stats.github()
            self.assertEqual(previous,(pathlib.Path(tmp)/"github-stats.svg").read_bytes())

if __name__ == "__main__":
    unittest.main()
