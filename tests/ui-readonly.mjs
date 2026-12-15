import assert from 'node:assert/strict';
import vm from 'node:vm';
import fs from 'node:fs';
const window={addEventListener(){}};window.parent=window;
const context={window,parent:window,INITIAL_PAGE:'accounts',READONLY_ICONS:JSON.parse(fs.readFileSync(new URL('../ui/assets/readonly-icons.json',import.meta.url),'utf8')),WORKBENCH_MODULES:JSON.parse(fs.readFileSync(new URL('../native-entry-contract.json',import.meta.url),'utf8')).modules,document:{getElementById(){return null;},addEventListener(){}},console,Map,Set,URL};
vm.createContext(context);vm.runInContext(fs.readFileSync(new URL('../ui/readonly-primitives.js',import.meta.url),'utf8'),context);vm.runInContext(fs.readFileSync(new URL('../ui/readonly.js',import.meta.url),'utf8').replace('window.__workbenchReadonlyTest={','window.__workbenchReadonlyTest={navigation,setPage:value=>{s.page=value;},'),context);
const h=window.__workbenchReadonlyTest;
assert.equal(h.nativeUrl('javascript:alert(1)'),null);assert.equal(h.nativeUrl('codex://threads/id?token=secret'),null);assert.equal(h.nativeUrl('codex://threads/abc-123'),'codex://threads/abc-123');
assert.equal(h.defaultAccountMessage({applies_to:'all_sessions_current_default',routing_ready:true}),'默认账户已切换，下一次通过工作台网关的模型请求将使用此账户。');
assert.match(h.defaultAccountMessage({applies_to:'all_sessions_current_default',routing_ready:false}),/账户路由未就绪/);
const paidAccount={id:'paid',login_status:'ready',plan:'pro',subscription:{kind:'expires',date:'2030-01-31'},subscription_binding:'legacy-binding'};
const paidCard=h.accountView({accounts:[paidAccount]});
assert.match(paidCard,/<small>套餐到期时间：<time datetime="2030-01-31">2030-01-31<\/time><\/small>/);
assert.doesNotMatch(paidCard,/subscription.edit|<dialog|编辑会员日期/);
assert.doesNotMatch(h.accountView({accounts:[{...paidAccount,plan:'Free'}]}),/套餐到期时间|会员日期未提供/);
assert.match(h.accountView({accounts:[{...paidAccount,subscription:null}]}),/会员日期未提供/);
assert.equal(h.duration(null),'未提供');assert.equal(h.duration(0),'0 毫秒');assert.equal(h.duration(61234),'1 分 1 秒');
assert.equal(h.resetTime(null,0),'未提供');assert.equal(h.resetTime(0,0),'等待重置更新');assert.equal(h.resetTime(90061,0),'1 天后重置');assert.equal(h.resetTime(7200,0),'2 小时后重置');assert.equal(h.resetTime(60,0),'1 分钟后重置');
assert.equal(h.findText([{title:'修复 A'},{title:'检查 B'}],'修复',['title']).length,1);
assert.equal(h.accountTitle({email:'name@example.com'}),'用户名未提供');
assert.equal(h.accountTitle({display_name:'Jacob',email:'name@example.com'}),'Jacob');
assert.match(h.avatarMarkup({avatar_data_uri:'data:image/png;base64,AA=='}),/<img /);
assert.doesNotMatch(h.avatarMarkup({avatar_data_uri:'data:image/svg+xml;base64,PHN2Zz4='}),/<img /);
assert.doesNotMatch(h.avatarMarkup({avatar_data_uri:'https://example.invalid/avatar.png'}),/<img /);
assert.match(h.otherAccountCard({id:'p',label:'Provider label',display_name:'Jacob',provider_name:'Provider',field_notes:{}}),/>Jacob</);
const minimax={id:'minimax-text',name:'MiniMax 文本',model:'MiniMax-Text-01',base_url:'https://api.minimax.invalid/v1',provider_id:'minimax',provider_name:'MiniMax',model_type:'reasoning',validation_status:'pending'};
const legacy={id:'legacy',name:'未登记供应商模型',base_url:'https://legacy.invalid/v1',model_type:'embedding',validation_status:'pending'};
assert.deepEqual(JSON.parse(JSON.stringify(h.modelProviders([minimax,legacy]))),[{id:'minimax',name:'MiniMax'}]);
for(const query of ['MiniMax','minimax','minmax','mini max'])assert(h.modelMatches(minimax,query),query+' must find MiniMax');
assert(h.modelMatches(legacy,'未登记'));
assert(!h.modelMatches(legacy,'minimax'));
console.log('模型目录：供应商元数据、MiniMax 常见拼写和未登记供应商显示通过');
const root={a:{password:'first'},b:{password:'second'},zero:0,flag:false,blank:null};const paths=h.fieldPaths(root);
assert.equal(paths.length,5);assert.equal(h.fieldValue(root,['a','password']),'first');assert.equal(h.fieldValue(root,['b','password']),'second');assert.equal(h.fieldValue(root,['zero']),'0');assert.equal(h.fieldValue(root,['flag']),'false');assert.equal(h.fieldValue(root,['blank']),'null');assert.throws(()=>h.fieldValue(root,['missing']));
assert.equal(JSON.stringify(paths).includes('first'),false);assert.equal(JSON.stringify(paths).includes('second'),false);
assert.equal(h.payloadRoot({format:'workbench_credential_v1',fields:{credential:root}}),root);assert.equal(h.payloadRoot({format:'json',fields:root}),root);assert.equal(h.payloadRoot({format:'text',text:'synthetic'}).text,'synthetic');
const folders=[{id:'a',parent_id:null},{id:'b',parent_id:'a'},{id:'c',parent_id:'b'}];assert.equal(h.foldersIn(folders,'a').size,3);
assert.equal(h.readResult({structuredContent:{ok:true}}).ok,true);assert.throws(()=>h.readResult({isError:true,structuredContent:{error:{message:'expected'}}}),/expected/);
const script=fs.readFileSync(new URL('../ui/readonly.js',import.meta.url),'utf8');assert(!/setInterval\s*\(/.test(script));assert(!/\bprompt\s*\(/.test(script));assert(!/localStorage|sessionStorage/.test(script));assert(script.includes("'X-Workbench-Request':'1'"));
assert(!script.includes("bridge.tool('skill_detail'"));assert(!script.includes("bridge.tool('knowledge_detail'"));assert(!script.includes("bridge.tool('credential_details'"));
console.log('只读 UI：状态、空值、时间、字段精确定位、目录、响应解包及边界检查通过');

const icons=context.READONLY_ICONS;
for(const [native,asset] of Object.entries({terminal:'terminal',globe:'globe',customize:'sliders-horizontal',palette:'palette',logs:'file-text',book:'book-open','graduation-cap':'graduation-cap',brain:'brain','currency-dollar':'badge-dollar-sign',health:'heart',plant:'leaf'})){
 const html=h.entityIcon({icon:{kind:'symbol',value:native},color:'pink'});
 assert(html.includes(icons[asset]),native+' must use its configured symbol');assert(html.includes(h.color('pink')));
}
assert.notEqual(h.color('yellow'),h.color('blue'));assert.equal(h.color('#12AbEf'),'#12AbEf');assert.equal(h.color('red;position:fixed'),h.color(null));
assert(h.entityIcon({icon:{kind:'emoji',value:'🧭'}}).includes('🧭'));
assert(!h.entityIcon({icon:{kind:'emoji',value:'<img src=x onerror=alert(1)>'}}).includes('<img'));
assert(h.entityIcon({icon:{kind:'symbol',value:'unknown-symbol'}}).includes(icons.folder));
const svg=h.entityIcon({icon:{kind:'svg',value:'<svg xmlns="http://www.w3.org/2000/svg"><script>alert(1)</script></svg>'}});
assert(svg.includes('src="data:image/svg+xml,'));assert(!svg.includes('<script>'));assert(!svg.includes('<svg'));
const tag=h.entityTag({name:'<project>',icon:{kind:'symbol',value:'terminal'},color:'purple'});assert(tag.includes('&lt;project&gt;'));assert(tag.includes(h.color('purple')));assert(tag.includes(icons.terminal));
console.log('项目外观：原生符号映射、颜色、Emoji、SVG 图片隔离、未知图标和转义通过');

const keep={id:'a',name:'A'},replace={id:'b',name:'B'};
const base={revision:'r1',data:{skills:[keep,replace],total:2,obsolete:true}};
const patched=h.applySync(base,{revision:'r2',base_revision:'r1',reset:false,patch:{set:{total:2},remove:['obsolete'],collections:{skills:{key:'id',upsert:[{id:'c',name:'C'}],remove:['b'],order:['c','a']}}}});
assert.equal(patched.data.skills[1],keep);assert.equal(patched.data.skills[0].name,'C');assert.equal(base.data.skills[1],replace);assert(!Object.hasOwn(patched.data,'obsolete'));
assert.equal(h.applySync(base,{revision:'r1',unchanged:true}),base);
assert.throws(()=>h.applySync(base,{revision:'r2',base_revision:'stale',patch:{}}),/缓存版本/);
assert.throws(()=>h.applySync(null,{revision:'r1',unchanged:true}),/缓存版本/);
console.log('增量合并：新增、修改、删除、重排、对象复用、版本拒绝通过');

assert.equal(h.canonicalKey({b:1,a:{z:2,y:3}}),h.canonicalKey({a:{y:3,z:2},b:1}));
console.log('首屏缓存：规范缓存键、未知时间稳定和已知时间倒序通过');
// 自动显示采用精确白名单；嵌套项、未知项、带认证信息的 URL 仍遮挡。
assert(h.automaticField({path:['type']},'api-key'));
assert(h.automaticField({path:['authentication_tested']},false));
assert(h.automaticField({path:['endpoint']},'https://example.invalid/v1/chat/completions'));
for(const [path,value] of [[['api_key'],'synthetic'],[['password'],'synthetic'],[['extra','type'],'synthetic'],[['endpoint'],'https://example.invalid/?key=synthetic'],[['endpoint'],'https://synthetic@example.invalid'],[['host'],'user@host']])assert(!h.automaticField({path},value));

// 主账户优先于默认账户与更新时间，输入数组不被重排。
const accountOrder=[{id:'new',observed_at:30,is_default:true},{id:'main',observed_at:10,is_current:true},{id:'old',observed_at:20}];
assert.equal(h.orderedAccounts(accountOrder).map(x=>x.id).join(','),'main,new,old');assert.equal(accountOrder[0].id,'new');
const configData={folders:[{id:'p',name:'生产环境'},{id:'s',name:'数据服务器',parent_id:'p'},{id:'d',name:'开发环境'}],entries:[{id:'a',label:'业务数据库',folder_id:'s',service_type:'postgresql',service_type_label:'PostgreSQL',tags:['核心'],updated_at:10},{id:'b',label:'缓存',folder_id:'d',service_type:'redis',service_type_label:'Redis',tags:['内网'],updated_at:20}]};
assert.equal(h.folderPath(configData.folders,'s'),'生产环境 / 数据服务器');
assert.equal(h.filteredConfigurations(configData,'p','','').length,1);
assert.equal(h.filteredConfigurations(configData,'','','数据服务器')[0].id,'a');
assert.equal(h.filteredConfigurations(configData,'','redis','缓存')[0].id,'b');
assert.equal(h.folderPath([{id:'x',name:'X',parent_id:'y'},{id:'y',name:'Y',parent_id:'x'}],'x'),'Y / X');
console.log('配置中心：目录后代、循环保护、类型与搜索交集、目录搜索通过');

const countdownNow=Date.parse('2026-09-28T00:00:00Z');
for(const [seconds,expected] of [[172801,'2 天后'],[86400,'1 天后'],[86399,'23 小时后'],[3600,'1 小时后'],[3599,'59 分钟后'],[60,'1 分钟后'],[59,'0 分钟后'],[0,'已到预计时间'],[-1,'已到预计时间']]){
 assert.equal(h.resetCountdown(new Date(countdownNow+seconds*1000).toISOString(),countdownNow),expected);
}
assert.equal(h.resetCountdown('invalid',countdownNow),'未提供');
assert.equal(h.resetCountdown(null,countdownNow),'未提供');
assert.equal(h.resetCountdown((countdownNow+86400000)/1000,countdownNow),'1 天后');
assert.equal(h.resetCountdown(countdownNow+86400000,countdownNow),'1 天后');
const resetData={reset_analysis:{signal:'present',predicted_reset_window:{start:'2026-09-28T08:00:00+08:00',end:'2026-09-28T12:00:00+08:00',basis:'官方公告'},history_summary:{reported_count:4,tracked_count:2},confidence:.8,confidence_kind:'evidence_score',observed_at:'2026-09-27T09:00:00+08:00'},accounts:[{id:'a',email:'a@example.com',login_status:'ready',remaining_percent:80},{id:'b',email:'b@example.com',login_status:'ready',remaining_percent:60}]};
const resetNow=Date.parse('2026-09-28T00:00:00+08:00');
const present=h.resetAnalysisView(resetData.reset_analysis,resetNow);assert.match(present,/置信度 80%/);assert.doesNotMatch(present,/模型置信度/);assert.match(present,/>8 小时后<\/time> 至 <time[^>]+>12 小时后<\/time>/);assert.doesNotMatch(present,/人工重置信号|近期有信号|暂无法确认|官方公告|根据当前数据无法判断|没有可用预测/);assert.match(present,/2026\/09\/28/);
const pacificTime=h.resetAnalysisView({signal:'present',predicted_reset_at:'2026-09-29T23:30:00-07:00',observed_at:'2026-09-29T23:00:00-07:00'},Date.parse('2026-09-30T06:00:00Z'));assert.match(pacificTime,/>预计重置时间</);assert.match(pacificTime,/2026\/09\/30 14:30/);assert.match(pacificTime,/更新时间：2026\/9\/30 14:00:00/);
const deadlineNode=h.resetAnalysisView({signal:'present',predicted_reset_at:'2026-09-30T06:59:00Z',predicted_reset_kind:'deadline',observed_at:'2026-09-28T06:34:01Z'},resetNow);assert.match(deadlineNode,/>2 天后</);assert.match(deadlineNode,/title="2026\/09\/30 14:59"/);assert.doesNotMatch(deadlineNode,/至|参考时点|北京时间| 前</);assert.match(deadlineNode,/更新时间：2026\/9\/28 14:34:01/);
const coarseNode=h.resetAnalysisView({signal:'present',summary:'下周还会重置'});assert.match(coarseNode,/尚无具体节点/);
const legacyScore=h.resetAnalysisView({signal:'unknown',confidence:.65,confidence_kind:'model_assessment'});assert.match(legacyScore,/置信度未提供/);assert.doesNotMatch(legacyScore,/65%|模型置信度/);
const evidenceHistory=h.resetAnalysisView({signal:'present',predicted_reset_at:'2026-09-29T10:00:00+08:00',history_summary:{reported_count:55,tracked_count:null},evidence:[{source:'公告 A',error:'timeout'}],history:[{event_type:'manual_quota_reset'}]});assert.doesNotMatch(evidenceHistory,/来源 1\/2|覆盖不完整|本机历史|赠送重置卡|未获官方核验/);assert.match(evidenceHistory,/2026\/09\/29/);
const none=h.resetAnalysisView({signal:'none',history_summary:{reported_count:0,tracked_count:0}});assert.match(none,/>无</);assert.doesNotMatch(none,/人工重置信号|近期有信号|暂无法确认|根据当前数据无法判断|没有可用预测|未确定/);
const unknown=h.resetAnalysisView({signal:'unknown',history_summary:{reported_count:null,tracked_count:1}});assert.match(unknown,/未确定/);assert.doesNotMatch(unknown,/人工重置信号|近期有信号|暂无法确认|根据当前数据无法判断|没有可用预测|>无</);
const accountHtml=h.accountView(resetData);assert.doesNotMatch(h.accountView({...resetData,accounts:[{id:'ready',login_status:'ready',is_current:false,field_notes:{}}]}),/更新资料|data-profile-id/);assert.doesNotMatch(accountHtml,/>额度剩余</);assert.match(accountHtml,/aria-label="剩余额度百分比">80%/);assert.equal((accountHtml.match(/class="reset-analysis"/g)||[]).length,1);assert(accountHtml.indexOf('reset-analysis')<accountHtml.indexOf('class="account-grid"'));assert.equal((accountHtml.match(/class="card account"/g)||[]).length,2);
 h.setQuery(' a ');const searched=h.accountView(resetData);assert.doesNotMatch(searched,/class="reset-analysis"/);h.setQuery('   ');const whitespace=h.accountView(resetData);assert.match(whitespace,/class="reset-analysis"/);h.setQuery('');
console.log('账户重置分析：单实例宽卡片、全量账户搜索隔离、信号状态、时间范围与双口径计数通过');

const stale=h.resetAnalysisView({signal:"none",stale:true});assert.match(stale,/预计重置时间|置信度未提供|更新时间未提供/);assert.doesNotMatch(stale,/分析摘要|待更新|人工重置信号|近期有信号|暂无法确认|根据当前数据无法判断|没有可用预测/);
const pendingSummary=h.resetAnalysisView({signal:'present',summary:' 待更新 ',confidence:.65,confidence_kind:'evidence_score',observed_at:'2026-09-27T09:00:00+08:00'});assert.match(pendingSummary,/置信度 65%/);assert.doesNotMatch(pendingSummary,/分析摘要|待更新/);
assert.match(h.resetAnalysisView({signal:'present',summary:'本轮额度重置已全部生效。'}),/分析摘要[\s\S]*本轮额度重置已全部生效。/);
assert.doesNotMatch(h.resetAnalysisView({status:"likely_reset",announced_reset_at:"2026-09-26T18:17:00Z"}),/人工重置信号|近期有信号|暂无法确认|参考时点|根据当前数据无法判断|没有可用预测/);

for(const page of ['accounts','other_accounts','models']){h.setPage(page);const nav=h.navigation();assert.match(nav,/<div class="brand">/);assert.doesNotMatch(nav,/data-workbench-home|<button[^>]*class="brand"/);assert.doesNotMatch(nav,/账户与模型|data-group|subnav/);assert.equal((nav.match(/<nav /g)||[]).length,1);assert.match(nav,new RegExp(`data-page="${page}" aria-current="page"`));for(const id of ['accounts','other_accounts','models'])assert.match(nav,new RegExp(`data-page="${id}"`));for(const removed of ['config','knowledge','agents','connections','planning','projects','work_records'])assert.doesNotMatch(nav,new RegExp(`data-page="${removed}"`));}h.setPage('accounts');
console.log('工作台导航：Codex 账户、其他账户、模型服务三个标签页');

assert.equal(h.modelAvailability({availability_status:'payment_required'})[0],'需要付费');
assert.equal(h.modelAvailability({availability_status:'insufficient_balance'})[0],'余额不足');
assert.equal(h.modelAvailability({availability_status:'available'})[0],'可用');
assert.equal(h.modelAvailability({validation_status:'paused'})[0],'已暂停');
assert.equal(h.modelAvailability({availability_status:'paused'})[0],'已暂停');
assert(h.modelRefreshProgress({state:'validating',running:true,completed:3,total:8,added:2}).includes('3 / 8'));
assert(!h.modelRefreshProgress({state:'failed',error:'<script>x</script>'}).includes('<script>'));

assert.equal(h.modelRefreshProgress({state:'completed',running:false,added:46,total:64,completed:64}), '');
const toast={textContent:''};let timer=null;
context.document.getElementById=id=>id==='toast'?toast:null;
context.clearTimeout=()=>{timer=null;};
context.setTimeout=(callback,delay)=>{timer={callback,delay};return 1;};
h.observeModelRefresh({started_at:'old',state:'completed',running:false});
assert.equal(toast.textContent,'');
h.observeModelRefresh({started_at:'new',state:'validating',running:true});
h.observeModelRefresh({started_at:'new',state:'completed',running:false});
assert.equal(toast.textContent,'模型刷新已完成');assert.equal(timer.delay,10000);
timer.callback();assert.equal(toast.textContent,'');
h.observeModelRefresh({started_at:'new',state:'validating',running:true});
h.observeModelRefresh({started_at:'new',state:'completed',running:false});
assert.equal(toast.textContent,'');
assert.match(h.modelsView(),/id="model-status"/);
console.log('模型刷新完成提示：10 秒消失，历史作业和重复快照不重复提示；状态筛选入口存在');

const rguide=h.accountView({accounts:[{id:'a',login_status:'ready'}],
 reset_reminders:{policy:'官方窗口',items:[{title:'周额度将重置',level:'urgent',detail:'<script>bad</script>',at:'2030-03-01T00:00:00Z'}]},
 reset_analysis:{model:'MiniMax',confidence_kind:'evidence_score',confidence:.65,
 collection:{total:7,available:6,observed_at:'2030-02-28T00:00:00Z'},model_reviews:[{model:'MiniMax',signal:'present',status:'ok',summary:'存在公开信号'}],model_conflict:false,
 confidence_breakdown:{independent_sources:2,coverage:.8,time_precision:.9},
 historical_prediction:{backtest:{hits:3,total:6}},
 evidence:[{source:'codex_observatory',url:'https://codex.gussuriworks.com/api/current'},{source:'bad',url:'javascript:alert(9)'}]}});
assert.match(rguide,/周额度将重置/);assert.match(rguide,/data-level="urgent"/);
assert.match(rguide,/id="refresh-prediction"/);assert.match(rguide,/更新预测/);
assert.match(rguide,/1 收集资料/);assert.match(rguide,/6 \/ 7 个固定来源/);assert.match(rguide,/2 AI 分析/);assert.match(rguide,/模型判断对比/);assert.match(rguide,/3 重置提醒/);
assert.match(rguide,/MiniMax/);assert.match(rguide,/3\/6（50%）/);assert.match(rguide,/80% \/ 90%/);
assert.match(rguide,/Codex Observatory/);assert.doesNotMatch(rguide,/<script>|javascript:alert/);

assert.equal(h.predictionBusy({provider_tasks:[{id:'manual_reset',state:'ready'}]}),false);
assert.equal(h.predictionBusy({provider_tasks:[{id:'codex',state:'running'}]}),false);
assert.equal(h.predictionBusy({provider_tasks:[{id:'manual_reset',state:'queued'}]}),true);
