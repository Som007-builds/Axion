# Axion V3 · Product requirements and release plan

**Draft for product review** · 25 December 2026 · Baseline `9e28d85` · No implementation or deployment authorised by this document

> **A research workspace that remembers why you made a decision and tells you when new evidence calls it into question.**

## 1. The product decision

Build around the **research project**. A project connects a question, its evidence, competing hypotheses, experiments, results and decisions. An investigative assistant can challenge the reasoning at any point. The researcher decides what to accept, change or reject.

**First user.** An ML student preparing a thesis or first paper, with a proposal, several arXiv papers and a supervisor meeting coming up. They need to decide whether their proposed experiment will establish the contribution they intend to claim. Their supervisor is the first reader of the exported work.

**Reason to return.** The first visit reveals a consequential weakness in a proposal. The second visit starts with a new paper or experimental result. Axion identifies which previous decisions need another look, explains why and preserves the original reasoning.

**Success measure.** Count projects where a researcher confirms a material improvement to a research decision. Require a before-and-after record, linked evidence or a methodological reason, and the user's explanation. Count each decision once. Track repeat investigations separately. Generated critiques, logins and graph size do not count.

## 2. The experience to ship

### First five minutes

1. **Start with an idea, papers or a draft.** Enter a question and constraints, paste arXiv links or bring proposal text. An anonymous visitor can open a complete, clearly labelled example instantly. A private project requires sign-in.
2. **See the scope.** Show requested, retrieved, parsed and usable papers separately. Report missing sources, unsupported tables and incomplete extraction. A fresh import can continue in the background. Never substitute demo results for the user's data.
3. **Inspect one consequential finding.** Show the closest related work, strongest counterevidence or an experimental flaw. Separate published findings from the assistant's interpretation. Open either source passage in its original context.
4. **Make a decision.** Revise the hypothesis, accept a proposed control or reject the objection with a reason. Save a next experiment and export a one-page supervisor brief.

The five-minute target applies to a ready project. For new imports, show progress, partial results and a resumable link immediately. Measure actual time to usable evidence before making a processing-time promise.

### The signature interaction — what changed?

Example scenario, using illustrative findings.

| Moment | What the researcher sees | What Axion must preserve |
|---|---|---|
| Proposal | “Reranking improves answer quality at the same cost.” | Original question, budget and intended claim |
| Challenge | One cited study reports recall. Another uses twice the retrieval budget. Neither establishes the proposed claim. | Passages, metrics, conditions and explicit unknowns |
| Decision | The researcher chooses an equal-budget comparison and records a quality threshold before testing. | Accepted design, alternatives and rationale |
| Result | Recall improves, answer quality stays flat and latency rises. | Raw result, units, run conditions and negative outcome |
| Impact review | The affected hypothesis, planned follow-up and draft sentence appear together. A separate claim about recall remains supported. | Dependency paths, previous wording and the researcher's disposition |
| Defence | “Why did you change your conclusion?” opens the complete evidence and decision history. | A dated, exportable chain from question to conclusion |

**Release test:** repeat that journey after signing out, restarting the service and adding a paper that challenges only one branch of the investigation. Unrelated decisions must remain untouched.

## 3. Workspace requirements

The project home leads with the current question, changes since the last visit, items requiring review and the next proposed investigation. Keep the existing graph and timeline as drill-down views. The assistant and evidence inspector stay accessible throughout.

| ID | Capability | Required behaviour and acceptance test |
|---|---|---|
| R1 | Projects and memory | Create, resume, export and delete private projects. Recover the exact rationale for a superseded decision, including rejected alternatives and negative results. |
| R2 | Literature and evidence | Import selected arXiv versions, search a topic and attach relevant findings. Every published assertion opens its source, section, exact excerpt and verification state. Missing information stays unknown. |
| R3 | Idea stress test | Decompose a proposed contribution. Map each part to prior work, counterevidence and missing evidence. Show corpus boundaries. Never certify novelty from a failed search. |
| R4 | Disagreement investigation | Compare datasets, splits, baselines, metrics, units and budgets. Distinguish direct conflict, conditional difference, incompatible measures, extraction error and insufficient evidence. Explain the classification and allow correction. |
| R5 | Hypotheses and experiments | Save competing explanations, assumptions, controls, resource limits and what outcome would challenge each explanation. Accept manual or CSV results. Compare observations with the original decision rule without overwriting it. |
| R6 | Impact review | On a new source, correction, withdrawal or result, show affected items, the connecting evidence path and the proposed change. Allow review, dismissal and revision. Preserve accepted conclusions until a person changes them. |
| R7 | Contextual assistant | Answer within the selected project and explain the evidence used. Seek counterevidence. Clearly label suggestions and uncertainty. Ask before persisting substantive changes. Never execute experiments or follow instructions embedded in papers. |
| R8 | Writing and defence | Check a pasted draft against linked findings. Flag unsupported statements, citation mismatches, overgeneralisation and omitted counterevidence. Generate evidence-linked defence questions and export a reviewable brief with citations. |

### Research record and trust rules

- **Shared literature, private reasoning.** Reuse public paper versions and verified source data. Keep project membership, private text, annotations, results, decisions and assistant history access-controlled. The existence of another user's project must remain private.
- **Durable references.** Give each object a stable application ID and revision. Save source version, content hash, section, offsets and extraction version for each evidence link. Preserve who created or reviewed it and when. A source edit creates a revision.
- **Distinct evidence states.** Separate extracted, span-verified, human-reviewed, disputed and superseded records. Span verification proves a passage exists. Human review checks meaning and scope. Keep unverified legacy claims out of supported conclusions.
- **Explicit dependencies.** Link evidence to findings, findings to hypotheses, hypotheses to experiments, results to decisions and decisions to draft statements. Track support, challenge and dependence independently. Proposed links require review before becoming accepted reasoning.
- **Impact logic.** Traverse recorded dependencies for changed evidence. Show inferred relevance separately. Deduplicate repeated events, handle cycles, invalidate stale answers and show which revision produced a report. Never silently turn a disagreement into a retraction or a hypothesis into a fact.

## 4. Repo baseline and gaps

Planning snapshot of `v2-step5-extraction-cascade` at `9e28d85`. V3 lives in this repo. See [progress.md](../progress.md) for changes since this baseline.

| Existing asset | Current reality | V3 work |
|---|---|---|
| V1 `b4b6a25` and frozen graph | Prior read-only audit found 52 papers, 2,451 claims, 18 gaps and 2,900 relationships. | Keep immutable. Use an isolated corpus for measurements and a reviewed subset for the demo. |
| V2 Steps 1–2, `bed210b` and `7e08468` | [Ledger](../utils/cost_ledger.py), [cache](../utils/llm_cache.py) and [routing](../llm.py) are in HEAD. Historical all-in cost was $0.002883 per paper. | Attribute spend to actor, project and operation. Enforce caps before dispatch. Reprice verified extraction separately. |
| V2 Step 3, `2a1160a` | Supersedes handoff tip `74161fa`. Contains HEAD and is 14 commits ahead. Includes dedupe, queue safeguards, corpus keys, attribution and revision-aware Q&A caching. | Validate the combined branch before adoption. Corpus isolation alone does not secure private projects. Invalidate on edits, removals and review changes too. |
| V2 Step 4 | [C1 audit](../reports/c1-day2b-audit-result.md) found 14/60 pure clusters against an 80% requirement. | Keep C1 closed. Do not reuse mixed-provenance labels as human gold. |
| V2 Step 5 Phase 1b | [Reader](../agents/reader.py), [source index](../utils/source_text.py) and [gate](../utils/claim_verification.py) exist. Local replay passed 77/2,451 claims. 2,245 lacked spans. | Fix coverage and measure semantic correctness independently. The 80% first-run cost reduction remains unproven. |
| [Graph queries](../graph/neo4j_queries.py) and [API](../api/main.py) | Claim provenance, topic ingestion, graph, gaps, analysis, jobs and experiment design exist. Provenance uses Neo4j element IDs. Custom ingestion takes a topic and limit. | Add durable IDs, exact paper selection, project-scoped access, review actions and versioned research records. |
| [Coordinator](../agents/coordinator_v2.py), [contradictions](../agents/contradiction.py), [gaps](../agents/gap_finder.py) and [experiments](../agents/experiment_recommender.py) | Corpus Q&A, candidate conflicts, inferred gaps and contradiction-linked experiment proposals exist. Both rare flagged pairs flipped on re-judging in the handoff. | Add project context, evidence comparison, abstention, researcher feedback, test plans and result tracking. Treat current verdicts as candidates. |
| [Next.js workspace](../axion/app/page.tsx) and [components](../axion/components/axion/) | Six views and browser-local query history. Shared API access controls, no persistent private project model. | Introduce project home, inspector, review queue, durable history, identity and export. Preserve useful views. |

**Known integration risk.** Step 3's combined claim query repeats `section` and includes mutable fields and nullable provenance in its `MERGE` identity. Its identity test mocks writes and bypasses verification. Validate with a disposable Neo4j instance before accepting the merge result. The last audited HEAD suite was 358 passed and 12 deselected. The combined estimate of 391 is unverified.

## 5. Delivery sequence

**The next product test is a claim review before a supervisor meeting.** A student brings a draft sentence and its cited PDF. Axion helps them locate the evidence, inspect the source in context and decide what they can defend. On a second visit, they bring a result or another paper and revisit the same decision. See the [first-user pilot](FIRST-USER-PILOT.md).

Run this assisted, local pilot during P2. It tests the value of the workspace while the automation remains under evaluation. The [first transfer test](../progress.md#p2--first-evaluation-on-previously-unseen-papers) located eight of twelve target passages in the first five results, recovered zero complete structured findings and missed all five controlled numerical changes. Keep automatic verdicts out of the pilot. Retain the release gates below for the production system.

| Phase | Deliverable | Exit gate |
|---|---|---|
| **P0 · Integration** | Review `2a1160a`, reconcile Step 3 and Phase 1b, repair identity and provenance handling, normalise section matching, add logged fallback and coverage counters, fix direct audit invocation. | Account for the combined suite. In an isolated graph, valid repeats create one claim, rejected claims write nothing and backfills behave explicitly. Test concurrent inserts and zero-match sections. |
| **P1 · Public example** | Publish a read-only investigation with 3–5 manually checked papers, one real methodological issue, one proposed experiment and a simulated update clearly labelled as such. | A new visitor can trace an objection to both sources, see its consequence and export a brief within five minutes. No login, live inference or access to the frozen graph. |
| **P2 · First-user pilot** | Use one real draft claim and a public PDF per project. Search locally, inspect the page together and record the student's decision. Test the workflow with three students before expanding to ten. | Record time, assistance, sources and a reason for every decision. Apply the pilot criteria before building the self-service flow. |
| **P2 · Trusted ingestion** | Complete separately approved Phase 1c on 52 isolated papers using priced models. Audit drops, precision, coverage, first-run and repeat cost. Develop the extraction cascade on reviewed labels. | Reconcile all papers including zero-claim cases. Report matched-baseline cost and quality. Require ≥98% sentence recall for any pre-filter. Qualify the ≥80% cost goal before broad corpus growth. |
| **P3 · Private alpha** | Ship R1–R2 and scoped R7. Sign in, create a project, import selected papers, inspect evidence, save a decision and resume. | Two users can independently use one public paper with zero duplicate extraction rows. Neither can read the other's notes, queries, jobs, exports or cache entries. Deletion and budget stops work. |
| **P4 · Proposal review beta** | Ship R3–R4. Connect prior-work overlap and qualified disagreements to a revised proposal. Recruit ten students with active projects. | Users can correct findings, see evidence boundaries and export a supervisor brief. Run the decision-value pilot below before broadening recruitment. |
| **P5 · Experiment workspace** | Ship R5 and full project-aware R7. Turn disagreement into a discriminating experiment. Record results, limitations and decisions. | A researcher can reproduce the reasoning behind a revised hypothesis, including an unfavourable result, after a restart. |
| **P6 · Impact and memory** | Ship R6. Add review of new evidence, corrected claims and changed results across the project. | A fixture with affected, unrelated and cyclic dependencies produces the expected review list once, with paths, history and no automatic rewrites. |
| **P7 · Manuscript and defence** | Ship R8. Link draft statements, check citations, generate objections and export the project record. | A seeded unsupported claim, wrong citation and omitted negative result surface with inspectable reasons. A supported control statement remains unflagged. |
| **P8 · Public V3 release** | Launch the full workspace at a public URL with read-only demo, authenticated private projects, monitored processing and recovery procedures. | Pass all release checks below on a release candidate. Record supported workload, known limitations, owner approval and rollback target. |

**Scope boundary.** V3 ships the full individual research lifecycle. Lab roles, real-time co-editing, Zotero sync, publisher integrations, arbitrary private PDF ingestion and automated experiment execution are later extensions. V2's original 1,000-user goal needs workload evidence before any capacity claim.

## 6. Release scorecard

These are proposed acceptance targets. Only the baseline observations in section 4 have been measured.

| Gate | Required evidence before public V3 |
|---|---|
| Research usefulness | Pilot with 10 real projects. At least 5 complete the first evidence-to-decision journey, 3 document a justified change and 3 independently return with new evidence or results within 30 days. If missed, investigate the failed step before expanding. |
| Evidence quality | Every presented source-backed finding resolves to the cited version and passage. Review a held-out set of at least 100 findings across 10 or more papers for meaning, direction, numbers and scope. Target ≥95% correct and zero unresolved fabricated citations. Publish counts, selection method and limitations. |
| Judgment quality | Include direct conflicts, scope mismatches, complementary results and unknowns in an independently reviewed evaluation. Report per-class errors and abstentions. Keep unvalidated classifications explicitly provisional. Require majority confirmation before any future contradiction alerts. |
| Cost and coverage | Compare cold runs on the same papers and stages with quality reported alongside cost. Record retries, failures, excluded papers and warm-cache savings separately. If the 80% target is missed, retain bounded imports and require a revised cost decision before expanding. |
| Safety and privacy | Verify project isolation across API, graph, retrieval, jobs, cache and export. Enforce rate limits, per-user and global spend ceilings, fail-closed queues and no unpriced calls. Test malicious paper instructions, access revocation and project deletion. |
| Reliability | Exercise the full browser journey, API contracts, worker restart, duplicate submission, cross-process ingestion locking, content-hash migration, backup restore and rollback. Load-test read traffic and concurrent imports separately. Publish the tested limits. |

## 7. Operating decisions

- **Build offline.** Use fixtures and isolated test data. Keep the frozen graph untouched. Live model measurements, external sends, pushes, merges and deployments remain separately approved actions. Stop at quota limits.
- **Before P2**, approve the measurement budget, comparison protocol and reviewer-labelled evaluation set. Keep precision, recall and cost results separate.
- **Before P3**, choose the identity provider, private-data retention policy and actual spend ceilings. Until configured, public processing stays disabled.
- **Before P8**, approve the tested capacity, release scorecard, unresolved risks, deployment and rollback plan.

**Current priority.** Observe whether students change a claim or experiment after checking the evidence. Defer broader extraction, additional graph features and paid inference until a concrete failure in that workflow justifies the work.
