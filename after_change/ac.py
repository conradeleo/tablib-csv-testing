#!/usr/bin/env python3
"""After-change flow for tablib CSV changes: Review -> Fix -> E2E.

    python after_change/ac.py prepare  --label pr647 --base master --head pull/647/merge
    python after_change/ac.py evidence --label pr647     # stage 1 inputs (deterministic)
    #   ... reviewers + verifier (Claude Code subagents) write findings.json / verifier.json
    python after_change/ac.py verify   --label pr647     # execute every finding's repro
    #   ... one editor fixes surviving findings, then:
    python after_change/ac.py check    --label pr647     # stage 2: build + test once
    python after_change/ac.py e2e      --label pr647 --mode minimal|full   # stage 3
    python after_change/ac.py report   --label pr647
    python after_change/ac.py all ...                    # everything except the LLM steps

Every check is classified by running it on BOTH base and head:
    pass         head OK
    fail         head broken, base OK (or the check is new)  -> regression
    preexisting  head broken and base broken too            -> not caused by this change
    not_run      could not run here (tool missing, platform unsupported, corpus unreachable)

Base and head live in separate git worktrees, each with its own sandbox dir
(cwd, TMP, Hypothesis DB), so both sides - and several labels - can run at once.
Run this script with an interpreter that has the tools installed but NOT tablib:
each side imports tablib only from its own worktree via PYTHONPATH.
"""

from __future__ import annotations

import argparse
import ast
import concurrent.futures as cf
import datetime as dt
import hashlib
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
import uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent
FP = HERE.parent                                  # repo root
OUR_TESTS = FP / "tests"
WORK = Path(os.environ.get("AC_WORK", FP / "work" / "ac"))
RESULTS = FP / "results" / "after_change"
TABLIB_URL = os.environ.get("AC_TABLIB_URL", "https://github.com/jazzband/tablib")
SIDES = ("base", "head")
POSIX = os.name == "posix"
BIN = Path(sys.executable).parent


# ------------------------------------------------------------------ utils
def sh(cmd, cwd=None, env=None, timeout=900, check=False):
    p = subprocess.run([str(c) for c in cmd], cwd=cwd, env=env, timeout=timeout,
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    if check and p.returncode:
        raise SystemExit(f"$ {' '.join(map(str, cmd))}\n{p.stdout[-2000:]}{p.stderr[-2000:]}")
    return p.returncode, p.stdout + p.stderr


def git(*args, cwd, check=True):
    return sh(["git", *args], cwd=cwd, check=check)[1].strip()


def tool(name):
    for cand in (BIN / name, BIN / f"{name}.exe"):
        if cand.exists():
            return cand
    return shutil.which(name)


def classify(base_ok, head_ok):
    if head_ok is None:
        return "not_run"
    if head_ok:
        return "pass"
    return "preexisting" if base_ok is False else "fail"


def note(base_ok, head_ok):
    if head_ok and base_ok is False:
        return "fixed by change"
    if base_ok is None and head_ok is not None:
        return "new check"
    return ""


class Run:
    """One label = one (base, head) pair with its own worktrees and sandboxes."""

    def __init__(self, label):
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", label):
            raise ValueError("label must be a simple name, not a path")
        self.label = label
        self.dir = WORK / label
        self.out = RESULTS / label
        self.meta_path = self.dir / "meta.json"
        self.meta = json.loads(self.meta_path.read_text()) if self.meta_path.exists() else {}

    def wt(self, side):
        return self.dir / side

    def sandbox(self, side):
        d = self.dir / f"sandbox-{side}"
        (d / "tmp").mkdir(parents=True, exist_ok=True)
        return d

    def env(self, side):
        e = {k: v for k, v in os.environ.items() if k not in ("PYTHONHOME", "PYTHONPATH")}
        tmp = str(self.sandbox(side) / "tmp")
        e.update(PYTHONPATH=str(self.wt(side) / "src"), PYTHONDONTWRITEBYTECODE="1",
                 TMPDIR=tmp, TEMP=tmp, TMP=tmp, PYTHONUTF8="1")
        return e

    def py(self, side, args, cwd=None, timeout=900):
        return sh([sys.executable, *args], cwd=cwd or self.sandbox(side), env=self.env(side), timeout=timeout)

    def save(self, name, data):
        self.out.mkdir(parents=True, exist_ok=True)
        path = self.out / name
        path.write_text(data if isinstance(data, str) else json.dumps(data, ensure_ascii=False, indent=1), "utf-8")
        return path

    def load(self, name, default=None):
        p = self.out / name
        return json.loads(p.read_text("utf-8")) if p.exists() else default


def file_digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def identity(run):
    """Tree IDs survive CI's independently-created patch commits; hashes bind tests."""
    tests = hashlib.sha256()
    for path in sorted(OUR_TESTS.rglob("*.py")):
        tests.update(path.relative_to(OUR_TESTS).as_posix().encode())
        tests.update(path.read_bytes().replace(b"\r\n", b"\n"))
    return {"base_tree": git("rev-parse", "HEAD^{tree}", cwd=run.wt("base")),
            "head_tree": git("rev-parse", "HEAD^{tree}", cwd=run.wt("head")),
            "tests_sha256": tests.hexdigest()}


# ---------------------------------------------------------------- prepare
def repo():
    r = WORK / "tablib"
    if not (r / ".git").exists():
        r.parent.mkdir(parents=True, exist_ok=True)
        sh(["git", "clone", "-q", TABLIB_URL, r], check=True, timeout=1800)
    return r


def resolve(r, ref):
    rc, out = sh(["git", "rev-parse", "--verify", f"{ref}^{{commit}}"], cwd=r)
    if rc == 0:
        return out.strip()
    local = "refs/ac/" + re.sub(r"[^A-Za-z0-9._-]", "_", ref)
    git("fetch", "-q", "origin", f"+{ref}:{local}", cwd=r)
    return git("rev-parse", local, cwd=r)


def cmd_prepare(a):
    run, r = Run(a.label), repo()
    if run.out.exists():
        archive = RESULTS / "_archive" / f"{a.label}-{uuid.uuid4().hex[:12]}"
        archive.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(run.out), str(archive))
    git("fetch", "-q", "origin", cwd=r, check=False)
    for side in SIDES:
        if run.wt(side).exists():
            git("worktree", "remove", "--force", run.wt(side), cwd=r, check=False)
            shutil.rmtree(run.wt(side), ignore_errors=True)
    git("worktree", "prune", cwd=r)
    shutil.rmtree(run.dir, ignore_errors=True)
    run.dir.mkdir(parents=True)

    base_sha = resolve(r, a.base)
    head_sha = resolve(r, a.head) if a.head else base_sha
    if a.merge_base:
        base_sha = git("merge-base", base_sha, head_sha, cwd=r)
    git("worktree", "add", "-q", "--detach", run.wt("base"), base_sha, cwd=r)
    git("worktree", "add", "-q", "--detach", run.wt("head"), head_sha, cwd=r)
    if a.head_patch:
        git("apply", Path(a.head_patch).resolve(), cwd=run.wt("head"))
        git("-c", "user.name=after-change", "-c", "user.email=ac@localhost",
            "commit", "-qam", f"apply {Path(a.head_patch).name}", cwd=run.wt("head"))
        head_sha = git("rev-parse", "HEAD", cwd=run.wt("head"))
    run.meta = {"label": a.label, "base_ref": a.base, "head_ref": a.head or a.head_patch,
                "base_sha": base_sha, "head_sha": head_sha,
                "created": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")}
    run.meta_path.write_text(json.dumps(run.meta, indent=1))
    diff = git("diff", base_sha, head_sha, cwd=run.wt("head"))
    run.save("diff.patch", diff + "\n")
    for side in SIDES:
        rc, out = run.py(side, ["-c", "import tablib; print(tablib.__file__)"])
        if rc or str(run.wt(side)) not in out:
            raise SystemExit(f"{side}: tablib not imported from its worktree ({out.strip()}). "
                             "Use an interpreter where tablib is NOT installed.")
    print(f"[prepare] {a.label}: base {base_sha[:7]}  head {head_sha[:7]}  -> {run.dir}")


# --------------------------------------------------------------- evidence
def junit(path):
    res = {}
    if not path.exists():
        return res
    for tc in ET.parse(path).getroot().iter("testcase"):
        key = f"{tc.get('classname')}::{tc.get('name')}"
        if tc.find("skipped") is not None:
            res[key] = None
        else:
            res[key] = tc.find("failure") is None and tc.find("error") is None
    return res


def changed_lines(diff_text):
    """{path: set(new line numbers)} for added/modified lines."""
    out, path, ln = {}, None, 0
    for line in diff_text.splitlines():
        if line.startswith("+++ "):
            path = None if line.endswith("/dev/null") else line[6:]
        elif line.startswith("@@") and path:
            ln = int(re.search(r"\+(\d+)", line).group(1))
        elif path and line.startswith("+") and not line.startswith("+++"):
            out.setdefault(path, set()).add(ln)
            ln += 1
        elif path and not line.startswith("-"):
            ln += 1
    return out


def functions_at(src_file, lines):
    """Qualified function names ('Class.method') that contain any of lines."""
    try:
        tree = ast.parse(Path(src_file).read_text("utf-8"))
    except (OSError, SyntaxError):
        return set()
    names = set()

    def walk(node, prefix=""):
        for child in ast.iter_child_nodes(node):
            if isinstance(child, ast.ClassDef):
                walk(child, f"{prefix}{child.name}.")
            elif isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                if any(child.lineno <= n <= child.end_lineno for n in lines):
                    names.add(f"{prefix}{child.name}")
    walk(tree)
    return names


def side_tests(run, side):
    ev = run.dir / "evidence"
    ev.mkdir(exist_ok=True)
    rc_b, out_b = run.py(side, ["-c", "import compileall,sys,tablib;"
                                f"ok=compileall.compile_dir(r'{run.wt(side) / 'src'}',quiet=1,legacy=False);"
                                "d=tablib.Dataset(['a','b'],headers=['x','y']);"
                                "assert tablib.import_set(d.csv,format='csv').dict==d.dict;sys.exit(0 if ok else 1)"])
    suites, records = {}, {}
    for name in ("upstream", "ours"):
        path = ev / f"{side}-{name}.xml"
        path.unlink(missing_ok=True)  # A crashed rerun must never consume old XML.
        args = ["-m", "pytest", "-q", "-p", "no:cacheprovider", "-o", "addopts=",
                "--junitxml", path]
        args += ["tests"] if name == "upstream" else ["--rootdir", OUR_TESTS, OUR_TESTS]
        try:
            rc, log = run.py(side, args, cwd=run.wt(side) if name == "upstream" else None)
        except (OSError, subprocess.TimeoutExpired) as exc:
            rc, log = -1, str(exc)
        suites[name], records[name] = test_result(path, rc)
        records[name]["log"] = log[-2000:]
        run.save(f"tests-{side}-{name}.log", log)
    return {"build": rc_b == 0, "build_log": out_b[-500:], **suites, "suites": records}


def test_result(path, rc):
    """Validate runner success independently of individual test outcomes."""
    cases, reason, errors = {}, "", 0
    try:
        cases = junit(path)
        errors = len(list(ET.parse(path).getroot().iter("error")))
    except (OSError, ET.ParseError) as exc:
        reason = f"missing or invalid JUnit XML: {exc}"
    executed = sum(value is not None for value in cases.values())
    failed = sum(value is False for value in cases.values())
    if not reason and (rc not in (0, 1) or not executed or errors or (rc == 1 and not failed)
                       or (rc == 0 and failed)):
        reason = f"invalid test run: exit={rc}, executed={executed}, failures={failed}, errors={errors}"
    return cases, {"status": "error" if reason else "fail" if failed else "pass",
                   "exit_code": rc, "collected": len(cases), "executed": executed,
                   "failed": failed, "reason": reason}


def nodeid(check_id, wt):
    """'upstream::tests.test_tablib.CSVTests::test_x' -> pytest node id inside the mutmut copy."""
    suite, _, key = check_id.partition("::")
    classname, _, name = key.rpartition("::")
    if suite == "ours":
        return f"tests/fp/{classname.split('.')[-1]}.py::{name}"
    parts = classname.split(".")
    for i in range(len(parts), 0, -1):
        if (wt / Path(*parts[:i])).with_suffix(".py").exists():
            return "::".join(["/".join(parts[:i]) + ".py", *parts[i:], name])
    return None


def mutation(run, side, failing=()):
    """mutmut 3 on _csv.py, upstream CSV tests + ours. POSIX only (needs fork).

    Tests that already fail on this side are deselected: mutmut needs a green
    baseline, and a failing test is reported by the checks anyway."""
    if not POSIX or not tool("mutmut"):
        return {"status": "not_run", "reason": "mutmut needs POSIX fork" if not POSIX else "mutmut missing"}
    r, mdir = repo(), run.dir / f"mut-{side}"
    if mdir.exists():
        git("worktree", "remove", "--force", mdir, cwd=r, check=False)
    # current HEAD of the side's worktree: includes commits made by the fix stage
    git("worktree", "add", "-q", "--detach", mdir, git("rev-parse", "HEAD", cwd=run.wt(side)), cwd=r)
    shutil.copytree(OUR_TESTS, mdir / "tests" / "fp", ignore=shutil.ignore_patterns("__pycache__"))
    deselect = [n for n in (nodeid(c, mdir) for c in failing) if n]
    extra = "".join(f', "--deselect", {json.dumps(n)}' for n in deselect)
    with open(mdir / "pyproject.toml", "a", encoding="utf-8") as f:
        f.write('\n[tool.mutmut]\nsource_paths = ["src/tablib"]\n'
                'only_mutate = ["src/tablib/formats/_csv.py"]\n'
                'pytest_add_cli_args_test_selection = ["tests/test_tablib.py", "tests/fp", "-k", '
                '"CSV or test_o or roundtrip or longer"]\n'
                f'pytest_add_cli_args = ["-p", "no:cacheprovider", "-o", "addopts="{extra}]\n')
    env = run.env(side)
    env.pop("PYTHONPATH")  # mutmut puts its own mutated copy on the path
    mm = tool("mutmut")
    sh([mm, "run"], cwd=mdir, env=env, timeout=1800)
    sh([mm, "export-cicd-stats"], cwd=mdir, env=env)
    stats_p = mdir / "mutants" / "mutmut-cicd-stats.json"
    if not stats_p.exists():
        return {"status": "not_run", "reason": "mutmut produced no stats"}
    stats = json.loads(stats_p.read_text())
    if stats["killed"] + stats["survived"] == 0:
        return {"status": "not_run", "reason": "mutmut baseline test run failed", "stats": stats}
    survivors = []
    for line in sh([mm, "results"], cwd=mdir, env=env)[1].splitlines():
        m = re.match(r"\s*(\S+): survived", line)
        if m:
            name = m.group(1)
            fn = re.sub(r"__mutmut_\d+$", "", name.split(".")[-1]).replace("xǁ", "").replace("ǁ", ".")
            show = sh([mm, "show", name], cwd=mdir, env=env)[1]
            survivors.append({"name": name, "function": fn.strip("."),
                              "diff": "\n".join(l for l in show.splitlines() if l[:2] in ("- ", "+ "))})
    return {"status": "ran", "stats": stats, "survivors": survivors, "deselected": deselect}


def ruff(run, side, files):
    rf = tool("ruff")
    if not rf or not files:
        return None
    paths = [run.wt(side) / f for f in files if (run.wt(side) / f).exists()]
    if not paths:
        return []
    _, out = sh([rf, "check", "--isolated", "--output-format", "json",
                 "--select", "E,F,W,B,SIM,C90,PLR", "--ignore", "E501", *paths], cwd=run.wt(side))
    try:
        return [{"file": Path(i["filename"]).relative_to(run.wt(side)).as_posix(), "code": i["code"],
                 "message": i["message"], "line": i["location"]["row"]} for i in json.loads(out or "[]")]
    except (ValueError, KeyError):
        return None


def diff_coverage(run):
    """Branch coverage of the changed lines, measured on head (diff-cover)."""
    ev, wt = run.dir / "evidence", run.wt("head")
    cov = ev / "coverage.xml"
    run.py("head", ["-m", "pytest", "-q", "-p", "no:cacheprovider", "-o", "addopts=",
                    f"--cov={wt / 'src' / 'tablib'}", "--cov-branch", f"--cov-report=xml:{cov}",
                    wt / "tests" / "test_tablib.py", "-k", "CSV", OUR_TESTS], cwd=wt)
    dc = tool("diff-cover")
    if not dc or not cov.exists():
        return {"status": "not_run"}
    rep = ev / "diffcover.json"
    sh([dc, cov, f"--compare-branch={run.meta['base_sha']}", "--include", "src/*",
        "--format", f"json:{rep}"], cwd=wt)
    if not rep.exists():
        sh([dc, cov, f"--compare-branch={run.meta['base_sha']}", f"--json-report={rep}"], cwd=wt)
    if not rep.exists():
        return {"status": "not_run"}
    data = json.loads(rep.read_text())
    return {"status": "ran", "percent": data.get("total_percent_covered"),
            "violations": {k: v.get("violation_lines", []) for k, v in data.get("src_stats", {}).items()
                           if k.startswith("src/")}}


def cmd_evidence(a):
    run = Run(a.label)
    tag = f"-{a.tag}" if getattr(a, "tag", "") else ""
    (run.out / f"evidence{tag}.json").unlink(missing_ok=True)
    head_now = git("rev-parse", "HEAD", cwd=run.wt("head"))
    diff = git("diff", run.meta["base_sha"], head_now, cwd=run.wt("head")) + "\n"
    if head_now != run.meta["head_sha"]:
        run.save(f"diff-{getattr(a, 'tag', '') or 'current'}.patch", diff)
    changed = changed_lines(diff)
    py_changed = [f for f in changed if f.endswith(".py")]
    src_changed = [f for f in py_changed if f.startswith("src/")]

    with cf.ThreadPoolExecutor(max_workers=4) as pool:
        tests = {s: pool.submit(side_tests, run, s) for s in SIDES}
        lint = {s: pool.submit(ruff, run, s, py_changed) for s in SIDES}
        tests = {s: f.result() for s, f in tests.items()}
        lint = {s: f.result() for s, f in lint.items()}
        failing = {s: [f"{suite}::{k}" for suite in ("upstream", "ours")
                       for k, v in tests[s][suite].items() if v is False] for s in SIDES}
        muts = {s: pool.submit(mutation, run, s, failing[s]) for s in SIDES}
        muts = {s: f.result() for s, f in muts.items()}
    dcov = diff_coverage(run) if src_changed else {"status": "not_run", "reason": "no src change"}

    checks = [{"id": "build", "kind": "build", "base": tests["base"]["build"], "head": tests["head"]["build"]}]
    for suite in ("upstream", "ours"):
        b, h = tests["base"][suite], tests["head"][suite]
        for key in sorted(set(b) | set(h)):
            checks.append({"id": f"{suite}::{key}", "kind": suite, "base": b.get(key), "head": h.get(key)})
    for c in checks:
        c["status"], c["note"] = classify(c["base"], c["head"]), note(c["base"], c["head"])

    changed_fns = set()
    for f in src_changed:
        changed_fns |= functions_at(run.wt("head") / f, changed[f])

    findings = []
    for c in checks:
        if c["status"] == "fail":
            kind, _, nodeid = c["id"].partition("::")
            findings.append({"id": f"M-COR-{len(findings) + 1}", "reviewer": "machine", "category": "correctness",
                             "severity": "high", "claim": f"check regressed on head: {c['id']}",
                             "repro": {"kind": "check", "check": c["id"]}})
    if dcov.get("status") == "ran":
        for f, lines in dcov["violations"].items():
            if lines:
                findings.append({"id": f"M-CMP-{len(findings) + 1}", "reviewer": "machine",
                                 "category": "completeness", "severity": "medium", "file": f, "line": lines[0],
                                 "claim": f"changed lines not covered by CSV tests: {f} {lines}"})
    def sig(d):  # mutmut indents relative to the function; compare whitespace-insensitively
        return re.sub(r"\s+", " ", d).strip()
    equivalent = {(e["function"], sig(e["diff"])) for e in
                  json.loads((HERE / "equivalent_mutants.json").read_text("utf-8"))}
    if muts["head"].get("status") == "ran":
        base_sigs = {(m["function"], m["diff"]) for m in muts["base"].get("survivors", [])}
        for m in muts["head"]["survivors"]:
            m["equivalent"] = (m["function"], sig(m["diff"])) in equivalent
            if m["equivalent"]:
                continue
            if m["function"] in changed_fns and (m["function"], m["diff"]) not in base_sigs:
                findings.append({"id": f"M-CMP-{len(findings) + 1}", "reviewer": "machine",
                                 "category": "completeness", "severity": "medium",
                                 "claim": f"surviving mutant in changed function {m['function']}",
                                 "evidence": m["diff"], "mutant": m["name"]})
    if lint["head"] is not None and lint["base"] is not None:
        seen = {(i["file"], i["code"], i["message"]) for i in lint["base"]}
        for i in lint["head"]:
            if (i["file"], i["code"], i["message"]) not in seen:
                findings.append({"id": f"M-REF-{len(findings) + 1}", "reviewer": "machine", "category": "refactor",
                                 "severity": "low", "file": i["file"], "line": i["line"],
                                 "claim": f"new lint issue {i['code']}: {i['message']}"})

    evidence = {"meta": dict(run.meta, head_sha_evaluated=head_now), "platform": platform.platform(), "python": platform.python_version(),
                "changed_files": sorted(changed), "changed_functions": sorted(changed_fns),
                "checks": checks, "mutation": muts, "diff_coverage": dcov, "lint": lint,
                "machine_findings": findings, "test_runs": {s: tests[s]["suites"] for s in SIDES},
                "identity": identity(run)}
    tag = f"-{a.tag}" if getattr(a, "tag", "") else ""
    run.save(f"evidence{tag}.json", evidence)
    run.save(f"evidence{tag}.md", render_evidence(evidence))
    counts = {s: sum(c["status"] == s for c in checks) for s in ("pass", "fail", "preexisting", "not_run")}
    print(f"[evidence] {a.label}: checks {counts}; machine findings {len(findings)}; -> {run.out}")


def render_evidence(ev):
    m = ev["meta"]
    L = [f"# Evidence — `{m['label']}`", "",
         f"base `{m['base_ref']}` @ `{m['base_sha'][:7]}` → head `{m['head_ref']}` @ "
         f"`{m.get('head_sha_evaluated', m['head_sha'])[:7]}`"
         + (" (after fix commits)" if m.get("head_sha_evaluated", m["head_sha"]) != m["head_sha"] else "") + "  ",
         f"{ev['platform']}, Python {ev['python']}", "",
         f"Changed files: {', '.join(ev['changed_files']) or '—'}  ",
         f"Changed functions: {', '.join(ev['changed_functions']) or '—'}", "", "## Checks (base vs head)", ""]
    counts = {}
    for c in ev["checks"]:
        counts.setdefault((c["kind"], c["status"]), 0)
        counts[(c["kind"], c["status"])] += 1
    L += ["| kind | pass | fail | preexisting | not_run |", "|---|---|---|---|---|"]
    for kind in ("build", "upstream", "ours"):
        L.append(f"| {kind} | " + " | ".join(str(counts.get((kind, s), 0))
                                            for s in ("pass", "fail", "preexisting", "not_run")) + " |")
    notable = [c for c in ev["checks"] if c["status"] in ("fail", "preexisting") or c["note"]]
    if notable:
        L += ["", "| check | base | head | status | note |", "|---|---|---|---|---|"]
        L += [f"| `{c['id']}` | {c['base']} | {c['head']} | **{c['status']}** | {c['note']} |" for c in notable]
    L += ["", "## Mutation (mutmut, `_csv.py`, upstream CSV tests + ours)", ""]
    for s in SIDES:
        mu = ev["mutation"][s]
        if mu.get("status") == "ran":
            st = mu["stats"]
            eq = sum(1 for x in mu.get("survivors", []) if x.get("equivalent"))
            L.append(f"- {s}: killed {st['killed']}/{st['total']}, survived {st['survived']}"
                     + (f" ({eq} documented equivalent)" if eq else "")
                     + (f" (deselected already-failing: {', '.join(mu['deselected'])})" if mu.get("deselected") else ""))
        else:
            L.append(f"- {s}: not_run ({mu.get('reason', '')})")
    dc = ev["diff_coverage"]
    L += ["", "## Diff coverage (diff-cover, head)", "",
          f"- {dc['percent']}% of changed src lines covered; uncovered: {dc['violations']}"
          if dc.get("status") == "ran" else f"- not_run {dc.get('reason', '')}"]
    L += ["", f"## Machine findings ({len(ev['machine_findings'])})", ""]
    L += [f"- **{f['id']}** [{f['category']}/{f['severity']}] {f['claim']}" for f in ev["machine_findings"]] or ["- none"]
    return "\n".join(L) + "\n"


# ----------------------------------------------------------------- verify
def run_repro(run, side, repro):
    kind = repro.get("kind")
    if kind == "python":
        f = run.sandbox(side) / "repro.py"
        f.write_text(repro["code"], "utf-8")
        rc, out = run.py(side, [f], timeout=120)
        return rc == 0, out[-400:]
    if kind == "check":
        ev = run.load("evidence.json")
        c = next((c for c in ev["checks"] if c["id"] == repro["check"]), None)
        return (None, "unknown check") if c is None else (c[side], f"from evidence: {c[side]}")
    return None, f"unsupported repro kind {kind!r}"


def cmd_verify(a):
    run = Run(a.label)
    (run.out / "verified.json").unlink(missing_ok=True)
    (run.out / "verified-meta.json").unlink(missing_ok=True)
    ev = run.load("evidence.json")
    findings = ev["machine_findings"] + run.load("findings.json", [])
    verdicts = {v["id"]: v for v in run.load("verifier.json", [])}
    out = []
    for f in findings:
        v = verdicts.get(f["id"], {})
        rec = dict(f, verifier=v.get("verdict", "none"), verifier_reason=v.get("reason", ""))
        if v.get("verdict") == "refuted":
            rec["status"] = "refuted"
        elif not f.get("repro"):
            rec["status"] = "advisory"      # e.g. refactor notes: kept, never blocking
        else:
            head_ok, head_log = run_repro(run, "head", f["repro"])
            base_ok, _ = run_repro(run, "base", f["repro"])
            rec["repro_head"], rec["repro_base"] = head_ok, base_ok
            rec["repro_log"] = head_log
            if head_ok is None:
                rec["status"] = "unverifiable"
            elif f["category"] == "completeness" and f["reviewer"] != "machine":
                # The repro IS the missing test: it must pass on head to be usable.
                # Failing on base only shows the change altered that behaviour.
                rec["status"] = "confirmed" if head_ok else "invalid_repro"
            else:
                # Correctness: the repro asserts correct behaviour, so it must fail on head.
                rec["status"] = ("not_reproduced" if head_ok else
                                 "preexisting" if base_ok is False else "confirmed")
        out.append(rec)
    run.save("verified.json", out)
    run.save("verified-meta.json", {"evidence_sha256": file_digest(run.out / "evidence.json"),
                                    "verified_sha256": file_digest(run.out / "verified.json")})
    tally = {}
    for r in out:
        tally[r["status"]] = tally.get(r["status"], 0) + 1
    print(f"[verify] {a.label}: {tally}")


# ------------------------------------------------------------------ check
def cmd_check(a):
    """Stage 2 exit gate: one build + test run on the (fixed) head."""
    run = Run(a.label)
    (run.out / "check.json").unlink(missing_ok=True)
    head = side_tests(run, "head")
    fails = [k for s in ("upstream", "ours") for k, v in head[s].items() if v is False]
    errors = [s for s, result in head["suites"].items() if result["status"] == "error"]
    dirty = bool(git("status", "--porcelain", cwd=run.wt("head")))
    res = {"build": head["build"], "failed_tests": fails,
           "status": "incomplete" if errors or dirty else "pass" if head["build"] and not fails else "fail",
           "head_sha": git("rev-parse", "HEAD", cwd=run.wt("head")),
           "dirty": dirty, "suite_errors": errors, "suites": head["suites"], "identity": identity(run)}
    run.save("check.json", res)
    print(f"[check] {a.label}: {res['status']} (failed: {fails or 'none'})")


# -------------------------------------------------------------------- e2e
def fetch_corpus(name, cfg, mode):
    dest = FP / "work" / "corpora" / f"{name}@{cfg['commit'][:7]}"
    stamp = dest / f".done-v2-{mode}"
    if stamp.exists():
        return dest
    if not (dest / ".git").exists():
        dest.mkdir(parents=True, exist_ok=True)
        git("init", "-q", cwd=dest)
        git("remote", "add", "origin", cfg["url"], cwd=dest)
    # `git init` + filtered fetch does not configure a promisor remote like
    # `git clone --filter` does. Checkout must be able to fetch missing blobs.
    git("config", "remote.origin.promisor", "true", cwd=dest)
    git("config", "remote.origin.partialclonefilter", "blob:none", cwd=dest)
    # Ignore the host's autocrlf default. Explicit corpus .gitattributes still
    # define the CRLF fixtures; other text files use LF on every platform.
    git("config", "core.autocrlf", "false", cwd=dest)
    git("config", "core.eol", "lf", cwd=dest)
    git("fetch", "-q", "--depth", "1", "--filter=blob:none", "origin", cfg["commit"], cwd=dest)
    if name == "pollock":
        listing = git("ls-tree", "--name-only", cfg["commit"], "polluted_files/csv/", cwd=dest).splitlines()
        stems = [Path(p).stem for p in listing]
        rx = re.compile(cfg["full_regex"])
        wanted = set(cfg["minimal"]) | ({s for s in stems if rx.match(s)} if mode == "full" else set())
        paths = [p for s in sorted(wanted) for p in
                 (f"polluted_files/csv/{s}.csv", f"polluted_files/clean/{s}.csv",
                  f"polluted_files/parameters/{s}.csv_parameters.json")]
    else:
        paths = cfg["paths"]
    # .gitattributes first: csv-spectrum declares `*_crlf.csv eol=crlf`, which
    # git only honours if the attributes file is present at checkout time.
    if ".gitattributes" in paths:
        git("checkout", "-q", cfg["commit"], "--", ".gitattributes", cwd=dest)
        paths = [p for p in paths if p != ".gitattributes"]
    for i in range(0, len(paths), 200):
        git("-c", "advice.detachedHead=false", "checkout", "-q", cfg["commit"], "--", *paths[i:i + 200], cwd=dest)
    git("checkout-index", "--all", "--force", cwd=dest)
    stamp.write_text(cfg["commit"])
    return dest


def cmd_e2e(a):
    run = Run(a.label)
    suffix = f"-{a.platform_tag}" if a.platform_tag else ""
    (run.out / f"e2e{suffix}.json").unlink(missing_ok=True)
    corp_json = HERE / "e2e" / "corpora.json"
    corpora = json.loads(corp_json.read_text())
    cdir = run.dir / "corpora-links"
    shutil.rmtree(cdir, ignore_errors=True)
    cdir.mkdir(parents=True)
    unavailable = {}
    for name in ("csv_spectrum", "pollock"):
        try:
            src = fetch_corpus(name, corpora[name], a.mode)
            shutil.copytree(src, cdir / name, ignore=shutil.ignore_patterns(".git"))
        except (SystemExit, OSError, subprocess.SubprocessError) as exc:
            unavailable[name] = str(exc)[-300:]

    def side(s):
        out = run.dir / f"e2e-{s}.json"
        out.unlink(missing_ok=True)
        try:
            rc, log = run.py(s, [HERE / "e2e" / "run_e2e.py", "--corpora-dir", cdir, "--corpora-json", corp_json,
                                 "--mode", a.mode, "--out", out], timeout=1800)
        except (OSError, subprocess.TimeoutExpired) as exc:
            return {}, str(exc)
        run.save(f"e2e-{s}.log", log)
        if rc or not out.exists():
            return {}, log
        return {c["id"]: c for c in json.loads(out.read_text("utf-8"))["checks"]}, log

    with cf.ThreadPoolExecutor(2) as pool:
        (base, _), (head, head_log) = pool.map(side, SIDES)
    if not head:
        raise SystemExit(f"E2E runner failed on head:\n{head_log}")
    rows = []
    for cid in sorted(set(base) | set(head)):
        b, h = base.get(cid, {}), head.get(cid, {})
        suite = (h or b).get("suite")
        hb = None if suite in ("spectrum", "pollock") and suite.replace("spectrum", "csv_spectrum") in unavailable \
            else h.get("ok")
        rows.append({"id": cid, "suite": suite, "base": b.get("ok"), "head": hb,
                     "status": classify(b.get("ok"), hb), "note": note(b.get("ok"), hb),
                     "detail_base": b.get("detail", ""), "detail_head": h.get("detail", "")})
    for name, why in unavailable.items():
        rows.append({"id": f"{name}/*", "suite": name, "base": None, "head": None, "status": "not_run",
                     "note": "corpus unreachable", "detail_base": "", "detail_head": why})
    res = {"mode": a.mode, "platform": platform.platform(), "platform_system": platform.system(),
           "python": platform.python_version(), "checks": rows, "identity": identity(run),
           "runner_complete": bool(base) and bool(head),
           "dirty": any(bool(git("status", "--porcelain", cwd=run.wt(s))) for s in SIDES)}
    suffix = f"-{a.platform_tag}" if a.platform_tag else ""
    run.save(f"e2e{suffix}.json", res)
    counts = {s: sum(r["status"] == s for r in rows) for s in ("pass", "fail", "preexisting", "not_run")}
    print(f"[e2e] {a.label} ({a.mode}, {platform.system()}): {counts}")


# ----------------------------------------------------------------- report
STATUSES = ("pass", "fail", "preexisting", "not_run")
REQUIRED_E2E_SUITES = {"spectrum", "pollock", "downstream"}
# Only this pinned corpus defect is an accepted exclusion. Network/import
# failures and new omissions require investigation, not a blanket waiver.
ALLOWED_E2E_NOT_RUN = {"spectrum/location_coordinates": "corpus defect"}


def incomplete_reasons(run, ev, ver, chk, e2es):
    reasons = []
    if not ev:
        reasons.append("evidence.json missing")
    else:
        for side in SIDES:
            runs = ev.get("test_runs", {}).get(side, {})
            for suite in ("upstream", "ours"):
                if runs.get(suite, {}).get("status") not in ("pass", "fail"):
                    reasons.append(f"evidence {side}/{suite} did not execute successfully")
    if ver is None:
        reasons.append("verified.json missing (an explicit empty list is valid)")
    else:
        meta = run.load("verified-meta.json", {})
        for file, key in (("evidence.json", "evidence_sha256"), ("verified.json", "verified_sha256")):
            path = run.out / file
            if not path.exists() or meta.get(key) != file_digest(path):
                reasons.append(f"verification not bound to current {file}")
        if any(f.get("status") in ("unverifiable", "invalid_repro") for f in ver):
            reasons.append("review includes an unverifiable finding or invalid reproduction")
    if not chk or chk.get("status") not in ("pass", "fail"):
        reasons.append("build/test check missing or incomplete")
    elif chk.get("dirty") or not chk.get("identity"):
        reasons.append("check has dirty sources or no source/test fingerprint")
    if chk:
        for suite in ("upstream", "ours"):
            result = chk.get("suites", {}).get(suite, {})
            if result.get("status") not in ("pass", "fail") or not result.get("executed", 0):
                reasons.append(f"check {suite} did not execute successfully")
    if not e2es:
        reasons.append("E2E results missing")
    for name, e in e2es.items():
        if not e.get("runner_complete") or e.get("dirty"):
            reasons.append(f"{name}: runner incomplete or sources dirty")
        if not e.get("identity") or e.get("identity") != (chk or {}).get("identity"):
            reasons.append(f"{name}: source/test fingerprint differs from final check")
        checks = e.get("checks", [])
        missing = REQUIRED_E2E_SUITES - {c["suite"] for c in checks if c.get("status") in STATUSES}
        if missing:
            reasons.append(f"{name}: required suites missing: {', '.join(sorted(missing))}")
        for c in checks:
            allowed = ALLOWED_E2E_NOT_RUN.get(c["id"])
            if c.get("status") not in STATUSES or (c["status"] == "not_run" and
                    not (allowed and c.get("detail_head", "").startswith(allowed))):
                reasons.append(f"{name}: required check unavailable: {c['id']}")
    return reasons


def cmd_report(a):
    run = Run(a.label)
    ev = run.load("evidence.json")
    ver = run.load("verified.json")
    chk = run.load("check.json")
    e2es = {p.stem: json.loads(p.read_text("utf-8")) for p in sorted(run.out.glob("e2e*.json"))}
    incomplete = incomplete_reasons(run, ev, ver, chk, e2es)
    verification_ran = ver is not None
    ver = ver or []
    ev = ev or {"meta": run.meta, "changed_files": []}
    m = dict(label=a.label, base_ref="unknown", head_ref="unknown", base_sha="unknown", head_sha="unknown")
    m.update(ev["meta"])
    L = [f"# After-change report — `{m['label']}`", "",
         f"- base: `{m['base_ref']}` @ `{m['base_sha'][:10]}`",
         f"- head: `{m['head_ref']}` @ `{m['head_sha'][:10]}`",
         f"- changed: {', '.join(ev['changed_files'])}", ""]

    L += ["## 1 · Review", "", "Evidence: [`evidence.md`](evidence.md). Findings after the verifier and repro run:", ""]
    if ver:
        L += ["| id | from | category | sev | status | claim |", "|---|---|---|---|---|---|"]
        for f in ver:
            claim = f["claim"].replace("|", "\\|").replace("\n", " ")[:160]
            why = f" — _{f['verifier_reason'][:120]}_" if f.get("verifier_reason") else ""
            L.append(f"| {f['id']} | {f['reviewer']} | {f['category']} | {f['severity']} | **{f['status']}** | {claim}{why} |")
    else:
        L.append("_verify completed: no findings_" if verification_ran else "_verify not run_")
    surviving = [f for f in ver if f["status"] == "confirmed"]
    fixes = {x["finding"]: x for x in run.load("fixes.json", [])}
    open_ = [f for f in surviving if fixes.get(f["id"], {}).get("status") not in ("fixed", "deferred")]
    deferred = [f for f in surviving if fixes.get(f["id"], {}).get("status") == "deferred"]
    L += ["", f"Surviving (confirmed): **{len(surviving)}** — fixed {len(surviving) - len(open_) - len(deferred)}, "
          f"deferred {len(deferred)}, open {len(open_)}", ""]

    L += ["## 2 · Fix", ""]
    if chk:
        L += [f"- build + tests once on head `{chk['head_sha'][:10]}`: **{chk['status']}**"
              + (f" (failed: {', '.join(chk['failed_tests'])})" if chk["failed_tests"] else "")]
        L += [f"- **{x['finding']}** ({x.get('status', 'fixed')}): {x['action']}" for x in fixes.values()]
        after = run.load("evidence-after-fix.json")
        if after and "mutation" in ev:
            before_mu, after_mu = ev["mutation"]["head"], after["mutation"]["head"]
            if before_mu.get("status") == after_mu.get("status") == "ran":
                b, c = before_mu["stats"], after_mu["stats"]
                L.append(f"- mutation on head `_csv.py`: killed {b['killed']}/{b['total']} before fix → "
                         f"{c['killed']}/{c['total']} after (see `evidence-after-fix.md`)")
    else:
        L.append("- not_run (no editor step recorded)")
    L += [""]

    L += ["## 3 · E2E (real-world files + real application)", ""]
    for name, e in e2es.items():
        L += [f"### `{name}` — {e['mode']} on {e['platform']}, Python {e['python']}", "",
              "| suite | " + " | ".join(STATUSES) + " |", "|---|---|---|---|---|"]
        for suite in sorted({r["suite"] for r in e["checks"]}):
            rs = [r for r in e["checks"] if r["suite"] == suite]
            L.append(f"| {suite} | " + " | ".join(str(sum(r["status"] == s for r in rs)) for s in STATUSES) + " |")
        notable = [r for r in e["checks"] if r["status"] != "pass" or r["note"] or r["detail_base"] != r["detail_head"]]
        if notable:
            L += ["", "| check | status | note | base | head |", "|---|---|---|---|---|"]
            for r in notable:
                L.append(f"| `{r['id']}` | **{r['status']}** | {r['note']} | {r['detail_base'][:90]} | {r['detail_head'][:90]} |")
        L.append("")

    blocking = len(open_) + sum(r["status"] == "fail" for e in e2es.values() for r in e["checks"])
    blocking += (chk or {}).get("status") == "fail"
    verdict = "BLOCKED" if blocking else "INCOMPLETE" if incomplete else "READY"
    L += ["## Verdict", "", f"**{verdict}** — blocking items: {blocking}"]
    if incomplete:
        L += ["", "Missing or invalid evidence:"] + [f"- {reason}" for reason in incomplete]
    if deferred:
        L += ["", "Deferred to the change's owners (not blocking, must be answered):"]
        L += [f"- **{f['id']}**: {f['claim']}" for f in deferred]
    L.append("")
    path = run.save("report.md", "\n".join(L))
    run.save("report.json", {"verdict": verdict, "blocking": blocking, "incomplete_reasons": incomplete})
    print(f"[report] {a.label}: {verdict} -> {path}")
    if getattr(a, "strict", False) and verdict != "READY":
        sys.exit(1)


# ------------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    def add(name, fn, **extra):
        p = sub.add_parser(name)
        p.add_argument("--label", required=True)
        for flag, kw in extra.items():
            p.add_argument(flag, **kw)
        p.set_defaults(fn=fn)
        return p

    prep = {"--base": {"default": "master"}, "--head": {"default": None},
            "--head-patch": {"default": None}, "--merge-base": {"action": "store_true"}}
    e2e = {"--mode": {"choices": ["minimal", "full"], "default": "minimal"},
           "--platform-tag": {"default": ""}}
    add("prepare", cmd_prepare, **prep)
    add("evidence", cmd_evidence, **{"--tag": {"default": "", "help": "e.g. after-fix: keep the review-time evidence"}})
    add("verify", cmd_verify)
    add("check", cmd_check)
    add("e2e", cmd_e2e, **e2e)
    strict = {"--strict": {"action": "store_true", "help": "exit 1 unless READY (CI gate)"}}
    add("report", cmd_report, **strict)

    def all_(a):
        for fn in (cmd_prepare, cmd_evidence, cmd_verify, cmd_check, cmd_e2e, cmd_report):
            fn(a)
    add("all", all_, **prep, **e2e, **strict)
    a = ap.parse_args()
    if a.cmd == "prepare" or a.cmd == "all":
        if not a.head and not a.head_patch:
            ap.error("--head or --head-patch is required")
    a.fn(a)


if __name__ == "__main__":
    main()
