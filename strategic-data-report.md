# S1 Strategic data implementation report

Observed: 2026-09-08 Asia/Shanghai  
Scope: local Zhixing dashboard read-only strategic sources and pure projection only  
Authority: presentation, traceability, diagnostic measurement, and review-candidate generation; no execution or SSOT mutation

## Outcome

Implemented the frozen S1 interfaces:

- `collect_strategy_sources()` performs bounded, allowlisted local reads and returns `zhixing-strategy-sources/v1`.
- `build_strategy(snapshot, supplemental)` performs no I/O and returns `zhixing-strategic-observatory/v1`.
- Remote portfolio declarations remain bound to the parent-provided fixed-SHA snapshot. The collector does not read the local BET ledger as a replacement.
- Local run, WorkPacket, retro, issue, document, registry, and model observations carry their own file hashes and local Workspace HEAD provenance separately from the remote portfolio SHA.
- Missing references, duplicate identities, dependency cycles, source errors, model contradictions, issue status conflicts, and observed-vs-declared inventory drift remain explicit gaps. Deterministic proposals are review candidates only and never receive a formal BET ID.
- Numeric unknowns remain `null`. Non-finite values are rejected. A declared KR `proven` or `measured` status does not create a numeric observation.

## Files

- `strategy_sources.py`: bounded read-only collector and privacy allowlists.
- `strategy_projection.py`: pure trace, metric, provenance, model-drift, and proposal projection.
- `test_strategy_sources.py`: collector boundary, parser, budget, provenance, privacy, and inference tests.
- `test_strategy_projection.py`: graph, metric, stale-source, digest, privacy, drift, and proposal tests.
- `strategic-data-report.md`: this report.

No changes were made to `refresh.py`, UI/template files, model JSON, Workspace source/state, Documents registry, or running services. No Git write, production refresh, or server start was performed.

## Source contract and bounds

Global collector limits are 1,000 eligible files, 256 KiB per text file, and 16 MiB total. Scoped caps are 250 run files, 500 retro files, 500 registered documents, and 500 headings per eligible text document. These caps cover the complete current inventories. Files beyond a future cap become explicit truncation, not an empty result.

The collector exposes file-level `status`, `sha256`, byte size, and parse/read reason. Directory inventories have a relative-path inventory digest and discovered count. Unread samples are reported through discovered/read/truncated counts rather than silently treated as empty.

Allowlisted fields:

- Runs: identity, workflow, BET, actor, status/timestamps, packet identity, spec identity/digest, WorkPacket hash, acceptance counts, and reference-shaped evidence only. Prompt, context, commands, and free-form evidence prose are excluded.
- Retros: at most the first 8 KiB for frontmatter/title. Explicit BET fields remain `explicit_field`; only an exact BET filename stem may produce `filename_inferred`.
- Debt/gaps: identity, title, severity, lifecycle/status, owner, BET reference, and evidence references. Optional invalid registries are observable errors, not zero-item success.
- Memory OS: memory types and intent routing adapter names only. Environment defaults and private memory are excluded.
- Knowledge index: each current skill contributes frontmatter-only metadata with an exact prefix-hash scope; each workflow contributes only declaration metadata, roles, phase IDs, and review fields. Commands, prompts, environments, and bodies never enter records.
- Documents: registry metadata, relations, content hash, and bounded heading index only. External registry paths are limited to four exact macro-document filenames in the containing Documents root.
- Strategy model: only the frozen presentation fields. Every declared source-document digest is checked against the observed document hash.

Current live bounded read:

- 753 bounded source reads and 3,395,313 bytes read.
- 200 of 200 discovered runs represented; none truncated.
- 390 of 390 discovered retros represented; none truncated.
- 78 issue records: 24 debt items, 27 gap items, and 27 known-debt entries.
- 37 of 37 registry documents represented; all 746 discovered headings from eligible text documents are indexed. Generated HTML is registry-metadata-only and its body is never embedded.
- One actual parse error: `.omo/debt/gap-registry.yaml` is invalid YAML. It is emitted as a source error and review candidate.
- Observed inventory: 42 skills versus catalog declaration 40; 25 workflows versus catalog declaration 24. Both are labeled `DRIFT`, not health failure.
- `records.knowledge` contains 81 source-backed records: 42 skills, 25 workflows, six memory types, and eight intent routes. All 42 skill sources use an exact frontmatter-prefix hash scope and retain local Workspace HEAD provenance.

The collector state is `PARTIAL` only because of the invalid optional registry. There is no current inventory truncation. The usable current observations remain present; partial state is not converted into zero or false business failure.

## Projection contract

`build_strategy` returns:

```text
schema, observed_at, state, source_states, documents, model,
trace {nodes, edges, gaps, root_ids, counts, cycles, scope},
metrics, records {issues, retros, runs, knowledge}, proposals,
reports {}, phase_plans, knowledge, provenance, epistemic_notice,
projection_bytes
```

Trace nodes cover remote Vision, Objective, KR, Campaign, Milestone, BET, accepted Spec and completion receipt references; local WorkPacket, Run, Retro, and Issue metadata; selected documents and headings; and roadmap phase plans. All node IDs are namespaced and globally unique. Duplicate raw IDs are preserved with a suffixed view ID and a duplicate gap. Edges use only `explicit_field`, `explicit_receipt`, `filename_inferred`, or `advisory_plan` bases. Missing targets mean unavailable in the bounded projection, not globally nonexistent.

The complete current projection is 5,002,349 encoded compact-JSON bytes. It deliberately exceeds the approximate 1.5 MiB preference rather than silently dropping current records, knowledge metadata, or distinct Spec versions; integration must apply transport/current-snapshot budgeting without changing semantic counts. It contains 3,007 nodes, 3,358 edges, 24 gaps, 81 knowledge nodes, 255 distinct composite Spec nodes, and 22 deterministic review candidates. The model source hashes are `CURRENT`.

## Metrics and epistemic boundaries

Every metric has category, one of the six result dimensions, nullable current/baseline/target values, numerator/denominator, operator/unit, verdict, evidence class, source references, observed time, missing reason, exclusions, and nullable 0–1 normalization.

Two separate diagnostics avoid semantic conflation:

- `diagnostic:portfolio_structural_coverage`: denominator is remote nonterminal BET IDs; numerator requires all three `portfolio_binding` fields to be present and resolve within the same remote snapshot.
- `diagnostic:full_chain_coverage`: adds a complete accepted specification with an exact 64-hex digest, three completion-evidence axes with exact 64-hex receipt hashes, positive done-when and verify counts, a resolved parent when declared, and a retro reference when required. Duplicate BET IDs are excluded as ambiguous and cannot increase a unique-ID denominator.

Both remain diagnostic and are excluded from vision progress. If the retained remote portfolio source is stale/unavailable, trace declarations remain visible but current and normalization values become `null` with verdict `STALE`.

Current live observations:

- Portfolio structural coverage: 0/36 (0.0), validated from the fixed remote snapshot.
- Full-chain readiness: 0/36 (0.0), diagnostic only.
- Weekly value: two records in one ISO week, both `unmeasured` with `event-ledger-missing`; current, numerator, denominator, and normalization remain `null`. This is one observed week, not two weeks. The canonical count target is resolved from the current remote `KR-VALUE-WEEKLY-ADOPTION` declaration (currently 3 accepted suggestions/week), never hard-coded. The whitepaper maturity count target 5/week and advisory rate target 0.4 remain separate metrics with document/line references. All actuals remain `UNPROVABLE` until an adapter validates OutcomeObservation-to-HumanVerdict bindings, even if a source row declares `measured`.
- Journey baseline: `UNMEASURED`; event-ledger absence remains the missing reason.
- Declared KR statuses remain declarations. A measured-null baseline is unknown; an unmeasured zero is unknown.

No composite vision completion percentage, arbitrary weighted score, or source-unknown-to-pass conversion exists.

## TDD evidence

RED was observed before production implementation:

1. Both focused test modules failed import because `strategy_sources` and `strategy_projection` did not exist.
2. The binding/full-chain separation tests then failed with two assertions and one missing metric.
3. The non-finite/short-digest test failed because a short digest was incorrectly accepted.
4. The feedback-loop tests failed for missing source/model/issue/inventory gap routing and bounded-reference wording.
5. The knowledge-index tests failed because `records.knowledge` was empty and the actual 42/25/6/8 registries had no record projection.

GREEN verification:

```text
python3 -m unittest -v test_strategy_sources.py test_strategy_projection.py
Ran 32 tests in 1.677s
OK

python3 -m py_compile strategy_sources.py strategy_projection.py \
  test_strategy_sources.py test_strategy_projection.py
exit 0
```

The live read/projection smoke check also completed with strict `json.dumps(..., allow_nan=False)`, proving that the current output contains no NaN or infinity values.

## Independent-review corrections

- Spec view identity is a SHA-256 key over the complete `(spec_ref, content_digest, spec_version)` tuple. The display facts retain all raw tuple fields. Two versions of one path remain distinct, and a packet with an unknown digest/version binds only to a separate `unproven_reference` node.
- Duplicate raw IDs remain separate nodes but are not silently resolved as authoritative. References to a duplicated ID become `ambiguous_reference` gaps, and duplicate BETs are excluded from coverage numerators.
- The actual model contract now preserves `macro.detail_example` (20 current detail nodes and 21 relations), macro-node `detail_nodes`, and all three current contradictions with their two source receipts, statements, severity, next action, and candidate key.
- Projection propagation no longer truncates a collected list at 200 items. Current heading fidelity is 746 collector headings to 746 trace heading nodes; a 213-heading regression fixture also remains 213 end-to-end.
- Model `CURRENT` requires an actually observed content hash with `content_hash_and_heading_index` scope. A matching registry-declared digest with unavailable source bytes is `UNPROVABLE`, not current.
- Stale portfolio snapshots keep declarations navigable but suppress KR current, baseline, target, and normalization numerics. Prior declared values remain facts only.

Compact source-to-projection fixture proof:

```text
test_model_detail_example_and_contradiction_receipts_survive_end_to_end ... ok
test_spec_identity_includes_digest_and_version_and_unknown_packet_is_separate ... ok
test_all_213_document_sections_survive_projection ... ok
Ran 3 tests in 0.018s — OK
```

Full local dashboard regression:

```text
python3 -m unittest discover -v -p 'test_*.py'
Ran 106 tests in 6.307s
OK
```

## Remaining boundaries

- Current eligible inventories are complete within the declared limits. If a future inventory exceeds a cap, omitted entries are `unobserved`, not missing globally, and truncation counts remain explicit.
- `reports` remains an empty parent-owned slot in this S1 implementation. Report persistence and refresh integration belong to later work and the existing refresh lock.
- Model `CURRENT` means source hashes match, not that the model or its design relations are formally accepted.
- Review candidates do not authorize edits, dispatch, Spec acceptance, Memory writes, rule changes, or Ledger updates.
