"""Pre-score weights, local bands, and the matching constants in the page."""

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import scoring


class ScoreEvidenceTest(unittest.TestCase):
    def test_complete_package_scores_100(self):
        evidence = {
            "contract": True,
            "tests": True,
            "frontend": True,
            "deployment_steps": True,
            "screenshots_or_logs": True,
        }
        self.assertEqual(scoring.score_evidence(evidence), 100)
        self.assertEqual(scoring.local_band(100), ("accepted", 10000))

    def test_missing_tests_scores_80(self):
        evidence = {
            "contract": True,
            "tests": False,
            "frontend": True,
            "deployment_steps": True,
            "screenshots_or_logs": True,
        }
        self.assertEqual(scoring.score_evidence(evidence), 80)
        self.assertEqual(scoring.local_band(80), ("revision", 5000))

    def test_contract_only_scores_25(self):
        evidence = {
            "contract": True,
            "tests": False,
            "frontend": False,
            "deployment_steps": False,
            "screenshots_or_logs": False,
        }
        self.assertEqual(scoring.score_evidence(evidence), 25)
        self.assertEqual(scoring.local_band(25), ("rejected", 0))

    def test_empty_evidence_scores_0(self):
        self.assertEqual(scoring.score_evidence({}), 0)
        self.assertEqual(scoring.local_band(0), ("rejected", 0))

    def test_unknown_fields_do_not_add_points(self):
        self.assertEqual(scoring.score_evidence({"contract": True, "notes": "long note"}), 25)

    def test_weights_sum_to_100(self):
        self.assertEqual(sum(scoring.WEIGHTS.values()), 100)

    def test_local_band_boundaries(self):
        self.assertEqual(scoring.local_band(85)[0], "accepted")
        self.assertEqual(scoring.local_band(84)[0], "revision")
        self.assertEqual(scoring.local_band(65)[0], "revision")
        self.assertEqual(scoring.local_band(64)[0], "disputed")
        self.assertEqual(scoring.local_band(40)[0], "disputed")
        self.assertEqual(scoring.local_band(39)[0], "rejected")


class FrontendWeightTest(unittest.TestCase):
    def test_page_uses_the_same_weights_and_bands(self):
        html = (ROOT / "app" / "index.html").read_text(encoding="utf-8")
        for key, weight in scoring.WEIGHTS.items():
            self.assertIn(f"{key}: {weight}", html)
        for minimum, status, _release in scoring.BANDS:
            self.assertIn(f'[{minimum}, "{status}"]', html)
        self.assertIn("Validator status is decided in GenLayer Studio", html)
        self.assertNotIn("generated_at", html)
        self.assertIn("Copy constructor", html)
        self.assertIn("Copy submit_milestone", html)
        self.assertIn("/^-?\\d+$/", html)


class RepoSurfaceTest(unittest.TestCase):
    def test_form_notes_and_old_path_stay_out(self):
        self.assertFalse((ROOT / "00-先看我-上传说明.txt").exists())
        self.assertFalse((ROOT / "04-重新提交表单填写内容.txt").exists())
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertNotIn("cd 02-GenLayer-Agent-Milestone-Auditor", readme)
        self.assertIn("python3 -m unittest discover -s tests -v", readme)
        self.assertIn("does not run the contract inside GenVM", readme)


if __name__ == "__main__":
    unittest.main(verbosity=2)
