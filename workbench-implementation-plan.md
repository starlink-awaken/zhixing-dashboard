# Project Observatory Workbench v2 Implementation Plan

## Authoritative execution handoff — 2026-09-08

W1/W2/W3 local observer product scope is implemented and released; R1 controlled promotion and cold-reader verification are complete. Full details and exact-time receipts: [workbench-release-report.md](./workbench-release-report.md). The unchecked lists below are the original pre-execution plan, not a live task queue; use this handoff and the fixed receipts for actual state.

- Production PID20589, same loopback43191. Server/query hashes are attested by `/health`. 149 backend +23 strategy fixtures +20 workbench fixtures pass; live original35, strategic36 and workbench11 pass on recorded generations.
- Source data still PARTIAL: Multica inventory intermittently unavailable and gap-registry YAML invalid. No product test success waives these source gaps or A1–A9.
- API and Agent instructions now specify metadata/original-text privacy boundaries, generation/fullhash, exact byte budget, required navigation scope, label-only lens, disabled controls and no ContextPack/ACK.
- A final native scheduler read found30min, not the earlier assumed5min. The existing automation was corrected via automation_update to5min and re-read; no duplicate scheduler. This scoped timing correction is the only exception to the original preserve-schedule assumption below.
- W4/W5 canonical context/control integration remains NOT_IMPLEMENTED and gated. Precise gate record pointers, missing stage graph edges, adaptive task-specific material selection and authenticated Role policies are tracked in the release report; do not infer them from a successful observer brief.
- Frozen pre-W1 backup and pre-release observation remain under `.staging-workbench-v2.xYEweB`. Do not run that directory's producer against production or replay its one-time release helper.
- Recovery clone remains preserved; no workflow/claim renewal or source repair was performed as part of this Dashboard turn. Existing shared-tree changes are not ours to revert.

> For agentic workers: execute task-by-task with independent evidence/privacy and UX review. The main agent owns the existing local application and publication; delegated agents only inspect/review. This is a development checklist, not a second Ledger.

Goal: make the current project observatory usable as a human working surface and a bounded, version-aware Agent read surface, while keeping every effective operation at canonical OMO admission.

Architecture: pure queries over the existing published snapshot; one loopback GET-only server and optional CLI share the same module. Human workbench uses those queries and stable entity links. No new collection source, authority entity, dispatcher, business database or schedule.

Tech stack: Python stdlib/unittest, existing vanilla HTML/CSS/JavaScript, existing Playwright with installed Chrome.

Design: `/Users/xiamingxing/Documents/学习进化/基建架构/织星主权智能操作系统文档库/10-纲领与架构/项目全景工作台与Agent读面设计-v2.md`.

## Global constraints

- Application root: `/Users/xiamingxing/.local/share/zhixing-dashboard`; shared Workspace and its bindings/state are read-only.
- Existing 16 panels remain. New workbench is an entry/interaction layer, not a parallel planning SSOT.
- No POST/PUT/PATCH/DELETE, no command execution, no query-triggered refresh or service launch, no arbitrary file/URL fetch.
- Role/lens is presentation only; `authorization_mode=single-user-loopback`, `role_is_authority=false`, `sufficient_for_write=false`.
- Formal L4ContextPack/ACK/Role/Claim/BET/control integration remains separately gated. Read responses are transient representations, not those business entities.
- Version mismatch is explicit; response and snapshot content hashes are separate from generation ID. Prefix hashes never imply full-file hashes.
- JSON responses ≤128KiB; list default20/max50; neighbors depth1–2/max100; brief budget4–64KiB. Token count is not invented.
- No schema/metric/authority substitution, unknown-as-zero, false total vision score, or relation inferred from similar names.
- Tests and docs are part of every deliverable. Do not create Git commits in the non-repository application or mutate the retained recovery clone.

## W1. Pure read model and HTTP/CLI contract

Before any running-code edit: freeze the existing verified source, old HTML/current snapshot, process identity and SHA manifest. Copy the owned application source into a scoped staging directory. All W1–W3 implementation and tests run there; production code remains unchanged until R1 promotes the verified set while holding the existing refresh.lock. Do not run staging refresh.py against its production APP constant.

Files (staging first): create `observatory_query.py`, `test_observatory_query.py`, `test_observatory_http.py`; modify `live_server.py`, `test_live_server.py` for compatible, pinned document reads. No production restart until all W1/W2/W3 tests pass.

Public interfaces:

```python
class QueryError(Exception):
    status: int
    code: str

class ObservationIndex:
    def __init__(self, snapshot: dict, snapshot_digest: str | None = None,
                 observed_now: str | None = None): ...
    def query(self, operation: str, params: dict[str, str]) -> dict: ...

class SnapshotStore:
    def __init__(self, path): ...
    def load(self) -> ObservationIndex: ...
```

The signatures are the seam to test; implementation must validate its inputs rather than add test-only behavior. Queries: manifest, summary, search, entity, neighbors, brief, controls, changes. HTTP document reads stay in the existing nofollow resolver, extended with expected generation/full digest and line bounds.

- [ ] Write RED tests: module exists; duplicate node ambiguity; raw declaration/proof/freshness separation; projected metadata privacy; search pagination; cursor filter/generation binding; cyclic neighbors; mandatory omissions under byte budget; unknown role rejection; controls disabled; canonical digest; unchanged input; corrupt/oversize/symlink snapshot; actual CLI JSON purity.
- [ ] Run `/opt/homebrew/bin/python3 -B -m unittest test_observatory_query -v`; first feature assertion must fail before code exists.
- [ ] Implement real projection/query logic and run the same tests GREEN. Supplement actual-source parity counts without pinning mutable global inventory values.
- [ ] HTTP RED: `/api/v1/manifest` currently404; add tests for all routes, unknown/duplicate query rejection, Host/Origin, generation mismatch, pinned document content drift and no mutation methods. New `/api/v1/document` requires both generation and expected_sha256; missing either or requesting a prefix hash scope returns400. Old `/document?id=` remains explicitly legacy-unpinned and must not appear in new Agent examples as a pinned read.
- [ ] Implement GET routes using `server.snapshot_store.load().query(operation, params)` only. Catch typed query/document errors; do not call refresh or external adapters.
- [ ] Run query+HTTP+existing server tests. Verify no actual source/file/process writes by observing isolated test fixtures and denying those operations at the pure query boundary.

Representative contract test:

```python
index = ObservationIndex(sample_snapshot, observed_now='2026-09-08T06:00:00Z')
result = index.query('brief', {'id': 'bet:BET-TEST-1', 'lens': 'executor', 'budget_bytes': '4096'})
assert result['read_only'] is True
assert result['data']['sufficient_for_write'] is False
assert len(json.dumps(result, ensure_ascii=False, separators=(',', ':')).encode()) <= 4096
assert sample_snapshot == untouched_copy
```

## W2. Working surface, shared entity navigation and continuity

Files: create `workbench_ui.js`, `test_workbench_ui.cjs`; modify `template.html`, `strategy_ui.js`, `ui_extensions.js` only at integration seams; modify `refresh.py::render` to append the new module. Tests consume the same query response contracts as W1.

- [ ] RED fixture tests: workbench entry, actual first-screen attention/search, entity permalink, clickable adjacency/source refs, explicit declaration/proof/freshness, candidate single export, HTML injection inert, per-role lens not authority.
- [ ] Implement the workbench entry with compact permission/freshness status, up to3 non-weighted attention items, global metadata search, full entity drawer and original-view links. Use existing theme tokens, with regular text14–16px and utility≥12px.
- [ ] Replace text-only trace/BET relations with safe canonical entity links when a unique object is present; preserve missing refs as unresolved text, not guessed links.
- [ ] Persist only view state: route/focus/query/tab/page/expanded details/scroll and reading preference. Do not persist a second fact copy. New snapshot readiness must be visible while reading is held.
- [ ] RED then GREEN refresh continuity: two60-second ticks, reload, back/forward, dialog and inline detail; no search/focus loss. Pinned reading cannot silently acquire a different generation.
- [ ] Run `/opt/homebrew/bin/node test_workbench_ui.cjs` and existing `test_strategy_ui.cjs`. Add real long strings, contradictory evidence labels, generation conflict and offline API fixtures.

Representative browser checks:

```javascript
await page.locator('#workbench-search').fill('BET-TEST-1');
await page.locator('[data-observer-entity="bet:BET-TEST-1"]').first().click();
await page.reload();
await expectEntity('bet:BET-TEST-1');
assert.match(await page.locator('#workbench-entity').innerText(), /源声明/);
assert.match(await page.locator('#workbench-entity').innerText(), /本次证明/);
```

## W3. Coverage, specific review candidates, changes and control handoff

Files: query module/UI plus focused `strategy_projection.py` candidate derivation if needed, its existing tests, and `refresh.py` generated previous-snapshot cache.

- [ ] RED per-gap candidate tests: duplicate_identity, missing_reference, missing_binding, source_unavailable, unmeasured. Each output preserves source refs, concrete exit criteria, dependency and prohibited effects; no formal BET assigned.
- [ ] Add coverage drill (indexed/readable/binding/unknown/intentional exclusion), candidate details and single-item review download. Expose real template insufficiency as missing, not ready.
- [ ] Add read-only control catalogue: action owner, prerequisites, grounding refs, execution_enabled=false, no callable executor. UI supports inspection/export only.
- [ ] Add changes over the current and immediately previous valid snapshot, excluding observation-only timestamps. Missing old generation yields RESET_REQUIRED; source failure or lost coverage cannot be labeled confirmed deletion.
- [ ] Preserve existing scheduler and reports. Read calls do not publish reports or refresh sources.
- [ ] Verify explicit-loop/authority conflicts remain visible, no metric or operational proof is promoted, and old failure artifacts remain untouched.

## R1. Documentation, controlled release and cold Agent read trial

Files: `API.md`, `INTERFACE.yaml` as interface navigation (implementation is the contract owner), `AGENT-READING.md`; Documents design/runtime guide/registry; final fixed-time QA artifacts.

- [ ] Document discovery→summary→search→entity→neighbors→brief with exact CLI/HTTP examples and output budget/error meanings; specify mandatory canonical re-read before any write.
- [ ] Run the complete backend suite, all UI fixtures, original35 and strategic36 browser checks plus workbench-specific flows. Use actual published generation, not prior receipts.
- [ ] Verify the old source/HTML/hash backup created before W1 remains intact. Read current health and exact process command/start identity/port. If any mismatch, do not stop it. Acquire existing refresh.lock across source promotion and the controlled process upgrade; no heartbeat may publish a mixed source set.
- [ ] With tests green, stop only the verified owned readonly process, confirm that exact handle is terminal and its port free, then launch the new version through existing owner lifecycle. No general restart, process cleanup or timer change.
- [ ] Refresh once, validate new API health/code digest/generation against rendered page and source states. Known source PARTIAL remains explicit.
- [ ] Fresh independent observer agent reads only manifest/summary/focused brief and canonical pointers; it must identify source scope, current unknowns, prohibition on writes, next legal action and packet incompleteness. No runtime actions are part of this trial.
- [ ] Publish final scope/evidence and mark W1–W3 plus R1 complete only when verified. Keep design milestones W4/W5 (canonical context/control) separate and gated; never conflate local release R1 with canonical W4.

## Rollback

Before release, failures leave the existing process and page running. After release, rollback only when the new owned process identity is known; restore exact backed-up app/server bytes, restart only that owned readonly endpoint, verify old code digest and 16 existing panels. Never delete or rewrite source Workspace/Ledger/runtime evidence to repair a view.

## Deferred, not waived

Formal ASD/Cockpit registration, authenticated Role policies, ContextPack successor/ACK, OMO action dispatch and real operational/value closure require their canonical accepted bindings and A1–A9. This work does not implement a substitute. Their milestones and blockers must stay visible on the workbench.

## Current staging handoff

- Working source: `/Users/xiamingxing/.local/share/zhixing-dashboard/.staging-workbench-v2.xYEweB/app`.
- Frozen previous source/page/JSON: sibling `previous/`; all SHA values in sibling `BASELINE.md`. Never run staging refresh.py as a producer: its APP constant still targets production.
- Production modules remain unchanged; v2 design and its mutable Documents registration are authored. Production old-code snapshot was safely refreshed at `2026-09-08T06:56:37Z`; HTML `0cea45b3a8698db44bb6dec44e86fb87ee07a24f19ae8b073c5dd32ac8c58bc6`, 3023 nodes/3375 edges/24 gaps. Known invalid optional gap-registry YAML remains the only source error.
- Staging W1: `observatory_query.py` and GET/CLI/pinned-document integration implemented. Query23 + HTTP8 + original server16 = 47 tests PASS. RED failures were observed before each feature/security correction.
- Staging W2: `workbench_ui.js` wired through staging refresh.render; template supports hash query fragments and delegates reload to view state. Existing UI modules expose bounded save/restore seams. New 12-scenario real-browser fixture suite PASS (`test_workbench_ui.cjs`), preserving original17-section total (16 + workbench).
- Fixes covered: malformed timestamps cannot leak raw objects; scalar metadata types; source declared/observed/proof/freshness split; numeric evidence is SOURCE_NUMERIC_OBSERVATION, never independently verified; source refs require path/fullhash/scope; raw-ID gaps and same-source-file association distinguish certainty; brief crops before size guard and uses exact wire bytes; CLI and downloads preserve compact wire JSON; source changes separate from semantic changes; input revision invalidates late search responses.
- Still needed before release: old trace/BET/capability cross-links and all per-panel state restoration; macro objects in the query index where explicitly sourced; candidate-specific exit/dependency preparation; actual previous-snapshot cache + bundle code attestation; API/interface/Agent-reading docs; full regressions, independent review, fresh-agent read trial and controlled promotion under existing refresh.lock. Do not mark W1–W3/R1 complete yet.
- The active recovery clone remains preserved and unmodified. Its branch-policy conflict audit was read-only; latest remote main was not fetched in this turn because the user steered back to Dashboard work.
