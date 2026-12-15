"""Codex 账户低频资料与高频额度分片；只保存公开字段和登记绑定。"""
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import tempfile

PROFILE = ('email', 'plan', 'name', 'name_source', 'profile_observed_at', 'profile_status')
USAGE = ('usage_windows', 'rate_limit_reset_credits', 'remaining_percent', 'resets_at', 'reset_cards', 'observed_at')
ANALYSIS = ('status', 'confidence', 'predicted_reset_at', 'reset_card_likelihood',
            'evidence', 'observed_at', 'stale', 'error', 'model', 'scope',
            'confidence_kind', 'primary_verified', 'event_type', 'announced_reset_at',
            'last_manual_reset_at', 'summary', 'source_ids', 'coverage_incomplete',
            'history', 'history_summary', 'signal', 'predicted_reset_window', 'predicted_reset_kind',
            'historical_prediction', 'announcement_state', 'announcement_url', 'external_24h', 'model_status',
            'confidence_breakdown', 'prediction_sources', 'prediction_candidates',
            'last_success_at', 'last_attempt_at')


class AccountSnapshot:
    def __init__(self, directory):
        self.directory = Path(directory)

    @staticmethod
    def binding(account):
        return {k: account.get(k) for k in ('id', 'codex_home', 'subject_id', 'expected_email')}

    def path(self, account, part):
        key = hashlib.sha256(str(account['id']).encode()).hexdigest()
        return self.directory / 'account-snapshots' / key / (part + '.json')

    @staticmethod
    def read(path):
        try:
            if path.is_symlink() or path.stat().st_size > 16 * 1024 * 1024:
                return {}
            value = json.loads(path.read_text())
            return value if isinstance(value, dict) else {}
        except (OSError, ValueError):
            return {}

    def get(self, account, part):
        value = self.read(self.path(account, part))
        return value.get('data', {}) if value.get('binding') == self.binding(account) else {}

    def write(self, account, part, data):
        path = self.path(account, part)
        if path.parent.is_symlink() or path.parent.parent.is_symlink() or path.is_symlink():
            raise ValueError('账户快照不能为符号链接')
        path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        payload = {'version': 1, 'binding': self.binding(account), 'data': data}
        if self.read(path) == payload:
            return
        fd, temporary = tempfile.mkstemp(prefix='.account-', dir=path.parent)
        try:
            with os.fdopen(fd, 'w') as output:
                os.fchmod(output.fileno(), 0o600)
                json.dump(payload, output, ensure_ascii=False)
                output.flush()
                os.fsync(output.fileno())
            os.replace(temporary, path)
        finally:
            if os.path.exists(temporary):
                os.unlink(temporary)

    def migrate(self, account):
        """首次从可证明同一主体的历史公开快照恢复；不迁移登录状态。"""
        if self.path(account, 'profile').exists() or not account.get('subject_id'):
            return
        profiles = self.read(self.directory / 'account-profiles.json').get('profiles', [])
        subject_binding = hashlib.sha256(account['subject_id'].encode('utf-8')).hexdigest()
        emails = {
            p['identity'][2] for p in profiles
            if isinstance(p, dict) and p.get('view') == 'accounts'
            and isinstance(p.get('identity'), list)
            and p['identity'][:2] == ['codex', account['id']]
            and ((len(p['identity']) == 4 and p['identity'][3] == subject_binding)
                 or (len(p['identity']) == 3 and p.get('verified_subject_binding') == subject_binding))
        }
        if not emails:
            return
        contexts = self.read(self.directory / 'snapshots.json').get('contexts', {})
        entries = [v.get('accounts', {}) for v in contexts.values() if isinstance(v, dict)]
        for entry in sorted(entries, key=lambda e: e.get('updated_at', ''), reverse=True):
            for item in entry.get('data', {}).get('accounts', []):
                if item.get('id') == account['id'] and item.get('email') in emails and item.get('login_status') == 'ready':
                    self.save_profile(account, item, observed_at=item.get('profile_observed_at') or item.get('observed_at'))
                    self.save_usage(account, item)
                    return

    def cached(self, account):
        profile = self.get(account, 'profile')
        if profile.get('invalidated'):
            return {}
        usage = self.get(account, 'usage')
        analysis = self.get(account, 'analysis')
        result = {**{k: v for k, v in profile.items() if k in PROFILE},
                  **{k: v for k, v in usage.items() if k in USAGE}}
        metadata = usage.get('metadata') if isinstance(usage.get('metadata'), dict) else {}
        profile_status = profile.get('profile_status') if isinstance(profile.get('profile_status'), dict) else {}
        subject = account.get('subject_id')
        expected = hashlib.sha256(subject.encode('utf-8')).hexdigest() if isinstance(subject, str) and subject else profile_status.get('subject_binding')
        # Cache reads retain the last refresh outcome only for the verified
        # subject. They are not a new failed authentication attempt.
        if expected and metadata.get('subject_binding') == expected:
            result.update({key: metadata[key] for key in ('login_status', 'usage_refresh') if key in metadata})
        if analysis:
            result['reset_analysis'] = analysis
        return result

    def save_profile(self, account, item, observed_at=None):
        now = datetime.now(timezone.utc).isoformat()
        data = self.get(account, 'profile')
        data = {k: v for k, v in data.items() if k in PROFILE}
        for key in PROFILE:
            if item.get(key) is not None and not (key in ('name', 'name_source') and item.get('name_source') == 'unavailable'):
                data[key] = item[key]
        data['checked_at'] = observed_at or now
        self.write(account, 'profile', data)

    def save_usage(self, account, item, subject=None):
        # None 表示该字段此次未取得，0 是有效的新额度。
        data = self.get(account, 'usage')
        # 不属于页面投影：记录本次官方额度读取所核验的主体摘要，供没有
        # execution_accounts 主体的 current fallback 核验资料归属。
        binding = hashlib.sha256(subject.encode('utf-8')).hexdigest() if isinstance(subject, str) and subject else None
        metadata = data.get('metadata') if isinstance(data.get('metadata'), dict) else {}
        previous_binding = metadata.get('subject_binding') if isinstance(metadata.get('subject_binding'), str) else None
        # 主体改变时旧额度的缺省字段也不再可信：先废弃整段数据，不能让
        # 新主体的部分响应沿用旧主体的 weekly/reset_cards 等值。
        if binding is not None and previous_binding is not None and previous_binding != binding:
            data, metadata = {}, {}
        data.update({k: item[k] for k in USAGE if item.get(k) is not None})
        if item.get('login_status') in ('ready', 'unconfirmed', 'unavailable'):
            metadata['login_status'] = item['login_status']
        refresh = item.get('usage_refresh', {})
        if refresh.get('state') in ('ready', 'failed'):
            metadata['usage_refresh'] = {'state': refresh['state']}
            if refresh['state'] == 'failed':
                metadata['usage_refresh']['message'] = '额度更新失败，保留上次成功数据'
        if binding is not None:
            metadata['subject_binding'] = binding
        if metadata:data['metadata'] = metadata
        self.write(account, 'usage', data)

    def usage_subject_binding(self, account):
        """内部额度主体摘要；cached() 永不向页面投影该元数据。"""
        metadata = self.get(account, 'usage').get('metadata')
        binding = metadata.get('subject_binding') if isinstance(metadata, dict) else None
        return binding if isinstance(binding, str) and binding else None

    def save_analysis(self, account, analysis):
        """保存独立预测；分析失败时调用方可保留旧值而不覆盖官方用量。"""
        if not isinstance(analysis, dict):
            return
        allowed = {key: analysis[key] for key in ANALYSIS if key in analysis}
        if allowed:
            self.write(account, 'analysis', allowed)

    def invalidate(self, account):
        self.write(account, 'profile', {'invalidated': True})
        self.write(account, 'usage', {})
        self.write(account, 'analysis', {})
