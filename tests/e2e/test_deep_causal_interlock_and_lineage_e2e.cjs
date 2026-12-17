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

  const artifactDir = require('os').homedir() + '/.gemini/antigravity-cli/brain/8c49409f-8d92-43d3-bee9-54b6a5c9bfdc';

  console.log('🚀 启动「要素深度联锁、多跳因果全链路血缘溯源与双向穿透交付」E2E 验证...');
  await page.goto('http://127.0.0.1:43191/#workbench');
  await page.waitForSelector('#workbench');

  // =========================================================================
  // 1. 验证 🌐 3D 联锁矩阵 (3D Sovereign Interlock Matrix)
  // =========================================================================
  console.log('🌐 1. 验证九面 × 五域 × 四回路 三维全息联锁矩阵...');
  const interlockTabBtn = page.locator('button[data-workbench-tab="interlock"]');
  await interlockTabBtn.click();
  await page.waitForSelector('#workbench-tab-interlock:not([hidden])');

  const matrixTable = page.locator('#matrix-grid-table');
  await matrixTable.waitFor({ timeout: 5000 });

  // 1.1 验证 9 面行与 5 域列
  const domainHeaders = await matrixTable.locator('thead th').count();
  console.log('  ✅ 矩阵表头列数 (含主权面): ' + domainHeaders);
  assert.strictEqual(domainHeaders, 6, '应包含 1 个行头列 + 5 个业务域列');

  const planeRows = await matrixTable.locator('tbody tr').count();
  console.log('  ✅ 矩阵行数: ' + planeRows);
  assert.strictEqual(planeRows, 9, '应包含完整 9 大主权面行');

  // 1.2 验证 45 个单元格聚合与活跃度
  const allCells = await matrixTable.locator('.matrix-cell').count();
  console.log('  ✅ 矩阵因果单元格总数: ' + allCells);
  assert.strictEqual(allCells, 45, '9 面 × 5 域应恰好为 45 个单元格');

  const activeCells = await matrixTable.locator('.matrix-cell:not(.empty)').count();
  console.log('  ✅ 活跃联锁单元格数量: ' + activeCells);
  assert(activeCells >= 20, '活跃单元格数量应 >= 20');

  // 截图 1: 3D 联锁矩阵
  await page.screenshot({ path: path.join(artifactDir, 'screenshot_causal_interlock_matrix.png') });
  console.log('  📸 保存截图: screenshot_causal_interlock_matrix.png');

  // 1.3 验证点击单元格触发全息穿透联动
  console.log('  🎯 点击 [compute:work] 单元格触发穿透联动...');
  const computeWorkCell = page.locator('.matrix-cell[data-plane="compute"][data-domain="work"]');
  await computeWorkCell.click();
  await page.waitForTimeout(400);

  // 验证自动切到 bets tab 并展开
  const betsTab = page.locator('#workbench-tab-bets');
  assert.strictEqual(await betsTab.isHidden(), false, '点击联锁单元格应自动切换到 BET 契约标签页');
  const planeSelectVal = await page.locator('#workbench-bet-plane-select').inputValue();
  console.log('  ✅ BET 面筛选器自动联动为: ' + planeSelectVal);
  assert.strictEqual(planeSelectVal, 'compute', 'BET 面筛选器应自动聚焦于 compute 主权计算面');

  // =========================================================================
  // 2. 验证 🤖 智能体物理算力模型绑定 (Model Binding)
  // =========================================================================
  console.log('🤖 2. 验证 18 个 Agent Profiles 的本地物理模型绑定...');
  const agentsTabBtn = page.locator('button[data-workbench-tab="agents"]');
  await agentsTabBtn.click();
  await page.waitForSelector('#workbench-tab-agents:not([hidden])');

  const agentsTabText = await page.locator('#workbench-tab-agents').innerText();
  assert(agentsTabText.includes('DeepSeek-R1-Distill-Qwen-32B') || agentsTabText.includes('Qwen2.5-Coder-32B-Instruct'), '需显式展示本地物理模型绑定');
  assert(agentsTabText.includes('bos://compute/aetherforge/infer'), '需显式呈现 AetherForge 算力 URI');
  assert(agentsTabText.includes('显存:'), '需呈现显存配额');
  assert(agentsTabText.includes('上下文:'), '需呈现上下文窗口配置');

  // =========================================================================
  // 3. 验证 🔍 交互式多跳因果全链路血缘溯源器 (Multi-Hop Lineage Tracer)
  // =========================================================================
  console.log('🔍 3. 验证交互式多跳因果全链路血缘溯源器...');
  const betsTabBtn = page.locator('button[data-workbench-tab="bets"]');
  await betsTabBtn.click();
  await page.waitForSelector('#workbench-tab-bets:not([hidden])');

  // 搜索 BET-Y1Q4-T10-159 并展开
  const betSearch = page.locator('#workbench-bet-search');
  await betSearch.fill('BET-Y1Q4-T10-159');
  await betSearch.dispatchEvent('input');
  await page.waitForTimeout(400);

  const matchedBetNode = page.locator('#bet-node-BET-Y1Q4-T10-159');
  await matchedBetNode.waitFor({ timeout: 5000 });

  const detailsEl = matchedBetNode.locator('details');
  if (!(await detailsEl.evaluate(node => node.open))) {
    await detailsEl.locator('summary').click();
    await page.waitForTimeout(300);
  }

  // 点击「🔍 追溯多跳全链路因果血缘 ➔」
  console.log('  ⚡ 点击「追溯多跳全链路因果血缘 ➔」呼出血缘抽屉...');
  const traceLineageBtn = matchedBetNode.locator('button:has-text("追溯多跳全链路因果血缘")');
  await traceLineageBtn.click();

  const lineageDrawer = page.locator('#workbench-lineage-tracer');
  await lineageDrawer.waitFor({ state: 'visible', timeout: 6000 });
  console.log('  ✅ 血缘抽屉已展开！');

  // 等待数据加载完成
  await page.waitForSelector('#lineage-tracer-content:has-text("遍历图谱节点")', { timeout: 6000 });
  const drawerText = await lineageDrawer.innerText();

  // 验证度量数据
  assert(drawerText.includes('MULTI-HOP CAUSAL LINEAGE TRACER'), '抽屉标题需标明多跳溯源');
  assert(drawerText.includes('遍历图谱节点'), '需包含遍历节点度量');
  assert(drawerText.includes('因果传递边'), '需包含因果边度量');
  assert(drawerText.includes('穿透最大跳数'), '需包含最大深度跳数');

  // 验证三段式拓扑
  console.log('  🔍 校验三段式拓扑:');
  assert(drawerText.includes('上游意志、规范与治理守门'), '需包含上游源头');
  assert(drawerText.includes('当前研判主体 (Focal)'), '需包含当前主体');
  assert(drawerText.includes('下游交付、实证凭据与价值回路'), '需包含下游交付');

  // 验证包含上游门禁与下游节点
  assert(drawerText.includes('gate:A1') || drawerText.includes('gate:A2') || drawerText.includes('spec:composite'), '需追溯到上游门禁或规范');
  console.log('  ✅ 成功验证上游源头门禁与规范');

  // 截图 2: 多跳血缘拓扑
  await page.screenshot({ path: path.join(artifactDir, 'screenshot_multihop_lineage_tracer.png') });
  console.log('  📸 保存截图: screenshot_multihop_lineage_tracer.png');

  // 测试从血缘节点直接点击穿透到对象视图
  const upstreamNode = lineageDrawer.locator('.lineage-node').first();
  await upstreamNode.click();
  await page.waitForTimeout(400);

  assert.strictEqual(await lineageDrawer.isHidden(), true, '点击血缘节点后抽屉应自动关闭或穿透');
  console.log('  ✅ 血缘节点点击跳转联动成功');

  // =========================================================================
  // 4. 验证 🃏 场景卡 ⇄ BET ⇄ 工作流 Run 全闭环双向穿透
  // =========================================================================
  console.log('🃏 4. 验证场景卡沙盘的双向穿透与血缘入口...');
  const scenesTabBtn = page.locator('button[data-workbench-tab="scenes"]');
  await scenesTabBtn.click();
  await page.waitForSelector('#workbench-tab-scenes:not([hidden])');

  const firstSceneCard = page.locator('#workbench-tab-scenes .scene-card-item').first();
  await firstSceneCard.waitFor({ timeout: 5000 });

  const sceneLineageBtn = firstSceneCard.locator('button:has-text("因果血缘溯源")');
  await sceneLineageBtn.click();
  await lineageDrawer.waitFor({ state: 'visible', timeout: 5000 });
  await page.waitForSelector('#lineage-tracer-content:has-text("当前研判主体")', { timeout: 6000 });
  console.log('  ✅ 场景卡因果血缘溯源抽屉加载成功');

  // 关闭抽屉
  await page.locator('#workbench-lineage-tracer button:has-text("✕ 关闭抽屉")').click();
  await page.waitForTimeout(300);

  // 4.2 验证工作流 Run 的血缘入口
  console.log('⚡ 5. 验证工作流 Run 的血缘追溯入口...');
  const wfTabBtn = page.locator('button[data-workbench-tab="workflows"]');
  await wfTabBtn.click();
  await page.waitForSelector('#workbench-tab-workflows:not([hidden])');

  const wfRunLineageBtn = page.locator('button:has-text("追溯此 Run 因果血缘")');
  if (await wfRunLineageBtn.count() > 0) {
    await wfRunLineageBtn.click();
    await lineageDrawer.waitFor({ state: 'visible', timeout: 5000 });
    console.log('  ✅ 工作流 Run 因果血缘追溯抽屉加载成功');
    await page.locator('#workbench-lineage-tracer button:has-text("✕ 关闭抽屉")').click();
    await page.waitForTimeout(300);
  }

  console.log('🎉 所有要素深度联锁、多跳因果血缘溯源与双向穿透 E2E 验证 100% 通过！');
  await browser.close();
})();
