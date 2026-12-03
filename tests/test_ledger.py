import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SKILL = Path(__file__).resolve().parents[1]


class LedgerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.path = self.root / 'jobs.jsonl'

    def run_ledger(self, command, *args, lang='en'):
        env = {k: v for k, v in os.environ.items() if k not in ('LANG', 'LC_ALL', 'LEDGER_LANG')}
        if lang:
            env['LEDGER_LANG'] = lang
        return subprocess.run([sys.executable, str(SKILL / 'lib/ledger.py'), command,
                               str(self.path), *args], capture_output=True, text=True, env=env)

    def write(self, *rows):
        self.path.write_text(''.join(json.dumps(row) + '\n' for row in rows))

    def test_missing_is_failure_not_empty_success(self):
        for command in ['next', 'status', 'pending', 'check']:
            with self.subTest(command=command):
                result = self.run_ledger(command)
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(result.stdout, '')

    def test_empty_is_not_complete(self):
        self.path.touch()
        self.assertNotEqual(self.run_ledger('check').returncode, 0)

    def test_failed_and_pending_are_not_complete(self):
        for status in ['failed', 'pending']:
            self.write(dict(id=1, desc='fixture', status=status, result='fixture'))
            self.assertNotEqual(self.run_ledger('check').returncode, 0)

    def test_done_requires_delivery_record(self):
        for result in [None, '', '   ']:
            self.write(dict(id=1, desc='fixture', status='done', result=result))
            self.assertNotEqual(self.run_ledger('check').returncode, 0)

    def test_invalid_records_rejected(self):
        fixtures = [
            '{broken', 'null\n', '{}\n',
            json.dumps(dict(id=1, desc='fixture', status='unknown')),
            '\n'.join([json.dumps(dict(id=1, desc='fixture', status='done', result='file'))] * 2),
        ]
        for fixture in fixtures:
            self.path.write_text(fixture)
            self.assertNotEqual(self.run_ledger('check').returncode, 0)

    def test_full_workflow_and_existing_progress_survive(self):
        self.assertEqual(self.run_ledger('init', '工作一', '工作二').returncode, 0)
        self.assertEqual(json.loads(self.run_ledger('next').stdout)['id'], 1)
        self.assertEqual(self.run_ledger('mark', '1', 'done', '--result', 'fixture://one').returncode, 0)
        before = self.path.read_bytes()
        self.assertNotEqual(self.run_ledger('init', '替代工作').returncode, 0)
        self.assertEqual(self.path.read_bytes(), before)
        self.assertEqual(json.loads(self.run_ledger('next').stdout)['id'], 2)
        self.assertNotEqual(self.run_ledger('check').returncode, 0)
        self.assertEqual(self.run_ledger('mark', '2', 'done', '--result', 'fixture://two').returncode, 0)
        self.assertEqual(self.run_ledger('check').returncode, 0)
        self.assertEqual(self.run_ledger('next').stdout.strip(), '')

    def test_empty_source_does_not_create_ledger(self):
        source = self.root / 'empty.txt'
        source.write_text('\n')
        self.assertNotEqual(self.run_ledger('init-from-file', str(source)).returncode, 0)
        self.assertFalse(self.path.exists())

    def test_english_by_default(self):
        out = self.run_ledger('init', 'one', 'two', lang=None).stdout
        self.assertIn('Ledger created', out)
        self.assertIn('Progress: 0/2 done, 0 failed, 2 pending', self.run_ledger('status', lang=None).stdout)
        self.assertIn('Ledger check failed', self.run_ledger('check', lang=None).stderr)

    def test_chinese_via_env_and_locale(self):
        self.run_ledger('init', 'one', 'two', lang=None)
        self.assertIn('進度：0/2 完成、0 失敗、2 待做', self.run_ledger('status', lang='zh').stdout)
        self.assertIn('工單未通過', self.run_ledger('check', lang='zh').stderr)
        env = {k: v for k, v in os.environ.items() if k not in ('LC_ALL', 'LEDGER_LANG')}
        env['LANG'] = 'zh_TW.UTF-8'
        r = subprocess.run([sys.executable, str(SKILL / 'lib/ledger.py'), 'status', str(self.path)],
                           capture_output=True, text=True, env=env)
        self.assertIn('進度：', r.stdout)
        self.assertIn('Progress:', self.run_ledger('status', lang='en').stdout)


if __name__ == '__main__':
    unittest.main()
