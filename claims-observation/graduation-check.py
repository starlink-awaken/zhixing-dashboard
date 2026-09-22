#!/usr/bin/env python3
"""Claims Authority R0 shadow observation graduation verifier (read-only).

Checks per authorization binding:
  - >= 1440 samples spanning >= 86400s
  - max sample gap <= 120s
  - descriptor digest constant
  - sequence monotonic non-decreasing, no regressions
  - no sample errors; activation_state shadow-active throughout
  - live authority status cross-check (epoch/descriptor/last receipt)
Outputs verdict JSON; never mutates authority state.
"""
import json, sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
WS = Path("/Users/xiamingxing/Workspace")
sys.path.insert(0, str(WS / "projects/omo/src"))
from omo.workflow.claims_authority import authority_status  # noqa: E402

EXPECTED_DESCRIPTOR = "sha256:e2be953eb9d04d421f184c60c7d1c4196d6698a874bcf0827795a8b4e8d357cd"
MIN_SAMPLES, MIN_SPAN_S, MAX_GAP_S = 1440, 86400, 120

summary = json.loads((HERE / "summary.json").read_text())
summary_started = str(summary.get("started_at_utc"))

def parse(ts):
    return datetime.fromisoformat(ts.replace("Z", "+00:00"))


raw_lines = [json.loads(l) for l in (HERE / "samples.jsonl").read_text().splitlines() if l.strip()]

# The append-only samples file intentionally preserves prior invalid attempts.
# Grade only the run identified by summary.started_at_utc; never splice windows.
run_started = parse(summary_started)
def _in_current_run(record):
    try:
        return parse(record["sampled_at_utc"]) >= run_started
    except (KeyError, TypeError, ValueError):
        return False
lines = [record for record in raw_lines if _in_current_run(record)]
ok_samples = [s for s in lines if "status" in s]
errors = [s for s in lines if "error" in s]
findings = []
if len(lines) < MIN_SAMPLES:
    findings.append(f"sample_count={len(lines)}<{MIN_SAMPLES}")
if errors:
    findings.append(f"error_samples={len(errors)}")
if ok_samples:
    span = (parse(ok_samples[-1]["sampled_at_utc"]) - parse(ok_samples[0]["sampled_at_utc"])).total_seconds()
    if span < MIN_SPAN_S:
        findings.append(f"span={span:.0f}s<{MIN_SPAN_S}s")
    descs = {s["status"].get("descriptor_digest") for s in ok_samples}
    if descs != {EXPECTED_DESCRIPTOR}:
        findings.append(f"descriptor_variants={descs}")
    seqs = [s["status"].get("sequence") or 0 for s in ok_samples]
    if any(b < a for a, b in zip(seqs, seqs[1:])):
        findings.append("sequence_regression")
    states = {s["status"].get("activation_state") for s in ok_samples}
    if states != {"shadow-active"}:
        findings.append(f"activation_states={states}")
    gaps = [(parse(b["sampled_at_utc"]) - parse(a["sampled_at_utc"])).total_seconds()
            for a, b in zip(ok_samples, ok_samples[1:])]
    max_gap = max(gaps) if gaps else 0
    if max_gap > MAX_GAP_S:
        findings.append(f"max_gap={max_gap:.0f}s>{MAX_GAP_S}s")
else:
    max_gap = 0
    findings.append("no_ok_samples")

live = authority_status()
if live.get("descriptor_digest") != EXPECTED_DESCRIPTOR:
    findings.append("live_descriptor_mismatch")
if live.get("activation_state") != "shadow-active":
    findings.append(f"live_state={live.get('activation_state')}")
if ok_samples and live.get("sequence") != seqs[-1]:
    findings.append(f"live_sequence={live.get('sequence')}!=last_sampled={seqs[-1]}")

# The original WP1 contract requires lifecycle evidence, not only observer
# samples.  Keep an activation-only window from being misreported as WP1
# graduation when the authority store has no lifecycle receipts.
lifecycle_path = HERE / "authority-lifecycle-gap-audit.json"
try:
    lifecycle = json.loads(lifecycle_path.read_text())
    if lifecycle.get("decision") != "STORE_AUDIT_PASS" or not lifecycle.get("integrity_ok"):
        findings.append("authority_lifecycle_evidence_incomplete")
    else:
        coverage = lifecycle.get("lifecycle_coverage") or {}
        missing = sorted(k for k, passed in coverage.items() if not passed)
        if missing:
            findings.append("authority_lifecycle_missing=" + ",".join(missing))
except Exception as exc:
    findings.append(f"authority_lifecycle_audit_unavailable={type(exc).__name__}")

verdict = "GRADUATION_PASS" if not findings else "GRADUATION_FAIL"
result = {
    "schema": "claims-observation-graduation/v1",
    "verdict": verdict,
    "sample_count": len(lines),
    "ok_samples": len(ok_samples),
    "error_samples": len(errors),
    "max_gap_seconds": round(max_gap, 1),
    "findings": findings,
    "checked_at_utc": datetime.now(timezone.utc).isoformat(),
    "lifecycle_audit": lifecycle if 'lifecycle' in locals() else None,
    "live_status": {k: live.get(k) for k in ("activation_state", "authority_epoch", "descriptor_digest", "sequence", "fresh")},
}
(HERE / "graduation-result.json").write_text(json.dumps(result, ensure_ascii=False, indent=1))
print(json.dumps(result, ensure_ascii=False, indent=1))
sys.exit(0 if not findings else 1)
