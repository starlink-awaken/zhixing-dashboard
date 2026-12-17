const { chromium } = require(require('os').homedir() + '/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const path = require('path');
const fs = require('fs');

const CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
const ARTIFACT_DIR = require('os').homedir() + '/.gemini/antigravity-cli/brain/8c49409f-8d92-43d3-bee9-54b6a5c9bfdc';
const PORT = 43191;
const URL = `http://127.0.0.1:${PORT}/`;

async function run() {
  console.log('--- Starting Playwright E2E verification for V6.0 Deep Evolution ---');
  const browser = await chromium.launch({ executablePath: CHROME, headless: true });
  const context = await browser.newContext({ viewport: { width: 1440, height: 960 } });
  const page = await context.newPage();

  // Setup dialog handler for alerts
  page.on('dialog', async dialog => {
    console.log(`[Browser Dialog]: ${dialog.message()}`);
    await dialog.accept();
  });

  try {
    console.log(`Navigating to ${URL}#personal`);
    await page.goto(`${URL}#personal`, { waitUntil: 'domcontentloaded', timeout: 30000 });
    await page.waitForTimeout(2000);

    // Verify Title and Manifest
    const title = await page.title();
    console.log(`Page title: ${title}`);
    const manifestHref = await page.getAttribute('link[rel="manifest"]', 'href');
    console.log(`Manifest href: ${manifestHref}`);

    // 1. Test Active Drift Auto-Heal
    console.log('--- 1. Testing Active Drift Auto-Heal in Health Radar ---');
    const autoHealBtn = page.locator('button:has-text("🤖 一键起草自愈提案")');
    await autoHealBtn.waitFor({ state: 'visible', timeout: 10000 });
    await autoHealBtn.click();
    await page.waitForTimeout(1200);

    // Verify switched to Proposals Desk
    const proposalsTab = page.locator('#workbench-tab-proposals');
    await proposalsTab.waitFor({ state: 'visible', timeout: 5000 });
    console.log('✅ Switched to Proposals tab successfully after auto-heal trigger.');

    const ssAutoHeal = path.join(ARTIFACT_DIR, 'screenshot_v6_auto_heal_loop.png');
    await page.screenshot({ path: ssAutoHeal, fullPage: false });
    console.log(`📸 Saved screenshot: ${ssAutoHeal}`);

    // 2. Test BOS Service Explorer
    console.log('--- 2. Testing BOS Service Explorer ---');
    const bosTabBtn = page.locator('button[data-workbench-tab="bos"]');
    await bosTabBtn.click();
    const bosTab = page.locator('#workbench-tab-bos');
    await bosTab.waitFor({ state: 'visible', timeout: 5000 });
    await page.waitForTimeout(1500);

    const bosSearch = page.locator('#bos-search-input');
    await bosSearch.fill('tokenomics');
    await page.waitForTimeout(600);

    // Click probe invoke button
    const probeBtn = page.locator('button:has-text("⚡ 沙箱探针调用")').first();
    await probeBtn.click();
    await page.waitForTimeout(1000);

    const probeModal = page.locator('#bos-probe-result-modal');
    await probeModal.waitFor({ state: 'visible', timeout: 5000 });
    const probeText = await page.locator('#bos-probe-output').textContent();
    console.log('Probe output preview:', probeText.slice(0, 150));

    const ssBOS = path.join(ARTIFACT_DIR, 'screenshot_v6_bos_explorer.png');
    await page.screenshot({ path: ssBOS, fullPage: false });
    console.log(`📸 Saved screenshot: ${ssBOS}`);

    // 3. Test Sovereign Tokenomics Desk
    console.log('--- 3. Testing Sovereign Tokenomics Desk ---');
    const tokTabBtn = page.locator('button[data-workbench-tab="tokenomics"]');
    await tokTabBtn.click();
    const tokTab = page.locator('#workbench-tab-tokenomics');
    await tokTab.waitFor({ state: 'visible', timeout: 5000 });
    await page.waitForTimeout(1000);

    const savingsText = await page.locator('text=💰 对标 GPT-4o 累计节省').locator('..').textContent();
    console.log('Savings summary:', savingsText.trim().replace(/\s+/g, ' '));

    const ssTok = path.join(ARTIFACT_DIR, 'screenshot_v6_tokenomics_desk.png');
    await page.screenshot({ path: ssTok, fullPage: false });
    console.log(`📸 Saved screenshot: ${ssTok}`);

    // 4. Test Swarm Living Topology
    console.log('--- 4. Testing Swarm Living Topology ---');
    const swarmTabBtn = page.locator('button[data-workbench-tab="swarm"]');
    await swarmTabBtn.click();
    const swarmTab = page.locator('#workbench-tab-swarm');
    await swarmTab.waitFor({ state: 'visible', timeout: 5000 });
    await page.waitForTimeout(1000);

    const agentNodesCount = await page.locator('#workbench-tab-swarm .card').count();
    console.log(`Swarm nodes and cards count: ${agentNodesCount}`);

    const ssSwarm = path.join(ARTIFACT_DIR, 'screenshot_v6_swarm_topology.png');
    await page.screenshot({ path: ssSwarm, fullPage: false });
    console.log(`📸 Saved screenshot: ${ssSwarm}`);

    console.log('✅ ALL V6.0 PLAYWRIGHT E2E TESTS PASSED SUCCESSFULLY!');
  } catch (err) {
    console.error('❌ E2E TEST FAILED:', err);
    process.exit(1);
  } finally {
    await browser.close();
  }
}

run();
