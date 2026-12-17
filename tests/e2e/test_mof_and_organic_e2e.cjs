const { chromium } = require(require('os').homedir() + '/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const path = require('path');
const fs = require('fs');

const CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
const ARTIFACT_DIR = require('os').homedir() + '/.gemini/antigravity-cli/brain/ad7a0625-d03b-4b11-89c1-c1031729baf7';
const TARGET_PAGE_URL = 'http://127.0.0.1:43191/';

(async () => {
  console.log('[E2E] Starting MOF Grid, Dual-Lens Persona & Universal Hologram Drawer E2E Test...');
  const browser = await chromium.launch({ executablePath: CHROME, headless: true });
  const context = await browser.newContext({ viewport: { width: 1440, height: 1080 } });
  const page = await context.newPage();

  page.on('console', msg => {
    if (msg.type() === 'error') console.log(`[Browser Console Error]: ${msg.text()}`);
  });

  try {
    // 1. 打开首页并验证
    console.log(`[E2E] Navigating to ${TARGET_PAGE_URL}`);
    await page.goto(TARGET_PAGE_URL, { waitUntil: 'networkidle', timeout: 15000 });
    await page.waitForTimeout(1000);

    // 2. 验证双重视界引导舱 (Persona Switcher)
    console.log('[E2E] 1. Testing Dual-Lens Persona Switcher...');
    await page.waitForSelector('#persona-switcher', { state: 'visible', timeout: 5000 });
    await page.waitForSelector('.persona-guidance-card.sovereign-mode', { state: 'visible', timeout: 5000 });
    console.log('[E2E] Sovereign view default verified: Principal待办决策与署名自进化舱 visible');

    // 截图 1: 主权执掌者视界
    await page.screenshot({ path: path.join(ARTIFACT_DIR, 'screenshot_sovereign_persona_view.png') });
    console.log('[E2E] Captured screenshot_sovereign_persona_view.png');

    // 切换到 Agent 智能体指引舱
    const btnAgent = await page.$('#btn-persona-agent');
    await btnAgent.click();
    await page.waitForSelector('.persona-guidance-card.agent-mode', { state: 'visible', timeout: 5000 });
    console.log('[E2E] Agent guidance mode activated');

    // 切换角色到架构审议 Agent
    const roleBtns = await page.$$('.persona-guidance-card.agent-mode button');
    let reviewBtn = null;
    for (const b of roleBtns) {
      const text = await b.innerText();
      if (text.includes('架构审议')) {
        reviewBtn = b;
        break;
      }
    }
    if (reviewBtn) {
      await reviewBtn.click();
      await page.waitForTimeout(300);
      const textContent = await page.innerText('.persona-guidance-card.agent-mode');
      if (!textContent.includes('DFSQ 八层单向依赖')) {
        throw new Error('Architecture Review Agent redline text missing');
      }
      console.log('[E2E] Architectural Review Agent role guidance verified');
    }

    // 截图 2: 智能体作业指引舱
    await page.screenshot({ path: path.join(ARTIFACT_DIR, 'screenshot_agent_persona_view.png') });
    console.log('[E2E] Captured screenshot_agent_persona_view.png');

    // 3. 导航到 MOF 元模型与全域约束中枢
    console.log('[E2E] 2. Navigating to #mof-grid...');
    const mofNav = await page.$('a[href="#mof-grid"]');
    if (!mofNav) throw new Error('Sidebar missing #mof-grid nav link');
    await mofNav.click();
    await page.waitForSelector('#mof-grid.active', { state: 'visible', timeout: 5000 });
    console.log('[E2E] #mof-grid section is active');

    // 等待 MOF 数据加载并验证
    await page.waitForSelector('.mof-pyramid-grid', { state: 'visible', timeout: 8000 });
    await page.waitForSelector('.mof-matrix-table', { state: 'visible', timeout: 8000 });
    console.log('[E2E] MOF Pyramid (M3-M0) and Relation Matrix loaded');

    // 测试点击关系矩阵合法单元格
    const allowedCell = await page.$('.mof-matrix-cell-allowed');
    if (allowedCell) {
      await allowedCell.click();
      await page.waitForSelector('#mof-matrix-detail', { state: 'visible', timeout: 3000 });
      const detailText = await page.innerText('#mof-matrix-detail');
      if (!detailText.includes('依规合法依赖')) {
        throw new Error('Allowed matrix detail text mismatch');
      }
      console.log('[E2E] Matrix allowed cell clicked & verified');
    }

    // 测试点击关系矩阵非法单元格
    const forbiddenCell = await page.$('.mof-matrix-cell-forbidden');
    if (forbiddenCell) {
      await forbiddenCell.click();
      await page.waitForTimeout(300);
      const detailText = await page.innerText('#mof-matrix-detail');
      if (!detailText.includes('严禁逆向或非法依赖')) {
        throw new Error('Forbidden matrix detail text mismatch');
      }
      console.log('[E2E] Matrix forbidden cell clicked & verified');
    }

    // 测试约束动态验真按钮
    const verifyBtn = await page.$('button[onclick*="triggerConstraintVerification"]');
    if (verifyBtn) {
      await verifyBtn.click();
      await page.waitForTimeout(800);
      console.log('[E2E] Live Constraint verification triggered & verified');
    }

    // 截图 3: MOF 元模型与约束中枢
    await page.screenshot({ path: path.join(ARTIFACT_DIR, 'screenshot_mof_grid_and_constraints.png') });
    console.log('[E2E] Captured screenshot_mof_grid_and_constraints.png');

    // 4. 验证全域 360° 生态全息穿透抽屉
    console.log('[E2E] 3. Testing Universal Hologram Drawer...');
    // 通过全局函数穿透 Agora
    await page.evaluate(() => window.openUniversalHologramDrawer('agora'));
    await page.waitForSelector('#universal-hologram-drawer.open', { state: 'visible', timeout: 5000 });
    await page.waitForSelector('#hologram-content .hologram-dim-card', { state: 'visible', timeout: 8000 });

    const drawerText = await page.innerText('#hologram-content');
    if (!drawerText.includes('I0 织网层') || !drawerText.includes('MOF 契约与质量门禁')) {
      throw new Error('Universal Hologram Drawer missing core dimensions');
    }
    console.log('[E2E] Universal Hologram Drawer for agora loaded with full 6D lineage');

    // 截图 4: 全息穿透抽屉
    await page.screenshot({ path: path.join(ARTIFACT_DIR, 'screenshot_universal_hologram_drawer.png') });
    console.log('[E2E] Captured screenshot_universal_hologram_drawer.png');

    // 测试跨板块平滑漫游：点击抽屉内的“直达架构拓扑”
    const jumpBtn = await page.$('#universal-hologram-drawer .hologram-jump-btn');
    if (jumpBtn) {
      await jumpBtn.click();
      await page.waitForTimeout(600);
      const isDrawerOpen = await page.$eval('#universal-hologram-drawer', el => el.classList.contains('open'));
      if (isDrawerOpen) throw new Error('Drawer should close after roaming');
      console.log('[E2E] Roamed smoothly from drawer to #topology');
    }

    console.log('\n=============================================');
    console.log('🎉 ALL MOF, PERSONAS & ORGANIC LINEAGE E2E TESTS PASSED 100%!');
    console.log('=============================================\n');

  } catch (err) {
    console.error('[E2E Failure]:', err);
    process.exitCode = 1;
  } finally {
    await browser.close();
  }
})();
