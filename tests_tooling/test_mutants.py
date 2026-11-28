"""Regression tests for trustworthy mutation verdicts; no pytest required."""
import importlib.util
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
import venv
from unittest.mock import patch

SPEC = importlib.util.spec_from_file_location("run_mutants", Path(__file__).resolve().parents[1] / "scripts/run_mutants.py")
runner = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(runner)


class ClassificationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.xml = self.root / "result.xml"

    def classify(self, contents, rc=0):
        self.xml.write_text(contents, encoding="utf-8")
        return runner.classify_pytest(rc, self.xml)["status"]

    def test_startup_failure_is_error(self):
        self.assertEqual(runner.classify_pytest(1, self.xml)["status"], "error")

    def test_assertion_failure_is_kill(self):
        self.assertEqual(self.classify('<testsuite><testcase><failure type="AssertionError">wrong row</failure></testcase></testsuite>', 1), "killed")

    def test_collection_error_is_not_kill(self):
        self.assertEqual(self.classify('<testsuite><testcase><error>ImportError</error></testcase></testsuite>', 2), "error")

    def test_mixed_failure_and_teardown_error_is_error(self):
        self.assertEqual(self.classify('<testsuite><testcase><failure/></testcase><testcase><error/></testcase></testsuite>', 1), "error")

    def test_exit_code_must_agree_with_report(self):
        self.assertEqual(self.classify('<testsuite><testcase><failure/></testcase></testsuite>', 2), "error")
        self.assertEqual(self.classify('<testsuite><testcase/></testsuite>', 1), "error")

    def test_no_executed_tests_is_error(self):
        for xml in ('<testsuite/>', '<testsuite><testcase><skipped/></testcase></testsuite>'):
            with self.subTest(xml=xml):
                self.assertEqual(self.classify(xml), "error")

    def test_malformed_xml_is_error(self):
        self.assertEqual(self.classify('<testsuite>'), "error")

    def test_pass_with_expected_skip_survives(self):
        self.assertEqual(self.classify('<testsuite><testcase/><testcase><skipped/></testcase></testsuite>'), "survived")

    def test_timeout_overrides_partial_results(self):
        self.xml.write_text('<testsuite><testcase><failure/></testcase></testsuite>')
        self.assertEqual(runner.classify_pytest(None, self.xml, timed_out=True)["status"], "timeout")

    def test_combined_infrastructure_error_is_not_hidden_by_kill(self):
        self.assertEqual(runner.combined_status({"status": "killed"}, {"status": "error"}), "error")

    def test_previous_junit_removed_before_startup_failure(self):
        old_xml = self.root / "upstream.xml"
        old_xml.write_text('<testsuite><testcase/></testsuite>')
        fake = SimpleNamespace(returncode=1, stdout="", stderr="No module named pytest")
        with patch.object(runner, "command", return_value=fake):
            result = runner.run_suite(sys.executable, self.root, "upstream", self.root, 5)
        self.assertEqual(result["status"], "error")
        self.assertFalse(old_xml.exists())
        self.assertIn("No module named pytest", (self.root / "upstream.stderr.log").read_text())

    def test_equivalent_marker_requires_reviewed_patch(self):
        fake = self.root / "M3_pad_from_skip_lines_EQUIVALENT.patch"
        fake.write_text("not an equivalent patch")
        self.assertFalse(runner.equivalent(fake))
        actual = runner.ROOT / "mutants/M3_pad_from_skip_lines_EQUIVALENT.patch"
        self.assertTrue(runner.equivalent(actual))


class WorktreeTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.repo = self.root / "repo"
        self.repo.mkdir()
        runner.git(self.repo, "init", "--quiet")
        (self.repo / "file.txt").write_text("original\n", encoding="utf-8")
        runner.git(self.repo, "add", "file.txt")
        runner.git(self.repo, "-c", "user.name=Test", "-c", "user.email=test@example.invalid", "commit", "--quiet", "-m", "baseline")
        self.sha = runner.git(self.repo, "rev-parse", "HEAD")
        self.scratch = self.root / "scratch"

    def test_exception_cleans_only_owned_worktree(self):
        (self.repo / "file.txt").write_text("user uncommitted change\n", encoding="utf-8")
        with self.assertRaisesRegex(RuntimeError, "simulated"):
            with runner.detached_worktree(self.repo, self.sha, self.scratch) as wt:
                self.assertEqual((wt / "file.txt").read_text(), "original\n")
                (wt / "file.txt").write_text("mutated\n")
                raise RuntimeError("simulated")
        self.assertEqual((self.repo / "file.txt").read_text(), "user uncommitted change\n")
        self.assertEqual(runner.git(self.repo, "worktree", "list", "--porcelain").count("worktree "), 1)
        self.assertEqual(list(self.scratch.iterdir()), [])

    def test_invalid_patch_is_recorded_without_touching_original(self):
        bad = self.root / "bad.patch"
        bad.write_text("invalid patch content", encoding="utf-8")
        out = self.root / "out"
        out.mkdir()
        with runner.detached_worktree(self.repo, self.sha, self.scratch) as wt:
            self.assertFalse(runner.apply_mutant(wt, bad, out))
        self.assertIn("error", (out / "patch.log").read_text().lower())
        self.assertEqual((self.repo / "file.txt").read_text(), "original\n")

    def test_failed_baseline_stops_before_mutations(self):
        project = self.root / "project"
        (project / "tests").mkdir(parents=True)
        (project / "mutants").mkdir()
        (project / "mutants/M1.patch").write_text("bad patch")
        args = SimpleNamespace(tablib=self.repo, output_dir=project / "result", baseline=self.sha, python=sys.executable, timeout=5)
        with patch.object(runner, "ROOT", project), patch.object(runner, "run_suite", return_value={"status": "error"}) as suites:
            self.assertEqual(runner.experiment(args), 1)
        self.assertEqual(suites.call_count, 2)
        self.assertFalse((args.output_dir / "M1").exists())
        self.assertIn("No aggregate score", (args.output_dir / "report.md").read_text())

    def test_invalid_patch_fails_experiment_and_skips_mutant_suites(self):
        project = self.root / "project"
        (project / "tests").mkdir(parents=True)
        (project / "mutants").mkdir()
        (project / "mutants/M1.patch").write_text("bad patch")
        args = SimpleNamespace(tablib=self.repo, output_dir=project / "result", baseline=self.sha, python=sys.executable, timeout=5)
        with patch.object(runner, "ROOT", project), patch.object(runner, "run_suite", return_value={"status": "survived"}) as suites:
            self.assertEqual(runner.experiment(args), 1)
        self.assertEqual(suites.call_count, 2)
        self.assertIn("invalid", (args.output_dir / "results.json").read_text())
        self.assertEqual(runner.git(self.repo, "worktree", "list", "--porcelain").count("worktree "), 1)


class InterpreterTests(unittest.TestCase):
    def test_cli_preserves_virtualenv_interpreter(self):
        # POSIX venv executables are symlinks. Resolving them selects the base
        # interpreter and silently loses all packages installed in the venv.
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            env_dir = root / "venv"
            venv.EnvBuilder(with_pip=False, symlinks=os.name != "nt").create(env_dir)
            python = env_dir / ("Scripts/python.exe" if os.name == "nt" else "bin/python")

            def check(args):
                proc = runner.command([args.python, "-c", "import sys; print(sys.prefix)"])
                self.assertEqual(proc.returncode, 0, proc.stderr)
                self.assertEqual(Path(proc.stdout.strip()).resolve(), env_dir.resolve())
                return 0

            with patch.object(runner, "experiment", side_effect=check):
                self.assertEqual(runner.main(["--python", str(python),
                                              "--output-dir", str(root / "results")]), 0)


if __name__ == "__main__":
    unittest.main()
