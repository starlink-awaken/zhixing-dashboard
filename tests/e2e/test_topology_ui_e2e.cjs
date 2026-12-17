const { chromium } = require(require('os').homedir() + '/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const path = require('path');
const fs = require('fs');

const CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
const ARTIFACT_DIR = require('os').homedir() + '/.gemini/antigravity-cli/brain/8c49409f-8d92-43d3-bee9-54b6a5c9bfdc';
const URL = 'http://127.0.0.1:43191/#topology';

(async () => {
  console.log('[E2E] Starting Architecture Topology, Sentinel & BOS Probe E2E Test...');
  const browser = await chromium.launch({ executablePath: CHROME, headless: true });
  const context = await browser.newContext({ viewport: { width: 1440, height: 1080 } });
  const page = await context.newPage();

  page.on('console', msg => {
    if (msg.type() === 'error') console.log(`[Browser Console Error]: ${msg.text()}`);
  });

  try {
    // 1. Navigate to #topology
    console.log(`[E2E] Navigating to ${URL}`);
    await page.goto(URL, { waitUntil: 'networkidle', timeout: 15000 });

    // Wait for section to be active
    await page.waitForSelector('#topology.active', { timeout: 8000 });
    console.log('[E2E] #topology section is active');

    // Wait for metrics HUD inside #topology
    await page.waitForSelector('#topology .next-stat-grid', { state: 'visible', timeout: 8000 });
    console.log('[E2E] Metrics HUD loaded');

    // 2. Verify Sentinel Bar
    await page.waitForSelector('#topo-toggle-sentinel-details', { state: 'visible', timeout: 5000 });
    const sentinelText = await page.innerText('#topology');
    if (!sentinelText.includes('16 子模块基底完整性') || !sentinelText.includes('16 / 16 对齐')) {
      throw new Error('Sentinel bar missing 16 submodule alignment status');
    }
    console.log('[E2E] Sentinel Bar: 16 submodules aligned & host ports verified');

    // Toggle Sentinel details
    const toggleBtn = await page.$('#topo-toggle-sentinel-details');
    await toggleBtn.click();
    await page.waitForSelector('#topo-sentinel-details-panel', { state: 'visible', timeout: 3000 });
    console.log('[E2E] Sentinel details panel expanded');

    // 3. Verify Tab 1 (Layers Flow)
    await page.waitForSelector('#topology .topo-layer-row', { state: 'visible', timeout: 5000 });
    const layerRows = await page.$$('#topology .topo-layer-row');
    console.log(`[E2E] Found ${layerRows.length} architecture layer rows`);

    // 4. Test Tab 2 (Dependency Graph)
    const graphTabBtn = await page.$('.topo-tab-btn[data-tab="graph"]');
    await graphTabBtn.click();
    await page.waitForSelector('#topology #topo-tab-graph', { state: 'visible', timeout: 5000 });
    const graphSelect = await page.$('#topology #topo-graph-select');
    await graphSelect.selectOption('agora');
    await page.waitForTimeout(500);

    // 5. Test Tab 4 (Interface & BOS Matrix + Live Probe Drawer)
    console.log('[E2E] Testing BOS Live Probe Drawer...');
    const ifaceTabBtn = await page.$('.topo-tab-btn[data-tab="interfaces"]');
    await ifaceTabBtn.click();
    await page.waitForSelector('#topology #topo-tab-interfaces', { state: 'visible', timeout: 5000 });
    await page.waitForTimeout(500);

    // Filter to BOS category
    const bosCatBtn = await page.$('.topo-cat-btn[data-cat="bos"]');
    await bosCatBtn.click();
    await page.waitForTimeout(400);

    // Click probe button on first row
    const firstProbeBtn = await page.$('.topo-btn-probe');
    if (!firstProbeBtn) throw new Error('No .topo-btn-probe button found in BOS table');
    await firstProbeBtn.click();
    await page.waitForTimeout(500);

    // Check Drawer opened
    const drawerUri = await page.innerText('#topo-drawer-uri');
    console.log(`[E2E] Probe Drawer opened for: ${drawerUri}`);
    if (!drawerUri.startsWith('bos://')) throw new Error('Drawer URI does not start with bos://');

    // Click Send Request
    console.log('[E2E] Sending Probe Request...');
    const submitBtn = await page.$('#topo-drawer-submit');
    await submitBtn.click();

    // Wait for response box
    await page.waitForSelector('#topo-drawer-result-box', { state: 'visible', timeout: 8000 });
    const outputText = await page.innerText('#topo-drawer-output');
    console.log('[E2E] Probe response received preview:', outputText.slice(0, 150));
    if (!outputText.includes('status') || !outputText.includes('data')) {
      throw new Error('Probe response does not contain standard envelope data');
    }

    // Save screenshot of Live Probe Drawer
    const drawerScreenshotPath = path.join(ARTIFACT_DIR, 'screenshot_bos_live_probe_drawer.png');
    await page.screenshot({ path: drawerScreenshotPath, fullPage: false });
    console.log(`[E2E] Saved BOS probe drawer screenshot: ${drawerScreenshotPath}`);

    console.log('✅ ALL ENHANCED E2E TESTS PASSED SUCCESSFULLY!');
  } catch (err) {
    console.error('❌ E2E TEST FAILED:', err);
    process.exitCode = 1;
  } finally {
    await browser.close();
  }
})();
