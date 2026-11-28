#!/usr/bin/env python3
"""Validate the focused upstream proposal on the baseline and four seeded faults."""
import argparse
import json
import os
from pathlib import Path
import sys

from run_mutants import ROOT, apply_mutant, classify_pytest, command, detached_worktree, git


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tablib', type=Path, required=True)
    parser.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args()
    repo, out = args.tablib.resolve(), args.output_dir.resolve()
    out.mkdir(parents=True, exist_ok=False)
    sha = git(repo, 'rev-parse', 'b6a75dc^{commit}')
    rows = []
    patches = [None] + [next((ROOT / 'mutants').glob(prefix + '_*.patch'))
                        for prefix in ('M1', 'M2', 'M5', 'M8')]
    for patch in patches:
        name = patch.stem if patch else 'baseline'
        logs = out / name
        logs.mkdir()
        with detached_worktree(repo, sha, ROOT / 'work' / 'proposal-worktrees') as checkout:
            if patch and not apply_mutant(checkout, patch, logs):
                rows.append({'name': name, 'status': 'invalid'})
                continue
            env = dict(os.environ, PYTHONPATH=str(checkout / 'src'), PYTHONDONTWRITEBYTECODE='1', PYTHONUTF8='1')
            xml = logs / 'pytest.xml'
            argv = [sys.executable, '-m', 'pytest', '-q', '-p', 'no:cacheprovider', '-o', 'addopts=',
                    '--junitxml', xml, ROOT / 'upstream' / 'tests']
            proc = command(argv, cwd=checkout, env=env)
            (logs / 'pytest.log').write_text(proc.stdout + proc.stderr, encoding='utf-8')
            result = classify_pytest(proc.returncode, xml)
            rows.append(dict(result, name=name, command=list(map(str, argv))))
    ok = all(r['status'] == ('survived' if r['name'] == 'baseline' else 'killed') for r in rows)
    data = {'baseline_sha': sha, 'python': sys.version, 'status': 'pass' if ok else 'fail', 'runs': rows}
    (out / 'results.json').write_text(json.dumps(data, indent=2), encoding='utf-8')
    print(json.dumps(data, indent=2))
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
