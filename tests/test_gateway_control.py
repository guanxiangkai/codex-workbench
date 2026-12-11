"""仅恢复工具自己的 provider 选择，不覆盖用户的其他配置。"""
import contextlib
import importlib.util
import io
import json
import os
from pathlib import Path
import sqlite3
import tempfile
import tomllib
import unittest
from unittest.mock import MagicMock, patch


class GatewayReactivationTests(unittest.TestCase):
    def test_registered_host_target_preserves_link_and_rejects_retarget(self):
        source = Path(__file__).resolve().parents[1] / 'gateway_control.py'
        spec = importlib.util.spec_from_file_location('gateway_host_config_test', source)
        module = importlib.util.module_from_spec(spec)
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory).resolve()
            with patch.object(Path, 'home', return_value=home):
                spec.loader.exec_module(module)
                module.CONFIG.parent.mkdir()
                target = home / 'host-config.toml'
                target.write_text('model="old"\n')
                module.CONFIG.symlink_to(target)
                with self.assertRaises(ValueError):
                    module.config_target()
                module.replace_config(target.read_bytes(), b'model="new"\n', target)
                self.assertTrue(module.CONFIG.is_symlink())
                self.assertEqual(module.CONFIG.read_text(), 'model="new"\n')
                other = home / 'other.toml'
                other.write_bytes(target.read_bytes())
                module.CONFIG.unlink()
                module.CONFIG.symlink_to(other)
                with self.assertRaises(ValueError):
                    module.replace_config(target.read_bytes(), b'model="wrong"\n', target)
                self.assertEqual(other.read_bytes(), target.read_bytes())

    def test_prepare_defaults_to_dynamic_and_explicitly_migrates_legacy_policy(self):
        cases = ((None, None, 'registered_accounts'),
                 ('fixed', None, 'fixed'),
                 ('fixed', 'registered_accounts', 'registered_accounts'),
                 (None, 'fixed', 'fixed'))
        for existing, override, expected in cases:
            with self.subTest(existing=existing, override=override), tempfile.TemporaryDirectory() as directory:
                home = Path(directory)
                data = home / 'Library/Application Support/CodexWorkbench'
                root = data / 'model-gateway'
                root.mkdir(parents=True, mode=0o700)
                (home / 'Library/LaunchAgents').mkdir(parents=True)
                if existing:
                    (root / 'settings.json').write_text(json.dumps({'account_policy': existing}))
                with sqlite3.connect(data / 'workbench.sqlite3') as db:
                    db.execute('CREATE TABLE execution_accounts(id TEXT,codex_home TEXT,subject_id TEXT)')
                    db.execute('INSERT INTO execution_accounts VALUES(?,?,?)',
                               ('current', str(home / '.codex'), 'synthetic-current'))
                source = Path(__file__).resolve().parents[1] / 'gateway_control.py'
                spec = importlib.util.spec_from_file_location('gateway_policy_under_test', source)
                module = importlib.util.module_from_spec(spec)
                environment = {} if override is None else {'WORKBENCH_GATEWAY_ACCOUNT_POLICY': override}
                with patch.dict(os.environ, environment, clear=True), patch.object(Path, 'home', return_value=home):
                    spec.loader.exec_module(module)
                    with patch.object(module, 'resolve_gateway_cli', return_value=Path('/synthetic/codex')), contextlib.redirect_stdout(io.StringIO()):
                        module.prepare()
                settings = json.loads((root / 'settings.json').read_text())
                self.assertEqual(settings['account_policy'], expected)
                self.assertEqual(settings['authorized_account_ids'], ['current'])
                self.assertEqual(settings['accounts'][0]['subject_id'], 'synthetic-current')

    def test_activation_migrates_owned_provider_and_preserves_native_thread_identity(self):
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory)
            source = Path(__file__).resolve().parents[1] / 'gateway_control.py'
            spec = importlib.util.spec_from_file_location('gateway_control_under_test', source)
            module = importlib.util.module_from_spec(spec)
            with patch.object(Path, 'home', return_value=home):
                spec.loader.exec_module(module)
            module.ROOT.mkdir(parents=True)
            module.CONFIG.parent.mkdir(parents=True)
            (module.ROOT / 'status.json').write_text('{"ready":true}')
            for name in ('subscription-validation', 'builtin-official-cli-validation'):
                (module.ROOT / (name + '.json')).write_text('{"passed":true}')
            response = MagicMock(status=200)
            response.read.return_value = b'{"ready":true}'
            client = MagicMock()
            client.getresponse.return_value = response
            unrelated = 'model = "synthetic-model"\n[features]\napps = true\n[desktop]\nexample = "preserve"\n'
            with patch.object(module.http.client, 'HTTPConnection', return_value=client), contextlib.redirect_stdout(io.StringIO()):
                for before in (unrelated, 'model_provider = "openai"\n' + unrelated,
                               module.TOP + unrelated + module.BOTTOM):
                    module.CONFIG.write_text(before)
                    module.activate()
                    configured = module.CONFIG.read_text()
                    self.assertIsNone(json.loads((module.ROOT / 'activation.json').read_text())['native_reload_required'])
                    parsed = tomllib.loads(configured)
                    self.assertEqual(parsed.get('model_provider', 'openai'), 'openai')
                    self.assertEqual(parsed['openai_base_url'], 'http://127.0.0.1:18742/v1')
                    self.assertFalse(parsed['features']['enable_request_compression'])
                    self.assertTrue(parsed['features']['apps'])
                    module.activate()
                    self.assertEqual(module.CONFIG.read_text(), configured)
                    self.assertFalse(json.loads((module.ROOT / 'activation.json').read_text())['native_reload_required'])
                    self.assertFalse(json.loads((module.ROOT / 'activation.json').read_text())['native_ui_verified'])
                    module.deactivate()
                    restored = tomllib.loads(module.CONFIG.read_text())
                    self.assertEqual(restored, tomllib.loads(before if module.TOP not in before else unrelated))
                modified = (module.TOP + unrelated + module.BOTTOM).replace('request_max_retries = 4', 'request_max_retries = 3')
                module.CONFIG.write_text(modified)
                with self.assertRaisesRegex(ValueError, '未覆盖'):
                    module.activate()
                self.assertEqual(module.CONFIG.read_text(), modified)

    def test_transport_restore_and_foreign_settings_are_protected(self):
        from codex_workbench.gateway_config import enable_builtin, disable_builtin
        for previous in ('true', 'false'):
            original = f'model="synthetic"\n[features]\nenable_request_compression = {previous} # existing\napps=true\n'
            enabled = enable_builtin(original)
            self.assertEqual(disable_builtin(enabled), original)
            with self.assertRaises(ValueError):
                disable_builtin(enabled.replace('enable_request_compression = false\n', 'enable_request_compression = true\n'))
        fresh = disable_builtin(enable_builtin('model="synthetic"\n'))
        self.assertEqual(tomllib.loads(fresh), {'model': 'synthetic', 'features': {}})
        for foreign in ('model_provider="other"\n', 'openai_base_url="https://example.invalid/v1"\n',
                        'features = {apps=true}\n'):
            with self.assertRaises(ValueError):
                enable_builtin(foreign)


if __name__ == '__main__':
    unittest.main()
