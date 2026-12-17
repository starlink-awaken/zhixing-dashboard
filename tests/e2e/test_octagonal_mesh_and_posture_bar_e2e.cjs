const { chromium } = require(require('os').homedir() + '/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const assert = require('assert/strict');

(async () => {
  console.log('🚀 Starting Octagonal Mesh & Posture Bar E2E Verification...');
  const browser = await chromium.launch({
    headless: true,
    executablePath: '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'
  });
  const context = await browser.newContext({
    viewport: { width: 1440, height: 900 }
  });
  const page = await context.newPage();

  // 1. Load Dashboard
  console.log('🌐 Loading Dashboard http://127.0.0.1:43191/ ...');
  await page.goto('http://127.0.0.1:43191/', { waitUntil: 'domcontentloaded', timeout: 15000 });
  await page.waitForTimeout(2000);

  // 2. Verify Sovereign Posture Bar
  console.log('🔍 Checking #sovereign-posture-bar...');
  const postureBar = await page.$('#sovereign-posture-bar');
  assert(postureBar, 'Sovereign Posture Bar DOM exists');

  const capsules = await page.$$('.plane-pill-btn');
  console.log(`  Found ${capsules.length} plane posture capsules (Expected: 8)`);
  assert.strictEqual(capsules.length, 8, 'Must have 8 plane posture capsules');

  const sentinels = await page.$('.posture-sentinels');
  assert(sentinels, 'Dual Resident Sentinels radar exists');
  const sentinelText = await sentinels.innerText();
  console.log(`  Sentinels text: "${sentinelText.replace(/\n/g, ' ')}"`);
  assert(sentinelText.includes('常驻守护'), 'Sentinel contains Resident Guardian');
  assert(sentinelText.includes('AetherForge'), 'Sentinel contains AetherForge');
  assert(sentinelText.includes('四大回路'), 'Sentinel contains Four Control Loops');

  // 3. Verify Nav Evolution (6-Tier Sovereign Cognitive Nav)
  console.log('🧭 Checking Nav Evolution in Left Sidebar...');
  const sidebarText = await page.$eval('nav, aside, .sidebar, #sidebar', el => el.innerText);
  
  const expectedTiers = [
    '主权意志与总控',
    '决策与战略演进',
    '道法元模与门禁',
    '资产与主权算力',
    '知识结晶与演进',
    '度量证明与运行态'
  ];
  for (const tier of expectedTiers) {
    const found = sidebarText.includes(tier);
    console.log(`  Tier "${tier}": ${found ? '✅ FOUND' : '❌ MISSING'}`);
    assert(found, `Nav must contain tier: ${tier}`);
  }

  // Verify all 18 section routes exist
  const expected18Sections = [
    'personal', 'workbench', 'orient',
    'panorama', 'ledger', 'next',
    'gov', 'loops', 'arch',
    'swarm', 'capabilities', 'atlas',
    'know', 'learning', 'trace',
    'metrics', 'value', 'logs'
  ];
  console.log('📍 Checking all 18 Section Route Anchors...');
  for (const sec of expected18Sections) {
    const anchor = await page.$(`a[href="#${sec}"]`);
    assert(anchor, `Section anchor for #${sec} must exist in DOM`);
  }
  console.log('  All 18 Section routes exist and verified!');

  // 4. Navigate to #arch and verify Octagonal Mesh
  console.log('🕸️ Checking Octagonal Mesh in #arch...');
  await page.goto('http://127.0.0.1:43191/#arch', { waitUntil: 'domcontentloaded' });
  await page.waitForTimeout(1500);

  const meshContainer = await page.$('#sovereign-hex-mesh-viz');
  assert(meshContainer, '#sovereign-hex-mesh-viz container exists');
  const meshHtml = await meshContainer.innerHTML();
  
  // Verify 8 nodes in SVG
  const meshNodes = await page.$$('.octa-node');
  console.log(`  Found ${meshNodes.length} mesh nodes in SVG (Expected: 8)`);
  assert.strictEqual(meshNodes.length, 8, 'Octagonal mesh must have 8 plane nodes');

  // Verify flow steps
  const flowSteps = await page.$$('.hex-step-box');
  console.log(`  Found ${flowSteps.length} flow steps in pipeline (Expected: 8)`);
  assert.strictEqual(flowSteps.length, 8, 'Causal pipeline must have 8 flow steps');

  // Verify no legacy "六面" in mesh
  assert(!meshHtml.includes('六面共生'), 'Legacy "六面共生" must not exist in mesh title');
  assert(meshHtml.includes('八面共生全要素因果星环'), 'New "八面共生全要素因果星环" must be present');

  // 5. Navigate to #next and verify Legal Action Hub
  console.log('⚖️ Checking Next Legal Action Hub in #next...');
  await page.goto('http://127.0.0.1:43191/#next', { waitUntil: 'domcontentloaded' });
  await page.waitForTimeout(1000);
  const nextSection = await page.$('#next');
  assert(nextSection, '#next section exists');
  const nextText = await nextSection.innerText();
  assert(nextText.includes('下一步法定行动') || nextText.includes('NEXT LEGAL ACTION HUB'), 'Next section contains title');

  // 6. Mobile Responsiveness (390px Viewport)
  console.log('📱 Checking Mobile 390px Responsiveness...');
  await page.setViewportSize({ width: 390, height: 844 });
  await page.waitForTimeout(1000);

  const scrollWidth = await page.evaluate(() => document.documentElement.scrollWidth);
  console.log(`  390px Viewport scrollWidth: ${scrollWidth}px (Target <= 390)`);
  assert(scrollWidth <= 390, `Mobile viewport has horizontal overflow: ${scrollWidth}px > 390px`);

  // Take Mobile Screenshot
  await page.screenshot({ path: require('os').homedir() + '/.local/share/zhixing-dashboard/screenshot_mobile_390_octagonal.png', fullPage: false });
  console.log('  Saved screenshot_mobile_390_octagonal.png');

  // Desktop Screenshot of Topline + Posture Bar + Mesh
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.goto('http://127.0.0.1:43191/#arch', { waitUntil: 'domcontentloaded' });
  await page.waitForTimeout(1500);
  await page.screenshot({ path: require('os').homedir() + '/.local/share/zhixing-dashboard/screenshot_desktop_octagonal_arch.png', fullPage: false });
  console.log('  Saved screenshot_desktop_octagonal_arch.png');

  await browser.close();
  console.log('🎉 ALL OCTAGONAL MESH & POSTURE BAR E2E TESTS PASSED 100%!');
})();
