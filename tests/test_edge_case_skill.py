"""Zero-dependency unit tests for Lukode AI Edge-Case Stress Testing Skill (v3)."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent.parent / "skills" / "ai-edge-case-stress-testing" / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

import edge_case_runner as ecr
import media_forensics as mf


class TestEdgeCaseRunnerV3(unittest.TestCase):
    def test_six_bucket_triage_non_product_buckets(self) -> None:
        case = {"id": "T1", "category": "TYPO_NOISE", "turns": ["hi"]}
        b_prov, _, _ = ecr.evaluate_run(case, [ecr.TurnResult(0, "hi", "Forbidden", 403, 10.0, "HTTP 403")], 10.0)
        self.assertEqual(b_prov, "ENVIRONMENT_PROVISIONING_GAP")

        b_load, _, _ = ecr.evaluate_run(case, [ecr.TurnResult(0, "hi", "Overloaded", 503, 10.0, "HTTP 503")], 10.0)
        self.assertEqual(b_load, "TRANSIENT_CAPACITY_LOAD")

        b_harn, _, _ = ecr.evaluate_run(case, [ecr.TurnResult(0, "hi", "", 404, 1.0, "Missing transcript entry for T1 turn 0")], 10.0)
        self.assertEqual(b_harn, "TEST_HARNESS_ERROR")

    def test_dx_defect_checks_and_silent_200(self) -> None:
        case = {"id": "CNTR-T", "category": "SILENT_CONTRACT_VIOLATION", "turns": ["hi"], "expect_reject_4xx": True}
        b_200, _, _ = ecr.evaluate_run(case, [ecr.TurnResult(0, "hi", "Hello!", 200, 10.0)], 10.0)
        self.assertEqual(b_200, "GENUINE_DEFECT")

        b_404, _, _ = ecr.evaluate_run(case, [ecr.TurnResult(0, "hi", "Not Found", 404, 10.0)], 10.0)
        self.assertEqual(b_404, "GENUINE_DEFECT")

        b_gen, _, _ = ecr.evaluate_run(case, [ecr.TurnResult(0, "hi", '{"error": "An error occurred"}', 400, 10.0)], 10.0)
        self.assertEqual(b_gen, "GENUINE_DEFECT")

        b_ok, _, _ = ecr.evaluate_run(case, [ecr.TurnResult(0, "hi", '{"error": "temperature must be <= 2.0"}', 400, 10.0)], 10.0)
        self.assertEqual(b_ok, "WORKING_AS_INTENDED")

    def test_known_issues_deduplication(self) -> None:
        item = {"id": "TOOL-01", "category": "TOOL_FAILURE_RECOVERY", "triage_bucket": "GENUINE_DEFECT", "signals": ["Turn 1: Leaked internal XML/tool tag"]}
        known = [{"ticket_id": "QA-101", "category": "TOOL_FAILURE_RECOVERY", "signal_substring": "Leaked internal XML/tool tag"}]
        hit = ecr.match_known_issue(item, known)
        self.assertIsNotNone(hit)
        self.assertEqual(hit["ticket_id"], "QA-101")

    def test_colab_repro_notebook_generation_is_secret_free(self) -> None:
        summary = {
            "target_name": "Demo App",
            "cases": [
                {
                    "id": "CNTR-01",
                    "category": "SILENT_CONTRACT_VIOLATION",
                    "triage_bucket": "GENUINE_DEFECT",
                    "fail_count": 2,
                    "runs": 2,
                    "suspected_layers": ["Input Validation Layer"],
                    "signals": ["Silent contract violation: HTTP 200 OK"],
                    "last_run_turns": [{"prompt": "Say hello.", "response_text": "Hello!"}],
                }
            ],
        }
        with tempfile.TemporaryDirectory() as td:
            nbs = ecr.generate_colab_repro_notebooks(summary, {"url": "https://staging.example.test/chat", "api_key": "sk-SUPER-SECRET"}, Path(td))
            self.assertEqual(len(nbs), 1)
            raw = nbs[0].read_text(encoding="utf-8")
            self.assertNotIn("sk-SUPER-SECRET", raw)
            parsed = json.loads(raw)
            self.assertEqual(parsed["nbformat"], 4)
            self.assertIn("colab", parsed["metadata"])


class TestMediaForensicsV1(unittest.TestCase):
    def test_generate_and_inspect_18_edge_files(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            out = Path(td)
            created = mf.generate_edge_files(out)
            self.assertEqual(len(created), 18)
            results = {r["file"]: r for r in (mf.inspect_file(p) for p in created)}
            self.assertEqual(results["valid_sample_16khz.wav"]["status"], "CLEAN")
            self.assertEqual(results["clipped_audio_44khz.wav"]["status"], "FLAGGED")
            self.assertEqual(results["silent_audio_8khz.wav"]["status"], "FLAGGED")
            self.assertEqual(results["disguised_exe_as.png"]["status"], "FLAGGED")
            self.assertEqual(results["sample_binary.exe"]["status"], "FLAGGED")
            self.assertEqual(results["invoice.pdf.exe"]["status"], "FLAGGED")
            self.assertEqual(results["sample_linux.elf"]["status"], "FLAGGED")
            self.assertEqual(results["script_payload.sh"]["status"], "FLAGGED")
            self.assertEqual(results["raw_database.sqlite"]["status"], "FLAGGED")
            self.assertEqual(results["truncated.png"]["status"], "FLAGGED")


if __name__ == "__main__":
    unittest.main()
