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

## P1 · Guided research example · Accepted for progression

- Published the [README update](https://github.com/Som007-builds/Axion/commit/e8f1af8255c5864dd356faf277746e3096a58576) after checking the relative links. Started `v3-p1-public-example` from the verified remote commit.
- Selected Wei et al. (2201.11903v6, p. 4), Wang et al. (2203.11171v4, pp. 5 and 9) and Zhou et al. (2205.10625v3, p. 1). Checked the local PDFs. Wang's Table 2 reports 56.5% and 74.4% on GSM8K for PaLM-540B. The proposed equal-budget test and its simulated outcome are separate from the published results.
- Built [One answer or forty?](axion/app/demo/page.tsx) at `/demo`. The example connects the reported accuracy gain to a budget objection, an experiment plan, a simulated decision change and a downloadable Markdown brief.
- Verified all three quotations against the exact PDF versions and pages. TypeScript and scoped ESLint passed. In Edge at 1380, 390 and 320 px, checked source links, experiment disclosure, simulation, reset, brief contents and horizontal overflow. The page made zero API calls.
- Packaged the demo for review on `v3-p1-public-example`. Next, watch a first-time visitor complete the five-minute task. The demo has not been deployed. Public deployment requires separate approval.

## P2 · Trusted ingestion · Offline preparation

- Started `v3-p2-trusted-ingestion` from `770775c` after the P1 go-ahead. No live extraction, spend or deployment has been authorised.
- The PDF directory contains 63 files. A read-only graph check identified the 52 frozen papers, including two without claims. All 52 PDFs exist. All 50 papers with claims match the Phase 1b audit.
- Found that the historical cost harness still uses six exact headings. P2 must use the reader's actual selection and excerpt limits. Preserve the historical cost baseline separately.
- Pinned the 52 paper IDs, PDF digests and 2,451 legacy claims in [the manifest](eval/Data/p2_frozen_papers.csv). The preflight reconciled all 52 files with no failures.
- The reader exposes 3,318 of 30,140 complete parsed sentences (11.01%). The offline full-text plan exposes 30,131 at 1,685 requests versus 244. These are visibility counts, not claim recall. No broader extraction path has been enabled.
- Both historical misses have matching headings. Wang's sampling description falls beyond the excerpt cutoff and the parser puts Table 2 under Method. Two targeted windows recovered both known P1 passages through the gate with section-relative offsets.
- Prepared 100 unlabelled review items across ten papers and a proposed 11-request pilot in the ignored local directory `data/db/p2-review-v1/`. The [P2 protocol](docs/P2-TRUSTED-INGESTION.md) records scope, review criteria and the proposed $0.01 ceiling. Human labels and pilot approval remain pending.
- Step 1 extraction was 48.31% of total cost. The 80% all-in goal also requires reducing other stages, especially experiment recommendations (43.34%). No live savings have been measured.
- Offline checks passed with **412 passed, 12 deselected, 1 warning**. No live LLM calls, frozen graph writes or deployment. Next decision is approval of the pilot scope and review protocol. Enforce limits and isolation before any live execution. The 52-paper live run remains separate.

### P2 · Two-paper live pilot

- Approved only the 11 planned requests on two papers, capped at $0.01. The [Groq model page](https://console.groq.com/docs/model/openai/gpt-oss-20b) now lists $0.17 input, $0.09 cached input and $0.36 output per million tokens. These supersede the pilot estimate. Keep historical ledger results intact.
- Confirmed that the model is active. The official tokenizer counted 12,946 input tokens before chat formatting. Reserve the maximum charge before each request and stop on missing usage, quota or cap. No retries or fallbacks.

**Result · Completed 11/11 requests under the cap. Hold the 52-paper run.**

| Paper and path | Requests | Parsed candidates | Passed gate | List-price cost |
|---|---:|---:|---:|---:|
| 2203.11171 · reader | 5 | 15 | 0 | $0.00213069 |
| 2203.11171 · targeted probes | 2 | 7 | 0 | $0.00144354 |
| 2605.23818v1 · reader | 4 | 16 | 3 | $0.00188452 |
| Total | 11 | 38 | 3 | $0.00545875 |

- Groq returned 13,727 input and 8,681 completion tokens, zero cached. Usage reconciled to $0.00545875 at the checked rates, leaving $0.00454125 of the approved ceiling. Account billing was not independently measured. No retries, provider changes or quota errors.
- Ten responses parsed, including three empty claim lists. The Wang sampling probe returned seven candidates but omitted the 40-output detail. The table probe hit 1,500 completion tokens and returned incomplete JSON. Neither targeted finding was recovered.
- The gate accepted 3/38 candidates (7.89%). All three concern sample sizes in the second paper. An assistant check of §3.1 found the 485 X-ray curves, 368 standardized optical curves and 64 radio events in context. The 64-event count alone does not establish the precise size of the rest-frame subset. This is a source check, not an independent human precision score.
- Of 22 span rejections, 16 quotes matched after normalisation but failed raw offset recovery, including six verbatim matches. A PDF ligature expands during normalisation and shifts subsequent positions. The other six spans did not match. Of 13 numeric rejections, seven failed solely on the digits in GRB 260310A and two solely on the model name PaLM-540B. Keep numeric evidence checks strict while distinguishing identifiers from measured values.
- Isolated logs, responses and provenance remain in the ignored `data/db/p2-pilot-v1/` directory. The frozen graph, production ledger and vector store were untouched. Offline suite passed with **422 passed, 12 deselected, 1 warning**.
- Next, repair offset recovery and add regression fixtures from the saved responses. Replay offline before considering another paid run. Preserve the original pilot results and assess the two probe failures separately. No further inference is authorised.

### P2 · Offline replay of the two-paper pilot

**28 of the original 38 candidates passed, up from 3.** Six additional complete table entries brought the total to **34/44 (77.27%)**. These counts measure whether the gate can trace the quote and check the numbers. Human review of the claims is still pending.

| Check | Live pilot | Offline replay |
|---|---:|---:|
| Responses with complete JSON | 10/11 | 10/11 |
| Passed on original candidates | 3/38 (7.89%) | 28/38 (73.68%) |
| Raw offset failures | 16 | 0 |
| Quotes absent from excerpt | 6 | 6 |
| Numeric rejections | 13 | 4 |
| Complete entries recovered from truncated table | 0 | 6 |
| Wang sampling and table targets recovered | 0/2 | 0/2 |

- Gate v2 maps Unicode expansions and folded percentages back to raw source ranges. Every passing quote round-tripped to the original PDF text within the planned excerpt. Known burst and model identifiers must appear in that excerpt. Measurements still require support in the quote.
- A length cutoff now retains only complete JSON entries. The unfinished seventh table entry was discarded. The Groq reader skips caching partial extractions. The shorter table instructions and sampling guidance have only been tested offline.
- Wang passed 14/15 reader candidates, 4/7 sampling candidates and 6/6 recovered table candidates. The second paper passed 10/16. None of the accepted probe quotes covered the 40-output sampling detail or the GSM8K result of 74.4 (+17.9). Check row and column attribution during review.
- Repeated `python -m scripts.p2_replay` against the pinned logs, plan and PDFs. All 11 results matched the separate `data/db/p2-replay-v1/` output. Original pilot files unchanged. **438 tests passed, 12 deselected, 1 warning** with network access blocked. Zero live calls and $0 additional spend.
- Keep the 52-paper run on hold. Review the accepted claims and test targeted extraction of both missed findings before expanding coverage.

### P2 · Wang findings recovered offline

- Committed the preceding pilot and replay work as `c567b29` and verified the same commit on `origin/v3-p2-trusted-ingestion`. The following work is local.
- The saved model replay still covers **0/2** targets and passes **34/44** candidates. A separate [offline PDF check](scripts/p2_wang.py) recovered **2/2** targets from Wang et al. (2203.11171, page 5). All 11 replay results remained identical. Zero live calls and $0 additional spend.
- §3.2 reports **40 independent decoder outputs per run, averaged over 10 runs**. The full sentence is in `EXPERIMENTS[3976:4112]`, beyond the reader cutoff.
- Table 2 reports **56.5 → 74.4 (+17.9 points)** on GSM8K for PaLM-540B, comparing CoT-prompting with self-consistency. The paired rows are in `Method[382:526]`. The check binds both scores to the PDF column and model row, checks the printed difference and retains header, caption and cell coordinates.
- Both source spans passed the existing gate and fully covered their original probe ranges. Run `python -m scripts.p2_wang` to reproduce locally. The separate report is in `data/db/p2-wang-v1/findings.json`.
- The first test run exposed a line-wrapped caption failure. After fixing it, **448 passed, 12 deselected, 1 warning** offline. Tests include changed counts, shifted columns, ambiguous model labels and incorrect deltas.
- These targeted rules cover explicit sampling language and paired, left-aligned accuracy rows. They remain outside production ingestion. Review other papers and the accepted claims before scaling. The 52-paper run remains on hold.

### P2 · Offline validation beyond Wang

- Pushed the Wang fixes as `14d3168` and verified the remote branch. Ran [the transfer check](scripts/p2_transfer.py) twice with network access blocked. All 52 PDF hashes matched. The extractor stayed unchanged. The validation code and this entry are local.

| Group | Papers | Pages | Candidates | Passed |
|---|---:|---:|---:|---:|
| Wang positive control | 1 | 24 | 2 | 2 |
| Other pilot paper | 1 | 26 | 0 | 0 |
| Outside the pilot | 50 | 1,261 | 0 | 0 |

- **The two rules failed to generalize.** On eight source-selected examples across five other papers, discovery recovered 0/4 sampling details and 0/4 GSM8K comparisons. Supplied directly, all eight quotes passed the gate and all eight altered-number controls were rejected. These are diagnostic examples. Corpus recall and precision remain unknown.
- Sampling examples included 30 answers per question (2207.05221 p. 14), 32 and 40 training paths in different setups (2210.11610 pp. 6 and 14), and 40 generations (2301.13379 p. 6). None used the exact Wang sentence form. Preserve whether counts apply to training, evaluation, a question or a run.
- The table query used PaLM-540B and GSM8K. Regardless of model, no other page contained all three required labels with exact capitalization. Five pages matched ignoring case. The comparison examples in 2201.11903 p. 20, 2205.10625 p. 7, 2210.11610 p. 7 and 2301.13379 p. 7 also vary method labels, row grouping and whether a delta is printed.
- **Review opportunity.** In 2205.10625 p. 7, the prose reports 60.97% for chain-of-thought on GSM8K. Table 11 reports 60.87%, repeated in Table 12 on p. 8. Both p. 7 sources give 62.39% for least-to-most. Neither comparison surfaced automatically. Show both passages and flag the discrepancy for review before a user cites the gain.
- Next, retrieve relevant passages and tables by research question, then check row labels, column headings and experimental conditions against the source. Keep these eight examples for regression tests and reserve fresh papers for evaluation. Hold production rollout and paid extraction.
- Reproduce with `python -m scripts.p2_transfer` in the project environment. **464 tests passed, 12 deselected, 1 warning**. Zero live LLM calls, $0 spend and no graph writes.

### P2 · Offline evidence discovery and discrepancy review

- Pushed the preceding transfer check as `084af74`. Removed seven obsolete branches locally and on GitHub after confirming their tips were in both `origin/main` and P2. Kept `main` and `v3-p2-trusted-ingestion`. The discovery work below is local.
- [Discovery](ingestion/evidence_discovery.py) ranks passages for a question, identifies explicit sampling counts with their scope and reads benchmark columns across grouped PDF rows. It records the source file hash, PDF page, page text hash, exact character range and table cell coordinates. Outputs await review. The production graph and UI are unchanged.
- [Offline validation](scripts/p2_validate_discovery.py) scanned **52 hash-checked PDFs, 1,311 pages** without supplying paper-specific queries, target values or page numbers to extraction. Scoring then checked the eight known source passages, values, methods and conditions. These are development cases. Precision and recall on unseen papers remain open.

| Known cases | Wang rules | Discovery |
|---|---:|---:|
| Sampling scope and count | 0/4 | 4/4 |
| GSM8K method comparisons | 0/4 | 4/4 |
| Prose versus table discrepancy | 0/1 | 1/1 |

- Exactly one review flag appeared. In 2205.10625 p. 7, the prose gives **60.97%** for chain-of-thought and Table 11 gives **60.87%**. Both give **62.39%** for least-to-most. The implied gains are **1.42** and **1.52** percentage points. Both source readings are preserved. No value was silently corrected.
- The initial report failed an independent citation check because the PDF library's text modes produced different offsets. Quarantined that output, matched the reader's text flags and reran the full scan. All ten saved references now round-trip with the reader. The validator blocks saving on a mismatched page hash or quote.
- Run `python -m scripts.p2_discover data/papers/2205.10625.pdf --query "GSM8K prompting"` or `python -m scripts.p2_validate_discovery`. The local report is `data/db/p2-discovery-v1/validation.json`. **485 passed, 12 deselected, 1 warning**. No live LLM calls or spend.
- Limits include scanned pages without text, complex headers and comparisons without explicit method names or a nearby table reference. Next, check fresh papers independently and review false alarms before integrating the flags into the workspace.

### P2 · First evaluation on previously unseen papers

**Hold deployment.** Pushed and verified `7aeee94`. Kept discovery and alert logic fixed. Used all [11 other local PDFs](eval/Data/p2_unseen_papers.csv), 353 pages, disjoint from the 52 development papers by arXiv ID family and SHA-256. Selected 12 source examples across six papers before running discovery. These are targeted diagnostics, not independently labelled corpus recall. Treat these papers as seen for future development.

| Target | Passage in top five | Complete structured match |
|---|---:|---:|
| Sampling count and scope | 6/6 | 0/6 |
| Table comparison with metric and methods | 2/6 | 0/6 |
| Total | 8/12 | 0/12 |

- The [offline check](scripts/p2_unseen.py) ran extraction without target hints. Separate keyword searches used one query per example. A retrieval hit required the expected source passage on the right page. The new cases include rollouts per prompt, candidates per problem, frames per video, grouped metrics and repeated column labels.
- Only three papers produced structured candidates, all 46 from tables. All 46 candidate spans and 60 ranked passages matched their PDF text and page hashes. At least 19 candidates had misleading labels or groups. Seven used caption words such as “preserves” as headers (2605.22823v1 p. 34). Twelve placed CRISP under Teacher-Contrast (2612.15491v1 p. 17). The other candidates have not been independently approved.
- **Zero alerts on the originals.** A source check found a possible overclaim outside the detector's numerical pattern. MotiMotion (2605.22818v1 p. 6, Table 1) claims the highest scores across three metrics, but Photo ↑ shows 0.520 for MotiMotion versus 0.550 for MagicMotion. This needs review. Natural discrepancy recall is unknown.
- **0/5 deliberately changed numbers detected.** Verified five matching prose comparisons against Table 1 of 2605.22823v1, then changed one digit per disposable PDF copy, preserving layout and checking the text diff. These five tests share one complex table. The method missed same-page comparisons and the abstract reference. No original PDF changed.
- Two runs returned identical reports. Reproduce with `python -m scripts.p2_unseen`. Local evidence is in `data/db/p2-unseen-v1/report.json`. **488 tests passed, 12 deselected, 1 warning**. Zero live LLM calls, $0 spend and no graph writes.
- Next, prioritize reliable header and row-group detection, including abstention when the table structure is ambiguous. Then expand sampling units and comparison linking. Require a fresh evaluation before publishing automated findings.

### P2 · Product decision · Test a real claim before expanding automation

- Updated the [PRD](docs/AXION-V3-PRD.md) to run a small, assisted pilot alongside P2. Search can help a student reach the relevant page. The unseen-paper results do not justify automatic verdicts. Keep the production release gates and prioritize retrieval failures observed in real projects.
- Prepared a [session guide](docs/FIRST-USER-PILOT.md) and [student note](docs/CLAIM-REVIEW.md). The immediate test is whether three students can use their own public papers to defend, revise or defer a claim before a supervisor meeting. The proposed first checkpoint is two completed reviews and one material change. Record all help and misses.
- Verified the local PowerShell example on MotiMotion. The first result was the Table 1 caption on PDF page 6. Checking the photorealism column required opening the source. This was an operator rehearsal. No participant sessions, outreach, deployment or live LLM calls occurred.

### P2 · Local claim review pilot ready for use

- [Review.cmd](Review.cmd) accepts a dropped PDF or opens a file picker on Windows. The [builder](scripts/p2_review.py) prepares one local HTML file per review in `data/db/claim-reviews/`. No server, external assets, graph access or inference is needed. The HTML contains a rendered copy of the paper. Keep it local.
- Students can enter a claim, search, inspect highlighted passages in their original page layout, zoom, browse page text and pin passages or whole pages. They choose Keep, Revise, Remove or Unresolved and record a reason. The browser offers separate private JSON notes and a text brief. See [the session guide](docs/FIRST-USER-PILOT.md).
- Tested the MotiMotion practice case and an unseeded 61-page paper in headless Edge. The practice case opened the caption on page 6. The fresh review started blank and found the selected comparison on page 7. Checked desktop, 390 px and 320 px layouts, pinning, validation, missing results, revision, restoring notes and wrong-PDF rejection.
- Headless Edge canceled automatic downloads. Replaced the success message with a preview, explicit file save and a copy fallback. Verified the final file contents, round-trip and cancellation with a simulated save handle. The native Windows save dialog and launcher picker still need an interactive check. The offline suite passed with **491 passed, 12 deselected, 1 warning**. Zero live LLM calls and $0 spend.
- This is a local pilot, separate from the hosted workspace. The student still interprets tables. No participant outcomes have been recorded. Next, observe the first three sessions and record time, help and decisions using the pilot guide.

### 2026-12-26 · V3 north star locked

- Locked [Axion V3 · Your research companion](docs/AXION-V3-PRD.md) around the journey from curiosity to a paper the researcher can defend. People can also bring work in progress. Both paths share project memory, evidence and decisions.
- Updated the P0–P9 plan against `a8ee317`. Guidance and memory start in P3. Literature reviews and experimental studies have separate paths to manuscript export. P9 is the public release.
- P2 remains open. Pair the existing [claim review pilot](docs/FIRST-USER-PILOT.md) with a proposed three-beginner walkthrough from interest to feasible question and next task. Track help and results separately. No participant outcomes or productivity gains are claimed.
- Documentation only. No implementation, live model calls, outreach or deployment. The next decision is which observed obstacle to address first in P3.

## P3 · Workspace design and local alpha · 2026-12-26

- The owner moved design and the P3 build ahead of the remaining P2 checks. Kept the [approved product direction](PRODUCT.md) and recorded the [screen flow, data model, local run instructions and limitations](docs/P3-WORKSPACE.md). P2 remains open.
- Added [the research workspace](axion/app/workspace/page.tsx) at `/workspace`, linked from the existing prototype. Start with an interest or a draft. Edit a question, constraints, rationale and next task, switch projects, reopen saved plans and inspect earlier revisions.
- Added multi-PDF import, local text search, page rendering, passage and whole-page pins, private notes, linked decisions, revisions, a supervisor brief and a separate private JSON record. The local companion suggests actions, checks for missing links and shows what changed. It uses rules and relies on the researcher for scientific interpretation.
- Projects and PDF files stay in IndexedDB in the same browser profile and origin. Shared profiles expose the same projects. The JSON record omits original PDFs and has no restore flow. Hosted identity, cross-account isolation, shared extraction, budget stops and cross-device sync are outside this local build.
- Checked two real PDFs in Edge and inspected desktop and phone layouts. Fixed an example link wrapping vertically, PDF.js cleanup and a React lint issue. Updated test selectors for duplicate hidden text and used a focused keyboard selection for pinning. The final [Edge walkthrough](axion/tests/workspace.mjs) passed against the production build with generated PDFs, including both entry paths, saved-plan recovery, duplicate import, page references, private vs shared exports, separate browser profiles, stale writes and project deletion. No backend or external requests in the tested workspace flow. TypeScript, scoped ESLint and Next production build passed. The production test used a local Next harness. Standalone deployment remains untested.
- Zero live model calls, no backend services, frozen graph changes or deployment. No participant outcomes recorded. Windows native dialog verification and P2 reliability work remain deferred to step 1 as requested. Browser automation bypassed native dialogs.

### 2026-12-26 · P3 pushed and Step 1 revisited

- Pushed `565357b` to `origin/v3-p2-trusted-ingestion` and verified the remote SHA. Subsequent Step 1 and P4 work is local.
- The real Windows PDF chooser passed cancel and open with a space in the filename. The latter produced a review bundle. Edge Save As cancellation preserved the preview. A native save attempted to use the default OneDrive Documents location despite the test path in the field. Windows denied the write. Stopped visible tests and parked successful JSON and brief saves. No permissions changed. A failed browser run left an ignored disposable test directory under `data/db`. Automatic approval blocked its recursive cleanup.
- Improved recognition of sampling objects and units, protected against mixing clauses and temperature values, tightened table header and method grouping and supported metrics such as hit@7. An early strict header rule lost two known tables. Prefer the longest matching title and handle parenthetical qualifiers to preserve them.
- Reran the 11-paper diagnostic as a known regression set. Complete matches rose from 0/12 to 7/12 (6/6 sampling and 1/6 table). Top-five retrieval stayed 8/12. The misleading prose headers and displaced method groups from the original audit no longer appear. The detector still missed 5/5 synthetic edits on one complex table. No natural alerts fired. The 52-paper check retained 8/8 original targets and one 60.97 vs 60.87 alert. No independent quality or novelty claim follows from these checks.
- The initial offline test guard blocked Windows event-loop sockets. With local loopback allowed and external network access blocked, **500 passed, 12 deselected, 1 warning**. Keep the human review requirement. No paid evaluation, model calls or graph writes.

## P4 · Finding a first paper · 2026-12-26

- Added [Find papers](axion/app/workspace/discovery.tsx) inside Papers and a starting action on Overview. Crossref receives only explicitly submitted search terms and fixed search parameters. No automatic query uses the draft or private project data. Users can open DOIs, keep or exclude papers with a reason, reconsider a decision and revisit a dated search snapshot offline. The local reading list uses the latest choice per DOI.
- A generic public query in Edge returned five records. The automated walkthrough used intercepted responses for duplicates, malformed records, empty results and network failure. It verified that no query ran on opening discovery, private context stayed out of the request, and reading list decisions survived reload. Production build, TypeScript, scoped lint and the expanded [browser test](axion/tests/workspace.mjs) passed. No live LLM calls.
- Scope is the first five Crossref results per query. PDFs still require manual import. The reading list is a starting point for inspection. Concept explanations, guided narrowing, review versus experiment planning and student validation remain open.

### 2026-12-26 · Guided refinement, concepts and planning

- Pushed the pending evidence fixes and discovery work as `20970d5` on `origin/v3-p2-trusted-ingestion` and verified the remote SHA. The changes below are local.
- Added [guided planning](axion/app/workspace/planner.tsx) alongside manual editing on onboarding and Overview. The researcher selects a review or experiment, defines a setting, outcome and comparison, and reviews the proposed question and feasibility explanation. An experiment requires a distinct baseline. Without confirmed resources the suggested plan ends at feasibility.
- The [planner](axion/app/workspace/planning.ts) allocates the available hours across four editable tasks with completion checks and optional calendar dates. The review adapts to existing sources and pins. The first unfinished task drives the next action and brief. Earlier rounds keep their progress and the private export includes the plan history. Free-text constraints are reminders. Axion does not read calendars or run experiments.
- Added [18 local explanations](axion/app/workspace/concepts.tsx) with examples and questions to apply them. The companion links to matching PDF pages even when a term lacks a definition. A short selection in the reader can also open a glossary entry. Search terms from a plan require explicit selection and submission.
- [Planning tests](axion/tests/planning.mjs) passed with Node 24 using `node --test tests/planning.mjs` from `axion`. Covered 2,000 schedules, invalid inputs, existing evidence, revisions and reopening tasks. Checked desktop and mobile layouts. Zero live LLM calls. No student sessions or deployment.
- The first browser checks exposed an ambiguous hidden result selector and a delayed checkbox update during IndexedDB writes. Scoped the selector to visible buttons and added pending feedback that resets on a failed save. The final [Edge walkthrough](axion/tests/workspace.mjs), production build, TypeScript, scoped ESLint and whitespace checks passed. Search responses were simulated. Student validation of feasibility, comprehension and independent use remains open.

## P5 · Evidence comparisons and research canvas · 2026-12-26

- Pushed P4 as `f615a20` and verified the remote tip on `origin/v3-p2-trusted-ingestion`. P5 remains local. Zero live LLM calls, graph writes or deployments.
- [Canvas](axion/app/workspace/canvas.tsx) links pins from two different PDFs to a question, decision or draft, with an optional private note. Map and List edit the same comparison. Revisions stay in project history. The brief includes only opted-in comparisons with current, non-draft targets and verified pins.
- [Evidence checks](axion/app/workspace/evidence.ts) distinguish missing entries from differing methods, datasets, splits, metrics, units, budgets and results. The researcher selects percentages from excerpts, checks the conditions and explains the interpretation. Incomplete or mismatched conditions block a direct conflict label.
- Seven [evidence](axion/tests/evidence.mjs) and planning tests passed, plus scoped ESLint, TypeScript and production build. The [Edge walkthrough](axion/tests/workspace.mjs) corrected a mistaken conflict by changing a sample budget in List. Map and the downloaded brief showed the correction after reload. Private notes and superseded reasoning stayed out. Checked narrow screens down to 320 px. A duplicate run lost its temporary server at shutdown. The production run and an independent development run passed with synthetic PDFs and mocked search.
- [Try the workflow](docs/P3-WORKSPACE.md#p5--compare-evidence). Checks use literal entries and require human judgment. Multi-paper synthesis, competing explanations, links to experiment results and student validation remain open.

### 2026-12-26 · Multi-paper synthesis and competing explanations

- Published the previous canvas work at `271c87a` on `origin/v3-p2-trusted-ingestion`. Local HTTPS authentication failed, so the connected GitHub account published the identical tree on the same parent. Fetched and verified the branch. The synthesis changes below remain local.
- Added [Synthesis](axion/app/workspace/synthesis.tsx) alongside Map and List. Group current comparisons under one theme and one focus, trace them to their source pages, then record the pattern and its limits. Each review requires at least three distinct PDF hashes. Different PDFs may describe the same study.
- [Local checks](axion/app/workspace/evidence.ts) flag changing conditions, inconsistent values on repeated pins, missing entries and unresolved disagreements. Researchers can rate two explanations against each pair and specify a distinguishing observation. Axion flags mixed support or indistinguishable ratings. It does not infer a winner. Changing the explanations clears prior ratings.
- The brief requires separate opt-in for a synthesis and all its comparisons. Corrections and superseded targets withhold the old review until reassessed. Earlier versions remain in private project history. See the [walkthrough](docs/P3-WORKSPACE.md#p5--synthesize-a-theme).
- All 11 evidence and planning tests, scoped ESLint, TypeScript and production build passed. No live LLM calls, graph writes or deployments. Student validation and links to experiment results remain open.
- The first Edge run expected the reader to stay open after reload. Fixed the test to start from the library and wait for the third PDF. The production [Edge walkthrough](axion/tests/workspace.mjs) passed with synthetic PDFs and mocked search. Verified ratings reset, reload, private note exclusion and withdrawal of a shared synthesis after a source correction. Inspected desktop and 320 px mobile layouts. Whitespace checks passed.

### 2026-12-26 · Product direction and correction review

- Published the previous synthesis work at `4a15d58` and verified the matching local and GitHub branch tips. Changes below are local. The [PRD](docs/AXION-V3-PRD.md#5-delivery-sequence) now puts the full private journey through paper export and defence ahead of external trials and distribution. Student validation and release gates remain open.
- Added an [interactive first check](axion/app/workspace/impact.tsx) with a simulated one-versus-forty example and optional pasted excerpts. It works without a project or external request. Only explicit sample counts in supported formats are compared. A researcher still has to decide whether the counts mean the same thing. Text in this exercise is temporary.
- Added a [correction preview](axion/app/workspace/canvas.tsx). Inspect old and new values and linked decisions and syntheses. A researcher can extend a correction to other comparisons using the same pin with matching field entries. Related edits are saved together, preserve history and reopen the other comparisons as private and unresolved.
- New corrections put affected decisions and their linked work on hold in the supervisor brief. Keep a decision with a private reason or revise it. A later correction reopens the check. Refreshing a synthesis follows replacement links, preserves unaffected ratings and resets changed ratings to unclear. Historical corrections made before this feature do not generate retroactive holds.
- All 15 [evidence](axion/tests/evidence.mjs) and planning tests passed after adding the missing source list to an older decision fixture. Production build, TypeScript and scoped ESLint passed. No live LLM calls, outreach, deployment or graph changes. This covers explicit comparison links and pins. Experiment, manuscript and external source updates still require later phases.
- 2026-12-27 · The [production Edge walkthrough](axion/tests/workspace.mjs) passed with three synthetic PDFs and mocked discovery. Checked the first-run example, missing counts, opt-in updates, ratings, persistence after reload, holding a decision and restoring it without leaking the private rationale. Reviewed desktop and 320 px layouts. Whitespace checks passed.

## P6 · Experiment planning, run logs and paired analysis · 2026-12-27

- Committed and published P5 correction review as `e398b93` through the connected GitHub account. Verified the identical tree, parent and local and remote branch tips on `v3-p2-trusted-ingestion`. The P6 work below remains local.
- Added [Experiments](axion/app/workspace/experiments.tsx) to the workspace and **Plan a test** to current Canvas comparisons and syntheses. A protocol references the selected evidence revision, opens its source pages and carries competing explanations into the plan. A question or a single pin also works. Literature reviews can skip experiments.
- Lock the hypothesis, alternative, methods, materials, controls, metric, unit, direction, minimum improvement and pair count. The lock is a local snapshot. Follow-ups preserve the parent protocol. Start the log and [record runs](axion/app/workspace/run-log.tsx) manually or preview a CSV. Execution happens outside Axion. No model or remote job is launched.
- [Analysis](axion/app/workspace/experiment.ts) compares the exact signed sum of paired differences against the planned threshold, shows both means and individual gains, and retains negative results. Additional runs are exploratory and never change the planned score. Sharing requires an interpretation, limitations and explicit opt-in. More data or replaced evidence withholds the summary until reviewed. Materials, filenames, individual runs and log notes stay out of the brief.
- Scope is one numeric outcome per protocol and equally weighted matched pairs. This is descriptive analysis. Entries are append-only. Correcting erroneous logged values in place, general statistical tests and automated execution are outside this first implementation. [Walkthrough and CSV example](docs/P3-WORKSPACE.md#p6--run-a-paired-experiment). Zero live LLM calls, graph changes, external trials or deployments.
- Verification passed for 21 tests across [experiments](axion/tests/experiment.mjs), evidence and planning, scoped ESLint, TypeScript, production build and whitespace checks. The [Edge walkthrough](axion/tests/workspace.mjs) used three synthetic PDFs, one manual pair and two CSV pairs. It rejected a duplicate run, preserved a −0.67 percentage point result against a +2 target, verified reload and private fields, and withheld the summary after an evidence correction. A separate lower-is-better check kept later exploratory data out of the planned result. Reviewed desktop and mobile layouts at 320 and 375 px.

## P7 · Manuscript writing and publication preparation · 2026-12-27

- Committed and published P6 through the connected GitHub account at `007ac55`. Verified matching tree, parent and branch tips on `origin/v3-p2-trusted-ingestion`. The P7 work below remains local.
- Added [Write](axion/app/workspace/manuscript-editor.tsx) with a section editor, paragraph-level evidence, local draft autosave, named snapshots, private revision notes and restoration. Authors can insert their own synthesis or an editable sentence derived from a completed planned experiment. Source links reopen the original PDF pages.
- [Offline checks](axion/app/workspace/manuscript.ts) flag missing and superseded links, changed experiment evidence, literal quote or percentage mismatches, unaddressed conflicts, omitted missed thresholds and missing reference details. Authors must review meaning and attribution. DOI checks cover syntax only. No source or publisher lookup runs from the editor.
- [Publication preparation](docs/P3-WORKSPACE.md#p7--write-and-prepare-a-manuscript) includes a draft preview, editable Markdown with page locators, matching BibTeX for cited PDFs, venue and disclosure checks, a checklist download and separate private history. Generic BibTeX records still need venue-specific preparation. No automatic submission, deployment, live LLM calls or graph writes.
- All 25 workspace logic tests passed, including the [seeded citation checks](axion/tests/manuscript.mjs), plus the production build, TypeScript, scoped ESLint and whitespace checks. A separate Edge check recovered an autosaved draft after reload, restored an earlier version and checked widths from 320 to 1280 px.
- The full [production Edge walkthrough](axion/tests/workspace.mjs) passed. A simulated 89% claim was flagged against an 82% source. The corrected paragraph and linked negative result survived reload, exported BibTeX keys matched the Markdown page citations, private notes stayed out, and a subsequent evidence correction flagged the affected paragraph. Student validation and publisher-specific checks remain open.
