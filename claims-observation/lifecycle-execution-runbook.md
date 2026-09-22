# Claims Authority Lifecycle Execution Runbook

## Status

`V2_RECONCILIATION_CANDIDATE — NOT_AUTHORIZED_TO_RUN`

This runbook binds the lifecycle authorization draft to a fail-closed execution
sequence.  It must not be run until the human approval block is complete.

## Bound inputs

- Authorization draft: `lifecycle-authorization-request-draft.json`
- Draft SHA-256: `07d655deb0f90e8a888f8a65b634a280aa28cfec48335cbfca9f12d6e36f7682`
- Review packet: `lifecycle-authorization-review.md`
- Review SHA-256: `331c8b46339f98766eed7017d6343a3d9594621f94a1e08654577e5ab5a46701`
- Authority: `omo-claims-authority-r0`
- Authority epoch: `1`
- Descriptor: `sha256:e2be953eb9d04d421f184c60c7d1c4196d6698a874bcf0827795a8b4e8d357cd`
- Activation receipt: `sha256:96654eb9e03591b2b5da2cb89119997c9ec2c193755ae7c277b3a0ce7be1e5d3`

## Human approval block

All fields are required before stage 1.

```yaml
schema: claims-authority-lifecycle-human-approval/v1
draft_sha256: 07d655deb0f90e8a888f8a65b634a280aa28cfec48335cbfca9f12d6e36f7682
principal_decision_id: REQUIRED
decision_timestamp_utc: REQUIRED
decision_expires_at_utc: REQUIRED
authorized_external_effect_limit: one_per_operation
human_verbatim_quote: REQUIRED
legacy_publication_path: docs/reports/2026-09-20-claims-authority-lifecycle-regression-runbook.md
legacy_publication_content_sha256: 83348338d4905d440c74ef10da6f8b6ce95f31c3ce26f2808f9743b8ed0ff127
legacy_publication_patch_sha256: b5f731ff86791edd3be75ceff855c26ca69ed9435fbd7bcb66127e12550b9614
work_packet_digest: sha256:8e12e6636ac5e8b373872f281c4851c99dc67bd39cc3630d2b5cfaf2cb58cf57
```

## Global preflight

1. Fetch and double-read `origin/main`; record the exact base SHA.
2. Confirm the approved draft SHA-256 has not changed.
3. Confirm no conflicting writer, active run, live lock, or stale lock exists.
4. Confirm the observer summary is not invalid.
5. Confirm the authority store integrity is `ok`.
6. Confirm current receipts are known before execution and record their digests.
7. Create one repo-external evidence directory with `umask 077`.
8. Generate fresh UUID request IDs and canonical request digests for every
   broker operation; never reuse request IDs across operations.
9. Invoke the broker only through its canonical interface.  Direct SQLite
   `INSERT`, `UPDATE`, or `DELETE` is forbidden.

## Operation A — managed-clone shadow observation

1. Create one managed full clone from the recorded base SHA.
2. Verify provenance, readiness, frozen base, HEAD, identity, manifest, claims,
   and affected-graph receipt.
3. Run the existing v1 fixed-root check and the v2 `observe-claim` comparison.
4. Assert v1 deny and v2 `would_allow` classify only as
   `expected_managed_clone_difference`.
5. Assert zero push, zero PR, zero merge, and zero branch deletion.
6. Store the request digest, receipt digest, classification, and clone hashes in
   the repo-external evidence directory.

Fail the packet if the comparison is unexplained or v2 allows an invalid clone.

## Operation B — legacy publication regression

1. From then-latest `origin/main`, prepare exactly one repository-only change.
   The preferred path is one new lifecycle execution report under `docs/reports/`.
2. Bind the exact changed path, patch digest, run id, accepted Spec/WorkPacket
   references, clone identity, frozen base, HEAD, and affected-graph digest.
3. Run focused tests and the default workflow verification.
4. Issue one production legacy fence.
5. Enter publishing through the broker.
6. Execute exactly one normal, non-force branch push.  Never use `--no-verify`.
7. Double-read the remote after the push and record both observations.
8. Open exactly one PR.
9. If required contexts pass, squash merge once.  If any check fails, stop;
   do not retry or force update.
10. Settle the fence with the observed remote OID and effect-process identity.
11. Assert the fence is settled and there is no unresolved publication.

Any unknown outcome, remote OID drift, or rejected push stops the packet.  There
is no automatic retry.

## Operation C — expiry / replay non-publication

1. Use a separate non-publication workflow run id.
2. Observe the claim and issue one real production legacy fence.
3. Record the expected remote OID.
4. Let the fence expire according to broker policy.
5. Replay the same fence request.
6. Assert replay is rejected.
7. Double-read the remote and assert the OID is unchanged.
8. Assert no replacement fence was minted and no publication occurred.

## Final audit

1. Recompute all request and receipt digests.
2. Verify zero unresolved claim mutation batches and zero unresolved legacy
   fences.
3. Map each lifecycle receipt to the three required WP1 lifecycle classes.
4. Rerun the graduation checker.  It may still fail on sample count or span if
   the 24-hour window has not completed; lifecycle evidence must no longer be a
   finding.
5. Obtain independent read-only review of all receipt digests and effects.
6. Do not promote v2 above shadow or enable instruction capability; those require
   separate authorization.

## Hard stop conditions

- unknown remote result;
- remote OID drift;
- descriptor or epoch mismatch;
- unexplained v1/v2 difference;
- v2 false allow;
- scope drift;
- failed required context;
- conflicting writer or lock;
- missing, mutated, or mismatched approval binding.
