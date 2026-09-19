# Strategic observatory implementation progress

Scope: the 2026-09-08 user-requested local dashboard extension only. This is a development checklist, not a BET ledger, execution queue, or authority grant.

Design: Documents library `10-纲领与架构/全景驾驶舱蓝图执行映射与度量设计-v1.md`.

- [x] S0: inspect actual whitepaper/blueprint/contract and runtime metadata schemas; identify ID/temporal/measurement ambiguities.
- [x] S1: bounded full eligible metadata index and pure projection; 32 focused tests including 81 actual knowledge metadata records.
- [x] S2: five strategic views and grouped navigation; final full-width graph, hash-scope and metric-card readability revisions verified.
- [x] S3: sampled history, daily/weekly/phase reports and export; corruption/privacy review fixes verified.
- [x] S4: refresh integration, source retention, publication and documentation registry.
- [x] S5: independent evidence/authority review, complete regression and visual QA.

Frozen application contract (new keys may be added, existing keys keep meaning):

`D.strategic = {schema, observed_at, state, source_states, documents, model, trace, metrics, records, proposals, reports}`.

- `source_states`: array of `{id,path,status,sha256,observed_at,reason?,partial?}`; per-source status is observation, not business health.
- `documents`: array of `{id,title,path,sha256,observed_at,approval_state,authority_class,sections:[{id,title,level,line}],relations}`.
- `model`: presentation-only model from strategy_model.json, source-digest checked. `macro.nodes[{id,label,band,description,source_key,section,line,kind,ref_panel}]`, `macro.edges[{from,to,label,relation_basis}]`, `source_documents{key:{document_id,path,sha256}}`, `loops[{id,declared_id,label,type,sensor,controller,actuator,feedback,delay,brake,source_key,line,section,proof_state,variables,links}]`, `contradictions`.
- `trace`: `{nodes:[{id,kind,title,status,source,observed_at,evidence_class,facts}], edges:[{from,to,relation,relation_basis,source}], gaps:[{id,kind,title,entity_id?,source?,next_action,severity}], root_ids, counts, cycles, scope}`. Every explicit entity available in the bounded sources is searchable; source is an object with `path,sha256,line?,observed_at`. Missing refs are gaps, not implicit bindings. Graph IDs must be globally unique and display raw ID in facts when namespaced.
- `metrics`: array of `{id,title,category,dimension,current,baseline,target,operator,unit,numerator,denominator,verdict,evidence_class,source_refs,observed_at,missing_reason,exclusions,normalization:{score,reason}}`. All unknown numeric values including normalization.score are null. Radar uses ONLY explicitly normalized proven numeric observations; category diagnostic cannot be labeled final vision progress.
- `records`: `{issues:[],retros:[],runs:[],knowledge:[]}` each record `{id,title,kind,status,source,observed_at,bet_refs,relation_basis,facts}`. Records never contain raw prompts/memory/body/env or executed commands.
- `proposals`: array `{candidate_key,title,reason,next_action,owner_role,upstream_refs,acceptance,dependencies,forbidden,formal_bet_id:null,status:'review_candidate'}`. No automatic authoritative writeback.
- `reports`: parent-owned `{history:{points,coverage},current:{daily,weekly,phases},archive:[]}`; each report `{id,kind,title,period,observed_at,coverage,summary,changes,blockers,missing_evidence,next_actions,proposal_keys,source_refs,markdown}`. UI can choose period/phase and download existing contents. Report is advisory, not a formal retro or phase exit decision.

`collect_strategy_sources()` reads local bounded allowlists only. `build_strategy(snapshot,supplemental)` derives view state without mutation or subprocesses. `publish_reports(strategy,history,observed_at)` returns report contents; parent persists only generated artifacts inside existing refresh flock.

Scope isolation: source/model/UI workers do not edit refresh.py, live_server.py, templates, Documents registry, Ledger, or running services. Parent handles integration and reports. All use apply_patch and preserve others' edits.

## Live handoff state (2026-09-08 implementation)

Latest integration is published at localhost; overall PARTIAL accurately reflects invalid optional gap-registry YAML. Final-generation original regression 35 PASS, strategic real-browser 36 PASS, UI fixtures 23 PASS and backend suite 107 PASS. Earlier receipts are retained as historical evidence; the final receipt below identifies the accepted local dashboard bytes.

- Macro model complete: strategy_model.json; 23 macro nodes, 20 execution detail nodes, 15 unproven loop contracts, 3 disclosed conflicts, 5 matching full source digests. W/B IDs resolved through Documents registry.
- strategy_reports.py is wired into the production refresh; 18 focused report tests pass. History corruption is preserved and reported, nested metadata privacy is allowlisted, prefix hash scope survives history and Markdown.
- Final content verification found the knowledge page had empty records and a generic taxonomy. Collector/projection now preserve 81 actual records (42 skills, 25 workflows, 6 memory types, 8 routes). Private memory bodies and commands are excluded; skill digests explicitly cover frontmatter prefix bytes only.
- Source/projection and UI workers are finished. Independent evidence/privacy review and final real-browser QA have passed; no production refresh or service writes were performed by workers.
- UI received additional contract corrections: exact proof allowlist (not substring unproven), weakest mandatory dimension instead of first metric, structured source refs formatting, actual macro.detail_example execution lens.
- Documents design registered as ZX-DOC-STRATEGIC-OBSERVATORY-001; registry remains advisory. No Workspace/Ledger/PR changes.
- Native automation `automation` remains existing 5-minute heartbeat; prompt now explicitly permits generated report/history artifacts and restricted metadata, no new timer and no SSOT writes.
- All 11 probes, projection, reports, template injection and stale-data retention are integrated. Publication removes identical duplicate caches via source_aliases rather than dropping eligible records, and enforces the unchanged 8MiB budget. The shared Workspace, Ledger, PRs, accepted source documents and business runtime remain unchanged.
- Local dashboard scope is delivered. Do not claim the larger active goal, A1–A9 recovery, or canonical execution/value completion.

## Final verification receipt — 2026-09-08

- Published at `2026-09-08T05:56:33.786160Z`; generation `114156eb4a1dd9fb2d8b`; HTML SHA-256 `1a1aa500845eebc5b9f9322b8759f41ba76d7ee8e8519bade24cc4ce04dbb4f2`.
- Cache size 6,840,828 bytes, below unchanged 8MiB limit. Snapshot: 38 documents, 755 headings, 3,009 trace nodes, 3,360 edges, 24 gaps, no graph cycles or truncation; 81 knowledge metadata records; 18 metrics; 22 non-authoritative review candidates; 9 phase report previews.
- Backend: 107/107 unittest checks PASS. UI fixtures: 23/23 PASS, including original-scale macro, full source hash scope, exact knowledge taxonomy, long metric-reason containment and complete expandable text.
- Original live-browser regression: 35/35 PASS, `playwright-qa-20260908T055712Z/report.json`.
- Strategic live-browser regression: 36/36 PASS, `strategic-qa-20260908T055704Z/strategic-qa-report.json`; source generation and HTML SHA match publication. Parent and independent browser agent visually inspected the final macro and radar top screenshots. Zero JavaScript/console errors or failed requests.
- Independent evidence/privacy reviewer: final bounded PASS, no remaining P1/P2. The last prefix-digest reporting ambiguity is fixed; UI and reports do not imply full-file hashes for prefix reads.
- Readonly service remains PID 95053 at 127.0.0.1:43191, same service-code SHA. Existing native 5-minute heartbeat remains ACTIVE, no new timer.
- Truth remains PARTIAL: optional `workspace:.omo/debt/gap-registry.yaml` has a YAML parse error. Macro model CURRENT means matching actually read source digests only. Fifteen loop contracts remain UNPROVABLE, value remains unmeasured without the required proof adapter, and the 3 source conflicts remain disclosed. No operational/value completion is implied.
- Actual knowledge inventory versus existing projection: skills 42/40 and workflows 25/24, both DRIFT, not silently reconciled. Private memory bodies are not collected. Native Orca/Multica/Ruflo raw logs are not claimed connected.
- Final app preview request queued for the calling task at `http://127.0.0.1:43191/#panorama`. No Workspace, Ledger, PR, accepted authority document or business runtime was modified by this local dashboard delivery.
