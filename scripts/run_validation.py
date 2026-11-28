#!/usr/bin/env python3
"""Portable baseline, project, tooling and proposed upstream test validation."""
import argparse
import datetime
import json
import os
from pathlib import Path
import platform
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tablib', type=Path, required=True)
    parser.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args()
    tb, out = args.tablib.resolve(), args.output_dir.resolve()
    out.mkdir(parents=True, exist_ok=False)
    env = dict(os.environ, PYTHONPATH=str(tb / 'src'), PYTHONUTF8='1',
               PYTHONDONTWRITEBYTECODE='1', COVERAGE_FILE=str(out / '.coverage'))
    def run(name, command, cwd=ROOT):
        proc = subprocess.run([str(x) for x in command], cwd=cwd, env=env,
                              capture_output=True, text=True, encoding='utf-8', errors='replace')
        (out / (name + '.log')).write_text(proc.stdout + proc.stderr, encoding='utf-8')
        return {'name': name, 'command': [str(x) for x in command], 'cwd': str(cwd),
                'returncode': proc.returncode}
    py = sys.executable
    sha = subprocess.check_output(['git', '-C', str(tb), 'rev-parse', 'HEAD'], text=True).strip()
    rows = []
    for name, target, cwd, extra in [
        ('upstream', 'tests', tb, []),
        ('csv_coverage', 'tests/test_tablib.py', tb,
         ['-k', 'CSV', '--cov=tablib', '--cov-branch', '--cov-report=term',
          '--cov-report=json:' + str(out / 'coverage.json')]),
        ('project', ROOT / 'tests', ROOT, []),
        ('upstream_proposal', ROOT / 'upstream/tests', ROOT, []),
    ]:
        rows.append(run(name, [py, '-m', 'pytest', '-q', '-p', 'no:cacheprovider', '-o', 'addopts=',
                               '--junitxml', out / (name + '.xml'), target, *extra], cwd))
        print(name, rows[-1]['returncode'], flush=True)
    rows.append(run('tooling', [py, '-m', 'unittest', 'discover', '-s', 'tests_tooling', '-v']))
    run('dependencies', [py, '-m', 'pip', 'freeze'])
    meta = {'date': datetime.datetime.now(datetime.timezone.utc).isoformat(),
            'platform': platform.platform(), 'python': platform.python_version(), 'tablib_sha': sha,
            'runs': rows, 'status': 'pass' if all(r['returncode'] == 0 for r in rows) else 'fail'}
    (out / 'validation.json').write_text(json.dumps(meta, indent=2), encoding='utf-8')
    return 0 if meta['status'] == 'pass' else 1


if __name__ == '__main__':
    sys.exit(main())
