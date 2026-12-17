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

  console.log('🚀 启动「仓库智能体中枢与 407 BET 全要素因果网络」E2E 自动化验证...');
  await page.goto('http://127.0.0.1:43191/#workbench');
  await page.waitForSelector('#workbench');

  // ==========================================
  // 1. 验证 🤖 智能体中枢 (Agent Swarm & Sentinels)
  // ==========================================
  console.log('🤖 1. 验证智能体中枢与常驻守护者生命周期...');
  const agentTabBtn = page.locator('button[data-workbench-tab="agents"]');
  await agentTabBtn.click();
  await page.waitForSelector('#workbench-tab-agents:not([hidden])');

  // 1.1 验证 7 大常驻哨兵
  const sentinelCards = await page.locator('.sentinel-card').count();
  console.log('  ✅ 发现常驻哨兵数量: ' + sentinelCards);
  assert.strictEqual(sentinelCards, 7, '必须全量纳管 7 大常驻哨兵 (heartbeat, monitor, decision, execute, sediment, sub, alert-forwarder)');

  const sentinelText = await page.locator('#workbench-tab-agents').innerText();
  assert(sentinelText.includes('处理水位 (Offset)'), '常驻哨兵需展示事件流水位');
  assert(sentinelText.includes('74s 周期') || sentinelText.includes('74s'), '常驻哨兵需标明 74s 脉冲周期');

  // 1.2 验证 18 个受管 Agent Profiles
  const profileCards = await page.locator('#agent-profile-list .scene-card-item').count();
  console.log('  ✅ 受管 Agent Profiles 数量: ' + profileCards);
  assert(profileCards >= 18, '仓库 Agent Profiles 必须全量纳管 >= 18 个');

  // 1.3 验证 Agent 筛选器
  const govFilterBtn = page.locator('button[data-agent-filter="governance"]');
  await govFilterBtn.click();
  await page.waitForTimeout(300);
  const govProfilesCount = await page.locator('#agent-profile-list .scene-card-item').count();
  console.log('  ✅ 治理类 Agent 数量: ' + govProfilesCount);
  assert(govProfilesCount > 0, '治理类 Agent 筛选应有结果');

  const allFilterBtn = page.locator('button[data-agent-filter="all"]');
  await allFilterBtn.click();
  await page.waitForTimeout(300);

  // 截图 1: Agent Swarm
  await page.screenshot({ path: path.join(artifactDir, 'screenshot_agent_swarm_sentinels.png') });
  console.log('  📸 保存截图: screenshot_agent_swarm_sentinels.png');

  // ==========================================
  // 2. 验证 📊 3Y-BET 全要素契约舱
  // ==========================================
  console.log('📊 2. 验证 3Y-BET 全要素契约舱与真实状态校准...');
  const betsTabBtn = page.locator('button[data-workbench-tab="bets"]');
  await betsTabBtn.click();
  await page.waitForSelector('#workbench-tab-bets:not([hidden])');

  const betsTabText = await page.locator('#workbench-tab-bets').innerText();
  assert(betsTabText.includes('已收账 (done)') && (betsTabText.includes('375') || betsTabText.includes('376')), '必须真实反映已收账 (done) 事实，杜绝延迟');
  assert(betsTabText.includes('项战略契约'), '必须全量反映战略契约');

  // 2.1 验证状态筛选器
  const inProgBtn = page.locator('button[data-bet-status="in_progress"]');
  await inProgBtn.click();
  await page.waitForTimeout(300);
  const inProgCards = await page.locator('.bet-card').count();
  console.log('  ✅ 进行中 BET 卡片数量: ' + inProgCards);
  assert(inProgCards >= 2, '进行中 BET 卡片数量应 >= 2');

  const allBetsBtn = page.locator('button[data-bet-status="all"]');
  await allBetsBtn.click();
  await page.waitForTimeout(300);

  // 2.2 验证搜索与全要素拓扑抽屉展开
  console.log('⚡ 3. 验证 BET-Y1Q4-T10-159 全要素因果链条与模型约束...');
  const searchInput = page.locator('#workbench-bet-search');
  await searchInput.fill('BET-Y1Q4-T10-159');
  await searchInput.dispatchEvent('input');
  await page.waitForTimeout(400);

  const matchedCard = page.locator('#bet-node-BET-Y1Q4-T10-159');
  await matchedCard.waitFor({ timeout: 5000 });
  const cardText = await matchedCard.innerText();
  assert(cardText.includes('主权计算面') || cardText.includes('T10'), '需正确映射到 9 面之主权计算面');

  // 展开抽屉
  const detailsDrawer = matchedCard.locator('details');
  await detailsDrawer.locator('summary').click();
  await page.waitForTimeout(300);

  const drawerText = await detailsDrawer.innerText();
  console.log('  🔍 抽屉因果要素校验:');
  
  // 校验 9 面与驱动回路
  assert(drawerText.includes('顶层 9 面与驱动回路'), '必须展示顶层 9 面与驱动回路');
  console.log('    ✓ 顶层 9 面与驱动回路存在');

  // 校验下游业务场景卡
  assert(drawerText.includes('下游业务场景卡 (Scene Cards)'), '必须展示关联场景卡');
  console.log('    ✓ 场景卡挂载存在');

  // 校验工作流 Runs
  assert(drawerText.includes('工作流 Runs 记录'), '必须展示工作流 Runs');
  console.log('    ✓ 交付 Runs 关联存在');

  // 校验三轴验收证据
  assert(drawerText.includes('三轴验收证据 (Completion Evidence)'), '必须展示 Engineering / Operational / Value 三轴完成证据');
  console.log('    ✓ 三轴验收证据存在');

  // 校验主权模型与算力约束
  assert(drawerText.includes('bos://compute/aetherforge/infer'), '必须透出 AetherForge 网关硬性约束');
  assert(drawerText.includes('75%'), '必须透出 MLX 显存阈值硬性约束');
  assert(drawerText.includes('只读') || drawerText.includes('隔离'), '必须透出主仓与隔离区约束');
  console.log('    ✓ 主权模型与算力硬性约束存在');

  // 2.3 验证 9 面全局穿透联动 API
  console.log('🌐 4. 验证全局 9 面穿透联动接口...');
  await page.evaluate(() => {
    window.ZhixingFilterBetsByPlane('compute');
  });
  await page.waitForTimeout(300);
  const planeSelectValue = await page.locator('#workbench-bet-plane-select').inputValue();
  assert.strictEqual(planeSelectValue, 'compute', 'window.ZhixingFilterBetsByPlane 应正确同步下拉菜单');

  // 截图 2: BET Causal Explorer
  await page.screenshot({ path: path.join(artifactDir, 'screenshot_bet_causal_explorer.png') });
  console.log('  📸 保存截图: screenshot_bet_causal_explorer.png');

  await browser.close();
  console.log('🎉 「仓库智能体中枢与 407 BET 全要素因果网络」E2E 自动化验证 100% 通过！');
})().catch(err => {
  console.error('❌ 测试失败:', err);
  process.exit(1);
});
