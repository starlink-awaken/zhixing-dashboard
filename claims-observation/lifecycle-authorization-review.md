# Claims Authority Lifecycle Authorization Review

## Decision requested

Approve or reject the lifecycle authorization draft.  Approval must quote the
draft SHA-256 and the exact approval text below.  Do not approve by general
statements such as “continue” or “full authorization”; this packet requests a
real authority-store mutation and, for operation 2 only, one bounded Git
publication.

## Immutable draft binding

- Draft: `lifecycle-authorization-request-draft.json`
- SHA-256: `07d655deb0f90e8a888f8a65b634a280aa28cfec48335cbfca9f12d6e36f7682`
- Status: `DRAFT_PENDING_HUMAN_APPROVAL`
- Authority: `omo-claims-authority-r0`
- Authority epoch: `1`
- Activation state: `shadow-active`
- Activation receipt: `sha256:96654eb9e03591b2b5da2cb89119997c9ec2c193755ae7c277b3a0ce7be1e5d3`
- Descriptor: `sha256:e2be953eb9d04d421f184c60c7d1c4196d6698a874bcf0827795a8b4e8d357cd`
- Execution runbook: `lifecycle-execution-runbook.md`
- Runbook SHA-256: `f188b76631007a566d20972d73ca76f02b02726cbc3ef7bccd426ecdb1b2e0ca`

## Why this is needed

The authority store currently contains only one receipt,
`activate-shadow`.  It has no `observe-claim`, legacy fence publication,
claim mutation lifecycle, or expiry/replay receipt.  Therefore the 24-hour
observer proves only that shadow activation remained stable; it cannot prove
WP1 lifecycle graduation.

## Operations and hard effect limits

1. **Managed-clone shadow observation**
   - One managed full clone.
   - One `observe-claim` receipt.
   - No push, PR, merge, or branch deletion.

2. **Legacy publication regression**
   - One repository-only tracked change from then-latest `origin/main`.
   - Bound candidate path:
     `docs/reports/2026-09-20-claims-authority-lifecycle-regression-runbook.md`.
   - Bound content SHA-256:
     `83348338d4905d440c74ef10da6f8b6ce95f31c3ce26f2808f9743b8ed0ff127`.
   - Bound patch SHA-256:
     `b5f731ff86791edd3be75ceff855c26ca69ed9435fbd7bcb66127e12550b9614`.
   - WorkPacket digest:
     `sha256:8e12e6636ac5e8b373872f281c4851c99dc67bd39cc3630d2b5cfaf2cb58cf57`.
   - One fence, one publishing transition, one non-force branch push, one PR,
     and one squash merge only after required contexts pass.
   - Double-read remote before and after settlement.
   - No force push, retry after unknown, gitlink change, or completion/value
     evidence change.

3. **Expiry / replay non-publication**
   - One real production fence allowed to expire.
   - One replay attempt that must be rejected.
   - No push, PR, merge, or replacement fence.

## Required approval quote

```text
批准 Claims Authority lifecycle authorization draft SHA-256 07d655deb0f90e8a888f8a65b634a280aa28cfec48335cbfca9f12d6e36f7682，仅授权草案中的三个 operation，每个外部效果最多一次；legacy publication 仅限 candidate report 路径 docs/reports/2026-09-20-claims-authority-lifecycle-regression-runbook.md、content SHA-256 83348338d4905d440c74ef10da6f8b6ce95f31c3ce26f2808f9743b8ed0ff127、patch SHA-256 b5f731ff86791edd3be75ceff855c26ca69ed9435fbd7bcb66127e12550b9614；WorkPacket digest 必须重算匹配 sha256:8e12e6636ac5e8b373872f281c4851c99dc67bd39cc3630d2b5cfaf2cb58cf57；执行前必须绑定 latest origin/main、run id、clone identity、remote ref、expected remote oid 和 effect process identity；禁止 force、--no-verify、unknown 后自动重试、修改 historical receipts 或启用 instruction capability；任一 stop condition 触发即停止。
```

The approver must also supply:

- `principal_decision_id`
- `decision_timestamp_utc`
- `decision_expires_at_utc`

## Stop conditions

Any of the following stops the whole packet immediately:

- unknown remote result;
- remote OID drift;
- descriptor or epoch mismatch;
- unexplained v1/v2 difference;
- v2 false allow;
- scope drift;
- failed required context;
- active conflicting writer or lock.

## Current observer snapshot

- Samples: 386 / 1440
- Errors: 0
- Maximum gap: 60.203s
- State: `shadow-active`
- Verdict: `NOT_READY`; lifecycle evidence is incomplete.
