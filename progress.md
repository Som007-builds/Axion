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

## P1 · Guided research example · In progress

- Published the [README update](https://github.com/Som007-builds/Axion/commit/e8f1af8255c5864dd356faf277746e3096a58576) after checking the relative links. Started `v3-p1-public-example` from the verified remote commit.
- Selected Wei et al. (2201.11903v6, p. 4), Wang et al. (2203.11171v4, pp. 5 and 9) and Zhou et al. (2205.10625v3, p. 1). Checked the local PDFs. Wang's Table 2 reports 56.5% and 74.4% on GSM8K for PaLM-540B. The proposed equal-budget test and its simulated outcome are separate from the published results.
- Built [One answer or forty?](axion/app/demo/page.tsx) at `/demo`. The example connects the reported accuracy gain to a budget objection, an experiment plan, a simulated decision change and a downloadable Markdown brief.
- Verified all three quotations against the exact PDF versions and pages. TypeScript and scoped ESLint passed. In Edge at 1380, 390 and 320 px, checked source links, experiment disclosure, simulation, reset, brief contents and horizontal overflow. The page made zero API calls.
- Packaged the demo for review on `v3-p1-public-example`. Next, watch a first-time visitor complete the five-minute task. The demo has not been deployed. Public deployment requires separate approval.
