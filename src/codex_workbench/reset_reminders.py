"""Local reminder decisions. No accounts or usage data go into model prompts."""
from __future__ import annotations

import hashlib
import math
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

BEIJING = ZoneInfo("Asia/Shanghai")
POLICY = "周额度与重置券提前 24 小时、3 小时提醒。人工重置按证据分提醒，历史估计仅供参考。"


def instant(value):
    try:
        if type(value) in (int, float):
            return datetime.fromtimestamp(value, timezone.utc)
        parsed = datetime.fromisoformat(value)
        return parsed.astimezone(timezone.utc) if parsed.tzinfo else None
    except (TypeError, ValueError, OverflowError, OSError):
        return None


def _fresh(value, now, minutes):
    then = instant(value)
    return then is not None and -120 <= (now - then).total_seconds() <= minutes * 60


def _percent(value):
    return type(value) in (int, float) and math.isfinite(value) and 0 <= value <= 100


def _event(kind, title, detail, at, now, key, early=24, urgent=3, index=None):
    hours = (at - now).total_seconds() / 3600
    level = 'urgent' if 0 < hours <= urgent else 'early' if 0 < hours <= early else 'watch'
    event = f'{kind}/{key}/{int(at.timestamp())}'
    return dict(kind=kind, title=title, detail=detail, at=at.isoformat(), level=level,
                account_index=index, event_id=hashlib.sha256(event.encode()).hexdigest()[:24])


def _account_items(accounts, now):
    for index, account in enumerate(accounts, 1):
        if not _fresh(account.get('observed_at'), now, 60):
            continue
        if (account.get('login_status') in ('identity_mismatch', 'unavailable', 'unconfirmed')
                or (account.get('usage_refresh') or {}).get('state') == 'failed'):
            continue
        key = account.get('id') or index
        label = f'账户 {index}' + ('（默认）' if account.get('is_default') else '')
        windows = account.get('usage_windows') or {}
        if not isinstance(windows, dict):
            continue
        for name in ('primary', 'secondary'):
            window = windows.get(name)
            if not isinstance(window, dict) or window.get('windowDurationMins') != 10080:
                continue
            at = instant(window.get('resetsAt'))
            remaining = window.get('remainingPercent')
            if remaining is None and _percent(window.get('usedPercent')):
                remaining = 100 - window['usedPercent']
            if at and now < at <= now + timedelta(hours=24) and _percent(remaining) and remaining >= 10:
                yield _event('weekly', f'{label} · 周额度将重置',
                             f'官方窗口还剩 {remaining:.0f}%，可提前安排本周任务。', at, now, key, index=index)
        credits = (account.get('rate_limit_reset_credits') or {}).get('credits') or []
        for credit in credits:
            if not isinstance(credit, dict) or credit.get('status') != 'available':
                continue
            at = instant(credit.get('expires_at'))
            if at and now < at <= now + timedelta(hours=24):
                yield _event('credit', f'{label} · 重置券即将到期',
                             '请核对剩余额度，按需手动使用。', at, now, key, index=index)


def _manual(analysis, now):
    if (analysis.get('stale') or analysis.get('error') or analysis.get('review_pending')
            or not _fresh(analysis.get('observed_at'), now, 90)):
        return
    predicted = analysis.get('predicted_reset_window') or {}
    at = instant(analysis.get('predicted_reset_at')) or instant(predicted.get('start'))
    if not at or at <= now or analysis.get('signal') != 'present':
        return
    score = analysis.get('confidence')
    info = analysis.get('confidence_breakdown') or {}
    if (analysis.get('confidence_kind') != 'evidence_score' or not _percent(score)
            or score > 1 or not analysis.get('prediction_candidates')):
        return
    if info.get('conflict') or score < .55 or not info.get('clock_verified') or predicted:
        return
    precise = not predicted and info.get('clock_verified') is True
    high = score >= .8 and precise
    if at > now + timedelta(hours=24 if high else 12):
        return
    if analysis.get('predicted_reset_kind') == 'deadline':
        meaning = '预告截止时间，可能提前执行'
    else:
        meaning = '预测时间'
    detail = f'证据分 {score:.0%}，{meaning}。请刷新用量核对，尚未确认执行。'
    for candidate in analysis['prediction_candidates']:
        url = candidate.get('url', '')
        if candidate.get('clock_verified') and isinstance(url,str) and url.startswith('https://'):
            detail += ' 依据 ' + url
            break
    yield _event('manual', '人工重置预告' if high else '人工重置可能临近',
                 detail, at, now, 'public', urgent=3 if high else 0)


def reminders(accounts, now=None, *, confirmed=()):
    now = now or datetime.now(timezone.utc)
    accounts = [a for a in accounts if isinstance(a, dict)]
    analysis = next((a['reset_analysis'] for a in accounts if isinstance(a.get('reset_analysis'), dict)), {})
    entries = list(confirmed) + list(_account_items(accounts, now))
    if not any(item.get('url') for item in confirmed):
        entries.extend(_manual(analysis, now))
    entries = {item['event_id']: item for item in entries}
    return {'policy': POLICY, 'items': sorted(entries.values(), key=lambda item: (
        {'urgent': 0, 'early': 1, 'watch': 2}[item['level']], instant(item['at'])))}


def due_items(items, seen, now):
    """One message per stage, including when a sleeping computer wakes late."""
    due = []
    for item in items:
        level, key = item['level'], item['event_id']
        at = instant(item.get('expires') or item['at'])
        if not at or at <= now or level not in ('early', 'urgent'):
            continue
        previous = seen.get(key, {}).get('level')
        if previous in (level, 'urgent'):
            continue
        if level == 'early' and not 8 <= now.astimezone(BEIJING).hour < 23:
            # Defer only if there is still time to act after quiet hours.
            if (at - now) > timedelta(hours=10):
                continue
        due.append(item)
    return due
