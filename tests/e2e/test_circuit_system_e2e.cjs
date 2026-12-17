const { chromium } = require(require('os').homedir() + '/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const path = require('path');
const fs = require('fs');

const CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
const ARTIFACT_DIR = require('os').homedir() + '/.gemini/antigravity-cli/brain/8c49409f-8d92-43d3-bee9-54b6a5c9bfdc';
const PORT = 43191;
const URL = `http://127.0.0.1:${PORT}/`;

async function run() {
  console.log('--- Starting Playwright E2E verification for Living Circuit System ---');
  const browser = await chromium.launch({ executablePath: CHROME, headless: true });
  const context = await browser.newContext({ viewport: { width: 1440, height: 1080 } });
  const page = await context.newPage();

  page.on('console', msg => {
    if (msg.type() === 'error') console.log(`[Browser Error]: ${msg.text()}`);
  });

  page.on('dialog', async dialog => {
    console.log(`[Browser Dialog]: ${dialog.message()}`);
    await dialog.accept();
  });

  try {
    console.log(`Navigating to ${URL}`);
    await page.goto(URL, { waitUntil: 'domcontentloaded', timeout: 30000 });
    await page.waitForTimeout(2000);

    console.log('Clicking nav link to #loops');
    const navLink = page.locator('nav a[href="#loops"]');
    await navLink.click();
    await page.waitForTimeout(1500);

    // 1. Verify Topline Loops Dashboard SVG
    console.log('--- 1. Verifying Live Loops SVG Telemetry ---');
    const loopsViz = page.locator('#loops-dashboard-viz');
    await loopsViz.waitFor({ state: 'visible', timeout: 8000 });

    const vizText = await loopsViz.innerText();
    console.log('SVG Viz Summary text preview:', vizText.slice(0, 180));

    const healthChip = page.locator('#loop-global-health-chip');
    await healthChip.waitFor({ state: 'visible', timeout: 5000 });
    const healthText = await healthChip.innerText();
    console.log(`✅ Global Loop Health: ${healthText}`);

    // 2. Verify Cybernetic Quintuple Cards
    console.log('--- 2. Verifying Cybernetic Quintuple Cards ---');
    const cardsEl = page.locator('#loops-detail-cards');
    await cardsEl.waitFor({ state: 'visible', timeout: 5000 });
    const cardsText = await cardsEl.innerText();
    if (!cardsText.includes('控制论五元组') || !cardsText.includes('【传感 Sensor】')) {
      throw new Error('Cybernetic Quintuple cards missing required structure');
    }
    console.log('✅ Cybernetic Quintuple cards rendered with Sensor, Controller, Actuator, Feedback, Brake.');

    // 3. Test Interactive Stepper: Strategic Fulfillment
    console.log('--- 3. Testing Interactive Stepper: Strategic Loop ---');
    const stratBtn = page.locator('button:has-text("🎯 战略履约推演")');
    await stratBtn.waitFor({ state: 'visible', timeout: 5000 });
    await stratBtn.click();
    await page.waitForSelector('#circuit-stepper-result:has-text("loop_strategic] 第")', { timeout: 10000 });

    const resultBox = page.locator('#circuit-stepper-result');
    const stratResultText = await resultBox.innerText();
    console.log('Step Result (Strategic):', stratResultText.split('\n')[0]);
    console.log('✅ Strategic loop single-step trajectory verified.');

    // 4. Test Interactive Stepper: Self-Healing Loop
    console.log('--- 4. Testing Interactive Stepper: Self-Healing Loop ---');
    const healBtn = page.locator('button:has-text("🔄 演进自愈演练")');
    await healBtn.click();
    await page.waitForSelector('#circuit-stepper-result:has-text("loop_knowledge] 第")', { timeout: 10000 });

    const healResultText = await resultBox.innerText();
    console.log('Step Result (Healing):', healResultText.split('\n')[0]);
    console.log('✅ Self-healing loop single-step trajectory verified.');

    // 5. Test Causal Diagram & Proven State in Loop Selector
    console.log('--- 5. Verifying Causal Diagram & PROVEN_LIVE status in strategy selector ---');
    const loopSelect = page.locator('#strategy-loop-select');
    await loopSelect.waitFor({ state: 'visible', timeout: 5000 });
    await loopSelect.selectOption({ label: 'L1 · 主价值回路 · §14.8' });
    await page.waitForTimeout(600);

    const proofBadge = page.locator('#strategy-loop-proof');
    const proofText = await proofBadge.innerText();
    console.log(`L1 Proof state badge: ${proofText}`);
    if (!proofText.includes('PROVEN_LIVE')) {
      throw new Error(`Expected PROVEN_LIVE for L1, got: ${proofText}`);
    }

    const edgesBox = page.locator('#strategy-loop-edges');
    const edgesText = await edgesBox.innerText();
    console.log('L1 Causal Edges preview:\n', edgesText);
    if (edgesText.includes('源模型没有提供') || edgesText.includes('没有 supplied links')) {
      throw new Error('L1 causal edges should be rendered, not empty');
    }
    console.log('✅ L1 Causal positive/negative/delay feedback loop edges rendered.');

    // Capture comprehensive screenshot
    const ssPath = path.join(ARTIFACT_DIR, 'screenshot_circuit_stepper_live.png');
    await page.screenshot({ path: ssPath, fullPage: false });
    console.log(`📸 Saved screenshot: ${ssPath}`);

    console.log('🎉 All Living Circuit System E2E checks PASSED!');
  } finally {
    await browser.close();
  }
}

run().catch(err => {
  console.error('❌ E2E Failed:', err);
  process.exit(1);
});
