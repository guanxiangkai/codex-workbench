"""更新检测的负向回归：未知版本、缺验收、删字段和新增必填必须挡住。"""

import json
from pathlib import Path
import plistlib
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from codex_workbench.native_compatibility import NATIVE_CASES, PROTOCOL_CASES, evaluate_upgrade, protocol_contract
from codex_workbench.native_compatibility import NEXT_REQUEST_CASE, RETRY_CASE, _shape, desktop_acceptance, file_digest


class NativeCompatibilityTests(unittest.TestCase):
    artifacts = {'cli_sha256': 'a' * 64, 'desktop_sha256': 'b' * 64, 'candidate_sha256': 'c' * 64}

    def reviewed_receipt(self):
        return {
            'artifacts': self.artifacts,
            'cases': {case: True for case in NATIVE_CASES},
            'same_turn_request_trace': {
                'before': {'thread': 'chat', 'turn': 'turn1', 'request': 'r1',
                           'account': 'A', 'tool_call_id': 'tool1'},
                'selected_before_next_request': 'B',
                'after': {'thread': 'chat', 'turn': 'turn1', 'request': 'r2',
                          'account': 'B', 'tool_result_for': 'tool1', 'completed': True},
                'http503_retry': {'thread': 'chat', 'turn': 'turn1', 'request': 'r2',
                                  'http_status': 503, 'failed_attempt': 1, 'attempt': 2,
                                  'selected_before_retry': 'B', 'account': 'B'},
            },
        }

    def test_503_retry_must_match_request_attempt_and_observed_selection(self):
        for change, expected in [({'account': 'A'}, False), ({'thread': 'other'}, None),
                                 ({'request': 'r1'}, None), ({'attempt': 1}, None),
                                 ({'http_status': 429}, None), ({'selected_before_retry': 'A'}, None)]:
            with self.subTest(change=change):
                receipt = self.reviewed_receipt()
                receipt['same_turn_request_trace']['http503_retry'].update(change)
                result = desktop_acceptance(receipt, self.artifacts)
                self.assertIs(result['account_cases'][RETRY_CASE], expected)
                self.assertFalse(result['native_acceptance_passed'])

    def test_existing_receipt_without_503_observation_is_unverified(self):
        receipt = self.reviewed_receipt()
        del receipt['same_turn_request_trace']['http503_retry']
        self.assertIn(RETRY_CASE, desktop_acceptance(receipt, self.artifacts)['unverified_cases'])

    def test_failed_browser_with_working_accounts_and_replaced_candidate(self):
        checks = {case: True for case in PROTOCOL_CASES}
        native = self.reviewed_receipt()
        native['cases']['desktop_browser_page_read'] = False
        result = evaluate_upgrade({}, {}, checks, native, artifacts=self.artifacts)
        self.assertTrue(all(result['account_cases'].values()))
        self.assertIs(result['browser_page_read'], False)
        self.assertFalse(result['native_routing_ready'])
        replaced = {**self.artifacts, 'candidate_sha256': 'd' * 64}
        result = evaluate_upgrade({}, {}, checks, native, artifacts=replaced)
        self.assertIsNone(result['browser_page_read'])
        self.assertFalse(result['artifacts_matched'])
        self.assertEqual(set(result['unverified_cases']), NATIVE_CASES)

    def test_checkbox_alone_does_not_prove_which_account_answered(self):
        receipt = self.reviewed_receipt()
        del receipt['same_turn_request_trace']
        result = desktop_acceptance(receipt, self.artifacts)
        self.assertIn(NEXT_REQUEST_CASE, result['unverified_cases'])
        self.assertFalse(result['native_acceptance_passed'])

    def test_desktop_only_reads_candidate_bytes_without_executing_them(self):
        validator = Path(__file__).resolve().parents[1] / 'validate_native_compatibility.py'
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            app = root / 'Sample.app'
            resources = app / 'Contents' / 'Resources'
            cli = resources / 'codex-cli/CodexCLI.app/Contents/MacOS/codex'
            cli.parent.mkdir(parents=True)
            cli.write_bytes(b'embedded')
            (app / 'Contents/Info.plist').write_bytes(plistlib.dumps({
                'CFBundleShortVersionString': 'test', 'CFBundleVersion': '1'}))
            archive = resources / 'app.asar'
            archive.write_bytes(b'desktop')
            candidate = root / 'candidate'
            candidate.write_bytes(b'candidate')
            receipt = self.reviewed_receipt()
            receipt['artifacts'] = {'cli_sha256': file_digest(cli), 'desktop_sha256': file_digest(archive),
                                    'candidate_sha256': file_digest(candidate)}
            receipt_path = root / 'receipt.json'
            receipt_path.write_text(json.dumps(receipt))
            command = [sys.executable, str(validator), '--app', str(app), '--desktop-only',
                       '--native-acceptance', str(receipt_path), '--candidate', str(candidate)]
            for label, expected in [('matching', 0), ('replacement', 2)]:
                if label == 'replacement':
                    candidate.write_bytes(b'other')
                report = root / (label + '.json')
                result = subprocess.run([*command, '--report', str(report)], capture_output=True, text=True)
                self.assertEqual(result.returncode, expected, result.stderr)
                decision = json.loads(report.read_text())['decision']
                self.assertIs(decision['native_acceptance_passed'], expected == 0)

    def test_wrong_account_or_failed_response_after_tool_is_a_failure(self):
        for changed in [{'account': 'A'}, {'completed': False}]:
            with self.subTest(changed=changed):
                receipt = self.reviewed_receipt()
                receipt['same_turn_request_trace']['after'].update(changed)
                result = desktop_acceptance(receipt, self.artifacts)
                self.assertIn(NEXT_REQUEST_CASE, result['failed_cases'])
                self.assertFalse(result['native_acceptance_passed'])

    def test_retry_another_turn_or_unrelated_tool_is_inconclusive(self):
        for changed in [{'request': 'r1'}, {'thread': 'other'}, {'turn': 'turn2'},
                        {'tool_result_for': 'other'}, {'account': ''}, {'completed': 1}]:
            with self.subTest(changed=changed):
                receipt = self.reviewed_receipt()
                receipt['same_turn_request_trace']['after'].update(changed)
                result = desktop_acceptance(receipt, self.artifacts)
                self.assertIn(NEXT_REQUEST_CASE, result['unverified_cases'])
                self.assertFalse(result['native_acceptance_passed'])

    def test_protocol_success_without_native_acceptance_does_not_enable_routing(self):
        result = evaluate_upgrade({'a': 1}, {'a': 1}, {case: True for case in PROTOCOL_CASES})
        self.assertTrue(result['protocol_compatible'])
        self.assertTrue(result['isolated_behavior_passed'])
        self.assertFalse(result['native_routing_ready'])

    def test_missing_behavior_check_does_not_count_as_pass(self):
        accepted = {'artifacts': self.artifacts, 'cases': {case: True for case in NATIVE_CASES}}
        self.assertFalse(evaluate_upgrade({}, {}, {'first_turn_completed': True}, accepted, artifacts=self.artifacts)['native_routing_ready'])

    def test_new_native_version_invalidates_old_acceptance(self):
        accepted = {'artifacts': self.artifacts, 'cases': {case: True for case in NATIVE_CASES}}
        updated = {**self.artifacts, 'desktop_sha256': 'c' * 64}
        self.assertFalse(evaluate_upgrade({}, {}, {case: True for case in PROTOCOL_CASES}, accepted, artifacts=updated)['native_routing_ready'])

    def test_protocol_change_is_blocked_even_with_native_evidence(self):
        accepted = {'artifacts': self.artifacts, 'cases': {case: True for case in NATIVE_CASES}}
        result = evaluate_upgrade({'request': 'old'}, {'request': 'new'}, {case: True for case in PROTOCOL_CASES}, accepted, artifacts=self.artifacts)
        self.assertEqual(['request'], result['changed_contracts'])
        self.assertFalse(result['native_routing_ready'])

    def test_exact_artifacts_and_all_evidence_are_required(self):
        accepted = self.reviewed_receipt()
        checks = {case: True for case in PROTOCOL_CASES}
        self.assertTrue(evaluate_upgrade({}, {}, checks, accepted, artifacts=self.artifacts)['native_routing_ready'])
        del accepted['cases']['prewarm_default_change']
        self.assertFalse(evaluate_upgrade({}, {}, checks, accepted, artifacts=self.artifacts)['native_routing_ready'])

    def test_irrelevant_optional_field_is_compatible_but_required_is_not(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            request = root / 'SampleParams.json'
            schema = {'properties': {'id': {'type': 'string'}}, 'required': ['id']}
            (root / 'ClientRequest.json').write_text(json.dumps({'oneOf': [{'properties': {'method': {'enum': ['sample']}}}]}))
            with patch('codex_workbench.native_compatibility.FIELDS', {'SampleParams': ['id']}), patch('codex_workbench.native_compatibility.METHODS', {'sample'}):
                request.write_text(json.dumps(schema)); before = protocol_contract(root)
                schema['description'] = 'New documentation'
                schema['properties']['optional'] = {'type': 'string'}
                request.write_text(json.dumps(schema)); self.assertEqual(before, protocol_contract(root))
                schema['required'].append('optional')
                request.write_text(json.dumps(schema)); self.assertNotEqual(before, protocol_contract(root))
                del schema['properties']['id']
                request.write_text(json.dumps(schema))
                with self.assertRaisesRegex(ValueError, 'Missing protocol field'):
                    protocol_contract(root)

    def test_removal_of_method_is_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / 'ClientRequest.json').write_text('{"oneOf": []}')
            with patch('codex_workbench.native_compatibility.FIELDS', {}):
                with self.assertRaisesRegex(ValueError, 'Missing protocol methods'):
                    protocol_contract(root)

    def test_description_property_is_data_not_schema_documentation(self):
        before = {'type': 'object', 'properties': {'description': {'type': 'string'}}}
        after = {'type': 'object', 'properties': {'description': {'type': 'integer'}}}
        self.assertNotEqual(_shape({}, before), _shape({}, after))
