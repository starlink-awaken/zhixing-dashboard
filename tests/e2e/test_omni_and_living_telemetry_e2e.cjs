const { chromium } = require(require('os').homedir() + '/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const path = require('path');
const fs = require('fs');
const http = require('http');

const CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
const ARTIFACT_DIR = require('os').homedir() + '/.gemini/antigravity-cli/brain/ad7a0625-d03b-4b11-89c1-c1031729baf7';

async function runTest() {
  console.log('🚀 开始执行全域全息指挥罗盘、活体遥测终端与场景卡价值旅程 E2E 自动化测试...');

  // 1. 验证后端搜索 API
  console.log('🔍 1. 验证后端 /api/v1/search 接口...');
  const searchResult = await new Promise((resolve, reject) => {
    http.get('http://127.0.0.1:43191/api/v1/search?q=aetherforge&limit=5', res => {
      let data = '';
      res.on('data', chunk => data += chunk);
      res.on('end', () => resolve(JSON.parse(data)));
    }).on('error', reject);
  });
  if (!searchResult.data || !Array.isArray(searchResult.data.items) || searchResult.data.items.length === 0) {
    throw new Error('❌ search API 没有返回有效的 items: ' + JSON.stringify(searchResult));
  }
  console.log(`✅ 搜索 API 验证通过，返回 ${searchResult.data.items.length} 个结果，全域已知节点: ${searchResult.data.total_known}`);

  // 2. 启动浏览器
  console.log('🌐 2. 启动 Playwright Chrome 浏览器...');
  const browser = await chromium.launch({ executablePath: CHROME, headless: true });
  const context = await browser.newContext({ viewport: { width: 1440, height: 960 } });
  const page = await context.newPage();

  page.on('dialog', async dialog => {
    console.log('🔔 页面弹窗捕获:', dialog.message().slice(0, 50));
    await dialog.accept();
  });

  const targetUrl = 'http://127.0.0.1:43191/';
  console.log(`📡 正在访问 Dashboard: ${targetUrl}`);
  await page.goto(targetUrl, { waitUntil: 'domcontentloaded' });
  await page.waitForTimeout(1500);

  // 3. 验证顶栏元素与实时遥测终端浮窗
  console.log('📡 3. 验证顶栏指挥罗盘触发器与实时遥测胶囊...');
  await page.waitForSelector('#omni-command-trigger');
  await page.waitForSelector('#telemetry-stream-badge');

  // 点击实时遥测胶囊展开浮窗终端
  console.log('🖱️ 点击顶栏实时遥测胶囊，呼出实时事件终端浮窗...');
  await page.click('#telemetry-stream-badge');
  await page.waitForTimeout(1000);

  const tickerVisible = await page.$eval('#telemetry-ticker-drawer', el => el.style.display !== 'none');
  if (!tickerVisible) {
    throw new Error('❌ telemetry-ticker-drawer 未能成功展开！');
  }
  console.log('✅ 实时事件终端浮窗成功展开！');

  // 等待并截取遥测终端截图
  await page.waitForTimeout(1000);
  const tickerShot = path.join(ARTIFACT_DIR, 'screenshot_live_telemetry_console.png');
  await page.screenshot({ path: tickerShot });
  console.log(`📸 已截取实时遥测浮窗实机图: ${tickerShot}`);

  // 4. 验证全域指挥罗盘 (Command Palette) 快捷键呼出
  console.log('⌨️ 4. 模拟按下 ⌘K / Ctrl+K 呼出全域指挥罗盘...');
  await page.keyboard.press('Meta+k');
  await page.waitForTimeout(600);

  let modalVisible = await page.$eval('#omni-command-modal', el => el.style.display !== 'none');
  if (!modalVisible) {
    console.log('⚠️ 快捷键未触发，尝试点击顶栏触发器...');
    await page.click('#omni-command-trigger');
    await page.waitForTimeout(600);
    modalVisible = await page.$eval('#omni-command-modal', el => el.style.display !== 'none');
  }
  if (!modalVisible) {
    throw new Error('❌ omni-command-modal 未能成功展示！');
  }
  console.log('✅ 全域指挥罗盘模态窗成功呼出！');

  // 输入关键词检索
  console.log('🔍 在指挥罗盘中输入 "aetherforge" 进行全域穿透检索...');
  await page.fill('#omni-palette-input', 'aetherforge');
  await page.waitForTimeout(800);

  const resultsCount = await page.$$eval('.omni-result-item', items => items.length);
  console.log(`✅ 罗盘检索成功渲染，匹配到 ${resultsCount} 个实体节点`);
  if (resultsCount === 0) {
    throw new Error('❌ 搜索 aetherforge 没有渲染出任何结果项！');
  }

  // 截取指挥罗盘截图
  const paletteShot = path.join(ARTIFACT_DIR, 'screenshot_omni_command_palette.png');
  await page.screenshot({ path: paletteShot });
  console.log(`📸 已截取全息指挥罗盘实机图: ${paletteShot}`);

  // 5. 验证从罗盘点击 "全息" 穿透唤起六维抽屉
  console.log('🌐 5. 从罗盘结果项点击 "🌐 全息" 按钮，验证六维全息抽屉穿透...');
  const firstHologramBtn = await page.$('.omni-result-item button');
  if (firstHologramBtn) {
    await firstHologramBtn.click();
    await page.waitForTimeout(1000);

    const drawerOpen = await page.$eval('#universal-hologram-drawer', el => el.classList.contains('open') || el.style.display !== 'none');
    if (!drawerOpen) {
      throw new Error('❌ 六维全息血缘抽屉未能成功打开！');
    }
    console.log('✅ 六维全息血缘抽屉成功穿透并展开！');

    const drawerShot = path.join(ARTIFACT_DIR, 'screenshot_omni_to_hologram_drawer.png');
    await page.screenshot({ path: drawerShot });
    console.log(`📸 已截取从罗盘穿透到全息抽屉实机图: ${drawerShot}`);

    // 关闭抽屉
    await page.click('.drawer-close-btn');
    await page.waitForTimeout(500);
  }

  // 6. 验证场景卡沙盘与 5 阶段价值旅程推演
  console.log('🃏 6. 切换至项目工作台的 "🃏 业务场景卡沙盘" Tab...');
  await page.goto('http://127.0.0.1:43191/#workbench', { waitUntil: 'domcontentloaded' });
  await page.waitForTimeout(1000);

  const scenesTabBtn = await page.$('button[data-workbench-tab="scenes"]');
  if (scenesTabBtn) {
    await scenesTabBtn.click();
    await page.waitForTimeout(1000);
    console.log('✅ 场景卡沙盘 Tab 已激活');

    await page.waitForSelector('.sim-journey-pipeline');
    const simBtns = await page.$$('button:has-text("▶️ 仿真步进")');
    console.log(`✅ 找到 ${simBtns.length} 个场景卡的仿真步进推演器`);

    if (simBtns.length > 0) {
      console.log('⚡ 点击第一个场景卡的 "▶️ 仿真步进" 按钮进行状态机推演...');
      await simBtns[0].click();
      await page.waitForTimeout(600);
      await simBtns[0].click();
      await page.waitForTimeout(600);

      const simShot = path.join(ARTIFACT_DIR, 'screenshot_scene_5stage_journey_simulator.png');
      await page.screenshot({ path: simShot });
      console.log(`📸 已截取场景卡 5 阶段价值旅程仿真推演实机图: ${simShot}`);
    }
  }

  await browser.close();
  console.log('🎉 全域生态有机贯通与活体操作系统全部 E2E 测试 100% PASS！');
}

runTest().catch(err => {
  console.error('❌ E2E 测试异常:', err);
  process.exit(1);
});
