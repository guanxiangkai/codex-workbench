'use strict';
// Workbench's own browser profile. Authentication stays inside Chrome.
// This program never reads, serializes, copies or imports browser credentials.
const fs = require('node:fs');
const path = require('node:path');
const {chromium} = require(path.resolve(process.execPath, '../../node_modules/playwright'));
const loginUrl = 'https://chat.deepseek.com/';
async function deepseekContext(dataDir, login=false) {
  const profile = path.join(dataDir,'reset-browser-deepseek');
  if (!fs.existsSync(profile)) {
    if(!login) return null;
    fs.mkdirSync(profile,{mode:0o700});
  }
  const stat=fs.lstatSync(profile);
  if(!stat.isDirectory()||stat.isSymbolicLink()||(stat.mode&0o077)||stat.uid!==process.getuid())
    throw new Error('invalid_workbench_profile');
  return chromium.launchPersistentContext(profile,{
    channel:'chrome',headless:!login,chromiumSandbox:true,locale:'zh-CN',
    acceptDownloads:false,permissions:[],timeout:20000,
    args:['--disable-extensions','--disable-background-networking','--no-first-run']
  });
}
async function connect(dataDir) {
  const context=await deepseekContext(dataDir,true);
  const page=context.pages()[0]||await context.newPage();
  try {
    await page.goto(loginUrl,{waitUntil:'commit',timeout:45000});
    console.log('workbench_login_window_open');
    // The user signs in and closes this dedicated window. Never inspect login fields.
    await new Promise(resolve=>context.once('close',resolve));
    console.log('workbench_login_window_closed');
  } finally { await context.close().catch(()=>{}); }
}
if(require.main===module)connect(process.argv[2]).catch(()=>{
  console.log('workbench_login_window_unavailable');process.exitCode=1;
});
module.exports = {deepseekContext};
