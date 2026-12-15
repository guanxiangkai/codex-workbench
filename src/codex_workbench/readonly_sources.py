"""工作台的只读数据适配器；不初始化、迁移或写入任何业务数据库。"""
from __future__ import annotations

from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
import hashlib
import json
import re
import sqlite3
import threading
from urllib.parse import quote, urlsplit

from .account_runtime import current_account_home, validate_account_home
from .accounts import normalize_account
from .account_snapshot import AccountSnapshot
from .codex_rpc import AccountRpc, RpcError
from .credentials import CredentialCatalog
from .configuration_metadata import read_organization
from .native_catalog import NativeCatalog
from .titles import safe_display_title


def timestamp():
    """返回 UTC 观察时间，和业务更新时间保持区分。"""
    return datetime.now(UTC).isoformat()


def _subject_binding(subject):
    """快照只保留主体的单向绑定，供离线资料复用核验而不向页面公开官方主体值。"""
    return hashlib.sha256(subject.encode('utf-8')).hexdigest() if isinstance(subject, str) and subject else None


def _bound_current_profile(account, cached, usage_subject_binding=None):
    """current 资料需与登记主体，或 fallback 最近核验的额度主体一致。"""
    if account.get('id') != 'current':
        # 非 current 已由登记主体约束，仍须从所有公开投影中移除内部摘要。
        value = dict(cached)
        status = value.get('profile_status')
        if isinstance(status, dict):
            value['profile_status'] = {key: field for key, field in status.items()
                                       if key != 'subject_binding'}
        return value
    status = cached.get('profile_status')
    observed = status.get('subject_binding') if isinstance(status, dict) else None
    registered = _subject_binding(account.get('subject_id'))
    valid = observed is not None and (
        observed == registered if registered is not None else observed == usage_subject_binding
    )
    if valid:
        value = dict(cached)
        value['profile_status'] = {key: field for key, field in status.items() if key != 'subject_binding'}
        return value
    return {key: value for key, value in cached.items()
            if key not in ('email', 'plan', 'name', 'name_source', 'profile_observed_at', 'profile_status')}


def _apply_bound_current_profile(item, account, snapshots):
    """以受主体校验的快照替换 current 资料，不能把先前投影残留在结果里。"""
    bound = _bound_current_profile(account, snapshots.cached(account), snapshots.usage_subject_binding(account))
    if account.get('id') == 'current':
        for key in ('name', 'name_source', 'profile_observed_at', 'profile_status'):
            item.pop(key, None)
    item.update(bound)
    if account.get('id') == 'current':
        item.setdefault('name', '用户名未提供')
        item.setdefault('name_source', 'unavailable')
    return item


@contextmanager
def connection(path):
    """仅打开已存在的数据库；禁止 SQL 写入及隐式建库。"""
    db = sqlite3.connect('file:' + quote(str(Path(path).resolve()), safe='/') + '?mode=ro', uri=True, timeout=2)
    db.row_factory = sqlite3.Row
    db.execute('PRAGMA query_only=ON')
    db.execute('PRAGMA trusted_schema=OFF')
    try:
        yield db
    finally:
        db.close()


def rows(path, table, fields):
    """从代码声明的白名单列读取配置；缺失表示未登记，损坏明确失败。"""
    if not Path(path).is_file():
        return []
    if not re.fullmatch(r'[a-z_]+', table) or any(not re.fullmatch(r'[a-z_]+', x) for x in fields):
        raise ValueError('无效的配置查询')
    with connection(path) as db:
        if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table,)).fetchone():
            return []
        available = {r[1] for r in db.execute(f'PRAGMA table_info({table})')}
        selected = [f for f in fields if f in available]
        if not selected:
            return []
        return [dict(r) for r in db.execute(f"SELECT {','.join(selected)} FROM {table} LIMIT 5000")]


class ReadonlyCredentials(CredentialCatalog):
    """复用目录解析逻辑，连接强制只读；不调用父类数据库初始化。"""
    def __init__(self, path, vault_command=None, organization_path=None):
        self.db_path = Path(path)
        self.organization_path = organization_path
        self.command = vault_command or Path.home() / '.codex/scripts/key-vault/key-vault.sh'
        self.poll_seconds = 0  # 仅用户读取时刷新；不启动轮询器。
        self._cache = None
        self._lock = threading.RLock()

    @contextmanager
    def _connection(self):
        with connection(self.db_path) as db:
            yield db

    def _folders(self, organization=None):
        organization = organization if organization is not None else read_organization(self.organization_path)
        folders = {f['id']: f for f in organization['folders']}
        folders.update({f['id']: f for f in rows(self.db_path, 'credential_folders', ['id','name','parent_id','color'])})
        return list(folders.values())

    def _entry_views(self, snapshot, organization=None):
        """保留和当前密文版本匹配的字段索引，绝不按标题猜测类型。"""
        organization = organization if organization is not None else read_organization(self.organization_path)
        saved = dict(organization['entries'])
        # 已有本机登记优先；缺失的展示字段仍可从持久配置读取。
        for row in rows(self.db_path, 'credential_organizer',
                        ['entry_id','label','description','display_type','folder_id','tags_json','color','organization_source']):
            saved[row['entry_id']] = {**saved.get(row['entry_id'], {}), **row}
        structures = {r['entry_id']: r for r in rows(self.db_path, 'credential_structure',
                      ['entry_id','revision','generation','source','structure_json'])}
        result = []
        for entry in snapshot['entries']:
            key = entry['entry_id']; meta = saved.get(key, {})
            value = {'id':key, 'reference':'vault:'+key, 'label':meta.get('label') or key,
                     'description':meta.get('description'), 'display_type':meta.get('display_type'),
                     'folder_id':meta.get('folder_id'), 'color':meta.get('color'),
                     'tags':self._decode_list(meta.get('tags_json','[]'),12,'标签'),
                     'organization_source':meta.get('organization_source') or 'unorganized'}
            value.update(self._structure_view(structures.get(key),entry.get('revision')))
            value.update({k:v for k,v in entry.items() if k!='entry_id'})
            result.append(value)
        return result

    def list(self):
        """一次读取展示配置，只展示当前保险库中实际存在的条目。"""
        snapshot = self._snapshot()
        organization = read_organization(self.organization_path)
        return {'folders': self._folders(organization), 'entries': self._entry_views(snapshot, organization),
                'status': dict(snapshot['status'])}


class ReadRpc(AccountRpc):
    """受限官方接口：无登录、执行、配置写入或通用方法转发。"""
    METHODS = CURRENT_METHODS = frozenset({'account/read','account/rateLimits/read','skills/list','plugin/list'})


def number(value):
    """只接受非负有限数字；未知不能变为零。"""
    import math
    return value if type(value) in (int,float) and math.isfinite(value) and value >= 0 else None


class NativeRead:
    """原生身份、技能、会话和执行轮次的只读投影。"""
    def __init__(self, path, codex, lease_fd=None, rpc_factory=ReadRpc, catalog=None, cwd=None):
        self.path, self.codex, self.lease_fd = Path(path), codex, lease_fd
        self.rpc_factory = rpc_factory
        self.catalog = catalog or NativeCatalog(Path(current_account_home()), include_archived=True)
        self.cwd = str(Path(cwd or Path.cwd()).resolve())
        self.account_snapshots = AccountSnapshot(self.path.parent)

    def rpc(self, home=None, current=True):
        """固定账户引用由本机登记决定，不接受浏览器提供的目录。"""
        return self.rpc_factory(self.codex, home or current_account_home(), self.lease_fd,
                                current=current, timeout=15)

    def save_reset_analysis(self, account_id, analysis):
        """按已登记账户绑定保存独立预测，避免把分析写进官方额度分片。"""
        if not isinstance(account_id, str) or not isinstance(analysis, dict):
            return
        saved = rows(self.path, 'execution_accounts',
                     ['id', 'codex_home', 'subject_id', 'expected_email'])
        account = next((item for item in saved if item.get('id') == account_id), None)
        if account is not None:
            self.account_snapshots.save_analysis(account, analysis)

    def identity(self, rpc):
        """官方返回的账户身份；不读取认证文件。"""
        value = rpc.request('account/read', {'refreshToken':False}) or {}
        return value.get('account')

    def _bind_legacy_current_profile(self, account, subject):
        """首次重新核验主体时仅补充旧快照的绑定，不读取或覆盖任何官网资料字段。"""
        if account.get('id') != 'current' or not account.get('subject_id') or subject != account.get('subject_id'):
            return False
        profile = self.account_snapshots.get(account, 'profile')
        status = profile.get('profile_status')
        if not profile or profile.get('invalidated') or (isinstance(status, dict) and status.get('subject_binding') is not None):
            return False
        binding = _subject_binding(subject)
        if binding is None:
            return False
        status = status if isinstance(status, dict) else {'source': 'legacy_snapshot'}
        self.account_snapshots.save_profile(account, {'profile_status': {**status, 'subject_binding': binding}})
        return True

    def profile_subject_binding(self, account_id):
        """供受控资料导入临时绑定使用；返回值是内部摘要，调用方不得投影页面。"""
        if not isinstance(account_id, str) or not account_id:
            return None
        saved = rows(self.path, 'execution_accounts', ['id', 'codex_home', 'subject_id', 'expected_email'])
        account = next((item for item in saved if item.get('id') == account_id), None)
        if account is None and account_id == 'current':
            account = {'id': 'current'}
        if account is None:
            return None
        profile = self.account_snapshots.get(account, 'profile')
        status = profile.get('profile_status') if isinstance(profile, dict) else None
        binding = status.get('subject_binding') if isinstance(status, dict) else None
        if not isinstance(binding, str) or not binding:
            return None
        registered = _subject_binding(account.get('subject_id'))
        valid = binding == registered if registered is not None else (
            binding == self.account_snapshots.usage_subject_binding(account))
        return binding if valid else None

    def accounts(self, *, cached_only=False, profile_refresh_id=None, profile_first_only=False):
        """读取已登记账户，并在身份变化时丢弃不匹配的额度。"""
        saved = rows(self.path,'execution_accounts', ['id','name','display_name','expected_email','codex_home','kind','subject_id'])
        # 旧版本留下的未确认登录记录不是已登记账户，不投影为空白卡片。
        saved = [a for a in saved if a.get('id') == 'current' or a.get('subject_id')]
        preferences=rows(self.path,'preferences',['singleton','default_execution_account_id'])
        preference=next((p for p in preferences if p.get('singleton')==1),None)
        default_id=preference.get('default_execution_account_id') if preference is not None else next((a['id'] for a in saved if a.get('id')=='current'),None)
        current = next((a for a in saved if a.get('id')=='current'), {'id':'current','name':'Codex','kind':'current'})
        records = [current] + [a for a in saved if a.get('id')!='current']
        if profile_refresh_id is not None:
            records = [a for a in records if a['id'] == profile_refresh_id]
        result=[]
        for a in records:
            is_current = a['id']=='current'
            item={'id':a['id'],'name':'用户名未提供','name_source':'unavailable', 'is_current':is_current,'is_default':a['id']==default_id,
                  'email':None,'plan':None,'login_status':'unavailable','remaining_percent':None,
                  'resets_at':None,'reset_cards':None,'observed_at':timestamp()}
            if not cached_only:
                self.account_snapshots.migrate(a)
            _apply_bound_current_profile(item, a, self.account_snapshots)
            if cached_only:
                item.setdefault('usage_refresh', {'state':'cached','message':'显示上次成功数据，后台更新额度'})
                result.append(item);continue
            try:
                home=current_account_home() if is_current else validate_account_home(a.get('codex_home'))
                with self.rpc(home,is_current) as rpc:
                    # 每次额度刷新均以官方当前身份核验；显示资料的冻结不能影响主体校验。
                    identity=self.identity(rpc)
                    if not isinstance(identity,dict) or identity.get('type')!='chatgpt':
                        self.account_snapshots.invalidate(a)
                        item={k:v for k,v in item.items() if k not in ('email','plan','name','name_source','remaining_percent','resets_at','reset_cards','observed_at','usage_windows','rate_limit_reset_credits')}
                        item['login_status']='not_logged_in';result.append(item);continue
                    if a.get('expected_email') and str(identity.get('email') or '').casefold()!=a['expected_email'].casefold():
                        self.account_snapshots.invalidate(a)
                        item={'id':a['id'],'is_current':is_current,'is_default':a['id']==default_id,'login_status':'identity_mismatch'};result.append(item);continue
                    usage=rpc.request('account/rateLimits/read') or {}
                    if identity!=self.identity(rpc):
                        self.account_snapshots.invalidate(a)
                        item={'id':a['id'],'is_current':is_current,'is_default':a['id']==default_id,'login_status':'identity_mismatch'};result.append(item);continue
                    subject=usage.get('accountId')
                    if not isinstance(subject,str) or not subject:
                        raise RpcError('无法确认账户身份')
                    if a.get('subject_id') and subject!=a['subject_id']:
                        self.account_snapshots.invalidate(a)
                        item={'id':a['id'],'is_current':is_current,'is_default':a['id']==default_id,'login_status':'identity_mismatch'};result.append(item);continue
                    if self._bind_legacy_current_profile(a, subject):
                        _apply_bound_current_profile(item, a, self.account_snapshots)
                    # 只有显式资料更新才写 profile。定时额度刷新不得覆盖首次确认的资料。
                    if profile_refresh_id == a['id'] and (not profile_first_only or not self.account_snapshots.get(a, 'profile').get('checked_at')):
                        profile_item={'email':identity.get('email'),'plan':identity.get('planType')}
                        display=next((identity[k] for k in ('username','displayName','name') if isinstance(identity.get(k),str) and identity[k].strip() and '@' not in identity[k]),None)
                        if display:profile_item.update(name=display.strip(),name_source='official')
                        profile_item['profile_status']={'source':'official_rpc','name':'available' if display else 'missing',
                                                        'avatar':'missing','subject_binding':_subject_binding(subject)}
                        self.account_snapshots.save_profile(a,profile_item)
                        _apply_bound_current_profile(item, a, self.account_snapshots)
                    now=datetime.now(UTC); normalized=normalize_account(usage,observed_at=now,current_account_id=subject,now=now)
                    # 周窗口从官方桶中选择，只有明确 Codex 主桶时展示，不借用 Spark 的额度。
                    limits=usage.get('rateLimitsByLimitId') or {}
                    bucket=limits.get('codex') if isinstance(limits,dict) else None
                    if bucket is None:
                        legacy=usage.get('rateLimits')
                        if isinstance(legacy,dict) and legacy.get('limitId') in (None,'codex'):
                            bucket=legacy
                    window=next((v for k,v in (bucket or {}).items() if k in ('primary','secondary') and isinstance(v,dict) and v.get('windowDurationMins')==10080),None)
                    percent=number(window.get('usedPercent')) if window else None
                    if percent is not None:item['observed_at']=timestamp()
                    # 新隔离目录已完成官方登录但尚未由 account_status 登记主体时，
                    # 不能显示为可设默认；保留官方资料，提示用户完成确认步骤。
                    status = 'unconfirmed' if not is_current and not a.get('subject_id') else 'ready'
                    if normalized.get('identityMatch'):
                        item['usage_windows'] = normalized.get('limits', {}).get('codex')
                        # Only the status and expiry are needed for reminders.
                        credits = usage.get('rateLimitResetCredits')
                        credit_rows = credits.get('credits') if isinstance(credits,dict) else None
                        item['rate_limit_reset_credits'] = {'available_count': normalized.get('resetCredits'), 'credits': [
                            {'status': 'available', 'expires_at': row.get('expiresAt')}
                            for row in (credit_rows if isinstance(credit_rows,list) else [])
                            if isinstance(row,dict) and row.get('status') == 'available'
                            and type(row.get('expiresAt')) in (str,int,float)]}
                    item.update(email=identity.get('email'),plan=identity.get('planType'),login_status=status,
                                remaining_percent=max(0,min(100,100-percent)) if percent is not None else None,
                                resets_at=number(window.get('resetsAt')) if window else None,reset_cards=normalized.get('resetCredits'))
                    item['usage_refresh']={'state':'ready'} if percent is not None else {'state':'failed','message':'未取得本次周额度，保留上次成功数据'}
                    self.account_snapshots.save_usage(a, item, subject=subject)
                    _apply_bound_current_profile(item, a, self.account_snapshots)
            except (OSError,ValueError,sqlite3.Error):
                item['login_status']='unavailable'
                item['usage_refresh']={'state':'failed','message':'额度更新失败，保留上次成功数据'}
                # Persist the outcome without inventing a new observation time
                # or changing the last successful quota/profile values.
                self.account_snapshots.save_usage(a, {key:item[key] for key in ('login_status', 'usage_refresh')})
            result.append(item)
        return result

    def refresh_profile(self, account_id, *, only_missing=False):
        """显式读取官方资料；正常调度刷新永远不调用此写入路径。"""
        if not isinstance(account_id, str) or not account_id:
            raise ValueError('账户标识无效')
        accounts = self.accounts(profile_refresh_id=account_id, profile_first_only=only_missing)
        account = next((item for item in accounts if item.get('id') == account_id), None)
        if account is None:
            raise ValueError('账户不存在或尚未确认')
        if account.get('login_status') != 'ready':
            raise ValueError('账户未完成官方登录或主体核验')
        return account

    def _skill_records(self):
        """官方技能发现结果；不把工作台自建角色冒充原生技能。"""
        with self.rpc() as rpc:
            response=rpc.request('skills/list',{'cwds':[self.cwd],'forceReload':True}) or {}
        result=[];seen=set()
        for group in response.get('data',[]):
            for skill in group.get('skills',[]):
                if not isinstance(skill,dict) or not isinstance(skill.get('path'),str):continue
                identity=hashlib.sha256(skill['path'].encode()).hexdigest()[:32]
                if identity in seen:continue
                seen.add(identity);interface=skill.get('interface') or {}
                result.append({'id':identity,'name':skill.get('name'),'display_name':interface.get('displayName') or skill.get('name'),
                               'description':skill.get('description') or '', 'short_description':interface.get('shortDescription') or skill.get('shortDescription'),
                               'updated_at':self._skill_modified(skill['path']),'enabled':skill.get('enabled') is True,'scope':skill.get('scope'),'plugin_id':skill.get('pluginId'),'source':'codex','path':skill['path']})
        return result

    @staticmethod
    def _skill_modified(path):
        try:return Path(path).stat().st_mtime
        except OSError:return None

    def skills(self):
        """展示全部原生发现的技能；不公开配置仓库绝对路径。"""
        return [{k:v for k,v in x.items() if k!='path'} for x in self._skill_records()]

    def skill_sources(self):
        """仅供资源适配器定位技能内静态资产，不能由客户端传入路径。"""
        return [{'id':x['id'],'name':x['display_name'] or x['name'],'path':x['path']} for x in self._skill_records()]

    def plugins(self):
        """只读本地已安装插件目录，不强制刷新远端市场。"""
        with self.rpc() as rpc:
            result=rpc.request('plugin/list',{'cwds':[self.cwd],'forceRefetch':False,'marketplaceKinds':['local']}) or {}
        values=[];seen=set()
        for market in result.get('marketplaces',[]):
            for item in market.get('plugins',[]):
                if not item.get('installed') or item.get('id') in seen:continue
                seen.add(item['id']);interface=item.get('interface') or {}
                values.append({'id':'plugin:'+item['id'],'name':interface.get('displayName') or item.get('name'),
                               'kind':'plugin','enabled':item.get('enabled') is True,'source':'codex_plugin_catalog',
                               'version':item.get('localVersion') or item.get('version'),'availability':'unverified'})
        return values

    def snapshot(self):
        """当前主体明确后才选取账户侧栏；不在身份不明时推断账户。"""
        with self.rpc() as rpc:
            before=self.identity(rpc)
            if not isinstance(before,dict):raise RpcError('当前账户信息不可用')
            limits=rpc.request('account/rateLimits/read') or {}
            if before!=self.identity(rpc) or not isinstance(limits.get('accountId'),str):raise RpcError('账户身份发生变化')
        value=self.catalog.snapshot(limits['accountId'])
        if value.get('status',{}).get('state')!='ok':raise RpcError('原生目录暂时无法读取')
        return value
