# Axion V3 · Your research companion

**North star locked · 26 December 2026**

Product requirements and release plan · Repository baseline `a8ee317` · P2 open · [P3 local alpha](P3-WORKSPACE.md)

> From “I want to research something” to “I have a paper I can defend.”

## 1. The product decision

Axion helps one person turn curiosity into a research question, investigate it, produce a manuscript and explain the reasoning behind it. Someone already conducting research can bring work in progress and pick up at the decision that matters today.

**The promise is a companion throughout the project.** At every visit the researcher should know where they are, what they could do next and why it matters. Axion remembers their reasoning, teaches on demand, handles repetitive work and challenges conclusions. The researcher owns the question, interpretation, decisions and final text.

**Who we design for first.** Start with students doing a first ML literature review or experimental paper. Test two situations separately. A beginner has an interest and a deadline but no question. A student with work underway has a draft, evidence or results and an upcoming supervisor meeting. The supervisor is a reader of exported work. Neither path requires a supervisor account.

**What counts as success.** A researcher finishes a manuscript they can defend, including the limitations and what would change their conclusions. For ongoing projects, measure how quickly the researcher can make and explain a sound decision with their existing work. Speed gains only count when evidence quality holds up.

The promise, researcher control and continuity across the whole journey are fixed. Interface choices, implementation, phase details and numerical targets can change with user evidence.

## 2. The experience to ship

### Two ways in, one project

| First five minutes | I want to start | I already have work |
|---|---|---|
| Bring | An interest in ordinary language. “I’m curious about AI solving maths problems.” | A question, public paper, draft paragraph or result. Add notes, datasets and other files as their formats become supported. |
| Get oriented | Ask only what changes the recommendation, such as the deadline, experience or access to compute. Explain unfamiliar terms. Let the user skip ahead. | Show what was read, what failed and what remains unknown. Let the user choose the question or claim that needs attention. |
| Make progress | Offer a few feasible questions with trade-offs. With no compute, suggest reviewing whether published comparisons used the same sampling budget. | Open a source beside the draft. Inspect the exact passage or table and decide whether to keep, revise, remove or defer the claim. |
| Leave with | A saved working question, why it fits, one concrete reading or search task and what to look for. | The original and current wording, evidence, rationale, what would reopen the decision and a shareable brief. |

A beginner can save a provisional question without a PDF. A returning researcher can skip the introduction. The five-minute target covers an initial useful action on ready material. Show pending imports immediately, allow other work and measure time to usable evidence separately. Keep the anonymous example clearly labelled and separate from private projects.

### When the researcher comes back

Open the project at the last meaningful decision. Show the current goal, changes since the last visit, unresolved questions and **one recommended action** with its reason. Offer alternatives, a time constraint and a way to dismiss the suggestion. Reveal deeper tools as needed. The user can always navigate directly to a source, note, result or draft.

> **I have 20 minutes. What can I do?**
>
> You planned to claim that taking several answers improves accuracy at the same cost. You recorded the accuracy gain, but the sampling budget is still unclear. Open the methods section, check how many answers each method used and save the comparison beside your draft.

The companion can explain a term, find counterevidence, inspect an assumption or prepare a supervisor question in the same context. If no reliable source is available, it should say what is missing and suggest how to check. Manual review, notes, decisions and export must remain usable when inference is unavailable.

### From a question to a paper

These are recurring activities. A result can reopen the question. Writing can expose missing evidence. A review can proceed directly from synthesis to drafting.

| Research activity | What the companion helps the researcher produce |
|---|---|
| Explore and understand | A topic in their own words, key concepts, constraints and a shortlist of feasible directions. |
| Discover and investigate | A search history, selected sources, evidence for and against each idea, and gaps in coverage. |
| Define and plan | A question, contribution, limitations and a plan for deciding what the evidence would show. |
| Conduct a literature review | Inclusion criteria, screening reasons and a synthesis by theme with disagreements preserved. No experiment required. |
| Conduct an empirical study | Hypotheses, controls, method, dataset and run records, results, uncertainty and deviations from the plan. |
| Analyse and write | A structured argument, figures or tables where useful, linked citations, limitations and an editable manuscript. |
| Review and defend | Questions a reviewer could ask, evidence-backed answers, corrections and unresolved objections. |
| Prepare for publication and continue | A manuscript, bibliography, submission checklist, revision history and a record of how later evidence affects the work. |

### Signature acceptance scenario

Use an illustrative project about reranking search results. The user proposes that reranking improves answer quality at equal cost. One source measures retrieval recall. Another doubles the budget. The user records an equal-budget test and a quality threshold before observing the outcome.

In a simulated run, recall improves, answer quality stays flat and latency rises. Axion identifies the affected hypothesis, planned follow-up and draft sentence. The separate observation about recall stays intact. The researcher narrows the conclusion and exports the reasoning behind the revision.

After sign-out and a service restart, add a paper that challenges only one branch. The researcher must be able to trace the proposed change, dismiss or accept it and recover the earlier wording. Unrelated decisions stay untouched. Repeat with a literature review that has no experiment.

## 3. Workspace requirements

Five capabilities share one project. The **Research Navigator** guides the next step. **Research Memory** retains decisions. **Evidence Intelligence** connects claims to sources. The **Research Canvas** makes relationships editable. **Impact Detection** shows what needs reconsideration. The companion uses these capabilities wherever the researcher is working.

| ID | Requirement | Observable behaviour |
|---|---|---|
| R1 | Projects and memory | Create, resume, export and delete a private project. Recover the reasoning behind a superseded decision, including alternatives, rejected ideas and negative outcomes. |
| R2 | Library and evidence | Add selected paper versions, search and annotate across papers. Open a finding at its source, page and excerpt. Separate requested, fetched, parsed and usable sources. Preserve failures and corrections. |
| R3 | Discovery and synthesis | Record query, date, sources searched, coverage and exclusions. Compare a proposed contribution with prior work. Treat an empty search as unresolved. Never certify novelty. |
| R4 | Disagreement investigation | Compare methods, datasets, splits, metrics, units and budgets. Distinguish conflict, differing conditions, incompatible measures, extraction errors and insufficient evidence. Let users correct a comparison. |
| R5 | Study design and analysis | Save a review protocol or competing hypotheses, constraints, controls and decision criteria. Record manual or CSV results and link data, units, methods and limitations. Preserve the original plan when analysis changes. |
| R6 | Impact review | On a correction, withdrawal, new paper or result, show affected records, dependency paths and proposed revisions. Allow dismissal or revision. Keep accepted conclusions until the researcher changes them. |
| R7 | Contextual companion | Explain concepts at the requested level, cite project evidence, seek counterexamples and label uncertainty. Preview substantive edits for confirmation. Treat source instructions as untrusted text. Never execute experiments. |
| R8 | Manuscript and defence | Connect sections, sentences and citations to evidence. Flag unsupported statements, mismatched citations and omitted counterevidence. Export editable text, bibliography, supervisor brief and review history. Prepare defence questions and track responses. |
| R9 | Navigator | Start from an interest or existing work. Recommend a feasible action with a reason, expected output and a completion check. Let users skip, defer or change direction without losing prior work. |
| R10 | Research Canvas | Link questions, notes, sources, decisions, results and draft passages. Offer a list alongside the visual view. Editing either view updates the same records. Keep suggested relationships distinct from confirmed ones. |

### Research record and trust rules

- **Private reasoning.** Reuse public paper versions and verified source data. Isolate project membership, drafts, annotations, datasets, decisions and assistant history. Exports show a preview and exclude private notes unless selected.
- **Durable references.** Use stable application IDs and revisions. Record source version, content hash, page or section, offsets or table location, extraction version, author or reviewer and timestamp. Corrections create revisions. Mark outdated links when imported files change.
- **Evidence and interpretation.** Distinguish published material, researcher observations and assistant suggestions. Track extracted, span-verified, human-reviewed, disputed and superseded states. Matching text proves a passage exists. Meaning, direction and scope require separate checks. Keep unverified legacy claims out of supported conclusions.
- **Traceable change.** Record support, challenge and dependence separately. Follow confirmed links and label inferred relevance. Handle cycles, deduplicate events, invalidate stale answers and identify the revision behind every report. Preserve decisions until deletion.
- **Authorship.** Make suggestions inspectable and reversible. Keep simulated results clearly labelled. Preserve an exportable account of assistance and changes. A missing result, citation or approval stays visibly unresolved.

## 4. Repo baseline and gaps

Snapshot at `a8ee317`. See [progress](../progress.md) for the test history and [the P2 protocol](P2-TRUSTED-INGESTION.md) for evaluation scope.

| Asset | Verified or recorded state | Product implication |
|---|---|---|
| P0 integration | Combined provenance and shared-corpus work passed isolated graph checks, including concurrent writes and rejected claims. | Reuse ingestion safeguards. Project-level access control and durable private records still need verification. |
| P1 [guided example](../axion/app/demo/page.tsx) | Three checked papers, an experimental objection, a simulated outcome and a Markdown brief. Verified locally. | Reuse as a no-login example. No public deployment or observed student completion yet. |
| P2 [local review](../Review.cmd) | Single PDF, passage search, page pins, human decisions, saved notes and text brief. Native Windows picker and save checks remain open. | Reuse this flow for existing work. Multi-paper projects, beginner guidance and independent return are unproven. |
| P2 [unseen papers](../progress.md#p2--first-evaluation-on-previously-unseen-papers) | Targeted checks found 8/12 passages in the top five, 0/12 complete structured matches and 0/5 controlled number changes detected on one table. | Keep manual inspection and abstention. These diagnostics cannot estimate general accuracy. Use fresh papers for the next evaluation. |
| [Frozen corpus](../eval/Data/p2_frozen_papers.csv) and [verification](../utils/claim_verification.py) | 52 papers and 2,451 legacy claims. Only 77 claims passed the earlier replay. The [C1 audit](../reports/c1-day2b-audit-result.md) rejected mixed-provenance clusters as evaluation labels. | Keep the corpus immutable for evaluation. Users select their own sources. Use independently reviewed labels. |
| [Cost ledger](../utils/cost_ledger.py), [cache](../utils/llm_cache.py) and [routing](../llm.py) | Two-paper pilot completed 11 requests under $0.01. Full re-extraction and the 80% first-run savings target remain unproven. | Attribute spend by project, user and operation. Cap before dispatch. Keep paid processing disabled by default. |
| [Existing UI](../axion/app/page.tsx), [API](../api/main.py), [graph](../graph/neo4j_queries.py) and [coordinator](../agents/coordinator_v2.py) | Prototype views, corpus Q&A and candidate disagreements, gaps and experiments exist. | Introduce project scope, versioned records and review controls. Validate each automated judgement before relying on it. |

## 5. Delivery sequence

Build the full journey privately before inviting students or starting distribution. Exercise each phase with offline examples and regression tests. Run the student pilots when both a review and an experimental project can reach an editable paper, survive a correction and support a defence. Keep evidence quality, independent use and release checks open until measured.

**First-use standard.** Let someone uncover a consequential assumption before setup. In a real project, show the passage, the exact change, every linked conclusion that needs review and what can stay. A correction should save the work of retracing the argument by hand. Measure that advantage against the author's usual process once pilots begin.

| Phase | Deliverable | Exit evidence |
|---|---|---|
| **P0 · Integration** | Shared corpus protections and provenance. | Completed locally. Valid retries and concurrent writes deduplicated, rejected claims stayed out. |
| **P1 · Guided example** | Read-only investigation with a simulated update and export. | Accepted for progression. Local source and browser checks passed. Observe first-time use separately. |
| **P2 · Reliability and student pilots** | Run the [existing-work pilot](FIRST-USER-PILOT.md) and test the beginner entry below. Evaluate retrieval and extraction separately. | Record assistance, misses, decisions and next actions for each path. Fix observed blockers. Keep automatic verdicts disabled pending independent validation. |
| **P3 · Guided private workspace** | R1, selected-source R2, R9 and scoped R7. Start from either entry, save a question, inspect papers, record a decision and resume. | Pass the P3 walkthroughs below. Before hosting, prove isolation, deletion and budget stops. |
| **P4 · Discovery, learning and planning** | R3 and expanded R7/R9. Explain concepts, find relevant work, narrow the question and plan a review or experiment. | A beginner can explain the question, feasibility, search limits and first task in their own words. An experienced user can bypass guidance. |
| **P5 · Evidence and canvas** | R4 and R10. Connect evidence across papers, synthesise a review and investigate competing explanations. | Correct a misleading comparison once and see it reflected in the canvas, list and exported brief. Keep unsupported conclusions unresolved. |
| **P6 · Methods, execution and analysis** | R5. Track protocols, materials, results and analysis. Support data import and inspectable calculations. | Reproduce a summary from its inputs, show a negative result and distinguish planned analysis from later exploration. Complete a review without experimental records. |
| **P7 · Writing and publication preparation** | R8. Build a manuscript from the project, check citations, prepare submission materials and track revisions. | Export an editable manuscript and matching bibliography. Catch a seeded wrong citation, unsupported claim and omitted negative result. Preserve a supported control. |
| **P8 · Impact, defence and monitoring** | R6 and deeper R7/R8. Review new evidence, rehearse objections and revisit affected conclusions. | Pass both signature scenarios, including cyclic links and repeated updates. Every affected item appears once with an explanation. |
| **P9 · Public launch** | Public URL, anonymous example, authenticated workspace, onboarding, monitored processing and recovery. | Pass the release scorecard on a release candidate. Record limits, unresolved risks, approval and rollback target. |

### P2 validation after the private build and before public launch

- **Existing work.** Follow the three-student [pilot guide](FIRST-USER-PILOT.md). Aim for two students who locate evidence and explain a decision, including one material change. Record whether help was needed. Preserve valid decisions to keep a claim.
- **Starting from curiosity.** Use a paper walkthrough with three beginners who have no draft. Ask each person about their interest and deadline. Observe whether they can choose a feasible question, explain why it matters and name the next concrete task within five minutes. Record every hint and where they got stuck. A proposed first target is two of three without prompting.
- **Respond to failures.** If a student cannot start, simplify the opening questions. If they cannot find a known passage, fix retrieval. If evidence is easy to find but adds little, observe a real planning decision. Report the two groups separately. Small pilots guide design and cannot establish demand.

### P3 walkthroughs

1. **Empty project.** With inference off and no papers, save a topic, constraints, a working question and a chosen reading task. Reopen the project and explain why the task comes next. Change the question and recover the previous version.
2. **Active project.** Add two selected public papers, search and pin a passage, record a decision and export a brief. Return with a correction, compare it with the earlier decision and save a revision. An unsupported table remains open for manual review.
3. **Private projects.** Two accounts use the same public paper without duplicate extraction. Neither can discover the other's project, notes, searches, jobs, exports or cached answers. Deleting one project preserves the other's records. Verify a stopped job can resume safely.

**Scope boundary.** Prioritise one person's complete journey. Start with portable text, Markdown, BibTeX and CSV. Support private drafts and results only with appropriate controls. Defer real-time collaboration, full external editor sync, unrestricted private PDF ingestion, automated experiment execution and direct publisher submission. A submission-ready paper does not guarantee acceptance.

## 6. Release scorecard

These are proposed product targets. Record denominators, abandoned sessions, assistance and failures. The P2 observations above are baseline diagnostics.

| Gate | Evidence required before public V3 |
|---|---|
| Beginning a project | Observe five new beginners with their own topics. At least four independently save a feasible question and next task within five minutes and can explain their choice. Track whether they actually attempt it. |
| Ongoing research | Across ten real active projects, at least five complete an evidence review, three document a justified material change and three independently return with new evidence or results within 30 days. Count a decision once with before/after, rationale and evidence. Separate assisted and independent work. |
| Finishing a paper | Observe a real literature review and an experimental project reach manuscript export. Each author can trace a central conclusion to sources or results, explain a limitation and answer a challenge after reopening the project. Record where outside help was needed. |
| Productivity | Compare matched research tasks with each user's usual workflow. Report time to a defensible decision, help needed, rework and errors together. Withhold speed claims until measured. |
| Evidence quality | Every source-backed finding resolves to its version and passage. Independently review at least 100 held-out findings across at least ten papers for meaning, direction, numbers and scope. Require ≥95% correct and zero unresolved fabricated citations. Sample source material separately for missed evidence. Report recall, abstentions, table errors and selection method. |
| Judgement quality | Include conflicts, scope mismatches, complementary results and unknowns. Report errors by class. Keep unvalidated classifications provisional. Require majority confirmation before enabling contradiction alerts. |
| Cost and coverage | Reconcile all 52 papers, failures and zero-claim cases in an isolated, separately authorised evaluation. Require ≥98% sentence recall for any pre-filter. Compare matched cold runs and quality, separating retries and cache savings. If the 80% cost goal is missed, keep imports bounded pending a revised cost decision. |
| Safety and privacy | Test project isolation across API, graph, retrieval, jobs, caches and exports. Verify access revocation, deletion, adversarial document handling, rate limits, per-user and global spend caps. Block unpriced calls and stop processing when limits cannot be checked. |
| Reliability | Exercise browser journeys, API contracts, worker restarts, duplicate submissions, cross-process locking, content-hash migration, backup restore and rollback. Load-test reads and concurrent imports separately. Publish only tested limits. |

## 7. Operating decisions

- Develop with offline fixtures and isolated data. Leave the frozen graph untouched. Live model runs, external messages, pushes, merges and deployments require separate approval.
- Before a larger P2 evaluation, agree on labels, matched comparison protocol and budget. Keep the two-paper authorisation limited to the completed pilot.
- Before hosting P3, choose identity, retention and deletion policies and configure actual spend ceilings. Local walkthroughs can use fixtures and manual decisions.
- Before P9, review the scorecard, limitations, capacity, monitoring, deployment and rollback plan.

**Current sequence.** Finish evidence review and correction tracking, connect methods and results in P6, build manuscript preparation in P7 and extend correction tracking through the entire project in P8. Rehearse both journeys privately before the first external trial. Complete the student and release checks before public distribution. Record results and changes of direction in [progress.md](../progress.md).
