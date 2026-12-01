"""账户运行时仍隔离账户目录和受控环境变量。"""
import os
import tempfile
import unittest
from pathlib import Path

from codex_workbench.account_runtime import account_environment, validate_account_home


class AccountRuntimeTests(unittest.TestCase):
    def test_account_home_requires_an_isolated_private_directory(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / 'codex-a'
            root.mkdir()
            os.chmod(root, 0o700)
            self.assertEqual(str(root.resolve()), validate_account_home(str(root)))
            with self.assertRaises(ValueError):
                validate_account_home('../escape')

    def test_explicit_account_clears_workbench_selector(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / 'codex-a'
            root.mkdir()
            os.chmod(root, 0o700)
            env = account_environment(str(root), {
                'CODEX_WORKBENCH_ACCOUNT_DB': '/tmp/db',
                'CODEX_WORKBENCH_RUNTIME_RECEIPTS': '/tmp/receipts',
            })
            self.assertEqual(env['CODEX_HOME'], str(root.resolve()))
            self.assertEqual(env['CODEX_WORKBENCH_EXPLICIT_ACCOUNT'], '1')
            self.assertNotIn('CODEX_WORKBENCH_ACCOUNT_DB', env)
            self.assertNotIn('CODEX_WORKBENCH_RUNTIME_RECEIPTS', env)
