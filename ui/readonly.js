/* 工作台：目录视图、宿主桥接与本机任务、资料操作。 */
(()=>{'use strict';
/** 仅翻译展示名称，原始标识保留用于查找和工具调用。 */
const CHINESE_TITLES={
 __proto__:null,
 "Docker Linux DevOps": "容器与系统运维",
 "Documents": "文档编辑",
 "PDF": "便携文档处理",
 "Presentations": "演示文稿制作",
 "Security Threat Model": "安全威胁建模",
 "Seedance 2.0 Skill OS": "视频创作助手",
 "sites:sites-building": "网站搭建",
 "sites:sites-hosting": "网站托管",
 "Software Quality": "软件质量保障",
 "Spreadsheets": "电子表格处理",
 "Excel Live Control": "表格实时控制",
 "Template Creator": "模板创建",
 "Visualize": "交互可视化",
 "Image Gen": "图像生成",
 "OpenAI Docs": "OpenAI 官方文档",
 "Plugin Creator": "插件创建",
 "Review Agent": "代码审查助手",
 "Skill Creator": "技能创建",
 "Skill Installer": "技能安装",
 "BodoniModa-Italic[opsz,wght]": "波多尼衬线字体（可变斜体）",
 "BodoniModa[opsz,wght]": "波多尼衬线字体（可变正体）",
 "OFL": "开放字体许可证",
 "hero-cinematic": "电影风格主视觉",
 "hero-command-center": "创作指挥台主视觉",
 "hero-dark": "深色主视觉",
 "hero-global-filmmaker-mode": "全球导演模式主视觉",
 "hero-light": "浅色主视觉",
 "infographic-cdn-delivery-map": "内容分发网络交付图",
 "infographic-production-delivery": "制作与交付流程图",
 "infographic-professional-qc-stack": "专业质量检查体系图",
 "infographic-reference-role-map": "参考素材角色关系图",
 "infographic-skill-capabilities": "技能能力信息图",
 "masthead-outlines": "刊头轮廓素材",
 "skill-map-cinematic": "电影风格技能地图",
 "skill-map": "技能地图",
 "skill-os-infographic": "技能系统信息图",
 "file-document": "文档文件图标",
 "file-presentation": "演示文稿文件图标",
 "file-spreadsheet": "电子表格文件图标",
 "plugin-creator-small": "插件创建图标（小）",
 "plugin-creator": "插件创建",
 "imagegen-small": "图像生成图标（小）",
 "imagegen": "图像生成",
 "openai-small": "官方文档图标（小）",
 "openai": "官方文档图标",
 "skill-installer-small": "技能安装图标（小）",
 "skill-installer": "技能安装",
 "site-preview": "网站预览图",
 "skill-creator-small": "技能创建图标（小）",
 "skill-creator": "技能创建",
 "search": "搜索",
 "chevron-down": "向下展开",
 "chevron-up": "向上收起",
 "chevron-left": "向左展开",
 "chevron-right": "向右展开",
 "arrow-left": "向左箭头",
 "arrow-right": "向右箭头",
 "check": "勾选",
 "x": "关闭",
 "plus": "添加",
 "minus": "减少",
 "menu": "菜单",
 "settings": "设置",
 "sliders-horizontal": "水平调节",
 "user": "用户",
 "users": "用户组",
 "folder": "文件夹",
 "folder-open": "打开文件夹",
 "file": "文件",
 "file-text": "文本文件",
 "copy": "复制",
 "eye": "显示",
 "eye-off": "隐藏",
 "lock": "锁定",
 "shield": "安全盾牌",
 "database": "数据库",
 "server": "服务器",
 "cloud": "云端",
 "globe": "网络",
 "mail": "邮件",
 "bell": "通知",
 "calendar": "日历",
 "clock": "时钟",
 "circle-question-mark": "帮助",
 "info": "信息",
 "circle-alert": "警告",
 "circle-check": "完成",
 "circle-x": "取消",
 "circle-pause": "暂停",
 "circle-play": "播放",
 "archive": "归档",
 "inbox": "收件箱",
 "layout-dashboard": "仪表盘布局",
 "list-filter": "列表筛选",
 "ellipsis": "更多",
 "palette": "调色板",
 "panels-top-left": "页面面板",
 "book-open": "阅读",
 "sparkles": "灵感",
 "code": "代码",
 "download": "下载",
 "upload": "上传",
 "external-link": "外部链接",
 "image": "图片",
 "heart": "喜爱",
 "star": "收藏",
 "refresh-cw": "刷新",
 "InterVariable": "英特无衬线可变字体",
 "LICENSE": "使用许可证",
 "fonts": "字体样式",
 "design-brief": "设计简报模板",
 "review-record": "评审记录模板",
 "semantic-page": "语义页面模板",
 "foundation": "基础设计令牌",
 "visualize": "交互可视化",
 "06-docker-linux-devops": "容器与系统运维",
 "documents:documents": "文档编辑",
 "pdf:pdf": "便携文档处理",
 "presentations:Presentations": "演示文稿制作",
 "security-threat-model": "安全威胁建模",
 "seedance-20": "视频创作助手",
 "software-quality": "软件质量保障",
 "spreadsheets:Spreadsheets": "电子表格处理",
 "spreadsheets:excel-live-control": "表格实时控制",
 "template-creator:template-creator": "模板创建",
 "visualize:visualize": "交互可视化",
 "openai-docs": "OpenAI 官方文档",
 "review-agent": "代码审查助手"
};
/** 优先使用已命名的中文标题；未知名称保留标识和中文类别，避免不同条目显示同一占位名称。 */
function chineseTitle(value,kind='条目'){
 const name=String(value||'').trim();
 return CHINESE_TITLES[name]||(/[\u3400-\u9fff]/.test(name)?name:name?`${kind} · ${name}`:kind);
}
function accountTitle(x){for(const value of [x.display_name,x.username,x.name])if(typeof value==='string'&&value.trim()&&!value.includes('@'))return value.trim();return '用户名未提供';}
function avatarMarkup(account){
 const uri=typeof account.avatar_data_uri==='string'?account.avatar_data_uri:'';
 return /^data:image\/(?:png|jpeg|webp);base64,[A-Za-z0-9+/]+={0,2}$/.test(uri)
  ?`<span class="avatar"><img src="${E(uri)}" alt=""></span>`
  :`<span class="avatar">${I('user')}</span>`;
}
const PAGES=Object.fromEntries(WORKBENCH_MODULES.map(x=>[x.id,x.name]));
const NAV={accounts:'user',other_accounts:'users',models:'brain'};
const STATES={backlog:['待处理','orange','inbox'],ready:['待执行','blue','clock'],running:['执行中','purple','circle-play'],done:['已完成','green','circle-check'],archived:['已归档','muted','archive']};
const TYPES={image_generation:'图像生成',video_generation:'视频生成',reasoning:'推理',multimodal:'多模态',speech_to_text:'语音转文字',text_to_speech:'文字转语音',embedding:'嵌入',rerank:'重排序',unconfigured:'未配置'};
const RESULTS={completed:'成功',failed:'失败',interrupted:'已中断',cancelled:'已取消',inProgress:'执行中'};
const VALIDATION={verified:'可用',failed:'验证失败',pending:'未验证',validating:'生成中',paused:'已暂停'};
const AVAILABILITY={paused:['已暂停','muted'],available:['可用','green'],insufficient_balance:['余额不足','orange'],payment_required:['需要付费','orange'],access_denied:['凭据或权限受限','red'],missing_credential:['待配置 Key','orange'],unavailable:['模型或接口不可用','red'],temporary_error:['暂时失败','yellow'],verification_failed:['验证未通过','red'],unsupported_validation:['待适配验证','muted'],unverified:['未验证','muted'],validating:['生成中','blue']};
/** 可用性只引用实际调用证据；付费拦截不能误报为模型不存在。 */
function modelAvailability(model){return AVAILABILITY[model.availability_status]||AVAILABILITY[({verified:'available',pending:'unverified',validating:'validating',paused:'paused'})[model.validation_status]||'verification_failed'];}
const KINDS={private_key:'私钥',certificate:'证书',api_key:'接口密钥',credential:'账户凭证',secret:'密钥',token:'访问令牌',password:'密码',ssh:'安全远程连接',other:'配置记录',unknown:'未分类配置'};
const LABELS={type:'类型',purpose:'用途',source:'来源',authentication_tested:'已验证认证',account:'账户',username:'用户名',password:'密码',key:'密钥',api_key:'接口密钥',token:'访问令牌',endpoint:'服务地址',base_url:'接口地址',host:'主机',ip:'IP 地址',port:'端口',database:'数据库',database_type:'数据库类型',database_index:'数据库索引',namespace:'命名空间',group:'配置组',bucket:'存储桶',region:'区域',access_key:'访问标识',secret_key:'访问密钥',private_key:'私钥',public_key:'公钥',description:'说明',remote_path:'路径',passphrase:'口令',certificate:'证书',kubeconfig:'集群连接配置',extra_config:'扩展配置'};
const A=x=>Array.isArray(x)?x:[];const E=x=>String(x??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const I=(name,cls='')=>`<span class="icon ${E(cls)}" aria-hidden="true">${READONLY_ICONS[name]||READONLY_ICONS['file-text']||''}</span>`;
const primitives=window.createWorkbenchReadonlyPrimitives?.({escape:E,icon:I});
if(!primitives)throw Error('只读渲染组件未加载');
const {options,select,listCount,search:renderSearch,empty,toolbar:renderToolbar}=primitives;
const badge=(name,tone='muted')=>`<span class="badge ${E(tone)}">${E(name)}</span>`;
// 类型配色只表达类别；验证、登录和启用状态保留独立的语义色。
const CATEGORY={
 image_generation:['image','rose'],video_generation:['circle-play','rose'],reasoning:['brain','indigo'],multimodal:['sparkles','violet'],speech_to_text:['file-text','cyan'],text_to_speech:['bell','cyan'],embedding:['database','teal'],rerank:['list-filter','amber'],
 icon:['palette','violet'],image:['image','rose'],font:['book-open','indigo'],template:['panels-top-left','amber'],text:['file-text','teal'],tokens:['sliders-horizontal','cyan'],stylesheet:['code','indigo'],license:['shield','slate'],
 private_key:['key','violet'],certificate:['shield','teal'],api_key:['key','amber'],secret:['lock','amber'],token:['key','violet'],password:['lock','rose'],ssh:['terminal','indigo'],credential:['user','blue'],other:['settings','slate'],unknown:['circle-question-mark','slate']
};
Object.assign(CATEGORY,{postgresql:['database','blue'],database:['database','blue'],redis:['database','rose'],mongodb:['database','teal'],s3:['server','amber'],file_server:['server','amber'],github:['code','violet'],gitee:['code','rose'],gitlab:['code','amber'],gpg:['key','teal'],frontend_release:['code','blue'],backend_release:['server','indigo'],model_service:['brain','violet'],nacos:['settings','cyan'],dify:['sparkles','teal'],service:['server','slate']});
const category=k=>CATEGORY[k]||['file-text','slate'];
const typeBadge=(label,k)=>`<span class="badge type-badge" data-tone="${category(k)[1]}">${I(category(k)[0])}${E(label)}</span>`;
const symbol=(icon)=>`<span class="module-symbol">${I(icon)}</span>`;
/** 技能与知识共用主题图标；颜色只表示内容类别，不表示启用或审核状态。 */
const CARD_THEMES={
 engineering:['terminal','slate','工程规范'],architecture:['panels-top-left','indigo','架构设计'],
 backend:['server','blue','后端开发'],frontend:['code','teal','前端开发'],
 database:['database','cyan','数据管理'],operations:['settings','slate','系统运维'],
 models:['brain','violet','模型与推理'],agents:['sparkles','violet','智能应用'],
 workflow:['clock','amber','工作流程'],research:['search','blue','调研查询'],
 writing:['file-text','blue','文档编写'],contract:['list-filter','cyan','接口契约'],
 browser:['globe','cyan','浏览器与网站'],consistency:['refresh-cw','teal','数据一致性'],
 knowledge:['book-open','teal','知识管理'],security:['shield','rose','安全防护'],
 video:['circle-play','rose','视频创作'],quality:['circle-check','teal','质量验收'],
 spreadsheet:['columns-3','teal','电子表格'],liveSheet:['sliders-horizontal','cyan','实时表格'],
 template:['copy','amber','模板复用'],visualization:['layout-dashboard','indigo','可视化'],
 design:['palette','rose','视觉设计'],image:['image','rose','图像创作'],
 docs:['graduation-cap','blue','官方文档'],plugins:['plus','violet','插件扩展'],
 review:['eye','teal','代码审查'],skillCreate:['star','amber','技能创建'],
 skillInstall:['download','blue','技能安装'],account:['users','blue','账户管理'],
 credentials:['key','amber','身份凭据'],privacy:['lock','rose','隐私与加密'],
 storage:['cloud','cyan','同步与存储'],archive:['archive','slate','归档与恢复'],
 organization:['folder','indigo','资料组织']
};
const SKILL_THEMES={
 '01-personal-engineering-standard':'engineering','02-software-architect':'architecture',
 '03-java-spring-enterprise':'backend','04-vue3-enterprise':'frontend','05-database-engineer':'database',
 '06-docker-linux-devops':'operations','07-llm-engineer':'models','08-ai-application-engineer':'agents',
 '09-python-ai-service':'backend','10-workflow-automation':'workflow','11-research-agent':'research',
 '12-technical-writer':'writing','api-contract-check':'contract','backend-contract':'contract',
 'browser-acceptance':'browser','data-consistency-check':'consistency','frontend-state':'frontend',
 'manage-personal-knowledge':'knowledge','security-threat-model':'security','seedance-20':'video',
 'software-quality':'quality','web-design':'design','documents:documents':'writing','pdf:pdf':'writing',
 'presentations:presentations':'visualization','spreadsheets:spreadsheets':'spreadsheet',
 'spreadsheets:excel-live-control':'liveSheet','template-creator:template-creator':'template',
 'visualize:visualize':'visualization','imagegen':'image','openai-docs':'docs','plugin-creator':'plugins',
 'review-agent':'review','skill-creator':'skillCreate','skill-installer':'skillInstall',
 'sites:sites-building':'browser','sites:sites-hosting':'storage'
};
/** 优先使用标题判定知识主题，标签只在标题没有明确主题时补充。 */
const KNOWLEDGE_THEMES=[
 [/多账|账号切换|账户|account-switch/i,'account'],
 [/凭据|默认身份|credential|identity|key-vault/i,'credentials'],
 [/加密|秘密|私有|隐私|privacy|secret|encrypted/i,'privacy'],
 [/模型|推理|model-routing|inference/i,'models'],
 [/图标|配色|视觉|颜色|icon|visual|color/i,'design'],
 [/校验|验收|反馈|测试|validation|evaluation|feedback/i,'quality'],
 [/扫描|调研|研究|research/i,'research'],
 [/自我进化|self-evolution/i,'agents'],
 [/备份|恢复范围|归档|backup|archive/i,'archive'],
 [/文稿|文档|正式输出|markdown|document|artifact/i,'writing'],
 [/重装|云端|同步|icloud|reinstall|storage/i,'storage'],
 [/组织|分类|命名|公司|体系|organization|folder/i,'organization'],
 [/任务|流程|自动化|workflow|heartbeat|idempotency/i,'workflow'],
 [/知识|沉淀|knowledge/i,'knowledge']
];
function knowledgeTheme(item){
 for(const text of [String(item.title||''),A(item.tags).join(' ')]){
  const match=KNOWLEDGE_THEMES.find(([pattern])=>pattern.test(text));if(match)return match[1];
 }
 return 'knowledge';
}
/** 已登记技能按稳定名称匹配；新增技能用中文能力标题选择相同主题体系。 */
function skillTheme(item){
 const name=String(item.name||'').toLowerCase();
 if(Object.hasOwn(SKILL_THEMES,name))return SKILL_THEMES[name];
 return knowledgeTheme({title:skillTitle(item),tags:[]});
}
function cardSymbol(theme){
 const [icon,tone,label]=CARD_THEMES[theme]||CARD_THEMES.knowledge;
 return `<span class="module-symbol subject-symbol" data-tone="${tone}" title="${label}">${I(icon)}</span>`;
}

function tagBadge(label){const tones=['violet','blue','teal','rose','amber','cyan'];let hash=0;for(const ch of String(label))hash=(hash*31+ch.codePointAt(0))>>>0;return `<span class="badge tag-badge" data-tone="${tones[hash%tones.length]}">${E(label)}</span>`;}
const num=v=>typeof v==='number'&&Number.isFinite(v)?v:null;
const fmtDate=v=>v==null?'未提供':new Date(typeof v==='number'?v*1000:v).toLocaleString('zh-CN',{hour12:false});
const duration=v=>num(v)===null?'未提供':v<1000?`${Math.round(v)} 毫秒`:v<60000?`${Math.floor(v/1000)} 秒`:`${Math.floor(v/60000)} 分 ${Math.floor(v/1000)%60} 秒`;
function resetTime(v,now=Date.now()){if(num(v)===null)return '未提供';const d=v*1000-now;return d<=0?'等待重置更新':d>=86400000?`${Math.floor(d/86400000)} 天后重置`:d>=3600000?`${Math.floor(d/3600000)} 小时后重置`:`${Math.max(1,Math.ceil(d/60000))} 分钟后重置`;}
const nativeUrl=u=>typeof u==='string'&&/^codex:\/\/threads\/[a-zA-Z0-9_-]+$/.test(u)?u:null;
function canonicalKey(value){if(Array.isArray(value))return '['+value.map(canonicalKey).join(',')+']';if(value&&typeof value==='object')return '{'+Object.keys(value).sort().map(key=>JSON.stringify(key)+':'+canonicalKey(value[key])).join(',')+'}';return JSON.stringify(value);}
function timestamp(value){if(typeof value==='number'&&Number.isFinite(value))return Math.abs(value)<100_000_000_000?value*1000:value;const parsed=typeof value==='string'?Date.parse(value):NaN;return Number.isFinite(parsed)?parsed:null;}
function timestampOf(record,fields){for(const field of fields){const value=timestamp(record?.[field]);if(value!==null)return value;}return null;}
function recordTimestamp(record){return timestampOf(record,['updated_at','created_at','observed_at','updatedAt','createdAt','observedAt','last_checked_at','lastCheckedAt']);}
/** 未提供时间的来源顺序固定；仅把有权威时间的任务填回原来的已知时间槽位。 */
function newestBy(items,getTimestamp){const result=A(items).slice(),known=[];result.forEach((item,index)=>{const time=getTimestamp(item);if(time!==null)known.push({item,index,time});});const slots=known.map(entry=>entry.index);known.sort((a,b)=>b.time-a.time||a.index-b.index);slots.forEach((slot,index)=>{result[slot]=known[index].item;});return result;}
function newestRecords(items){return newestBy(items,recordTimestamp);}
const findText=(items,q,fields)=>!q?A(items):A(items).filter(x=>fields.some(k=>[String(x[k]??''),CHINESE_TITLES[x[k]]||''].some(value=>value.toLocaleLowerCase().includes(q.toLocaleLowerCase()))));
function payloadRoot(p){if(p.format==='text')return {text:p.text};if(['workbench_credential_v1','workbench_credential'].includes(p.format)&&p.fields?.credential!==undefined)return p.fields.credential;return p.fields;}
function fieldPaths(value,path=[],result=[],depth=0){if(result.length>=256)return result;if(value!==null&&typeof value==='object'&&depth<8&&Object.keys(value).length){for(const key of Object.keys(value)){if(result.length>=256)break;fieldPaths(value[key],[...path,key],result,depth+1);}}else result.push({path,type:value===null?'null':Array.isArray(value)?'array':typeof value});return result;}
function fieldValue(root,path){let value=root;for(const key of path){if(value===null||typeof value!=='object'||!Object.hasOwn(value,key))throw Error('字段已变化，请重新打开详情');value=value[key];}return typeof value==='string'?value:JSON.stringify(value,null,2);}
function foldersIn(folders,id){const result=new Set(id?[id]:[]);for(let n=0;n<folders.length;n++){let changed=false;for(const f of folders)if(result.has(f.parent_id)&&!result.has(f.id)){result.add(f.id);changed=true;}if(!changed)break;}return result;}
const readResult=r=>{if(r?.isError||r?.error)throw Error(r?.structuredContent?.error?.message||r.error?.message||'读取失败，请重试');const v=r?.structuredContent??r;if(!v||typeof v!=='object')throw Error('读取结果格式无效');return v;};
/** 公共读取及宿主消息统一限制等待时间；取消时释放计时器和监听器。 */
async function boundedRead(run,signal,timeoutMs=45000){
 const controller=new AbortController();
 const cancel=()=>controller.abort(signal.reason||new DOMException('读取已取消','AbortError'));
 let timer,onAbort;
 if(signal?.aborted)cancel();else signal?.addEventListener('abort',cancel,{once:true});
 try{
  const interrupted=new Promise((_,reject)=>{
   onAbort=()=>reject(controller.signal.reason);
   if(controller.signal.aborted)onAbort();else controller.signal.addEventListener('abort',onAbort,{once:true});
  });
  timer=setTimeout(()=>controller.abort(Error('读取超时，请重新读取')),timeoutMs);
  return await Promise.race([interrupted,Promise.resolve().then(()=>{controller.signal.throwIfAborted();return run(controller.signal);})]);
 }finally{clearTimeout(timer);signal?.removeEventListener('abort',cancel);controller.signal.removeEventListener('abort',onAbort);}
}
/** 网络错误仅说明连接未完成；不把断网、浏览器拦截或服务暂不可用误报为数据丢失。 */
async function fetchView(url,options){
 try{return await fetch(url,options);}
 catch(error){
  if(options.signal?.aborted)throw options.signal.reason||error;
  if(error?.name==='TypeError')throw Error('暂时无法连接本机工作台，请点击“重试”；若持续失败，请重新打开工作台。');
  throw error;
 }
}
class Bridge{
 constructor(){this.embedded=window.parent!==window;this.pending=new Map();this.ready=null;window.addEventListener('message',e=>{if(e.source!==parent||!e.data||e.data.jsonrpc!=='2.0')return;const d=e.data;if(d.method==='ui/notifications/tool-result'){receiveHostResult(d.params);return;}if(d.id&&this.pending.has(d.id)){const p=this.pending.get(d.id);d.error?p.reject(Error('宿主未完成读取请求')):p.resolve(d.result);}});}
 rpc(method,params,signal,timeoutMs){return boundedRead(active=>new Promise((resolve,reject)=>{
  const id=crypto.randomUUID();
  const finish=(callback,value)=>{this.pending.delete(id);active.removeEventListener('abort',cancel);callback(value);};
  const cancel=()=>finish(reject,active.reason);
  active.addEventListener('abort',cancel,{once:true});
  this.pending.set(id,{resolve:value=>finish(resolve,value),reject:error=>finish(reject,error)});
  try{parent.postMessage({jsonrpc:'2.0',id,method,params},'*');}catch(e){finish(reject,e);}
 }),signal,timeoutMs);}
 /** 原生读取先完成宿主握手；首屏缓存可提前渲染，不能提前调用工具。 */
 async initialize(){
  if(!this.embedded)return;
  if(!this.ready)this.ready=this.rpc('ui/initialize',{appInfo:{name:'codex-workbench-ui',version:'1.0.0'},appCapabilities:{},protocolVersion:'2026-01-26'}).then(()=>{parent.postMessage({jsonrpc:'2.0',method:'ui/notifications/initialized',params:{}},'*');}).catch(error=>{this.ready=null;throw error;});
  return this.ready;
 }
 async tool(name,args={},signal){
  const timeoutMs=45000;
  if(this.embedded){await this.initialize();signal?.throwIfAborted();return readResult(await this.rpc('tools/call',{name,arguments:args},signal,timeoutMs));}
  return boundedRead(async active=>{
   const response=await fetchView('/rpc',{method:'POST',headers:{'Content-Type':'application/json','X-Workbench-Request':'1'},body:JSON.stringify({name,arguments:args}),signal:active});
   if(!response.ok)throw Error('读取失败（HTTP '+response.status+'）');
   return readResult(await response.json());
  },signal,timeoutMs);
 }
 /** 官网资料采集由宿主浏览器完成；页面本身不接触第三方会话。 */
 async captureProfile(view,id){
  if(!this.embedded)throw Error('请在 Codex 内嵌工作台发起资料采集，由 Codex 核对官网当前账户');
  await this.initialize();
  const grant=await this.tool('account_profile_capture',{view,id});
  if(!grant?.capture_id)throw Error('未取得资料更新授权，请重试');
  const target=JSON.stringify({view,id,capture_id:grant.capture_id});
  const text=`请更新工作台账户资料 ${target}。先读取本地 workbench_state，核对目标账户；使用已有官方网页登录态，只读取官网可见的真实用户名、账户标识和头像。必须确认官网账户与目标账户一致；不一致或未登录时请用户在官网完成对应登录，绝不把当前浏览器另一个账户资料套用过来。用浏览器已观察图片下载能力保存真实头像为本地 data URI，使用本次 capture_id 调用 account_profile_import 一次性保存全部已核对字段；授权十分钟有效，过期时请重新发起资料采集；已确认官网没有的资料字段，通过 missing_fields 数组传入字段名（display_name、avatar_data_uri、account_identifier），清除旧值；尚未核对的字段省略并保留原值，不能把未观察到误判为不存在。不要提取 Cookie、Token 或重放私有接口。资料写入后仅用量由 Python 后台刷新，Codex 账户资料在首次登录时采集，其他账户资料在用户明确请求更新时改变。`;
  const result=await this.rpc('ui/message',{role:'user',content:[{type:'text',text}]});
  if(result?.isError)throw Error('Codex 尚未接受资料采集，请稍后重试');
  watchProfileCapture(view,id);
 }
 async openDocumentation(url){if(!['https://developers.openai.com/api/reference/resources/images/methods/generate','https://developers.openai.com/api/reference/resources/chat/subresources/completions/methods/create'].includes(url))throw Error('文档地址无效');if(this.embedded)return this.rpc('ui/open-link',{url});const a=document.createElement('a');a.href=url;a.target='_blank';a.rel='noopener noreferrer';a.click();}
 async open(url){if(!nativeUrl(url))throw Error('原生会话地址无效');if(this.embedded)return this.rpc('ui/open-link',{url});const a=document.createElement('a');a.href=url;a.click();}
 async openLogin(url,popup=null){if(!/^https:\/\/(?:auth\.openai\.com|auth0\.openai\.com|chatgpt\.com)(?:\/|$)/.test(url))throw Error('官方登录地址无效');if(this.embedded)return this.rpc('ui/open-link',{url});if(popup&&!popup.closed){popup.location.replace(url);return;}const a=document.createElement('a');a.href=url;a.target='_blank';a.rel='noopener noreferrer';a.click();}
}
const s={page:Object.hasOwn(PAGES,INITIAL_PAGE)?INITIAL_PAGE:(WORKBENCH_MODULES[0]?.id||'accounts'),data:{},query:'',section:'',project:'',session:'',folder:'',kind:'',modelProvider:'',modelStatus:'',modelMoreLoading:false,modelMoreError:'',modelRefreshStarting:false,predictionRefreshing:false,accountProvider:'',collapsedFolders:new Set(),loading:false,syncing:false,usageRefreshing:false,error:'',seq:0,detail:null,detailSeq:0,revealed:new Map(),fieldBusy:false,scope:'global'};
const root=document.getElementById('app');const bridge=new Bridge();let abort,snapshotPollTimer,resetCountdownTimer,snapshotPollAttempts=0;
// 保存状态独立于列表读取，切页和刷新不会重放写入。
s.accountSaving=null;
s.accountCreateBusy=false;s.accountChecking=null;s.loginRetry=null;
const viewCache=new Map();let cacheContext=null;
/** 只替换增量中的条目，保留未变化对象引用；版本不匹配时拒绝拼接。 */
function applySync(cached,response){
 if(response.unchanged){if(!cached||cached.revision!==response.revision)throw Error('缓存版本已失效');return cached;}
 if(response.reset){if(!response.data||typeof response.data!=='object')throw Error('同步数据无效');return {revision:response.revision,data:response.data};}
 if(!cached||cached.revision!==response.base_revision)throw Error('缓存版本已失效');
 const data={...cached.data},patch=response.patch;
 if(!patch||typeof patch!=='object')throw Error('同步数据无效');
 for(const key of A(patch.remove))delete data[key];
 for(const [key,value] of Object.entries(patch.set||{}))Object.defineProperty(data,key,{value,enumerable:true,writable:true,configurable:true});
 for(const [key,change] of Object.entries(patch.collections||{})){
  const values=new Map(A(data[key]).map(item=>[item[change.key],item]));
  for(const id of A(change.remove))values.delete(id);
  for(const item of A(change.upsert))values.set(item[change.key],item);
  const order=change.order??[...values.keys()];
  if(!Array.isArray(order)||order.some(id=>!values.has(id)))throw Error('同步集合无效');
  Object.defineProperty(data,key,{value:order.map(id=>values.get(id)),enumerable:true,writable:true,configurable:true});
 }
 return {revision:response.revision,data};
}
function rememberView(key,value){
 viewCache.delete(key);viewCache.set(key,value);
 while(viewCache.size>32||[...viewCache.values()].reduce((size,x)=>size+JSON.stringify(x.data).length,0)>4*1024*1024)viewCache.delete(viewCache.keys().next().value);
}
function installBootstrap(){
 const bootstrap=typeof WORKBENCH_BOOTSTRAP==='object'?WORKBENCH_BOOTSTRAP:null;if(!bootstrap||!Array.isArray(bootstrap.views))return false;
 if(typeof bootstrap.context==='string'&&bootstrap.context)cacheContext=bootstrap.context;
 let current=null;
 for(const item of bootstrap.views){
  if(!item||typeof item!=='object'||!item.args||typeof item.args!=='object'||typeof item.revision!=='string'||!item.revision||!item.data||typeof item.data!=='object')continue;
  const args={...item.args},data={...item.data,view:item.data.view||args.view};if(!Object.hasOwn(PAGES,args.view)||args.view!==data.view)continue;
  const record={revision:item.revision,data,args};rememberView(canonicalKey(args),record);
  const pageMatches=args.view===s.page;
  if(pageMatches&&(!current||canonicalKey(args)===canonicalKey({view:s.page})))current=record;
 }
 if(!current){if(typeof bootstrap.error==='string'&&bootstrap.error)s.error=bootstrap.error;return typeof bootstrap.error==='string'&&!!bootstrap.error;}
 s.data=current.data;s.loading=false;s.syncing=false;s.error=typeof bootstrap.error==='string'?bootstrap.error:'';return true;
}

/** 原生入口的首屏结果由宿主推送；不要忽略已有数据继续等待重复查询。 */
function receiveHostResult(result){
 if(!root||!bridge.embedded||s.detail||Object.keys(s.data).length)return;
 try{
  const value=readResult(result);
  if(value._bootstrap_pending===true)return;
  if(value.view!==s.page)return;
  const {_sync,...data}=value;
  if(!Object.hasOwn(PAGES,data.view))return;
  s.seq++;abort?.abort();clearSecrets();s.data=data;s.loading=false;s.syncing=false;s.error='';
  if(_sync&&typeof _sync.revision==='string'&&typeof _sync.context==='string'){
   if(cacheContext!==null&&cacheContext!==_sync.context)viewCache.clear();
   cacheContext=_sync.context;
   const next={revision:_sync.revision,data},args={view:data.view};
   rememberView(canonicalKey(args),next);
  }
  render();
 }catch(e){s.seq++;abort?.abort();s.loading=false;s.syncing=false;s.error=e.message;render();}
}
function clearSecrets(){s.detailSeq++;s.revealed.clear();s.fieldBusy=false;if(s.detail){s.detail.fields=[];s.detail.fieldsState='idle';s.detail.loading=false;}}
function message(value){const toast=document.getElementById('toast');if(toast)toast.textContent=value;}
const NATIVE_COLORS={blue:'#3566bc',green:'#087565',orange:'#b85a18',yellow:'#a87810',purple:'#7957bc',pink:'#bd448b',red:'#ba4545',gray:'#626b78',grey:'#626b78',default:'#20242c'};
const NATIVE_SYMBOLS={customize:'sliders-horizontal',logs:'file-text',book:'book-open','currency-dollar':'badge-dollar-sign',health:'heart',plant:'leaf'};
function color(v){return /^#[0-9a-f]{6}$/i.test(v||'')?v:Object.hasOwn(NATIVE_COLORS,v)?NATIVE_COLORS[v]:NATIVE_COLORS.default;}
/** 从原生外观投影图标；SVG 只进入独立图片上下文，不注入页面 DOM。 */
function entityIcon(entity,fallback='folder'){
 const icon=entity?.icon,value=icon?.value;let content=I(fallback);
 if(icon?.kind==='emoji'&&typeof value==='string'&&value.length<=64)content=`<span class="icon emoji" aria-hidden="true">${E(value)}</span>`;
 else if(icon?.kind==='symbol'&&typeof value==='string'){
  const symbol=Object.hasOwn(NATIVE_SYMBOLS,value)?NATIVE_SYMBOLS[value]:value;
  if(Object.hasOwn(READONLY_ICONS,symbol))content=I(symbol);
 }else if(icon?.kind==='svg'&&typeof value==='string'&&value.length<=65536&&/^\s*<svg[\s>]/i.test(value)){
  content=`<img class="icon" alt="" src="data:image/svg+xml,${E(encodeURIComponent(value))}">`;
 }
 return `<span class="entity-icon" style="color:${color(entity?.color)}">${content}</span>`;
}
function entityTag(entity,withIcon=true){return `<span class="project-tag" style="color:${color(entity.color)}">${withIcon?entityIcon(entity):''}${E(entity.name)}</span>`;}

// 视图状态只在适配层读取，底层积木可在任意页面上下文复用。
function search(){return renderSearch(PAGES[s.page],s.query);}
function toolbar(...content){return renderToolbar(...content);}

function entryTitle(e){return chineseTitle(e.label||e.name||e.id,'配置');}
function projectMeta(t){const p=A(s.data.projects).find(x=>x.id===t.project_id),sec=A(s.data.sections).find(x=>x.id===t.section_id);return [sec,p].filter(Boolean).map(entityTag).join('');}
function sessionsFiltered(){return A(s.data.sessions).filter(x=>(!s.section||(s.section==='__none__'?!x.section_id:x.section_id===s.section))&&(!s.project||x.project_id===s.project));}
function orderedAccounts(items){const sorted=newestRecords(items);return [...sorted.filter(a=>a.is_current),...sorted.filter(a=>!a.is_current)];}
function profileUpdateButton(account,view){if(view==='other_accounts'&&!['provider_id','id','usage_credential_id'].every(key=>account[key]))return '';return `<button class="soft profile-refresh" data-profile-view="${view}" data-profile-id="${E(account.id)}" ${s.profileUpdating||s.profileCapture?'disabled':''}>${s.profileUpdating===account.id?'正在请求…':'更新资料'}</button>`;}
async function updateProfile(view,id){if(s.profileUpdating||s.profileCapture)return;s.profileUpdating=id;s.error='';render();try{if(view==='accounts')await bridge.tool('account_profile_update',{id});await bridge.captureProfile(view,id);message('已请 Codex 核对官网资料；完成后会更新本地展示');}catch(error){s.error=error.message;}finally{s.profileUpdating=null;render();}}
function usageRefreshButton(){return `<button id="refresh-usage" class="soft usage-refresh" aria-busy="${s.usageRefreshing}" ${s.usageRefreshing?'disabled':''}>${s.usageRefreshing?'刷新中...':'刷新用量'}</button>`;}
const fmtResetDate=(v,minuteOnly=false)=>v==null?'未提供':new Date(typeof v==='number'?v*1000:v).toLocaleString('zh-CN',{hour12:false,timeZone:'Asia/Shanghai',...(minuteOnly?{year:'numeric',month:'2-digit',day:'2-digit',hour:'2-digit',minute:'2-digit'}:{})});
function resetCountdown(value,now=Date.now()){
 const at=timestamp(value);if(at===null)return '未提供';
 const remaining=at-now;
 if(remaining<=0)return '已到预计时间';
 const unit=remaining>=86400000?[86400000,'天']:remaining>=3600000?[3600000,'小时']:[60000,'分钟'];
 return `${Math.floor(remaining/unit[0])} ${unit[1]}后`;
}
function resetPredictionTime(value,now,announced=false){
 const at=timestamp(value);if(at===null)return '尚无具体节点';
 const label=announced&&at<=now?'预告时间已到，等待完成确认':resetCountdown(at,now);
 const time=`<time data-reset-at="${at}"${announced?' data-reset-announced="true"':''} datetime="${new Date(at).toISOString()}" title="${E(fmtResetDate(at/1000,true))}">${label}</time>`;
 return announced?`${E(fmtResetDate(at/1000,true))} 前（北京时间）<br>${time}`:time;
}
function updateResetCountdown(){
 clearTimeout(resetCountdownTimer);resetCountdownTimer=null;
 if(!root||document.hidden||s.page!=='accounts'||s.detail)return;
 const times=document.querySelectorAll('.reset-analysis [data-reset-at]');
 const now=Date.now();times.forEach(el=>{el.textContent=el.dataset.resetAnnounced&&Number(el.dataset.resetAt)<=now?'预告时间已到，等待完成确认':resetCountdown(Number(el.dataset.resetAt),now);});
 if(times.length)resetCountdownTimer=setTimeout(updateResetCountdown,60000);
}
function resetReminderView(data={}){
 const a=data.reset_analysis||{}, c=a.collection, items=A(data.reset_reminders?.items);
 if(!c&&!items.length&&!a.model_reviews&&!data.accounts?.length)return '';
 const reports=A(a.model_reviews).filter(Boolean);
 const votes={present:'发现预告',none:'未见预告',unknown:'尚未确认'};
 const grouped=new Map();
 for(const r of reports){
  const key=r.status==='ok'?r.model:r.summary;
  const previous=grouped.get(key);
  grouped.set(key,previous?{...r,model:previous.model+'、'+r.model}:r);
 }
 const reviews=[...grouped.values()].sort((x,y)=>Number(y.status==='ok')-Number(x.status==='ok')).map(r=>`<li><strong>${E(String(r.model||'模型'))} · ${r.status==='ok'?E(votes[r.signal]||'待确认'):'不可用'}</strong><span>${E(String(r.summary||'暂无判断'))}</span></li>`).join('');
 const collected=c?`${Number(c.available)||0} / ${Number(c.total)||7} 个固定来源 · ${E(fmtResetDate(c.observed_at,true))}`:'等待采集';
 const successful=reports.filter(r=>r.status==='ok').map(r=>r.model);
 const modelText=successful.length?successful.join('、'):a.model|| (a.model_status==='unavailable'?'主模型暂不可用，等待复核':'仅根据来源与历史估计');
 const rows=items.map(item=>`<li data-level="${item.level==='urgent'?'urgent':'early'}"><strong>${E(String(item.title||'额度提醒'))} · ${E(fmtResetDate(item.at,true))}</strong><span>${E(String(item.detail||''))}</span></li>`).join('');
 return `<section class="reset-steps" aria-label="重置预测三步">
 <div class="reset-step"><strong>1 收集资料</strong><span>${collected}</span><button id="refresh-prediction" class="soft" ${s.predictionRefreshing?'disabled':''}>${s.predictionRefreshing?'更新中…':'更新预测'}</button>${resetEvidenceView(a)}</div>
 <div class="reset-step"><strong>2 AI 分析</strong><span>${E(modelText)}</span><span>${E(a.consensus||'等待分析结果')}</span><details><summary>模型判断对比${a.model_conflict?' · 结论有分歧':''}</summary><ul>${reviews||'<li>尚无模型结果</li>'}</ul><small>优先使用 MiniMax。模型意见不增加信源数量。</small></details></div>
 <div class="reset-step reset-step-reminder"><strong>3 重置提醒</strong><span>${items.length?`当前有 ${items.length} 条提醒`:'当前没有到期提醒'}</span><details><summary>查看提醒规则</summary><p>官方读数显示周额度恢复、新增重置券，或查到已执行的明确原帖时，立即提醒。无需等待模型意见。</p><p>周额度剩余至少 10% 或重置券即将到期，提前 24 小时和 3 小时提醒。</p><p>人工重置须有明确时间。第三方预告还需两个模型确认。证据分达到 55% 提前 12 小时提醒一次，达到 80% 提前 24 小时和 3 小时提醒。历史估计或来源冲突时暂停提醒。</p></details></div>
 ${rows?`<ul class="reset-due">${rows}</ul>`:''}</section>`;
}
function resetEvidenceView(value){
 const allowed=/^https:\/\/(?:www\.)?(?:x\.com|openai\.com|codex-resets\.com|codexradar\.com|codexreset\.today|codex\.gussuriworks\.com|codexreset\.live|t\.me)\//i;
 const names={thsottiaux:'X · Tibo 动态',codex_resets:'Codex Resets',codex_radar:'Codex Radar',codex_x_archive:'X · 公开存档',reset_alerts_telegram:'Telegram · Reset Alerts',codex_reset_today:'Codex Reset Today',codex_observatory:'Codex Observatory'};
 const label=x=>names[x.source]||(/^thsottiaux_post_/.test(x.source)?'X · 原帖 '+String(x.source).slice(-5):'关联消息');
 const labels={no_relevant_evidence:'未取得相关正文',source_unavailable:'来源暂不可用',response_too_large:'来源内容过大',redirect_not_allowed:'跳转已拦截'};
 const rows=A(value.evidence).filter(x=>allowed.test(String(x?.url||''))).slice(0,14).map(x=>`<li>${x.error?`<span>${E(label(x))}：${E(labels[x.error]||'采集失败')}</span>`:`<a href="${E(x.url)}" target="_blank" rel="noopener noreferrer">${E(label(x))}</a>`}</li>`).join('');
 return rows?`<details class="reset-analysis-evidence"><summary>查看来源与采集状态</summary><ul>${rows}</ul></details>`:'';
}
function resetAnalysisView(analysis,now=Date.now()){
 const value=analysis&&typeof analysis==='object'?analysis:{};
 const candidateSignal=value.signal||((value.predicted_reset_at&&timestamp(value.predicted_reset_at)>now)?'present':'unknown');
 const signal=value.stale||value.error||!['present','none','unknown'].includes(candidateSignal)?'unknown':candidateSignal;
 const unavailable=Boolean(value.stale||value.error);
 const confidence=unavailable||value.confidence_kind!=='evidence_score'?null:num(value.confidence);
 const bounded=n=>Math.round(Math.max(0,Math.min(1,n))*100)+'%';
 const predicted=!unavailable&&value.predicted_reset_window&&typeof value.predicted_reset_window==='object'?value.predicted_reset_window:null;
 const point=unavailable?null:value.predicted_reset_at;
 const announced=!unavailable&&['scheduled','awaiting_confirmation'].includes(value.announcement_state)&&timestamp(point)!==null;
 const announcementUrl=announced&&/^https:\/\/x\.com\/thsottiaux\/status\/\d+$/.test(value.announcement_url||'')?value.announcement_url:null;
 const range=announced?resetPredictionTime(point,now,true):predicted?.start&&predicted?.end?`${resetPredictionTime(predicted.start,now)} 至 ${resetPredictionTime(predicted.end,now)}`:point?resetPredictionTime(point,now):'尚无具体节点';
 const historical=value.historical_prediction;
 const historyStart=timestamp(historical?.window?.start),historyEnd=timestamp(historical?.window?.end);
 const showHistory=!unavailable&&!(signal==='present'&&(point||predicted))&&historical?.category==='historical_estimate'&&historical.confidence_kind==='historical_reference'&&historical.confidence_label==='low'&&Number.isInteger(historical.sample_count)&&historical.sample_count>=5&&historyStart!==null&&historyEnd!==null&&historyStart<=historyEnd&&historyEnd>now;
 const historyDate=at=>new Date(at).toLocaleDateString('zh-CN',{timeZone:'Asia/Shanghai',year:'numeric',month:'2-digit',day:'2-digit'});
 const historyRange=showHistory?`${historyDate(historyStart)} 至 ${historyDate(historyEnd)}（历史估计）`:'';
 const rawSummary=typeof value.summary==='string'?value.summary.trim():'';
 const summary=showHistory?`${typeof historical.basis==='string'?historical.basis:'根据公开公告历史估计；低置信，不代表官方承诺。'}`:unavailable||rawSummary==='待更新'?'':rawSummary||(signal==='none'?'当前没有重置信号。':signal==='present'?'检测到近期重置信号，预计时间仅作参考。':'暂无足够数据确认重置信号。');
 const confidenceBadge=showHistory?badge('低置信 · 历史推测','muted'):announced?badge('已有明确预告','green'):confidence===null?badge('置信度未提供','muted'):badge(`证据置信度 ${bounded(confidence)}`,confidence>=.8?'green':'muted');
 const b=value.confidence_breakdown&&typeof value.confidence_breakdown==='object'?value.confidence_breakdown:null;
 const safeInt=x=>x!=null&&Number.isSafeInteger(Number(x))?Math.max(0,Number(x)):'未提供';
 const coverage=b?.coverage!=null&&Number.isFinite(Number(b.coverage))?Math.round(Math.max(0,Math.min(1,Number(b.coverage)))*100)+'%':'未提供';
 const precision=b?.time_precision!=null&&Number.isFinite(Number(b.time_precision))?Math.round(Math.max(0,Math.min(1,Number(b.time_precision)))*100)+'%':'未提供';
 const histBack=historical?.backtest&&Number.isFinite(Number(historical.backtest.hits))&&Number(historical.backtest.total)>0?`${safeInt(historical.backtest.hits)}/${safeInt(historical.backtest.total)}（${Math.round(Math.max(0,Math.min(1,Number(historical.backtest.total)?Number(historical.backtest.hits)/Number(historical.backtest.total):0))*100)}%）`:'未提供';
 const forecast=Number.isFinite(value.external_24h?.percent)&&!unavailable?`<span>第三方估算 · 未来 24 小时 ${Math.round(value.external_24h.percent)}%</span>`:'';
 const advice=value.announcement_state==='awaiting_confirmation'&&!unavailable?'预告时间已到，等待实际确认':unavailable?'资料已过期，暂停预测提醒':value.model_conflict&&b?.conflict?'模型意见有分歧，暂停预测提醒':b?.conflict?'来源时间有冲突，暂停预测提醒':value.review_pending?'等待两份模型判断，暂停预测提醒':confidence===null||confidence<.55?'仅供参考，等待明确预告':confidence>=.8?'提前 24 小时和 3 小时提醒':'提前 12 小时提醒一次';
 const context=`<div class="reset-guidance"><span>${advice}</span>${forecast}</div>`;
 const details=b||historical||value.model?`<details class="reset-analysis-details"><summary>查看评分与历史回测</summary><div class="reset-analysis-grid"><div><span>独立预测来源</span><strong>${safeInt(b?.independent_sources)}</strong><small>${b?.conflict?'来源存在冲突':'去重后统计'}</small></div><div><span>覆盖率 / 时间精度</span><strong>${coverage} / ${precision}</strong><small>证据分不代表发生概率</small></div><div><span>历史回测</span><strong>${E(histBack)}</strong><small>${E(String(value.model||'仅用公开资料和规则'))}</small></div></div></details>`:'';
 const historySource=showHistory&&historical.source_url==='https://codex-resets.com/zh-CN'?' · <a href="https://codex-resets.com/zh-CN" target="_blank" rel="noopener noreferrer">公开历史依据</a>':'';
 return `<section class="reset-analysis" data-signal="${E(signal)}" data-forecast-kind="${showHistory?'historical_estimate':'public_forecast'}" aria-label="重置分析"><div class="reset-analysis-heading"><div class="reset-analysis-time"><span>${showHistory?'历史额度估计':announced?'重置预告':'预计重置时间'}</span><strong>${showHistory?E(historyRange):signal==='present'&&!unavailable?range:signal==='none'&&!unavailable?'无':'未确定'}</strong></div>${confidenceBadge}</div>${summary?`<div class="reset-analysis-summary"><span>分析摘要</span><strong>${E(summary)}</strong></div>`:''}${context}${details}<small class="reset-analysis-meta">${value.observed_at?`更新时间：${E(fmtResetDate(value.observed_at))}`:'更新时间未提供'}${announcementUrl?` · <a href="${E(announcementUrl)}" target="_blank" rel="noopener noreferrer">查看公告</a>`:''}${historySource}</small></section>`;
}
function codexSubscriptionMarkup(account){
 if(String(account.plan||'').trim().toLowerCase()==='free')return '';
 const value=account.subscription;
 if(!value||!['expires','renews'].includes(value.kind)||typeof value.date!=='string'||!/^\d{4}-\d{2}-\d{2}$/.test(value.date)){
  return '<small>会员日期未提供</small>';
 }
 const date=E(value.date);
 return `<small>套餐到期时间：<time datetime="${date}">${date}</time></small>`;
}
function accountView(data=s.data){
 const accounts=A(data.accounts); const items=orderedAccounts(findText(accounts.filter(a=>a.is_current||!['not_logged_in','unconfirmed'].includes(a.login_status)),s.query,['display_name','username','name','email']));
 const analysis=data.reset_analysis||data.resetAnalysis||accounts.map(a=>a.reset_analysis).find(Boolean);
 return `${toolbar(search(),usageRefreshButton(),listCount(items,'个账户'))}${!s.query.trim()?resetReminderView({...data,reset_analysis:analysis}):''}${analysis&&!s.query.trim()?resetAnalysisView(analysis):''}<div class="account-grid">${items.map(a=>{
  const percent=num(a.remaining_percent);
  const status={ready:'',unconfirmed:'待确认',not_logged_in:'未登录',identity_mismatch:'身份待确认',unavailable:a.email?'':'暂未读取'}[a.login_status]??'未读取';
  const accountActions=a.login_status==='ready'?'':`${a.is_current||a.login_status==='unconfirmed'?'':`<button class="soft" data-account-login="${E(a.id)}" ${s.accountChecking?'disabled':''}>${a.login_status==='not_logged_in'?'登录':'重新登录'}</button>`}<button class="soft" data-account-status="${E(a.id)}" ${s.accountChecking?'disabled':''}>${s.accountChecking===a.id?'确认中…':'确认登录'}</button>`;
  return `<article class="card account" data-tone="${a.is_default?'yellow':a.is_current?'green':'blue'}"><div class="identity">${avatarMarkup(a)}<div class="grow"><h2 id="account-title-${E(a.id)}" tabindex="-1" title="${E(accountTitle(a))}">${E(accountTitle(a))}</h2><p>${E(a.email||'邮箱未提供')}</p></div>${badge(({pro:'Pro',plus:'Plus',free:'Free',team:'Team',business:'Business'})[a.plan]||a.plan||'套餐未提供','green')}</div><div class="account-tags">${a.is_current&&a.login_status==='ready'?`<span class="badge type-badge" data-tone="green">${I('user')}主账户</span>`:status?badge(status,'muted'):''}${a.is_default?`<span class="badge type-badge" data-tone="yellow">${I('star')}默认</span>`:''}</div><strong class="quota" aria-label="剩余额度百分比">${percent===null?'—':Math.round(percent)+'%'}</strong><div class="progress" role="img" aria-label="${percent===null?'额度未提供':'剩余 '+percent+'%'}"><span style="width:${percent===null?0:Math.max(0,Math.min(100,percent))}%"></span></div><div class="metrics"><div><span>重置时间</span><strong title="${E(fmtDate(a.resets_at))}">${resetTime(a.resets_at)}</strong></div><div><span>重置卡</span><strong>${num(a.reset_cards)===null?'未提供':a.reset_cards+' 张'}</strong></div></div><div class="account-footer">${codexSubscriptionMarkup(a)}${a.usage_refresh?.state==='failed'?'<small>额度更新失败</small>':a.usage_refresh?.state==='cached'?'<small>后台更新中</small>':''}<span class="account-actions">${accountActions}${defaultAccountButton(a)}</span></div></article>`;
 }).join('')}<button type="button" id="account-create" class="card account account-add" aria-label="新增 Codex 账户" title="新增 Codex 账户" aria-busy="${s.accountCreateBusy}" ${s.accountCreateBusy||s.accountChecking?'disabled':''}><span aria-hidden="true">${s.accountCreateBusy?'…':'+'}</span></button></div>`;
}
async function loginAccount(id){if(s.accountChecking)return;s.accountChecking=id;s.error='';render();try{const login=await bridge.tool('account_login',{id});await bridge.openLogin(login.login?.url);message('已打开官方登录页面；完成后点击“确认登录”');}catch(error){s.error=error.message;}finally{s.accountChecking=null;render();}}
async function createAccount(resumeId=null){
 if(s.accountCreateBusy||s.accountChecking)return;
 s.accountCreateBusy=true;s.error='';s.loginRetry=null;
 const popup=bridge.embedded?null:window.open('about:blank','_blank');
 if(popup)popup.opener=null;
 let id=resumeId;
 render();
 try{
  if(!id){
   const name=`Codex ${new Date().toISOString()} ${Math.random().toString(36).slice(2,8)}`;
   const created=await bridge.tool('account_create',{name});
   id=created.account?.id;
   if(!id)throw Error('账户创建结果无效');
  }
  const {login}=await bridge.tool('account_login',{id});
  if(login?.url)await bridge.openLogin(login.url,popup);
  else if(login?.opened){if(popup&&!popup.closed)popup.close();}
  else throw Error('官方登录页面未打开，请重新登录');
  for(let attempt=0;attempt<300;attempt++){
   await new Promise(resolve=>setTimeout(resolve,2000));
   const result=await bridge.tool('account_status',{id});
   const status=result.login?.status;
   if(status==='ready')break;
   if(status==='identity_mismatch')throw Error('登录的官方账户与所选账户不符，请重新登录');
   if(status==='failed'||status==='cancelled')throw Error('官方登录未成功，请重新登录');
   if(status==='expired'||attempt===299)throw Error('等待官方登录已超时，请重新登录');
   if(!['pending','not_logged_in','completed'].includes(status))throw Error('暂时无法确认官方登录状态，请重试');
  }
  await load({refresh:true});
  if(bridge.embedded){try{await bridge.captureProfile('accounts',id);message('已登录；Codex 正在核对官网资料');}catch(error){message('账户已登录；官网资料采集未完成');}}else message('账户已登录');
 }catch(error){
  if(popup&&!popup.closed)popup.close();
  if(s.page==='accounts'){s.error=error.message;s.loginRetry={id,message:error.message};}
 }finally{s.accountCreateBusy=false;render();}
}
async function checkAccount(id){if(s.accountChecking)return;s.accountChecking=id;s.error='';render();try{const value=await bridge.tool('account_status',{id});if(value.login?.status!=='ready')throw Error('官方登录尚未完成，请完成登录后重试');message('账户已确认，可以设为默认');await load({refresh:true});if(bridge.embedded&&value.account?.profile_capture_required){try{await bridge.captureProfile('accounts',id);}catch(error){message('账户已确认；官网资料采集未完成');}}}catch(error){s.error=error.message;}finally{s.accountChecking=null;render();}}
const NETWORKS={internal:['内网','server','cyan'],external:['外网','globe','blue']};
function networkBadge(value){const info=NETWORKS[value];return info?`<span class="badge type-badge" data-tone="${info[2]}">${I(info[1])}${info[0]}</span>`:badge('网络待标注');}
function modelProviders(models){const providers=new Map();for(const model of A(models)){const id=model.provider_id,name=model.provider_name;if(typeof id==='string'&&id&&typeof name==='string'&&name&&!providers.has(id))providers.set(id,{id,name});}return [...providers.values()];}
/** 后台作业的公开进度；部分来源失败不会清除已登记模型。 */
function modelRefreshProgress(refresh){
 if(!refresh.running)return '';
 const phase={discovering:'正在发现新模型',validating:'正在验证模型',completed:'刷新已结束',interrupted:'刷新已中断',failed:'刷新未完成'}[refresh.state]||'刷新状态';
 const errors=Object.entries(refresh.providers||{}).filter(([,value])=>value.state==='failed').map(([provider])=>(provider==='minimax'?'MiniMax':'智谱')+'目录暂时无法读取');
 const counts=Object.entries(refresh.counts||{}).map(([state,count])=>`${AVAILABILITY[state]?.[0]||'待核对'} ${Number(count)||0}`).join(' · ');
 return `<div class="model-refresh-progress" role="status" aria-live="polite"><strong>${E(phase)}</strong><span>新增 ${Number(refresh.added)||0} 个 · 已验证 ${Number(refresh.completed)||0} / ${Number(refresh.total)||0}</span>${counts?`<span>${E(counts)}</span>`:''}${errors.length?`<span class="error">${E(errors.join('；'))}；已保留现有目录</span>`:''}${refresh.error?`<span class="error">${E(refresh.error)}</span>`:''}</div>`;
}
const finishedModelRefreshes=new Set();
let activeModelRefresh=null,modelRefreshNotice='',modelRefreshNoticeTimer=null;
/** 只提示本页面观察到的作业结束；历史完成结果不会在重新打开时弹出。 */
function observeModelRefresh(refresh){
 const id=refresh?.started_at;if(!id||finishedModelRefreshes.has(id))return;
 if(refresh.running){activeModelRefresh=id;return;}
 if(activeModelRefresh!==id||!['completed','interrupted','failed'].includes(refresh.state))return;
 activeModelRefresh=null;finishedModelRefreshes.add(id);
 const partial=Object.values(refresh.providers||{}).some(provider=>provider.state==='failed');
 modelRefreshNotice=refresh.state==='completed'?(partial?'模型验证已结束，部分官方目录暂时无法读取':'模型刷新已完成'):(refresh.state==='interrupted'?'模型刷新已中断，已保留完成的结果':'模型刷新未完成，已保留已有结果');
 clearTimeout(modelRefreshNoticeTimer);message(modelRefreshNotice);
 modelRefreshNoticeTimer=setTimeout(()=>{const previous=modelRefreshNotice;modelRefreshNotice='';const toast=document.getElementById('toast');if(toast?.textContent===previous)toast.textContent='';},10000);
}
async function refreshModels(){
 if(s.modelRefreshStarting||s.data.model_refresh?.running)return;
 s.modelRefreshStarting=true;s.error='';render();
 try{const result=await bridge.tool('model_refresh',{});observeModelRefresh(result.refresh);viewCache.clear();if(s.page==='models')await load();}
 catch(error){s.error=error.message;}
 finally{s.modelRefreshStarting=false;render();}
}
function compactModelSearch(value){return String(value??'').toLocaleLowerCase().replace(/[^\p{L}\p{N}]+/gu,'');}
function modelMatches(model,query){if(!query)return true;const needle=compactModelSearch(query),values=['name','model','base_url','provider_id','provider_name'].map(key=>compactModelSearch(model[key]));if(values.includes('minimax'))values.push('minmax');return values.some(value=>value.includes(needle));}
function modelsView(){const providers=s.data.facets?.providers||modelProviders(s.data.models);let items=newestRecords(A(s.data.models).filter(x=>modelMatches(x,s.query)));if(s.kind)items=items.filter(x=>x.model_type===s.kind);if(s.modelProvider)items=items.filter(x=>x.provider_id===s.modelProvider);if(s.modelStatus)items=items.filter(x=>x.availability_status===s.modelStatus);const paging=s.data.pagination,refresh=s.data.model_refresh||{},busy=refresh.running||s.modelRefreshStarting;if(paging)items=A(s.data.models);return `<div class="toolbar models-toolbar">${search()}${select('kind','模型能力',options(Object.entries(TYPES).map(([id,name])=>({id,name})),s.kind,'全部能力'))}${providers.length?select('model-provider','供应商',options(providers,s.modelProvider,'全部供应商')):''}${select('model-status','可用状态',options(Object.entries(AVAILABILITY).map(([id,value])=>({id,name:value[0]})),s.modelStatus,'全部状态'))}<button id="refresh-models" class="soft" title="发现新模型并实际调用验证" aria-busy="${!!busy}" ${busy?'disabled':''}>${busy?'刷新中…':'刷新模型'}</button><span class="muted model-count">${paging?.total??items.length}个模型</span></div>${modelRefreshProgress(refresh)}<div class="table-scroll"><table><thead><tr><th>模型与接口</th><th>供应商</th><th>能力</th><th>可用状态</th><th><span class="sr-only">详情</span></th></tr></thead><tbody>${items.map(x=>`<tr><td><div class="identity"><span class="module-symbol" data-tone="${category(x.model_type)[1]}">${I(category(x.model_type)[0])}</span><div><strong title="${E(x.name)}">${E(x.name||'未命名模型')}</strong>${x.network_scope==='external'?'':networkBadge(x.network_scope)}${x.configuration_status==='missing_credential'?badge('待配置 API Key','orange'):''}<p>${E(x.base_url||'地址不可公开展示')}</p></div></div></td><td>${x.provider_name?badge(x.provider_name,'blue'):badge('未登记','muted')}</td><td>${typeBadge(TYPES[x.model_type]||x.model_type,x.model_type)}</td><td>${badge(...modelAvailability(x))}</td><td><button class="soft" data-model="${E(x.id)}">查看详情</button></td></tr>`).join('')}</tbody></table>${items.length?'':empty('暂无匹配的已登记模型')}</div><div id="model-load-more" class="model-load-more" role="status" aria-live="polite">${s.modelMoreError?`${E(s.modelMoreError)} <button class="soft" id="model-load-retry">重试加载</button>`:s.modelMoreLoading?'正在加载更多…':''}</div>`;}
function folderPath(folders,id){const byId=new Map(A(folders).map(f=>[f.id,f])),path=[],seen=new Set();while(id&&byId.has(id)&&!seen.has(id)){seen.add(id);const f=byId.get(id);path.unshift(f.name);id=f.parent_id;}return path.join(' / ');}
/** 平台由已登记账户派生，空平台不会产生筛选项。 */
function providerStyle(id){const hues={zhipu:270,bigmodel:270,deepseek:220,minimax:335,kimi:275,doubao:28,qwen:185,gemini:245,claude:15};let hash=0;for(const c of String(id||'unknown'))hash=(hash*31+c.codePointAt(0))>>>0;const hue=hues[id]??hash%360;return `--type-color:hsl(${hue} 52% 36%);--type-tint:hsl(${hue} 65% 95%)`;}
function accountProviders(accounts){const providers=new Map();for(const a of A(accounts)){if(!providers.has(a.provider_id))providers.set(a.provider_id,{id:a.provider_id,name:a.provider_name,count:0});providers.get(a.provider_id).count++;}return [...providers.values()];}
function accountUsage(usage){
 if(!usage)return {title:'用量',value:'未提供',percent:null,summary:'尚未记录用量'};
 const used=num(usage.used),limit=num(usage.limit),remaining=num(usage.remaining),unit=usage.unit||'';
 const rest=remaining??(limit!==null&&used!==null?Math.max(0,limit-used):null);
 const percent=limit!==null&&limit>0&&rest!==null?Math.max(0,Math.min(100,rest/limit*100)):null;
 const format=n=>['CNY','USD'].includes(unit)?n.toLocaleString('zh-CN',{style:'currency',currency:unit,minimumFractionDigits:2,maximumFractionDigits:4}):n.toLocaleString('zh-CN',{maximumFractionDigits:4})+(unit==='%'?'%':' '+unit);
 return {title:percent!==null?'额度剩余':rest!==null?(['CNY','USD','人民币','元','美元'].includes(unit)?'账户余额':'剩余用量'):used!==null?'已用量':'总额度',
 value:percent!==null?Math.round(percent)+'%':format(rest??used??limit),percent,
 summary:[used!==null?'已用 '+format(used):'',limit!==null?'总额 '+format(limit):'',rest!==null?'剩余 '+format(rest):''].filter(Boolean).join(' · ')};
}
function accountSource(value){return ({catalog_registration:'配置登记',registered:'配置登记',manual_audit:'人工核验',manual:'人工登记',provider_console:'平台控制台',provider_api:'平台接口'})[value]||value||'未提供';}
function accountTime(value,note){return value?fmtDate(value):note||'未提供';}
function usageProgress(usage){if(usage.percent===null)return '';const remaining=Math.max(0,Math.min(100,usage.percent));return `<div class="progress" role="progressbar" aria-label="剩余额度" aria-valuemin="0" aria-valuemax="100" aria-valuenow="${remaining}"><span style="width:${remaining}%"></span></div>`;}
function usageWindow(window,notes){const usage=accountUsage(window.usage);return `<section class="other-usage usage-window"><strong>${E(window.label)}</strong><span class="muted">${usage.title}</span><b>${E(usage.value)}</b>${usageProgress(usage)}<p class="usage-summary">${E(usage.summary||notes.usage||'尚未记录用量')}</p><small>重置时间：${E(accountTime(window.resets_at,notes.resets_at))}</small></section>`;}
function otherAccountCard(a){
 const notes=a.provider_id==='minimax'?{...a.field_notes,usage:''}:a.field_notes||{};
 const usage=accountUsage(a.usage),hasUsageState=typeof a.is_used==='boolean',status=a.is_used===true?'使用中':a.is_used===false?'未使用':'状态未核验',apiAuth=a.api_auth?.status==='rejected'?badge('API 验证失败','red'):'';
 const tone='provider';
 const profileTitle=accountTitle(a),title=profileTitle==='用户名未提供'?(typeof a.label==='string'&&!a.label.includes('@')?a.label:'用户名未提供'):profileTitle;
 // 用量快照仅在成功采集时推进 updated_at；资料更新或失败尝试不改变额度时间。
 const updatedAt=a.updated_at||a.usage?.observed_at||a.observed_at;
 return `<article class="card account other-account" data-tone="${tone}" style="${providerStyle(a.provider_id)}" aria-label="${E(a.provider_name+' · '+title)}">
 <div class="identity">${avatarMarkup(a)}<div class="grow"><h2>${E(title)}</h2><p>${E(a.account_identifier ? '账号 ID：'+a.account_identifier : a.provider_name)}</p></div><span class="badge provider-badge">${E(a.provider_name)}</span></div>
 <div class="account-tags">${apiAuth}${hasUsageState?badge(status,a.is_used===true?'green':'muted'):a.api_auth?'':badge(status,'muted')}</div>
 ${A(a.usage_windows).length?`<div class="usage-windows">${A(a.usage_windows).map(window=>usageWindow(window,notes)).join('')}</div>${notes.usage?`<p class="usage-summary">${E(notes.usage)}</p>`:''}`:`<div class="other-usage"><span class="muted">${usage.title}</span><strong class="quota ${usage.value==='未提供'?'unknown-quota':''}">${E(usage.value)}</strong>${usageProgress(usage)}<p class="usage-summary">${E(usage.summary||notes.usage||'')}</p></div>`}
 ${a.usage_refresh?.state==='failed'?`<p class="error" role="alert">${E(a.usage_refresh.message||'用量更新失败')}</p>`:''}<dl class="other-account-times">${A(a.usage_windows).length?'':field('重置时间',accountTime(a.resets_at,a.field_notes?.resets_at))}${a.expires_at?field('到期时间',fmtDate(a.expires_at)):''}${a.last_used_at?field('最近使用',fmtDate(a.last_used_at)):''}${field('更新于',fmtDate(updatedAt))}</dl>
 <footer class="other-account-footer">${profileUpdateButton(a,'other_accounts')}</footer></article>`;
}
function otherAccountsView(data=s.data,query=s.query,selected=s.accountProvider){
 const accounts=A(data.accounts),providers=data.facets?.providers||accountProviders(accounts),provider=providers.some(p=>p.id===selected)?selected:'';
 const items=findText(accounts,query,['label','display_name','provider_name','account_identifier']).filter(a=>!provider||a.provider_id===provider);
 return `<div class="toolbar other-account-toolbar">${search()}${usageRefreshButton()}${listCount(items,'个账户')}</div>${providers.length?`<div class="provider-filters" role="group" aria-label="账户平台"><button id="provider-all" data-provider="" aria-pressed="${!provider}">全部平台 <span>${providers.reduce((n,p)=>n+p.count,0)||accounts.length}</span></button>${providers.map(p=>`<button id="provider-${E(p.id)}" data-provider="${E(p.id)}" style="${providerStyle(p.id)}" aria-pressed="${provider===p.id}">${E(p.name)} <span>${p.count}</span></button>`).join('')}</div>`:''}<div class="account-grid other-account-grid">${items.map(otherAccountCard).join('')||empty(accounts.length?'没有匹配的账户':'暂无其他账户，配置账户后会显示对应平台')}</div>`;
}

function configType(x){return x.service_type||x.display_type||x.kind||'unknown';}
function configTypeLabel(x){return x.service_type_label||x.display_type_label||KINDS[x.kind]||'通用配置';}
function configDescription(x){return x.description||'已保存的配置记录，具体用途暂未补充。';}
function filteredConfigurations(data,folder,kind,query){const descendants=foldersIn(A(data.folders),folder),q=String(query||'').toLocaleLowerCase();return newestRecords(A(data.entries).filter(x=>(!folder||descendants.has(x.folder_id))&&(!kind||configType(x)===kind)&&(!q||[entryTitle(x),x.label,x.name,x.id,x.description,configTypeLabel(x),folderPath(data.folders,x.folder_id),...A(x.tags)].join(' ').toLocaleLowerCase().includes(q))));}
const field=(label,value)=>`<div class="field"><dt>${E(label)}</dt><dd>${E(value??'未提供')}</dd></div>`;
function detailView(){const d=s.detail;let content='';if(d.kind==='model'){const x=d.value.model;content=`<div class="detail-grid"><section class="card"><h2>接口信息</h2><dl>${x.model?field('模型',x.model):''}${field('接口地址',x.base_url)}${x.provider_name?field('供应商',x.provider_name):''}${x.configuration_status==='missing_credential'?field('API Key','待配置 API Key'):''}${x.network_scope==='external'?'':`<dt>网络范围</dt><dd>${networkBadge(x.network_scope)}</dd>`}${field('能力',TYPES[x.model_type]||x.model_type)}</dl></section><section class="card"><h2>已记录验证结果</h2><dl>${field('状态',modelAvailability(x)[0])+field('结果代码',x.last_error_code||'—')}${field('验证时间',fmtDate(x.last_checked_at))}</dl></section></div>${apiFields(d)}`;}
return `<div class="detail-head"><button id="back">${I('arrow-left')}返回${PAGES[s.page]}</button></div><div class="heading"><h1>${E(d.title)}</h1></div>${content}`;}
function apiFields(d){const c=d.value?.api_contract;if(!c)return d.kind==='model'?'<section class="card api-contract"><h2>入参与出参</h2><p class="muted">尚未登记接口字段</p></section>':'';const table=(title,rows)=>`<section class="card api-contract"><h2>${title}</h2><div class="table-scroll"><table><thead><tr><th>字段</th><th>类型</th><th>条件</th><th>说明</th></tr></thead><tbody>${A(rows).map(r=>`<tr><td><code>${E(r[0])}</code></td><td>${E(r[1])}</td><td>${E(r[2]||'—')}</td><td>${E(r[3])}</td></tr>`).join('')}</tbody></table></div></section>`;return `<section class="api-reference"><div class="row"><h2>${E(c.name)}</h2>${badge('协议参考','orange')}</div><p class="muted">${E(c.note)}</p><button class="soft" id="protocol-source">${I('external-link')}官方字段说明</button></section>${table('入参',c.inputs)}${table('出参',c.outputs)}`;}
function automaticField(f,value){
 if(f.path.length!==1)return false;
 const k=f.path[0];
 if(['endpoint','base_url','host','ip'].includes(k)){
  if(typeof value!=='string'||value.length>2048)return false;
  if(k==='host'||k==='ip')return !/[\s@/?#]/.test(value);
  try{const u=new URL(value);return ['http:','https:'].includes(u.protocol)&&!u.username&&!u.password&&!u.search&&!u.hash;}catch{return false;}
 }
 return ['type','purpose','source','authentication_tested','port','database_type','region'].includes(k)&&(['boolean','number'].includes(typeof value)||typeof value==='string'&&value.length<=512);
}
// 字段颜色只表达含义，不把未知字段或密码错误标成故障状态。
function configurationFieldTone(field){
 const names=A(field.path).map(x=>String(x).toLowerCase());
 if(names.some(x=>/password|passwd|secret|token|private_key|passphrase|api_key|access_key|credential/.test(x)||x==='key'))return 'rose';
 if(names.some(x=>['target','endpoint','base_url','host','ip','port','url','uri','remote_path','connection_uri','brokers','endpoints'].includes(x)))return 'blue';
 if(names.some(x=>['account','username','user','owner','email'].includes(x)))return 'violet';
 if(names.some(x=>['service','kind','type','database','database_type','database_index','namespace','group','bucket','region','environment'].includes(x)))return 'teal';
 return 'slate';
}
function navigation(){return `<header class="top"><div class="brand">${I('panels-top-left')}<span>工作台</span></div><nav aria-label="功能模块">${WORKBENCH_MODULES.map(({id:p})=>`<button data-page="${p}" aria-current="${p===s.page?'page':'false'}">${I(NAV[p])}${PAGES[p]}</button>`).join('')}</nav></header>`;}
function projectView(){let items=newestRecords(findText(s.data.projects,s.query,['name']));if(s.section)items=items.filter(x=>s.section==='__none__'?!x.section_id:x.section_id===s.section);return `<div class="toolbar">${search()}${select('project-section','分区',options(s.data.sections,s.section,'全部分区')+`<option value="__none__" ${s.section==='__none__'?'selected':''}>无分区</option>`)}${listCount(items,'个项目')}</div><div class="skill-grid">${items.map(x=>`<article class="card skill project-card" style="--project-color:${color(x.color)}"><div class="row">${entityIcon(x)}${A(s.data.sections).find(sec=>sec.id===x.section_id)?entityTag(A(s.data.sections).find(sec=>sec.id===x.section_id),false):badge('无分区')}</div><h2 style="color:${color(x.color)}">${E(x.name)}</h2><p>${x.session_count??0} 个关联会话</p><button class="soft" data-project="${E(x.id)}">查看关联会话</button></article>`).join('')||empty('当前范围没有项目')}</div>`;}
function knowledgeView(){const scopes=A(s.data.scopes),scope=scopes.some(x=>x.id===s.scope)?s.scope:(scopes[0]?.id||'');const items=findText(A(s.data.knowledge).filter(x=>!scope||x.scope_key===scope),s.query,['title','summary','tags']);return `<div class="toolbar">${select('knowledge-scope','知识范围',scopes.map(x=>`<option value="${E(x.id)}" ${x.id===scope?'selected':''}>${E(x.name)}</option>`).join(''))}${search()}${listCount(items,'条知识')}</div><div class="knowledge-list">${items.map(x=>`<article class="card knowledge-card" data-tone="${CARD_THEMES[knowledgeTheme(x)][1]}"><div class="row">${cardSymbol(knowledgeTheme(x))}<div class="grow"><h2 title="${E(x.title)}">${E(chineseTitle(x.title,'知识'))}</h2><p class="muted">${E(x.summary)}</p><span>${A(x.tags).map(tagBadge).join(' ')}</span></div>${badge('已审核','green')}<button class="soft" data-knowledge="${E(x.knowledge_key)}" data-knowledge-scope="${E(x.scope_key)}">阅读详情</button></div></article>`).join('')||empty('当前知识范围暂无匹配内容')}</div>${s.data.limit_reached?'<p class="muted">已达到单次结果上限，可通过查询缩小范围。</p>':''}`;}
function connectionsView(){let items=newestRecords(findText(s.data.connections,s.query,['name','kind']));if(s.kind)items=items.filter(x=>x.kind===s.kind);return `<div class="toolbar">${search()}${select('kind','连接类型',options([{id:'mcp',name:'MCP'},{id:'plugin',name:'已安装插件'}],s.kind,'全部连接类型'))}${listCount(items,'个连接')}</div>${A(s.data.source_errors).map(e=>`<p class="error">${E(e)}</p>`).join('')}<div class="knowledge-list">${items.map(x=>`<article class="card"><div class="row">${I(x.kind==='mcp'?'globe':'sliders-horizontal','purple')}<div class="grow"><h2 title="${E(x.name)}">${E(chineseTitle(x.name,'服务'))}</h2><p class="muted">${x.kind==='mcp'?'本机 MCP 配置':'已安装插件'}${x.transport?' · '+E(x.transport):''}${x.version?' · '+E(x.version):''}</p></div>${badge(x.enabled?'配置已启用':'配置已停用',x.enabled?'green':'muted')}${badge('可用性未核验')}</div></article>`).join('')||empty('没有已登记的工具连接')}</div>`;}
let listSearchTimer;
function queueListSearch(event){
 s.query=event.target.value;clearTimeout(listSearchTimer);
 if(event.isComposing)return;
 listSearchTimer=setTimeout(()=>s.page==='models'?load():render(),200);
}
function pendingSnapshot(){const snapshot=s.data.status?.snapshot;return !snapshot?.updated_at&&['pending','error'].includes(snapshot?.state);}
function clearSnapshotPoll(){clearTimeout(snapshotPollTimer);snapshotPollTimer=null;snapshotPollAttempts=0;}
function watchProfileCapture(view,id){
 const previous=A(s.data.accounts).find(account=>account.id===id)?.profile_observed_at;
 s.profileCapture={view,id,previous,expiresAt:Date.now()+10*60*1000};
 // 宿主接受请求不代表官网采集完成；只轮询本地快照，不重复请求资料或额度。
 scheduleSnapshotPoll(s.page);
}
function scheduleSnapshotPoll(page){
 const capture=s.profileCapture;
 if(capture&&Date.now()>=capture.expiresAt){s.profileCapture=null;render();message('官网资料核对尚未完成；完成后可重新打开此页查看');}
 if(s.profileCapture&&capture.view===page){
  const account=A(s.data.accounts).find(account=>account.id===capture.id);
  if(account?.profile_observed_at&&account.profile_observed_at!==capture.previous){s.profileCapture=null;render();message('官网资料已更新');}
 }
 const waiting=s.profileCapture?.view===page||(page==='models'&&s.data.model_refresh?.running),snapshot=s.data.status?.snapshot;
 if(document.hidden||s.detail||s.page!==page)return;
 if(!waiting&&(!snapshot||(!snapshot.refreshing&&snapshot.state!=='pending')||snapshotPollAttempts>=120)){
  if(!snapshot||!['accounts','other_accounts','models'].includes(page))return;
  // Read the workbench's cached results. Only explicit actions may request a source refresh.
  clearTimeout(snapshotPollTimer);
  snapshotPollTimer=setTimeout(()=>{
   if(document.hidden||s.page!==page||s.detail)return;
   if(s.syncing||s.predictionRefreshing||s.accountSaving||s.accountChecking||s.modelMoreLoading||
      s.data.pagination?.page>1||document.activeElement?.matches?.('input,textarea,select,[contenteditable]')||
      document.querySelector?.('dialog[open],[role="dialog"],details[open]')){
    scheduleSnapshotPoll(page);return;
   }
   snapshotPollAttempts=0;
   load({poll:true,refresh:false});
  },60000);
  return;
 }
 clearTimeout(snapshotPollTimer);snapshotPollTimer=setTimeout(()=>{if(!document.hidden&&s.page===page&&!s.detail){snapshotPollAttempts++;load({poll:true});}},waiting?5000:2000);
}
function render(){
 const focused=document.activeElement?.id,selection=document.activeElement?.selectionStart;
 const scrolls=[...document.querySelectorAll('.directories')].map(x=>[x.scrollTop,x.scrollLeft]);
 const pageDetail=Boolean(s.detail);
  root.innerHTML=`${navigation()}<main data-module="${s.page}" aria-label="${E(PAGES[s.page])}" class="" aria-busy="${s.loading}">${pageDetail?detailView():''}${s.error?`<div class="error" role="alert">${E(s.error.replaceAll('请点击刷新读取','请重试'))} <button id="retry">重试</button></div>`:''}${!pageDetail?(s.loading&&!Object.keys(s.data).length?'<div class="loading" role="status">正在读取…</div>':pendingSnapshot()?`<div class="${s.data.status?.snapshot?.state==='error'?'error':'loading'}" role="status">${s.data.status?.snapshot?.state==='error'?'暂时无法读取可用数据，请重试。':'正在准备可用数据…'}</div>`:({accounts:accountView,other_accounts:otherAccountsView,models:modelsView}[s.page]||(()=>empty('暂无此页面数据')))()):''}</main><div id="toast" role="status" aria-live="polite">${E(modelRefreshNotice)}</div>`;
 bind();updateResetCountdown();document.querySelectorAll('.directories').forEach((x,i)=>{if(scrolls[i]){x.scrollTop=scrolls[i][0];x.scrollLeft=scrolls[i][1];}});
 if(focused&&focused!=='query')document.getElementById(focused)?.focus({preventScroll:true});
 if(focused==='query'){const q=document.getElementById('query');q?.focus();try{q?.setSelectionRange(selection,selection);}catch{}}
}

/** 默认按钮保留明确文案，不能选择未核验账户或重复提交。 */
function defaultAccountButton(account){
 if(account.is_default)return '';
 const busy=s.accountSaving===account.id,disabled=account.is_default||account.login_status!=='ready'||s.accountSaving!==null;
 return `<button id="account-default-${E(account.id)}" class="soft" data-account-default="${E(account.id)}" aria-label="${E(accountTitle(account))}：${account.is_default?'默认账户':'设为默认账户'}" ${disabled?'disabled':''} ${busy?'aria-busy="true"':''} title="${account.login_status==='ready'?'已接入账户路由的会话，从下一次请求使用此账户':'账户未登录或身份尚未确认'}">${I('star')}${busy?'设置中…':account.is_default?'默认账户':'设为默认'}</button>`;
}
function defaultAccountMessage(result){
 return result?.applies_to==='all_sessions_current_default'&&result?.routing_ready===true
  ?'默认账户已切换，下一次通过工作台网关的模型请求将使用此账户。'
  :'默认账户已保存；账户路由未就绪，尚未在 Codex 中生效';
}
/** 仅在服务端确认保存后更新标记；错误保持原选择，过期读取不得覆盖结果。 */
async function setDefaultAccount(id){
 const account=A(s.data.accounts).find(a=>a.id===id);
 if(s.page!=='accounts'||s.accountSaving!==null||!account||account.is_default||account.login_status!=='ready')return;
 const expected=A(s.data.accounts).find(a=>a.is_default)?.id??null;
 s.accountSaving=id;s.error='';s.seq++;abort?.abort();s.syncing=false;s.loading=false;render();
 let saved=false,notice='';
 try{
  const result=await bridge.tool('account_default',{id,expected_default_id:expected});
  if(result.default_account_id!==id)throw Error('默认账户保存结果无法确认，请刷新后查看');
  viewCache.delete(canonicalKey({view:'accounts'}));
  if(s.page==='accounts')s.data={...s.data,accounts:A(s.data.accounts).map(a=>({...a,is_default:a.id===result.default_account_id}))};
  saved=true;notice=defaultAccountMessage(result);
 }catch(error){
  if(s.page==='accounts')s.error=error.message;
 }finally{
  s.accountSaving=null;
  if(s.page==='accounts'){
   if(!A(s.data.accounts).length){load({refresh:true});return;}
   render();document.getElementById((saved?'account-title-':'account-default-')+id)?.focus({preventScroll:true});
   if(saved)message(notice);
  }
 }
}
function predictionTask(response){
 const tasks=response?.provider_tasks;
 return Array.isArray(tasks)?tasks.find(task=>task.id==='manual_reset'):tasks?.manual_reset;
}
function predictionBusy(response){
 const task=predictionTask(response);
 return !!task&&(task.queued||task.running||['queued','running'].includes(task.state));
}
async function refreshPrediction(){
 if(s.predictionRefreshing||s.syncing||s.page!=='accounts')return;
 s.predictionRefreshing=true;s.error='';render();
 const args={view:'accounts',provider:'manual_reset'};
 try{
  let response=await bridge.tool('workbench_sync',{...args,refresh:true});
  for(let attempt=0;attempt<90&&predictionBusy(response);attempt++){
   await new Promise(resolve=>setTimeout(resolve,2000));
   if(s.page!=='accounts'||document.hidden)return;
   response=await bridge.tool('workbench_sync',{...args,revision:response.revision,refresh:false});
  }
  if(s.page!=='accounts'||document.hidden)return;
  await load({poll:true});
  if(predictionBusy(response))message('工作台仍在更新预测，稍后可查看结果');
  else if(predictionTask(response)?.state==='error')message('预测更新未完成，已保留上次结果');
 }catch(error){if(s.page==='accounts')s.error=error.message;}
 finally{s.predictionRefreshing=false;if(s.page==='accounts')render();}
}
async function load({cursor,session,refresh=false,poll=false,append=false}={}){
 if(append&&(s.page!=='models'||s.detail||s.syncing||!s.data.pagination||s.data.pagination.page>=s.data.pagination.pages))return;
 if(s.page==='accounts'&&s.accountSaving!==null)return;
 if(s.usageRefreshing&&refresh)return;
 clearTimeout(snapshotPollTimer);snapshotPollTimer=null;if(!poll)snapshotPollAttempts=0;
 const seq=++s.seq;abort?.abort();abort=new AbortController();clearSecrets();s.error='';s.syncing=true;
 s.modelMoreLoading=append;s.modelMoreError='';
 const page=s.page,usageRefresh=['accounts','other_accounts'].includes(page)&&refresh,shouldRefresh=refresh,args={view:page};
 if(['other_accounts','models'].includes(page))args.provider=page==='models'?s.modelProvider:s.accountProvider;
 if(['other_accounts','models'].includes(page))Object.assign(args,{query:s.query,kind:s.kind,folder:s.folder});
 if(page==='models')Object.assign(args,{page:append?s.data.pagination.page+1:1,page_size:20,availability:s.modelStatus});
 // 资料改名后可能不再匹配当前搜索；采集完成判定读取完整本地账户快照，展示仍沿用前端筛选。
 if(s.profileCapture?.view===page)for(const field of ['query','provider','kind','folder'])delete args[field];

 const key=canonicalKey(args);let cached=append?null:viewCache.get(key),changed=false;
 const previous=s.data;
 // 回到页面立即使用公开缓存；缓存只保留在内存，不包含展开过的秘密详情。
 s.loading=!cached&&!append;s.usageRefreshing=usageRefresh;
 if(cached){s.data=cached.data;changed=previous!==s.data;}
 if(!cached||changed||usageRefresh)render();
 try{
  let response=await bridge.tool('workbench_sync',{...args,...(cached?{revision:cached.revision}:{}),refresh:shouldRefresh},abort.signal);
  if(seq!==s.seq||page!==s.page)return;
  if(append&&cacheContext!==null&&cacheContext!==response.context)throw Object.assign(Error('账户环境已变化，请重新读取模型'),{clearCache:true});
  if(cacheContext!==null&&cacheContext!==response.context){viewCache.clear();cached=null;s.data={};s.detail=null;clearSecrets();}
  cacheContext=response.context;
  if(!cached&&!response.reset){response=await bridge.tool('workbench_sync',{...args,refresh:false},abort.signal);if(seq!==s.seq||page!==s.page)return;}
  // 手动刷新只轮询本地快照；采集及原子 JSON 写入结束前不替换可见数据。
  if(usageRefresh){
   let attempt=0;
   while(applySync(cached,response).data.status?.snapshot?.refreshing){
    if(++attempt>120)throw Error('用量刷新尚未完成，已保留原数据，请稍后重试');
    await new Promise(resolve=>setTimeout(resolve,1000));
    if(seq!==s.seq||page!==s.page)return;
    response=await bridge.tool('workbench_sync',{...args,refresh:false},abort.signal);
    if(seq!==s.seq||page!==s.page)return;
    if(response.context!==cacheContext)throw Error('账户环境已变化，请重新打开页面');
   }
   const snapshot=applySync(cached,response).data.status?.snapshot;
   if(snapshot&&['stale','error'].includes(snapshot.state))throw Error(snapshot.error||'用量刷新失败，已保留原数据');
  }
  const next=applySync(cached,response);
  rememberView(key,next);
  let data=next.data;
  if(append)data={...data,models:[...new Map([...A(previous.models),...A(data.models)].map(model=>[model.id,model])).values()]};
  const shouldRender=!response.unchanged||changed||!cached||usageRefresh;
  s.data=data;s.modelMoreLoading=false;
  if(page==='other_accounts'&&!(data.facets?.providers||accountProviders(data.accounts)).some(p=>p.id===s.accountProvider))s.accountProvider='';
  s.loading=false;s.syncing=false;s.usageRefreshing=false;
  if(shouldRender)render();else if(page==='models')observeModelEnd();if(page==='models')observeModelRefresh(data.model_refresh);scheduleSnapshotPoll(page);
 }catch(e){
  if(seq!==s.seq||e.name==='AbortError')return;
  s.modelMoreLoading=false;if(append&&!e.clearCache)s.modelMoreError=e.message;else s.error=e.message;s.loading=false;s.syncing=false;s.usageRefreshing=false;
  // 临时网络失败保留已读取内容并明确报错；失效许可才清空账户缓存。
  if(e.clearCache){viewCache.clear();s.data={};cacheContext=null;}else{s.data=cached?.data||previous;}
  clearSecrets();render();if(s.profileCapture?.view===page)scheduleSnapshotPoll(page);
 }finally{if(seq===s.seq){s.loading=false;s.syncing=false;s.usageRefreshing=false;s.modelMoreLoading=false;}}
}
function pageChange(p){clearTimeout(listSearchTimer);clearSnapshotPoll();if(!Object.hasOwn(PAGES,p)||p===s.page)return;s.seq++;if(!bridge.embedded)history.replaceState(null,'','/'+p);s.page=p;s.modelProvider='';s.modelStatus='';s.detail=null;s.data={};s.query='';s.folder='';s.kind='';s.scope='global';s.accountProvider='';clearSecrets();load();}
async function detail(kind,id){if(kind!=='model')return;clearSecrets();const epoch=s.detailSeq;s.error='';try{const value=await bridge.tool('model_detail',{id});if(epoch!==s.detailSeq)return;s.detail={kind:'model',value,title:value.model.name||'未命名模型',trigger:id};render();document.getElementById('back')?.focus();}catch(e){if(epoch===s.detailSeq){s.error=e.message;render();}}}
let modelLoadObserver;
function observeModelEnd(){
 modelLoadObserver?.disconnect();modelLoadObserver=null;
 const end=document.getElementById('model-load-more'),paging=s.data.pagination;
 if(s.page!=='models'||s.detail||s.syncing||s.modelMoreError||!end||!paging||paging.page>=paging.pages||typeof IntersectionObserver==='undefined')return;
 modelLoadObserver=new IntersectionObserver(entries=>{if(entries.some(entry=>entry.isIntersecting))load({append:true});},{rootMargin:'0px 0px 160px 0px'});
 modelLoadObserver.observe(end);
}
function bind(){
 observeModelEnd();
 document.getElementById('model-load-retry')?.addEventListener('click',()=>load({append:true}));
 document.getElementById('refresh-models')?.addEventListener('click',refreshModels);
 document.getElementById('refresh-usage')?.addEventListener('click',()=>load({refresh:true}));
 document.getElementById('refresh-prediction')?.addEventListener('click',refreshPrediction);
 document.getElementById('account-create')?.addEventListener('click',()=>createAccount());
 document.querySelectorAll('[data-account-login]').forEach(button=>button.onclick=()=>loginAccount(button.dataset.accountLogin));
 document.querySelectorAll('[data-account-status]').forEach(button=>button.onclick=()=>checkAccount(button.dataset.accountStatus));
 document.querySelectorAll('[data-account-default]').forEach(button=>button.onclick=()=>setDefaultAccount(button.dataset.accountDefault));
 document.getElementById('model-status')?.addEventListener('change',e=>{s.modelStatus=e.target.value;load();});
 document.getElementById('model-provider')?.addEventListener('change',e=>{s.modelProvider=e.target.value;load();});
 document.getElementById('protocol-source')?.addEventListener('click',()=>{const url=s.detail?.value?.api_contract?.source_url;if(typeof url==='string'&&url.startsWith('https://developers.openai.com/api/reference/'))bridge.openDocumentation(url).catch(e=>message(e.message));});
document.querySelectorAll('[data-page]').forEach(b=>b.onclick=()=>{if(b.dataset.page===s.page)render();else pageChange(b.dataset.page);});
document.querySelectorAll('[data-profile-id]').forEach(b=>b.onclick=()=>updateProfile(b.dataset.profileView,b.dataset.profileId));
document.getElementById('retry')?.addEventListener('click',()=>{
 if(s.page==='accounts'&&s.loginRetry&&s.error===s.loginRetry.message){createAccount(s.loginRetry.id);return;}
 s.detail=null;load({refresh:true});
});
const query=document.getElementById('query');
query?.addEventListener('compositionstart',()=>{clearTimeout(listSearchTimer);});
query?.addEventListener('input',queueListSearch);
query?.addEventListener('compositionend',queueListSearch);
document.querySelectorAll('[data-provider]').forEach(b=>b.onclick=()=>{s.accountProvider=b.dataset.provider;render();});
document.querySelectorAll('[data-folder-toggle]').forEach(b=>b.onclick=()=>{const id=b.dataset.folderToggle;s.collapsedFolders.has(id)?s.collapsedFolders.delete(id):s.collapsedFolders.add(id);render();});
document.getElementById('kind')?.addEventListener('change',e=>{s.kind=e.target.value;s.page==='models'?load():render();});
document.getElementById('knowledge-scope')?.addEventListener('change',e=>{s.scope=e.target.value;render();});
document.querySelectorAll('[data-folder]').forEach(b=>b.onclick=()=>{s.folder=b.dataset.folder;render();});
document.getElementById('clear-folder')?.addEventListener('click',()=>{s.folder='';render();});
for(const kind of ['model'])document.querySelectorAll('[data-'+kind+']').forEach(b=>b.onclick=()=>detail(kind,b.dataset[kind]));
document.getElementById('back')?.addEventListener('click',()=>{const trigger=s.detail?.trigger;clearSecrets();s.detail=null;s.error='';render();[...document.querySelectorAll('[data-model]')].find(b=>b.dataset.model===trigger)?.focus({preventScroll:true});});}
window.__workbenchReadonlyTest={predictionBusy,observeModelRefresh,modelAvailability,modelRefreshProgress,providerStyle,accountProviders,accountUsage,otherAccountCard,otherAccountsView,modelProviders,compactModelSearch,modelMatches,modelsView,CARD_THEMES,SKILL_THEMES,skillTheme,knowledgeTheme,cardSymbol,chineseTitle,accountTitle,avatarMarkup,profileUpdateButton,accountView,resetAnalysisView,resetCountdown,setQuery:value=>{s.query=String(value??'');},entryTitle,folderPath,filteredConfigurations,configType,configTypeLabel,orderedAccounts,automaticField,nativeUrl,duration,resetTime,findText,payloadRoot,fieldPaths,fieldValue,foldersIn,readResult,color,entityIcon,entityTag,applySync,canonicalKey,timestamp,recordTimestamp,newestRecords,pendingSnapshot,defaultAccountMessage};
// 隐藏时只清理秘密，公共目录读取继续收尾；避免取消后永远停在忙状态。
window.addEventListener('pagehide',()=>{clearSnapshotPoll();s.seq++;abort?.abort();s.loading=false;s.syncing=false;s.modelMoreLoading=false;clearSecrets();render();modelLoadObserver?.disconnect();clearTimeout(resetCountdownTimer);resetCountdownTimer=null;});
window.addEventListener('pageshow',event=>{updateResetCountdown();if(event.persisted&&!s.detail&&!s.syncing)load();});
document.addEventListener('visibilitychange',()=>{updateResetCountdown();if(document.hidden){clearTimeout(snapshotPollTimer);snapshotPollTimer=null;const sensitive=!!s.detail;clearSecrets();if(sensitive)render();}else scheduleSnapshotPoll(s.page);});
const bootstrapped=installBootstrap();
if(root&&bootstrapped){render();if(Object.keys(s.data).length)load();}
if(root)bridge.initialize().then(()=>{if(!bootstrapped&&!s.syncing&&!Object.keys(s.data).length)load();}).catch(e=>{if(!bootstrapped){s.error=e.message;render();}});
})();
