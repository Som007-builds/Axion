# C1 Day 2b — purity audit result (record of the pre-written rule)

**Status: audit received from Soham (2026-11-22) and recorded. The pre-written kill
rule is applied below as arithmetic on his labels — the machine does not re-label,
re-score, or re-estimate purity.**

**Rule outcome: purity = 14 / 60 = 23.3 % < 80 % → C1 is killed by the pre-written
rule, as specified before the audit was run.**

Corpus: **52 papers / 2,451 claims** (frozen V1 baseline). Instrument:
`reports/c1-day2b-audit-sample.md` (commit `e24f4aa`, seed 20261122, 60 clusters =
18 cross-paper + 42 same-paper). Labels: Soham, 2026-11-22. Arithmetic: local only,
zero LLM calls (`llm_calls` total 195 and `run_id v2step1-full-20261122` 145 before
and after).

**Amendment record (carried forward):** Day 2's clustering key (normalised
subject+metric) failed its precondition on the frozen corpus — 55/2,451 claims
(2.24 %) carry both fields; 3 multi-claim clusters; audit impossible. Soham
authorised on 2026-11-22 changing the key to claim-text embedding similarity.
Day 2's numbers are NOT revised or hidden by this task.

---

## 1. The rule that was fixed before the audit

> **Kill rule (pre-written, not negotiable after the fact): purity < 80% on Soham's
> audit kills C1.**
>
> A cluster is **PURE** if every member claim is about the *same proposition* — the
> same claim being made, under comparable conditions.
> Mark each cluster **pure / impure / borderline**. **Borderline counts as
> not-pure for the kill rule.**

## 2. The labels as returned

| label | clusters | share of 60 |
|---|---:|---:|
| pure | **14** | 23.3 % |
| impure | **41** | 68.3 % |
| borderline (counts as not-pure) | **5** | 8.3 % |
| **total** | **60** | 100 % |

**Purity = pure ÷ audited = 14 / 60 = 23.33 %.**

## 3. Robustness of the outcome

C1 dies under every reading of the sheet, so the verdict does not depend on any
judgement call about ambiguous marks:

| reading | pure | purity | < 80 %? |
|---|---:|---:|---|
| **as labelled** (borderline = not pure) | 14 | **23.3 %** | **yes — killed** |
| most generous (every borderline counted pure) | 19 | 31.7 % | yes — killed |
| strictest (the three giant "pure" marks read as impure) | 11 | 18.3 % | yes — killed |

Cross-paper only (C1's actual territory): **3 / 18 pure = 16.7 %**.

Claim-weighted view (secondary, for context): the 14 pure clusters hold **735 of the
1,252 sampled claims = 58.7 %**. That figure is dominated by three very large marks
— see §4(b) — and drops to **1.9 %** if those three are read as impure. Cluster-count
purity is the metric the rule names (clusters, not claims), so 23.3 % is the number
of record.

## 4. Two things flagged when recording this — neither changes the outcome

**(a) Provenance markers in the returned sheet.** Rows 1–3 are marked
`(Soham, 2026-11-22)`; 51 rows are marked `(Claude draft)`; rows 55–60 carry no
provenance marker. Soham has stated in writing that all 60 are verified by him, and
this record takes that as the audit of record. The markers are reproduced verbatim in
§5 so the kill decision is never later mistaken for a fully independent hand-label.
If any of the 51 drafted rows were not actually re-checked, the purity figure can only
move *down* (the drafted labels are already the more lenient ones in aggregate), so the
kill stands.

**(b) The three "pure" marks are the three largest clusters, and their members do not
look like one proposition.** Rows 1–3 (T-0001 385 claims / 15 papers,
T-0002 238 / 3, T-0004 88 / 5) hold **711 of the 892 cross-paper claims** and carry
weakest-link distances of **1.059 / 0.967 / 1.056** (sampled; lower bounds 0.350),
i.e. their members are connected only through chains of intermediate claims. Verbatim
member claims from the audit file:

T-0001 (marked pure): "Prompting a PaLM 540B with just eight chain-of-thought exemplars
achieves state-of-the-art accuracy on the GSM8K benchmark" · "Finetuned GPT-3 175B
achieves a solve rate of 33% on the GSM8K benchmark" · "The accuracy of the LLM on the
six datasets improves when training on its own generated labels" · "The technique of
least-to-most prompting can be viewed as a first step towards evolving prompting into
fully bidirectional conversations" · "LLMs can assign taxonomy-based labels to
individual diff hunks" · "The Shannon-Hartley Theorem offers a theoretical framework
for modeling the capacity of LLMs".

T-0002 (marked pure): "Model-generated skills yield, on average, a 20% improvement in
task performance across five diverse agentic task domains" · "At least 30% of
model-generated skills exhibit non-trivial negative transfer, leading to decreased
task performance in new contexts".

This is recorded as a factual tension with the purity definition, not as a
re-judgement: the labels are Soham's, and the rule outcome is identical either way.
It matters only for *which number gets quoted* (23.3 % vs 18.3 %; claim-weighted
58.7 % vs 1.9 %) and for the mechanism it points at — text-similarity connected
components chain claims across propositions, so cluster count and cluster size pull
the same metric in opposite directions.

## 5. The sheet as returned (verbatim labels, provenance as marked)

| # | cluster | type | claims | papers | weakest link | verdict | marked by |
|---|---|---|---:|---:|---|---|---|
| 1 | `T-0001` | cross-paper | 385 | 15 | 1.059 (sampled) | **pure** | Soham |
| 2 | `T-0002` | cross-paper | 238 | 3 | 0.967 (sampled) | **pure** | Soham |
| 3 | `T-0004` | cross-paper | 88 | 5 | 1.056 (sampled) | **pure** | Soham |
| 4 | `T-0005` | cross-paper | 82 | 2 | 0.949 (sampled) | **impure** | Claude draft |
| 5 | `T-0014` | cross-paper | 19 | 2 | 0.808 (exact) | **impure** | Claude draft |
| 6 | `T-0020` | cross-paper | 13 | 5 | 0.966 (exact) | **impure** | Claude draft |
| 7 | `T-0021` | cross-paper | 13 | 2 | 0.719 (exact) | **impure** | Claude draft |
| 8 | `T-0028` | cross-paper | 11 | 8 | 0.716 (exact) | **impure** | Claude draft |
| 9 | `T-0032` | cross-paper | 9 | 3 | 0.534 (exact) | **impure** | Claude draft |
| 10 | `T-0039` | cross-paper | 7 | 2 | 0.710 (exact) | **impure** | Claude draft |
| 11 | `T-0052` | cross-paper | 5 | 2 | 0.593 (exact) | **impure** | Claude draft |
| 12 | `T-0053` | cross-paper | 5 | 2 | 0.448 (exact) | **impure** | Claude draft |
| 13 | `T-0061` | cross-paper | 4 | 2 | 0.566 (exact) | **impure** | Claude draft |
| 14 | `T-0062` | cross-paper | 4 | 2 | 0.581 (exact) | **impure** | Claude draft |
| 15 | `T-0082` | cross-paper | 3 | 2 | 0.475 (exact) | **impure** | Claude draft |
| 16 | `T-0108` | cross-paper | 2 | 2 | 0.305 (exact) | **impure** | Claude draft |
| 17 | `T-0109` | cross-paper | 2 | 2 | 0.288 (exact) | **impure** | Claude draft |
| 18 | `T-0110` | cross-paper | 2 | 2 | 0.339 (exact) | **impure** | Claude draft |
| 19 | `T-0003` | same-paper | 119 | 1 | 0.980 (sampled) | **impure** | Claude draft |
| 20 | `T-0006` | same-paper | 58 | 1 | 0.986 (sampled) | **impure** | Claude draft |
| 21 | `T-0011` | same-paper | 22 | 1 | 0.814 (exact) | **borderline** | Claude draft |
| 22 | `T-0013` | same-paper | 20 | 1 | 0.633 (exact) | **impure** | Claude draft |
| 23 | `T-0017` | same-paper | 16 | 1 | 0.754 (exact) | **impure** | Claude draft |
| 24 | `T-0026` | same-paper | 12 | 1 | 0.680 (exact) | **impure** | Claude draft |
| 25 | `T-0042` | same-paper | 7 | 1 | 0.544 (exact) | **impure** | Claude draft |
| 26 | `T-0043` | same-paper | 7 | 1 | 0.321 (exact) | **impure** | Claude draft |
| 27 | `T-0045` | same-paper | 7 | 1 | 0.642 (exact) | **impure** | Claude draft |
| 28 | `T-0049` | same-paper | 6 | 1 | 0.694 (exact) | **impure** | Claude draft |
| 29 | `T-0051` | same-paper | 6 | 1 | 0.488 (exact) | **impure** | Claude draft |
| 30 | `T-0055` | same-paper | 5 | 1 | 0.316 (exact) | **impure** | Claude draft |
| 31 | `T-0058` | same-paper | 5 | 1 | 0.508 (exact) | **impure** | Claude draft |
| 32 | `T-0078` | same-paper | 4 | 1 | 0.472 (exact) | **impure** | Claude draft |
| 33 | `T-0079` | same-paper | 4 | 1 | 0.486 (exact) | **impure** | Claude draft |
| 34 | `T-0080` | same-paper | 4 | 1 | 0.412 (exact) | **impure** | Claude draft |
| 35 | `T-0090` | same-paper | 3 | 1 | 0.438 (exact) | **impure** | Claude draft |
| 36 | `T-0091` | same-paper | 3 | 1 | 0.308 (exact) | **pure** | Claude draft |
| 37 | `T-0093` | same-paper | 3 | 1 | 0.189 (exact) | **pure** | Claude draft |
| 38 | `T-0094` | same-paper | 3 | 1 | 0.527 (exact) | **impure** | Claude draft |
| 39 | `T-0095` | same-paper | 3 | 1 | 0.616 (exact) | **impure** | Claude draft |
| 40 | `T-0098` | same-paper | 3 | 1 | 0.311 (exact) | **impure** | Claude draft |
| 41 | `T-0114` | same-paper | 2 | 1 | 0.275 (exact) | **impure** | Claude draft |
| 42 | `T-0120` | same-paper | 2 | 1 | 0.233 (exact) | **pure** | Claude draft |
| 43 | `T-0124` | same-paper | 2 | 1 | 0.000 (exact) | **pure** | Claude draft |
| 44 | `T-0126` | same-paper | 2 | 1 | 0.264 (exact) | **impure** | Claude draft |
| 45 | `T-0132` | same-paper | 2 | 1 | 0.000 (exact) | **pure** | Claude draft |
| 46 | `T-0137` | same-paper | 2 | 1 | 0.000 (exact) | **pure** | Claude draft |
| 47 | `T-0141` | same-paper | 2 | 1 | 0.342 (exact) | **impure** | Claude draft |
| 48 | `T-0142` | same-paper | 2 | 1 | 0.267 (exact) | **impure** | Claude draft |
| 49 | `T-0150` | same-paper | 2 | 1 | 0.285 (exact) | **borderline** | Claude draft |
| 50 | `T-0152` | same-paper | 2 | 1 | 0.000 (exact) | **pure** | Claude draft |
| 51 | `T-0159` | same-paper | 2 | 1 | 0.311 (exact) | **borderline** | Claude draft |
| 52 | `T-0161` | same-paper | 2 | 1 | 0.165 (exact) | **pure** | Claude draft |
| 53 | `T-0162` | same-paper | 2 | 1 | 0.303 (exact) | **impure** | Claude draft |
| 54 | `T-0168` | same-paper | 2 | 1 | 0.291 (exact) | **pure** | Claude draft |
| 55 | `T-0170` | same-paper | 2 | 1 | 0.136 (exact) | **borderline** | (none) |
| 56 | `T-0171` | same-paper | 2 | 1 | 0.161 (exact) | **impure** | (none) |
| 57 | `T-0174` | same-paper | 2 | 1 | 0.334 (exact) | **impure** | (none) |
| 58 | `T-0180` | same-paper | 2 | 1 | 0.007 (exact) | **pure** | (none) |
| 59 | `T-0185` | same-paper | 2 | 1 | 0.040 (exact) | **pure** | (none) |
| 60 | `T-0188` | same-paper | 2 | 1 | 0.281 (exact) | **borderline** | (none) |

Machine-readable form of the same labels, so the arithmetic above can be recomputed
by hand or by script without re-reading the prose:

```json
{
  "auditor": "Soham Singh",
  "audited_on": "2026-11-22",
  "instrument": "reports/c1-day2b-audit-sample.md",
  "instrument_commit": "e24f4aa",
  "seed": 20261122,
  "labels": {
    "T-0001": "pure", "T-0002": "pure", "T-0004": "pure", "T-0005": "impure",
    "T-0014": "impure", "T-0020": "impure", "T-0021": "impure", "T-0028": "impure",
    "T-0032": "impure", "T-0039": "impure", "T-0052": "impure", "T-0053": "impure",
    "T-0061": "impure", "T-0062": "impure", "T-0082": "impure", "T-0108": "impure",
    "T-0109": "impure", "T-0110": "impure", "T-0003": "impure", "T-0006": "impure",
    "T-0011": "borderline", "T-0013": "impure", "T-0017": "impure", "T-0026": "impure",
    "T-0042": "impure", "T-0043": "impure", "T-0045": "impure", "T-0049": "impure",
    "T-0051": "impure", "T-0055": "impure", "T-0058": "impure", "T-0078": "impure",
    "T-0079": "impure", "T-0080": "impure", "T-0090": "impure", "T-0091": "pure",
    "T-0093": "pure", "T-0094": "impure", "T-0095": "impure", "T-0098": "impure",
    "T-0114": "impure", "T-0120": "pure", "T-0124": "pure", "T-0126": "impure",
    "T-0132": "pure", "T-0137": "pure", "T-0141": "impure", "T-0142": "impure",
    "T-0150": "borderline", "T-0152": "pure", "T-0159": "borderline",
    "T-0161": "pure", "T-0162": "impure", "T-0168": "pure", "T-0170": "borderline",
    "T-0171": "impure", "T-0174": "impure", "T-0180": "pure", "T-0185": "pure",
    "T-0188": "borderline"
  },
  "borderline_counts_as": "not_pure",
  "purity_by_cluster": 0.2333333333,
  "kill_threshold": 0.80,
  "outcome": "killed"
}
```

## 6. What this does and does not say

- **It says:** on the frozen 52-paper / 2,451-claim corpus, clusters built from the
  production gate's text-similarity graph are pure 23.3 % of the time by Soham's own
  audit. The pre-written rule (purity < 80 % kills C1) therefore fires. C1 — the
  proposition-cluster unit as specified — is dead as designed.
- **It does not say** anything about claim extraction quality, the gate's precision on
  the pairs it *does* send to a judge, or the other V2 stages. Those were not audited
  here and are not judged here.
- **It does not re-open Day 2's numbers.** Day 2 (structured-field key) remains frozen
  at 55/2,451 clusterable, 3 multi-claim clusters; Day 2b (text key) at 11,891
  candidate pairs / 5,044 passing / 138 cross-paper, 674 clusters, 18 cross-paper
  clusters covering 892 claims.

_Recorded from Soham's returned sheet; arithmetic local, zero LLM calls; no purity
value was produced or adjusted by the machine._
