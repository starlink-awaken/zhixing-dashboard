const { chromium } = require(require('os').homedir() + '/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const path = require('path');
const fs = require('fs');

const CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';

async function runTest() {
  console.log('🚀 开始执行人类与智能体双重视角认知优化 E2E 自动化测试...');
  
  // 1. 测试后端 API 端点: /api/v1/agent/readiness 与 /api/v1/agent/preflight
  console.log('🔍 验证后端极速自省与 Preflight 仿真端点...');
  const http = require('http');

  function httpGet(urlStr) {
    return new Promise((resolve, reject) => {
      http.get(urlStr, (res) => {
        let raw = '';
        res.on('data', chunk => raw += chunk);
        res.on('end', () => {
          try {
            resolve(JSON.parse(raw));
          } catch (e) {
            reject(new Error('Invalid JSON: ' + raw));
          }
        });
      }).on('error', reject);
    });
  }

  const readiness = await httpGet('http://127.0.0.1:43191/api/v1/agent/readiness');
  if (readiness.data?.status !== 'READY') {
    throw new Error('❌ agent/readiness status 不是 READY: ' + JSON.stringify(readiness));
  }
  console.log('✅ /api/v1/agent/readiness 端点正常返回，状态: READY，铁律数:', readiness.data.safeguard_axioms.length);

  const preflightMain = await httpGet('http://127.0.0.1:43191/api/v1/agent/preflight?path=projects/omo/kernel.py&branch=main');
  if (preflightMain.data?.safe_to_edit !== false) {
    throw new Error('❌ main 分支下的 preflight 应当被拦截阻断！');
  }
  console.log('✅ /api/v1/agent/preflight (main 分支) 成功拦截并阻断，提示:', preflightMain.data.guidance[0]);

  const preflightWorktree = await httpGet('http://127.0.0.1:43191/api/v1/agent/preflight?path=projects/omo/kernel.py&branch=feat-worktree');
  if (preflightWorktree.data?.safe_to_edit !== true) {
    throw new Error('❌ worktree 分支下的 preflight 应当放行！');
  }
  console.log('✅ /api/v1/agent/preflight (worktree 分支) 成功放行，归属:', preflightWorktree.data.owner);

  // 2. 启动 Playwright 无头浏览器进行前端体验与交互测试
  console.log('🌐 启动 Playwright 无头 Chrome 浏览器...');
  const browser = await chromium.launch({ executablePath: CHROME, headless: true });
  const context = await browser.newContext({ viewport: { width: 1440, height: 960 } });
  const page = await context.newPage();

  page.on('dialog', async dialog => {
    console.log('🔔 页面弹窗捕获:', dialog.message().slice(0, 50));
    await dialog.accept();
  });

  const targetUrl = 'http://127.0.0.1:43191/';
  console.log(`📡 正在访问 Dashboard: ${targetUrl}`);
  await page.goto(targetUrl, { waitUntil: 'domcontentloaded', timeout: 15000 });
  await page.waitForTimeout(1500);

  // 2.1 验证微呼吸紧凑健康指示灯
  const healthPill = await page.$('#health-summary-pill');
  if (!healthPill) throw new Error('❌ 未找到微呼吸健康状态胶囊 #health-summary-pill');
  const headlineText = await page.$eval('#health-status-headline', el => el.textContent);
  console.log('✅ 微呼吸健康指示灯状态正常:', headlineText);

  // 测试展开采集诊断抽屉
  await healthPill.click();
  await page.waitForTimeout(500);
  const isDrawerVisible = await page.$eval('#health-diagnostic-drawer', el => el.style.display !== 'none');
  if (!isDrawerVisible) throw new Error('❌ 点击健康胶囊后诊断抽屉未能展开！');
  console.log('✅ 成功展开采集源实时诊断抽屉！');
  await healthPill.click(); // 折叠收起
  await page.waitForTimeout(300);

  // 2.2 验证侧边栏导航模式切换
  console.log('🔍 验证侧边栏视界模式切换...');
  const btnFullNav = await page.$('#btn-nav-full');
  if (btnFullNav) {
    await btnFullNav.click();
    await page.waitForTimeout(400);
    const navBadge = await page.$eval('#nav-mode-badge', el => el.textContent);
    console.log('✅ 成功切换至全景导航模式:', navBadge);

    const btnExecNav = await page.$('#btn-nav-exec');
    await btnExecNav.click();
    await page.waitForTimeout(400);
    console.log('✅ 成功切回执掌核心导航模式！');
  }

  // 2.3 验证人类视界 30 秒态势三问 (Executive HUD)
  console.log('🔍 验证人类视界 Executive HUD 态势三问看板...');
  const hudText = await page.locator('.persona-guidance-card.sovereign-mode').textContent();
  if (!hudText.includes('系统当下在忙什么') || !hudText.includes('今天为我交付/节省了什么')) {
    throw new Error('❌ 未在人类视界中找到态势三问看板！');
  }
  console.log('✅ 人类执掌者视界态势三问 (Executive HUD) 完整挂载！');

  const artifactDir = require('os').homedir() + '/.gemini/antigravity-cli/brain/ad7a0625-d03b-4b11-89c1-c1031729baf7';
  const screenshotHuman = path.join(artifactDir, 'screenshot_human_executive_hud_and_compact_health.png');
  await page.screenshot({ path: screenshotHuman, fullPage: false });
  console.log(`📸 人类视角降噪与态势三问截图已保存: ${screenshotHuman}`);

  // 2.4 切换至智能体指引舱并测试 Preflight 探针
  console.log('🤖 切换至智能体指引舱 (Agent Mode)...');
  await page.click('#btn-persona-agent');
  await page.waitForTimeout(800);

  // 验证 Preflight 探针输入与快捷预设 Pills 点击
  const probePathInput = await page.$('#preflight-path-input');
  if (!probePathInput) throw new Error('❌ 未找到 Preflight 探针输入框！');

  // 点击快捷预设 Pill: 受限 SSOT ❌
  console.log('🔍 测试点击受限 SSOT 快捷预设 Pill...');
  await page.click('button:has-text("受限 SSOT ❌")');
  await page.waitForTimeout(800);

  let ssotResultText = await page.$eval('#preflight-probe-result', el => el.textContent);
  if (!ssotResultText.includes('写入受限') && !ssotResultText.includes('属于主权受保护目录')) {
    throw new Error('❌ 受限 SSOT 快捷预设未被正确阻断: ' + ssotResultText);
  }
  console.log('✅ 受限 SSOT 快捷预设成功被探针拦截告警！');

  // 先测 main 分支（阻断）
  await page.fill('#preflight-path-input', 'projects/omo/kernel.py');
  await page.selectOption('#preflight-branch-select', 'main');
  await page.click('button:has-text("运行探针仿真")');
  await page.waitForTimeout(800);

  let probeResultText = await page.$eval('#preflight-probe-result', el => el.textContent);
  if (!probeResultText.includes('阻断风险') && !probeResultText.includes('main 保护分支')) {
    throw new Error('❌ Preflight 探针未能拦截 main 分支: ' + probeResultText);
  }
  console.log('✅ Preflight 探针在 main 分支下成功拦截违规尝试！');

  // 再测 worktree 分支（放行）
  await page.selectOption('#preflight-branch-select', 'feat-worktree');
  await page.click('button:has-text("运行探针仿真")');
  await page.waitForTimeout(800);

  probeResultText = await page.$eval('#preflight-probe-result', el => el.textContent);
  if (!probeResultText.includes('放行') || !probeResultText.includes('SAFE TO PROCEED')) {
    throw new Error('❌ Preflight 探针在 worktree 分支下未能成功放行: ' + probeResultText);
  }
  console.log('✅ Preflight 探针在 worktree 分支下成功放行并输出 Owner 归属与 GaC 门禁！');

  // 2.5 验证 URL 参数直达 Agent 模式 (?persona=agent)
  console.log('🔍 验证 URL 参数直达 Agent 模式 (?persona=agent)...');
  const agentPage = await context.newPage();
  await agentPage.goto('http://127.0.0.1:43191/?persona=agent', { waitUntil: 'domcontentloaded', timeout: 15000 });
  await agentPage.waitForSelector('#btn-persona-agent', { timeout: 10000 });
  await agentPage.waitForTimeout(1000);
  const isAgentActive = await agentPage.$eval('#btn-persona-agent', el => el.classList.contains('active'));
  if (!isAgentActive) {
    throw new Error('❌ URL 携带 ?persona=agent 时未能自动激活 Agent 模式！');
  }
  console.log('✅ URL 参数 ?persona=agent 成功直达智能体指引舱！');
  await agentPage.close();

  const screenshotAgent = path.join(artifactDir, 'screenshot_agent_preflight_probe_and_readiness.png');
  await page.screenshot({ path: screenshotAgent, fullPage: false });
  console.log(`📸 智能体 Preflight 探针与极速自省截图已保存: ${screenshotAgent}`);

  await browser.close();
  console.log('🎉 双重视角认知摩擦消除与全方位持续优化 E2E 测试全部 100% PASS！');
}

runTest().catch(err => {
  console.error('❌ 测试运行失败:', err);
  process.exit(1);
});
