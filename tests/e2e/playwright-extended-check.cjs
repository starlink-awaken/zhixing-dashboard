/* Independent browser regression. Reads production page/log metadata; writes QA artifacts only. */
'use strict';
const fs = require('fs');
const path = require('path');
const crypto = require('crypto');
const assert = require('assert/strict');
const { chromium } = require(require('os').homedir() + '/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');

const root = require('os').homedir() + '/.local/share/zhixing-dashboard';
const base = 'http://127.0.0.1:43191/';
const stamp = new Date().toISOString().replace(/[-:]/g, '').replace(/\.\d+Z$/, 'Z');
const artifacts = path.join(root, 'playwright-qa-' + stamp);
const report = { schema: 'zhixing-playwright-qa/v1', started_at: new Date().toISOString(), url: base, browser: 'Installed Google Chrome via Playwright; isolated ephemeral context', source_mutations: false, checks: [], screenshots: [], downloads: [], browser_errors: [], failed_requests: [], log_responses: [], error: null };
let browser, page;
const started = Date.now();
fs.mkdirSync(artifacts, { recursive: false });

async function check(name, action) {
  const start = Date.now();
  try {
    const details = await action();
    report.checks.push({ name, ok: true, duration_ms: Date.now() - start, ...(details === undefined ? {} : { evidence: details }) });
    console.log('PASS ' + name);
    return details;
  } catch (error) {
    report.checks.push({ name, ok: false, duration_ms: Date.now() - start, error: String(error.stack || error) });
    console.error('FAIL ' + name);
    throw error;
  }
}
async function until(fn, timeout = 8000) {
  let value;
  for (const end = Date.now() + timeout; Date.now() < end;) {
    value = await fn();
    if (value) return value;
    await page.waitForTimeout(80);
  }
  assert.ok(value, 'condition did not become true before deadline');
}
async function nav(id) {
  await page.locator('nav a[href="#' + id + '"]').click();
  await until(() => page.locator('#' + id).evaluate(el => el.classList.contains('active')));
}
async function closeDetail() {
  await page.locator('dialog[open] .ext-close').click();
  await until(() => page.locator('dialog[open]').count().then(n => n === 0));
}
async function screenshot(name) {
  const target = path.join(artifacts, name + '.png');
  await page.screenshot({ path: target, fullPage: true, animations: 'disabled' });
  report.screenshots.push({ name, path: target, sha256: crypto.createHash('sha256').update(fs.readFileSync(target)).digest('hex') });
}
function integerPrefix(value) { return Number((value.match(/\d+/) || [])[0]); }

(async () => {
  try {
    browser = await chromium.launch({ executablePath: '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', headless: true });
    const context = await browser.newContext({ viewport: { width: 1440, height: 1000 }, acceptDownloads: true, locale: 'zh-CN', timezoneId: 'Asia/Shanghai' });
    page = await context.newPage();
    page.setDefaultTimeout(10000);
    page.on('pageerror', error => report.browser_errors.push({ message: error.message }));
    page.on('console', entry => { if (entry.type() === 'error') report.browser_errors.push({ console: entry.text() }); });
    page.on('requestfailed', request => report.failed_requests.push({ url: request.url(), method: request.method(), failure: request.failure()?.errorText }));
    const requests = [];
    page.on('request', request => { if (/^https?:/.test(request.url())) requests.push({ url: request.url(), method: request.method() }); });
    page.on('response', async response => {
      if (new URL(response.url()).pathname !== '/api/logs') return;
      try {
        const data = await response.json();
        report.log_responses.push({ received_at: new Date().toISOString(), status: response.status(), observed_at: data.observed_at, event_count: data.events?.length, source_count: data.sources?.length, source_statuses: data.sources?.map(x => ({ id: x.id, status: x.status })), raw_payload_absent: (data.events || []).every(x => !Object.hasOwn(x, 'message') && !Object.hasOwn(x, 'payload')) });
      } catch (error) { report.log_responses.push({ status: response.status(), error: error.message }); }
    });
    await page.goto(base + '#ledger', { waitUntil: 'domcontentloaded' });
    await page.locator('#ext-task-board').waitFor();
    const snapshot = await page.evaluate(() => {
      const d = JSON.parse(document.getElementById('snapshot').textContent);
      const c = d.catalog || d.live_sources?.catalog || {};
      return { generation_id: d.generation_id, generated_at: d.generated_at, portfolio_sha: d.portfolio?.sha, bets: (d.portfolio?.bet_records || d.portfolio?.nonterminal || []).map(b => ({ id: b.id, status: b.status, track: b.track })), catalog_state: d.source_states?.catalog?.status, catalog_last_success: d.source_states?.catalog?.last_success_at, lanes: d.gantt?.first_100_days?.lanes.map(l => ({ id: l.lane_id, count: l.items.length })), relation_count: (c.mof?.legend || []).filter(x => x.family === 'relations').length, capability_count: c.capabilities?.length, bos_count: c.bos_services?.length, domain_mismatch_count: c.bos_projection_comparison?.declared_domain_differs_from_uri_count };
    });
    report.snapshot = { ...snapshot, bets: undefined, lanes: undefined };

    await check('Original 11 navigation panels remain reachable with extensions', async () => {
      const ids = await page.locator('main .section').evaluateAll(els => els.map(el => el.id));
      for (const required of ['orient','arch','gov','ledger','swarm','value','know','next','atlas','capabilities','logs']) assert(ids.includes(required));
      for (const id of ids) await nav(id);
      await nav('ledger');
      return ids;
    });
    await check('Task board four columns have exact Ledger totals', async () => {
      const counts = await page.locator('#ext-task-board .ext-column h3 span').allTextContents();
      const states = ['candidate', 'in_progress', 'blocked', 'done'];
      assert.deepEqual(counts.map(Number), states.map(s => snapshot.bets.filter(b => b.status === s).length));
      return Object.fromEntries(states.map((s, i) => [s, Number(counts[i])]));
    });
    await page.locator('#bet-search').fill('');
    await page.locator('#bet-status').selectOption('');
    await page.locator('#ext-bet-track').selectOption('');
    await check('BET full list count matches snapshot', async () => {
      const value = await page.locator('#bet-count').innerText();
      assert.equal(integerPrefix(value), snapshot.bets.length); return value;
    });
    await check('BET status filter is exact', async () => {
      const status = snapshot.bets.some(b => b.status === 'blocked') ? 'blocked' : snapshot.bets[0].status;
      await page.locator('#bet-status').selectOption(status);
      const count = integerPrefix(await page.locator('#bet-count').innerText());
      assert.equal(count, snapshot.bets.filter(b => b.status === status).length);
      const rows = await page.locator('#bet-rows tr').allTextContents(); assert(rows.every(x => x.includes(status)));
      await page.locator('#bet-status').selectOption(''); return { status, count };
    });
    await check('BET track filter is exact', async () => {
      const track = snapshot.bets.find(b => b.track)?.track;
      assert.ok(track, 'source has a Track for filter verification');
      await page.locator('#ext-bet-track').selectOption(String(track));
      const count = integerPrefix(await page.locator('#bet-count').innerText()); assert.equal(count, snapshot.bets.filter(b => b.track === track).length);
      await page.locator('#ext-bet-track').selectOption(''); return { track, count };
    });
    await check('BET search and real click open provenance detail', async () => {
      const key = snapshot.bets.find(b => b.id === 'BET-Y1Q3-T6-15')?.id || snapshot.bets[0].id;
      await page.locator('#bet-search').fill(key);
      assert.ok(await page.locator('#bet-rows').innerText().then(x => x.includes(key)));
      await page.locator('#bet-rows button').first().click();
      await page.locator('dialog[open]').waitFor({ state: 'visible' });
      const detail = await page.locator('dialog[open]').innerText();
      for (const value of ['Ledger SHA-256', '实际开始', '当前分配', '依赖', snapshot.portfolio_sha]) assert.ok(detail.includes(value), value);
      await screenshot('bet-detail-desktop'); await closeDetail();
      await page.locator('#bet-search').fill(''); return { searched: key };
    });
    await check('BET pagination changes visible records', async () => {
      const before = await page.locator('#bet-rows button').first().innerText();
      await page.locator('#ext-bet-pager button[data-dir="1"]').click();
      assert.match(await page.locator('#ext-bet-pager').innerText(), /2\s*\//);
      assert.notEqual(await page.locator('#bet-rows button').first().innerText(), before);
    });
    await check('Gantt lane and conditional date detail work', async () => {
      const lane = snapshot.lanes.find(l => l.id === 'principal') || snapshot.lanes[0];
      await page.locator('#ext-gantt-lane').selectOption(lane.id);
      assert.equal(await page.locator('#gantt button').count(), lane.count);
      await page.locator('#gantt button').first().click();
      await page.locator('dialog[open]').waitFor({ state: 'visible' });
      const detail = await page.locator('dialog[open]').innerText();
      for (const value of ['条件性日期', '计划责任角色', '前置依赖', '退出条件', '未关联']) assert.ok(detail.includes(value), value);
      await closeDetail(); await page.locator('#ext-gantt-lane').selectOption(''); return lane;
    });
    await screenshot('tasks-desktop');
    await nav('atlas');
    for (const kind of ['layers', 'systems', 'sequence', 'workflow', 'topology', 'mof', 'objects']) {
      await check('SVG ' + kind + ' renders with actionable nodes and exports vector', async () => {
        await page.locator('#ext-diagram-kind').selectOption(kind);
        assert.ok(await page.locator('#ext-diagram svg .ext-svg-node').count() > 0);
        await page.locator('#ext-diagram .ext-svg-node').first().click();
        await page.locator('dialog[open]').waitFor({ state: 'visible' });
        assert.ok((await page.locator('dialog[open]').innerText()).includes('来源'));
        await closeDetail();
        const downloadEvent = page.waitForEvent('download');
        await page.locator('#ext-export-svg').click(); const download = await downloadEvent;
        const target = path.join(artifacts, 'diagram-' + kind + '.svg'); await download.saveAs(target);
        const svg = fs.readFileSync(target, 'utf8'); assert.ok(svg.startsWith('<svg')); assert.ok(svg.includes('<title')); assert.ok(!svg.includes('<script'));
        report.downloads.push({ kind, path: target, bytes: Buffer.byteLength(svg), sha256: crypto.createHash('sha256').update(svg).digest('hex') });
        return { nodes: await page.locator('#ext-diagram svg .ext-svg-node').count(), svg_bytes: Buffer.byteLength(svg) };
      });
    }
    await check('SVG nodes support keyboard activation', async () => {
      await page.locator('#ext-diagram .ext-svg-node').first().focus(); await page.keyboard.press('Enter');
      await page.locator('dialog[open]').waitFor({ state: 'visible' }); await page.keyboard.press('Escape');
      assert.equal(await page.locator('dialog[open]').count(), 0);
    });
    await check('Topology can filter rule types and source layer', async () => {
      await page.locator('#ext-diagram-kind').selectOption('topology'); await page.locator('#ext-topology-from').selectOption('L0');
      await page.locator('#ext-topology-rule').selectOption('forbidden_patterns');
      assert.ok((await page.locator('#ext-diagram-caption').innerText()).includes('forbidden_patterns'));
      await page.locator('#ext-topology-rule').selectOption('exceptions');
      assert.ok((await page.locator('#ext-diagram-caption').innerText()).includes('例外'));
      await page.locator('#ext-topology-from').selectOption(''); await page.locator('#ext-topology-rule').selectOption('allowed_directions');
    });
    await check('MOF level selector includes M3 and relationship count matches source', async () => {
      const values = await page.locator('#ext-mof-level option').evaluateAll(els => els.map(el => el.value));
      assert.deepEqual(values, ['', 'M3', 'M2', 'M1']);
      await page.locator('#ext-mof-level').selectOption('M3'); await page.locator('#ext-mof-family').selectOption('relations');
      assert.equal(integerPrefix(await page.locator('#ext-mof-count').innerText()), snapshot.relation_count);
      const term = await page.locator('#ext-mof-rows button').first().innerText();
      await page.locator('#ext-mof-search').fill(term);
      // Click immediately after typing: blur must not replace the pressed target.
      await page.locator('#ext-mof-rows button').first().click(); await page.locator('dialog[open]').waitFor(); await closeDetail();
      await page.locator('#ext-mof-search').fill('');
      return { relationship_count: snapshot.relation_count };
    });
    await check('MOF search has an explicit empty state', async () => {
      await page.locator('#ext-mof-search').fill('IMPOSSIBLE-NO-MODEL'); assert.ok((await page.locator('#ext-mof-rows').innerText()).includes('没有符合'));
      await page.locator('#ext-mof-search').fill(''); await page.locator('#ext-mof-level').selectOption(''); await page.locator('#ext-mof-family').selectOption('');
    });
    await page.locator('#ext-diagram-kind').selectOption('systems'); await screenshot('atlas-desktop');
    await nav('capabilities');
    await check('Catalog source health is explicit on atlas and capabilities', async () => {
      const atlasHealth = await page.locator('#ext-catalog-health').textContent();
      const capHealth = await page.locator('#capabilities > .note').textContent();
      assert.equal(capHealth, atlasHealth); assert.ok(capHealth.includes(snapshot.catalog_state));
      if (snapshot.catalog_state?.startsWith('STALE')) assert.ok(capHealth.includes('last_good') || capHealth.includes('缓存'));
      return { source_state: snapshot.catalog_state };
    });
    await check('Capability kind/provider maps drive filters', async () => {
      const kind = await page.locator('#ext-kind-map button').first().getAttribute('data-kind');
      await page.locator('#ext-kind-map button').first().click(); assert.equal(await page.locator('#ext-cap-kind').inputValue(), kind);
      assert.ok((await page.locator('#ext-cap-rows tr').allTextContents()).every(x => x.includes(kind)));
      await page.locator('#ext-cap-clear').click();
      const provider = await page.locator('#ext-provider-map button').first().getAttribute('data-provider');
      await page.locator('#ext-provider-map button').first().click(); assert.equal(await page.locator('#ext-cap-provider').inputValue(), provider);
      await page.locator('#ext-cap-clear').click(); return { kind, provider };
    });
    await check('Capability detail preserves NOT_PROVEN and source hash', async () => {
      const term = await page.locator('#ext-cap-rows button').first().innerText();
      await page.locator('#ext-cap-search').fill(term);
      await page.locator('#ext-cap-rows button').first().click(); await page.locator('dialog[open]').waitFor();
      const value = await page.locator('dialog[open]').innerText(); assert.ok(value.includes('NOT_PROVEN')); assert.ok(value.includes('SHA-256')); await closeDetail();
      await page.locator('#ext-cap-search').fill('');
    });
    await check('Capability count and pagination match collected records', async () => {
      assert.equal(integerPrefix(await page.locator('#ext-cap-count').innerText()), snapshot.capability_count);
      const first = await page.locator('#ext-cap-rows button').first().innerText();
      await page.locator('#ext-cap-pager button[data-dir="1"]').click(); assert.match(await page.locator('#ext-cap-pager').innerText(), /2\s*\//);
      assert.notEqual(await page.locator('#ext-cap-rows button').first().innerText(), first);
    });
    await check('BOS domain map, search and source detail work', async () => {
      assert.equal(integerPrefix(await page.locator('#ext-bos-count').innerText()), snapshot.bos_count);
      const domain = await page.locator('#ext-bos-map button').first().getAttribute('data-domain'); await page.locator('#ext-bos-map button').first().click();
      assert.equal(await page.locator('#ext-bos-domain').inputValue(), domain); await page.locator('#ext-bos-domain').selectOption('');
      await page.locator('#ext-bos-search').fill('bos://'); assert.ok(await page.locator('#ext-bos-rows button').count() > 0);
      await page.locator('#ext-bos-rows button').first().click(); await page.locator('dialog[open]').waitFor();
      const value = await page.locator('dialog[open]').innerText(); for (const key of ['SHA-256', 'NOT_PROVEN', 'URI authority']) assert.ok(value.includes(key));
      await closeDetail();
      assert.ok((await page.locator('#ext-bos-diagnostics-title').innerText()).includes(String(snapshot.domain_mismatch_count)));
      return { domains_differ: snapshot.domain_mismatch_count };
    });
    await screenshot('capabilities-desktop');
    await nav('logs');
    await check('Live log endpoint connects and source states remain separate', async () => {
      await until(async () => (await page.locator('#ext-log-connection').innerText()).includes('已连接'));
      const latest = report.log_responses.at(-1); assert.equal(latest.status, 200);
      assert.equal(await page.locator('#ext-log-sources article').count(), latest.source_count);
      assert.ok((await page.locator('#logs').innerText()).includes('原生日志尚未接入'));
      assert.ok((await page.locator('#ext-log-sources').innerText()).includes('tail_truncated'));
      assert.ok(latest.raw_payload_absent); return { sources: latest.source_statuses, event_count: latest.event_count };
    });
    await check('5-second polling advances source observation', async () => {
      const before = await page.locator('#ext-log-clock').innerText(), responses = report.log_responses.length;
      await page.waitForTimeout(5600); await until(() => report.log_responses.length > responses);
      const after = await page.locator('#ext-log-clock').innerText(); assert.notEqual(after, before);
      return { before, after };
    });
    await check('Pause prevents scheduled reads and preserves old records', async () => {
      await page.locator('#ext-log-pause').click(); await page.waitForTimeout(700);
      const before = await page.locator('#ext-log-clock').innerText(), responses = report.log_responses.length;
      await page.waitForTimeout(5500); assert.equal(await page.locator('#ext-log-clock').innerText(), before); assert.equal(report.log_responses.length, responses);
      assert.equal(await page.locator('#ext-log-pause').getAttribute('aria-pressed'), 'true');
    });
    await check('Log filters and manual read work while paused', async () => {
      await page.locator('#ext-log-search').fill('NO-EVENT-MATCH'); assert.match(await page.locator('#ext-log-count').innerText(), /显示 0 \//);
      await page.locator('#ext-log-search').fill(''); await page.locator('#ext-log-category').selectOption('error');
      await page.locator('#ext-log-category').selectOption('');
      const source = await page.locator('#ext-log-source option').nth(1).getAttribute('value'); await page.locator('#ext-log-source').selectOption(source); await page.locator('#ext-log-source').selectOption('');
      const responses = report.log_responses.length; await page.locator('#ext-log-now').click(); await until(() => report.log_responses.length > responses);
      await until(async () => (await page.locator('#ext-log-connection').innerText()).includes('暂停'));
    });
    await screenshot('logs-desktop');
    await check('Registered guide is available on same-origin document endpoint', async () => {
      const response = await page.request.get(base + 'document?id=ZX-DOC-AGENT-OS-LIVE-GUIDE-001'); assert.equal(response.status(), 200);
      assert.ok((await response.text()).includes('本机日志服务'));
    });
    await page.setViewportSize({ width: 390, height: 844 });
    for (const id of ['ledger', 'atlas', 'capabilities', 'logs']) {
      await nav(id);
      await check('390px layout has no page overflow: ' + id, async () => {
        const dimensions = await page.evaluate(() => ({ scroll: document.documentElement.scrollWidth, viewport: innerWidth, containers: [...document.querySelectorAll('.section.active .table-wrap,.section.active .ext-diagram-wrap,.section.active .timeline')].map(el => ({ width: el.clientWidth, scroll: el.scrollWidth, overflow: getComputedStyle(el).overflowX })) }));
        assert.ok(dimensions.scroll <= dimensions.viewport + 1, JSON.stringify(dimensions)); return dimensions;
      });
      await screenshot(id + '-mobile');
    }
    await check('No external requests or business writes from page', async () => {
      assert.ok(requests.every(r => new URL(r.url).origin === new URL(base).origin)); assert.ok(requests.every(r => r.method === 'GET'));
      return { request_count: requests.length, all_same_origin: true, all_get: true };
    });
    await check('No browser JavaScript or console errors', async () => assert.deepEqual(report.browser_errors, []));
    report.result = 'PASS';
  } catch (error) {
    report.error = String(error.stack || error); report.result = 'FAIL'; console.error(report.error);
    if (page) { try { await screenshot('failure'); } catch {} }
  } finally {
    report.finished_at = new Date().toISOString(); report.duration_ms = Date.now() - started;
    report.passed = report.checks.filter(x => x.ok).length; report.failed = report.checks.filter(x => !x.ok).length;
    const destination = path.join(artifacts, 'report.json'); fs.writeFileSync(destination, JSON.stringify(report, null, 2) + '\n');
    fs.writeFileSync(path.join(root, 'playwright-extended-qa.json'), JSON.stringify({ ...report, report_path: destination, artifact_directory: artifacts }, null, 2) + '\n');
    console.log('QA report: ' + destination); console.log('Result ' + report.result + ': ' + report.passed + ' passed, ' + report.failed + ' failed');
    if (browser) await browser.close();
    if (report.result !== 'PASS') process.exitCode = 1;
  }
})();
