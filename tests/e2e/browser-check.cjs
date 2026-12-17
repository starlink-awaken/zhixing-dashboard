const fs=require('fs'),{spawnSync}=require('child_process'),{pathToFileURL}=require('url');
const {chromium}=require(require('os').homedir() + '/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
(async()=>{
const browser=await chromium.launch({headless:true,executablePath:'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'});
try {
const page=await browser.newPage({viewport:{width:1440,height:1040}}),errors=[],network=[];
page.on('pageerror',e=>errors.push(e.message));page.on('request',r=>{if(/^https?:/.test(r.url()))network.push(r.url())});
const url=pathToFileURL(require('os').homedir() + '/Documents/@学习进化/_archive/基建架构-织星系统文档库/织星主权智能操作系统文档库/40-验收与运营/Agent体系全景总览-2026-09-08.html').href;
await page.goto(url+'#swarm');await page.waitForFunction(()=>document.getElementById('swarm').classList.contains('active'));
const checks=[];const test=(name,ok)=>{checks.push({name,ok});if(!ok)throw Error(name)};
test('Ruflo rendered',await page.locator('#runtime-cards').innerText().then(t=>t.includes('Ruflo')&&t.includes('3.38.20')));
test('Live agent inventory nonempty',await page.locator('#live-agent-rows tr').count()>0);
test('Explicit update cadence',await page.locator('#refresh-health').innerText().then(t=>t.includes('5 分钟')&&t.includes('60 秒')));
await page.screenshot({path:require('os').homedir() + '/.local/share/zhixing-dashboard/live-desktop.png',fullPage:true});
const old=await page.evaluate(()=>JSON.parse(document.getElementById('snapshot').textContent).generation_id);
const navigation=page.waitForEvent('framenavigated',{timeout:75000});
const refresh=spawnSync('/opt/homebrew/bin/python3',['-B',require('os').homedir() + '/.local/share/zhixing-dashboard/refresh.py'],{env:{...process.env,PYTHONDONTWRITEBYTECODE:'1'},timeout:95000,encoding:'utf8'});
test('Second real collection succeeds',refresh.status===0);
console.log('REAL_SECOND_COLLECTION_OK waiting_for_60_second_page_reload');
await navigation;
await page.waitForFunction(previous=>JSON.parse(document.getElementById('snapshot').textContent).generation_id!==previous,old);
test('Automatic reload reads a newer real generation',true);
test('Panel selection survives automatic reload',page.url().endsWith('#swarm'));
await page.locator('nav a[href="#gov"]').click();await page.waitForFunction(()=>document.getElementById('gov').classList.contains('active'));
test('A1-A9 plus RF0',await page.locator('#gate-list article').count()===10);
test('RF0 title nonempty',await page.locator('#gate-list').innerText().then(t=>t.includes('Ruflo 只读协作准入')));
await page.locator('nav a[href="#know"]').click();await page.fill('#doc-search','Ruflo');
test('Ruflo contract discoverable',await page.locator('#documents .doc').count()>=1);
await page.setViewportSize({width:390,height:844});
await page.locator('nav a[href="#swarm"]').click();await page.waitForFunction(()=>document.getElementById('swarm').classList.contains('active'));
test('Mobile layout no overflow',await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
await page.screenshot({path:require('os').homedir() + '/.local/share/zhixing-dashboard/live-mobile.png',fullPage:true});
test('No runtime JS errors',errors.length===0);test('No page external network requests',network.length===0);
const report={checked_at:new Date().toISOString(),checks,passed:checks.filter(x=>x.ok).length,total:checks.length,errors,external_requests:network.length};
fs.writeFileSync(require('os').homedir() + '/.local/share/zhixing-dashboard/browser-qa.json',JSON.stringify(report,null,2));console.log(JSON.stringify(report));
} finally {await browser.close()}
})().catch(e=>{console.error(e);process.exit(1)});
