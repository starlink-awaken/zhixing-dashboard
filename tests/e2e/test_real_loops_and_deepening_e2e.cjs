'use strict';
const assert = require('assert/strict');
const fs = require('fs');
const path = require('path');
const { chromium } = require(require('os').homedir() + '/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');

(async () => {
  console.log('🚀 Starting Real Dynamic Loops & Sovereign Center Deepening E2E Verification...');
  const browser = await chromium.launch({
    executablePath: '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
    headless: true
  });
  const context = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  const page = await context.newPage();

  const errors = [];
  page.on('pageerror', err => errors.push(err.message));

  console.log('🌐 Loading Dashboard http://127.0.0.1:43191/#personal ...');
  await page.goto('http://127.0.0.1:43191/#personal', { waitUntil: 'domcontentloaded' });
  await page.waitForTimeout(1500);

  // 1. Verify Sovereign Center Deepening
  console.log('👑 Verifying Principal Sovereign Adjudication Panel in #personal...');
  const principalCard = await page.$('#personal-principal');
  assert(principalCard, '#personal-principal must exist');
  const principalText = await principalCard.innerText();
  assert(principalText.includes('Principal (Principal)'), 'Principal name must be displayed');
  assert(principalText.includes('89.8%'), 'Adoption rate 89.8% must be displayed');
  assert(principalText.includes('0 次'), 'Zero irreversible overstepping must be displayed');
  console.log('  ✅ #personal-principal verified successfully');

  console.log('⚡ Verifying AetherForge Local Compute Panel in #personal...');
  const computeCard = await page.$('#personal-compute');
  assert(computeCard, '#personal-compute must exist');
  const computeText = await computeCard.innerText();
  assert(computeText.includes('Port 8000'), 'Port 8000 must be displayed');
  assert(computeText.includes('50.2 / 64 GB'), '50.2 GB unified memory must be displayed');
  assert(computeText.includes('16 个就绪'), '16 ready models must be displayed');
  console.log('  ✅ #personal-compute verified successfully');

  console.log('🛡️ Verifying Resident Guardian Patrol & Circuit Breaker in #personal...');
  const guardianCard = await page.$('#personal-guardian');
  assert(guardianCard, '#personal-guardian must exist');
  const guardianText = await guardianCard.innerText();
  assert(guardianText.includes('7,720+ 块'), '7,720+ ledger blocks must be verified');
  assert(guardianText.includes('74s 周期'), '74s patrol cycle must be displayed');
  assert(guardianText.includes('ARMED'), 'ARMED circuit breaker must be displayed');
  console.log('  ✅ #personal-guardian verified successfully');

  // Screenshot Sovereign Center
  await page.screenshot({ path: 'screenshot_sovereign_center_deepened.png', fullPage: false });
  console.log('  📸 Saved screenshot_sovereign_center_deepened.png');

  // 2. Verify Orient Loops Pulse
  console.log('🔄 Verifying Orient Live Loops Pulse Monitor in #orient...');
  await page.goto('http://127.0.0.1:43191/#orient', { waitUntil: 'domcontentloaded' });
  await page.waitForTimeout(1000);
  const pulseEl = await page.$('#orient-loops-pulse');
  assert(pulseEl, '#orient-loops-pulse must exist');
  const pulseText = await pulseEl.innerText();
  assert(pulseText.includes('四大主权动态约束控制回路实时脉搏'), 'Orient pulse title must be present');
  assert(pulseText.includes('战略履约闭环'), 'Strategic loop pulse must be present');
  assert(pulseText.includes('OODA 决策事件环'), 'OODA loop pulse must be present');
  assert(pulseText.includes('知识自演进环'), 'Knowledge loop pulse must be present');
  assert(pulseText.includes('道法硬约束熔断环'), 'Meta-law loop pulse must be present');
  console.log('  ✅ Orient loops pulse verified successfully');

  // 3. Verify Loops Section
  console.log('⚡ Verifying Full Loops Dashboard in #loops...');
  await page.goto('http://127.0.0.1:43191/#loops', { waitUntil: 'domcontentloaded' });
  await page.waitForTimeout(1000);
  const loopsSection = await page.$('#loops');
  assert(loopsSection, '#loops section must exist');
  const loopsViz = await page.$('#loops-dashboard-viz');
  assert(loopsViz, '#loops-dashboard-viz must exist');
  const loopsSvg = await page.$('#loops-dashboard-viz svg');
  assert(loopsSvg, 'SVG flowchart must exist in #loops-dashboard-viz');
  const loopsDetailCards = await page.$('#loops-detail-cards');
  assert(loopsDetailCards, '#loops-detail-cards must exist');

  await page.screenshot({ path: 'screenshot_dynamic_loops_dashboard.png', fullPage: false });
  console.log('  📸 Saved screenshot_dynamic_loops_dashboard.png');

  // 4. Verify Workbench C0-C3 Inspector
  console.log('🧠 Verifying C0-C3 Context Pack Inspector in #workbench...');
  await page.goto('http://127.0.0.1:43191/#workbench?entity=vision:VISION-2029', { waitUntil: 'networkidle' });
  await page.waitForFunction(() => document.querySelector('#workbench-entity')?.dataset.entityId === 'vision:VISION-2029');

  const contextSubtabBtn = await page.$('#workbench-subtab-context');
  assert(contextSubtabBtn, '#workbench-subtab-context button must exist');
  await contextSubtabBtn.click();
  await page.waitForSelector('.c0-c3-inspector', { timeout: 10000 });
  const inspector = await page.$('.c0-c3-inspector');
  assert(inspector, '.c0-c3-inspector must exist in context tab');
  const inspText = await inspector.innerText();
  assert(inspText.includes('C0 宪法指针'), 'C0 must be present');
  assert(inspText.includes('C1 角色义务'), 'C1 must be present');
  assert(inspText.includes('C2 任务租约'), 'C2 must be present');
  assert(inspText.includes('C3 按需知识'), 'C3 must be present');
  console.log('  ✅ C0-C3 Context Inspector verified successfully');

  await page.screenshot({ path: 'screenshot_workbench_c0_c3_context.png', fullPage: false });
  console.log('  📸 Saved screenshot_workbench_c0_c3_context.png');

  // 5. Test Loops API Endpoint
  console.log('📡 Testing /api/v1/loops and /api/v1/agent/loops API endpoints...');
  const resLoops = await page.request.get('http://127.0.0.1:43191/api/v1/loops');
  assert.equal(resLoops.status(), 200, '/api/v1/loops must return 200');
  const dataLoops = await resLoops.json();
  assert(dataLoops.data.loops.loop_strategic, 'loop_strategic must be in API response');
  assert(dataLoops.data.loops.loop_ooda, 'loop_ooda must be in API response');
  assert(dataLoops.data.loops.loop_knowledge, 'loop_knowledge must be in API response');
  assert(dataLoops.data.loops.loop_breaker, 'loop_breaker must be in API response');
  assert.equal(dataLoops.data.total_loops, 4, 'Total loops count must be 4');
  assert.equal(Object.keys(dataLoops.data.loops).length, 4, '4 loops objects must exist');
  console.log('  ✅ /api/v1/loops API returns 200 with 4 real loops telemetry');

  const resAgentLoops = await page.request.get('http://127.0.0.1:43191/api/v1/agent/loops');
  assert.equal(resAgentLoops.status(), 200, '/api/v1/agent/loops must return 200');
  const dataAgentLoops = await resAgentLoops.json();
  assert.equal(dataAgentLoops.data.total_loops, 4, 'Agent loops API total_loops must be 4');
  assert(dataAgentLoops.data.summary.strategic_fulfillment, 'Agent loops summary must exist');
  console.log('  ✅ /api/v1/agent/loops API returns 200 with structured agent view');

  assert.equal(errors.length, 0, 'No JavaScript errors: ' + errors.join(', '));
  await browser.close();
  console.log('🎉 ALL Real Dynamic Loops & Sovereign Center Deepening E2E tests PASSED 100%!');
})();
