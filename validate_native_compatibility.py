#!/usr/bin/env python3
"""按需验证更新兼容性，只使用临时目录和本机合成模型，不接管或启动桌面。"""

import argparse
import asyncio
from datetime import UTC, datetime
import json
from pathlib import Path
import plistlib
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / 'src'))
sys.path.insert(0, str(ROOT / 'tests'))
from codex_workbench.native_compatibility import METHODS, desktop_acceptance, evaluate_upgrade, file_digest, protocol_contract


def save_new(path: Path, value: dict):
    """只创建新验收文件，保留所有既有基线和历史证据。"""
    with path.open('x', encoding='utf-8') as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2)
        stream.write('\n')


def main() -> int:
    """生成当前官方 schema、比较基线并跑隔离行为；原生未验收返回退出码 2。"""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--app', type=Path, default=Path('/Applications/ChatGPT.app'))
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--baseline', type=Path)
    group.add_argument('--record-baseline', type=Path)
    group.add_argument('--desktop-only', action='store_true',
                       help='只核对制品和已有现场回执，不运行合成模型服务')
    parser.add_argument('--candidate', type=Path, help='待验执行器的实际二进制，默认使用桌面内置 CLI')
    parser.add_argument('--native-acceptance', type=Path,
                        help='已审阅的现场 JSON，包含 artifacts 和 cases；未执行的检查省略')
    parser.add_argument('--report', type=Path, required=True)
    options = parser.parse_args()
    resources = options.app / 'Contents/Resources'
    bundled = resources / 'codex-cli/CodexCLI.app/Contents/MacOS/codex'
    if not bundled.is_file():
        bundled = resources / 'codex'
    cli = (options.candidate or bundled).resolve(strict=True)
    archive = resources / 'app.asar'
    with (options.app / 'Contents/Info.plist').open('rb') as stream:
        info = plistlib.load(stream)
    def identify():
        embedded_hash = file_digest(bundled)
        return {'cli_sha256': embedded_hash, 'desktop_sha256': file_digest(archive),
                'candidate_sha256': embedded_hash if cli == bundled.resolve() else file_digest(cli),
                'desktop_version': info['CFBundleShortVersionString'], 'desktop_build': info['CFBundleVersion']}

    artifacts = identify()
    native = None
    if options.native_acceptance:
        native = json.loads(options.native_acceptance.read_text(encoding='utf-8'))
        if not isinstance(native, dict):
            parser.error('--native-acceptance 必须是含 artifacts 和 cases 的 JSON 对象')
    if options.desktop_only:
        decision = desktop_acceptance(native, artifacts)
        report = {'observed_at': datetime.now(UTC).isoformat(), 'artifacts': artifacts,
                  'desktop_only': True, 'decision': decision}
        save_new(options.report, report)
        print(json.dumps(report, ensure_ascii=False))
        return 0 if decision['native_acceptance_passed'] else 2
    from native_protocol_probe import probe
    version = subprocess.run([str(cli), '--version'], capture_output=True, text=True, check=True, timeout=10).stdout.strip()
    with tempfile.TemporaryDirectory(prefix='workbench-schema-') as temporary:
        directory = Path(temporary)
        for name, arguments in [('stable', []), ('experimental', ['--experimental'])]:
            subprocess.run([str(cli), 'app-server', 'generate-json-schema', *arguments, '--out', str(directory / name)],
                           capture_output=True, check=True, timeout=30)
        observed = protocol_contract(directory / 'experimental')
        stable = json.loads((directory / 'stable/ClientRequest.json').read_text())
        stable_methods = {method for variant in stable.get('oneOf', [])
                          for method in variant.get('properties', {}).get('method', {}).get('enum', [])}
        if options.record_baseline:
            baseline = observed
        else:
            baseline = json.loads(options.baseline.read_text())['contract']
        result = asyncio.run(probe(cli))
    unchanged = artifacts == identify()
    decision = evaluate_upgrade(baseline, observed, result['checks'], native if unchanged else None,
                                artifacts=artifacts)
    if not unchanged:
        decision['native_routing_ready'] = False
        decision['artifact_changed_during_probe'] = True
    report = {'observed_at': datetime.now(UTC).isoformat(), 'artifacts': artifacts, 'cli_version': version,
              'required_methods_outside_stable_surface': sorted(METHODS - stable_methods),
              'baseline_is_current_version': bool(options.record_baseline),
              'protocol_probe': result, 'decision': decision,
              'not_verified': decision['unverified_cases'] + ['Future Desktop releases'],
              'side_effects': 'Temporary synthetic threads only; no official login access, desktop changes or model charges'}
    if options.record_baseline and unchanged:
        save_new(options.record_baseline, {'artifacts': artifacts, 'cli_version': version, 'contract': observed})
    save_new(options.report, report)
    print(json.dumps({'cli_version': version, 'decision': decision,
                      'protocol_checks_passed': result['protocol_checks_passed'],
                      'experimental_methods': report['required_methods_outside_stable_surface'],
                      'report': str(options.report)}, ensure_ascii=False))
    return 0 if decision['native_routing_ready'] else 2


if __name__ == '__main__':
    raise SystemExit(main())
