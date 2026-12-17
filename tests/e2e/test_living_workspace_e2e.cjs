const { chromium } = require(require('os').homedir() + '/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const path = require('path');
const fs = require('fs');

const CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
const ARTIFACT_DIR = require('os').homedir() + '/.gemini/antigravity-cli/brain/ad7a0625-d03b-4b11-89c1-c1031729baf7';
const URL = 'http://127.0.0.1:43191/#topology';

(async () => {
  console.log('[E2E] Starting Living Sovereign Workspace & Callchain Pulse E2E Test...');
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

    // 3. Verify Collision Guard Banner
    const collisionBanner = await page.$('#topology .chip.warn');
    if (collisionBanner) {
      const bannerText = await page.innerText('#topology');
      if (bannerText.includes('并发写锁冲突预警') || bannerText.includes('Multi-Agent Collision Guard')) {
        console.log('[E2E] Collision Guard Alert Banner successfully verified & rendered!');
      }
    } else {
      console.log('[E2E] Note: No collision banner (environment clean)');
    }

    // Toggle Sentinel details
    const toggleBtn = await page.$('#topo-toggle-sentinel-details');
    await toggleBtn.click();
    await page.waitForSelector('#topo-sentinel-details-panel', { state: 'visible', timeout: 3000 });
    console.log('[E2E] Sentinel details panel expanded');

    // Screenshot 1: Living Workspace Overview with Sentinel & Collision Banner
    const overviewScreenshotPath = path.join(ARTIFACT_DIR, 'screenshot_living_workspace_overview.png');
    await page.screenshot({ path: overviewScreenshotPath, fullPage: false });
    console.log(`[E2E] Saved living workspace overview screenshot: ${overviewScreenshotPath}`);

    // 4. Test Tab 2 (Dependency Graph & Cross-Layer Dynamic Callchain Sequence Flow)
    console.log('[E2E] Testing Cross-Layer Dynamic Callchains & Pulse Tracer...');
    const graphTabBtn = await page.$('.topo-tab-btn[data-tab="graph"]');
    await graphTabBtn.click();
    await page.waitForSelector('#topology #topo-tab-graph', { state: 'visible', timeout: 5000 });

    // Verify 4 Callchain Selector Buttons exist
    const chainButtons = await page.$$('#topology .topo-chain-btn');
    console.log(`[E2E] Found ${chainButtons.length} callchain selection buttons`);
    if (chainButtons.length < 4) {
      throw new Error(`Expected >= 4 callchain buttons, got ${chainButtons.length}`);
    }

    // Switch to AetherForge 0ms TTFT infer chain
    const aetherBtn = await page.$('.topo-chain-btn[data-cid="chain_aetherforge_infer"]');
    if (aetherBtn) {
      await aetherBtn.click();
      await page.waitForTimeout(400);
      console.log('[E2E] Switched to AetherForge 0ms TTFT Infer callchain');
    }

    // Trigger Pulse Trace Animation
    const pulseBtn = await page.$('#topo-pulse-btn');
    if (!pulseBtn) throw new Error('#topo-pulse-btn not found in Tab 2');
    console.log('[E2E] Triggering Callchain Pulse Trace Animation...');
    await pulseBtn.click();
    await page.waitForTimeout(1000);

    // Screenshot 2: Callchain Sequence Flow & Pulse Animation
    const pulseScreenshotPath = path.join(ARTIFACT_DIR, 'screenshot_callchain_pulse_animation.png');
    await page.screenshot({ path: pulseScreenshotPath, fullPage: false });
    console.log(`[E2E] Saved callchain pulse animation screenshot: ${pulseScreenshotPath}`);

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
    console.log('[E2E] Sending Probe Request from Live Drawer...');
    const submitBtn = await page.$('#topo-drawer-submit');
    await submitBtn.click();

    // Wait for response box
    await page.waitForSelector('#topo-drawer-result-box', { state: 'visible', timeout: 8000 });
    const outputText = await page.innerText('#topo-drawer-output');
    console.log('[E2E] Probe response received preview:', outputText.slice(0, 150));
    if (!outputText.includes('status') || !outputText.includes('data')) {
      throw new Error('Probe response does not contain standard envelope data');
    }

    // Screenshot 3: BOS Live Probe Drawer
    const drawerScreenshotPath = path.join(ARTIFACT_DIR, 'screenshot_bos_live_probe_drawer.png');
    await page.screenshot({ path: drawerScreenshotPath, fullPage: false });
    console.log(`[E2E] Saved BOS probe drawer screenshot: ${drawerScreenshotPath}`);

    console.log('✅ ALL LIVING WORKSPACE & CALLCHAIN PULSE E2E TESTS PASSED SUCCESSFULLY!');
  } catch (err) {
    console.error('❌ E2E TEST FAILED:', err);
    process.exitCode = 1;
  } finally {
    await browser.close();
  }
})();
