"""Codex scheduled check. Read only the running workbench and return redacted notices."""
from __future__ import annotations

import argparse
import fcntl
import json
import os
from pathlib import Path
import socket
import sys
import tempfile
from datetime import datetime, timezone

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from codex_workbench.reset_reminders import BEIJING, due_items, instant


def read_items(folder):
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as conn:
        conn.settimeout(10)
        conn.connect(str(folder / "runtime.sock"))
        conn.sendall(b'{"name":"workbench_state","arguments":{"view":"accounts"}}\n')
        with conn.makefile('rb') as src:
            state = json.loads(src.readline(2 * 1024 * 1024 + 1))['result']
    return state['reset_reminders']['items']


def check(folder, items, now, claim=False):
    path = folder / "reset-reminders.json"
    with (folder / "reset-reminders.lock").open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        seen = json.loads(path.read_text()) if path.is_file() else {}
        seen = {key: value for key, value in seen.items() if instant(value['at']) > now}
        notices = due_items(items, seen, now)
        messages = []
        for notice in notices:
            at = instant(notice['at']).astimezone(BEIJING)
            messages.append(f"{notice['title']} · {at:%m月%d日 %H:%M}（北京时间） {notice['detail']}")
            seen[notice['event_id']] = {'level': notice['level'], 'at': notice.get('expires') or notice['at']}
        if claim and notices:
            with tempfile.NamedTemporaryFile('w', dir=folder, delete=False) as output:
                json.dump(seen, output)
            os.replace(output.name, path)
    return messages


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--claim', action='store_true', help='记录将由本次自动化发送的阶段')
    parser.add_argument('--brief', action='store_true', help='公开资料短摘及批次号')
    parser.add_argument('--review', nargs=4, metavar=('BATCH', 'CHANNEL', 'SIGNAL', 'SUMMARY'))
    args = parser.parse_args()
    directory = Path.home() / ("Library/Application Support/CodexWorkbench" if sys.platform == "darwin"
                               else ".local/share/codex-workbench")
    try:
        from codex_workbench.reset_batch import request_review, record_review
        if args.brief:
            print(json.dumps(request_review(directory), ensure_ascii=False))
            sys.exit(0)
        if args.review:
            record_review(directory, *args.review)
            print('{"accepted":true}')
            sys.exit(0)
        result = check(directory, read_items(directory), datetime.now(timezone.utc), args.claim)
        print(json.dumps({'notices': result}, ensure_ascii=False))
    except (OSError, ValueError, TypeError, KeyError, AttributeError):
        print('{"error":"workbench_not_ready"}')
        sys.exit(1)
