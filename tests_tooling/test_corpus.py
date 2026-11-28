"""Offline integration tests for platform-independent corpus acquisition."""
import importlib.util
from pathlib import Path
import subprocess
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location('ac_corpus', Path(__file__).resolve().parents[1] / 'after_change/ac.py')
ac = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ac)


class CorpusTests(unittest.TestCase):
    def test_checkout_preserves_lf_and_explicit_crlf_fixtures(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            origin = root / 'origin'
            origin.mkdir()
            def git(*args):
                return subprocess.check_output(['git', '-C', str(origin), *args], text=True, stderr=subprocess.PIPE).strip()
            git('init', '-q')
            git('config', 'core.autocrlf', 'false')
            (origin / '.gitattributes').write_text('*_crlf.csv text eol=crlf\n', encoding='utf-8')
            (origin / 'csvs').mkdir()
            for name in ('normal.csv', 'fixture_crlf.csv'):
                (origin / 'csvs' / name).write_bytes(b'a,b\n1,2\n')
            git('add', '.')
            git('-c', 'user.name=Test', '-c', 'user.email=test@example.invalid', 'commit', '-qm', 'fixture')
            sha = git('rev-parse', 'HEAD')
            cfg = {'url': str(origin), 'commit': sha, 'paths': ['.gitattributes', 'csvs']}
            dest = root / 'work' / 'corpora' / ('csv_spectrum@' + sha[:7])
            dest.mkdir(parents=True)
            subprocess.run(['git', '-C', str(dest), 'init', '-q'], check=True)
            subprocess.run(['git', '-C', str(dest), 'remote', 'add', 'origin', str(origin)], check=True)
            subprocess.run(['git', '-C', str(dest), 'config', 'core.autocrlf', 'true'], check=True)
            with patch.object(ac, 'FP', root):
                got = ac.fetch_corpus('csv_spectrum', cfg, 'minimal')
            self.assertEqual((got / 'csvs/normal.csv').read_bytes(), b'a,b\n1,2\n')
            self.assertEqual((got / 'csvs/fixture_crlf.csv').read_bytes(), b'a,b\r\n1,2\r\n')
            self.assertEqual(subprocess.check_output(['git', '-C', str(got), 'config', 'remote.origin.promisor'], text=True).strip(), 'true')

    def test_identity_ignores_only_checkout_line_ending_conversion(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            file = root / 'test.py'
            run = SimpleNamespace(wt=lambda side: root / side)
            with patch.object(ac, 'OUR_TESTS', root), patch.object(ac, 'git', return_value='tree'):
                file.write_bytes(b'x = 1\n')
                first = ac.identity(run)
                file.write_bytes(b'x = 1\r\n')
                self.assertEqual(first, ac.identity(run))
                file.write_bytes(b'x = 2\n')
                self.assertNotEqual(first, ac.identity(run))
