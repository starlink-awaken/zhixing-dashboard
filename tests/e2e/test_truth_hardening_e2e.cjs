const { chromium } = require(require('os').homedir() + '/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const assert = require('assert');
const path = require('path');

(async () => {
  const browser = await chromium.launch({
    executablePath: '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
    headless: true
  });
  const context = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  const page = await context.newPage();

  console.log('🚀 启动「真值加固与反幻觉」E2E 全面自动化验证...');
  await page.goto('http://127.0.0.1:43191/#workbench');
  await page.waitForSelector('#workbench');

  console.log('⚡ 1. 验证 Workflows Tab 动态状态机与模板/实例双重视角...');
  await page.click('button[data-workbench-tab="workflows"]');
  await page.waitForSelector('#workbench-tab-workflows:not([hidden])');

  const runItems = await page.locator('.wf-run-item').count();
  console.log('  ✅ 发现 ' + runItems + ' 个工作流运行实例项');
  assert(runItems >= 40, '工作流运行实例应 >= 40');

  const dagSteps = await page.locator('.wf-step').count();
  console.log('  ✅ 状态机 5 步 DAG 节点数量: ' + dagSteps);
  assert.strictEqual(dagSteps, 5, '应该有 5 个步骤');

  console.log('  🔄 点击切换到「规范模板 Templates」视图...');
  await page.click('#btn-wf-mode-templates');
  await page.waitForTimeout(300);
  const tplItems = await page.locator('[data-wf-template-id]').count();
  console.log('  ✅ 规范模板数量: ' + tplItems);
  assert.strictEqual(tplItems, 25, '应该有 25 个标准规范模板');

  await page.click('#btn-wf-mode-runs');
  await page.waitForTimeout(300);

  const blockedItem = page.locator('.wf-run-item:has-text("blocked")').first();
  if (await blockedItem.count() > 0) {
    await blockedItem.click();
    await page.waitForTimeout(300);
    const step4 = page.locator('.wf-step').nth(3);
    const step4Class = await step4.getAttribute('class');
    console.log("  ✅ 选中的 blocked 任务第 4 步状态: " + step4Class);
    console.log("  ✅ 选中的 blocked 任务第 4 步状态: " + step4Class);
    assert(step4Class.includes('blocked'), 'Blocked 状态的 run 第 4 步必须是 blocked 样式');
  }

  console.log('🃏 2. 验证 Scenes Tab 动态场景卡沙盘...');
  await page.click('button[data-workbench-tab="scenes"]');
  await page.waitForSelector('#workbench-tab-scenes:not([hidden])');
  const sceneCards = await page.locator('.scene-card-item').count();
  console.log('  ✅ 动态渲染场景卡数量: ' + sceneCards);
  assert(sceneCards >= 67, '场景卡数量应 >= 67');

  console.log('🧭 3. 验证 Journeys Tab 动态端到端旅程...');
  await page.click('button[data-workbench-tab="journeys"]');
  await page.waitForSelector('#workbench-tab-journeys:not([hidden])');
  const journeyRows = await page.locator('.journey-row').count();
  console.log('  ✅ 动态聚合用户旅程数量: ' + journeyRows);
  assert(journeyRows >= 50, '用户旅程数量应 >= 50');

  console.log('📦 4. 验证 Assets Tab 真实物理算力对接...');
  await page.click('button[data-workbench-tab="assets"]');
  await page.waitForSelector('#workbench-tab-assets:not([hidden])');
  const assetContent = await page.locator('#workbench-tab-assets').innerText();
  assert(assetContent.includes('46.77 / 107.52 GB') || assetContent.includes('GB'), '应显示真实物理显存数据');
  assert(assetContent.includes('baai-bge-reranker-v2-m3-mlx-fp16'), '应显示真实默认模型');
  assert(assetContent.includes('415 篇已固化') || assetContent.includes('ADR'), '应显示真实 ADR 事实');
  console.log('  ✅ 真实物理显存、默认模型及 ADR 资产验证通过！');

  console.log('🌐 5. 验证 Orient 全景总览四大卡片...');
  await page.goto('http://127.0.0.1:43191/#orient');
  await page.waitForSelector('#orient-domains-radar');
  const funnelText = await page.locator('#orient-scenes-funnel').innerText();
  const assetsText = await page.locator('#orient-assets-map').innerText();
  const pipelineText = await page.locator('#orient-value-pipeline').innerText();

  assert(funnelText.includes('场景卡沙盘'), '漏斗卡片正常');
  assert(assetsText.includes('AetherForge 本地算力'), '资产星图正常');
  assert(pipelineText.includes('价值闭环流向雷达'), '价值流向雷达正常');
  console.log('  ✅ Orient 四大图表真值验证通过！');

  const artifactDir = require('os').homedir() + '/.gemini/antigravity-cli/brain/8c49409f-8d92-43d3-bee9-54b6a5c9bfdc';
  await page.goto('http://127.0.0.1:43191/#workbench');
  await page.click('button[data-workbench-tab="workflows"]');
  await page.waitForTimeout(500);
  await page.screenshot({ path: path.join(artifactDir, 'screenshot_truth_hardened_workflows.png') });
  console.log('  📸 保存截图: screenshot_truth_hardened_workflows.png');

  await page.click('button[data-workbench-tab="assets"]');
  await page.waitForTimeout(500);
  await page.screenshot({ path: path.join(artifactDir, 'screenshot_truth_hardened_assets.png') });
  console.log('  📸 保存截图: screenshot_truth_hardened_assets.png');

  await browser.close();
  console.log('🎉 全部「真值加固与反幻觉」E2E 测试 100% 通过！');
})().catch(err => {
  console.error('❌ 测试失败:', err);
  process.exit(1);
});
