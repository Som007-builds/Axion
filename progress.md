# Axion V3 progress

[Product requirements and release gates](docs/AXION-V3-PRD.md)

Update this log at every milestone, including failed checks and changes of direction. Record the evidence, remaining risks and next decision in the same commit as the work.

## P0 · Integration · Verified locally

### 2026-12-25

- Started `v3-p0-integration` at `2a1160a`. It already contains the Step 5 provenance gate at `9e28d85` and Step 3 at `74161fa`. Original branches stay intact.
- Found a conflicting claim identity definition in the combined query. Verify real writes only against a disposable graph. Preserve the frozen corpus and keep all model calls offline.
- Baseline confirmed with 391 passed and 12 deselected (365 + 26). The first offline harness blocked a config-only subprocess. Allowing that probe fixed the harness without changing the tests.
- Separated immutable claim identity from metadata, added composite uniqueness and protected verified evidence against backfill. Restored direct audit script imports.
- Windows denied Docker access to a nested Python subprocess. Starting the disposable Neo4j 5.18 container from PowerShell succeeded. Six concurrent writes produced one node and one link. Rejection, verified retries, source offsets and backfill upgrade and preservation checks passed. Removed the container.
- Added heading normalisation, zero-match fallback and coverage reporting for both job types. Coverage counts named target sections before fallback. A preamble stays eligible but cannot mask zero matches.
- Preserved the original splitter for Phase 1b audit replay. Both file and module invocations passed the help check. Aligned the extraction prompt with the gate's verbatim-span rule. Live quality and cost remain unmeasured.
- The first 400 tests passed. Review then caught a mismatch between the 3,000-character prompt and the full section available to verification. Restricted both to the same excerpt and added a regression test. The length limit remains a P2 coverage question.
- Final offline suite passed with **401 passed, 12 deselected, 1 warning**. This is the combined baseline plus ten new cases. No live LLM calls or writes to existing databases.
- Repeated the isolated graph checks with [the Python fixture](scripts/verify_p0_neo4j.py). Windows blocked direct execution of the unsigned [PowerShell launcher](scripts/verify_p0_neo4j.ps1), so the container commands were run directly in PowerShell. The fixture passed and the container was removed.
- Remote main reached `6d3120a` via PR #5. Its tree matches the P0 starting tree. No branch merge or schema migration was applied to existing environments.

## V3 product introduction

- Rewrote the README around the researcher's decision and the evidence behind it. Kept the prototype setup, API, evaluation and security material in the [technical reference](docs/TECHNICAL-REFERENCE.md). Distinguished the self-hosted prototype from the planned workspace.

## Next · P1 public example

Select 3–5 related papers, verify the passages and design one decision that changes when new evidence arrives. Keep the demo independent of live inference. Deployment and the P2 measurement run require separate approval.
