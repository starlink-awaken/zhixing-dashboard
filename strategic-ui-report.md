# Strategic UI S2 implementation report

Observed: 2026-09-08 Asia/Shanghai  
Scope: local read-only dashboard presentation only  
Authority: advisory UI; no Workspace, Git, Ledger, Memory, workflow, server, refresh, or service mutation

## Outcome

Implemented the five requested panels in `strategy_ui.js` while preserving the existing eleven panel IDs and `go()` hash behavior:

- `panorama`: main graph first with sovereignty-led semantic band ordering, four lenses, full-card original-scale SVG with internally scrolling overflow, bounded two-line 12px node labels, collapsible provenance below, SVG download, compact source-state summary, three-error preview, and collapsed searchable/paged source diagnostics.
- `trace`: bounded/cycle-safe tree, exact filters, immediate result clicks, upstream/downstream details, missing/unbound partitions, and a separately labeled document heading tree.
- `metrics`: top-aligned six-axis honest radar, companion scorecards with compact reason summaries and complete collapsible machine reasons, contained evidence obligations/table, diagnostic separation, and evidence obligations instead of time estimates.
- `loops`: source-section-stable selector, duplicate declared-ID visibility, sensor/controller/actuator/feedback/delay/brake fields, supplied-edge-only rendering, proof state, legal read-only routing, and a collapsible three-conflict source-clause inspector with resolved document provenance.
- `learning`: product-facing tabs “问题 / 复盘 / 知识与记忆 / 报告与改进”, metadata-only search, shared 25-record pagination, explicit-vs-filename relation labels, dynamically registered Memory OS types and intent routes, actual-versus-declared inventory comparison, directory-vs-projection warning, current and archived report selection/download, and review-package export.

Navigation is now grouped as Strategy, Execution, Architecture + Loops, Evidence, and Knowledge + Evolution. At mobile width it becomes a horizontally scrollable grouped rail rather than sixteen flat controls.

## Evidence boundaries implemented

- Radar admission is an exact allowlist, not substring matching. `UNPROVEN` / `NOT_PROVEN`, stale verdicts, diagnostics, missing observed timestamps, nonnumeric current values, and invalid/missing normalized scores are excluded.
- When a dimension has several substantive non-diagnostic metrics, every required metric must qualify. The radar shows the weakest proven score and names the blocking obligations; it never averages them.
- Projection `axis:*` rows are treated as explicit unknown sentinels when no substantive dimension metrics exist, rather than permanently vetoing later substantive observations.
- Unknown axes remain dashed, marked `?`, and unclosed. No composite progress polygon, done/total vision percentage, or aggregate completion score is rendered.
- Object-valued metric/report source refs render path, SHA, and observation time rather than `[object Object]`.
- Every source-summary surface displays `hash_scope`, `sha256_scope`, or `digest_basis`. `prefix:N` and `prefix_only` are explicitly labeled “仅前缀 / 非全文件摘要”; missing scope is never presented as a full-file digest.
- Macro and loop relationships are labeled advisory/design-only. The UI contains no dispatch or authoritative mutation controls.
- All source-derived strings pass through escaping or `textContent`; detail panels use DOM text nodes and definition-list text content.
- Text search uses `input` only; select controls use `change` only. No blur-time redraw listener exists.

## Test-first evidence

RED was observed before `strategy_ui.js` existed. The initial test failed with `strategy_ui.js must exist before UI tests can run`.

Command:

```text
node --check /Users/xiamingxing/.local/share/zhixing-dashboard/strategy_ui.js && node /Users/xiamingxing/.local/share/zhixing-dashboard/test_strategy_ui.cjs
```

Result: exit 0, 23 browser contract checks passed.

The checks cover:

1. 11 existing + 5 strategic panels and five semantic navigation groups.
2. XSS fixture remains inert and visible as text.
3. Failed source state plus prior observation disclosure.
4. Unknown radar axes are dashed/question-marked and not zero-filled or closed.
5. Exact rejection of unproven/stale/diagnostic/partial dimensions; weakest-point logic; object source refs.
6. Cyclic trace traversal is bounded.
7. Search `fill()` followed by an immediate real click opens the intended result, with no tab/sleep workaround.
8. Missing and unbound trace partitions remain visible.
9. Document approval/authority stays separate from unknown requirement mapping.
10. Duplicate `R4` declarations retain source-section keys and only supplied known edge signs render.
11. Explicit and filename-inferred learning relations remain distinct; the registered `working / episodic / semantic / procedural / institutional / governance_ref` taxonomy, intent routes, 42/40 skill and 25/24 workflow comparisons, and directory/projection boundary are visible without claiming private-memory counts.
12. Reports are selectable; candidates stay `review_candidate` with `formal_bet_id: null` and no mutation controls.
13. Macro nodes expose provenance and download valid SVG.
14. The actual `strategy_model.json` 23-node macro plus 20-node execution detail contract renders in design-only mode.
15. All strategic panels stay within the 390px document width; SVGs/tables scroll internally; missing `D.strategic` produces an honest fact-free skeleton.
16. A 700-source fixture keeps the macro map before diagnostics, reports exact 650 observed / 25 error / 25 partial counts, shows only three errors initially, keeps full diagnostics collapsed with 25 rows per page, and finds the final source index directly by search.
17. Current previews and archived daily/weekly samples share one selector with explicit scope labels; duplicate ID+period entries are deduplicated with current precedence, period collisions remain addressable, and an archived Markdown download contains only the selected historical report.
18. A 390-retro fixture renders only 25 cards, exposes exact visible range / filtered total / source total, reaches records 376–390 through the last-page control, finds record 389 and immediately applies its relation filter without delay, and keeps long facts wrapped or internally scrollable at 390px.
19. The actual model’s three conflicts expose all six original clauses with statement, section, line, resolved full source path, digest and document link; hostile clause text is inert and the UI keeps conflicts DRIFT / UNPROVABLE without authoritative actions.
20. Macro bands follow the vision-first semantic hierarchy: sovereignty, meta system, core systems, cross-cutting planes, end-to-end loops, institutional continuity and control levels.
21. Missing `strategy.knowledge.memory_types` renders taxonomy `UNKNOWN` and zero memory lanes; no fallback taxonomy is invented.
22. At 1440px the macro viewport occupies at least 90% of its card, the SVG never shrinks below its viewBox/original scale, labels remain at least 12px and within their 140px nodes, rightmost nodes are reachable by internal scrolling, provenance is collapsed below, SVG download remains available, and 390px still has no document-level overflow.
23. Long unbroken machine reasons remain inside scorecards and evidence obligations, all six full-reason disclosures are closed by default while retaining the complete text, and the radar aligns to the top of its grid rather than vertically centering below the fold.

Final hashes at report time:

- `strategy_ui.js`: `083eff5c7e0b48b12213883996f373a577c6885d10926a777b2c6bdd1f28f2cb`
- `test_strategy_ui.cjs`: `a485a6070bcb9f974bab46ca49bbd9257427eae3bc00ed26e602d6c2dcced040`

## Design rationale

The extension follows the existing cold steel-blue, Songti/PingFang/monospace system. Its single signature element is the lens-driven strategic instrument map. Other surfaces stay restrained and evidence-dense so the map remains memorable without turning the dashboard into a generic card gallery. Structural labels encode real groupings, proof classes, or authority boundaries rather than decorative numbering.

## Remaining integration concerns

- `current.json` did not yet contain populated `D.strategic` during the isolated S2 run. Tests therefore use a hostile/cyclic/missing-data fixture plus the real `strategy_model.json`; parent integration must validate the same-generation live payload.
- Parent owns final assembled-page Chrome QA. It should confirm injection order after `ui_extensions.js`, all 16 hash routes, actual data counts, SVG downloads, 390px containment, keyboard activation, and zero console/page errors.
- Most current loop models intentionally have no supplied signed edges and `UNPROVABLE` maturity; the UI will show empty known-edge evidence rather than manufacture a loop diagram.
- Native Orca, Multica, Ruflo, and other raw tool logs remain explicitly unconnected. No UI claim upgrades that state.
- Report rendering accepts a report object, array, or phase-keyed object and formats structured change records. Parent should still check the final daily/weekly/phase payload after report publication.

Only these owned files were created or changed: `strategy_ui.js`, `test_strategy_ui.cjs`, and this report.
