'use strict';
// Live observation-only verification. Writes exact-time QA artifacts, no source facts.
const fs = require('fs'), path = require('path'), crypto = require('crypto'), assert = require('assert/strict');
const {chromium} = require(require('os').homedir() + '/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const root = __dirname, base = 'http://127.0.0.1:43191/', workbenchUrl = base + '#workbench';
const out = fs.mkdtempSync(path.join(root, 'workbench-live-qa-'));
const report = {kind: 'live-observer-qa-not-operational-admission', at: new Date().toISOString(), checks: [], errors: [], files: []};
const digest = data => crypto.createHash('sha256').update(data).digest('hex');
let browser;
async function check(name, fn) { const evidence = await fn(); report.checks.push({name, pass: true, evidence}); console.log('PASS ' + name); }
(async () => {
  try {
    browser = await chromium.launch({executablePath: '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', headless: true});
    const context = await browser.newContext({viewport: {width: 1440, height: 1000}, acceptDownloads: true});
    const page = await context.newPage(); page.setDefaultTimeout(12000);
    page.on('pageerror', error => report.errors.push(error.message));
    const response = await page.goto(workbenchUrl, {waitUntil: 'domcontentloaded'});
    report.html_sha256 = digest(await response.body());
    const generation = await page.evaluate(() => D.generation_id); report.generation = generation;
    const read = async (operation, params = {}) => {
      const reply = await context.request.get(base + 'api/v1/' + operation + '?' + new URLSearchParams({generation, ...params}));
      const raw = await reply.body(); assert.equal(reply.status(), 200, raw.toString());
      const data = JSON.parse(raw); assert.equal(data.generation_id, generation);
      assert.equal(data.read_only, true); assert(raw.length <= 131072); return {raw, data};
    };
    await check('live server attests both deployed modules and single loopback identity', async () => {
      const health = await (await context.request.get(base + 'health')).json();
      assert.equal(health.script_sha256, digest(fs.readFileSync(path.join(root, 'live_server.py'))));
      assert.equal(health.query_code_sha256, digest(fs.readFileSync(path.join(root, 'observatory_query.py'))));
      assert.equal(health.read_only, true); assert.equal(health.bind, '127.0.0.1'); return health;
    });
    await check('manifest summary and rendered HTML use one exact generation', async () => {
      const manifest = (await read('manifest')).data, summary = (await read('summary')).data;
      assert(manifest.data.documentation.agent_reading.endsWith('AGENT-READING.md'));
      assert.equal(summary.data.sufficient_for_write, false);
      await page.locator('#workbench-results [data-observer-entity]').first().waitFor();
      return {generation, entities: summary.data.entities_known, coverage: summary.data.coverage, source_states: summary.data.source_states};
    });
    const search = (await read('search', {kind: 'bet', limit: '1'})).data.data;
    const id = search.items[0].id;
    await check('BET opens in unified reader with source proof and freshness separated', async () => {
      await page.locator('#workbench-search').fill(id);
      await page.locator('#workbench-results [data-observer-entity]').first().click();
      await page.waitForFunction(id => document.querySelector('#workbench-entity').dataset.entityId === id, id);
      const value = (await read('entity', {id})).data.data.entity;
      assert.equal(value.proof_basis, 'published_projection_not_independent_reverification');
      return {id, declared_status: value.declared_status, proof_state: value.proof_state, freshness: value.freshness};
    });
    await check('agent brief uses actual wire budget with no ContextPack or execution grant', async () => {
      const {raw, data} = await read('brief', {id, budget_bytes: '16384', lens: 'executor'});
      assert.equal(data.data.is_context_pack, false); assert.equal(data.data.sufficient_for_write, false);
      assert.equal(raw.length, data.data.budget.used_bytes); assert(raw.length <= 16384);
      return {bytes: raw.length, required_missing: data.data.required_missing, omissions: data.data.omissions};
    });
    await check('live review candidates resolve explicit gap or conflict provenance', async () => {
      const candidates = (await read('search', {kind: 'review_candidate', limit: '1'})).data.data.items;
      assert(candidates.length); const candidate = candidates[0];
      const neighbors = (await read('neighbors', {id: candidate.id})).data.data;
      assert(neighbors.edges.length > 0); assert(neighbors.edges.some(edge => edge.relation_basis === 'explicit_advisory_reference'));
      return {id: candidate.id, relations: neighbors.edges.length, unresolved: neighbors.unresolved_refs};
    });
    await check('live fixed-document reader validates exact original bytes', async () => {
      const doc = await page.evaluate(() => D.documents.find(item => item.document_id === 'ZX-DOC-AGENT-OS-LIVE-GUIDE-001'));
      assert(doc); const {data} = await read('document', {id: doc.document_id, expected_sha256: doc.sha256, max_lines: '20'});
      assert.equal(data.data.source.sha256, digest(fs.readFileSync(doc.path)));
      return {id: doc.document_id, hash: data.data.source.sha256, lines: data.data.end_line};
    });
    await check('mutation methods remain rejected and controls remain visibly disabled', async () => {
      await page.locator('[data-workbench-tab="controls"]').click();
      await page.locator('#workbench-controls [data-control-execute]').first().waitFor();
      assert((await page.locator('#workbench-controls [data-control-execute]').evaluateAll(xs => xs.map(x => x.disabled))).every(Boolean));
      assert.equal((await context.request.post(base + 'api/v1/controls', {data:{}})).status(), 405);
    });
    await check('previous observation is available without claiming business deletion', async () => {
      const previous = JSON.parse(fs.readFileSync(path.join(root, 'previous-snapshot.json')));
      const {data} = await read('changes', {from_generation: previous.generation_id});
      assert(data.data.scope.includes('not_business_deletion')); return data.data.counts;
    });
    await check('keyboard entry and 200-percent-equivalent responsive viewport remain usable', async () => {
      const zoom = await browser.newContext({viewport:{width:720,height:450}}), zp = await zoom.newPage();
      await zp.goto(workbenchUrl); await zp.locator('#workbench-results [data-observer-entity]').first().waitFor();
      await zp.keyboard.press('Tab');
      assert(['A', 'BUTTON', 'INPUT', 'SELECT'].includes(await zp.evaluate(() => document.activeElement.tagName)));
      assert(await zp.evaluate(() => document.documentElement.scrollWidth <= document.documentElement.clientWidth + 1));
      await zp.screenshot({path:path.join(out, 'zoom-equivalent-720.png')}); await zoom.close();
      return {layout_viewport: '720x450', basis: '1440x900 at 2x-equivalent CSS viewport; not OS assistive technology certification'};
    });
    await check('mobile workbench is searchable readable and has no horizontal page overflow', async () => {
      const mobile = await browser.newContext({viewport:{width:390,height:844}}), mp = await mobile.newPage();
      await mp.goto(workbenchUrl); await mp.locator('#workbench-results [data-observer-entity]').first().waitFor();
      const bounds = await mp.evaluate(() => ({width:document.documentElement.clientWidth, scroll:document.documentElement.scrollWidth, search:document.querySelector('#workbench-search').getBoundingClientRect().top}));
      assert(bounds.scroll <= bounds.width + 1); assert(bounds.search < 844);
      await mp.screenshot({path:path.join(out, 'mobile.png')}); await mobile.close(); return bounds;
    });
    const clean = await context.newPage(); await clean.goto(workbenchUrl); await clean.locator('#workbench-results [data-observer-entity]').first().waitFor();
    await clean.screenshot({path:path.join(out, 'desktop.png')});
    await check('no JavaScript failure in the actual published workbench', async () => assert.deepEqual(report.errors, []));
    report.result = 'PASS';
  } catch (error) { report.result = 'FAIL'; report.error = String(error.stack || error); process.exitCode = 1; }
  finally {
    if(browser) await browser.close();
    for(const file of fs.readdirSync(out)) report.files.push({file,sha256:digest(fs.readFileSync(path.join(out,file)))});
    fs.writeFileSync(path.join(out, 'report.json'), JSON.stringify(report,null,2));
    console.log(JSON.stringify({result:report.result, checks:report.checks.length, report:path.join(out,'report.json'), error:report.error}));
  }
})();
