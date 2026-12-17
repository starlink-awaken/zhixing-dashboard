const { chromium } = require(require('os').homedir() + '/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const assert = require('assert/strict');
const CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';

(async () => {
  console.log('--- Starting Archify-Enhanced Panoramic Architecture Map E2E Test ---');
  const browser = await chromium.launch({ executablePath: CHROME, headless: true });
  const page = await browser.newPage();
  
  // 1. Visit live dashboard at #arch
  await page.goto('http://127.0.0.1:43191/#arch', { waitUntil: 'domcontentloaded' });
  await page.waitForTimeout(1000);

  // 2. Verify base container & title
  const container = await page.$('#panoramic-architecture-container');
  assert.ok(container, 'Panoramic architecture container must exist in DOM');

  const title = await page.textContent('.panoramic-title h2');
  console.log('Title found:', title);
  assert.ok(title.includes('系统全景架构大图'), 'Title text must match');

  // 3. Verify Topology SVG & 8 Sovereign Planes
  const svg = await page.$('.panoramic-svg');
  assert.ok(svg, 'Panoramic SVG must be rendered in topology mode');
  
  const planeNodes = await page.$$('.plane-card-node');
  console.log(`Rendered ${planeNodes.length} sovereign plane card nodes in SVG.`);
  assert.ok(planeNodes.length >= 8, 'Should render 8 or 9 sovereign holographic planes in topology view');

  const wires = await page.$$('.wire-group');
  console.log(`Rendered ${wires.length} cross-plane causal wires in SVG.`);
  assert.ok(wires.length >= 10, 'Should render at least 10 cross-plane causal wires');

  // 4. Test Archify Preset Switching (Classic -> Blueprint -> Signal Flow)
  console.log('Testing Archify Visual Presets...');
  const presetSelect = await page.$('#panoramic-preset-select');
  assert.ok(presetSelect, 'Preset selector must exist');
  
  await page.selectOption('#panoramic-preset-select', 'blueprint');
  await page.waitForTimeout(300);
  let viewportClass = await page.$eval('#panoramic-viewport', el => el.className);
  assert.ok(viewportClass.includes('blueprint'), 'Viewport must apply blueprint preset');

  await page.selectOption('#panoramic-preset-select', 'signal-flow');
  await page.waitForTimeout(300);
  viewportClass = await page.$eval('#panoramic-viewport', el => el.className);
  assert.ok(viewportClass.includes('signal-flow'), 'Viewport must apply signal-flow preset');

  await page.selectOption('#panoramic-preset-select', 'classic');
  await page.waitForTimeout(200);

  // 5. Test Reach Inspection (Upstream / Downstream)
  console.log('Testing Archify Reach Inspection across 8 Planes...');
  // Click delivery plane
  const deliveryNode = await page.$('.plane-card-node[data-plane="delivery"]');
  assert.ok(deliveryNode, 'Delivery node must exist');
  await deliveryNode.click();
  await page.waitForTimeout(300);

  // Select upstream reach
  await page.selectOption('#panoramic-reach-select', 'upstream');
  await page.waitForTimeout(300);
  console.log('Upstream reach filter applied.');

  // 6. Test Live Sovereign Control Loops & Pipeline Console
  console.log('Testing Live Sovereign Control Loops & Pipeline Console...');
  const pipelineTab = await page.$('button.panoramic-tab-btn[data-mode="pipeline"]');
  assert.ok(pipelineTab, 'Pipeline tab must exist');
  await pipelineTab.click();
  await page.waitForTimeout(300);

  // Verify Four Live Loops Tabs
  const loopTabs = await page.$$('.panoramic-loop-tabs > div');
  console.log(`Rendered ${loopTabs.length} live sovereign control loop tabs.`);
  assert.equal(loopTabs.length, 4, 'Should render exactly 4 live control loop tabs');

  // Verify Holographic Pipeline Stage Cards
  const pipelineCards = await page.$$('#panoramic-canvas-content article.card');
  console.log(`Rendered ${pipelineCards.length} pipeline stage cards.`);
  assert.ok(pipelineCards.length >= 8, 'Should render at least 8 holographic value loop pipeline stages');

  // Test Switch Loop Tab to Meta-Law Breaker Loop
  console.log('Testing switching to Meta-Law Breaker Loop...');
  await page.evaluate(() => window.panoramicSelectLoop('loop_breaker'));
  await page.waitForTimeout(300);

  // Test Story Step Button
  const playToggleBtn = await page.$('#story-play-toggle');
  assert.ok(playToggleBtn, 'Story play toggle button must exist');
  console.log('Story play button found:', await playToggleBtn.textContent());

  // 7. Test Legend View
  console.log('Testing Legend View Mode across 8 Planes...');
  const legendTab = await page.$('button.panoramic-tab-btn[data-mode="legend"]');
  assert.ok(legendTab, 'Legend tab must exist');
  await legendTab.click();
  await page.waitForTimeout(300);

  const legendCards = await page.$$('#panoramic-canvas-content .card');
  console.log(`Rendered ${legendCards.length} element schema cards in legend view.`);
  assert.ok(legendCards.length >= 16, 'Should render at least 16 schema model legend cards across 8 planes');

  // 8. Test Share Card Export
  console.log('Testing 1200x630 Share Card Export...');
  const exportBtn = await page.$('#panoramic-export-card');
  assert.ok(exportBtn, 'Share Card export button must exist');
  // Trigger click without throwing
  await exportBtn.click();
  console.log('Share card export triggered successfully.');

  // 9. Test Mobile 390px Viewport (Zero Horizontal Page Overflow)
  console.log('Testing 390px Mobile Viewport...');
  await page.setViewportSize({ width: 390, height: 844 });
  await page.waitForTimeout(500);

  const overflow = await page.evaluate(() => {
    return document.documentElement.scrollWidth > document.documentElement.clientWidth + 1;
  });
  console.log('Mobile 390px document-level horizontal overflow:', overflow);
  assert.strictEqual(overflow, false, '390px viewport must have zero document-level horizontal overflow');

  await browser.close();
  console.log('✅ ALL 8-PLANE & LIVE CONTROL LOOPS E2E CHECKS PASSED!');
})();
