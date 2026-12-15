"""Local evidence independent of model availability. No private data in notifications."""
import fcntl
import hashlib
import json
from pathlib import Path
import selectors
import threading
import re
import subprocess
import sys
from datetime import timedelta

from .reset_batch import load_file, save_file
from .reset_reminders import BEIJING, _fresh, _percent, due_items, instant

FILE = 'reset-confirmed.json'


def _event(key, title, detail, when, **extra):
    return dict(kind='confirmed', title=title, detail=detail, level='urgent',
                at=when.isoformat(), expires=(when + timedelta(hours=3)).isoformat(),
                event_id=hashlib.sha256(key.encode()).hexdigest()[:24], **extra)


def _weekly(account, now):
    if (not account.get('id') or account.get('login_status') != 'ready'
            or (account.get('usage_refresh') or {}).get('state') != 'ready'
            or not _fresh(account.get('observed_at'), now, 60)):
        return None
    windows = account.get('usage_windows') or {}
    if windows.get('limitId', 'codex') != 'codex':
        return None
    for key in ('primary', 'secondary'):
        window = windows.get(key) or {}
        remaining = window.get('remainingPercent')
        end = instant(window.get('resetsAt'))
        if window.get('windowDurationMins') == 10080 and end and _percent(remaining):
            return instant(account['observed_at']), remaining, end


def restored(before, after, now):
    old = {a.get('id'): a for a in before}
    for index, account in enumerate(after, 1):
        previous = old.get(account.get('id'))
        if not previous or not (account.get('email') or account.get('account_identifier')):
            continue
        if any(previous.get(k) != account.get(k) for k in ('email', 'plan', 'account_identifier')):
            continue
        a, b = _weekly(previous, now), _weekly(account, now)
        if not a or not b or b[0] <= a[0] or b[2] <= now:
            continue
        label = f'账户 {index}' + ('（默认）' if account.get('is_default') else '')
        counts = [(x.get('rate_limit_reset_credits') or {}).get('available_count') for x in (previous, account)]
        if all(type(n) is int and n >= 0 for n in counts) and counts[1] > counts[0]:
            yield _event(f"credit/{account['id']}/{b[0].timestamp()}", label + ' · 新增可用重置券',
                         f'官方可用张数由 {counts[0]} 增至 {counts[1]}。请核对有效期，按需手动使用。', b[0],
                         account_index=index)
        if b[1] <= a[1]:
            continue
        rolled = a[0] < a[2] <= b[0] and b[2] > a[2]
        if not rolled and (b[1] < 90 or b[1] - a[1] < 10):
            continue
        yield _event(f"quota/{account['id']}/{b[0].timestamp()}", label + ' · 周额度已恢复',
                     f'Codex 官方读数由 {a[1]:g}% 升至 {b[1]:g}%。请在工作台核对本账户。', b[0],
                     account_index=index)


def announcements(pages, now):
    for item in pages:
        direct = re.fullmatch(r'https://x\.com/thsottiaux/status/(\d{17,20})', item.url)
        if (not direct or not item.original_verified or item.error or not item.text or item.source != 'thsottiaux_post_' + direct[1]):
            continue
        posted = instant(((int(direct[1]) >> 22) + 1288834974657) / 1000)
        if not posted or not timedelta(0) <= now - posted < timedelta(hours=3):
            continue
        text = ' '.join(item.text.lower().split())
        if (len(text) > 550 or re.search(r"\b(no|not|never|could|would|should|maybe|if|when|yesterday|tomorrow|will|might|please)\b|n['’]t|\?", text)):
            continue
        if re.search(r"\b(banked|weekly|password|card|individual|trial|local|testing|test)\b", text):
            continue
        if re.search(r"(?:^|[.!]\s+)(?:codex )?reset landed[.!]*$|\bcodex (?:usage |rate )?limits (?:have (?:now |just )?been|were|are now) reset\b|"
                     r"\bwe(?:['’]ve| have)? (?:just |now )?reset (?:all |the )?codex (?:usage |rate )?limits\b", text):
            yield _event('post/' + direct[1], 'Codex 已发布重置消息',
                         '原帖说明额度已重置。请刷新核对本人账户，覆盖范围以官方读数为准。' + item.url,
                         posted, url=item.url)


def recent(directory, now):
    rows = load_file(directory / FILE).get('items', [])
    return [x for x in rows if isinstance(x, dict) and x.get('kind') == 'confirmed'
            and instant(x.get('expires')) and instant(x['expires']) > now]


def _banner(text, *, wait=False):
    """A non-key panel reports whether WindowServer marked it visible."""
    script = Path(__file__).with_name('reset_banner.js')
    process = subprocess.Popen(['/usr/bin/osascript','-l','JavaScript', str(script), text],
                               stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    try:
        with selectors.DefaultSelector() as selector:
            selector.register(process.stdout, selectors.EVENT_READ)
            if selector.select(4):
                result = json.loads(process.stdout.readline(200))
                if result.get('visible') is True and result.get('key') is False:
                    if wait:
                        try:
                            tail, _ = process.communicate(timeout=65)
                            return 'dismissed' if tail.strip() == b'dismissed' else 'visible'
                        except subprocess.TimeoutExpired:
                            process.kill()
                            process.wait()
                            return 'visible'
                    # The service can resume quota reads while the panel is up.
                    threading.Thread(target=process.communicate, daemon=True).start()
                    return 'visible'
    except (ValueError, AttributeError, OSError):
        pass
    process.stdout.close()
    process.kill()
    process.wait()
    return False


def notify(text, *, wait=False):
    if sys.platform != 'darwin':
        raise OSError('desktop_notifications_unavailable')
    try:
        presentation = _banner(text, wait=wait)
        if presentation:
            return presentation
    except (OSError, subprocess.SubprocessError):
        pass
    subprocess.run(['/usr/bin/osascript', '-e', 'on run argv', '-e',
                    'display notification (item 1 of argv) with title "Codex 工作台"',
                    '-e', 'end run', text], timeout=5, capture_output=True, check=True)
    return 'submitted'


def deliver(directory, items, now, *, send=None, claim=False):
    """Serialize delivery across fast events and background scans. A failed
    notification stays eligible for the next scan. Never log account data.
    """
    if not items:
        return []
    path = directory / 'reset-reminders.json'
    with (directory / 'reset-reminders.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        seen = {key: value for key, value in load_file(path).items()
                if isinstance(value, dict) and instant(value.get('at')) and instant(value['at']) > now}
        due = due_items(items, seen, now)
        messages = []
        for item in due:
            stamp = instant(item['at']).astimezone(BEIJING)
            messages.append(f"{item['title']} · {stamp:%m月%d日 %H:%M}（北京时间） {item['detail']}")
        receipt = send('\n'.join(messages)) if send and messages else None
        if (send or claim) and messages:
            for item in due:
                seen[item['event_id']] = {'level':item['level'], 'at':item.get('expires') or item['at'],
                                          'sent_at':now.isoformat(), 'channel':'desktop' if send else 'claimed'}
                if receipt in ('visible','submitted','dismissed'):
                    seen[item['event_id']]['presentation'] = receipt
            save_file(path, seen)
        return messages



def publish(directory, candidates, now, send=notify):
    """Persist evidence first, then notify through the same workbench delivery ledger."""
    try:
        candidates = list(candidates)
        if not candidates:
            return
        with (directory / 'reset-confirmed.lock').open('a') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            current = {x['event_id']: x for x in recent(directory, now)}
            new = {x['event_id']: x for x in candidates if x['event_id'] not in current}
            if not new:
                return
            current.update(new)
            save_file(directory / FILE, {'items': list(current.values())[-24:]})
        deliver(directory, list(new.values()), now, send=send)
    except (OSError, ValueError, TypeError, KeyError, AttributeError, subprocess.SubprocessError):
        # An unavailable notification center must never invalidate a captured snapshot.
        return
