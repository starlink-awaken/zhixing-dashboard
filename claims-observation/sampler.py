#!/usr/bin/env python3
"""Claims Authority R0 shadow observation sampler (read-only).

24h / 1440 samples / max gap 120s. Single writer, repo-external evidence.
Any descriptor change, sequence regression, or >120s gap marks the window
invalid (full restart required by policy — recorded honestly, never papered over).
"""
import json, subprocess, sys, time
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
SAMPLES = HERE / "samples.jsonl"
SUMMARY = HERE / "summary.json"
WS = Path("/Users/xiamingxing/Workspace")
sys.path.insert(0, str(WS / "projects/omo/src"))
from omo.workflow.claims_authority import authority_status  # noqa: E402

TOTAL, INTERVAL, MAXGAP = 1440, 60, 120

def now(): return datetime.now(timezone.utc)

def write_summary(state):
    SUMMARY.write_text(json.dumps(state, ensure_ascii=False, indent=1))

# KeepAlive completion guard: when the full valid window has been written, a
# launchd restart must enter an idle supervisor loop instead of resetting the
# immutable evidence.  The currently running process is never restarted by this
# guard; it applies only to a future process launched after normal completion.
if SUMMARY.exists():
    try:
        completed = json.loads(SUMMARY.read_text())
        if (
            completed.get("invalid") is False
            and completed.get("window_valid") is True
            and int(completed.get("samples") or 0) >= TOTAL
        ):
            result = HERE / "graduation-result.json"
            checker = HERE / "graduation-check.py"
            if not result.exists() and checker.exists():
                sys.exit(subprocess.run([sys.executable, str(checker)]).returncode)
            while True:
                time.sleep(3600)
    except (OSError, ValueError, TypeError):
        # Fall through to the normal protocol; malformed prior state is made
        # visible by a fresh run rather than silently treated as graduation.
        pass

state = {
    "started_at_utc": now().isoformat(), "samples": 0, "invalid": False,
    "invalid_reason": None, "max_gap_seconds": 0.0, "last_seq": 0,
    "descriptor_digest": "sha256:e2be953eb9d04d421f184c60c7d1c4196d6698a874bcf0827795a8b4e8d357cd",
    "expected_last_receipt": "sha256:96654eb9e03591b2b5da2cb89119997c9ec2c193755ae7c277b3a0ce7be1e5d3",
    "activation_state": "shadow-active", "errors": 0, "window_valid": None,
}
write_summary(state)
prev = now()
for i in range(1, TOTAL + 1):
    if state["invalid"]:
        break
    gap = (now() - prev).total_seconds()
    state["max_gap_seconds"] = max(state["max_gap_seconds"], gap)
    if gap > MAXGAP:
        state["invalid"] = True
        state["invalid_reason"] = f"sample_gap={gap:.0f}s>{MAXGAP}s at sample {i}"
        write_summary(state)
        break
    try:
        st = authority_status()
        rec = {"sample_no": i, "sampled_at_utc": now().isoformat(), "status": st}
        with SAMPLES.open("a") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        state["samples"] = i
        if st.get("descriptor_digest") != state["descriptor_digest"]:
            state["invalid"] = True
            state["invalid_reason"] = f"descriptor_changed at sample {i}"
        seq = st.get("sequence") or 0
        if seq < state["last_seq"]:
            state["invalid"] = True
            state["invalid_reason"] = f"sequence_regression at sample {i}"
        state["last_seq"] = max(state["last_seq"], seq)
        if st.get("activation_state") != state["activation_state"]:
            state["invalid"] = True
            state["invalid_reason"] = f"activation_state_changed at sample {i}: {st.get('activation_state')}"
    except Exception as exc:
        state["errors"] += 1
        rec = {"sample_no": i, "sampled_at_utc": now().isoformat(), "error": type(exc).__name__}
        with SAMPLES.open("a") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    write_summary(state)
    prev = now()
    if i < TOTAL:
        time.sleep(INTERVAL)

state["window_valid"] = (not state["invalid"]) and state["samples"] >= TOTAL
state["completed_at_utc"] = now().isoformat()
write_summary(state)
print(json.dumps(state, ensure_ascii=False))
