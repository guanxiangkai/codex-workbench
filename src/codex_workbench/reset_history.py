"""Public reset-history parsing and conservative local estimates.

This module never fetches data or calls a model.  A model may only group
already verified public posts; dates and statistics are calculated locally.
"""
from __future__ import annotations

from datetime import datetime, time, timedelta, timezone
UTC = timezone.utc
import re
import statistics
from typing import Any, Mapping
from zoneinfo import ZoneInfo

_HISTORY_SOURCE = "codex_resets"
_HISTORY_URL = "https://codex-resets.com/zh-CN"
_HISTORY_HEADING = "Codex 重置历史"
_POST_RE = re.compile(r"https://x\.com/thsottiaux/status/\d+")
_CARD_DATE_RE = re.compile(r"(?m)^\s*(?P<year>\d{4})年(?P<month>\d{1,2})月(?P<day>\d{1,2})日\s+(?P<hour>\d{1,2}):(?P<minute>\d{2})\s+UTC\s*$")
_GIFT_TERMS_RE = re.compile(r"banked|累积|累積|儲備|储备|可自行启用|重置卡|预存|储存|儲存|自行兑换|自行兌換|赠卡|贈卡|存入", re.I)
_MEANINGFUL_RE = re.compile(r"[^\s…\.。!！?？—→-]")
_BEIJING = ZoneInfo("Asia/Shanghai")
_MAX_EVENTS, _MAX_QUOTE = 20, 600


def _utc(value: datetime) -> datetime:
    return value.replace(tzinfo=UTC) if value.tzinfo is None else value.astimezone(UTC)


def _timestamp(value: object) -> datetime | None:
    if not isinstance(value, str):
        return None
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError:
        return None
    return parsed.astimezone(UTC) if parsed.tzinfo else None


def _canonical_quote(value: str) -> str:
    return re.sub(r"\s+", " ", value).strip()


def public_history_events(evidence: list[Mapping[str, Any]], now: datetime) -> list[dict[str, Any]]:
    """Extract bounded, auditable cards after the designated history heading."""
    cutoff = _utc(now) - timedelta(days=120)
    candidates: list[dict[str, Any]] = []
    for item in evidence:
        if not isinstance(item, Mapping) or item.get("source") != _HISTORY_SOURCE or item.get("url") != _HISTORY_URL:
            continue
        text = item.get("text")
        if item.get("error") or not isinstance(text, str):
            continue
        heading = text.find(_HISTORY_HEADING)
        if heading < 0:
            continue
        body = text[heading + len(_HISTORY_HEADING):]
        dates = list(_CARD_DATE_RE.finditer(body))
        for index, match in enumerate(dates):
            end = dates[index + 1].start() if index + 1 < len(dates) else len(body)
            card = body[match.start():end]
            links = _POST_RE.findall(card)
            if len(links) != 1 or _GIFT_TERMS_RE.search(card):
                continue
            try:
                announced = datetime(int(match["year"]), int(match["month"]), int(match["day"]), int(match["hour"]), int(match["minute"]), tzinfo=UTC)
            except ValueError:
                continue
            if announced < cutoff or announced > _utc(now):
                continue
            segment = body[match.end():end]
            link = _POST_RE.search(segment)
            if link is None:
                continue
            quote = segment[:link.start()].strip()
            if not _MEANINGFUL_RE.search(quote):
                continue
            candidates.append({"post_url": links[0], "announced_at": announced.isoformat(), "quote_full": quote, "source_id": _HISTORY_SOURCE, "url": _HISTORY_URL})
    grouped: dict[str, list[dict[str, Any]]] = {}
    for event in candidates:
        grouped.setdefault(event["post_url"], []).append(event)
    events = []
    for duplicates in grouped.values():
        if len({(entry["announced_at"], _canonical_quote(entry["quote_full"])) for entry in duplicates}) != 1:
            continue
        event = duplicates[0]
        quote = event.pop("quote_full")
        event.update(quote=quote[:_MAX_QUOTE], quote_truncated=len(quote) > _MAX_QUOTE)
        events.append(event)
    return sorted(events, key=lambda event: (event["announced_at"], event["post_url"]), reverse=True)[:_MAX_EVENTS]


def _selected_events(events: list[Mapping[str, Any]], groups: object, now: datetime) -> list[dict[str, Any]] | None:
    # An optional verified model may coalesce contemporaneous posts.  When it
    # is absent, every already-validated public post is a deterministic sample;
    # this does not infer facts from raw web text outside public_history_events.
    direct_public_history = groups is None
    if not direct_public_history and (not isinstance(groups, list) or not groups or len(groups) > _MAX_EVENTS):
        return None
    by_url: dict[str, dict[str, Any]] = {}
    ambiguous: set[str] = set()
    for item in events:
        if not isinstance(item, Mapping):
            continue
        post_url, announced, quote = item.get("post_url"), _timestamp(item.get("announced_at")), item.get("quote")
        if (not isinstance(post_url, str) or _POST_RE.fullmatch(post_url) is None or announced is None or announced > _utc(now)
                or not isinstance(quote, str) or item.get("source_id") != _HISTORY_SOURCE or item.get("url") != _HISTORY_URL):
            continue
        normalized = {"post_url": post_url, "announced_at": announced, "quote": quote, "source_id": _HISTORY_SOURCE, "url": _HISTORY_URL}
        old = by_url.get(post_url)
        if old is not None and (old["announced_at"], old["quote"]) != (announced, quote):
            ambiguous.add(post_url)
        else:
            by_url[post_url] = normalized
    if direct_public_history:
        history = [event for url, event in by_url.items() if url not in ambiguous]
        history.sort(key=lambda event: event["announced_at"])
        return history if len(history) >= 5 else None
    selected, used = [], set()
    for group in groups:
        if (not isinstance(group, list) or not group or any(not isinstance(url, str) for url in group)
                or len(set(group)) != len(group) or any(url in used or url in ambiguous or url not in by_url for url in group)):
            return None
        used.update(group)
        members = [by_url[url] for url in group]
        if max(member["announced_at"] for member in members) - min(member["announced_at"] for member in members) > timedelta(hours=48):
            return None
        selected.append(min(members, key=lambda member: member["announced_at"]))
    unique = {event["announced_at"]: event for event in selected}
    history = [unique[moment] for moment in sorted(unique)]
    return history if len(history) >= 5 else None


def estimate_history(events: list[Mapping[str, Any]], result: Mapping[str, Any], now: datetime, model_name: str | None = None) -> dict[str, Any] | None:
    """Return a low-confidence range only from model-selected public samples."""
    if not isinstance(result, Mapping):
        return None
    history = _selected_events(events, result.get("historical_event_groups"), _utc(now))
    if history is None:
        return None
    moments = [event["announced_at"] for event in history]
    intervals = [(later - earlier).total_seconds() / 86400 for earlier, later in zip(moments, moments[1:])]
    if not intervals:
        return None
    q25, q75 = statistics.quantiles(intervals, n=4, method="inclusive")[0], statistics.quantiles(intervals, n=4, method="inclusive")[2]
    median, latest = statistics.median(intervals), moments[-1]
    start, end = latest + timedelta(days=q25), latest + timedelta(days=q75)
    if end - start > timedelta(days=21) or latest < _utc(now) - timedelta(days=30):
        return None
    start_date, end_date = start.astimezone(_BEIJING).date(), end.astimezone(_BEIJING).date()
    focus = (latest + timedelta(days=median)).astimezone(_BEIJING).date()
    if datetime.combine(end_date, time(23, 59, 59), tzinfo=_BEIJING) <= _utc(now):
        return None
    # Walk forward: construct each interval from older samples only and
    # score the next announcement against the same Beijing calendar days.
    hits = total = 0
    for i in range(4, len(intervals)):
        q = statistics.quantiles(intervals[:i], n=4, method="inclusive")
        if q[2] - q[0] > 21:
            continue
        dates = [(moments[i] + timedelta(days=v)).astimezone(_BEIJING).date() for v in (q[0], q[2])]
        hits += int(dates[0] <= moments[i+1].astimezone(_BEIJING).date() <= dates[1])
        total += 1
    days = lambda value: round(value, 2)
    return {"category": "historical_estimate", "confidence_label": "low", "confidence_kind": "historical_reference",
            "window": {"start": datetime.combine(start_date, time.min, tzinfo=_BEIJING).isoformat(), "end": datetime.combine(end_date, time(23, 59, 59), tzinfo=_BEIJING).isoformat()},
            "backtest": {"hits": hits, "total": total}, "focus_date": focus.isoformat(), "sample_count": len(history), "interval_count": len(intervals),
            "median_interval_days": days(median), "min_interval_days": days(min(intervals)), "max_interval_days": days(max(intervals)),
            "source_url": history[-1]["url"], "model": model_name if isinstance(model_name, str) and model_name else None,
            "basis": f"基于{len(history)}个公开公告样本和{len(intervals)}个相邻间隔，中位间隔{days(median)}天，重点日期为北京时间{focus.isoformat()}。公告时间非执行时间，间隔不稳定；此为低置信历史参考，非官方承诺。",
            "samples": [{"post_url": event["post_url"], "announced_at": event["announced_at"].isoformat(), "quote": event["quote"]} for event in history]}
