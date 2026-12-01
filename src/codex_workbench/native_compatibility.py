"""原生账户接入的更新检查；协议通过不能替代真实桌面验收。"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re


# 只比较接入实际依赖的字段；文案和无关可选字段变化不算破坏。
FIELDS = {
    'InitializeParams': ['clientInfo', 'capabilities'],
    'InitializeResponse': ['codexHome'],
    'ThreadStartParams': ['cwd', 'projectId', 'model', 'modelProvider', 'ephemeral'],
    'ThreadStartResponse': ['thread.id', 'thread.path', 'thread.projectId'],
    'TurnStartParams': ['threadId', 'input'],
    'TurnStartResponse': ['turn.id', 'turn.status'],
    'ThreadResumeParams': ['threadId', 'path', 'excludeTurns'],
    'ThreadResumeResponse': ['thread.id', 'thread.path'],
    'ThreadReadParams': ['threadId', 'includeTurns'],
    'ThreadListParams': ['cursor', 'limit', 'archived', 'useStateDbOnly'],
    'ThreadListResponse': ['nextCursor', 'backwardsCursor'],
    'ThreadArchiveParams': ['threadId'],
    'ProjectCreateParams': ['idempotencyKey', 'name', 'roots'],
    'ProjectListParams': ['cursor', 'limit'],
    'ThreadStartedNotification': ['thread.id', 'thread.path'],
    'ServerRequestResolvedNotification': ['requestId', 'threadId'],
}
METHODS = {'initialize', 'thread/start', 'turn/start', 'thread/resume', 'thread/read',
           'thread/list', 'thread/archive', 'project/create', 'project/list'}
NEXT_REQUEST_CASE = 'same_turn_next_request_default_change'
RETRY_CASE = 'http503_retry_uses_selected_account'
ACCOUNT_CASES = {'same_thread_default_change', 'inflight_keeps_account', NEXT_REQUEST_CASE, RETRY_CASE}
BROWSER_CASE = 'desktop_browser_page_read'
NATIVE_CASES = {'new_task_default', 'prewarm_default_change', 'existing_thread_owner',
                'tool_callback_routing', 'inactive_archive', 'restart_resume', 'primary_identity_unchanged',
                BROWSER_CASE} | ACCOUNT_CASES
PROTOCOL_CASES = {'shared_project', 'first_turn_completed', 'first_backend_only', 'same_thread_after_resume',
                  'second_turn_completed', 'new_backend_used', 'previous_context_received', 'visible_in_list',
                  'archive_using_storage_owner', 'no_auth_headers', 'no_tool_execution'}


def file_digest(path: Path) -> str:
    """按块计算版本制品摘要，不读取用户状态或登录材料。"""
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        while chunk := stream.read(1024 * 1024):
            digest.update(chunk)
    return digest.hexdigest()


def _resolve(schema: dict, node: dict) -> dict:
    while '$ref' in node:
        reference = node['$ref']
        if not reference.startswith('#/definitions/'):
            raise ValueError('Unsupported schema reference')
        node = schema['definitions'][reference.rsplit('/', 1)[1]]
    return node


def _shape(schema: dict, node, seen=frozenset()):
    if isinstance(node, list):
        return [_shape(schema, item, seen) for item in node]
    if not isinstance(node, dict):
        return node
    if '$ref' in node:
        reference = node['$ref']
        if reference in seen:
            return {'recursive': reference}
        return _shape(schema, _resolve(schema, node), seen | {reference})
    return {key: ({name: _shape(schema, field, seen) for name, field in value.items()}
                  if key == 'properties' else _shape(schema, value, seen)) for key, value in node.items()
            if key not in {'description', 'title', 'examples', '$schema', 'definitions'}}


def protocol_contract(directory: Path) -> dict:
    """提取官方生成 schema 的相关形状；缺文件或缺字段直接拒绝。"""
    contract = {}
    for name, fields in FIELDS.items():
        paths = list(directory.rglob(name + '.json'))
        if len(paths) != 1:
            raise ValueError(f'Ambiguous or absent schema: {name}')
        schema = json.loads(paths[0].read_text())
        selected = {}
        for field in fields:
            node = schema
            for part in field.split('.'):
                node = _resolve(schema, node).get('properties', {}).get(part)
                if node is None:
                    raise ValueError(f'Missing protocol field: {name}.{field}')
            selected[field] = _shape(schema, node)
        # 新增必填入参会破坏现有调用，即使其不是此前选择的字段。
        if name.endswith('Params'):
            selected['$required'] = sorted(schema.get('required', []))
        contract[name] = selected
    requests = json.loads((directory / 'ClientRequest.json').read_text())
    methods = {method for variant in requests.get('oneOf', [])
               for method in variant.get('properties', {}).get('method', {}).get('enum', [])}
    missing = METHODS - methods
    if missing:
        raise ValueError('Missing protocol methods: ' + ', '.join(sorted(missing)))
    contract['methods'] = sorted(METHODS)
    return contract


def next_request_account(trace: dict | None) -> bool | None:
    """用模型侧的两条请求记录关联工具往返。缺少可比记录时返回未知。"""
    if not isinstance(trace, dict):
        return None
    before, after = trace.get('before'), trace.get('after')
    selected = trace.get('selected_before_next_request')
    if not isinstance(before, dict) or not isinstance(after, dict) or not isinstance(selected, str) or not selected.strip():
        return None
    for request, tool_field in ((before, 'tool_call_id'), (after, 'tool_result_for')):
        for field in ('thread', 'turn', 'request', 'account', tool_field):
            if not isinstance(request.get(field), str) or not request[field].strip():
                return None
    if (before['thread'] != after['thread'] or before['turn'] != after['turn']
            or before['request'] == after['request'] or before['account'] == selected
            or before['tool_call_id'] != after['tool_result_for']):
        return None
    if type(after.get('completed')) is not bool:
        return None
    return after['completed'] and after['account'] == selected


def retry_account(trace: dict | None) -> bool | None:
    """Check the next wire attempt for the tool-result request that received a 503."""
    if next_request_account(trace) is None:
        return None
    after = trace['after']
    retry = trace.get('http503_retry')
    if not isinstance(retry, dict) or any(retry.get(key) != after[key] for key in ('thread', 'turn', 'request')):
        return None
    failed_attempt, next_attempt = retry.get('failed_attempt'), retry.get('attempt')
    if (type(retry.get('http_status')) is not int or retry['http_status'] != 503
            or type(failed_attempt) is not int or type(next_attempt) is not int
            or failed_attempt < 1 or next_attempt != failed_attempt + 1):
        return None
    if retry.get('selected_before_retry') != trace['selected_before_next_request']:
        return None
    account = retry.get('account')
    if not isinstance(account, str) or not account.strip():
        return None
    return account == retry['selected_before_retry']


def desktop_acceptance(native: dict | None, artifacts: dict | None) -> dict:
    """只采纳这组桌面、内置 CLI、待验执行器的现场结果；未知与实测失败分别报告。"""
    expected = (native or {}).get('artifacts')
    cases = (native or {}).get('cases')
    hashes = ('desktop_sha256', 'cli_sha256', 'candidate_sha256')
    matched = isinstance(artifacts, dict) and isinstance(expected, dict) and all(
        isinstance(artifacts.get(key), str) and re.fullmatch('[0-9a-f]{64}', artifacts[key])
        and expected.get(key) == artifacts[key] for key in hashes)
    results = dict(cases) if matched and isinstance(cases, dict) else {}
    if matched and results.get(NEXT_REQUEST_CASE) is not False:
        results[NEXT_REQUEST_CASE] = next_request_account(native.get('same_turn_request_trace'))
    if matched and results.get(RETRY_CASE) is not False:
        results[RETRY_CASE] = retry_account(native.get('same_turn_request_trace'))
    failed = sorted(case for case in NATIVE_CASES if results.get(case) is False)
    missing = sorted(case for case in NATIVE_CASES if type(results.get(case)) is not bool)
    return {'artifacts_matched': matched, 'failed_cases': failed, 'unverified_cases': missing,
            'account_cases': {case: results.get(case) if case not in missing else None
                              for case in sorted(ACCOUNT_CASES)},
            'browser_page_read': results.get(BROWSER_CASE) if BROWSER_CASE not in missing else None,
            'native_acceptance_passed': matched and not failed and not missing}


def evaluate_upgrade(baseline: dict, observed: dict, checks: dict,
                     native_acceptance: dict | None = None, *, artifacts: dict | None = None) -> dict:
    """同时要求协议、隔离行为与准确版本的原生验收；任何缺证据均不放行。"""
    changes = sorted(key for key in baseline.keys() | observed.keys() if baseline.get(key) != observed.get(key))
    behavior_ok = all(checks.get(case) is True for case in PROTOCOL_CASES)
    desktop = desktop_acceptance(native_acceptance, artifacts)
    return {'protocol_compatible': not changes, 'changed_contracts': changes,
            'isolated_behavior_passed': behavior_ok, **desktop,
            'native_routing_ready': not changes and behavior_ok and desktop['native_acceptance_passed']}
