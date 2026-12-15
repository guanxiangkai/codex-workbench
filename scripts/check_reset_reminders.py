"""Workbench diagnostics and manual web-review import. Scheduling stays in the service."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import socket
import tempfile
import secrets
import sys
from datetime import datetime, timezone

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from codex_workbench.reset_confirmed import deliver


def read_items(folder):
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as conn:
        conn.settimeout(10)
        conn.connect(str(folder / "runtime.sock"))
        conn.sendall(b'{"name":"workbench_state","arguments":{"view":"accounts"}}\n')
        with conn.makefile('rb') as src:
            state = json.loads(src.readline(2 * 1024 * 1024 + 1))['result']
    return state['reset_reminders']['items']


def check(folder, items, now, claim=False):
    return deliver(folder, items, now, claim=claim)


def send_test():
    """One real system banner through the delivery path, isolated from real account data."""
    from codex_workbench.reset_confirmed import publish, recent, restored, notify
    from datetime import timedelta
    now = datetime.now(timezone.utc)
    def sample(minutes, amount):
        return dict(id='fixture', email='test@example.invalid', login_status='ready',
                    usage_refresh={'state':'ready'}, observed_at=(now-timedelta(minutes=minutes)).isoformat(),
                    usage_windows={'primary': dict(windowDurationMins=10080, remainingPercent=amount,
                                                   resetsAt=(now+timedelta(days=2)).isoformat())})
    marker = str(1000 + secrets.randbelow(9000))
    event, = restored([sample(15, 20)], [sample(0, 100)], now)
    event.update(title='重置提醒测试 ' + marker, detail='模拟周额度恢复，真实额度未变。无需操作。')
    sent = []
    def transmit(body):
        print('Test '+marker+' started. Waiting for dismissal or timeout.',file=sys.stderr,flush=True)
        receipt = notify(body, wait=True)
        sent.append(marker)
        return receipt
    with tempfile.TemporaryDirectory(prefix='workbench-notice-') as root:
        directory = Path(root)
        publish(directory, [event], now, send=transmit)
        deliver(directory, recent(directory, now), now, send=transmit)
        record = json.loads((directory/'reset-reminders.json').read_text())[event['event_id']]
        return {'test_id':marker, 'system_calls':len(sent), 'sent_at':record['sent_at'],
                'duplicate_suppressed':len(sent)==1, 'channel':record['channel'],
                'presentation':record.get('presentation')}


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--test', action='store_true', help='发送一次明确标注的系统测试提醒')
    parser.add_argument('--connect-deepseek', action='store_true', help='打开工作台专用窗口，由本人登录后关闭')
    parser.add_argument('--qianwen-public', choices=('allow','deny'), help='仅在本人确认千问协议后启用公开短摘，或撤销授权')
    parser.add_argument('--trial', nargs='+', help='用公开合成短摘核对指定的已登记网页模型')
    parser.add_argument('--brief', action='store_true', help='公开资料短摘及批次号')
    parser.add_argument('--review', nargs=4, metavar=('BATCH', 'CHANNEL', 'SIGNAL', 'SUMMARY'))
    args = parser.parse_args()
    directory = Path.home() / ("Library/Application Support/CodexWorkbench" if sys.platform == "darwin"
                               else ".local/share/codex-workbench")
    try:
        from codex_workbench.reset_batch import request_review, record_review
        if args.test:
            print(json.dumps(send_test()))
            sys.exit(0)
        if args.connect_deepseek:
            from codex_workbench.reset_web import connect_deepseek
            connect_deepseek(directory)
            if not args.trial:
                sys.exit(0)
        if args.qianwen_public:
            from codex_workbench.reset_web import set_qianwen_consent
            set_qianwen_consent(directory, args.qianwen_public == 'allow')
            if not args.trial:
                print(json.dumps({'qianwen_public':args.qianwen_public}))
                sys.exit(0)
        if args.trial:
            from codex_workbench.reset_web import trial_channels
            print(json.dumps(trial_channels(directory, args.trial)))
            sys.exit(0)
        if args.brief:
            print(json.dumps(request_review(directory), ensure_ascii=False))
            sys.exit(0)
        if args.review:
            record_review(directory, *args.review)
            print('{"accepted":true}')
            sys.exit(0)
        result = check(directory, read_items(directory), datetime.now(timezone.utc))
        print(json.dumps({'notices': result}, ensure_ascii=False))
    except (OSError, ValueError, TypeError, KeyError, AttributeError):
        print('{"error":"workbench_not_ready"}')
        sys.exit(1)
