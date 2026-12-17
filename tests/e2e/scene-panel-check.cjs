const fs=require('fs'),{pathToFileURL}=require('url');
const {chromium}=require(require('os').homedir() + '/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
(async()=>{
const browser=await chromium.launch({headless:true,executablePath:'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'});
try {
  const page=await browser.newPage({viewport:{width:1440,height:1040}}),errors=[];
  page.on('pageerror',e=>errors.push(e.message));
  await page.goto('http://127.0.0.1:43191/#scene-system',{waitUntil:'networkidle'});
  await page.waitForFunction(()=>document.getElementById('scene-system').classList.contains('active'),{timeout:15000});
  const checks=[];const test=(n,ok,extra)=>{checks.push({name:n,ok:!!ok,extra});};
  test('场景系统 section active', await page.locator('#scene-system').isVisible());
  const kpiCount=await page.locator('#ss-kpi .card').count();
  test('KPI 卡片渲染', kpiCount>=8, 'count='+kpiCount);
  const kpiText=await page.locator('#ss-kpi').innerText();
  test('KPI 含场景卡计数', /(在役场景卡|总场景卡)/.test(kpiText));
  test('KPI 含已完成(历史)', /已完成/.test(kpiText));
  test('KPI 含旅程规格', /旅程规格/.test(kpiText));
  const lcText=await page.locator('#ss-lifecycle').innerText();
  test('生命周期分布渲染', /supervised/.test(lcText)&&/assisted/.test(lcText), lcText.slice(0,80));
  const exText=await page.locator('#ss-executions').innerText();
  test('旅程执行渲染', /escalated/.test(exText)&&/自动完成率/.test(exText));
  const coText=await page.locator('#ss-connectors').innerText();
  test('连接器渲染', /已接线/.test(coText)&&/可用未接线/.test(coText), coText.slice(0,80));
  const hyText=await page.locator('#ss-hygiene').innerText();
  test('远程卫生+BOS 渲染', /origin/.test(hyText)&&/BOS/.test(hyText));
  const jRows=await page.locator('#ss-journeys > div').count();
  test('旅程规格表渲染', jRows>0, 'rows='+jRows);
  const jcCount=await page.locator('#ss-journey-count').innerText();
  test('旅程计数非零', parseInt(jcCount)>0, 'count='+jcCount);
  test('无 JS 运行时错误', errors.length===0, errors.join('; ').slice(0,200));
  await page.screenshot({path:require('os').homedir() + '/.local/share/zhixing-dashboard/scene-panel-qa.png',fullPage:false});
  const report={checked_at:new Date().toISOString(),passed:checks.filter(x=>x.ok).length,total:checks.length,checks,errors};
  console.log(JSON.stringify(report,null,1));
  process.exit(checks.every(x=>x.ok)?0:1);
} catch(e){console.error('FATAL:',e.message);process.exit(2)}
finally{await browser.close()}
})();
