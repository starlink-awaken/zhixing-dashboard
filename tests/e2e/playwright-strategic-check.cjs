/* Independent real-browser QA for the local strategic observatory. QA artifacts only. */
'use strict';

const assert = require('assert/strict');
const crypto = require('crypto');
const fs = require('fs');
const path = require('path');
const { chromium } = require(require('os').homedir() + '/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');

const ROOT = require('os').homedir() + '/.local/share/zhixing-dashboard';
const BASE = 'http://127.0.0.1:43191/';
const CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
const STAMP = new Date().toISOString().replace(/[-:]/g, '').replace(/\.\d+Z$/, 'Z');
const ARTIFACTS = path.join(ROOT, `strategic-qa-${STAMP}`);
const started = Date.now();
const report = {
  schema: 'zhixing-strategic-browser-qa/v1',
  started_at: new Date().toISOString(),
  url: BASE,
  browser: 'Installed Google Chrome via Playwright; isolated ephemeral context; no user profile',
  authority: 'read_only_browser_qa',
  source_mutations: false,
  checks: [], screenshots: [], downloads: [], requests: [],
  browser_errors: [], failed_requests: [], result: 'RUNNING'
};
let browser;
let context;
let page;

fs.mkdirSync(ARTIFACTS, { recursive: false });

function sha256(input) {
  return crypto.createHash('sha256').update(input).digest('hex');
}

function firstInteger(text) {
  const match = String(text).match(/\d+/);
  return match ? Number(match[0]) : NaN;
}

function flattenReports(input, visited = new Set(), depth = 0) {
  if (!input || typeof input !== 'object' || depth > 5 || visited.has(input)) return [];
  visited.add(input);
  if (Array.isArray(input)) return input.flatMap(item => flattenReports(item, visited, depth + 1));
  if (input.id) return [input];
  return Object.values(input).flatMap(item => flattenReports(item, visited, depth + 1));
}

async function qa(name, action) {
  const checkStarted = Date.now();
  try {
    const evidence = await action();
    report.checks.push({ name, ok: true, duration_ms: Date.now() - checkStarted, evidence });
    console.log(`PASS ${name}`);
    return evidence;
  } catch (error) {
    const rendered = String(error && (error.stack || error));
    report.checks.push({ name, ok: false, duration_ms: Date.now() - checkStarted, error: rendered });
    console.error(`FAIL ${name}\n${rendered}`);
    return undefined;
  }
}

async function nav(id) {
  const link = page.locator(`nav a[href="#${id}"]`);
  if (await link.count() === 1) {
    if (await link.isVisible()) await link.click();
    else await link.evaluate(node => node.click());
  } else {
    await page.evaluate(route => { location.hash = route; }, id);
  }
  await page.locator(`#${id}`).waitFor({ state: 'visible' });
  assert.equal(await page.evaluate(route => location.hash === `#${route}`, id), true, `hash did not become #${id}`);
  await page.evaluate(() => window.scrollTo({ top: 0, behavior: 'instant' }));
}

async function shot(name, { top = false } = {}) {
  if (top) {
    await page.evaluate(() => {
      const sources = document.getElementById('strategy-source-diagnostics');
      if (sources) sources.open = false;
      window.scrollTo({ top: 0, behavior: 'instant' });
    });
    assert.ok(await page.evaluate(() => scrollY <= 1), `${name}: screenshot did not return to page top`);
  }
  const target = path.join(ARTIFACTS, `${name}.png`);
  await page.screenshot({ path: target, fullPage: false, animations: 'disabled' });
  const body = fs.readFileSync(target);
  report.screenshots.push({ name, path: target, bytes: body.length, sha256: sha256(body) });
}

async function saveDownload(buttonSelector, stem) {
  const pending = page.waitForEvent('download');
  await page.locator(buttonSelector).click();
  const download = await pending;
  const suggested = download.suggestedFilename();
  const target = path.join(ARTIFACTS, `${stem}-${path.basename(suggested)}`);
  await download.saveAs(target);
  const body = fs.readFileSync(target);
  const entry = { stem, suggested_filename: suggested, path: target, bytes: body.length, sha256: sha256(body) };
  report.downloads.push(entry);
  return { entry, body };
}

async function recordCountFor(tab) {
  await page.locator(`[data-learning-tab="${tab}"]`).click();
  const text = await page.locator('#strategy-record-count').innerText();
  return { text, cards: await page.locator('#strategy-learning-content .strategy-record').count() };
}

(async () => {
  try {
    browser = await chromium.launch({ executablePath: CHROME, headless: true });
    context = await browser.newContext({
      viewport: { width: 1440, height: 1000 },
      acceptDownloads: true,
      locale: 'zh-CN',
      timezoneId: 'Asia/Shanghai'
    });
    page = await context.newPage();
    page.setDefaultTimeout(15000);
    page.on('pageerror', error => report.browser_errors.push({ type: 'pageerror', message: error.message }));
    page.on('console', entry => {
      if (entry.type() === 'error') report.browser_errors.push({ type: 'console', message: entry.text() });
    });
    page.on('request', request => {
      if (/^https?:/.test(request.url())) report.requests.push({ method: request.method(), url: request.url() });
    });
    page.on('requestfailed', request => report.failed_requests.push({
      method: request.method(), url: request.url(), failure: request.failure()?.errorText
    }));

    const response = await page.goto(`${BASE}#panorama`, { waitUntil: 'domcontentloaded' });
    assert(response, 'root response unavailable');
    const rawHtml = await response.body();
    await page.locator('#strategy-macro-lens').waitFor();

    const frozen = await page.evaluate(() => {
      const d = JSON.parse(document.getElementById('snapshot').textContent);
      const s = d.strategic || {};
      const list = value => Array.isArray(value) ? value : [];
      const traceNodes = list(s.trace?.nodes);
      const traceEdges = list(s.trace?.edges);
      const chooseTrace = kind => traceNodes.find(node => node.kind === kind &&
        (traceEdges.some(edge => edge.from === node.id) || traceEdges.some(edge => edge.to === node.id))) ||
        traceNodes.find(node => node.kind === kind);
      const documents = list(s.documents);
      const longestDocument = documents.reduce((best, item) => list(item.sections).length > list(best?.sections).length ? item : best, null);
      const finalHeading = longestDocument && list(longestDocument.sections).at(-1);
      const finalHeadingNode = finalHeading && traceNodes.find(node => node.kind === 'heading' &&
        node.facts?.document_id === longestDocument.id && Number(node.facts?.line) === Number(finalHeading.line));
      const forbidden = [];
      const visit = (value, prefix) => {
        if (!value || typeof value !== 'object') return;
        if (Array.isArray(value)) return value.forEach((item, index) => visit(item, `${prefix}[${index}]`));
        for (const [key, item] of Object.entries(value)) {
          if (/^(prompt|private_prompt|raw_prompt|body|env|command|commands|executed_command|executed_commands)$/i.test(key)) forbidden.push(`${prefix}.${key}`);
          visit(item, `${prefix}.${key}`);
        }
      };
      visit(s, 'strategic');
      const reports = s.reports || {};
      return {
        generation_id: d.generation_id,
        generated_at: d.generated_at,
        strategic_generation_id: s.generation_id,
        strategic_observed_at: s.observed_at,
        state: s.state,
        schema: s.schema,
        projection_bytes: s.projection_bytes,
        routes: [...document.querySelectorAll('main .section')].map(section => section.id),
        macro_nodes: list(s.model?.macro?.nodes).length,
        macro_edges: list(s.model?.macro?.edges).length,
        detail_nodes: list(s.model?.macro?.detail_example?.nodes).length,
        detail_relations: list(s.model?.macro?.detail_example?.relations).length,
        loops: list(s.model?.loops).map(loop => ({ id: loop.id, declared_id: loop.declared_id, source_key: loop.source_key, section: loop.section, line: loop.line, proof_state: loop.proof_state })),
        model_conflicts: list(s.model?.contradictions),
        model_source_documents: s.model?.source_documents || {},
        r4_conflicts: list(s.model?.contradictions).filter(row => /R4/i.test([row.id, row.title].join(' '))),
        source_count: list(s.source_states).length,
        source_last: list(s.source_states).at(-1),
        source_errors: list(s.source_states).filter(item => /error|failed|unavailable|stale/i.test(String(item.status))),
        documents: documents.map(doc => ({ id: doc.id, title: doc.title, sections: list(doc.sections).length, sections_discovered: doc.sections_discovered, sections_truncated: doc.sections_truncated })),
        heading_total: documents.reduce((sum, doc) => sum + list(doc.sections).length, 0),
        heading_trace_total: traceNodes.filter(node => node.kind === 'heading').length,
        last_heading: finalHeading ? { document_id: longestDocument.id, trace_node_id: finalHeadingNode?.id, ...finalHeading } : null,
        trace_nodes: traceNodes.length,
        trace_edges: traceEdges.length,
        trace_gaps: list(s.trace?.gaps).length,
        trace_samples: ['bet', 'spec', 'run'].map(kind => {
          const node = chooseTrace(kind);
          return node ? { kind, id: node.id, title: node.title, status: node.status, facts: node.facts, source: node.source } : { kind };
        }),
        accepted_specs: traceNodes.filter(node => node.kind === 'spec' && node.status === 'accepted').map(node => ({ id: node.id, facts: node.facts })),
        metrics_count: list(s.metrics).length,
        metric_reason_inputs: list(s.metrics).map(metric => ({ id: metric.id, title: metric.title, dimension: metric.dimension, category: metric.category, evidence_class: metric.evidence_class, missing_reason: metric.missing_reason, verdict: metric.verdict })),
        weekly_metrics: list(s.metrics).filter(metric => /^value:weekly_adoption/.test(String(metric.id))),
        diagnostic_metrics: list(s.metrics).filter(metric => metric.category === 'diagnostic').map(metric => ({ id: metric.id, current: metric.current, normalization: metric.normalization })),
        record_counts: Object.fromEntries(Object.entries(s.records || {}).map(([key, rows]) => [key, list(rows).length])),
        record_last: Object.fromEntries(Object.entries(s.records || {}).map(([key, rows]) => [key, list(rows).at(-1) ? { id: list(rows).at(-1).id, title: list(rows).at(-1).title } : null])),
        knowledge_records: list(s.records?.knowledge).map(row => ({ id: row.id, kind: row.kind, title: row.title, source: row.source, observed_at: row.observed_at, relation_basis: row.relation_basis })),
        knowledge_model: s.knowledge || {},
        catalog_kind_counts: D.catalog?.counts?.by_kind || {},
        proposals: list(s.proposals),
        report_current: {
          daily: reports.current?.daily,
          weekly: reports.current?.weekly,
          phases: reports.current?.phases
        },
        report_archive: list(reports.archive),
        report_points: list(reports.history?.points),
        report_coverage: reports.history?.coverage,
        forbidden_projection_keys: forbidden
      };
    });
    report.snapshot = frozen;
    report.publication = {
      status: response.status(),
      headers: response.headers(),
      html_bytes: rawHtml.length,
      html_sha256: sha256(rawHtml),
      generation_id: frozen.generation_id,
      strategic_generation_id: frozen.strategic_generation_id,
      generated_at: frozen.generated_at,
      strategic_observed_at: frozen.strategic_observed_at
    };

    await qa('Publication is one frozen strategic generation with source hash', async () => {
      assert.equal(response.status(), 200);
      assert.equal(frozen.schema, 'zhixing-strategic-observatory/v1');
      assert.equal(frozen.generation_id, frozen.strategic_generation_id);
      assert.ok(rawHtml.length > 1_000_000);
      return report.publication;
    });

    await qa('All 22 routes preserve the original and added panels, personal hub, and workbench', async () => {
      const expected = ['personal', 'workbench', 'orient', 'panorama', 'trace', 'metrics', 'arch', 'loops', 'gov', 'ledger', 'swarm', 'value', 'next', 'atlas', 'capabilities', 'logs', 'know', 'learning', 'topology', 'knowledge-memory', 'skills-inventory', 'mof-grid'];
      assert.equal(frozen.routes.length, 22, JSON.stringify(frozen.routes));
      assert.deepEqual(new Set(frozen.routes), new Set(expected));
      for (const id of expected) await nav(id);
      await nav('panorama');
      return expected;
    });

    await qa('Macro defaults to 23-node overall view with click provenance', async () => {
      assert.equal(await page.locator('#strategy-macro-lens').inputValue(), 'overall');
      assert.equal(frozen.macro_nodes, 23);
      assert.equal(await page.locator('#strategy-macro-map [data-macro-id]').count(), frozen.macro_nodes);
      await page.locator('#strategy-macro-map [data-macro-id]').first().click();
      const detail = await page.locator('#strategy-macro-detail').innerText();
      for (const label of ['来源 key', '来源文档', '来源 SHA-256', '章节', '行号', 'design_only']) assert.ok(detail.includes(label), label);
      return { nodes: frozen.macro_nodes, edges: frozen.macro_edges };
    });

    await qa('Macro visually starts at Principal and labels remain legible at 1440px', async () => {
      const layout = await page.locator('#strategy-macro-map').evaluate(container => {
        const nodes = [...container.querySelectorAll('[data-macro-id]')].map(node => {
          const bounds = node.getBoundingClientRect();
          const label = node.querySelector('text');
          const matrix = label?.getScreenCTM();
          const labelBounds = label?.getBoundingClientRect();
          const boxBounds = node.querySelector('rect')?.getBoundingClientRect();
          return {
            id: node.getAttribute('data-macro-id'), top: bounds.top, left: bounds.left,
            effective_label_px: label && matrix ? parseFloat(getComputedStyle(label).fontSize) * Math.hypot(matrix.a, matrix.b) : null,
            label_inside_node: Boolean(labelBounds && boxBounds && labelBounds.left >= boxBounds.left && labelBounds.right <= boxBounds.right + 1 && labelBounds.bottom <= boxBounds.bottom + 1)
          };
        });
        return {
          viewport: innerWidth, document_scroll: document.documentElement.scrollWidth,
          first_band: container.querySelector('[data-macro-band]')?.getAttribute('data-macro-band'),
          nodes
        };
      });
      const principal = layout.nodes.find(node => node.id === 'Principal');
      assert.ok(principal, 'Principal node missing');
      assert.equal(layout.first_band, 'sovereignty');
      assert.equal(principal.top, Math.min(...layout.nodes.map(node => node.top)));
      assert.ok(layout.nodes.every(node => node.effective_label_px >= 11), JSON.stringify(layout.nodes));
      assert.ok(layout.nodes.every(node => node.label_inside_node), `labels cross node boundaries: ${JSON.stringify(layout.nodes.filter(node => !node.label_inside_node))}`);
      assert.ok(layout.document_scroll <= layout.viewport + 1, JSON.stringify(layout));
      await shot('panorama-default-top-1440px', { top: true });
      return layout;
    });

    await qa('Macro SVG exports a safe vector with a content hash', async () => {
      const { entry, body } = await saveDownload('#strategy-download-svg', 'macro-overall');
      const text = body.toString('utf8');
      assert.match(text, /^<svg/);
      assert.ok(text.includes('data-macro-id'));
      assert.doesNotMatch(text, /<script|private_prompt|raw_prompt/i);
      return entry;
    });

    await qa('Execution lens uses the actual 20-object detail graph', async () => {
      assert.equal(frozen.detail_nodes, 20, 'macro.detail_example.nodes must contain 20 actual objects');
      await page.locator('#strategy-macro-lens').selectOption('execution');
      const scope = await page.locator('#strategy-macro-scope').innerText();
      assert.ok(scope.includes('20 个关键执行对象'), scope);
      const renderedIds = await page.locator('#strategy-macro-map [data-macro-id]').evaluateAll(nodes => nodes.map(node => node.getAttribute('data-macro-id')));
      const actualDetailIds = await page.evaluate(() => D.strategic.model.macro.detail_example.nodes.map(node => String(node.id)));
      assert.ok(actualDetailIds.every(id => renderedIds.includes(id)), `missing detail ids: ${actualDetailIds.filter(id => !renderedIds.includes(id)).join(', ')}`);
      return { detail_nodes: frozen.detail_nodes, detail_relations: frozen.detail_relations, rendered_nodes: renderedIds.length };
    });

    await qa('Every discovered document heading is indexed without silent truncation', async () => {
      const mismatches = frozen.documents.filter(doc => doc.sections !== doc.sections_discovered || Number(doc.sections_truncated || 0) !== 0);
      assert.deepEqual(mismatches, []);
      assert.equal(frozen.heading_trace_total, frozen.heading_total);
      return { documents: frozen.documents.length, headings: frozen.heading_total };
    });

    await qa('Last indexed heading is searchable, clickable, and source-navigable', async () => {
      await nav('trace');
      const heading = frozen.last_heading;
      assert.ok(heading && heading.title, 'no indexed heading target');
      assert.ok(heading.trace_node_id, 'last heading has no trace node identity');
      await page.locator('#strategy-trace-search').fill(heading.trace_node_id);
      const button = page.locator('#strategy-trace-tree [data-trace-id]').filter({ hasText: heading.trace_node_id }).first();
      await button.click();
      const detail = await page.locator('#strategy-trace-detail').innerText();
      assert.ok(detail.includes(heading.title));
      assert.ok(detail.includes(`line ${heading.line}`));
      assert.ok((await page.locator('#strategy-document-tree').innerText()).includes(heading.title));
      return heading;
    });

    await qa('Real BET, Spec, and Run search expose upstream/downstream provenance', async () => {
      const evidence = [];
      for (const sample of frozen.trace_samples) {
        assert.ok(sample.id, `missing ${sample.kind} sample`);
        await page.locator('#strategy-trace-search').fill(sample.title || sample.id);
        const button = page.locator('#strategy-trace-tree [data-trace-id]').filter({ hasText: sample.id }).first();
        await button.click();
        const detail = await page.locator('#strategy-trace-detail').innerText();
        for (const label of ['上游 upstream', '下游 downstream', '来源', 'SHA-256', '来源观测']) assert.ok(detail.includes(label), `${sample.kind}: ${label}`);
        assert.ok(detail.includes(sample.id));
        evidence.push({ kind: sample.kind, id: sample.id });
      }
      await page.locator('#strategy-trace-search').fill('');
      return evidence;
    });

    await qa('Accepted Spec view identity is digest-and-version bound', async () => {
      assert.ok(frozen.accepted_specs.length > 0);
      for (const spec of frozen.accepted_specs) {
        assert.match(spec.id, /^spec:composite:[a-f0-9]{64}$/);
        assert.ok(spec.facts?.spec_ref);
        assert.match(String(spec.facts?.content_digest), /^(sha256:)?[a-f0-9]{64}$/);
        assert.ok(spec.facts?.spec_version);
      }
      const identities = frozen.accepted_specs.map(spec => [spec.facts.spec_ref, spec.facts.content_digest, spec.facts.spec_version].join('\u0000'));
      assert.equal(new Set(identities).size, identities.length);
      return { accepted_spec_nodes: frozen.accepted_specs.length };
    });

    await qa('Source diagnostics stay collapsed, show errors, page, and search all sources', async () => {
      await nav('panorama');
      const details = page.locator('#strategy-source-diagnostics');
      assert.equal(await details.evaluate(node => node.open), false);
      assert.ok(frozen.source_count >= 600, `only ${frozen.source_count} source states`);
      assert.ok(await page.locator('#strategy-source-preview .strategy-source-state').count() <= 3);
      if (frozen.source_errors.length) assert.ok((await page.locator('#strategy-source-preview').innerText()).includes(frozen.source_errors[0].reason || frozen.source_errors[0].status));
      await details.locator('summary').click();
      assert.equal(firstInteger(await page.locator('#strategy-source-count').innerText()), frozen.source_count);
      const firstPageRows = await page.locator('#strategy-source-rows tr').count();
      assert.ok(firstPageRows <= 25);
      if (frozen.source_count > 25) {
        await page.locator('#strategy-source-pager [data-source-page="next"]').click();
        assert.match(await page.locator('#strategy-source-count').innerText(), /第 2 \/ /);
      }
      const target = frozen.source_last;
      await page.locator('#strategy-source-search').fill(target.id || target.path);
      assert.equal(await page.locator('#strategy-source-rows tr').count(), 1);
      assert.ok((await page.locator('#strategy-source-rows').innerText()).includes(target.id || target.path));
      await page.locator('#strategy-source-search').fill('');
      return { total: frozen.source_count, errors: frozen.source_errors.length, page_size: firstPageRows, searched: target.id || target.path };
    });

    await qa('Six result axes remain unknown; diagnostics never close or zero the goal radar', async () => {
      await nav('metrics');
      assert.equal(await page.locator('#strategy-radar [data-axis-state="unknown"]').count(), 6);
      assert.equal(await page.locator('#strategy-radar [data-observation="segment"]').count(), 0);
      assert.equal(await page.locator('#strategy-axis-status .score-value').allTextContents().then(items => items.every(item => item.trim() === '?')), true);
      const diagnostics = await page.locator('#strategy-diagnostic-metrics').innerText();
      assert.ok(diagnostics.includes('仅诊断'));
      assert.doesNotMatch(await page.locator('#metrics').innerText(), /总体完成率\s*[:：]?\s*0%|愿景进度\s*[:：]?\s*0%/);
      return { unknown_axes: 6, diagnostics: frozen.diagnostic_metrics };
    });

    await qa('Long metric reasons stay inside cards and are fully readable behind collapsed details', async () => {
      const cards = page.locator('#strategy-axis-status .strategy-score');
      assert.equal(await cards.count(), 6);
      assert.equal(await cards.locator('details[open]').count(), 0, 'reason details must start collapsed');
      assert.equal(await cards.locator('details').count(), 6, 'every result axis needs inspectable full reasons');
      const initial = await page.evaluate(() => ({
        cards: [...document.querySelectorAll('#strategy-axis-status .strategy-score')].map(node => ({ client: node.clientWidth, scroll: node.scrollWidth, height: node.getBoundingClientRect().height })),
        radar_top: document.querySelector('.strategy-radar-wrap').getBoundingClientRect().top,
        shell_top: document.querySelector('.strategy-radar-shell').getBoundingClientRect().top
      }));
      assert.ok(initial.cards.every(card => card.scroll <= card.client + 1), JSON.stringify(initial));
      assert.ok(Math.abs(initial.radar_top - initial.shell_top) <= 30, 'radar is vertically centered below long reasons');
      const valueCard = cards.filter({ has: page.locator('strong', { hasText: /^价值$/ }) });
      await valueCard.locator('details summary').click();
      assert.equal(await valueCard.locator('details').evaluate(node => node.open), true);
      const fullText = await valueCard.locator('details').innerText();
      const expectedMetrics = frozen.metric_reason_inputs.filter(metric => /^(value|价值)$/i.test(String(metric.dimension)) &&
        !String(metric.id).startsWith('axis:') && String(metric.category).toLowerCase() !== 'diagnostic' &&
        !/diagnostic|structural|collector_availability/.test(String(metric.evidence_class).toLowerCase()));
      assert.ok(expectedMetrics.length >= 3, 'actual long value-axis scenario missing');
      for (const metric of expectedMetrics) {
        assert.ok(fullText.includes(metric.title || metric.id), `full reason omits ${metric.id}`);
        assert.ok(fullText.includes(metric.missing_reason || metric.verdict || metric.evidence_class), `full reason truncated for ${metric.id}`);
      }
      const expanded = await valueCard.evaluate(node => ({ client: node.clientWidth, scroll: node.scrollWidth }));
      assert.ok(expanded.scroll <= expanded.client + 1, JSON.stringify(expanded));
      await valueCard.locator('details summary').click();
      assert.equal(await cards.locator('details[open]').count(), 0);
      await shot('metrics-reasons-collapsed-1440px', { top: true });
      return { initial, expanded, full_reason_characters: fullText.length, source_metrics: expectedMetrics.map(metric => metric.id) };
    });

    await qa('Weekly value count and rate stay distinct and unmeasured without HumanVerdict', async () => {
      const byId = Object.fromEntries(frozen.weekly_metrics.map(metric => [metric.id, metric]));
      assert.ok(byId['value:weekly_adoption']);
      assert.ok(byId['value:weekly_adoption_rate']);
      assert.equal(byId['value:weekly_adoption'].current, null);
      assert.equal(byId['value:weekly_adoption_rate'].current, null);
      assert.equal(byId['value:weekly_adoption'].unit, 'accepted suggestions/week');
      assert.equal(byId['value:weekly_adoption_rate'].unit, 'ratio');
      assert.match(byId['value:weekly_adoption'].missing_reason, /HumanVerdict/);
      assert.match(byId['value:weekly_adoption_rate'].missing_reason, /HumanVerdict/);
      return frozen.weekly_metrics.map(metric => ({ id: metric.id, current: metric.current, unit: metric.unit, verdict: metric.verdict }));
    });

    await qa('All 15 loop selectors preserve source section and declared proof state', async () => {
      await nav('loops');
      assert.equal(frozen.loops.length, 15);
      assert.equal(await page.locator('#strategy-loop-select option').count(), frozen.loops.length);
      const allowedProofStates = new Set(['UNPROVABLE', 'VERIFIED_DESIGN', 'PROVEN_LIVE']);
      for (const loop of frozen.loops) {
        assert.ok(allowedProofStates.has(loop.proof_state), `${loop.id} unexpected proof state ${loop.proof_state}`);
        await page.locator('#strategy-loop-select').selectOption(loop.id);
        const detail = await page.locator('#strategy-loop-detail').innerText();
        assert.ok(detail.includes(loop.id));
        assert.ok(detail.includes(loop.source_key));
        assert.ok(detail.includes(loop.section));
        assert.ok(detail.includes(loop.proof_state), `${loop.id} detail omitted ${loop.proof_state}`);
        assert.equal(await page.locator('#strategy-loop-canvas .strategy-loop-part').count(), 6);
      }
      assert.ok(frozen.loops.some(loop => loop.proof_state === 'UNPROVABLE'), 'no loop remains explicitly unprovable');
      return { loops: frozen.loops.length, proof_states: [...new Set(frozen.loops.map(loop => loop.proof_state))] };
    });

    await qa('R4 contradiction preserves actionable source references', async () => {
      assert.ok(frozen.r4_conflicts.length > 0, 'R4 contradiction absent');
      for (const conflict of frozen.r4_conflicts) {
        assert.ok(Array.isArray(conflict.source_refs) && conflict.source_refs.length >= 2, `${conflict.id} source_refs absent`);
        assert.ok(conflict.source_refs.every(ref => ref.source_key && (ref.section || ref.line)), `${conflict.id} source ref is not locatable`);
      }
      return frozen.r4_conflicts;
    });

    await qa('All three conflicts expose both original statements and locatable source proof', async () => {
      assert.equal(frozen.model_conflicts.length, 3);
      await nav('loops');
      const cards = page.locator('#strategy-conflicts details.strategy-conflict');
      assert.equal(await cards.count(), frozen.model_conflicts.length);
      for (let index = 0; index < frozen.model_conflicts.length; index += 1) {
        const conflict = frozen.model_conflicts[index];
        const card = cards.nth(index);
        await card.locator('summary').click();
        assert.equal(await card.evaluate(node => node.open), true, `${conflict.id}: inspector did not open`);
        assert.equal(await card.locator('.strategy-conflict-ref:visible').count(), 2, `${conflict.id}: both clauses are not visible`);
        const rendered = await card.innerText();
        assert.ok(rendered.includes(conflict.title), `${conflict.id}: title not rendered`);
        assert.equal(conflict.source_refs?.length, 2, `${conflict.id}: expected paired source clauses`);
        for (const ref of conflict.source_refs) {
          const source = frozen.model_source_documents[ref.source_key];
          assert.ok(rendered.includes(ref.statement), `${conflict.id}: statement not rendered: ${ref.statement}`);
          assert.ok(rendered.includes(ref.section), `${conflict.id}: section not rendered: ${ref.section}`);
          assert.ok(rendered.includes(String(ref.line)), `${conflict.id}: line not rendered: ${ref.line}`);
          assert.ok(source?.sha256 && rendered.includes(source.sha256), `${conflict.id}: source SHA not rendered for ${ref.source_key}`);
        }
      }
      await cards.first().scrollIntoViewIfNeeded();
      await shot('conflicts-desktop');
      return frozen.model_conflicts.map(conflict => ({ id: conflict.id, source_refs: conflict.source_refs.length }));
    });

    await qa('Learning Issues, Retros, and Knowledge use truthful 25-row pagination', async () => {
      await nav('learning');
      const evidence = {};
      for (const tab of ['issues', 'retros', 'knowledge']) {
        const current = await recordCountFor(tab);
        assert.ok(current.text.includes(`该标签来源共 ${frozen.record_counts[tab]} 条`), `${tab}: ${current.text}`);
        assert.equal(current.cards, Math.min(25, frozen.record_counts[tab]));
        if (frozen.record_counts[tab] > 25) {
          await page.locator('#strategy-record-pager [data-record-page="last"]').click();
          const target = frozen.record_last[tab];
          assert.ok((await page.locator('#strategy-learning-content').innerText()).includes(target.id));
        }
        evidence[tab] = { count: frozen.record_counts[tab], initial_cards: current.cards };
      }
      return evidence;
    });

    await qa('Knowledge collection includes all 81 actual metadata records with source provenance', async () => {
      const counts = {};
      for (const row of frozen.knowledge_records) counts[row.kind] = (counts[row.kind] || 0) + 1;
      assert.equal(frozen.record_counts.knowledge, 81, 'knowledge must not pass as an empty placeholder');
      assert.deepEqual(counts, { skill: 42, workflow: 25, memory_type: 6, memory_route: 8 });
      assert.equal(new Set(frozen.knowledge_records.map(row => row.id)).size, 81);
      for (const row of frozen.knowledge_records) {
        assert.ok(row.source?.path, `${row.id}: source path missing`);
        assert.match(row.source?.sha256 || '', /^[a-f0-9]{64}$/, `${row.id}: source SHA missing`);
        if (row.kind === 'skill') assert.ok(row.source?.hash_scope, `${row.id}: header digest scope missing`);
        assert.ok(row.observed_at, `${row.id}: observation time missing`);
        assert.equal(row.relation_basis, 'explicit_field');
      }
      return { count: frozen.knowledge_records.length, by_kind: counts,
        source_scope_unspecified: frozen.knowledge_records.filter(row => !row.source?.hash_scope).length };
    });

    await qa('Knowledge UI renders actual Memory OS taxonomy, eight routes, and inventory drift', async () => {
      await nav('learning');
      await page.locator('[data-learning-tab="knowledge"]').click();
      const expectedTypes = ['working', 'episodic', 'semantic', 'procedural', 'institutional', 'governance_ref'];
      const expectedRoutes = ['file_note', 'preference_self', 'entity_relation', 'temporal_fact', 'code_structure', 'task_debt', 'card_ops', 'general'];
      assert.deepEqual(frozen.knowledge_model.memory_types.map(row => row.id), expectedTypes);
      assert.deepEqual(frozen.knowledge_model.intent_routes.map(row => row.intent), expectedRoutes);
      const actualLaneTitles = await page.locator('#strategy-learning-content .strategy-memory-lane strong').allTextContents();
      assert.ok(expectedTypes.every(id => actualLaneTitles.includes(id)), JSON.stringify(actualLaneTitles));
      assert.ok(expectedRoutes.every(id => actualLaneTitles.includes(id)), JSON.stringify(actualLaneTitles));
      for (const unwanted of ['prospective', 'relational', 'affective']) assert.ok(!actualLaneTitles.includes(unwanted));
      const comparisons = frozen.knowledge_model.inventory_comparison;
      for (const [kind, recordKind] of [['skills', 'skill'], ['workflows', 'workflow']]) {
        const expected = [frozen.knowledge_records.filter(row => row.kind === recordKind).length, frozen.catalog_kind_counts[recordKind]];
        assert.deepEqual([comparisons[kind].observed, comparisons[kind].declared], expected);
        const lane = page.locator('#strategy-learning-content .strategy-memory-lane').filter({ has: page.locator('strong', { hasText: new RegExp(`^${kind}$`) }) });
        assert.equal(await lane.count(), 1);
        const text = await lane.innerText();
        assert.match(text, new RegExp(`actual observed\\s+${expected[0]}\\s+· declared\\s+${expected[1]}`));
        assert(text.includes(expected[0] === expected[1] ? 'CURRENT' : 'DRIFT'));
      }
      const text = await page.locator('#strategy-learning-content').innerText();
      assert.match(text, /不读取私人记忆正文/);
      assert.match(text, /没有执行查询/);
      await shot('knowledge-registry-top-1440px', { top: true });
      return { memory_types: expectedTypes, intent_routes: expectedRoutes, inventory_comparison: comparisons };
    });

    await qa('Every knowledge kind is directly searchable and the last metadata page is reachable', async () => {
      const evidence = [];
      for (const kind of ['skill', 'workflow', 'memory_type', 'memory_route']) {
        const target = frozen.knowledge_records.find(row => row.kind === kind);
        assert.ok(target?.id, `${kind}: actual record missing`);
        await page.locator('#strategy-record-search').fill(target.id);
        const card = page.locator('#strategy-learning-content .strategy-record').filter({ hasText: target.id });
        assert.ok(await card.count() >= 1, `${target.id}: search returned no card`);
        const text = await card.first().innerText();
        assert.ok(text.includes(target.source.path), `${target.id}: source path not visible`);
        assert.ok(text.includes(kind));
        evidence.push({ kind, id: target.id });
      }
      await page.locator('#strategy-record-search').fill('');
      await page.locator('#strategy-record-pager [data-record-page="last"]').click();
      assert.equal(await page.locator('#strategy-learning-content .strategy-record').count(), 6);
      assert.match(await page.locator('#strategy-record-pager').innerText(), /4 \/ 4/);
      assert.ok((await page.locator('#strategy-learning-content').innerText()).includes(frozen.record_last.knowledge.id));
      return { samples: evidence, last_page_rows: 6, pages: 4 };
    });

    await qa('Knowledge prefix digests disclose non-full-file scope and absent scopes stay unknown', async () => {
      const target = frozen.knowledge_records.find(row => /^prefix:\d+$/.test(String(row.source?.hash_scope)));
      assert.ok(target, 'no actual prefix-hashed metadata record available to verify');
      await page.locator('#strategy-record-search').fill(target.id);
      const card = page.locator('#strategy-learning-content .strategy-record').filter({ hasText: target.id }).first();
      const text = await card.innerText();
      assert.ok(text.includes(target.source.hash_scope), `${target.id}: prefix scope omitted`);
      assert.match(text, /非全文件/, `${target.id}: prefix digest looks like a full-file SHA`);
      assert.ok(text.includes(target.source.sha256), `${target.id}: observed digest omitted`);
      const unspecified = frozen.knowledge_records.find(row => !row.source?.hash_scope);
      if (unspecified) {
        await page.locator('#strategy-record-search').fill(unspecified.id);
        const unknown = await page.locator('#strategy-learning-content .strategy-record').filter({ hasText: unspecified.id }).first().innerText();
        assert.match(unknown, /摘要范围未提供/, `${unspecified.id}: unspecified digest scope is not disclosed`);
        assert.match(unknown, /不据此声称全文件摘要/, `${unspecified.id}: an unspecified digest implies full file`);
      }
      await page.locator('#strategy-record-search').fill('');
      return { id: target.id, hash_scope: target.source.hash_scope, sha256: target.source.sha256,
        unspecified_scope_sample: unspecified?.id || null };
    });

    await qa('Last Retro is directly queryable after reaching the last page', async () => {
      await page.locator('[data-learning-tab="retros"]').click();
      const target = frozen.record_last.retros;
      await page.locator('#strategy-record-search').fill(target.id);
      const countText = await page.locator('#strategy-record-count').innerText();
      assert.match(countText, /显示 1–1 \/ 1 条匹配/);
      assert.equal(await page.locator('#strategy-learning-content .strategy-record').count(), 1);
      assert.ok((await page.locator('#strategy-learning-content').innerText()).includes(target.id));
      await page.locator('#strategy-record-search').fill('');
      return target;
    });

    await qa('Current daily, weekly, nine phase reports and any archive are selectable', async () => {
      await page.locator('[data-learning-tab="reports"]').click();
      const currentReports = [
        ...flattenReports(frozen.report_current.daily),
        ...flattenReports(frozen.report_current.weekly),
        ...flattenReports(frozen.report_current.phases)
      ];
      assert.equal(flattenReports(frozen.report_current.phases).length, 9);
      assert.equal(await page.locator('#strategy-report-select option').count(), currentReports.length + flattenReports(frozen.report_archive).length);
      const optionText = await page.locator('#strategy-report-select option').allTextContents();
      assert.ok(optionText.some(text => text.includes('daily')));
      assert.ok(optionText.some(text => text.includes('weekly')));
      if (frozen.report_archive.length) assert.ok(optionText.some(text => text.includes('[历史样本]')));
      return { current: currentReports.length, phases: 9, archive: frozen.report_archive.length };
    });

    await qa('Report history discloses sampled coverage without fake continuous weeks', async () => {
      const weekly = flattenReports(frozen.report_current.weekly)[0];
      assert.ok(weekly);
      assert.equal(weekly.coverage?.value_window_proven, false);
      assert.equal(weekly.coverage?.complete_period, false);
      assert.ok(Number(weekly.coverage?.samples) <= Number(frozen.report_coverage?.sampled_hours));
      assert.ok(Number(weekly.coverage?.observed_days) <= Number(frozen.report_coverage?.sampled_days));
      assert.equal(Number(weekly.coverage?.observed_days), new Set(weekly.coverage?.days || []).size);
      assert.match(String(weekly.coverage?.method), /no retroactive backfill|not continuous/i);
      const pageText = await page.locator('#strategy-learning-content').innerText();
      assert.match(pageText, /不回填缺天|不构成连续/);
      return { points: frozen.report_points.length, coverage: weekly.coverage, history_coverage: frozen.report_coverage };
    });

    await qa('JSON and Markdown report downloads match the selected report', async () => {
      const selected = await page.locator('#strategy-report-select').inputValue();
      const jsonResult = await saveDownload('#strategy-report-json', 'report');
      const mdResult = await saveDownload('#strategy-report-md', 'report');
      const parsed = JSON.parse(jsonResult.body.toString('utf8'));
      assert.equal(parsed.id, selected.split('::')[0]);
      assert.ok(mdResult.body.length > 0);
      assert.doesNotMatch(jsonResult.body.toString('utf8') + mdResult.body.toString('utf8'), /private_prompt|raw_prompt|executed_commands/i);
      return { json: jsonResult.entry, markdown: mdResult.entry };
    });

    await qa('Candidate export stays review_candidate, has null formal BET, and performs no write', async () => {
      const beforeRequests = report.requests.length;
      const { entry, body } = await saveDownload('#strategy-candidate-export', 'candidates');
      const candidateExport = JSON.parse(body.toString('utf8'));
      assert.equal(candidateExport.authority, 'review_only');
      assert.equal(candidateExport.writes, false);
      assert.equal(candidateExport.proposals.length, frozen.proposals.length);
      assert.ok(candidateExport.proposals.every(item => item.status === 'review_candidate' && item.formal_bet_id === null));
      assert.equal(report.requests.length, beforeRequests);
      const forbiddenKeys = [];
      const inspect = (value, prefix = 'export') => {
        if (!value || typeof value !== 'object') return;
        if (Array.isArray(value)) return value.forEach((item, index) => inspect(item, `${prefix}[${index}]`));
        for (const [key, item] of Object.entries(value)) {
          if (/^(prompt|private_prompt|raw_prompt|body|env|command|commands|executed_command|executed_commands)$/i.test(key)) forbiddenKeys.push(`${prefix}.${key}`);
          inspect(item, `${prefix}.${key}`);
        }
      };
      inspect(candidateExport);
      assert.deepEqual(forbiddenKeys, []);
      return entry;
    });

    await qa('Strategic projection exposes no source body, private prompt, env, or command fields', async () => {
      assert.deepEqual(frozen.forbidden_projection_keys, []);
      return { forbidden_key_paths: frozen.forbidden_projection_keys };
    });

    await page.setViewportSize({ width: 1440, height: 1000 });
    for (const id of ['panorama', 'trace', 'metrics', 'learning']) {
      await nav(id);
      if (id === 'panorama') await page.locator('#strategy-macro-lens').selectOption('overall');
      await shot(`${id}-desktop`, { top: true });
    }

    await page.setViewportSize({ width: 390, height: 844 });
    for (const id of ['panorama', 'trace', 'metrics', 'loops', 'learning']) {
      await qa(`390px ${id} has no document-level horizontal overflow`, async () => {
        await nav(id);
        const dimensions = await page.evaluate(route => {
          const active = document.getElementById(route);
          return {
            viewport: innerWidth,
            document_scroll: document.documentElement.scrollWidth,
            active_width: active?.getBoundingClientRect().width,
            overflowers: [...active.querySelectorAll('.strategy-scroll,.table-wrap,.strategy-radar-wrap,.strategy-report-preview')].map(node => ({
              client: node.clientWidth, scroll: node.scrollWidth, overflow_x: getComputedStyle(node).overflowX
            }))
          };
        }, id);
        assert.ok(dimensions.document_scroll <= dimensions.viewport + 1, JSON.stringify(dimensions));
        return dimensions;
      });
      await shot(`${id}-390px`, { top: true });
    }

    await qa('390px actual Knowledge taxonomy and metadata stay readable without page overflow', async () => {
      await nav('learning');
      await page.locator('[data-learning-tab="knowledge"]').click();
      await page.locator('#strategy-record-search').fill('');
      const dimensions = await page.evaluate(() => ({
        viewport: innerWidth, document_scroll: document.documentElement.scrollWidth,
        lanes: [...document.querySelectorAll('#strategy-learning-content .strategy-memory-lane')].map(node => ({ client: node.clientWidth, scroll: node.scrollWidth })),
        metadata_cards: document.querySelectorAll('#strategy-learning-content .strategy-record').length
      }));
      assert.ok(dimensions.document_scroll <= dimensions.viewport + 1, JSON.stringify(dimensions));
      assert.ok(dimensions.lanes.every(lane => lane.scroll <= lane.client + 1), JSON.stringify(dimensions));
      assert.equal(dimensions.metadata_cards, 25);
      await shot('knowledge-registry-390px', { top: true });
      return dimensions;
    });

    await qa('Browser emitted no JavaScript, console, or request failures', async () => {
      assert.deepEqual(report.browser_errors, []);
      assert.deepEqual(report.failed_requests, []);
      return { browser_errors: 0, failed_requests: 0 };
    });

    await qa('Browser network is same-origin GET only with no business writes', async () => {
      assert.ok(report.requests.length > 0);
      assert.ok(report.requests.every(request => new URL(request.url).origin === new URL(BASE).origin), JSON.stringify(report.requests));
      assert.ok(report.requests.every(request => request.method === 'GET'), JSON.stringify(report.requests));
      return { requests: report.requests.length, methods: [...new Set(report.requests.map(request => request.method))], origins: [...new Set(report.requests.map(request => new URL(request.url).origin))] };
    });
  } catch (error) {
    report.fatal_error = String(error && (error.stack || error));
    console.error(report.fatal_error);
    if (page) {
      try { await shot('fatal'); } catch {}
    }
  } finally {
    report.finished_at = new Date().toISOString();
    report.duration_ms = Date.now() - started;
    report.passed = report.checks.filter(check => check.ok).length;
    report.failed = report.checks.filter(check => !check.ok).length;
    report.result = !report.fatal_error && report.failed === 0 ? 'PASS' : 'FAIL';
    const jsonPath = path.join(ARTIFACTS, 'strategic-qa-report.json');
    const markdownPath = path.join(ARTIFACTS, 'strategic-qa-report.md');
    report.artifact_directory = ARTIFACTS;
    report.report_json = jsonPath;
    report.report_markdown = markdownPath;
    fs.writeFileSync(jsonPath, JSON.stringify(report, null, 2) + '\n');
    const lines = [
      '# Strategic browser QA', '',
      `- Result: **${report.result}**`,
      `- Generation: \`${report.publication?.generation_id || 'unavailable'}\``,
      `- Strategic observed: \`${report.publication?.strategic_observed_at || 'unavailable'}\``,
      `- HTML SHA-256: \`${report.publication?.html_sha256 || 'unavailable'}\``,
      `- Checks: ${report.passed} passed, ${report.failed} failed`,
      `- Browser errors: ${report.browser_errors.length}; failed requests: ${report.failed_requests.length}`, '',
      '## Checks', ''
    ];
    for (const check of report.checks) {
      lines.push(`- ${check.ok ? 'PASS' : 'FAIL'} — ${check.name}`);
      if (!check.ok) lines.push(`  - ${String(check.error).split('\n')[0]}`);
    }
    lines.push('', '## Artifacts', '', ...report.screenshots.map(item => `- Screenshot: \`${item.path}\` — \`${item.sha256}\``), ...report.downloads.map(item => `- Download: \`${item.path}\` — \`${item.sha256}\``), '');
    fs.writeFileSync(markdownPath, lines.join('\n'));
    fs.writeFileSync(path.join(ROOT, 'strategic-qa-latest.json'), JSON.stringify({ result: report.result, report_json: jsonPath, report_markdown: markdownPath, artifact_directory: ARTIFACTS, generation_id: report.publication?.generation_id, html_sha256: report.publication?.html_sha256, passed: report.passed, failed: report.failed }, null, 2) + '\n');
    if (context) await context.close();
    if (browser) await browser.close();
    console.log(`QA report: ${jsonPath}`);
    console.log(`Result ${report.result}: ${report.passed} passed, ${report.failed} failed`);
    if (report.result !== 'PASS') process.exitCode = 1;
  }
})();
