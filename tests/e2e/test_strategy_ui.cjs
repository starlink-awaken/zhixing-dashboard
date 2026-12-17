/* Contract tests for the strategic observatory UI. No server or Workspace state. */
'use strict';

const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require(require('os').homedir() + '/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');

const root = __dirname;
const sourcePath = path.join(root, 'strategy_ui.js');
const source = fs.existsSync(sourcePath) ? fs.readFileSync(sourcePath, 'utf8') : '';
const actualModel = JSON.parse(fs.readFileSync(path.join(root, 'strategy_model.json'), 'utf8'));

const basePanels = ['orient', 'arch', 'gov', 'ledger', 'swarm', 'value', 'know', 'next', 'atlas', 'capabilities', 'logs'];
const strategicPanels = ['panorama', 'trace', 'metrics', 'loops', 'learning'];
// panorama/metrics/loops each gained a dedicated, independently-addressable
// section id (dashboard fix 90c77cb: eliminating duplicate ids that used to
// collide with each's richer static counterpart in the real template.html).
// strategicPanels stays the route/nav-href list (unchanged -- navigation
// still targets the original names); this is the actual DOM id that now
// holds each route's strategy_ui.js-rendered content.
const strategicSectionIds = ['panorama-atlas', 'trace', 'metrics-evidence', 'loops-feedback', 'learning'];

const hostile = '<img src=x onerror="window.__xss=1"> hostile';
const longMachineReason = 'HumanVerdict_not_sampled_' + 'machine_reason_segment_'.repeat(18);
const fixture = {
  observed_at: '2026-09-08T02:00:00Z',
  generated_at: '2026-09-08T02:01:00Z',
  documents: [],
  strategic: {
    schema: 'zhixing-strategic/v1',
    observed_at: '2026-09-08T02:00:00Z',
    state: 'PARTIAL',
    source_states: [
      { id: 'whitepaper', path: '/evidence/whitepaper.md', status: 'STALE', sha256: 'prefix-sha', hash_scope: 'prefix:4096', observed_at: '2026-09-08T01:59:00Z', previous_observed_at: '2026-09-07T23:00:00Z', reason: hostile },
      { id: 'runtime', path: '/evidence/runtime.json', status: 'UNAVAILABLE', sha256: 'runtime-prefix-sha', sha256_scope: 'prefix_only', observed_at: '2026-09-08T01:58:00Z', reason: 'bounded read failed' },
      { id: 'no-scope', path: '/evidence/no-scope.json', status: 'OBSERVED', sha256: 'scope-unknown-sha', observed_at: '2026-09-08T01:57:00Z' }
    ],
    documents: [
      { id: 'doc:1', title: hostile, path: '/evidence/whitepaper.md', sha256: 'abc', observed_at: '2026-09-08T02:00:00Z', approval_state: 'draft', authority_class: 'advisory', sections: [
        { id: 's1', title: 'Source section', level: 1, line: 10 },
        { id: 's2', title: 'Nested', level: 2, line: 14 }
      ], relations: [] }
    ],
    model: {
      macro: {
        nodes: [
          { id: 'principal', label: 'Principal', band: 'purpose', description: 'Purpose guardrail', source_key: 'whitepaper', section: '2', line: 20, kind: 'authority', ref_panel: 'know' },
          { id: 'omo', label: 'OMO', band: 'control', description: 'sole control plane', source_key: 'whitepaper', section: '7', line: 70, kind: 'control', ref_panel: 'gov' },
          { id: 'execution', label: hostile, band: 'execution', description: 'bounded delivery', source_key: 'whitepaper', section: '9', line: 90, kind: 'execution', ref_panel: 'ledger' },
          { id: 'evidence', label: 'Evidence', band: 'evidence', description: 'Outcome before verdict', source_key: 'whitepaper', section: '11', line: 110, kind: 'evidence', ref_panel: 'trace' }
        ],
        edges: [
          { from: 'principal', to: 'omo', label: 'constrains', relation_basis: 'advisory_plan' },
          { from: 'omo', to: 'execution', label: 'admits', relation_basis: 'advisory_plan' },
          { from: 'execution', to: 'evidence', label: 'observes', relation_basis: 'advisory_plan' }
        ]
      },
      source_documents: { whitepaper: { document_id: 'doc:1', path: '/evidence/whitepaper.md', sha256: 'abc' } },
      loops: [
        { id: 'doc:14.19:R4', declared_id: 'R4', label: 'Value loop', type: 'R', sensor: 'signal', controller: 'OMO', actuator: 'bounded work', feedback: 'OutcomeObservation', delay: 'one observation window', brake: 'Human gate', source_key: 'whitepaper', line: 190, section: '14.19', proof_state: 'UNPROVEN', variables: ['signal'], links: [{ from: 'sensor', to: 'controller', polarity: 'positive' }] },
        { id: 'doc:14.21:R4', declared_id: 'R4', label: 'Governance loop', type: 'B', sensor: 'incident', controller: 'review', actuator: 'amendment proposal', feedback: 'challenge', delay: 'review window', brake: 'independent approval', source_key: 'whitepaper', line: 210, section: '14.21', proof_state: 'UNPROVEN', variables: ['incident'], links: [{ from: 'feedback', to: 'controller', polarity: 'negative' }, { from: 'controller', to: 'actuator', polarity: 'delay' }] }
      ],
      contradictions: [{ id: 'duplicate-r4', title: 'R4 is declared twice', source_key: 'whitepaper' }]
    },
    trace: {
      nodes: [
        { id: 'trace:a', kind: 'objective', title: 'Alpha objective', status: 'declared', source: { path: '/ledger.yml', sha256: 'l1', sha256_scope: 'prefix:2048', line: 1, observed_at: '2026-09-08T02:00:00Z' }, observed_at: '2026-09-08T02:00:00Z', evidence_class: 'explicit_field', facts: { raw_id: 'A' } },
        { id: 'trace:b', kind: 'bet', title: 'Beta BET', status: 'blocked', source: { path: '/ledger.yml', sha256: 'l1', line: 2, observed_at: '2026-09-08T02:00:00Z' }, observed_at: '2026-09-08T02:00:00Z', evidence_class: 'explicit_field', facts: { raw_id: 'B' } },
        { id: 'trace:c', kind: 'evidence', title: hostile, status: 'missing', source: { path: '/receipt.json', sha256: 'r1', line: 3, observed_at: '2026-09-08T02:00:00Z' }, observed_at: '2026-09-08T02:00:00Z', evidence_class: 'explicit_receipt', facts: { raw_id: 'C' } }
      ],
      edges: [
        { from: 'trace:a', to: 'trace:b', relation: 'contains', relation_basis: 'explicit_field', source: { path: '/ledger.yml' } },
        { from: 'trace:b', to: 'trace:c', relation: 'requires', relation_basis: 'explicit_field', source: { path: '/ledger.yml' } },
        { from: 'trace:c', to: 'trace:a', relation: 'cycle', relation_basis: 'explicit_field', source: { path: '/receipt.json' } }
      ],
      gaps: [
        { id: 'gap:missing', kind: 'missing_ref', title: 'Receipt ref missing', entity_id: 'trace:b', source: '/ledger.yml', next_action: 'Supply an explicit receipt reference', severity: 'high' },
        { id: 'gap:unbound', kind: 'unbound', title: 'Unbound record', entity_id: 'trace:c', source: '/receipt.json', next_action: 'Review mapping', severity: 'medium' }
      ],
      root_ids: ['trace:a'], counts: { nodes: 3, edges: 3 }, cycles: [['trace:a', 'trace:b', 'trace:c', 'trace:a']], scope: 'bounded fixture'
    },
    metrics: [
      { id: 'm:value', title: 'Signed value', category: 'north_star', dimension: 'value', current: 3, baseline: 1, target: 4, operator: '>=', unit: 'accepted outcomes', numerator: 3, denominator: 4, verdict: 'observed', evidence_class: 'proven_numeric', source_refs: ['/evidence/value.json'], observed_at: '2026-09-08T02:00:00Z', missing_reason: null, exclusions: ['unreviewed'], normalization: { score: 0.75, reason: 'explicit numerator and denominator' } },
      { id: 'm:value-unproven', title: 'Unproven value declaration', category: 'north_star', dimension: 'value', current: 9, baseline: 1, target: 10, operator: '>=', unit: 'claims', numerator: 9, denominator: 10, verdict: 'NOT_PROVEN', evidence_class: 'unproven_numeric', source_refs: [{ path: '/evidence/unproven.json', sha256: 'u1', observed_at: '2026-09-08T02:00:00Z' }], observed_at: '2026-09-08T02:00:00Z', missing_reason: 'No outcome proof', exclusions: [], normalization: { score: 0.9, reason: 'must never enter radar' } },
      { id: 'm:trust', title: 'Human trust', category: 'north_star', dimension: 'trust', current: null, baseline: null, target: null, operator: null, unit: null, numerator: null, denominator: null, verdict: 'unknown', evidence_class: 'unmeasured', source_refs: [], observed_at: '2026-09-08T02:00:00Z', missing_reason: longMachineReason, exclusions: [], normalization: { score: null, reason: 'unknown' } },
      { id: 'm:learning', title: 'Replay-proven learning', category: 'leading', dimension: 'learning', current: 2, baseline: 1, target: 3, operator: '>=', unit: 'accepted replays', numerator: 2, denominator: 3, verdict: 'OBSERVED', evidence_class: 'verified_numeric', source_refs: [{ path: '/evidence/learning.json', sha256: 'k1', observed_at: '2026-09-08T02:00:00Z' }], observed_at: '2026-09-08T02:00:00Z', missing_reason: null, exclusions: [], normalization: { score: 0.6, reason: 'direct replay evidence' } },
      { id: 'm:source', title: 'Source health', category: 'diagnostic', dimension: 'operation', current: 1, baseline: null, target: 2, operator: '>=', unit: 'available sources', numerator: 1, denominator: 2, verdict: 'OBSERVED', evidence_class: 'proven_numeric', source_refs: [{ path: '/evidence', sha256: 'd1', observed_at: '2026-09-08T02:00:00Z' }], observed_at: '2026-09-08T02:00:00Z', missing_reason: null, exclusions: [], normalization: { score: 0.5, reason: 'source diagnostic only' } }
    ],
    records: {
      issues: [{ id: 'issue:1', title: hostile, kind: 'issue', status: 'open', source: { path: '/issues/i.md', line: 1 }, observed_at: '2026-09-08T02:00:00Z', bet_refs: ['BET-1'], relation_basis: 'filename_inferred', facts: { severity: 'high' } }],
      retros: [{ id: 'retro:1', title: 'Explicit retro', kind: 'retro', status: 'recorded', source: { path: '/retro/r.md', line: 1 }, observed_at: '2026-09-08T02:00:00Z', bet_refs: ['BET-1'], relation_basis: 'explicit_field', facts: {} }],
      runs: [],
      knowledge: [
        { id: 'memory:1', title: 'Procedural memory projection', kind: 'memory_procedural', status: 'registered', source: { path: '/knowledge/memory.yml', sha256: 'km1', hash_scope: 'prefix:1024' }, observed_at: '2026-09-08T02:00:00Z', bet_refs: [], relation_basis: 'explicit_field', facts: { surface: 'projection' } },
        { id: 'skill:1', title: 'Skill directory entry', kind: 'skill', status: 'registered', source: { path: '/skills/SKILL.md' }, observed_at: '2026-09-08T02:00:00Z', bet_refs: [], relation_basis: 'explicit_field', facts: { surface: 'directory' } }
      ]
    },
    knowledge: {
      memory_types: [
        { id: 'working', description: 'Current context window / run buffer' },
        { id: 'episodic', description: 'Events and conversation turns' },
        { id: 'semantic', description: 'Stable facts and preferences' },
        { id: 'procedural', description: 'Skills and how-to patterns' },
        { id: 'institutional', description: 'Vault docs and engineering knowledge sources' },
        { id: 'governance_ref', description: 'Auditable citations without full body text' }
      ],
      intent_routes: [
        { intent: 'file_note', primary: ['kos'], secondary: ['vault_search'], requires_adapter: null },
        { intent: 'preference_self', primary: ['gbrain_facts', 'mem0'], secondary: ['kos'], requires_adapter: null },
        { intent: 'entity_relation', primary: ['neo4j', 'gbrain_graph'], secondary: ['kos_entities', 'temporal'], requires_adapter: null },
        { intent: 'temporal_fact', primary: ['neo4j', 'temporal'], secondary: ['gbrain'], requires_adapter: 'neo4j_or_temporal' },
        { intent: 'code_structure', primary: ['codebase_memory'], secondary: [], requires_adapter: null },
        { intent: 'task_debt', primary: ['governance_omo'], secondary: [], requires_adapter: null },
        { intent: 'card_ops', primary: ['cards_vector', 'kos'], secondary: ['gbrain'], requires_adapter: null },
        { intent: 'general', primary: ['kos', 'gbrain'], secondary: ['mem0'], requires_adapter: null }
      ],
      inventory_comparison: {
        skills: { observed: 42, declared: 40, status: 'DRIFT', observed_basis: 'allowlisted_path_inventory', declared_basis: 'catalog_projection' },
        workflows: { observed: 25, declared: 24, status: 'DRIFT', observed_basis: 'allowlisted_path_inventory', declared_basis: 'catalog_projection' }
      }
    },
    proposals: [{ candidate_key: 'candidate:1', title: 'Review mapping', reason: 'Unbound evidence', next_action: 'Review only', owner_role: 'governance reviewer', upstream_refs: ['gap:unbound'], acceptance: ['Explicit mapping'], dependencies: ['Human review'], forbidden: ['Ledger write', 'dispatch'], formal_bet_id: null, status: 'review_candidate' }],
    reports: {
      history: { points: [], coverage: { actual_days: 1, expected_days: null, limitations: ['No backfill'] } },
      current: {
        daily: [{ id: 'daily:1', kind: 'daily', title: 'Daily observation', period: '2026-09-08', observed_at: '2026-09-08T02:00:00Z', coverage: { samples: 1 }, summary: 'Partial sources', changes: ['First sample'], blockers: ['Missing HumanVerdict'], missing_evidence: ['Trust outcome'], next_actions: ['Collect evidence'], proposal_keys: ['candidate:1'], source_refs: ['/evidence'], markdown: '# Daily observation\n\nPartial sources.' }],
        weekly: [{ id: 'weekly:1', kind: 'weekly', title: 'Weekly observation', period: '2026-W37', observed_at: '2026-09-08T02:00:00Z', coverage: { actual_days: 1 }, summary: 'Partial window', changes: [], blockers: [], missing_evidence: ['Six days absent'], next_actions: [], proposal_keys: [], source_refs: ['/evidence'], markdown: '# Weekly observation\n\nPartial window.' }],
        phases: [{ id: 'phase:G0', kind: 'phase', title: 'G0 observation', period: 'G0', observed_at: '2026-09-08T02:00:00Z', coverage: { sampled: true }, summary: 'No exit decision', changes: [], blockers: [], missing_evidence: ['Phase authority verdict'], next_actions: ['Seek authority verdict'], proposal_keys: [], source_refs: ['/evidence'], markdown: '# G0\n\nNo exit decision.' }]
      },
      archive: [
        { id: 'daily:0', kind: 'daily', title: 'Yesterday observation', period: '2026-09-07', observed_at: '2026-09-07T02:00:00Z', coverage: { samples: 1 }, summary: ['Archived daily sample'], changes: [], blockers: ['Archived-only blocker'], missing_evidence: ['Archived-only evidence'], next_actions: ['Archived-only action'], proposal_keys: [], source_refs: ['/archive/day-0'], markdown: '# Yesterday observation\n\nARCHIVED_MARKDOWN_ONLY.' },
        { id: 'weekly:0', kind: 'weekly', title: 'Older weekly observation', period: '2026-W36', observed_at: '2026-09-01T02:00:00Z', coverage: { actual_days: 2 }, summary: ['Older partial week'], changes: [], blockers: [], missing_evidence: ['Five days absent'], next_actions: [], proposal_keys: [], source_refs: ['/archive/week-0'], markdown: '# Older weekly observation\n\nHistorical sample.' },
        { id: 'daily:1', kind: 'daily', title: 'Duplicate current report copy', period: '2026-09-08', observed_at: '2026-09-08T02:00:00Z', coverage: { samples: 1 }, summary: ['Duplicate must not create a second option'], changes: [], blockers: ['Duplicate blocker must not replace current'], missing_evidence: [], next_actions: [], proposal_keys: [], source_refs: ['/archive/duplicate'], markdown: '# Duplicate' }
      ]
    }
  }
};
fixture.strategic.model.macro = actualModel.macro;
fixture.strategic.model.source_documents = actualModel.source_documents;
fixture.strategic.model.contradictions = structuredClone(actualModel.contradictions);
fixture.strategic.model.contradictions[0].source_refs[0].statement += ' ' + hostile;

function htmlFor(data) {
  const nav = basePanels.map(id => `<a href="#${id}">${id}</a>`).join('');
  const panels = basePanels.map((id, index) => `<section id="${id}" class="section${index ? '' : ' active'}"><h1>${id}</h1></section>`).join('');
  const json = JSON.stringify(data).replace(/</g, '\\u003c');
  return `<!doctype html><meta charset="utf-8"><style>
    :root{--paper:#edf2f6;--surface:#fff;--ink:#203a52;--muted:#60778c;--line:#d7e2eb;--blue:#3a64b3;--teal:#2e7e79;--amber:#ac721a;--red:#b54a54;--redwash:#fff0f1;--bluewash:#eaf0fc;--greenwash:#e7f3ef;--amberwash:#fff3df;--shadow:0 4px 24px #203a5209;--radius:13px;--display:serif;--body:sans-serif;--mono:monospace}*{box-sizing:border-box}html,body{margin:0;max-width:100%}body{background:var(--paper);color:var(--ink);font:14px/1.6 var(--body)}aside{width:228px;position:fixed;inset:0 auto 0 0;padding:20px;z-index:5;background:var(--paper);overflow-y:auto}nav{display:grid;gap:6px}nav a{display:flex;padding:7px;position:relative;color:var(--ink);text-decoration:none}main{margin-left:228px;padding:24px}.section{display:none}.section.active{display:block}.card{background:white;border:1px solid var(--line);padding:18px;border-radius:12px}.grid{display:grid;gap:16px}.two{grid-template-columns:1fr 1fr}.row{display:flex;justify-content:space-between;gap:12px}.chip{display:inline-block;padding:3px 8px;background:var(--bluewash)}.muted{color:var(--muted)}.small{font-size:12px}.mono{font-family:monospace}.btn{padding:7px 10px}.table-wrap{overflow:auto}table{border-collapse:collapse;width:100%}td,th{padding:9px;border-bottom:1px solid var(--line)}.empty{padding:20px}.note{padding:12px;background:var(--amberwash)}@media(max-width:720px){aside{position:static;width:auto}main{margin:0;padding:12px}.two{grid-template-columns:1fr}}
  </style><aside><nav aria-label="全景板块">${nav}</nav></aside><main id="main">${panels}<footer class="foot">foot</footer></main><script>
  const D=${json}; window.D=D; const esc=x=>String(x??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])); const dt=x=>x?new Date(x).toISOString():'未观测'; const chip=(s,t='')=>'<span class="chip '+t+'">'+esc(s)+'</span>'; const fileLink=p=>'file://'+encodeURI(p||''); const RELATED={panorama:['panorama-atlas'],metrics:['metrics-evidence'],loops:['loops-feedback']}; function go(name){if(!name||!(document.getElementById(name)||document.getElementById((RELATED[name]||[])[0]))?.classList.contains('section'))name='orient';document.querySelectorAll('.section').forEach(x=>x.classList.toggle('active',x.id===name||(RELATED[name]||[]).includes(x.id)));document.querySelectorAll('nav a').forEach(x=>x.toggleAttribute('aria-current',x.hash==='#'+name));window.scrollTo(0,0)} window.addEventListener('hashchange',()=>go(location.hash.slice(1))); go(location.hash.slice(1));
  <\/script><script>${source.replace(/<\/script/gi, '<\\/script')}<\/script>`;
}

async function check(name, action) {
  try { await action(); process.stdout.write(`PASS ${name}\n`); }
  catch (error) { process.stderr.write(`FAIL ${name}\n${error.stack}\n`); throw error; }
}

(async () => {
  assert.ok(source, 'strategy_ui.js must exist before UI tests can run');
  assert.doesNotThrow(() => new Function(source), 'strategy_ui.js must be valid JavaScript');
  const browser = await chromium.launch({ executablePath: '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', headless: true });
  try {
    const page = await browser.newPage({ viewport: { width: 1440, height: 1000 } });
    page.setDefaultTimeout(8000);
    const errors = [];
    page.on('pageerror', error => errors.push(error.message));
    await page.setContent(htmlFor(fixture), { waitUntil: 'domcontentloaded' });

    await check('adds five strategic panels and five semantic navigation groups', async () => {
      assert.deepEqual(await page.locator('main .section').evaluateAll(nodes => nodes.map(x => x.id)), [...basePanels, ...strategicSectionIds]);
      assert.deepEqual(await page.locator('nav .strategy-nav-group').evaluateAll(nodes => nodes.map(x => x.getAttribute('data-group'))), ['strategy', 'execution', 'architecture-loops', 'evidence', 'knowledge-evolution']);
      // basePanels(11) + newLinks(7: panorama/trace/metrics/loops/learning/
      // topology/mof-grid -- none pre-exist in this isolated fixture, so all
      // get created fresh) = 18. This was hardcoded 16 before, which never
      // actually ran (the assertion just above always threw first) -- a
      // latent staleness unrelated to this session's id rename, only
      // surfaced once that first assertion got fixed.
      assert.equal(await page.locator('nav a').count(), 18);
    });

    await check('renders hostile source text without creating executable markup', async () => {
      assert.equal(await page.locator('img').count(), 0);
      assert.equal(await page.evaluate(() => window.__xss), undefined);
      assert.match(await page.locator('#panorama-atlas').innerText(), /hostile/);
    });

    await check('shows failed source state and retained prior observation explicitly', async () => {
      const text = await page.locator('#strategy-source-states').innerText();
      assert.match(text, /STALE/);
      assert.match(text, /UNAVAILABLE/);
      assert.match(text, /上次|previous|此前/);
      assert.match(text, /2026/);
      assert.match(text, /prefix:4096/);
      assert.match(text, /仅前缀|非全文件/);
      assert.match(text, /prefix_only/);
      assert.match(await page.locator('#strategy-source-rows').textContent(), /范围未提供.*不.*全文件/);
    });

    await check('radar marks unknown axes without closing or zero-filling the vector', async () => {
      await page.locator('nav a[href="#metrics"]').click();
      assert.ok(await page.locator('#strategy-radar [data-axis-state="unknown"]').count() >= 5);
      assert.equal(await page.locator('#strategy-radar polygon[data-observation]').count(), 0);
      assert.match(await page.locator('#strategy-radar').innerText(), /\?/);
      assert.match(await page.locator('#metrics-evidence').innerText(), /诊断.*不(?:是|等于).*最终|不是最终目标/);
    });

    await check('radar rejects unproven, stale, diagnostic, and partially-proven dimensions', async () => {
      assert.equal(await page.locator('#strategy-radar [data-axis-key="value"]').getAttribute('data-axis-state'), 'unknown');
      assert.equal(await page.locator('#strategy-radar [data-axis-key="operation"]').getAttribute('data-axis-state'), 'unknown');
      assert.equal(await page.locator('#strategy-radar [data-axis-key="learning"]').getAttribute('data-axis-state'), 'proven');
      const status = await page.locator('#strategy-axis-status').innerText();
      assert.match(status, /Unproven value declaration|No outcome proof/);
      assert.match(await page.locator('#strategy-metric-rows').innerText(), /\/evidence\/learning\.json/);
      assert.doesNotMatch(await page.locator('#strategy-metric-rows').innerText(), /\[object Object\]/);
    });

    await check('long machine reasons stay contained and the radar aligns to the top', async () => {
      const layout = await page.evaluate(() => {
        const shell = document.querySelector('.strategy-radar-shell');
        const radar = document.querySelector('.strategy-radar-wrap');
        const cards = [...document.querySelectorAll('#strategy-axis-status .strategy-score')];
        const obligations = [...document.querySelectorAll('.strategy-obligation')];
        return { shellTop: shell.getBoundingClientRect().top, radarTop: radar.getBoundingClientRect().top, cards: cards.map(card => ({ client: card.clientWidth, scroll: card.scrollWidth, minWidth: getComputedStyle(card).minWidth, overflowWrap: getComputedStyle(card).overflowWrap })), obligations: obligations.map(card => ({ client: card.clientWidth, scroll: card.scrollWidth, overflowWrap: getComputedStyle(card).overflowWrap })) };
      });
      assert.ok(Math.abs(layout.radarTop - layout.shellTop) <= 8, JSON.stringify(layout));
      assert.ok(layout.cards.every(card => card.scroll <= card.client && card.minWidth === '0px' && card.overflowWrap === 'anywhere'), JSON.stringify(layout.cards));
      assert.ok(layout.obligations.every(card => card.scroll <= card.client && card.overflowWrap === 'anywhere'), JSON.stringify(layout.obligations));
      assert.equal(await page.locator('#strategy-axis-status details[data-axis-reason]').count(), 6);
      assert.equal(await page.locator('#strategy-axis-status details[data-axis-reason][open]').count(), 0);
      assert.doesNotMatch(await page.locator('#strategy-axis-status').innerText(), new RegExp(longMachineReason));
      assert.match(await page.locator('#strategy-axis-status').textContent(), new RegExp(longMachineReason));
    });

    await check('cycle-safe trace supports fill then immediate first click', async () => {
      await page.locator('nav a[href="#trace"]').click();
      const input = page.locator('#strategy-trace-search');
      await input.fill('Alpha');
      await page.locator('#strategy-trace-tree button[data-trace-id]').first().click();
      const detail = await page.locator('#strategy-trace-detail').innerText();
      assert.match(detail, /Alpha objective/);
      assert.match(detail, /upstream|downstream|上游|下游/i);
      assert.match(detail, /prefix:2048/);
      assert.match(detail, /仅前缀|非全文件/);
      assert.ok((await page.locator('#strategy-trace-tree [data-cycle]').count()) <= 3, 'cycle traversal must be bounded');
    });

    await check('trace keeps missing and unbound entities in visible partitions', async () => {
      const text = await page.locator('#trace').innerText();
      assert.match(text, /缺失引用/);
      assert.match(text, /未关联/);
      assert.match(text, /Supply an explicit receipt reference/);
    });

    await check('document headings do not masquerade as requirement mapping', async () => {
      const text = await page.locator('#strategy-document-tree').innerText();
      assert.match(text, /draft/);
      assert.match(text, /advisory/);
      assert.match(text, /需求映射.*(?:未知|未建立|UNPROVEN)/);
    });

    await check('duplicate declared loop IDs retain source-section identities and known edge signs only', async () => {
      await page.locator('nav a[href="#loops"]').click();
      assert.equal(await page.locator('#strategy-loop-select option').count(), 2);
      assert.notEqual(await page.locator('#strategy-loop-select option').nth(0).getAttribute('value'), await page.locator('#strategy-loop-select option').nth(1).getAttribute('value'));
      assert.match(await page.locator('#loops-feedback').innerText(), /14\.19/);
      await page.locator('#strategy-loop-select').selectOption('doc:14.21:R4');
      assert.match(await page.locator('#strategy-loop-edges').innerText(), /negative/);
      assert.match(await page.locator('#strategy-loop-edges').innerText(), /delay/);
      assert.match(await page.locator('#loops-feedback').innerText(), /design.*(?:≠|not).*telemetry/i);
    });

    await check('all three source conflicts expose both original clauses with resolved provenance and no authority action', async () => {
      assert.equal(await page.locator('#strategy-conflicts details').count(), 3);
      assert.equal(await page.locator('#strategy-conflicts [data-conflict-ref]').count(), 6);
      const conflictText = await page.locator('#strategy-conflicts').textContent();
      assert.match(conflictText, /制度遗忘的坏回路 R4/);
      assert.match(conflictText, /制度连续性增强回路 R4/);
      assert.match(conflictText, /BET is a 1–4 week/);
      assert.match(conflictText, /leaf BET appetite is 0\.5–5 days/);
      assert.match(conflictText, /Outcome Observation → Human Adjudication/);
      assert.match(conflictText, /DRIFT/); assert.match(conflictText, /UNPROVABLE/);
      assert.match(conflictText, /5557cdbe1bcfa4c564e823bb5f4e9e1c53ad5f531632a0a01d4d1eeccee2d9c8/);
      assert.match(conflictText, /2026-09-07-织星主权智能操作系统白皮书-v2\.md/);
      assert.equal(await page.locator('#strategy-conflicts a[data-conflict-document]').count(), 6);
      assert.equal(await page.locator('#strategy-conflicts img').count(), 0);
      assert.equal(await page.evaluate(() => window.__xss), undefined);
      assert.equal(await page.locator('#strategy-conflicts button').evaluateAll(nodes => nodes.filter(node => /接受|修订|覆盖|写入/.test(node.textContent)).length), 0);
    });

    await check('learning distinguishes relation bases and renders the registered memory taxonomy', async () => {
      await page.locator('nav a[href="#learning"]').click();
      assert.match(await page.locator('#learning').innerText(), /explicit_field/);
      await page.locator('[data-learning-tab="issues"]').click();
      assert.match(await page.locator('#learning').innerText(), /filename_inferred/);
      await page.locator('[data-learning-tab="knowledge"]').click();
      assert.match(await page.locator('#learning').innerText(), /working/);
      assert.match(await page.locator('#learning').innerText(), /governance_ref/);
      assert.match(await page.locator('#learning').innerText(), /目录.*投影|投影.*目录/);
      assert.match(await page.locator('#learning').innerText(), /42.*40/s);
      assert.match(await page.locator('#learning').innerText(), /25.*24/s);
      assert.match(await page.locator('#learning').innerText(), /不是.*私人记忆.*数量|非.*私人记忆.*计数/);
      assert.match(await page.locator('#learning').innerText(), /temporal_fact/);
      const knowledgeText = await page.locator('#strategy-learning-content').textContent();
      assert.match(knowledgeText, /km1/);
      assert.match(knowledgeText, /prefix:1024/);
      assert.match(knowledgeText, /仅前缀|非全文件/);
    });

    await check('reports are selectable and candidates remain non-authoritative review packages', async () => {
      await page.locator('[data-learning-tab="reports"]').click();
      assert.equal(await page.locator('#strategy-report-select option').count(), 5);
      assert.match(await page.locator('#strategy-report-detail').innerText(), /Missing HumanVerdict/);
      const candidates = await page.locator('#strategy-candidates').innerText();
      assert.match(candidates, /review_candidate/);
      assert.match(candidates, /formal_bet_id.*null/);
      assert.match(candidates, /不写.*Ledger|Ledger.*不写/);
      assert.equal(await page.locator('#learning button').evaluateAll(nodes => nodes.filter(x => /写入|派工|执行候选/.test(x.textContent)).length), 0);
    });

    await check('archived reports stay selectable, labeled historical, deduplicated, and download their own markdown', async () => {
      await page.locator('#strategy-report-select').selectOption('daily:0');
      const detail = await page.locator('#strategy-report-detail').innerText();
      assert.match(detail, /历史样本|historical/i);
      assert.match(detail, /Archived-only blocker/);
      assert.doesNotMatch(detail, /Missing HumanVerdict|Duplicate blocker/);
      const pending = page.waitForEvent('download');
      await page.locator('#strategy-report-md').click();
      const item = await pending;
      const downloaded = fs.readFileSync(await item.path(), 'utf8');
      assert.match(downloaded, /ARCHIVED_MARKDOWN_ONLY/);
      assert.doesNotMatch(downloaded, /Partial sources|Missing HumanVerdict/);
      assert.equal(await page.locator('#strategy-report-select option[value="daily:1"]').count(), 1);
    });

    await check('macro map owns the full card width at readable original scale with internal scrolling', async () => {
      await page.setViewportSize({ width: 1440, height: 1000 });
      await page.locator('nav a[href="#panorama"]').click();
      await page.locator('#panorama-atlas.active').waitFor();
      const geometry = await page.evaluate(() => {
        const card = document.querySelector('#panorama-atlas .card');
        const map = document.querySelector('#strategy-macro-map');
        const shell = map.closest('.strategy-scroll');
        const svg = map.querySelector('svg');
        const label = svg.querySelector('[data-macro-id] text');
        const labels = [...svg.querySelectorAll('[data-macro-id] text:first-of-type')];
        return { cardWidth: card.getBoundingClientRect().width, shellWidth: shell.getBoundingClientRect().width, renderedSvgWidth: svg.getBoundingClientRect().width, viewBoxWidth: svg.viewBox.baseVal.width, labelFont: parseFloat(getComputedStyle(label).fontSize), scrollWidth: shell.scrollWidth, clientWidth: shell.clientWidth, labelCount: labels.length, labelWidths: labels.map(node => node.getBBox().width) };
      });
      assert.ok(geometry.shellWidth >= geometry.cardWidth * 0.9, JSON.stringify(geometry));
      assert.ok(geometry.renderedSvgWidth >= geometry.viewBoxWidth, JSON.stringify(geometry));
      assert.ok(geometry.labelFont >= 12, JSON.stringify(geometry));
      assert.ok(geometry.scrollWidth > geometry.clientWidth, JSON.stringify(geometry));
      assert.equal(geometry.labelCount, 23);
      assert.ok(geometry.labelWidths.every(width => width <= 118), JSON.stringify(geometry.labelWidths));
      assert.equal(await page.locator('#strategy-macro-detail-wrap').evaluate(node => node.open), false);
      const rightmostVisible = await page.evaluate(() => {
        const shell = document.querySelector('#strategy-macro-map').closest('.strategy-scroll');
        shell.scrollLeft = shell.scrollWidth;
        const nodes = [...shell.querySelectorAll('[data-macro-id]')];
        const rightmost = nodes.reduce((a, b) => a.getBoundingClientRect().right > b.getBoundingClientRect().right ? a : b);
        return rightmost.getBoundingClientRect().right <= shell.getBoundingClientRect().right + 1;
      });
      assert.equal(rightmostVisible, true);
    });

    await check('macro SVG nodes drill to provenance and SVG is downloadable', async () => {
      await page.locator('#strategy-macro-map [data-macro-id="S7"]').click();
      assert.equal(await page.locator('#strategy-macro-detail-wrap').evaluate(node => node.open), true);
      assert.match(await page.locator('#strategy-macro-detail').innerText(), /白皮书/);
      assert.match(await page.locator('#strategy-macro-detail').innerText(), /684/);
      const download = page.waitForEvent('download');
      await page.locator('#strategy-download-svg').click();
      assert.match((await download).suggestedFilename(), /\.svg$/);
    });

    await check('macro bands follow the vision-first semantic hierarchy', async () => {
      const bands = await page.locator('#strategy-macro-svg [data-macro-band]').allTextContents();
      assert.deepEqual(bands, ['sovereignty', 'meta_system', 'core_systems', 'cross_cutting_planes', 'end_to_end_loops', 'institutional_continuity', 'control_levels']);
    });

    await check('execution lens consumes the actual 20-node advisory drill model', async () => {
      await page.locator('#strategy-macro-lens').selectOption('execution');
      assert.equal(await page.locator('#strategy-macro-map [data-macro-id^="detail-"]').count(), 20);
      assert.match(await page.locator('#strategy-macro-scope').innerText(), /design[_ -]?only|advisory/i);
      assert.match(await page.locator('#strategy-macro-map').innerText(), /OutcomeObservation/);
      assert.match(await page.locator('#strategy-macro-map').innerText(), /HumanVerdict/);
    });

    await check('390px viewport has no document-level horizontal overflow', async () => {
      await page.setViewportSize({ width: 390, height: 844 });
      for (const id of strategicPanels) {
        await page.locator(`nav a[href="#${id}"]`).click();
        const widths = await page.evaluate(() => ({ doc: document.documentElement.scrollWidth, body: document.body.scrollWidth, viewport: innerWidth }));
        assert.ok(widths.doc <= widths.viewport && widths.body <= widths.viewport, `${id} overflows: ${JSON.stringify(widths)}`);
      }
    });

    const largeFixture = structuredClone(fixture);
    largeFixture.strategic.source_states = Array.from({ length: 700 }, (_, index) => ({
      id: `source-${String(index).padStart(4, '0')}`,
      path: `/bounded/source-${String(index).padStart(4, '0')}.json`,
      status: index < 650 ? 'OBSERVED' : index < 675 ? 'ERROR' : 'PARTIAL',
      observed_at: '2026-09-08T02:00:00Z',
      reason: index < 650 ? undefined : `fixture-state-${index}`,
      partial: index >= 675
    }));
    const largePage = await browser.newPage({ viewport: { width: 1440, height: 1000 } });
    largePage.setDefaultTimeout(8000);
    await largePage.setContent(htmlFor(largeFixture), { waitUntil: 'domcontentloaded' });
    await check('700 sources stay behind exact paged diagnostics without burying the map', async () => {
      await largePage.locator('nav a[href="#panorama"]').click();
      const mapPrecedesDiagnostics = await largePage.evaluate(() => Boolean(document.querySelector('#strategy-macro-map').compareDocumentPosition(document.querySelector('#strategy-source-states')) & Node.DOCUMENT_POSITION_FOLLOWING));
      assert.equal(mapPrecedesDiagnostics, true);
      const summary = await largePage.locator('#strategy-source-summary').innerText();
      assert.match(summary, /700/); assert.match(summary, /650/); assert.match(summary, /25/);
      assert.equal(await largePage.locator('#strategy-source-preview .strategy-source-state').count(), 3);
      assert.equal(await largePage.locator('#strategy-source-diagnostics').evaluate(node => node.open), false);
      assert.equal(await largePage.locator('#strategy-source-rows tr').count(), 25);
      await largePage.locator('#strategy-source-diagnostics summary').click();
      await largePage.locator('#strategy-source-search').fill('source-0699');
      assert.match(await largePage.locator('#strategy-source-count').innerText(), /1 \/ 700/);
      assert.match(await largePage.locator('#strategy-source-rows').innerText(), /source-0699/);
      assert.match(await largePage.locator('#strategy-source-rows').innerText(), /fixture-state-699/);
    });
    await largePage.close();

    const recordFixture = structuredClone(fixture);
    recordFixture.strategic.records.retros = Array.from({ length: 390 }, (_, index) => ({
      id: `retro-${String(index).padStart(4, '0')}`,
      title: `Retrospective record ${index}`,
      kind: 'retro', status: 'recorded',
      source: { path: `/retros/retro-${String(index).padStart(4, '0')}.md`, line: index + 1 },
      observed_at: '2026-09-08T02:00:00Z', bet_refs: [`BET-${index}`],
      relation_basis: index % 2 ? 'explicit_field' : 'filename_inferred',
      facts: { note: `bounded-metadata-${index}-${'x'.repeat(180)}` }
    }));
    const recordPage = await browser.newPage({ viewport: { width: 390, height: 844 } });
    recordPage.setDefaultTimeout(8000);
    await recordPage.setContent(htmlFor(recordFixture), { waitUntil: 'domcontentloaded' });
    await check('390 retros use a shared 25-row pager with last-page and immediate search/filter access', async () => {
      await recordPage.locator('nav a[href="#learning"]').click();
      assert.equal(await recordPage.locator('#strategy-learning-content .strategy-record').count(), 25);
      assert.match(await recordPage.locator('#strategy-record-count').innerText(), /1.*25.*390/);
      await recordPage.locator('[data-record-page="last"]').click();
      assert.match(await recordPage.locator('#strategy-record-count').innerText(), /376.*390.*390/);
      assert.match(await recordPage.locator('#strategy-learning-content').innerText(), /retro-0389/);
      await recordPage.locator('#strategy-record-search').fill('retro-0389');
      await recordPage.locator('#strategy-record-basis').selectOption('explicit_field');
      assert.equal(await recordPage.locator('#strategy-learning-content .strategy-record').count(), 1);
      assert.match(await recordPage.locator('#strategy-record-count').innerText(), /1.*1.*390/);
      assert.match(await recordPage.locator('#strategy-learning-content').innerText(), /retro-0389/);
      const factsStyle = await recordPage.locator('#strategy-learning-content pre').evaluate(node => ({ whiteSpace: getComputedStyle(node).whiteSpace, overflowX: getComputedStyle(node).overflowX, width: node.scrollWidth, client: node.clientWidth }));
      assert.ok(factsStyle.whiteSpace === 'pre-wrap' || /auto|scroll/.test(factsStyle.overflowX));
      const widths = await recordPage.evaluate(() => ({ document: document.documentElement.scrollWidth, viewport: innerWidth }));
      assert.ok(widths.document <= widths.viewport, JSON.stringify(widths));
    });
    await recordPage.close();

    const missingTaxonomyFixture = structuredClone(fixture);
    delete missingTaxonomyFixture.strategic.knowledge;
    const missingTaxonomyPage = await browser.newPage({ viewport: { width: 390, height: 844 } });
    await missingTaxonomyPage.setContent(htmlFor(missingTaxonomyFixture), { waitUntil: 'domcontentloaded' });
    await check('missing memory taxonomy stays UNKNOWN without invented six lanes', async () => {
      await missingTaxonomyPage.locator('nav a[href="#learning"]').click();
      await missingTaxonomyPage.locator('[data-learning-tab="knowledge"]').click();
      assert.match(await missingTaxonomyPage.locator('#strategy-learning-content').innerText(), /taxonomy.*UNKNOWN|记忆类型.*UNKNOWN/i);
      assert.equal(await missingTaxonomyPage.locator('.strategy-memory-lane').count(), 0);
      assert.doesNotMatch(await missingTaxonomyPage.locator('#strategy-learning-content').innerText(), /affective|relational|prospective/);
    });
    await missingTaxonomyPage.close();

    assert.deepEqual(errors, [], `browser errors: ${errors.join('; ')}`);

    const emptyPage = await browser.newPage({ viewport: { width: 390, height: 844 } });
    await emptyPage.setContent(htmlFor({ ...fixture, strategic: undefined }), { waitUntil: 'domcontentloaded' });
    await check('missing strategic payload renders an honest skeleton without invented facts', async () => {
      assert.equal(await emptyPage.locator('main .section').count(), 16);
      const text = await emptyPage.locator('#panorama-atlas').innerText();
      assert.match(text, /等待|尚未|不可用|UNAVAILABLE/);
      assert.doesNotMatch(text, /\b100%\b|已完成/);
      assert.equal(await emptyPage.locator('#strategy-macro-map [data-macro-id]').count(), 0);
    });
    await emptyPage.close();
  } finally {
    await browser.close();
  }
})().catch(error => { process.stderr.write(String(error.stack || error) + '\n'); process.exitCode = 1; });
