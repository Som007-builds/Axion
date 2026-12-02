# C1 Day 2 — purity audit sample (preparation only)

Corpus: **52 papers / 2,451 claims** (frozen V1 baseline, read-only from the local Neo4j graph).
Generated: 2026-11-22T14:17:46+00:00 · script: `scripts/c1_clusters.py` · seed: **20261122** · clusters in sample: **3** (2 dispute candidates, 1 settled multi-claim, 0 settled singletons)

## Purity definition (the thing you are judging)

> A cluster is **PURE** if every member claim is about the *same proposition* — same subject, same metric, comparable conditions.
>
> Mark each cluster **pure** / **impure** / **borderline**. Borderline counts as not-pure for the kill rule.

**Kill rule (pre-written, not negotiable after the fact):** purity < 80% on the human audit kills C1.

Nothing in this file is labelled or estimated by the machine. Grouping is normalised-string + local MiniLM only; polarity comes from the claim's stored `direction` field. No LLM was called to build it.

## !! This sample is short — read this before marking

A 60-cluster sample was requested. Only **3** clusters could be drawn, because the frozen corpus does not contain enough multi-claim clusters:

- claims with a usable subject *and* metric: **55 of 2,451** (2.24%)
- clusters with ≥ 2 claims: **3** (2 dispute candidates + 1 settled)
- clusters with exactly 1 claim (singletons): **46 of 49** (93.9% of all clusters)
- shortfall: **57** clusters could not be filled.

Singletons are deliberately **not** used to pad this sample: a one-claim cluster cannot be impure, so padding would inflate the audited purity figure and corrupt the <80% kill rule. Every cluster in the corpus is still listed in the appendix below, so nothing is hidden.

Statistically, 3 auditable cluster(s) cannot resolve an 80% threshold: each cluster is worth 33.3 purity points, so this file cannot decide C1 no matter how the markings land. That is a statement about sample size (this corpus's structured fields), not an estimate of purity.

## How the sample was chosen

- Seed: `20261122` (fixed, recorded; `random.Random(seed)`).
- Step 1: all 2 dispute candidates, ordered by size then cluster id, capped at 30 → **2** taken.
- Step 2: settled multi-claim clusters (1 available) sampled with the seed → **1** taken.
- Step 3: settled singletons → **0** taken.

## Marking sheet

| # | cluster | subject | metric | claims | polarity split | dispute? | verdict |
|---|---|---|---|---|---|---|---|
| 1 | `C1-0001` | PKTP method | gain in pass@k | 5 | increase=5 | yes |  |
| 2 | `C1-0003` | ReToken | recall@1 (%) | 2 | increase=2 | yes |  |
| 3 | `C1-0002` | PhiZero | performance | 2 | increase=2 | no |  |

_Verdict column intentionally empty: pure / impure / borderline is Soham's call._

---

### 1. `C1-0001` — PKTP method · gain in pass@k

- **Subject (raw / normalised):** `PKTP method` / `pktp method`
- **Metric (raw / normalised):** `gain in pass@k` / `gain in pass k`
- **Claims:** 5 · **papers:** 1
- **Polarity split:** increase=5
- **Dispute candidate:** YES — value_conflict:10_pairs

| # | paper_id | direction | polarity | value | section | claim |
|---|---|---|---|---|---|---|
| 1 | `2610.31667v1` | `increases` | increase | 32 | Results | The PKTP method yields a positive gain in pass@k over random pruning for all evaluated models when the pool size N is 32. |
| 2 | `2610.31667v1` | `increases` | increase | 48 | Results | The PKTP method also achieves a positive gain in pass@k over random pruning for all evaluated models when the pool size N is 48. |
| 3 | `2610.31667v1` | `increases` | increase | 64 | Results | For pool size N = 64, the PKTP method shows a positive gain in pass@k over random pruning for all evaluated models. |
| 4 | `2610.31667v1` | `increases` | increase | 80 | Results | The PKTP method maintains a positive gain in pass@k over random pruning when the pool size N is 80. |
| 5 | `2610.31667v1` | `increases` | increase | 96 | Results | For pool size N = 96, the PKTP method continues to yield a positive gain in pass@k over random pruning across all evaluated models. |

Value disagreements inside the cluster (claimed magnitudes differ by > 10% relative):

_Review hints only. A number in a claim can be a condition parameter (pool size, batch size, year) rather than a result magnitude, so the extractor deliberately over-flags; whether this is a real disagreement is part of the audit._

- `4:17c98ca7-7e93-4774-b196-eeeb427c5537:2461` (2610.31667v1) says 32 vs `4:17c98ca7-7e93-4774-b196-eeeb427c5537:2465` (2610.31667v1) says 96 — gap 66.7%
- `4:17c98ca7-7e93-4774-b196-eeeb427c5537:2461` (2610.31667v1) says 32 vs `4:17c98ca7-7e93-4774-b196-eeeb427c5537:2464` (2610.31667v1) says 80 — gap 60.0%
- `4:17c98ca7-7e93-4774-b196-eeeb427c5537:2461` (2610.31667v1) says 32 vs `4:17c98ca7-7e93-4774-b196-eeeb427c5537:2463` (2610.31667v1) says 64 — gap 50.0%
- `4:17c98ca7-7e93-4774-b196-eeeb427c5537:2462` (2610.31667v1) says 48 vs `4:17c98ca7-7e93-4774-b196-eeeb427c5537:2465` (2610.31667v1) says 96 — gap 50.0%
- `4:17c98ca7-7e93-4774-b196-eeeb427c5537:2462` (2610.31667v1) says 48 vs `4:17c98ca7-7e93-4774-b196-eeeb427c5537:2464` (2610.31667v1) says 80 — gap 40.0%

---

### 2. `C1-0003` — ReToken · recall@1 (%)

- **Subject (raw / normalised):** `ReToken` / `retoken`
- **Metric (raw / normalised):** `recall@1 (%)` / `recall 1`
- **Claims:** 2 · **papers:** 1
- **Polarity split:** increase=2
- **Dispute candidate:** YES — value_conflict:1_pairs

| # | paper_id | direction | polarity | value | section | claim |
|---|---|---|---|---|---|---|
| 1 | `2607.28627v1` | `increases` | increase | 3 | Abstract | ReToken achieves more than 3x recall in the last layer on QAEgo4DTest-MC. |
| 2 | `2607.28627v1` | `increases` | increase | -1 | Abstract | The top-1 retrieved frame falls within the ground-truth time window on average 8.5% of the time using ReToken. |

Value disagreements inside the cluster (claimed magnitudes differ by > 10% relative):

_Review hints only. A number in a claim can be a condition parameter (pool size, batch size, year) rather than a result magnitude, so the extractor deliberately over-flags; whether this is a real disagreement is part of the audit._

- `4:17c98ca7-7e93-4774-b196-eeeb427c5537:2345` (2607.28627v1) says 3 vs `4:17c98ca7-7e93-4774-b196-eeeb427c5537:2347` (2607.28627v1) says -1 — gap 133.3%

---

### 3. `C1-0002` — PhiZero · performance

- **Subject (raw / normalised):** `PhiZero` / `phizero`
- **Metric (raw / normalised):** `performance` / `performance`
- **Claims:** 2 · **papers:** 1
- **Polarity split:** increase=2
- **Dispute candidate:** no (single polarity)

| # | paper_id | direction | polarity | value | section | claim |
|---|---|---|---|---|---|---|
| 1 | `2607.28624v1` | `increases` | increase | — | preamble | PhiZero outperforms the previous state-of-the-art model on physically realistic video generation. |
| 2 | `2607.28624v1` | `increases` | increase | — | preamble | PhiZero is shown to achieve state-of-the-art performance in Physically Realistic Video Generation, Image-to-World Exploration, and fine-grained world simulation. |

---

## Appendix — all 49 clusters in the corpus

**Not merged on purpose:** 1 of 26 same-metric subject-label pairs is a near-duplicate at cosine ≥ 0.90 (max 0.917) — e.g. `os shepherd 9b and 35b` ↔ `os shepherd 9b and 35b models` (0.917). The brief authorises merging only *metric* spellings under an identical subject, so these stay separate clusters here. Merging them would raise the multi-claim count; that is a decision, not a cleanup, so it is left visible.

Listed for completeness (the sample above is the auditable subset). `sampled` = the cluster is marked above; `dispute` = DISPUTE CANDIDATE for C1 purposes.

| cluster | subject | metric | claims | papers | polarity split | dispute | sampled |
|---|---|---|---|---|---|---|---|
| `C1-0001` | PKTP method | gain in pass@k | 5 | 1 | increase=5 | yes | yes |
| `C1-0002` | PhiZero | performance | 2 | 1 | increase=2 | no | yes |
| `C1-0003` | ReToken | recall@1 (%) | 2 | 1 | increase=2 | yes | yes |
| `C1-0004` | 10K-hour unlabeled video dataset | hours of video | 1 | 1 | increase=1 | no |  |
| `C1-0005` | action-conditioned robotics world model | accuracy | 1 | 1 | increase=1 | no |  |
| `C1-0006` | Assisted statements that are false | adoption rate | 1 | 1 | no_effect=1 | no |  |
| `C1-0007` | Attention Retrieval | recall@1 (%) | 1 | 1 | decrease=1 | no |  |
| `C1-0008` | Chat transcript turns | percentage of turns | 1 | 1 | no_effect=1 | no |  |
| `C1-0009` | Chimera | degradation in FID | 1 | 1 | decrease=1 | no |  |
| `C1-0010` | complete Chimera system | compute efficiency | 1 | 1 | increase=1 | no |  |
| `C1-0011` | compute-optimal allocation | allocation | 1 | 1 | increase=1 | no |  |
| `C1-0012` | compute-optimal image pretraining | allocation | 1 | 1 | unknown=1 | no |  |
| `C1-0013` | datasets listed in Table 10 | hours of video | 1 | 1 | increase=1 | no |  |
| `C1-0014` | dense backbone | compute efficiency | 1 | 1 | increase=1 | no |  |
| `C1-0015` | Human participants in the experiment | quiz score | 1 | 1 | decrease=1 | no |  |
| `C1-0016` | models | training | 1 | 1 | decrease=1 | no |  |
| `C1-0017` | OS-Shepherd (9B and 35B) | accuracy | 1 | 1 | unknown=1 | no |  |
| `C1-0018` | OS-Shepherd (9B and 35B) models | accuracy | 1 | 1 | unknown=1 | no |  |
| `C1-0019` | OS-Shepherd (9B and 35B) models | cost | 1 | 1 | decrease=1 | no |  |
| `C1-0020` | Participants’ confidence discrimination | AUROC | 1 | 1 | decrease=1 | no |  |
| `C1-0021` | Participants’ confidence ratings | confidence rating | 1 | 1 | increase=1 | no |  |
| `C1-0022` | Participants exposed to 100% falsified briefings | selection rate, odds ratio | 1 | 1 | increase=1 | no |  |
| `C1-0023` | Participants returning to the chat | falsehood absorption rate | 1 | 1 | increase=1 | no |  |
| `C1-0024` | PhiZero | accuracy | 1 | 1 | increase=1 | no |  |
| `C1-0025` | PHIZERO | Easy | 1 | 1 | increase=1 | no |  |
| `C1-0026` | PhiZero | fidelity | 1 | 1 | increase=1 | no |  |
| `C1-0027` | PHIZERO | General Quality | 1 | 1 | increase=1 | no |  |
| `C1-0028` | PHIZERO | Hard | 1 | 1 | increase=1 | no |  |
| `C1-0029` | PHIZERO | Medium | 1 | 1 | increase=1 | no |  |
| `C1-0030` | PHIZERO | Overall | 1 | 1 | increase=1 | no |  |
| `C1-0031` | PHIZERO | Physical outcome fidelity | 1 | 1 | increase=1 | no |  |
| `C1-0032` | PHIZERO | Physics Adherence | 1 | 1 | increase=1 | no |  |
| `C1-0033` | PHIZERO | Physics Score | 1 | 1 | increase=1 | no |  |
| `C1-0034` | PHIZERO | Total | 1 | 1 | increase=1 | no |  |
| `C1-0035` | PhiZero model | accuracy | 1 | 1 | increase=1 | no |  |
| `C1-0036` | PhiZero model with a smaller size of about 3 billion parameters | FVD metric | 1 | 1 | unknown=1 | no |  |
| `C1-0037` | PhiZero world model | overall accuracy | 1 | 1 | increase=1 | no |  |
| `C1-0038` | Post-task trust ratings | trust rating change | 1 | 1 | no_effect=1 | no |  |
| `C1-0039` | the proposed pruning procedure | pass@k | 1 | 1 | increase=1 | no |  |
| `C1-0040` | Qwen3VL-8B | points | 1 | 1 | increase=1 | no |  |
| `C1-0041` | Qwen3VL-8B and InternVL3.5 | F1 | 1 | 1 | increase=1 | no |  |
| `C1-0042` | Qwen3VL-8B under partial fine-tuning | time | 1 | 1 | no_effect=1 | no |  |
| `C1-0043` | safety-ablated models | p < .001 | 1 | 1 | increase=1 | no |  |
| `C1-0044` | safety fine-tuning | representation shift | 1 | 1 | increase=1 | no |  |
| `C1-0045` | specific entities | p < .001 | 1 | 1 | increase=1 | no |  |
| `C1-0046` | state-of-the-art models | accuracy | 1 | 1 | decrease=1 | no |  |
| `C1-0047` | transferring the base learning rate | transferring | 1 | 1 | increase=1 | no |  |
| `C1-0048` | video pretraining | favour | 1 | 1 | unknown=1 | no |  |
| `C1-0049` | VLM judges | accuracy | 1 | 1 | unknown=1 | no |  |

---

## After marking

Purity = pure clusters ÷ audited clusters (borderline = not pure). Kill rule: purity < 80% on the human audit kills C1.

_No purity figure and no C1 verdict is included here by design: Day 2's kill decision needs the human audit._
