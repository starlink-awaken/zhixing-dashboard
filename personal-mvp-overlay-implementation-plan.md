# Personal MVP Dashboard Overlay Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox syntax for tracking.

**Goal:** Add a personal-use default dashboard page that answers what is happening now without removing or weakening any existing panorama, workbench, architecture, BET, Agent, log, MOF, BOS, capability, evidence, or knowledge view.

**Architecture:** Extend the existing browser-only workbench layer with one read-only personal section. Derive bounded summaries from the already embedded snapshot and existing GET-only log endpoint. Keep OMO as the only control authority and preserve every existing route as a secondary view.

**Tech Stack:** Vanilla JavaScript, existing dashboard CSS tokens, Python snapshot renderer, Playwright/Node browser tests.

## Global Constraints

- Preserve the original A1–A9 and G0–G8 long-term plan.
- Lower only current-phase acceptance; do not rewrite history or mark deferred work complete.
- Only data safety, irreversible action, shared-main miswrite, duplicate execution, and unrecoverable state can be shown as hard blockers.
- Keep all existing dashboard sections and Agent read contracts.
- The new page is read-only and must not add a mutation, approval, dispatch, retry, or control endpoint.
- Missing or stale data must remain visibly unknown.
- No backend, timer, source registry, Documents, Workspace, Ledger, BET, or runtime change in this task.

---

### Task 1: Personal default view with seven bounded panels

**Files:**
- Modify: `/Users/xiamingxing/.local/share/zhixing-dashboard/workbench_ui.js`
- Test: `/Users/xiamingxing/.local/share/zhixing-dashboard/test_workbench_ui.cjs`

**Interfaces:**
- Consumes: global snapshot `D`, existing `/api/v1/summary`, existing `/api/logs`, existing `go(view)`.
- Produces: `#personal` section with `personal-now`, `personal-blockers`, `personal-week`, `personal-next`, `personal-agents`, `personal-events`, and `personal-first-loop`.

- [x] **Step 1: Write failing browser expectations**

Add assertions that the no-hash route opens `#personal`, seven panel IDs exist, the page states that the original plan remains, all prior sections remain, controls stay read-only, and `#workbench` still works.

Run:

    node test_workbench_ui.cjs

Expected: FAIL because `#personal` does not exist.

- [x] **Step 2: Add the minimal personal section**

Create the section in `workbench_ui.js` before the existing workbench section. Use the current visual token system and one signature element: a three-stop “Now → First usable loop → One external tool” route strip.

The page must render:

1. current work and snapshot freshness;
2. hard blockers, with non-safety findings explicitly labeled phase-postponed while remaining in the long-term plan;
3. completed BETs with valid `done_at` in the current seven-day window;
4. exactly three current-phase actions;
5. active/blocked/stale Agent observations while collapsing idle inventory;
6. bounded recent event metadata from the existing GET-only endpoint;
7. three first-loop checkpoints without fabricating a completion percentage.

Set the default no-hash route to `#personal`. Add a “现在” navigation group containing Personal and Workbench. Preserve every original route.

- [x] **Step 3: Verify browser behavior**

Run:

    node test_workbench_ui.cjs

Expected: all workbench and new personal checks PASS, no JavaScript errors.

- [x] **Step 4: Run existing non-browser regressions**

Run:

    /opt/homebrew/bin/python3 -m unittest -q       test_live_server.py test_observatory_http.py       test_observatory_query.py test_refresh.py

Expected: exit 0.

- [x] **Step 5: Publish one fresh local snapshot**

Run the existing refresh entry once. It may publish only the local read-only view and bounded reports. It must not mutate Workspace, Ledger, scheduler, external tools, or control-plane state.

Expected: generated HTML contains `id="personal"`; loopback health remains read-only with execution disabled.

- [x] **Step 6: Live visual QA**

Verify desktop and 390px mobile:

- Personal is the default.
- Seven regions are readable above/below the fold without horizontal overflow.
- Workbench and all full panorama views remain reachable.
- Missing events or active Agents render an honest empty state.
- No UI or HTTP control becomes enabled.

No Git commit is required because this directory is not a Git repository. Record before/after SHA-256 values and test results in the final handoff.

## Execution record

- RED: browser fixture failed only because `#personal.active` did not exist.
- GREEN: 20/20 Playwright workbench/personal checks passed.
- Regression: 83/83 Python observer/refresh tests passed.
- Independent review: APPROVE WITH FOLLOW-UP; no blocking finding.
- Published HTML SHA-256: `e39392c6d39414c283d0c9a76ba4b2bc67a4e74e5861b5cec3a83ede6995df1`.
- Live service: `127.0.0.1:43191`, read-only, execution disabled; POST controls returns 405.
- Source before/after:
  - `workbench_ui.js`: `37bbedf59e29b081fb25938bd9ed1dafed7bd8cfe2156e700fa58a7fe2f69b29` → `ad6d6f58deb21c3fb875a7ca9b5aad56a12e6eb0517ce3f4294f6457aaac52f2`.
  - `test_workbench_ui.cjs`: baseline `e3aa5e5e12e169be7d01642f4226866405774cc405e3f9d45dd4abda8eff86fc` → `de801515e0de6e88c271c68e681dc3d9a8fc7e02d1b2b45e2793c9c70b10494c`.
- Unchanged source hashes were rechecked for `template.html`, `ui_extensions.js`, `live_server.py`, `observatory_query.py`, and `refresh.py`.
- Refresh published successfully; the pre-existing strategic source remains PARTIAL and is displayed as phase-postponed visibility debt rather than a Personal MVP hard stop.
- Clarification overlay: Personal MVP is explicitly a current-stage execution layer, not a replacement roadmap. Existing goals, capabilities, A1–A9/G0–G8, navigation labels, and full panorama views remain intact; deferred items are shown as phase-postponed, never deleted or credited as complete.
- Direct Local R0 canary: a managed full clone at root `f5aa861f4c342c418b3b9241601b8842fdaad2bd` ran Planner → Executor → Verifier with two handoffs and a real local `read_file`; OMO Mesh persisted 9 ordered events through `WorkflowVerified`, `sandbox-tool-receipt/v1`, and idempotent replay delta `0`. The digest-bound summary is `sha256:e2aa7772e12bd88e7de8f2b861d9fcd19b50c5bd5bac56285c4310a9c636a474`; it remains `ledger_bound=false`, `value_indicator_policy=false`, and is not formal completion.
- Reference Cell observation: `reference-cell-sources.json` is an explicit, digest-bound allowlist under the dedicated attempt root. Dashboard and Agent query surfaces expose `R0_CANARY_VERIFIED` while keeping source-read freshness separate from canary execution freshness; after the 3600-second canary TTL it becomes historical rather than current.
- Observer workflow `20260909T075225Z-observer-audit-751fa961` completed all four declared stages and closed `ok` with zero live/stale locks. A separate broad diagnostic retained unrelated main/full-clone baseline failures instead of hiding them.
- Post-integration verification: 89 Python observer/refresh tests and 20 browser tests pass; the loopback API is GET-only, POST controls returns 405, and the Reference Cell entity remains `proof_state=UNPROVABLE` / `instruction_capable=false`.
- A1 evidence projection: latest-main managed clone `39a3da5b18169c62780fc419f544b1733e0ba1ce` passed manifest/guard/root-clean/16 top-level submodules and the 14-case producer/identity/policy suite. Its digest-bound record is deliberately `PARTIAL · A1_R0_BRANCH_ADMISSION_VERIFIED`, with `full_gate_state=NOT_PROVEN` and two explicit missing release proofs; Agent search kind is `gate_evidence`.
