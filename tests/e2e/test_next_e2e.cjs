const { chromium } = require(require('os').homedir() + '/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const assert = require('assert/strict');
const CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';

(async () => {
  console.log('--- Starting Next Legal Action Hub (#next) E2E Test ---');
  const browser = await chromium.launch({ executablePath: CHROME, headless: true });
  const page = await browser.newPage();
  
  // 1. Visit live dashboard at #next
  console.log('Navigating to http://127.0.0.1:43191/#next...');
  await page.goto('http://127.0.0.1:43191/#next', { waitUntil: 'domcontentloaded' });
  await page.waitForTimeout(1000);

  // 2. Verify section presence and active state
  const nextSec = await page.$('#next');
  assert.ok(nextSec, 'Section #next must exist in DOM');
  const isActive = await page.$eval('#next', el => el.classList.contains('active'));
  assert.ok(isActive, 'Section #next must be active when hash is #next');

  // 3. Verify Subsystem 5: Penetration quick navigation bar
  console.log('Verifying Penetration Bar...');
  const penBar = await page.$('#next-penetration-bar');
  assert.ok(penBar, 'Penetration bar container must exist');
  const penBtns = await page.$$('#next-penetration-bar .next-nav-btn');
  console.log(`Found ${penBtns.length} penetration buttons.`);
  assert.equal(penBtns.length, 6, 'Should render exactly 6 penetration navigation buttons');

  // 4. Verify Subsystem 1: Horizon Funnel
  console.log('Verifying Horizon Funnel...');
  const funnel = await page.$('#next-horizon-funnel');
  assert.ok(funnel, 'Horizon funnel container must exist');
  
  const statBoxes = await page.$$('#next-horizon-funnel .next-stat-box');
  console.log(`Found ${statBoxes.length} stat boxes.`);
  assert.equal(statBoxes.length, 5, 'Should render 5 stat boxes (Total, Done, Active, Blocked, Candidate)');

  const totalNum = await page.$eval('#next-horizon-funnel .next-stat-num', el => el.textContent.trim());
  console.log('Total BETs:', totalNum);
  assert.equal(totalNum, '403', 'Total BETs must be 403');

  const tiers = await page.$$('#next-horizon-funnel .next-tier-card');
  console.log(`Found ${tiers.length} horizon tiers.`);
  assert.equal(tiers.length, 3, 'Should render 3 Horizon tiers (H1, H2, H3)');

  // 5. Verify Subsystem 2: Unblocking DAG
  console.log('Verifying Unblocking DAG...');
  const unblockingSec = await page.$('#next-unblocking-dag');
  assert.ok(unblockingSec, 'Unblocking DAG container must exist');

  const dagSvg = await page.$('.next-dag-svg');
  assert.ok(dagSvg, 'Unblocking DAG SVG must be rendered');

  const unblockCards = await page.$$('#next-unblocking-dag .next-unblock-card');
  console.log(`Found ${unblockCards.length} unblock cards.`);
  assert.equal(unblockCards.length, 2, 'Should render 2 unblocking action cards for blocked bets');

  const unblockCardText = await page.textContent('#next-unblocking-dag');
  assert.ok(unblockCardText.includes('BET-Y1Q4-T6-23'), 'Must contain BET-Y1Q4-T6-23');
  assert.ok(unblockCardText.includes('BET-Y1Q4-T6-24'), 'Must contain BET-Y1Q4-T6-24');
  assert.ok(unblockCardText.includes('AXIOM-04'), 'Must mention AXIOM-04');
  assert.ok(unblockCardText.includes('AXIOM-01'), 'Must mention AXIOM-01');

  // 6. Verify Subsystem 3: Action Sequencing Matrix
  console.log('Verifying Action Matrix...');
  const matrixSec = await page.$('#next-action-matrix');
  assert.ok(matrixSec, 'Action matrix container must exist');

  let actionCards = await page.$$('#next-action-matrix .next-action-card');
  console.log(`Found ${actionCards.length} action cards initially.`);
  assert.equal(actionCards.length, 6, 'Should render 6 action cards for ACT-01 to ACT-06');

  // Test filter: click '意志面'
  console.log('Testing filter by plane...');
  const mandateFilterBtn = await page.$('button.next-filter-chip:has-text("意志面")');
  if (mandateFilterBtn) {
    await mandateFilterBtn.click();
    await page.waitForTimeout(300);
    const filteredCards = await page.$$('#next-action-matrix .next-action-card');
    console.log(`Filtered to 意志面: ${filteredCards.length} cards.`);
    assert.equal(filteredCards.length, 1, 'Should filter to 1 card for 意志面 (ACT-01)');
    
    // Reset to ALL
    const allFilterBtn = await page.$('button.next-filter-chip:has-text("全部行动")');
    await allFilterBtn.click();
    await page.waitForTimeout(300);
  }

  // 7. Verify Subsystem 4: Roadmap Timeline
  console.log('Verifying Roadmap Timeline...');
  const timelineSec = await page.$('#next-roadmap-timeline');
  assert.ok(timelineSec, 'Roadmap timeline container must exist');

  const timelineNodes = await page.$$('#next-roadmap-timeline .next-timeline-node');
  console.log(`Found ${timelineNodes.length} roadmap milestone nodes.`);
  assert.ok(timelineNodes.length >= 8, 'Should render at least 8 milestones (G0 to G8)');

  // 8. Verify Legacy Compatible DOM Elements
  console.log('Verifying legacy compatibility DOM elements...');
  const legacyActions = await page.$('#actions');
  assert.ok(legacyActions, '#actions must remain in DOM');

  const proposalLink = await page.$('#proposal-link');
  assert.ok(proposalLink, '#proposal-link must remain in DOM');

  const envelopeLink = await page.$('#envelope-link');
  assert.ok(envelopeLink, '#envelope-link must remain in DOM');

  const envelopeHash = await page.$('#envelope-hash');
  assert.ok(envelopeHash, '#envelope-hash must remain in DOM');

  // 9. Mobile 390px Viewport Zero Horizontal Overflow Check
  console.log('Testing 390px mobile viewport for zero horizontal overflow...');
  await page.setViewportSize({ width: 390, height: 844 });
  await page.waitForTimeout(600);

  const scrollWidth = await page.evaluate(() => document.documentElement.scrollWidth);
  const clientWidth = await page.evaluate(() => document.documentElement.clientWidth);
  console.log(`Viewport 390px check: scrollWidth=${scrollWidth}, clientWidth=${clientWidth}`);
  assert.ok(scrollWidth <= 390, `Page scrollWidth (${scrollWidth}px) must not exceed viewport width (390px)`);

  // Take screenshot for visual evidence
  await page.screenshot({ path: require('os').homedir() + '/.local/share/zhixing-dashboard/next-hub-390px.png', fullPage: false });
  console.log('Mobile screenshot saved to next-hub-390px.png');

  await browser.close();
  console.log('=== All 9 Next Legal Action Hub checks passed successfully! ===');
})();
