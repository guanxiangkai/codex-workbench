"""Public batches and model reviews. These files never contain account data."""
from __future__ import annotations

from dataclasses import asdict
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import tempfile

SOURCES_FILE = 'reset-public-sources.json'
REVIEWS_FILE = 'reset-model-reviews.json'
CHANNELS = {'deepseek-web': 'DeepSeek 网页版', 'doubao-web': '豆包网页版',
            'qianwen-web': '千问网页版', 'kimi-web': 'Kimi 网页版',
            'wenxin-web': '文心网页版', 'zhipu-web': '智谱清言网页版'}
SIGNALS = ('present', 'none', 'unknown')


def save_file(path, data):
    with tempfile.NamedTemporaryFile('w', dir=path.parent, delete=False) as output:
        json.dump(data, output, ensure_ascii=False)
    os.replace(output.name, path)


def load_file(path):
    try:
        if path.is_symlink() or path.stat().st_size > 1024 * 1024:
            return {}
        value = json.loads(path.read_text())
        return value if isinstance(value, dict) else {}
    except (ValueError, OSError):
        return {}


def collect_batch(analyzer, directory, now):
    """Collect only configured URLs + cited X originals. Reuse brief retries."""
    from .reset_analysis import SourceEvidence
    path = directory / SOURCES_FILE if directory else None
    sources = dict(analyzer.sources)
    saved = load_file(path) if path else {}
    reused = False
    if saved.get('sources') == sources:
        try:
            age = (now - datetime.fromisoformat(saved['observed_at'])).total_seconds()
            if 0 <= age < 600 and any(item.get('text') for item in saved['pages']):
                pages = [SourceEvidence(**dict(row, references=tuple(row['references']))) for row in saved['pages']]
                reused = True
        except (KeyError, TypeError, ValueError, AttributeError):
            pass
    if not reused:
        pages = analyzer.collect()
        rows = [asdict(page) for page in pages]
        batch_id = hashlib.sha256(json.dumps(rows, sort_keys=True).encode()).hexdigest()[:20]
        saved = dict(batch_id=batch_id, observed_at=now.isoformat(), sources=sources, pages=rows)
        if path:
            save_file(path, saved)
            from .reset_confirmed import publish, announcements
            publish(directory, announcements(pages, now), now)
    meta = {k:saved[k] for k in ('batch_id','observed_at')}
    # A new observation time is not new evidence. Only reuse identical excerpts,
    # for a bounded interval, without changing the review's original timestamp.
    if path and not reused:
        import fcntl
        with (directory/'reset-review.lock').open('a') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            reviews = load_file(directory / REVIEWS_FILE)
            if reviews.get('digest') == _digest(public_brief(saved['pages'])) and reviews.get('reviews'):
                if all(0 <= (now - datetime.fromisoformat(r['reviewed_at'])).total_seconds() < 3600
                       for r in reviews['reviews'].values()):
                    save_file(directory / REVIEWS_FILE, dict(reviews,batch_id=saved['batch_id']))
    meta.update(total=len(sources), available=len({p.source for p in pages if p.text and not p.error} & sources.keys()),
                reused=reused)
    return pages, meta


def public_brief(pages):
    """Bounded excerpts only. User content, account fields and model outputs are excluded."""
    from .reset_analysis import _X_POST_RE
    rows, seen = [], set()
    for row in sorted(pages, key=lambda p: not p.get('original_verified')):
        if row.get('error') or not row.get('text'):
            continue
        lines = [line.strip() for line in row['text'].splitlines() if line.strip()]
        hits = [line for line in lines if re.search(
            r"已安排重置|预计在|预计下次|额度重置预告|概率预测|自动重置|reset (?:landed|detected)|"
            r"resets? (?:coming|before|at|by|will)|will reset|banked reset|reset available", line, re.I)]
        if row['source'].startswith('thsottiaux_post_') and not hits:
            hits = [line for line in lines if re.search(r'reset|banked',line,re.I)][:1]
        if hits:
            hits.sort(key=lambda h: not re.search(r'已安排重置|重置预告|预计在|will reset|resets? (?:before|by|at)',h,re.I))
            excerpt = re.sub(r'https?://\S+', '', hits[0]).strip()[:155]
            post = re.fullmatch(r'(?:thsottiaux|codex_radar)_post_([0-9]{1,20})',row['source'])
            ids = {post[1]} if post else set(_X_POST_RE.findall(hits[0]))
            if len(ids) == 1:
                post_id = next(iter(ids))
                if post_id in seen:
                    continue
                seen.add(post_id)
                if row.get('original_verified'):
                    stamp = ((int(post_id) >> 22) + 1288834974657) / 1000
                    date = datetime.fromtimestamp(stamp,timezone.utc).strftime('%Y-%m-%d')
                    excerpt = 'X 原帖（发布日期 ' + date + ' UTC）' + excerpt
            if excerpt:
                rows.append({'source':row['source'], 'excerpt':excerpt})
    return rows[:8]


def _digest(rows):
    return hashlib.sha256(json.dumps(rows,sort_keys=True).encode()).hexdigest()[:20]


def request_review(directory):
    data = load_file(directory / SOURCES_FILE)
    analysis = load_file(directory / 'manual-reset-analysis.json')
    batch = analysis.get('collection', {}).get('batch_id')
    if not batch or data.get('batch_id') != batch:
        return {}
    stamp = datetime.fromisoformat(data['observed_at'])
    if not 0 <= (datetime.now(timezone.utc) - stamp).total_seconds() <= 5400:
        return {}
    if analysis.get('stale') or analysis.get('error'):
        return {}
    previous = load_file(directory / REVIEWS_FILE)
    reviewed = previous.get('reviews', {}) if previous.get('batch_id') == batch else {}
    approved = [r['model'] for r in analysis.get('model_reviews',[]) if r.get('status')=='ok']
    return {'catalog_ok':approved, 'need':max(0, 2-len(approved)-len(reviewed)), 'batch_id':batch, 'as_of':data['observed_at'], 'rows':public_brief(data['pages']),
            'primary':analysis.get('model'), 'reviewed':list(reviewed), 'signal':analysis.get('signal')}


def record_review(directory, batch, channel, signal, summary):
    """Accept no links, commands, dates for alerts or scores from a browser session."""
    import fcntl
    if (channel not in CHANNELS or signal not in SIGNALS or not 1 <= len(summary) <= 140
            or re.search(r'[@<>\x00-\x1f]|https?://',summary,re.I)):
        raise ValueError('invalid_review')
    with (directory/'reset-review.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        current = request_review(directory)
        if not current.get('rows') or batch != current.get('batch_id'):
            raise ValueError('batch_changed')
        path = directory / REVIEWS_FILE
        data = load_file(path)
        if data.get('batch_id') != batch:
            data = {'batch_id':batch, 'reviews':{}, 'digest':_digest(current['rows'])}
        data['reviews'].setdefault(channel, dict(model=CHANNELS[channel], signal=signal, status='ok',
                                               summary=summary, reviewed_at=datetime.now(timezone.utc).isoformat()))
        save_file(path, data)


def combine_reviews(analysis, directory):
    """Reviews can lower confidence or supply a fallback, never invent a schedule."""
    batch = (analysis.get('collection') or {}).get('batch_id')
    if not batch:
        return analysis
    data = load_file(directory / REVIEWS_FILE)
    extras = [v for k,v in data.get('reviews',{}).items() if k in CHANNELS] if data.get('batch_id') == batch else []
    rows = list(analysis.get('model_reviews', []))
    if sum(r.get('status') == 'ok' for r in rows) >= 2:
        extras = []
    rows += extras
    if sum(r.get('status') == 'ok' for r in rows) < 2:
        status = load_file(directory/'reset-web-status.json')
        for channel, report in status.get('channels',{}).items():
            if (channel not in CHANNELS or not isinstance(report,dict) or report.get('batch_id') != batch
                    or report.get('state') == 'ok' or any(r.get('model') == CHANNELS[channel] for r in rows)):
                continue
            reason = {'access_required':'需登录或人工确认，已跳过。', 'site_busy':'上一份提交仍待确认。',
                      'unconfirmed':'未能确认网页完整答复，未计入判断。'}.get(report.get('state'),
                                                               '本轮网页未返回有效判断。')
            rows.append(dict(model=CHANNELS[channel],status='unavailable',signal='unknown',summary=reason))
    votes = {r.get('signal') for r in rows if r.get('status') == 'ok'}
    conflict = {'present','none'} <= votes
    count = len({r['model'] for r in rows if r.get('status') == 'ok'})
    verdict = ('模型意见不一致' if conflict else '尚未取得有效模型判断' if not count else
               '仅一份判断，等待交叉验证' if count == 1 else
               '多模型均提到未来信号，时间以原文核验为准' if votes == {'present'} else
               '部分模型发现信号，尚待确认' if 'present' in votes else
               '缺少足够证据，暂时无法判断' if 'unknown' in votes else
               '未发现有明确执行时间的新预告')
    out = dict(analysis, model_reviews=rows, model_conflict=conflict, model_count=count,
               consensus=verdict, model_status='compared' if count >= 2 else analysis.get('model_status'))
    if not analysis.get('model') and extras:
        out.update(model=extras[0]['model'], model_status='compared' if count >= 2 else 'ok')
    # A directly verified announcement is actionable even while models disagree.
    direct = any(c.get('category') == 'official_announcement' and c.get('clock_verified')
                 and c.get('authority') == 'primary' for c in analysis.get('prediction_candidates', []))
    out['review_pending'] = bool(analysis.get('predicted_reset_at') and not direct and not conflict
                                 and sum(r['status']=='ok' and r.get('signal')=='present' for r in rows) < 2)
    if direct and conflict:
        out['consensus'] = '模型有分歧，原帖给出了明确时间，按原帖提醒'
    if conflict and not direct:
        out['confidence'] = min(.39, analysis['confidence']) if analysis.get('confidence') else None
        out['confidence_breakdown'] = dict(analysis.get('confidence_breakdown') or {}, conflict=True)
        out['summary'] = '模型对未来预告有分歧，暂停人工重置提醒，等待原始公告。'
    return out
