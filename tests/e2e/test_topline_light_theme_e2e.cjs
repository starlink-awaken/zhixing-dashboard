const { chromium } = require(require('os').homedir() + '/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const assert = require('assert/strict');

(async () => {
  console.log('🚀 Starting Topline Light Theme & Visual Consistency E2E Test...');
  const browser = await chromium.launch({
    headless: true,
    executablePath: '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'
  });
  const context = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  const page = await context.newPage();

  const url = 'http://127.0.0.1:43191/';
  console.log(`🌐 Navigating to ${url}...`);
  await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 15000 });
  await page.waitForTimeout(1000);

  // 1. 验证 #sovereign-posture-bar 存在并可见
  console.log('🔍 Checking #sovereign-posture-bar...');
  const postureBar = await page.$('#sovereign-posture-bar');
  assert(postureBar, '#sovereign-posture-bar must exist');
  assert(await postureBar.isVisible(), '#sovereign-posture-bar must be visible');

  // 2. 验证计算样式：严禁深黑背景 #0f172a 或 rgb(15, 23, 42)
  const postureStyles = await page.evaluate(() => {
    const el = document.getElementById('sovereign-posture-bar');
    const cs = window.getComputedStyle(el);
    const badge = el.querySelector('.posture-badge');
    const badgeCs = badge ? window.getComputedStyle(badge) : null;
    const pill = el.querySelector('.sentinel-pill');
    const pillCs = pill ? window.getComputedStyle(pill) : null;
    const btn = el.querySelector('.plane-pill-btn');
    const btnCs = btn ? window.getComputedStyle(btn) : null;
    return {
      bg: cs.backgroundColor,
      border: cs.borderColor,
      color: cs.color,
      badgeColor: badgeCs ? badgeCs.color : null,
      pillBg: pillCs ? pillCs.backgroundColor : null,
      pillBorder: pillCs ? pillCs.borderColor : null,
      btnBg: btnCs ? btnCs.backgroundColor : null,
      height: el.getBoundingClientRect().height
    };
  });

  console.log('📊 Posture Bar Computed Styles:', postureStyles);
  // 背景不能是深暗黑底 rgb(15, 23, 42)
  assert(!postureStyles.bg.includes('15, 23, 42'), `Background must not be dark #0f172a, got ${postureStyles.bg}`);
  // 必须是白色或高明度浅色系
  assert(postureStyles.bg.includes('255, 255, 255') || postureStyles.bg.includes('rgba(0, 0, 0, 0)') || postureStyles.bg.includes('237, 242, 246'), `Background must be light surface, got ${postureStyles.bg}`);
  // 高度应紧凑（<= 100px）
  assert(postureStyles.height <= 100, `Posture bar height should be compact (<=100px), got ${postureStyles.height}`);

  // 3. 验证 #next 板块中的 .next-quick-nav-bar 浅色样式
  console.log('🔍 Checking #next .next-quick-nav-bar...');
  const nextNavStyles = await page.evaluate(() => {
    const el = document.querySelector('.next-quick-nav-bar');
    if (!el) return null;
    const cs = window.getComputedStyle(el);
    return {
      bg: cs.backgroundColor,
      color: cs.color
    };
  });
  if (nextNavStyles) {
    console.log('📊 Next Quick Nav Bar Styles:', nextNavStyles);
    assert(!nextNavStyles.bg.includes('15, 23, 42'), `.next-quick-nav-bar must not be dark, got ${nextNavStyles.bg}`);
  }

  // 4. 验证中枢工作台首屏预算（workbench search y + height < 900）
  console.log('🔍 Checking #workbench search box screen budget...');
  const workbenchNav = await page.$('nav a[href="#workbench"]');
  if (workbenchNav) {
    await workbenchNav.click();
    await page.waitForSelector('#workbench.active', { timeout: 5000 });
    const searchBox = await page.$('#workbench-search');
    assert(searchBox, '#workbench-search must exist');
    const rect = await searchBox.boundingBox();
    console.log(`📐 Workbench search box y=${rect.y}, height=${rect.height}, bottom=${rect.y + rect.height}`);
    assert(rect.y + rect.height < 900, `Workbench search box bottom must be < 900, got ${rect.y + rect.height}`);
  }

  // 5. 验证移动端 390px 零横向溢出
  console.log('📱 Checking mobile 390px viewport...');
  await page.setViewportSize({ width: 390, height: 844 });
  await page.waitForTimeout(500);
  const overflow = await page.evaluate(() => {
    return {
      scrollWidth: document.documentElement.scrollWidth,
      clientWidth: document.documentElement.clientWidth,
      bodyScrollWidth: document.body.scrollWidth,
      bodyClientWidth: document.body.clientWidth
    };
  });
  console.log('📐 Mobile Viewport Metrics:', overflow);
  assert(overflow.scrollWidth <= overflow.clientWidth + 2, `No horizontal overflow on mobile 390px! scrollWidth=${overflow.scrollWidth}, clientWidth=${overflow.clientWidth}`);

  // 截图留存证据
  await page.screenshot({ path: 'screenshot_topline_light_fixed.png', fullPage: false });
  console.log('📸 Saved screenshot_topline_light_fixed.png');

  await browser.close();
  console.log('🎉 ALL Topline Light Theme E2E tests PASSED 100%!');
})().catch(err => {
  console.error('❌ Test failed:', err);
  process.exit(1);
});
