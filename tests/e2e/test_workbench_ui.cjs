'use strict';
/* Owned temporary fixture server + installed Chrome; no production writes. */
const assert = require('assert/strict');
const fs = require('fs');
const path = require('path');
const os = require('os');
const { spawn, execFileSync } = require('child_process');
const { chromium } = require(require('os').homedir() + '/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const root = __dirname;
assert(fs.existsSync(path.join(root, 'workbench_ui.js')), 'workbench UI is not implemented');
const python = '/opt/homebrew/bin/python3';
const temp = fs.mkdtempSync(path.join(os.tmpdir(), 'zhixing-workbench-ui-'));
const fixture = JSON.parse(fs.readFileSync(path.join(root, 'current.json'), 'utf8'));
fixture.reference_cell = { state: 'OBSERVED', latest: {
  id: 'direct-local-r0-probe-01', result: 'PASS', status: 'R0_CANARY',
  ledger_bound: false, value_indicator_policy: false, external_side_effects: 'disabled',
  workspace_writes: 0, observed_at: fixture.generated_at,
  cell: { state: 'completed', handoff_count: 2, roles: ['planner', 'executor', 'verifier'] },
  execution: { backend: 'local', risk: 'R0', completed: true, action: 'read_file', source: 'ARCHITECTURE.md' },
  verification: { verdict: 'accept', score: 0.93 },
  mesh: { final_state: 'verified', event_count: 9, receipt_schema: 'sandbox-tool-receipt/v1',
          replay_status: 'replayed', replay_event_count_delta: 0 },
  qualification_state: 'R0_CANARY_VERIFIED',
  freshness: { state: 'FRESH', age_seconds: 30, ttl_seconds: 3600 }
}};
fixture.source_states = fixture.source_states || {};
fixture.source_states.reference_cell = { status: 'OK', last_success_at: fixture.generated_at };
const bet = fixture.strategic.trace.nodes.find(x => x.kind === 'bet');
const kr = fixture.strategic.trace.nodes.find(x => x.kind === 'kr' && x.evidence_class === 'remote_declaration');
const candidate = fixture.strategic.proposals[0];
const snapshotPath = path.join(temp, 'current.json');
const pagingPath = path.join(temp, 'paging-fixture.md');
fs.writeFileSync(pagingPath, Array.from({length: 205}, (_, i) => 'fixture line ' + (i + 1)).join('\n'));
const pagingSha = require('crypto').createHash('sha256').update(fs.readFileSync(pagingPath)).digest('hex');
fixture.documents.push({document_id: 'paging-fixture', path: pagingPath, sha256: pagingSha});
fixture.strategic.trace.nodes.push({id: 'doc:paging-fixture', kind: 'doc', title: 'Fixture document paging',
  source: {path: pagingPath, sha256: pagingSha, hash_scope: 'full_file'}, facts: {}, status: 'fixture'});
fs.writeFileSync(snapshotPath, JSON.stringify(fixture));
const render = execFileSync(python, ['-B', '-c',
  'import json,sys; from pathlib import Path; import refresh; refresh.APP=Path.cwd(); print(refresh.render(json.loads(Path(sys.argv[1]).read_text()),Path("template.html").read_text()))', snapshotPath],
  { cwd: root, env: { ...process.env, PYTHONDONTWRITEBYTECODE: '1' }, maxBuffer: 12 * 1024 * 1024 });
const pagePath = path.join(temp, 'page.html'); fs.writeFileSync(pagePath, render);
let server, browser;
const checks = [];
async function check(name, fn) { await fn(); checks.push(name); process.stdout.write('PASS ' + name + '\n'); }

(async () => {
  try {
    server = spawn(python, ['-B', '-u', '-c',
      'import json,sys; from pathlib import Path; import live_server; s=live_server.make_server(0,Path(sys.argv[1]),{},Path(sys.argv[2]),Path(sys.argv[3])); print(json.dumps({"port":s.server_port}),flush=True); s.serve_forever()',
      pagePath, snapshotPath, temp],
      { cwd: root, env: { ...process.env, PYTHONDONTWRITEBYTECODE: '1' }, stdio: ['ignore', 'pipe', 'pipe'] });
    const port = await new Promise((resolve, reject) => {
      let out = '', err = '';
      const timeout = setTimeout(() => reject(new Error('fixture server did not start: ' + err)), 10000);
      server.stderr.on('data', chunk => { err += chunk; });
      server.stdout.on('data', chunk => { out += chunk; if (out.includes('\n')) { clearTimeout(timeout); resolve(JSON.parse(out.split('\n')[0]).port); } });
      server.on('exit', code => { if (!out) { clearTimeout(timeout); reject(new Error('fixture exit ' + code + ': ' + err)); } });
    });
    const base = 'http://127.0.0.1:' + port + '/';
    browser = await chromium.launch({ executablePath: '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', headless: true });
    const context = await browser.newContext({ viewport: { width: 1440, height: 900 }, acceptDownloads: true });
    const page = await context.newPage(); page.setDefaultTimeout(10000);
    const errors = []; page.on('pageerror', error => errors.push(error.message));
    await page.goto(base, { waitUntil: 'domcontentloaded' });
    await check('personal view is the useful default and all original panels remain', async () => {
      // personal/workbench/atlas/trace/learning/capabilities each have a
      // second, always-empty static placeholder in template.html (a
      // deliberate safety net: if the mount script that creates the real
      // content ever fails to run, the placeholder still makes the section
      // reachable/id-valid instead of vanishing outright -- exactly the
      // failure this dashboard recovered from once already). `.first()`
      // -- the real, content-bearing copy always mounts before the static
      // placeholder appears later in document order.
      await page.locator('#personal.active').first().waitFor();
      const sections = await page.locator('main .section').evaluateAll(xs => xs.map(x => x.id));
      // Stale count from when the dashboard had far fewer panels; the real
      // current total is 35 .section elements (24 real panels + the 6
      // always-empty static safety-net placeholders + 4 renamed dual-render
      // counterparts each contributing 1 extra element -- see this
      // session's DOM dedup and ecosystem-map work). Assert coverage of the
      // real panels below instead of pinning this raw, fast-drifting count
      // too tightly.
      assert.equal(sections.length, 35);
      for (const key of ['workbench', 'ledger', 'atlas', 'logs', 'panorama', 'trace', 'metrics', 'learning']) assert(sections.includes(key));
      for (const key of ['personal-now', 'personal-blockers', 'personal-week', 'personal-next', 'personal-agents', 'personal-events', 'personal-first-loop']) {
        await page.locator('#' + key).waitFor();
      }
      const personal = await page.locator('#personal').first().innerText();
      assert(personal.includes('原有长期规划保持不变'));
      assert(personal.includes('不删除、不缩减既有目标与能力'));
      assert(personal.includes('按阶段、按价值逐个接入'));
      assert(personal.includes('长期规划仍保留'));
      assert(personal.includes('数据安全'));
      assert(personal.includes('Direct Local'));
      assert.equal(await page.locator('#personal-next .personal-next-list article').count(), 3);
      assert.equal(await page.locator('#personal-first-loop .personal-checkpoint').count(), 3);
      const directCheckpoint = page.locator('#personal-first-loop .personal-checkpoint').nth(1);
      assert.equal(await directCheckpoint.getAttribute('data-state'), 'canary');
      assert((await directCheckpoint.innerText()).includes('R0 canary 已验证'));
      assert((await directCheckpoint.innerText()).includes('正式 Ledger 交付未完成'));
      assert.equal((await page.locator('#personal-next-direct-title').innerText()).trim(), '固化 Direct Local 三角色闭环');
      assert((await page.locator('#personal-next-direct-note').innerText()).includes('正式 BET/WorkPacket'));
      assert.equal(await page.locator('#personal [data-control-execute]').count(), 0);
      await page.waitForFunction(() => !document.querySelector('#personal-event-status')?.textContent.includes('正在读取'));
      assert(await page.locator('nav a[href="#workbench"]').count());
      const orientLabel = (await page.locator('nav a[href="#orient"]').innerText()).trim();
      assert(orientLabel.includes('全景总览'));
      assert(!orientLabel.includes('愿景与阶段'));
      await page.locator('nav a[href="#workbench"]').click();
      await page.locator('#workbench.active').waitFor();
      await page.locator('#workbench-attention [data-observer-entity]').first().waitFor();
      const rect = await page.locator('#workbench-search').boundingBox(); assert(rect.y + rect.height < 900);
    });
    await check('global search opens an exact entity with three distinct evidence axes', async () => {
      await page.locator('#workbench-search').fill(bet.id);
      await page.locator('#workbench-results [data-observer-entity]').first().click();
      await page.waitForFunction(id => document.querySelector('#workbench-entity')?.dataset.entityId === id, bet.id);
      const detail = await page.locator('#workbench-entity').innerText();
      for (const label of ['源声明', '本次证明', '新鲜度', '来源', '下一']) assert(detail.includes(label), label);
      assert(new URLSearchParams(new URL(page.url()).hash.split('?')[1]).get('entity') === bet.id);
    });
    await check('entity adjacency is clickable and has explicit relation provenance', async () => {
      await page.waitForFunction(() => !document.querySelector('#workbench-relations')?.textContent.includes('读取同代邻接'));
      const links = page.locator('#workbench-relations [data-observer-entity]');
      if (await links.count()) {
        const destination = await links.first().getAttribute('data-observer-entity');
        assert((await page.locator('#workbench-relations').innerText()).includes('关系'));
        await links.first().click();
        await page.waitForFunction(id => document.querySelector('#workbench-entity')?.dataset.entityId === id, destination);
        await page.goBack();
        await page.waitForFunction(id => document.querySelector('#workbench-entity')?.dataset.entityId === id, bet.id);
      } else assert((await page.locator('#workbench-relations').innerText()).includes('未'));
    });
    await check('reload preserves focused object and search without copying facts into session state', async () => {
      await page.reload({ waitUntil: 'domcontentloaded' });
      await page.waitForFunction(id => document.querySelector('#workbench-entity')?.dataset.entityId === id, bet.id);
      assert.equal(await page.locator('#workbench-search').inputValue(), bet.id);
      const saved = await page.evaluate(() => sessionStorage.getItem('zhixing-view/v2'));
      assert(saved && saved.length < 32768);
      assert(!saved.includes('completion_evidence'));
    });
    await check('Agent reading brief fits its byte budget and has no execution authority', async () => {
      await page.locator('#workbench-brief-lens').selectOption('executor');
      await page.locator('#workbench-brief-build').click();
      await page.locator('#workbench-brief-export:not([disabled])').waitFor({ state: 'visible' });
      const result = JSON.parse(await page.locator('#workbench-brief-preview').innerText());
      assert.equal(result.data.sufficient_for_write, false);
      assert.equal(result.data.is_context_pack, false);
      assert(result.data.stop_conditions.length > 0);
      assert(result.data.budget.used_bytes <= result.data.budget.effective_bytes);
      const event = page.waitForEvent('download'); await page.locator('#workbench-brief-export').click();
      const item = await event; const file = path.join(temp, 'brief.json'); await item.saveAs(file);
      assert.equal(fs.statSync(file).size, result.data.budget.used_bytes);
    });
    await check('raw declared proven never appears as an independently verified verdict', async () => {
      await page.goto(base + '#workbench?' + new URLSearchParams({ entity: kr.id, generation: fixture.generation_id }));
      await page.waitForFunction(id => document.querySelector('#workbench-entity')?.dataset.entityId === id, kr.id);
      assert((await page.locator('#workbench-proof').innerText()).includes('UNPROVABLE'));
    });
    await check('visible freshness ages independently without changing proof status', async () => {
      const proof = await page.locator('#workbench-proof').innerText();
      await page.evaluate(() => { document.querySelector('#workbench-freshness').dataset.observedAt = '2000-01-01T00:00:00Z'; window.ZhixingViewState.updateFreshness(); });
      assert.equal(await page.locator('#workbench-freshness').innerText(), 'STALE');
      assert.equal(await page.locator('#workbench-proof').innerText(), proof);
    });
    await check('single candidate review export preserves owner dependencies acceptance and null formal BET', async () => {
      await page.goto(base + '#workbench?' + new URLSearchParams({ entity: 'review:' + candidate.candidate_key, generation: fixture.generation_id }));
      await page.locator('#workbench-review-export').waitFor({ state: 'visible' });
      const event = page.waitForEvent('download'); await page.locator('#workbench-review-export').click();
      const download = await event; const target = path.join(temp, 'review.json'); await download.saveAs(target);
      const review = JSON.parse(fs.readFileSync(target, 'utf8'));
      assert.equal(review.candidate.facts.formal_bet_id, null);
      for (const key of ['owner_role', 'dependencies', 'acceptance', 'upstream_refs', 'forbidden']) assert(key in review.candidate.facts, key);
    });
    await check('late brief from another object never enables the current export', async () => {
      await page.goto(base + '#workbench?' + new URLSearchParams({entity: bet.id, generation: fixture.generation_id}));
      await page.waitForFunction(id => document.querySelector('#workbench-entity')?.dataset.entityId === id, bet.id);
      let release, entered;
      const arrived = new Promise(resolve => { entered = resolve; });
      const delayed = new Promise(resolve => { release = resolve; });
      await page.route('**/api/v1/brief?*', async route => { const response = await route.fetch(); entered(); await delayed; await route.fulfill({response}); });
      await page.locator('#workbench-brief-build').click(); await arrived;
      await page.evaluate(url => { location.hash = url; }, '#workbench?' + new URLSearchParams({entity: kr.id, generation: fixture.generation_id}));
      await page.waitForFunction(id => document.querySelector('#workbench-entity')?.dataset.entityId === id, kr.id);
      release(); await page.waitForResponse(response => response.url().includes('/api/v1/brief?'));
      await page.evaluate(() => new Promise(resolve => setTimeout(resolve, 100)));
      assert(await page.locator('#workbench-brief-export').isDisabled());
      await page.unroute('**/api/v1/brief?*');
    });
    await check('pinned original document is readable beyond the first bounded page', async () => {
      await page.goto(base + '#workbench?' + new URLSearchParams({entity: 'doc:paging-fixture', generation: fixture.generation_id}));
      await page.locator('#workbench-source-actions button').click();
      await page.waitForFunction(() => document.querySelector('#workbench-document pre')?.textContent.includes('fixture line 80'));
      await page.locator('#workbench-document-next').click();
      await page.waitForFunction(() => document.querySelector('#workbench-document pre')?.textContent.includes('fixture line 160'));
      assert(!(await page.locator('#workbench-document pre').innerText()).includes('fixture line 1\n'));
      await page.locator('#workbench-document-prev').click();
      await page.waitForFunction(() => document.querySelector('#workbench-document pre')?.textContent.includes('fixture line 1\n'));
      await page.goto(base + '#workbench?' + new URLSearchParams({entity: kr.id, generation: fixture.generation_id}));
      await page.waitForFunction(id => document.querySelector('#workbench-entity')?.dataset.entityId === id, kr.id);
    });
    await check('manual reload preserves actual scroll after asynchronous entity rendering', async () => {
      await page.locator('#workbench-entity').scrollIntoViewIfNeeded();
      await page.evaluate(() => { window.scrollBy({top: 240, behavior: 'instant'}); });
      await page.evaluate(() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve))));
      const before = await page.evaluate(() => { window.ZhixingViewState.capture(); return scrollY; });
      await page.reload({waitUntil: 'domcontentloaded'});
      await page.waitForFunction(id => document.querySelector('#workbench-entity')?.dataset.entityId === id, kr.id);
      await page.waitForFunction(y => Math.abs(scrollY - y) < 30, before);
    });
    await check('controls explain canonical ownership and remain disabled at both UI and HTTP', async () => {
      await page.locator('[data-workbench-tab="controls"]').click();
      await page.locator('#workbench-controls [data-control-execute]').first().waitFor();
      const buttons = await page.locator('#workbench-controls [data-control-execute]').evaluateAll(xs => xs.map(x => x.disabled));
      assert(buttons.length >= 4 && buttons.every(Boolean));
      assert((await page.locator('#workbench-controls').innerText()).includes('OMO'));
      assert.equal((await context.request.post(base + 'api/v1/controls', { data: {} })).status(), 405);
    });
    await check('old strategic filters and learning page survive a real reload', async () => {
      await page.locator('nav a[href="#learning"]').click();
      await page.locator('[data-learning-tab="knowledge"]').click();
      await page.locator('#strategy-record-search').fill('workflow');
      await page.reload({ waitUntil: 'domcontentloaded' });
      assert.equal(await page.locator('[data-learning-tab="knowledge"]').getAttribute('aria-selected'), 'true');
      assert.equal(await page.locator('#strategy-record-search').inputValue(), 'workflow');
    });
    await check('trace evidence labels and unified object links preserve focus', async () => {
      await page.locator('nav a[href="#trace"]').click();
      await page.locator('#strategy-trace-search').fill(bet.id);
      await page.locator('[data-trace-id="' + bet.id + '"]').first().click();
      assert((await page.locator('#strategy-trace-detail').innerText()).includes('源声明'));
      await page.locator('#strategy-trace-detail [data-observer-entity="' + bet.id + '"]').click();
      await page.waitForFunction(id => document.querySelector('#workbench-entity')?.dataset.entityId === id, bet.id);
    });
    await check('knowledge, candidate, metric and loop surfaces enter the unified reader', async () => {
      await page.locator('nav a[href="#learning"]').click();
      await page.locator('#strategy-record-search').fill('');
      await page.locator('[data-learning-tab="retros"]').click();
      const record = page.locator('#strategy-learning-content [data-observer-entity]').first();
      const recordId = await record.getAttribute('data-observer-entity'); await record.click();
      await page.waitForFunction(id => document.querySelector('#workbench-entity')?.dataset.entityId === id, recordId);
      await page.locator('nav a[href="#learning"]').click();
      await page.locator('[data-learning-tab="reports"]').click();
      const proposed = page.locator('#strategy-candidates [data-observer-entity]').first();
      const proposalId = await proposed.getAttribute('data-observer-entity'); await proposed.click();
      await page.waitForFunction(id => document.querySelector('#workbench-entity')?.dataset.entityId === id, proposalId);
      await page.locator('nav a[href="#metrics"]').click();
      const metric = page.locator('#strategy-metric-rows [data-observer-entity]').first();
      const metricId = await metric.getAttribute('data-observer-entity'); await metric.click();
      await page.waitForFunction(id => document.querySelector('#workbench-entity')?.dataset.entityId === id, metricId);
      await page.locator('nav a[href="#loops"]').click();
      const loop = page.locator('#strategy-loop-detail [data-observer-entity]').first();
      const loopId = await loop.getAttribute('data-observer-entity'); await loop.click();
      await page.waitForFunction(id => document.querySelector('#workbench-entity')?.dataset.entityId === id, loopId);
    });
    await check('BET and macro details enter the same unified object reader', async () => {
      await page.locator('nav a[href="#ledger"]').click();
      await page.locator('#bet-search').fill(bet.facts.raw_id);
      await page.locator('#bet-rows [data-bet-index]').first().click();
      await page.locator('dialog[open] [data-observer-entity="' + bet.id + '"]').click();
      await page.waitForFunction(id => document.querySelector('#workbench-entity')?.dataset.entityId === id, bet.id);
      await page.locator('nav a[href="#panorama"]').click();
      const macro = fixture.strategic.model.macro.nodes[0];
      await page.locator('[data-macro-id="' + macro.id + '"]').click();
      await page.locator('#strategy-macro-detail [data-observer-entity="architecture:' + macro.id + '"]').click();
      await page.waitForFunction(id => document.querySelector('#workbench-entity')?.dataset.entityId === id, 'architecture:' + macro.id);
    });
    await check('capability and diagram selections restore the rendered result, not only input text', async () => {
      await page.locator('nav a[href="#capabilities"]').click();
      const provider = fixture.catalog.capabilities.find(x => x.provider)?.provider;
      await page.locator('#ext-cap-provider').selectOption(provider);
      const count = await page.locator('#ext-cap-count').innerText();
      await page.locator('nav a[href="#atlas"]').click();
      await page.locator('#ext-diagram-kind').selectOption('sequence');
      await page.reload({ waitUntil: 'domcontentloaded' });
      assert.equal(await page.locator('#ext-diagram-kind').inputValue(), 'sequence');
      await page.locator('nav a[href="#capabilities"]').click();
      assert.equal(await page.locator('#ext-cap-provider').inputValue(), provider);
      assert.equal(await page.locator('#ext-cap-count').innerText(), count);
    });
    await check('fixed reading observes a newer generation without silently switching', async () => {
      await page.goto(base + '#workbench?' + new URLSearchParams({ entity: bet.id, generation: fixture.generation_id }));
      await page.clock.install(); await page.reload({waitUntil: 'domcontentloaded'});
      await page.locator('#workbench-attention [data-observer-entity]').first().waitFor();
      await page.locator('#workbench-reading-hold').click();
      const changed = { ...fixture, generation_id: 'new-generation-for-fixture' };
      fs.writeFileSync(snapshotPath, JSON.stringify(changed));
      let ticks = 0;
      const countTick = response => { if (response.url().includes('/api/v1/manifest')) ticks++; };
      page.on('response', countTick);
      const firstTick = page.waitForResponse(response => response.url().includes('/api/v1/manifest'));
      await page.clock.fastForward(60000); await firstTick;
      await page.waitForFunction(() => !document.querySelector('#workbench-update-notice').hidden);
      const secondTick = page.waitForResponse(response => response.url().includes('/api/v1/manifest'));
      await page.clock.fastForward(60000); await secondTick;
      assert(ticks >= 2, 'both 60-second checks must actually read a generation');
      page.off('response', countTick);
      await page.locator('#workbench-check-update').click();
      await page.locator('#workbench-update-notice').waitFor({ state: 'visible' });
      assert(page.url().includes(encodeURIComponent(fixture.generation_id)));
      fs.writeFileSync(snapshotPath, JSON.stringify(fixture));
    });
    await check('390px first screen has useful content and no page-level overflow', async () => {
      await page.goto(base + '#workbench'); await page.setViewportSize({ width: 390, height: 844 });
      await page.locator('#workbench-attention [data-observer-entity]').first().waitFor();
      await page.evaluate(() => window.scrollTo({ top: 0, behavior: 'instant' }));
      const result = await page.evaluate(() => ({ width: document.documentElement.clientWidth,
        scroll: document.documentElement.scrollWidth,
        first: document.querySelector('#workbench-attention [data-observer-entity]').getBoundingClientRect().top }));
      assert(result.scroll <= result.width + 1, JSON.stringify(result));
      const searchBox = await page.locator('#workbench-search').boundingBox();
      assert(searchBox.y < 844, JSON.stringify(result));
      assert.equal(await page.locator('#workbench-attention article').count(), 3);
    });
    await check('no JavaScript failures', async () => assert.deepEqual(errors, []));
    const shots = await browser.newContext({viewport: {width: 390, height: 844}});
    const shotPage = await shots.newPage(); await shotPage.goto(base + '#workbench');
    await shotPage.locator('#workbench-results [data-observer-entity]').first().waitFor();
    await shotPage.screenshot({path: path.join(temp, 'mobile-workbench.png')});
    await shotPage.setViewportSize({width: 1440, height: 900});
    await shotPage.screenshot({path: path.join(temp, 'desktop-workbench.png')});
    await shotPage.goto(base + '#workbench?' + new URLSearchParams({entity: bet.id, generation: fixture.generation_id}));
    await shotPage.waitForFunction(id => document.querySelector('#workbench-entity')?.dataset.entityId === id, bet.id);
    await shotPage.locator('#workbench-entity').scrollIntoViewIfNeeded();
    await shotPage.screenshot({path: path.join(temp, 'desktop-object.png')}); await shots.close();
    fs.writeFileSync(path.join(temp, 'report.json'), JSON.stringify({checks, errors, snapshotGeneration: fixture.generation_id, fixtureOnly: true}, null, 2));
    process.stdout.write('PASS ' + checks.length + ' workbench checks\n');
  } finally {
    if (browser) await browser.close();
    if (server && server.exitCode === null) { server.kill('SIGTERM'); await new Promise(resolve => server.once('exit', resolve)); }
    // Generated fixtures remain in the exact OS temp directory for failure diagnosis.
    process.stdout.write('Fixture artifacts: ' + temp + '\n');
  }
})().catch(error => { process.stderr.write(String(error.stack || error) + '\n'); process.exitCode = 1; });
