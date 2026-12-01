import hashlib
import json
import os
import stat
from pathlib import Path
import subprocess
import tempfile
import time
from unittest import TestCase, mock

from codex_workbench.native_account_routing import default_routing_status, launch_verified_runtime


def _fixture_tree_hash(root):
    """Produce the retired staging format without importing its removed script."""
    digest = hashlib.sha256()
    for path in sorted(root.rglob("*")):
        relative = path.relative_to(root)
        info = path.lstat()
        if stat.S_ISDIR(info.st_mode):
            digest.update(b"D\0" + str(relative).encode() + b"\0")
        elif stat.S_ISREG(info.st_mode):
            record = {"kind": "file", "path": str(relative), "length": info.st_size,
                      "mode": stat.S_IMODE(info.st_mode) & 0o111,
                      "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
            digest.update(json.dumps(record, sort_keys=True, separators=(",", ":")).encode() + b"\n")
        else:
            raise AssertionError(f"fixture contains unsupported path: {path}")
    return digest.hexdigest()


class RoutingTests(TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name).resolve()
        self.runtime = self.root / 'native-account-runtime'
        (self.runtime / 'receipts').mkdir(parents=True)
        self.exe = self.root / 'codex-test-build'
        self.exe.write_bytes(b'test native build')
        self.db = self.root / 'workbench.sqlite3'
        self.db.write_bytes(b'test database metadata only')
        self.manifest_path = self.runtime / 'installation.json'
        self.bundle, fingerprint = self.create_desktop_bundle()
        mock.patch('codex_workbench.native_account_routing._DESKTOP_CLI_BUNDLE', self.bundle).start()
        self.manifest = {
            'schema': 1, 'database': str(self.db), 'executable': str(self.exe),
            'sha256': hashlib.sha256(self.exe.read_bytes()).hexdigest(),
            'bundle': fingerprint,
        }
        self.manifest_path.write_text(json.dumps(self.manifest))
        self.receipt_path = self.runtime / 'receipts' / '123.json'
        self.receipt = {
            'schema': 1, 'mode': 'request_account_snapshot', 'pid': 123, 'ppid': 456,
            'executable': str(self.exe), 'database': str(self.db),
            'observed_at_ms': int(time.time() * 1000), 'account_id': 'fixture-A',
            'thread_id': 'fixture-thread', 'response_completed': True,
        }
        self.started = time.time() - 10
        self.process = {
            (123, 'comm='): str(self.exe),
            (123, 'ppid='): '456',
            (456, 'comm='): '/Applications/ChatGPT.app/Contents/MacOS/ChatGPT',
            (123, 'lstart='): time.strftime('%a %b %d %H:%M:%S %Y', time.localtime(self.started)),
        }
        self.ps = mock.patch(
            'codex_workbench.native_account_routing._ps',
            side_effect=lambda pid, field: self.process[(pid, field)],
        ).start()
        self.addCleanup(mock.patch.stopall)

    def save_receipt(self):
        self.receipt_path.write_text(json.dumps(self.receipt))

    def assert_unready(self):
        self.assertFalse(default_routing_status(self.root)['routing_ready'])

    def test_saved_default_without_loaded_runtime_is_unready(self):
        self.assert_unready()
        self.ps.assert_not_called()

    def test_live_desktop_runtime_matches_installed_build(self):
        self.save_receipt()
        self.assertEqual(default_routing_status(self.root), {
            'routing_ready': True, 'routing_reason': None,
            'routing_mode': 'native_request_snapshot',
        })

    def test_live_desktop_runtime_accepts_bundled_helper_with_desktop_parent(self):
        self.save_receipt()
        self.process[(456, 'comm=')] = (
            '/Applications/ChatGPT.app/Contents/Frameworks/Codex Framework.framework/'
            'Versions/158.0.8127.89/Helpers/Codex (Aperitif).app/Contents/MacOS/Codex (Aperitif)'
        )
        self.process[(456, 'ppid=')] = '789'
        self.process[(789, 'comm=')] = '/Applications/ChatGPT.app/Contents/MacOS/ChatGPT'
        self.assertTrue(default_routing_status(self.root)['routing_ready'])

        self.process[(789, 'comm=')] = '/private/tmp/ChatGPT.app/Contents/MacOS/ChatGPT'
        self.assert_unready()

    def test_dead_process_is_unready(self):
        self.save_receipt()
        self.ps.side_effect = subprocess.CalledProcessError(1, 'ps')
        self.assert_unready()

    def test_standalone_probe_is_not_desktop(self):
        self.save_receipt()
        self.process[(456, 'comm=')] = '/usr/bin/python3'
        self.assert_unready()

    def test_claimed_desktop_parent_must_match_actual_parent(self):
        self.save_receipt()
        self.process[(123, 'ppid=')] = '789'
        self.assert_unready()

    def test_reused_pid_does_not_revive_old_receipt(self):
        self.receipt['observed_at_ms'] = int((self.started - 60) * 1000)
        self.save_receipt()
        self.assert_unready()

    def test_matching_basename_is_not_matching_executable(self):
        self.save_receipt()
        self.process[(123, 'comm=')] = self.exe.name
        self.assert_unready()

    def test_changed_binary_invalidates_cached_digest(self):
        self.save_receipt()
        self.assertTrue(default_routing_status(self.root)['routing_ready'])
        self.exe.write_bytes(b'different build')
        self.assert_unready()

    def test_manifest_cannot_select_another_existing_database(self):
        other = self.root / 'other.sqlite3'
        other.write_bytes(b'other')
        self.manifest['database'] = str(other)
        self.manifest_path.write_text(json.dumps(self.manifest))
        self.receipt['database'] = str(other)
        self.save_receipt()
        self.assert_unready()
        self.ps.assert_not_called()

    def test_receipt_must_match_manifest_database_and_binary(self):
        for key in ('database', 'executable'):
            with self.subTest(key=key):
                original = self.receipt[key]
                self.receipt[key] = '/different/path'
                self.save_receipt()
                self.assert_unready()
                self.receipt[key] = original
        self.ps.assert_not_called()

    def test_invalid_and_future_receipts_are_unready(self):
        self.receipt_path.write_text('{')
        self.assert_unready()
        self.receipt['observed_at_ms'] += 60_000
        self.save_receipt()
        self.assert_unready()

    def test_receipt_symlink_and_hardlink_are_rejected(self):
        other = self.root / 'receipt-source.json'
        other.write_text(json.dumps(self.receipt))
        self.receipt_path.symlink_to(other)
        self.assert_unready()
        self.receipt_path.unlink()
        os.link(other, self.receipt_path)
        self.assert_unready()

    def test_oversized_receipt_is_rejected(self):
        self.receipt['padding'] = 'x' * 65536
        self.save_receipt()
        self.assert_unready()

    def test_unrelated_config_does_not_activate_runtime(self):
        config = self.root / 'config.toml'
        config.write_text('openai_base_url="http://127.0.0.1:18742/v1"')
        self.assertFalse(default_routing_status(self.root, config)['routing_ready'])

    def create_desktop_bundle(self):
        bundle = self.root / 'desktop-bundle'
        (bundle / 'bin').mkdir(parents=True)
        (bundle / 'codex-path').mkdir()
        (bundle / 'codex-resources/nested').mkdir(parents=True)
        cli = bundle / 'CodexCLI.app/Contents/MacOS/codex'
        cli.parent.mkdir(parents=True)
        cli.write_bytes(b'embedded cli')
        (bundle / 'codex-package.json').write_text(json.dumps({'version': '1.2.3', 'target': 'x86_64-apple-darwin'}))
        (bundle / 'bin/codex-code-mode-host').write_bytes(b'host')
        (bundle / 'codex-path/rg').write_bytes(b'rg')
        resource = bundle / 'codex-resources/nested/tool'
        resource.write_bytes(b'resource')
        resource.chmod(0o700)
        entries = [[name, hashlib.sha256((bundle / name).read_bytes()).hexdigest()]
                   for name in ('codex-package.json', 'CodexCLI.app/Contents/MacOS/codex',
                                'bin/codex-code-mode-host', 'codex-path/rg')]
        entries.append(['codex-resources', _fixture_tree_hash(bundle / 'codex-resources')])
        wanted = {'version': '1.2.3', 'target': 'x86_64-apple-darwin',
                  'sha256': hashlib.sha256(json.dumps(entries, separators=(',', ':')).encode()).hexdigest()}
        return bundle, wanted

    def upgrade_fixture(self, phase, *, stale=False):
        bundle, wanted = self.bundle, self.manifest['bundle']
        config = self.runtime / 'launchers' / ('a' * 64) / 'config.json'
        config.parent.mkdir(parents=True)
        config.write_text(json.dumps({'bundle': str(bundle), 'runtime': str(self.runtime), 'database': str(self.db)}))
        self.manifest.update(bundle={'version': '1.0.0'}, updater_config=str(config))
        self.manifest_path.write_text(json.dumps(self.manifest))
        status = self.runtime / 'upgrade'
        status.mkdir()
        (status / 'status.json').write_text(json.dumps({
            'schema': 1, 'phase': phase, 'bundle': {'version': '1.0.0'} if stale else wanted,
            'retry_after': 456, 'error': 'internal details',
        }))
        return bundle, wanted

    def test_current_upgrade_pending_is_visible(self):
        self.upgrade_fixture('building')
        value = default_routing_status(self.root)
        self.assertEqual(value['routing_reason'], 'native_runtime_upgrade_pending')
        self.assertEqual(value['upgrade_phase'], 'building')
        self.assertFalse(value['routing_ready'])

    def test_old_blocked_upgrade_is_not_reported(self):
        self.upgrade_fixture('blocked', stale=True)
        self.assertEqual(default_routing_status(self.root)['routing_reason'], 'native_runtime_bundle_mismatch')

    def test_upgrade_invalidates_live_receipt_even_with_unchanged_package_version(self):
        self.save_receipt()
        self.assertTrue(default_routing_status(self.root)['routing_ready'])
        (self.bundle / 'CodexCLI.app/Contents/MacOS/codex').write_bytes(b'updated cli')
        self.ps.reset_mock()
        value = default_routing_status(self.root)
        self.assertFalse(value['routing_ready'])
        self.assertEqual(value['routing_reason'], 'native_runtime_bundle_mismatch')

    def test_installation_without_bundle_binding_cannot_be_ready(self):
        self.save_receipt()
        del self.manifest['bundle']
        self.manifest_path.write_text(json.dumps(self.manifest))
        self.assertEqual(default_routing_status(self.root)['routing_reason'], 'native_runtime_bundle_mismatch')
        self.ps.assert_not_called()

    def test_selection_receipt_without_completed_response_cannot_be_ready(self):
        self.receipt.pop('response_completed')
        self.save_receipt()
        self.assertEqual(default_routing_status(self.root)['routing_reason'], 'native_runtime_receipt_unready')
        self.ps.assert_not_called()

    def test_launcher_never_executes_an_unverified_desktop_build(self):
        bundle, wanted = self.upgrade_fixture('ready')
        executable = self.runtime / 'codex-fixture'
        self.exe.rename(executable)
        executable.chmod(0o700)
        (self.runtime / 'receipts').chmod(0o700)
        self.manifest.update(executable=str(executable), bundle=wanted)
        self.manifest_path.write_text(json.dumps(self.manifest))
        with mock.patch('codex_workbench.native_account_routing._DESKTOP_CLI_BUNDLE', bundle), \
                mock.patch('codex_workbench.native_account_routing.os.execve') as execute:
            launch_verified_runtime(self.root, ['app-server'])
            target, args, env = execute.call_args.args
            self.assertEqual(target, executable)
            self.assertEqual(args, [str(executable), 'app-server'])
            self.assertEqual(env['CODEX_WORKBENCH_ACCOUNT_DB'], str(self.db))
            execute.reset_mock()

            (bundle / 'CodexCLI.app/Contents/MacOS/codex').write_bytes(b'updated embedded cli')
            with self.assertRaisesRegex(ValueError, 'native_runtime_bundle_mismatch'):
                launch_verified_runtime(self.root, ['app-server'])
            execute.assert_not_called()
        self.ps.assert_not_called()

    def test_explicit_account_launch_does_not_inherit_the_default_selector(self):
        executable = self.runtime / 'codex-fixture'
        self.exe.rename(executable)
        executable.chmod(0o700)
        self.manifest['executable'] = str(executable)
        self.manifest_path.write_text(json.dumps(self.manifest))
        environment = {
            'CODEX_WORKBENCH_EXPLICIT_ACCOUNT': '1',
            'CODEX_HOME': str(self.root / 'selected-account'),
            'CODEX_WORKBENCH_ACCOUNT_DB': 'inherited',
            'CODEX_WORKBENCH_RUNTIME_RECEIPTS': 'inherited',
        }
        with mock.patch.dict(os.environ, environment), mock.patch('os.execve') as execute:
            launch_verified_runtime(self.root, ['app-server'])
        child = execute.call_args.args[2]
        self.assertEqual(child['CODEX_HOME'], environment['CODEX_HOME'])
        self.assertNotIn('CODEX_WORKBENCH_ACCOUNT_DB', child)
        self.assertNotIn('CODEX_WORKBENCH_RUNTIME_RECEIPTS', child)

    def test_current_blocked_upgrade_exposes_retry_time_only(self):
        self.upgrade_fixture('blocked')
        value = default_routing_status(self.root)
        self.assertEqual(value['routing_reason'], 'native_runtime_upgrade_blocked')
        self.assertEqual(value['upgrade_retry_after'], 456)
        self.assertNotIn('internal details', json.dumps(value))

    def test_updater_config_cannot_escape_managed_runner(self):
        self.upgrade_fixture('building')
        outside = self.root / 'outside.json'
        outside.write_text(Path(self.manifest['updater_config']).read_text())
        self.manifest['updater_config'] = str(outside)
        self.manifest_path.write_text(json.dumps(self.manifest))
        self.assertEqual(default_routing_status(self.root)['routing_reason'], 'native_runtime_unavailable')
