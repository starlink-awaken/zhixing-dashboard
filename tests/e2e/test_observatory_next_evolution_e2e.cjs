const { chromium } = require(require('os').homedir() + '/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const assert = require('assert/strict');
const path = require('path');
const CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';

(async () => {
  console.log('--- Starting Observatory Next Evolution E2E Test ---');
  const browser = await chromium.launch({ executablePath: CHROME, headless: true });
  const page = await browser.newPage({ viewport: { width: 1440, height: 960 } });

  // 1. Visit #personal to check Nonagonal Health Radar
  console.log('1. Navigating to #personal...');
  await page.goto('http://127.0.0.1:43191/#personal', { waitUntil: 'domcontentloaded' });
  await page.waitForTimeout(2000);

  const radarCard = await page.$('#personal-radar-card');
  assert.ok(radarCard, 'Nonagonal Health Radar card must exist in DOM');
  console.log('✅ Nonagonal Health Radar card verified');

  const radarSvg = await page.$('#radar-svg-container svg');
  assert.ok(radarSvg, 'Radar SVG polygon must be rendered');
  console.log('✅ Radar SVG verified');

  await page.screenshot({ path: path.join(__dirname, 'screenshot_v6_health_radar.png') });
  console.log('📸 Captured screenshot_v6_health_radar.png');

  // 2. Verify Copilot Drawer
  console.log('2. Verifying Sovereign Copilot Drawer...');
  const badge = await page.$('#copilot-floating-badge');
  assert.ok(badge, 'Copilot floating badge must exist');
  
  await badge.click();
  await page.waitForTimeout(600);
  const isDrawerOpen = await page.$eval('#copilot-drawer', el => el.classList.contains('open'));
  assert.ok(isDrawerOpen, 'Copilot drawer must open on badge click');
  console.log('✅ Copilot drawer opened successfully');

  await page.screenshot({ path: path.join(__dirname, 'screenshot_v6_copilot_drawer.png') });
  console.log('📸 Captured screenshot_v6_copilot_drawer.png');

  const closeBtn = await page.$('#copilot-close-btn');
  if (closeBtn) await closeBtn.click();
  await page.waitForTimeout(400);

  // 3. Visit #workbench and verify Proposals Desk
  console.log('3. Navigating to #workbench...');
  await page.goto('http://127.0.0.1:43191/#workbench', { waitUntil: 'domcontentloaded' });
  await page.waitForTimeout(1500);

  const propTabBtn = await page.$('button[data-workbench-tab="proposals"]');
  assert.ok(propTabBtn, 'Proposals tab button must exist in workbench');
  await propTabBtn.click();
  await page.waitForTimeout(1500);

  const propBox = await page.$('#proposals-list-box');
  assert.ok(propBox, 'Proposals list container must exist');
  console.log('✅ Proposals tab and container verified');

  await page.screenshot({ path: path.join(__dirname, 'screenshot_v6_proposals_desk.png') });
  console.log('📸 Captured screenshot_v6_proposals_desk.png');

  // 4. Verify Evolution Time Machine in Changes tab
  console.log('4. Verifying Evolution Time Machine...');
  const changesTabBtn = await page.$('button[data-workbench-tab="changes"]');
  assert.ok(changesTabBtn, 'Changes tab button must exist');
  await changesTabBtn.click();
  await page.waitForTimeout(1000);

  const timeMachineBox = await page.$('#evolution-time-machine-box');
  assert.ok(timeMachineBox, 'Time Machine container must exist');

  const diffBtn = await page.$('#time-machine-diff-btn');
  if (diffBtn) {
    await diffBtn.click();
    await page.waitForTimeout(1500);
  }

  await page.screenshot({ path: path.join(__dirname, 'screenshot_v6_evolution_time_machine.png') });
  console.log('📸 Captured screenshot_v6_evolution_time_machine.png');

  console.log('🎉 ALL NEXT EVOLUTION E2E TESTS PASSED SUCCESSFULLY!');
  await browser.close();
})().catch(err => {
  console.error('❌ Test failed:', err);
  process.exit(1);
});
