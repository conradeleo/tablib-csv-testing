#!/usr/bin/env python3
"""Seeded CSV mutation experiment with isolated checkouts and auditable results.

python scripts/run_mutants.py --tablib work/tablib --python work/venv/Scripts/python.exe
Only test failures count as kills; infrastructure errors invalidate the experiment.
Each baseline/mutant uses a new detached worktree at the frozen SHA.
"""
from __future__ import annotations

import argparse
from contextlib import contextmanager
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
M3_HASH = "12c9f878c0b0fdffcdb036584c177433f5c376ebc4ff739a6a750998e551b891"


def command(argv, *, cwd=None, env=None, timeout=300):
    return subprocess.run([str(x) for x in argv], cwd=cwd, env=env, timeout=timeout,
                          capture_output=True, text=True, encoding="utf-8", errors="replace")


def git(repo, *args):
    result = command(["git", "-C", repo, *args])
    if result.returncode:
        raise RuntimeError(result.stderr.strip() or result.stdout.strip())
    return result.stdout.strip()


@contextmanager
def detached_worktree(repo, sha, scratch):
    """Remove only this invocation's worktree, including after exceptions."""
    scratch.mkdir(parents=True, exist_ok=True)
    holder = Path(tempfile.mkdtemp(prefix="mutant-", dir=scratch)).resolve()
    checkout = holder / "checkout"
    added = False
    try:
        git(repo, "worktree", "add", "--detach", "--quiet", checkout, sha)
        added = True
        yield checkout
    finally:
        if holder.parent != scratch.resolve() or checkout.parent != holder:
            raise RuntimeError("Unsafe cleanup target")
        try:
            if added:
                git(repo, "worktree", "remove", "--force", checkout)
        finally:
            # Retain a checkout if Git cleanup failed; never delete it behind Git.
            if not checkout.exists():
                shutil.rmtree(holder)


def classify_pytest(returncode, xml_path, timed_out=False):
    result = {"returncode": returncode, "status": "error", "tests": 0,
              "passed": 0, "failures": 0, "errors": 0, "skipped": 0}
    if timed_out:
        return dict(result, status="timeout", reason="pytest exceeded time limit")
    if not xml_path.exists():
        return dict(result, reason="missing JUnit report")
    try:
        cases = list(ET.parse(xml_path).getroot().iter("testcase"))
    except (ET.ParseError, OSError) as exc:
        return dict(result, reason=f"unreadable JUnit report: {exc}")
    result["tests"] = len(cases)
    for case in cases:
        if case.find("error") is not None:
            result["errors"] += 1
        elif case.find("failure") is not None:
            result["failures"] += 1
        elif case.find("skipped") is not None:
            result["skipped"] += 1
        else:
            result["passed"] += 1
    if result["errors"]:
        return dict(result, reason="collection/setup/teardown error")
    if not result["passed"] + result["failures"]:
        return dict(result, reason="no executed tests")
    if returncode == 0 and result["failures"] == 0:
        return dict(result, status="survived", reason="executed tests passed")
    if returncode == 1 and result["failures"] > 0:
        return dict(result, status="killed", reason="test failures recorded in JUnit")
    return dict(result, reason="pytest exit code and JUnit outcome do not indicate a valid test run")


def run_suite(python, checkout, suite, out, timeout):
    out.mkdir(parents=True, exist_ok=True)
    xml = out / f"{suite}.xml"
    xml.unlink(missing_ok=True)  # never consume a stale report after startup failure
    env = {k: v for k, v in os.environ.items() if k not in ("PYTHONPATH", "PYTHONHOME")}
    env.update(PYTHONPATH=str(checkout / "src"), PYTHONDONTWRITEBYTECODE="1", PYTHONUTF8="1")
    args = [python, "-m", "pytest", "-q", "-x", "-p", "no:cacheprovider", "-o", "addopts=",
            "--junitxml", xml]
    if suite == "upstream":
        args += ["tests/test_tablib.py", "-k", "CSV"]
    else:
        args += ["--rootdir", ROOT / "tests", ROOT / "tests"]
    try:
        proc = command(args, cwd=checkout, env=env, timeout=timeout)
        stdout, stderr = proc.stdout, proc.stderr
        result = classify_pytest(proc.returncode, xml)
    except subprocess.TimeoutExpired as exc:
        def txt(value):
            return value.decode("utf-8", "replace") if isinstance(value, bytes) else value or ""
        stdout, stderr = txt(exc.stdout), txt(exc.stderr)
        result = classify_pytest(None, xml, timed_out=True)
    except OSError as exc:
        stdout, stderr = "", str(exc)
        result = {"status": "error", "returncode": None, "reason": str(exc)}
    (out / f"{suite}.stdout.log").write_text(stdout, encoding="utf-8")
    (out / f"{suite}.stderr.log").write_text(stderr, encoding="utf-8")
    result["command"] = [str(x) for x in args]
    return result


def combined_status(upstream, ours):
    statuses = {upstream["status"], ours["status"]}
    for bad in ("timeout", "invalid", "error"):
        if bad in statuses:
            return bad
    return "killed" if "killed" in statuses else "survived"


def equivalent(patch):
    digest = hashlib.sha256(patch.read_text("utf-8").replace("\r\n", "\n").encode()).hexdigest()
    return digest == M3_HASH


def apply_mutant(checkout, patch, out):
    for args in (("apply", "--check", patch), ("apply", patch)):
        proc = command(["git", "-C", checkout, *args])
        with (out / "patch.log").open("a", encoding="utf-8") as log:
            log.write(f"git {' '.join(map(str, args))}\n{proc.stdout}{proc.stderr}\n")
        if proc.returncode:
            return False
    return True


def render(data):
    lines = ["# Seeded mutation experiment", "", f"- UTC: {data['created_utc']}",
             f"- Baseline SHA: `{data.get('baseline_sha', 'unresolved')}`",
             f"- Python: `{data.get('python_version', 'unavailable')}`",
             f"- Platform: {data['platform']}",
             f"- Experiment status: **{data['status']}**", "",
             "Each mutant is applied to a new detached worktree. Infrastructure failures are not kills.", "",
             "| mutant | upstream CSV | our tests | upstream + ours | equivalent |",
             "|---|---|---|---|---|"]
    for row in data["mutants"]:
        lines.append(f"| {row['id']} | {row['upstream']['status']} | {row['ours']['status']} | {row['combined']} | {row['equivalent']} |")
    eligible = [r for r in data["mutants"] if not r["equivalent"]]
    if data["status"] == "pass" and eligible:
        a = sum(r["upstream"]["status"] == "killed" for r in eligible)
        b = sum(r["combined"] == "killed" for r in eligible)
        lines += ["", f"Adjusted score (non-equivalent): upstream **{a}/{len(eligible)} ({a/len(eligible):.1%})**, "
                  f"upstream + ours **{b}/{len(eligible)} ({b/len(eligible):.1%})**."]
    else:
        lines += ["", "No aggregate score is claimed for an incomplete or failed experiment."]
    lines += ["", "M3 is excluded only when its patch SHA-256 matches the reviewed equivalent patch. "
              "See docs/findings.md F4 for the equivalence argument; this does not generalize to arbitrary mutations.",
              "", "Raw logs and JUnit files are in baseline/ and the per-mutant directories. "
              "results.json records commands, patch/test hashes, package versions and individual outcomes."]
    if data.get("error"):
        lines += ["", f"Error: {data['error']}"]
    return "\n".join(lines) + "\n"


def experiment(args):
    repo = args.tablib.resolve()
    output = args.output_dir.resolve()
    output.mkdir(parents=True, exist_ok=False)
    data = {"created_utc": datetime.now(timezone.utc).isoformat(), "platform": platform.platform(),
            "baseline_ref": args.baseline, "status": "error", "baseline": {}, "mutants": [],
            "test_sha256": {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
                            for p in sorted((ROOT / "tests").glob("*.py"))}}
    try:
        sha = git(repo, "rev-parse", "--verify", f"{args.baseline}^{{commit}}")
        data["baseline_sha"] = sha
        data["source_checkout_dirty"] = bool(git(repo, "status", "--porcelain"))
        version = command([args.python, "-c", "import sys; print(sys.version)"])
        if version.returncode:
            raise RuntimeError(version.stderr)
        data["python_version"] = version.stdout.strip()
        packages = command([args.python, "-m", "pip", "list", "--format=json", "--disable-pip-version-check"])
        data["packages"] = json.loads(packages.stdout) if packages.returncode == 0 else {"error": packages.stderr}
        patches = sorted((ROOT / "mutants").glob("M*.patch"))
        if not patches:
            raise RuntimeError("No mutant patches found")
        scratch = ROOT / "work" / "mutation-worktrees"
        with detached_worktree(repo, sha, scratch) as checkout:
            for suite in ("upstream", "ours"):
                data["baseline"][suite] = run_suite(args.python, checkout, suite, output / "baseline", args.timeout)
        if any(r["status"] != "survived" for r in data["baseline"].values()):
            raise RuntimeError("Unmodified baseline is not green; mutants were not run")
        for patch in patches:
            row = {"id": patch.stem, "patch_sha256": hashlib.sha256(patch.read_bytes()).hexdigest(),
                   "equivalent": equivalent(patch)}
            out = output / patch.stem
            out.mkdir()
            with detached_worktree(repo, sha, scratch) as checkout:
                if not apply_mutant(checkout, patch, out):
                    row.update(upstream={"status": "invalid"}, ours={"status": "invalid"}, combined="invalid")
                else:
                    row["upstream"] = run_suite(args.python, checkout, "upstream", out, args.timeout)
                    row["ours"] = run_suite(args.python, checkout, "ours", out, args.timeout)
                    row["combined"] = combined_status(row["upstream"], row["ours"])
            row["expected_combined"] = "survived" if row["equivalent"] else "killed"
            row["expectation_met"] = row["combined"] == row["expected_combined"]
            data["mutants"].append(row)
            print(f"{row['id']}: upstream={row['upstream']['status']}, combined={row['combined']}", flush=True)
        data["status"] = "pass" if all(r["expectation_met"] for r in data["mutants"]) else "fail"
    except (RuntimeError, OSError, ValueError, subprocess.SubprocessError) as exc:
        data["error"] = str(exc)
        data["status"] = "error"
        print(f"Experiment error detail: {exc}", file=sys.stderr, flush=True)
    finally:
        (output / "results.json").write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        (output / "report.md").write_text(render(data), encoding="utf-8")
    print(f"Experiment {data['status']}: {output}", flush=True)
    return 0 if data["status"] == "pass" else 1


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tablib", type=Path, default=ROOT / "work" / "tablib")
    parser.add_argument("--python", default=sys.executable)
    parser.add_argument("--baseline", default="b6a75dc", help="frozen commit or ref resolved once at startup")
    parser.add_argument("--output-dir", type=Path, default=ROOT / "results" / ("mutation_" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")))
    parser.add_argument("--timeout", type=int, default=300, help="maximum seconds per pytest process")
    args = parser.parse_args(argv)
    if Path(args.python).exists():
        # Keep POSIX venv symlinks intact: resolving bin/python would select
        # the base interpreter, which cannot see the venv's test dependencies.
        args.python = os.path.abspath(args.python)
    if args.timeout <= 0:
        parser.error("--timeout must be positive")
    if args.output_dir.exists():
        parser.error("output directory already exists; choose a new run directory")
    return experiment(args)


if __name__ == "__main__":
    sys.exit(main())
