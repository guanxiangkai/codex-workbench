'use strict';
// Only the dedicated DeepSeek context persists. No imported sessions,
// hidden APIs or network interception. Only visible composer and answer text.
const path = require('node:path');
const fs = require('node:fs');
const {chromium} = require(path.resolve(process.execPath, '../../node_modules/playwright'));
const urls = new Map([
 ['qianwen-web','https://www.qianwen.com/'], ['kimi-web','https://www.kimi.com/'],
 ['deepseek-web','https://chat.deepseek.com/'], ['doubao-web','https://www.doubao.com/'],
 ['zhipu-web','https://chatglm.cn/'], ['wenxin-web','https://wenxin.baidu.com/']
]);
const barrier = /请先登录|协议更新|请阅读并同意|同意并继续|登录后(?:才|继续|使用|即可|体验|提问)|手机号登录|扫码登录|验证码登录|人机验证|安全验证|验证您是人类|拖动滑块|verify you are human|please sign in|频率过高|今日次数已用完|请求过于频繁/i;
const normalize = value => value.replace(/[\s\u200b\ufeff]/g,'');
const resultPattern = /\{\s*"signal"\s*:\s*"(?:present|none|unknown)"\s*,\s*"summary"\s*:\s*"(?:[^"\\]|\\.){1,180}"\s*\}/g;

async function openBrowser() {
  for(const channel of ['chrome','msedge',undefined]){
    try{return await chromium.launch({channel,headless:true,chromiumSandbox:true,timeout:9000,
      args:['--disable-background-networking','--disable-extensions']});}catch{}
  }
  return null;
}
async function run(channel, prompt, inspect=false, qianwenPublic=false, dataDir=null){
  const blocked = value => {
    if(barrier.test(value))return true;
    const notice=normalize(value);
    if(!notice.includes('继续使用即表示'))return false;
    return !(channel==='qianwen-web' && qianwenPublic===true &&
             notice.includes('继续使用即表示您同意用户协议和隐私政策'));
  };
  const url=urls.get(channel);
  if(!url||(!inspect&&(!prompt||prompt.length>1800)))return {state:'invalid_input'};
  const persistent=channel==='deepseek-web';
  let browser,context,sent=false,stage='browser';
  try{
    if(persistent){
      if(!dataDir)return {state:'access_required'};
      context=await require('./reset_web_session.cjs').deepseekContext(dataDir);
      if(!context)return {state:'access_required'};
    }else{
      browser=await openBrowser();
      if(!browser)return {state:'browser_unavailable'};
      context=await browser.newContext({acceptDownloads:false,permissions:[],locale:'zh-CN'});
    }
    stage='navigation';
    const page=await context.newPage();
    context.on('page',other=>{if(other!==page)other.close().catch(()=>{});});
    page.setDefaultTimeout(4500);
    const trusted=()=>new URL(page.url()).origin===new URL(url).origin;
    const text=()=>page.locator('body').innerText({timeout:2500});
    await page.goto(url,{waitUntil:'domcontentloaded',timeout:32000});
    stage='composer';
    const input=page.locator('textarea:visible:not([disabled]), [contenteditable="true"]:visible').last();
    await input.waitFor({state:'visible',timeout:32000}).catch(()=>{});
    await new Promise(resolve=>setTimeout(resolve,800));
    if(!trusted()||blocked(await text()))return {state:'access_required'};
    if(!await input.isVisible())return {state:'no_composer'};
    if(persistent&&new URL(page.url()).pathname!=='/')return {state:'access_required'};
    if(inspect)return {state:'ready'};
    // Only dismiss a clearly labelled promotional overlay. Never consent or sign in.
    const promo=page.getByRole('dialog').filter({hasText:/会员|年终|下载电脑版|限时福利/});
    const close=promo.getByRole('button',{name:'关闭',exact:true});
    if(await close.count()===1&&await close.isVisible())await close.click();
    const qianwen=channel==='qianwen-web';
    async function dismissAd(body){
      if(!qianwen||!/年终抄底|会员2折起/.test(body)||!body.includes('立即查看'))return;
      const buttons=page.getByRole('button',{name:'关闭',exact:true});
      for(const button of await buttons.all()){
        const ad=await button.evaluate(el=>{
          let parent=el.parentElement;
          for(let i=0;parent&&i<5;i++,parent=parent.parentElement){
            const text=parent.innerText||'';
            if(text.length<260&&/年终抄底|会员2折起/.test(text)&&text.includes('立即查看'))return true;
          }
          return false;
        });
        if(ad&&await button.isVisible()){
          await button.click({timeout:1600}).catch(()=>{});
          return;
        }
      }
      const dismiss=page.getByText('X',{exact:true});
      if(await dismiss.count()===1 && await dismiss.isVisible())await dismiss.click({timeout:1200}).catch(()=>{});
    }
    stage='fill';
    if(qianwen){
      await new Promise(resolve=>setTimeout(resolve,5500));
      await dismissAd(await text());
      await input.click();
      await page.keyboard.insertText(prompt);
    }else await input.fill(prompt);
    const visible=await input.evaluate(el=>el.value??el.innerText);
    if(!trusted()||normalize(visible)!==normalize(prompt)||blocked(await text()))return {state:'not_sent'};
    const before=await text();
    stage='submission';
    if(qianwen){
      const send=page.getByRole('button',{name:'发送消息',exact:true});
      if(await send.count()!==1||!await send.isVisible()||!await send.isEnabled())return {state:'not_sent'};
      sent=true;
      await send.click();
    }else{
      sent=true;
      await input.press('Enter');
    }
    let last='',stable=0;
    const end=Date.now()+70000;
    while(Date.now()<end){
      await new Promise(resolve=>setTimeout(resolve,850));
      const body=(await text()).replace(/[\u200b\ufeff]/g,'');
      if(!trusted()||blocked(body))return {state:'access_required',sent};
      if(/今日.{0,5}限额|超过.{0,5}限制|请求异常|请求失败|网络错误|系统繁忙|服务繁忙|内容安全|请稍后重试/.test(body))
        return {state:'provider_error',sent};
      if(qianwen)await dismissAd(body);
      const matches=body.match(resultPattern)||[];
      const match=matches.at(-1);
      if(!match||before.includes(match)||/停止回答|停止生成|正在思考中/.test(body)){stable=0;continue;}
      stable=match===last?stable+1:0;last=match;
      if(stable>=2)return {state:'ok',sent,answer:JSON.parse(match)};
    }
    return {state:'unconfirmed',sent};
  }catch{return {state:sent?'unconfirmed':stage+'_failed',sent};}
  finally{if(context)await context.close().catch(()=>{});if(browser)await browser.close().catch(()=>{});}
}
const options=JSON.parse(fs.readFileSync(0,'utf8'));
run(options.channel,options.prompt,options.inspect===true,options.qianwenPublic===true,options.dataDir).then(r=>console.log(JSON.stringify(r)))
  .catch(()=>{console.log('{"state":"unconfirmed"}');process.exitCode=1;});
