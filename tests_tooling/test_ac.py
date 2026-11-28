"""Fail-closed checks for the after-change harness; run with unittest."""
import contextlib
import importlib.util
import io
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

SPEC = importlib.util.spec_from_file_location("ac", Path(__file__).resolve().parents[1] / "after_change/ac.py")
ac = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(ac)

PASS_XML = '<testsuite><testcase classname="suite" name="test_ok" /></testsuite>'
FAIL_XML = '<testsuite><testcase classname="suite" name="test_bad"><failure /></testcase></testsuite>'


class GateTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.addCleanup(patch.stopall)
        patch.object(ac, "WORK", self.root / "work").start()
        patch.object(ac, "RESULTS", self.root / "results").start()
        self.run = ac.Run("probe")
        self.run.dir.mkdir(parents=True)
        self.args = SimpleNamespace(label="probe", strict=True)
        self.identity = {"base_tree": "base", "head_tree": "head", "tests_sha256": "tests"}

    def result(self, xml, rc):
        path = self.root / "junit.xml"
        if xml is not None:
            path.write_text(xml, encoding="utf-8")
        return ac.test_result(path, rc)[1]

    def test_missing_report_is_error_even_exit_zero(self):
        self.assertEqual(self.result(None, 0)["status"], "error")

    def test_pytest_failure_is_not_infrastructure_error(self):
        self.assertEqual(self.result(FAIL_XML, 1)["status"], "fail")

    def test_interrupted_run_cannot_pass_with_partial_xml(self):
        self.assertEqual(self.result(PASS_XML, 2)["status"], "error")

    def test_internal_error_cannot_be_test_failure(self):
        self.assertEqual(self.result(FAIL_XML, 3)["status"], "error")

    def test_empty_and_all_skipped_are_errors(self):
        for xml in ('<testsuite/>', '<testsuite><testcase name="skip"><skipped/></testcase></testsuite>'):
            with self.subTest(xml=xml):
                self.assertEqual(self.result(xml, 0)["status"], "error")

    def test_collection_error_is_not_success(self):
        self.assertEqual(self.result('<testsuite><testcase name="collect"><error/></testcase></testsuite>', 1)["status"], "error")

    def test_malformed_xml_is_error(self):
        self.assertEqual(self.result('<truncated', 0)["status"], "error")

    def test_failed_pytest_removes_old_xml_and_check_is_incomplete(self):
        evidence = self.run.dir / "evidence"
        evidence.mkdir()
        for suite in ("upstream", "ours"):
            (evidence / f"head-{suite}.xml").write_text(PASS_XML)
        def fake_py(run, side, args, **kwargs):
            return (0, "build OK") if args[0] == "-c" else (1, "No module named pytest")
        with patch.object(ac.Run, "py", fake_py), patch.object(ac, "identity", return_value=self.identity), \
                patch.object(ac, "git", side_effect=lambda *a, **k: "" if a[0] == "status" else "head"), \
                contextlib.redirect_stdout(io.StringIO()):
            ac.cmd_check(self.args)
        check = self.run.load("check.json")
        self.assertEqual(check["status"], "incomplete")
        self.assertEqual(set(check["suite_errors"]), {"upstream", "ours"})
        self.assertFalse((evidence / "head-upstream.xml").exists())

    def complete_artifacts(self):
        suite = {"status": "pass", "executed": 1}
        ev = {"meta": {"label": "probe", "base_ref": "base", "head_ref": "head", "base_sha": "base", "head_sha": "head"},
              "changed_files": [], "test_runs": {s: {"upstream": suite, "ours": suite} for s in ac.SIDES}}
        self.run.save("evidence.json", ev)
        self.run.save("verified.json", [])
        self.run.save("verified-meta.json", {"evidence_sha256": ac.file_digest(self.run.out / "evidence.json"),
                                            "verified_sha256": ac.file_digest(self.run.out / "verified.json")})
        self.run.save("check.json", {"status": "pass", "head_sha": "head", "failed_tests": [], "dirty": False,
                                     "identity": self.identity, "suites": {"upstream": suite, "ours": suite}})
        checks = [{"id": f"{s}/check", "suite": s, "status": "pass", "note": "", "detail_base": "", "detail_head": ""}
                  for s in sorted(ac.REQUIRED_E2E_SUITES)]
        self.run.save("e2e.json", {"mode": "minimal", "platform": "test", "python": "3.11", "checks": checks,
                                  "identity": self.identity, "dirty": False, "runner_complete": True})

    def report(self, expected):
        with contextlib.redirect_stdout(io.StringIO()):
            if expected == "READY":
                ac.cmd_report(self.args)
            else:
                with self.assertRaises(SystemExit) as caught:
                    ac.cmd_report(self.args)
                self.assertEqual(caught.exception.code, 1)
        self.assertEqual(self.run.load("report.json")["verdict"], expected)

    def test_complete_run_with_explicit_empty_verification_is_ready(self):
        self.complete_artifacts()
        self.report("READY")

    def test_missing_e2e_is_incomplete(self):
        self.complete_artifacts()
        (self.run.out / "e2e.json").unlink()
        self.report("INCOMPLETE")

    def test_missing_verification_is_incomplete(self):
        self.complete_artifacts()
        (self.run.out / "verified.json").unlink()
        self.report("INCOMPLETE")

    def test_missing_check_is_incomplete_and_strict_fails(self):
        self.complete_artifacts()
        (self.run.out / "check.json").unlink()
        self.report("INCOMPLETE")

    def test_report_without_any_artifacts_is_incomplete(self):
        self.report("INCOMPLETE")

    def test_stale_verification_is_incomplete(self):
        self.complete_artifacts()
        self.run.save("verified.json", [{"id": "new", "status": "advisory", "reviewer": "machine", "category": "refactor", "severity": "low", "claim": "new"}])
        self.report("INCOMPLETE")

    def test_stale_e2e_identity_is_incomplete(self):
        self.complete_artifacts()
        data = self.run.load("e2e.json")
        data["identity"]["head_tree"] = "old-head"
        self.run.save("e2e.json", data)
        self.report("INCOMPLETE")

    def test_missing_required_suite_is_incomplete(self):
        self.complete_artifacts()
        data = self.run.load("e2e.json")
        data["checks"] = data["checks"][:-1]
        self.run.save("e2e.json", data)
        self.report("INCOMPLETE")

    def test_unavailable_required_check_is_incomplete(self):
        self.complete_artifacts()
        data = self.run.load("e2e.json")
        data["checks"][0].update(status="not_run", detail_head="dependency missing")
        self.run.save("e2e.json", data)
        self.report("INCOMPLETE")

    def test_allowlist_accepts_only_known_corpus_defect(self):
        self.complete_artifacts()
        data = self.run.load("e2e.json")
        data["checks"].append({"id": "spectrum/location_coordinates", "suite": "spectrum", "status": "not_run",
                               "note": "", "detail_base": "", "detail_head": "corpus defect: expected JSON differs"})
        self.run.save("e2e.json", data)
        self.report("READY")
        data["checks"][-1]["detail_head"] = "network unavailable"
        self.run.save("e2e.json", data)
        self.report("INCOMPLETE")

    def test_actual_e2e_regression_blocks(self):
        self.complete_artifacts()
        data = self.run.load("e2e.json")
        data["checks"][0]["status"] = "fail"
        self.run.save("e2e.json", data)
        self.report("BLOCKED")

    def test_labels_cannot_escape_workspace(self):
        for label in ("../escape", "..", "C:/outside", "/outside"):
            with self.subTest(label=label), self.assertRaises(ValueError):
                ac.Run(label)

    def test_all_exposes_strict_option(self):
        called = []
        for name in ("cmd_prepare", "cmd_evidence", "cmd_verify", "cmd_check", "cmd_e2e", "cmd_report"):
            patch.object(ac, name, side_effect=lambda args: called.append(args.strict)).start()
        with patch.object(ac.sys, "argv", ["ac.py", "all", "--label", "probe", "--head", "abc", "--strict"]):
            ac.main()
        self.assertEqual(called, [True] * 6)


if __name__ == "__main__":
    unittest.main()
