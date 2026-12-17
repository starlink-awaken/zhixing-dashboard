const { chromium } = require(require('os').homedir() + '/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const path = require('path');
const fs = require('fs');

const CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
const ARTIFACT_DIR = require('os').homedir() + '/.gemini/antigravity-cli/brain/ad7a0625-d03b-4b11-89c1-c1031729baf7';
const TARGET_PAGE_URL = 'http://127.0.0.1:43191/';

(async () => {
  console.log('[E2E] Starting Sovereign Adjudication & Agent Task Dispatch E2E Test...');
  const browser = await chromium.launch({ executablePath: CHROME, headless: true });
  const context = await browser.newContext({ viewport: { width: 1440, height: 1080 } });
  const page = await context.newPage();

  page.on('console', msg => {
    if (msg.type() === 'error') console.log(`[Browser Console Error]: ${msg.text()}`);
  });

  try {
    // 1. 打开首页
    console.log(`[E2E] Navigating to ${TARGET_PAGE_URL}`);
    await page.goto(TARGET_PAGE_URL, { waitUntil: 'domcontentloaded', timeout: 30000 });
    await page.waitForTimeout(2000);

    // 2. 验证主权待办决策池 (Live Sovereign Adjudication Queue)
    console.log('[E2E] 1. Verifying Live Sovereign Adjudication Queue...');
    await page.waitForSelector('#sovereign-prop-grid', { state: 'visible', timeout: 8000 });
    await page.waitForSelector('#sovereign-prop-grid .prop-card', { state: 'visible', timeout: 8000 });

    const propCards = await page.$$('#sovereign-prop-grid .prop-card');
    console.log(`[E2E] Loaded ${propCards.length} pending proposals in Sovereign View`);
    if (propCards.length === 0) throw new Error('No proposal cards rendered in sovereign queue');

    // 截图 1: 主权待办决策池全景
    await page.screenshot({ path: path.join(ARTIFACT_DIR, 'screenshot_live_sovereign_adjudication_queue.png') });
    console.log('[E2E] Captured screenshot_live_sovereign_adjudication_queue.png');

    // 3. 执行真实物理署名裁决 (Live Physical Adjudication)
    console.log('[E2E] 2. Testing Live Physical Adjudication (Approve proposal)...');
    const firstCard = propCards[0];
    const approveBtn = await firstCard.$('button:has-text("👑 签署采纳")');
    if (!approveBtn) throw new Error('First proposal card missing approve button');

    await approveBtn.click();
    await page.waitForTimeout(800);

    // 检查是否显示金色印章动画
    const stamp = await firstCard.$('.signed-stamp.stamped');
    if (!stamp) throw new Error('Signed stamp element not found or not active');
    const stampText = await stamp.innerText();
    console.log(`[E2E] Proposal adjudicated! Stamp text: "${stampText}"`);
    if (!stampText.includes('APPROVED')) throw new Error('Stamp text does not contain APPROVED');

    // 截图 2: 盖印完成实机图
    await page.screenshot({ path: path.join(ARTIFACT_DIR, 'screenshot_live_signed_stamp_animation.png') });
    console.log('[E2E] Captured screenshot_live_signed_stamp_animation.png');

    // 4. 验证智能体作业指引舱动态调度与信封装配 (Agent Swarm & Context Pack Dispatcher)
    console.log('[E2E] 3. Testing Agent Swarm Guidance & Context Pack Dispatcher...');
    const btnAgent = await page.$('#btn-persona-agent');
    await btnAgent.click();
    await page.waitForSelector('.persona-guidance-card.agent-mode', { state: 'visible', timeout: 5000 });

    // 验证展示的真实蜂群状态（挂载工作树）
    const agentBarText = await page.innerText('.persona-guidance-card.agent-mode');
    if (!agentBarText.includes('活跃工作树')) throw new Error('Agent guidance bar missing active worktrees count');
    console.log('[E2E] Swarm live telemetry verified in Agent Guidance Mode');

    // 点击【⚡ 认领并装配法定任务信封】
    const dispatchBtn = await page.$('button:has-text("⚡ 认领并装配法定任务信封")');
    if (!dispatchBtn) throw new Error('Missing dispatch Context Pack button');
    await dispatchBtn.click();

    await page.waitForSelector('#context-pack-modal', { state: 'visible', timeout: 5000 });
    const modalText = await page.innerText('#context-pack-modal');
    if (!modalText.includes('gac-worktree.sh claim') || !modalText.includes('agent-workflow.py start')) {
      throw new Error('Context pack script missing standard ADR-0203 commands');
    }
    console.log('[E2E] Context Pack modal popped up with standard ADR-0203 claim & start commands');

    // 截图 3: 法定任务信封装配器
    await page.screenshot({ path: path.join(ARTIFACT_DIR, 'screenshot_agent_task_dispatch_pack.png') });
    console.log('[E2E] Captured screenshot_agent_task_dispatch_pack.png');

    // 关闭信封模态框
    const closeBtn = await page.$('#context-pack-modal .drawer-close-btn');
    if (closeBtn) await closeBtn.click();
    await page.waitForTimeout(300);

    console.log('\n=============================================');
    console.log('🎉 ALL SOVEREIGN ADJUDICATION & AGENT DISPATCH E2E TESTS PASSED 100%!');
    console.log('=============================================\n');

  } catch (err) {
    console.error('[E2E Failure]:', err);
    process.exitCode = 1;
  } finally {
    await browser.close();
  }
})();
