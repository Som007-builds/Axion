# P2 · Trusted ingestion

**Two-paper pilot approved and run separately.** See [progress](../progress.md) for results. Full re-extraction, independent human review and a matched cost comparison remain open.

## What the current reader can see

The [manifest](../eval/Data/p2_frozen_papers.csv) pins 52 distinct PDF digests to paper IDs from a read-only graph query. The two papers without linked claims are included. Eleven additional files in the PDF directory are outside this corpus.

| Offline plan | Planned requests | Complete parsed sentences in scope |
|---|---:|---:|
| Current reader, first 3,000 characters of each selected section | 244 | 3,318 / 30,140 (11.01%) |
| All sections, sentence-aligned windows up to 3,000 characters | 1,685 | 30,131 / 30,140 (99.97%) |

The current reader excludes 9,477 sentences by heading and another 17,345 by truncation. Nine sentences exceed the full-window limit. Both denominators include parsed fragments, references and other material that may contain no useful findings. **This measures text visibility. Claim recall and precision remain unknown.** The broader plan is an offline reference only.

The two zero-claim papers both have matching headings. The exact cause of the historical misses is unknown. In Wang et al. the current reader misses two passages already checked in P1. The sampling description is past the cutoff in EXPERIMENTS, and Table 2 appears under a parser-generated Method heading. Two additional windows recover those passages with section-relative offsets. This check uses known quotes and makes no claim about automatic extraction.

## Reproduce locally

From the repo root, choose a fresh directory under the ignored `data/db/` folder.

```powershell
.\venv\Scripts\python.exe -B -m scripts.p2_preflight --out data/db/p2-review-v1
```

The command reads local PDFs and writes a new directory. It has no provider or graph execution mode. It refuses to overwrite existing reviews. Missing, changed or unreadable papers block the plan. Keep the source text and reviewer identities local.

- `coverage.json` reconciles every paper, including failures.
- `full-text-windows.json` identifies candidate windows by paper, section, offsets and hashes.
- `pilot.json` contains nine reader requests and two known-evidence probes across the two historical misses.
- `review.jsonl` contains ten sampled sentences from each of ten papers. Keep `review-strata.json` separate until labels are locked.

## Proposed evaluation protocol

1. A reviewer reads each sentence in source context. Record the actual reviewer and one label per item. Use `finding` for a testable result of this paper, `other` for material without one, or `uncertain` for ambiguity. Note the reason for uncertainty. Preserve every source identifier. Record edits in a separate copy.
2. Report uncertain items and adjudicate them before a release decision. Count retained positives divided by all reviewed positives, broken down by source group. No positives means recall is undefined. This balanced, diagnostic sample deliberately includes the pilot papers. Keep an independent held-out set for the 98% recall gate. Do not train on it or treat source matches as human labels.
3. Separately review extracted claims against source context for meaning, direction, numbers and scope. Track unsupported claims, abstentions and rejection reasons. Include failures and zero-claim papers in reporting. Use the [PRD scorecard](AXION-V3-PRD.md#6-release-scorecard) for the release sample.

## Two-paper pilot protocol

Approval covered only `2203.11171` and `2605.23818v1`. The [one-use runner](../scripts/p2_pilot.py) pins the approved plan and tokenizer digests, checks source files and never writes to the project graph, embeddings, cache or ledger.

- One model, Groq `openai/gpt-oss-20b`. At most 11 attempts, 6,000 input tokens and 1,500 completion tokens each. At preflight the [model page](https://console.groq.com/docs/model/openai/gpt-oss-20b) listed $0.17 per million input tokens, $0.09 per million cached input tokens and $0.36 per million output tokens. The older $0.0099 maximum estimate is obsolete.
- Before dispatch, check prompt size locally, allow room for message framing and reserve $0.00156 against the **$0.01** cap. Replace the reservation with the charge from returned token counts before the next request. Stop on insufficient funds, missing usage or quota errors. No automatic retries or fallback providers.
- The local directory `data/db/p2-pilot-v1/` holds request reservations, returned text and usage, gated claims and the final summary. Existing output blocks another run. Treat another pilot or any 52-paper run as a separate decision.

## Historical cost check

The Step 1 report (`v2step1-full-20261122`) records $0.149933325 over 52 papers. Extraction cost $0.07243065 (48.31%) and experiment recommendations cost $0.064984725 (43.34%). Even free extraction leaves 51.69% of the old total. An 80% all-in cut requires total cost at or below $0.029986665 on equivalent work. Experiment generation alone exceeded that threshold.

Measure extraction and all-in costs separately. Repeat comparisons on identical paper versions, stages and accepted quality criteria. Report cold, warm, retry and excluded costs separately. Reprice both runs on one price basis. The old harness preserves its historical section order. Never resume an old run with a new parser or prompt. A cheaper workload with omitted stages is a product change, not a matched cost reduction.
