import runpy
import unittest
from pathlib import Path

guard = runpy.run_path(str(Path(__file__).with_name('check-search-base.py')))
check = guard['check']


class Snapshot(unittest.TestCase):
    def test_legacy(self):
        for digest in guard['LEGACY']:
            check({}, digest, None)
        with self.assertRaises(ValueError):
            check({}, '9' * 64, None)

    def test_published(self):
        digest = 'e' * 64
        ref = 'c' * 40
        record = {'publication': {'index': digest, 'run': '123', 'ref': ref}}
        run = dict(path='.github/workflows/deploy.yml', event='push', head_branch='main',
                   head_sha=ref, status='completed', conclusion='success', run_attempt=1)
        check(record, digest, lambda n: run if n == '123' else {})
        with self.assertRaises(ValueError):
            check(record, '0' * 64, lambda _: run)
        for change in [dict(conclusion='failure'), dict(status='in_progress'), dict(head_branch='dev'),
                       dict(event='pull_request'), dict(path='ci.yml'), dict(run_attempt=2), dict(head_sha='a' * 40)]:
            with self.assertRaises(ValueError):
                check(record, digest, lambda _: {**run, **change})
