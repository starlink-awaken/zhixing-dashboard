# Strategic presentation model report

Status: **advisory presentation model only**. It is not an execution SSOT, accepted requirements registry, Portfolio writer, dispatcher, or runtime-health statement. No production refresh was performed.

## Contents

- `strategy_model.json` contains 23 macro nodes: Principal, S1–S8, Meta, five cross-cutting planes, two end-to-end loops, the seven-stage institutional-continuity chain, and C-L0–C-L4.
- A drill-down example connects Vision, Objective, Required KR, Campaign, Milestone, BET, accepted Specification, WorkPacket, Role, Queue, Agent Cell, Claim, WorkflowRun, Receipt, OutcomeObservation, HumanVerdict, Issue/Incident, Retro, Memory Candidate, and Amendment Proposal. These are presentation nodes, not newly registered canonical objects.
- Fifteen declared loop contracts are represented: L1–L6, R-G1–R-G3, B-C1–B-C5, and B6. Every loop remains `UNPROVABLE`; no runtime activation or measured causality is claimed.
- Physical `P-L*`, control `C-L*`, MOF `M*`, and loop `L*/R*/B*` namespaces are explicitly separated. OMO/Workflow Mesh remains the only execution spine; the model adds no second dispatcher.

## Source digest lock

| Key | Source | SHA-256 |
|---|---|---|
| W | `2026-09-07-织星主权智能操作系统白皮书-v2.md` | `5557cdbe1bcfa4c564e823bb5f4e9e1c53ad5f531632a0a01d4d1eeccee2d9c8` |
| B | `2026-09-07-织星主权智能操作系统全景架构蓝图-v2.md` | `03a75e2dd95682795c446187c103247ac93fae53e321f5af7e2c6c2b8d38e9e9` |
| A | `Agent运行操作系统与全景驾驶舱总设计-v1.md` | `a3f769de8fdf893c9a5a603bd047ce601d2af9f321096aedc910b1f2c0e3ee61` |
| R | `复盘防腐与进化机制.md` | `96dec97aad280f62ab946a9c93dd10b22bc68b04d42f3a54ef02b3b94665f2aa` |
| V | `Vision到BET闭环机器合同-v1.yaml` | `df1c706b2faa7b09b05b81c80ec06e476281209cb2e1fbc86d401f84356c66c7` |

W and B use canonical IDs `ZX-DOC-WHITEPAPER-V2-001` and `ZX-DOC-BLUEPRINT-V2-001` from the document library `.library/registry.yaml`, which is authoritative for document identity. A, R, and V retain their declared canonical IDs.

## Preserved conflicts

1. W §14.19 line 1389 names the institutional-forgetting bad loop `R4`, while W §14.21 line 1414 also names the institutional-continuity reinforcing loop `R4`.
2. A §6.2 line 278 describes a BET as a 1–4 week investment, while V line 59 defines a leaf-BET appetite of 0.5–5 days.
3. W lines 583–584 places HumanVerdict before Outcome in its simplified loop, while B lines 416–419 defines the precise object order as OutcomeObservation followed by HumanVerdict/Human Adjudication.

The chart uses the blueprint's more precise observation-then-judgment order and discloses the conflict. None of these source documents was repaired, and no approved successor was inferred.

## Measurement and cadence boundaries

Metric definitions come from W §18. All runtime values remain external and unknown to this model. Advisory design targets for 100% mapping/coverage and zero orphans/critical contradictions/unknown effects/duplicate effects come from A §13; they are not current measurements.

R §9 declares weekly, per-Phase, monthly, quarterly, and yearly responsibilities. It does not declare a daily cadence. The JSON therefore includes `daily` only as an interface-supported cadence marked `declared_in_R_section_9: false`, with no invented owner or output.

## Validation result

Local read-only validation passed: JSON parsed; all five source SHA-256 values matched; all IDs were globally unique; all macro edges, detail relations, and loop links resolved; and the macro contained exactly 23 nodes. The model contains 15 loop contracts, 3 disclosed contradictions, 7 metric definitions, 9 advisory targets, and 6 report-cadence entries.

Dynamic values, live source health, formal acceptance, operational proof, and value proof remain outside this model and must be supplied and adjudicated by their own authority layers.
