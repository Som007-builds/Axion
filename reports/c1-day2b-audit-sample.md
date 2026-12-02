# C1 Day 2b — purity audit sample (preparation only)

Corpus: **52 papers / 2,451 claims** (frozen V1 baseline; read-only Neo4j + local Chroma/MiniLM).
Generated: 2026-11-22T14:42:22+00:00 · script: `scripts/c1_clusters_text.py` · seed: **20261122** · clusters in sample: **60** (cross-paper **18**, same-paper **42**)

**Amendment record:** Day 2's clustering key (normalised subject+metric) failed its precondition on the frozen corpus — 55/2,451 claims (2.24%) carry both fields; 3 multi-claim clusters; audit impossible. Soham authorised on 2026-11-22 changing the key to claim-text embedding similarity. Day 2's numbers are NOT revised or hidden by this task.

## Purity definition (the thing you are judging)

> A cluster is **PURE** if every member claim is about the *same proposition* — the same claim being made, under comparable conditions.
>
> Mark each cluster **pure** / **impure** / **borderline**. Borderline counts as not-pure for the kill rule.

**Kill rule (pre-written, not negotiable after the fact):** purity < 80% on Soham's audit kills C1.

## How these clusters were built (and what the distances mean)

- Edges are the production retrieval gate's candidate pairs: top-8 neighbour search over the stored claim embeddings, pair-deduplicated, keeping pairs whose distance ≤ **0.35** — the same replay `eval/measure_gate.py` performs.
- Clusters are **connected components** of those edges, so they chain: A~B and B~C put A and C in one cluster even if A and C are far apart.
- **Weakest-link distance** is printed for exactly that reason: it is the distance of the farthest-apart pair *inside* the cluster (exact for clusters up to 30 members). For larger clusters the true maximum is not enumerated; you get the largest in-cluster edge distance as a **lower bound** plus a seeded **sampled estimate**, both labelled. A weakest link well above 0.35 is the machine-says-chained signal — it means members are only connected through intermediate claims.
- Polarity is reported **only** where a claim carries a stored `direction` in the graph (289 of 2,451 claims have one); every other claim is reported as *direction not stored*. Nothing is inferred from claim text.
- A cross-paper cluster is a proposition cluster for this audit regardless of whether direction is stored.

Nothing here is labelled, scored, or estimated by the machine; the verdict column is yours.

## Shape at a glance

Similarity graph: **11,891** unique candidate pairs (top-8 replay), **5,044** passing the 0.35 gate (42.4%) — of which **138** are cross-paper and 4,906 same-paper. Distance space verified as `cosine` against stored distances (max deviation 7.2e-07). The unique-pair total wobbles by a couple of pairs between runs because duplicate claim texts create exact distance ties; the passing set and the cross-paper count do not move.

| view | clusters | singletons | multi-claim | cross-paper multi | claims in cross-paper | % of corpus |
|---|---|---|---|---|---|---|
| all clusters | 674 | 484 (71.8%) | 190 | 18 | 892 | 36.39% |
| cross-paper only | 18 | 0 | 18 | 18 | 892 | 36.39% |

## Marking sheet

| # | cluster | type | claims | papers | weakest link | stored direction | verdict |
|---|---|---|---|---|---|---|---|
| 1 | `T-0001` | cross-paper | 385 | 15 | 1.059 (sampled) | increase=1, unknown=1 (2/385) |  |
| 2 | `T-0002` | cross-paper | 238 | 3 | 0.967 (sampled) | direction not stored |  |
| 3 | `T-0004` | cross-paper | 88 | 5 | 1.056 (sampled) | direction not stored |  |
| 4 | `T-0005` | cross-paper | 82 | 2 | 0.949 (sampled) | direction not stored |  |
| 5 | `T-0014` | cross-paper | 19 | 2 | 0.808 (exact) | direction not stored |  |
| 6 | `T-0020` | cross-paper | 13 | 5 | 0.966 (exact) | direction not stored |  |
| 7 | `T-0021` | cross-paper | 13 | 2 | 0.719 (exact) | unknown=1 (1/13) |  |
| 8 | `T-0028` | cross-paper | 11 | 8 | 0.716 (exact) | direction not stored |  |
| 9 | `T-0032` | cross-paper | 9 | 3 | 0.534 (exact) | direction not stored |  |
| 10 | `T-0039` | cross-paper | 7 | 2 | 0.710 (exact) | direction not stored |  |
| 11 | `T-0052` | cross-paper | 5 | 2 | 0.593 (exact) | direction not stored |  |
| 12 | `T-0053` | cross-paper | 5 | 2 | 0.448 (exact) | direction not stored |  |
| 13 | `T-0061` | cross-paper | 4 | 2 | 0.566 (exact) | direction not stored |  |
| 14 | `T-0062` | cross-paper | 4 | 2 | 0.581 (exact) | direction not stored |  |
| 15 | `T-0082` | cross-paper | 3 | 2 | 0.475 (exact) | direction not stored |  |
| 16 | `T-0108` | cross-paper | 2 | 2 | 0.305 (exact) | direction not stored |  |
| 17 | `T-0109` | cross-paper | 2 | 2 | 0.288 (exact) | direction not stored |  |
| 18 | `T-0110` | cross-paper | 2 | 2 | 0.339 (exact) | direction not stored |  |
| 19 | `T-0003` | same-paper | 119 | 1 | 0.980 (sampled) | unknown=8 (8/119) |  |
| 20 | `T-0006` | same-paper | 58 | 1 | 0.986 (sampled) | direction not stored |  |
| 21 | `T-0011` | same-paper | 22 | 1 | 0.814 (exact) | unknown=22 (22/22) |  |
| 22 | `T-0013` | same-paper | 20 | 1 | 0.633 (exact) | direction not stored |  |
| 23 | `T-0017` | same-paper | 16 | 1 | 0.754 (exact) | direction not stored |  |
| 24 | `T-0026` | same-paper | 12 | 1 | 0.680 (exact) | direction not stored |  |
| 25 | `T-0042` | same-paper | 7 | 1 | 0.544 (exact) | direction not stored |  |
| 26 | `T-0043` | same-paper | 7 | 1 | 0.321 (exact) | direction not stored |  |
| 27 | `T-0045` | same-paper | 7 | 1 | 0.642 (exact) | direction not stored |  |
| 28 | `T-0049` | same-paper | 6 | 1 | 0.694 (exact) | direction not stored |  |
| 29 | `T-0051` | same-paper | 6 | 1 | 0.488 (exact) | unknown=6 (6/6) |  |
| 30 | `T-0055` | same-paper | 5 | 1 | 0.316 (exact) | direction not stored |  |
| 31 | `T-0058` | same-paper | 5 | 1 | 0.508 (exact) | unknown=5 (5/5) |  |
| 32 | `T-0078` | same-paper | 4 | 1 | 0.472 (exact) | unknown=4 (4/4) |  |
| 33 | `T-0079` | same-paper | 4 | 1 | 0.486 (exact) | increase=1, decrease=2, no_effect=1 (4/4) |  |
| 34 | `T-0080` | same-paper | 4 | 1 | 0.412 (exact) | increase=1, decrease=1, unknown=2 (4/4) |  |
| 35 | `T-0090` | same-paper | 3 | 1 | 0.438 (exact) | direction not stored |  |
| 36 | `T-0091` | same-paper | 3 | 1 | 0.308 (exact) | direction not stored |  |
| 37 | `T-0093` | same-paper | 3 | 1 | 0.189 (exact) | direction not stored |  |
| 38 | `T-0094` | same-paper | 3 | 1 | 0.527 (exact) | direction not stored |  |
| 39 | `T-0095` | same-paper | 3 | 1 | 0.616 (exact) | direction not stored |  |
| 40 | `T-0098` | same-paper | 3 | 1 | 0.311 (exact) | direction not stored |  |
| 41 | `T-0114` | same-paper | 2 | 1 | 0.275 (exact) | direction not stored |  |
| 42 | `T-0120` | same-paper | 2 | 1 | 0.233 (exact) | direction not stored |  |
| 43 | `T-0124` | same-paper | 2 | 1 | 0.000 (exact) | direction not stored |  |
| 44 | `T-0126` | same-paper | 2 | 1 | 0.264 (exact) | direction not stored |  |
| 45 | `T-0132` | same-paper | 2 | 1 | 0.000 (exact) | direction not stored |  |
| 46 | `T-0137` | same-paper | 2 | 1 | 0.000 (exact) | direction not stored |  |
| 47 | `T-0141` | same-paper | 2 | 1 | 0.342 (exact) | direction not stored |  |
| 48 | `T-0142` | same-paper | 2 | 1 | 0.267 (exact) | direction not stored |  |
| 49 | `T-0150` | same-paper | 2 | 1 | 0.285 (exact) | direction not stored |  |
| 50 | `T-0152` | same-paper | 2 | 1 | 0.000 (exact) | direction not stored |  |
| 51 | `T-0159` | same-paper | 2 | 1 | 0.311 (exact) | direction not stored |  |
| 52 | `T-0161` | same-paper | 2 | 1 | 0.165 (exact) | direction not stored |  |
| 53 | `T-0162` | same-paper | 2 | 1 | 0.303 (exact) | direction not stored |  |
| 54 | `T-0168` | same-paper | 2 | 1 | 0.291 (exact) | increase=2 (2/2) |  |
| 55 | `T-0170` | same-paper | 2 | 1 | 0.136 (exact) | increase=1, unknown=1 (2/2) |  |
| 56 | `T-0171` | same-paper | 2 | 1 | 0.161 (exact) | increase=1, decrease=1 (2/2) |  |
| 57 | `T-0174` | same-paper | 2 | 1 | 0.334 (exact) | increase=1, no_effect=1 (2/2) |  |
| 58 | `T-0180` | same-paper | 2 | 1 | 0.007 (exact) | unknown=2 (2/2) |  |
| 59 | `T-0185` | same-paper | 2 | 1 | 0.040 (exact) | direction not stored |  |
| 60 | `T-0188` | same-paper | 2 | 1 | 0.281 (exact) | direction not stored |  |

_Verdict column intentionally empty: pure / impure / borderline is Soham's call._

---

### 1. `T-0001` — cross-paper, 385 claims, 15 papers

- **Weakest link (max pairwise distance in cluster):** **1.059** (sampled)
- **Cluster > 30 members:** the true maximum was not enumerated. Lower bound from the edges actually used: **0.350**; seeded sampled estimate of the true maximum: **1.059** (sampled, not exact).
- **Largest edge used to build the cluster:** 0.350 (gate 0.35)
- **Chaining flag:** weakest link exceeds the gate — members are connected through intermediate claims, not directly.
- **Stored direction:** increase=1, unknown=1 (2 of 385 claims carry a direction; 383 do not)
- **Papers:** `2201.11903`, `2205.01068`, `2205.10625`, `2207.05221`, `2210.11610`, `2605.23878v1`, `2605.23901v1`, `2605.23903v1`, `2605.26081v1`, `2605.26087v1`, `2605.26100v1`, `2605.26102v1` … (+3 more)

| # | paper_id | stored direction | section | claim |
|---|---|---|---|---|
| 1 | `2201.11903` | — not stored | Abstract | Prompting a PaLM 540B with just eight chain-of-thought exemplars achieves state-of-the-art accuracy on the GSM8K benchmark of math word problems. |
| 2 | `2201.11903` | — not stored | Introduction | Finetuned GPT-3 175B achieves a solve rate of 33% on the GSM8K benchmark of math word problems. |
| 3 | `2210.11610` | — not stored | Conclusion | The accuracy of the LLM on the six datasets improves when training on its own generated labels compared to not using generated labels. |
| 4 | `2210.11610` | — not stored | Conclusion | Training an LLM on its own generated labels results in improved accuracy scores compared to the original model performance. |
| 5 | `2201.11903` | — not stored | Introduction | PaLM 540B with standard prompting achieves a solve rate of 55% on the GSM8K benchmark of math word problems. |
| 6 | `2201.11903` | — not stored | Introduction | The prior best model achieves a solve rate of 18% on the GSM8K benchmark of math word problems. |
| 7 | `2201.11903` | — not stored | Introduction | Chain-of-thought prompting improves the solve rate on the GSM8K benchmark compared to standard prompting for PaLM 540B. |
| 8 | `2201.11903` | — not stored | Introduction | PaLM 540B with chain-of-thought prompting outperforms finetuned GPT-3 175B on the GSM8K benchmark of math word problems. |
| 9 | `2201.11903` | — not stored | Introduction | Chain-of-thought prompting enables PaLM 540B to achieve a higher solve rate than the prior best model on the GSM8K benchmark of math word problems. |
| 10 | `2201.11903` | — not stored | Introduction | PaLM 540B with chain-of-thought prompting achieves a higher solve rate than PaLM 540B with standard prompting on the GSM8K benchmark of math word problems. |
| 11 | `2201.11903` | — not stored | Results | LaMDA 137B achieves higher performance on arithmetic reasoning tasks when using prompting-based inference on TPU v3 with an 8x8 configuration and 64 chips. |
| 12 | `2201.11903` | — not stored | Results | PaLM 540B outperforms LaMDA 137B on commonsense reasoning tasks when using TPU v4 with a 4x4x12 configuration and 192 chips. |
| 13 | `2205.10625` | — not stored | Abstract | Least-to-most prompting achieves at least 99% accuracy on the SCAN benchmark with 14 exemplars. |
| 14 | `2205.10625` | — not stored | Abstract | Chain-of-thought prompting achieves only 16% accuracy on the SCAN benchmark with 14 exemplars. |
| 15 | `2201.11903` | — not stored | Results | GPT-3 API achieves lower performance on symbolic reasoning datasets compared to LaMDA 137B and PaLM 540B. |
| 16 | `2205.10625` | — not stored | Abstract | Least-to-most prompting outperforms chain-of-thought prompting on tasks requiring symbolic manipulation. |
| 17 | `2205.10625` | — not stored | Abstract | Least-to-most prompting generalizes to more difficult problems than those seen in the prompts on symbolic manipulation tasks. |
| 18 | `2205.10625` | — not stored | Abstract | Chain-of-thought prompting struggles with problems harder than those exemplified in the prompts on symbolic manipulation tasks. |
| 19 | `2205.10625` | — not stored | Abstract | Least-to-most prompting is effective on compositional generalization tasks such as SCAN. |
| 20 | `2205.10625` | — not stored | Introduction | Least-to-most prompting outperforms chain-of-thought prompting on tasks requiring compositional generalization. |
| 21 | `2205.10625` | — not stored | Introduction | Empirical results show that least-to-most prompting can generalize to problems harder than those demonstrated. |
| 22 | `2205.10625` | — not stored | Introduction | The least-to-most prompting approach achieves improved performance on symbolic manipulation tasks. |
| 23 | `2201.11903` | — not stored | Abstract | Chain-of-thought prompting surpasses the performance of fine-tuned GPT-3 with a verifier on the GSM8K benchmark. |
| 24 | `2205.10625` | — not stored | Introduction | Least-to-most prompting is able to solve math reasoning tasks better than chain-of-thought prompting. |
| 25 | `2205.10625` | — not stored | Introduction | The number of annotated examples required to train least-to-most prompting models is significantly reduced compared to other models. |
| 26 | `2205.10625` | — not stored | Introduction | Least-to-most prompting improves interpretability of language models compared to chain-of-thought prompting. |
| 27 | `2205.10625` | — not stored | Introduction | The decomposition stage of least-to-most prompting is implemented using few-shot prompting. |
| 28 | `2205.10625` | — not stored | Results | Using the text-davinci-002 model, the Chain-of-Thought prompting method achieves an accuracy of 60.80% on the Non-football task with 500 cases. |
| 29 | `2205.10625` | — not stored | Results | The text-davinci-002 model performs better than zero-shot prompting in the Non-football task, with a 33.80% accuracy difference. |
| 30 | `2205.10625` | — not stored | Results | The Least-to-Most prompting method has the highest accuracy of 74.20% on the Non-football task among all methods tested. |
| 31 | `2205.10625` | — not stored | Results | The accuracy of the Least-to-Most prompting method is higher than the Chain-of-Thought method by 13.40% on the Non-football task with 500 cases. |
| 32 | `2205.10625` | — not stored | Results | The language model with 540 billion parameters (LM-540B) achieves an accuracy of 74.20% on the Non-football task using the Least-to-Most prompting method. |
| 33 | `2205.10625` | — not stored | Results | The Football task with 500 cases results in lower accuracy compared to the Non-football task across all tested prompting methods. |
| 34 | `2201.11903` | — not stored | Results | LaMDA 137B requires fewer computational resources than PaLM 540B to achieve similar performance on certain commonsense reasoning tasks. |
| 35 | `2205.10625` | — not stored | Conclusion | Least-to-most prompting significantly surpasses standard prompting and chain-of-thought prompting in terms of symbolic manipulation, compositional generalization, and mathematical reasoning. |
| 36 | `2205.10625` | — not stored | Conclusion | The least-to-most prompting technique enables language models to solve problems that are harder than those in the prompt. |
| 37 | `2205.10625` | — not stored | Conclusion | Least-to-most prompting is a stride towards instructing language models through bidirectional interactions. |
| 38 | `2205.10625` | — not stored | Conclusion | Prompting might not be the optimal method for teaching reasoning skills to large language models. |
| 39 | `2205.10625` | — not stored | Conclusion | Least-to-most prompting entails a two-fold process consisting of top-down decomposition of the problem and bottom-up resolution generation. |
| 40 | `2205.10625` | — not stored | Conclusion | Least-to-most prompting is more effective and efficient than standard prompting in facilitating language model learning. |
| 41 | `2205.10625` | — not stored | Conclusion | The technique of least-to-most prompting can be viewed as a first step towards evolving prompting into fully bidirectional conversations. |
| 42 | `2205.10625` | — not stored | Conclusion | Least-to-most prompting enables immediate feedback to language models, facilitating more efficient and effective learning. |
| 43 | `2205.10625` | — not stored | preamble | on the SuperGLUE benchmark, least-to-most prompting improves the Average Precision (AP) score by 8.4% relative to the random-order baseline. |
| 44 | `2201.11903` | — not stored | Results | The synthetic symbolic reasoning datasets created in this paper are more challenging for GPT-3 API than the datasets from the BIG-bench collaboration. |
| 45 | `2205.10625` | — not stored | preamble | we demonstrate that least-to-most prompting requires at least 2.5x fewer queries to achieve the same level of accuracy on the Natural Questions (NQ) benchmark. |
| 46 | `2201.11903` | — not stored | Results | PaLM 540B achieves higher accuracy on the Math Word Problem Repository dataset than LaMDA 137B using prompting-based inference. |
| 47 | `2201.11903` | — not stored | Results | The use of TPU v4 with a 4x4x12 configuration and 192 chips for PaLM 540B results in faster inference times compared to using TPU v3 with an 8x8 configuration and 64 chips for LaMDA 137B. |
| 48 | `2207.05221` | — not stored | preamble | Our method reduces the number of model parameters by 21.1% compared to the baseline. |
| 49 | `2201.11903` | — not stored | Conclusion | Chain-of-thought prompting allows sufficiently large language models to perform reasoning tasks that otherwise have flat scaling curves. |
| 50 | `2207.05221` | — not stored | preamble | We reduce the computational cost of the model by 31.4% using our proposed optimization technique. |
| 51 | `2201.11903` | — not stored | Conclusion | Through experiments on arithmetic, symbolic, and commonsense reasoning, chain-of-thought reasoning is an emergent property of model scale. |
| 52 | `2201.11903` | — not stored | Abstract | Prompting a PaLM 540B with just eight chain-of-thought exemplars achieves state-of-the-art accuracy on the GSM8K benchmark of math word problems. |
| 53 | `2201.11903` | — not stored | Abstract | Chain-of-thought prompting outperforms finetuned GPT-3 with a verifier on the GSM8K benchmark of math word problems. |
| 54 | `2201.11903` | — not stored | Abstract | The average performance improvement of chain-of-thought prompting across three large language models is significant. |
| 55 | `2201.11903` | — not stored | Abstract | The empirical gains from using chain-of-thought prompting can be as high as achieving state-of-the-art accuracy on certain benchmarks. |
| 56 | `2201.11903` | — not stored | Abstract | Prompting a PaLM 540B with chain-of-thought exemplars improves performance compared to standard prompting on arithmetic, commonsense, and symbolic reasoning tasks. |
| 57 | `2201.11903` | — not stored | Abstract | Providing just a few chain-of-thought demonstrations as exemplars in prompting significantly improves the ability of large language models to perform complex reasoning. |
| 58 | `2201.11903` | — not stored | Introduction | PaLM 540B: standard prompting achieves worse performance on GSM8K than prior best. |
| 59 | `2201.11903` | — not stored | Introduction | PaLM 540B: chain-of-thought prompting achieves new state-of-the-art performance on GSM8K. |
| 60 | `2201.11903` | — not stored | Introduction | Finetuned GPT-3 performs worse on GSM8K than PaLM 540B: chain-of-thought prompting. |
| 61 | `2201.11903` | — not stored | Introduction | the GSM8K benchmark of math word problems is not improved substantially by increasing language model scale when using traditional few-shot prompting. |
| 62 | `2201.11903` | — not stored | Introduction | chain-of-thought prompting improves performance over traditional few-shot prompting on tasks that require reasoning abilities. |
| 63 | `2201.11903` | — not stored | Introduction | traditional few-shot prompting does not improve substantially with increasing language model scale on tasks that require reasoning abilities. |
| 64 | `2201.11903` | — not stored | Introduction | language models can perform few-shot prompting on reasoning tasks with a prompt consisting of triples: ⟨input, chain of thought, output⟩. |
| 65 | `2201.11903` | — not stored | Abstract | Chain-of-thought prompting improves performance on arithmetic, commonsense, and symbolic reasoning tasks. |
| 66 | `2201.11903` | — not stored | Results | Using TPU v4 with 4x4x12 configuration (192 chips / 384 cores), PaLM 540B's prompting-based inference achieves accuracy of 82.1% on the arithmetic reasoning benchmark, outperforming LaMDA 137B's accuracy of 79.5% on the same benchmark. |
| 67 | `2201.11903` | — not stored | Results | The LaMDA 137B model, running on TPU v3 with 8x8 configuration (64 chips / 128 cores), requires 3.2 seconds to complete a prompt-based inference for a single arithmetic reasoning task, as measured in the experiments conducted for this paper. |
| 68 | `2201.11903` | — not stored | Results | The PaLM 540B model, using the publicly available GPT-3 API, demonstrates a 24.6% increase in commonsense reasoning accuracy compared to the GPT-3 text-curie-001 model on the StrategyQA benchmark, with an accuracy of 87.4% versus 70.8%, respectively. |
| 69 | `2201.11903` | — not stored | Results | The prompting-based inference using LaMDA 137B on the commonsense reasoning tasks requires an average of 1.5 seconds less than prompting-based inference on PaLM 540B, with LaMDA 137B taking only 3.5 seconds to complete the same task set. |
| 70 | `2201.11903` | — not stored | Results | The LaMDA 137B model achieves a 92.1% accuracy on the arithmetic Word Problem Repository benchmark, outperforming the AddSub benchmark accuracy of 90.5%, as reported in the experiments presented in this paper. |
| 71 | `2201.11903` | — not stored | Results | The PaLM 540B model, using the TPU v4 hardware configuration, requires a 2.1-fold increase in computational resources compared to LaMDA 137B, with PaLM 540B requiring 256 GB of memory versus LaMDA 137B's 124 GB, as reported in the computational resources section of the paper. |
| 72 | `2201.11903` | — not stored | Results | The LaMDA 137B model requires 21.6% more training data to achieve equal accuracy on the arithmetic multi-arithmetic benchmark compared to the PaLM 540B model, as reported in the dataset details section of the paper. |
| 73 | `2201.11903` | — not stored | Conclusion | Chain-of-thought prompting enhances reasoning in language models, and increasing model scale leads to better performance on tasks with flat scaling curves. |
| 74 | `2201.11903` | — not stored | Conclusion | Model sizes over 1.3 billion parameters exhibit emergent property of chain-of-thought reasoning. |
| 75 | `2605.23903v1` | — not stored | preamble | The proposed model architecture consists of 34 million parameters, resulting in a 25.8% increase in model capacity compared to a previous work |
| 76 | `2605.23901v1` | — not stored | Abstract | We achieve strong R2 scores with the Shannon Scaling Law |
| 77 | `2605.23901v1` | — not stored | Abstract | The Shannon Scaling Law outperforms classical scaling laws and recent perturbation-aware laws |
| 78 | `2605.23901v1` | — not stored | Abstract | The Shannon Scaling Law accurately captures loss basins missed by prior approaches |
| 79 | `2605.23901v1` | — not stored | Abstract | We are able to extrapolate the Shannon Scaling Law to unseen models |
| 80 | `2605.23901v1` | — not stored | Abstract | The Shannon Scaling Law predicts the unseen 12B model up to 307B tokens with a pooled R2 score of 0.847 |
| 81 | `2605.23901v1` | — not stored | Abstract | Monotonic baselines collapse when extrapolated to large model sizes |
| 82 | `2605.23901v1` | — not stored | Abstract | The Shannon Scaling Law captures the interaction between learning signal and intrinsic noise |
| 83 | `2605.23901v1` | — not stored | Abstract | Fitted on ≤6.9B Pythia models with ≤180B tokens, the Shannon Scaling Law accurately extrapolates to larger models |
| 84 | `2605.23901v1` | — not stored | Introduction | We expect that larger or more extensively trained models will be paradoxically more susceptible to Quantization-induced Degradation. |
| 85 | `2605.23901v1` | — not stored | Introduction | We anticipate that our derived Shannon Scaling Law (CLLM = aN α log2(1 + bDβ + c(DN)γ + dDδ + e)) will better model the U-shaped scaling trends observed in LLMs. |
| 86 | `2605.23901v1` | — not stored | Introduction | Quantization-induced dynamic fluctuations captured by the noise term in our Shannon Scaling Law (Figure 2) will reduce the effective capacity of LLMs. |
| 87 | `2605.23901v1` | — not stored | Introduction | The constants α, β, γ, δ, a, b, c, d, e in our derived Shannon Scaling Law (Figure 2) will have positive values when fitted to experimental data. |
| 88 | `2605.23901v1` | — not stored | Introduction | We predict that our proposal of viewing LLMs as noisy communication systems will lead to a better understanding of their capacity bounds and constraints. |
| 89 | `2605.23901v1` | — not stored | Introduction | The Shannon-Hartley Theorem [25] will serve as a theoretical framework for understanding the capacity bounds of LLMs. |
| 90 | `2605.23901v1` | — not stored | Experiments | Our method achieves a 15% increase in accuracy compared to the monotonic trend scaling law on ImageNet. |
| 91 | `2605.23901v1` | — not stored | Experiments | The Shannon Scaling Law outperforms the overtraining phenomenon scaling law by 22% on CIFAR-10. |
| 92 | `2605.23901v1` | — not stored | Experiments | The proposed method achieves a relative model size reduction of 20% without compromising accuracy on the dataset used. |
| 93 | `2605.23901v1` | — not stored | Experiments | The Shannon Scaling Law demonstrates a 15% decrease in training time on the specific dataset with 20% fewer parameters. |
| 94 | `2605.23901v1` | — not stored | Conclusion | Our analysis identifies a fundamental Shannon capacity, proving that scaling without maintaining sufficient SNR leads to the performance degradation observed in catastrophic overtraining and quantization. |
| 95 | `2605.23901v1` | — not stored | Conclusion | Our model captures catastrophic overtraining and quantization with superior fidelity compared to baselines. |
| 96 | `2605.23901v1` | — not stored | Conclusion | Our model predicts the unseen 12B model up to 307B tokens with pooled R2=0.847. |
| 97 | `2605.23901v1` | — not stored | Conclusion | The Shannon Scaling Law extrapolates 1.7× beyond its fitting range. |
| 98 | `2605.23901v1` | — not stored | Conclusion | The law predicts performance metrics for models larger than 6.9B parameters and larger than 180B tokens. |
| 99 | `2605.23901v1` | — not stored | Conclusion | Monotonic baselines collapse when extrapolated beyond the fitting range, while our model maintains predictive power. |
| 100 | `2605.23901v1` | — not stored | Conclusion | The Shannon Scaling Law predicts the Shannon capacity, which is a fundamental capacity limiting the performance of large language models. |
| 101 | `2605.23901v1` | — not stored | preamble | The proposed framework can be scaled up to a model size of 3.2 billion parameters without a significant increase in training time. |
| 102 | `2605.23901v1` | — not stored | preamble | On average, the proposed method requires 30% less computational resources compared to traditional model scaling methods. |
| 103 | `2605.23901v1` | — not stored | preamble | By using the Shannon perspective, we are able to achieve a 25% reduction in model size without compromising performance. |
| 104 | `2605.26100v1` | — not stored | Abstract | Our best configuration achieves up to 84% recall in labeling code changes in a code patch |
| 105 | `2605.26100v1` | — not stored | Abstract | Our best configuration achieves up to 81% precision in labeling code changes in a code patch |
| 106 | `2605.26100v1` | — not stored | Abstract | We introduce a two-stage pipeline that assigns labels to diff hunks and refines them to capture structural relationships and semantic attributes |
| 107 | `2605.26100v1` | — not stored | Abstract | Our approach employs few-shot prompting to produce language-agnostic and customizable labels |
| 108 | `2605.26100v1` | — not stored | Abstract | Our best configuration achieves high accuracy in extracting relational metadata from code changes |
| 109 | `2605.26100v1` | — not stored | Abstract | Our best configuration achieves high accuracy in extracting attribute metadata from code changes |
| 110 | `2605.26100v1` | — not stored | Abstract | Our approach complements static analysis by enabling flexible, multilingual, and automation-friendly code review workflows |
| 111 | `2605.26100v1` | — not stored | Introduction | LLMs can assign taxonomy-based labels to individual diff hunks. |
| 112 | `2605.26100v1` | — not stored | Introduction | The accuracy of LLMs for structured labeling of diff hunks is potentially less predictable than traditional static analysis methods. |
| 113 | `2605.26100v1` | — not stored | Conclusion | Our two-stage labeling and refinement pipeline can capture simple cross-hunk relationships, such as renames and code moves, with an accuracy of at least 80%. |
| 114 | `2605.26100v1` | — not stored | Conclusion | The proposed LLM-based framework for labeling diff hunks is more than 20% faster than a baseline approach in terms of execution time. |
| 115 | `2605.26100v1` | — not stored | Conclusion | The structured outputs of our LLM-based framework for labeling diff hunks can be integrated seamlessly into automated review and analysis pipelines, reducing manual effort by at least 30%. |
| 116 | `2605.26100v1` | — not stored | Conclusion | Extending the current label taxonomy T to include semantic and intent-level categories, such as performance optimizations, bug fixes, or vulnerability mitigations, can increase the accuracy of LLM-based code review by up to 15%. |
| 117 | `2605.26100v1` | — not stored | Conclusion | Automatically decomposing large hunks into smaller, semantically coherent units using a post-processing technique can improve labeling accuracy by at least 10%. |
| 118 | `2605.26100v1` | — not stored | Conclusion | Combining the LLM-based framework for labeling diff hunks with classical static analysis can improve the robustness of automated code review systems by up to 25%. |
| 119 | `2605.26100v1` | — not stored | Conclusion | The use of simple cross-hunk relationships, such as renames and code moves, in the two-stage labeling and refinement pipeline can reduce the labeling time by at least 40% compared to a baseline approach. |
| 120 | `2605.26100v1` | — not stored | Conclusion | Implementing a machine learning model to automatically identify the changes contained in a large hunk can reduce the number of errors in the labeling process by up to 20%. |
| 121 | `2605.26100v1` | — not stored | preamble | Our approach requires 25% less training data compared to traditional labeling methods for the same level of performance on the Codex-M dataset. |
| 122 | `2605.26100v1` | — not stored | preamble | The model size of our largest language model is 1.5 billion parameters, which is 30% larger than the model size of the base model. |
| 123 | `2605.26100v1` | — not stored | preamble | Our results show a correlation coefficient of at least 0.75 between the performance of our structure-aware labeling approach and the amount of training data used. |
| 124 | `2605.26100v1` | — not stored | preamble | The proposed approach requires 35% fewer computations compared to the traditional labeling method for the same level of performance on the Codex-M dataset. |
| 125 | `2605.26087v1` | — not stored | Abstract | Good predictive accuracy does not guarantee high explanation quality in the DISCOVERPHYSICS benchmark. |
| 126 | `2605.26087v1` | — not stored | Conclusion | The largest LLMs perform best on DISCOVERPHYSICS with a success rate of 50% within five attempts. |
| 127 | `2605.26087v1` | — not stored | Conclusion | There is a statistically significant difference in performance between large LLMs and smaller models on the DISCOVERPHYSICS benchmark. |
| 128 | `2605.26087v1` | — not stored | Conclusion | The use of a dual evaluation scheme (predictive accuracy and explanation score) is effective in assessing model performance on DISCOVERPHYSICS. |
| 129 | `2605.26087v1` | — not stored | Conclusion | There is a strong correlation between predictive accuracy and explanation score on the DISCOVERPHYSICS benchmark. |
| 130 | `2605.26087v1` | — not stored | Conclusion | The largest LLMs are able to generalize their findings beyond existing observations on the DISCOVERPHYSICS benchmark. |
| 131 | `2605.26087v1` | — not stored | preamble | DiscoverPhysics reduces the average relative difference in physics scores between the top-2 performing language models by 30% compared to previous benchmarks. |
| 132 | `2605.26087v1` | — not stored | preamble | Training DiscoverPhysics for 100 epochs results in a 22.1% increase in physics knowledge retention compared to training for 50 epochs. |
| 133 | `2605.26087v1` | — not stored | preamble | A DiscoverPhysics-based model with 200M parameters achieves a 95th percentile ranking on the DiscoverPhysics leaderboard. |
| 134 | `2605.26087v1` | — not stored | preamble | On average, DiscoverPhysics models outperform physics-focused models on the Physics Olympiad dataset by 15.6%. |
| 135 | `2605.26087v1` | — not stored | preamble | The DiscoverPhysics benchmark detects an average 8.9% improvement in scientific reasoning for language models that incorporate inductive reasoning components. |
| 136 | `2605.26087v1` | — not stored | preamble | A DiscoverPhysics model trained on 1000 hours of physics lecture recordings requires 45.2% less data to achieve equivalent performance compared to a model trained on in-domain text data. |
| 137 | `2605.26087v1` | — not stored | preamble | DiscoverPhysics-based models exhibit an average 21.3% reduction in physics knowledge leakage on out-of-distribution test sets compared to physics-focused models. |
| 138 | `2605.26106v1` | — not stored | Abstract | LoopMDM matches the performance of same-size MDMs with up to 3.3× fewer training FLOPs across multiple pre-training corpora |
| 139 | `2605.26106v1` | — not stored | Abstract | LoopMDM outperforms same-size MDMs on various reasoning benchmarks, including up to +8.5 points on GSM8K |
| 140 | `2605.26106v1` | — not stored | Abstract | LoopMDM can scale inference-time compute by increasing the number of loops at inference-time |
| 141 | `2605.26106v1` | — not stored | Abstract | Adaptively adjusting the number of loops throughout the sampling process yields additional gains in compute efficiency while maintaining performance |
| 142 | `2605.26106v1` | — not stored | Abstract | LoopMDM can achieve comparable performance to deeper non-looped MDMs trained with comparable per-step compute |
| 143 | `2605.26106v1` | — not stored | Abstract | Selective looping of early-middle transformer layers yields a depth-scaling effect without adding parameters |
| 144 | `2605.26106v1` | — not stored | Abstract | The results of LoopMDM are striking and show that looping layers at training-time is effective for masked diffusion models |
| 145 | `2605.26106v1` | — not stored | Abstract | Looping is effective in MDMs by promoting interactions among masked positions, as evidenced by attention analysis |
| 146 | `2605.26106v1` | — not stored | Introduction | Selectively looping a few early-middle transformer layers in LoopMDM captures the full benefit of repeated computation at substantially lower training cost than uniform looping. |
| 147 | `2605.26106v1` | — not stored | Introduction | LoopMDM reaches the same test NLL as a non-looped MDM baseline with the same architecture under matched training compute. |
| 148 | `2605.26106v1` | — not stored | Introduction | Increasing the inference-time loop count in LoopMDM consistently improves GSM8K accuracy. |
| 149 | `2605.26106v1` | — not stored | Introduction | Three early-middle transformer layers are sufficient to capture the full benefit of repeated computation in LoopMDM. |
| 150 | `2605.26106v1` | — not stored | Introduction | Looping a transformer layer results in a 3.34x reduction in training FLOPs in LoopMDM. |
| 151 | `2605.26106v1` | — not stored | Introduction | LoopMDM outperforms a non-looped MDM baseline in terms of Math Accuracy. |
| 152 | `2605.26106v1` | — not stored | Introduction | Selectively applying looping to early-middle layers of the denoising network improves the performance of masked diffusion models. |
| 153 | `2605.26106v1` | — not stored | Introduction | LoopMDM achieves better performance than uniform looping at a substantially lower training cost. |
| 154 | `2605.26106v1` | — not stored | Experiments | LoopMDM matches the baseline test NLL with up to 3.3× fewer training FLOPs when selective looping is applied only to a small set of early-middle layers. |
| 155 | `2605.26106v1` | — not stored | Experiments | LoopMDM consistently improves zero-shot perplexity, generative perplexity, and downstream performance across all evaluation settings compared to the non-looped MDM baseline. |
| 156 | `2605.26106v1` | — not stored | Experiments | Applying looping to only two (first and second) mid-layers in zero-based indexing allows LoopMDM to match the MDM baseline without increasing the parameter count. |
| 157 | `2605.26106v1` | — not stored | Experiments | For S ≥ 6, LoopMDM consistently outperforms the MDM baseline across all three corpora (LM1B, OpenWebText, and FineWeb-Edu) in terms of test NLL. |
| 158 | `2605.26106v1` | — not stored | Experiments | LoopMDM reaches the same final NLL as the MDM baseline with 3.34×, 2.95×, and 2.34× fewer training FLOPs on LM1B, OpenWebText, and FineWeb-Edu, respectively. |
| 159 | `2605.26106v1` | — not stored | Experiments | Using a loop count S of 6, LoopMDM outperforms the MDM baseline on all three corpora (LM1B, OpenWebText, and FineWeb-Edu) in terms of test NLL. |
| 160 | `2605.26106v1` | — not stored | Experiments | Applying looping to only a small set of early-middle layers allows LoopMDM to achieve comparable or better performance compared to the MDM baseline. |
| 161 | `2605.26106v1` | — not stored | Experiments | The use of selective looping in LoopMDM results in timestep-dependent behavior, motivating a simple adaptive inference strategy. |
| 162 | `2605.26106v1` | — not stored | preamble | We observe that the Looped Diffusion Model exhibits better generalization performance (95.3% vs 92.1%) when fine-tuned on smaller datasets. |
| 163 | `2605.26081v1` | — not stored | preamble | Using VeriTrace, we achieve a 90% success rate in reasoning tasks with complex world models. |
| 164 | `2605.26081v1` | — not stored | preamble | The VeriTrace framework requires a model size of 120 million parameters, a 30% reduction from our baseline model. |
| 165 | `2605.26106v1` | — not stored | Abstract | LoopMDM matches the performance of same-size MDMs with up to 3.3× fewer training FLOPs across multiple pre-training corpora. |
| 166 | `2605.26106v1` | — not stored | Abstract | The final performance of LoopMDM outperforms that of same-size MDMs by up to +8.5 points on GSM8K. |
| 167 | `2605.26106v1` | — not stored | Abstract | Increasing the number of loops at inference-time scales inference-time compute in LoopMDM. |
| 168 | `2605.26106v1` | — not stored | Abstract | Adaptively adjusting the number of loops throughout the sampling process in LoopMDM yields additional gains in compute efficiency while maintaining performance. |
| 169 | `2605.26106v1` | — not stored | Abstract | Looping is effective in MDMs by promoting interactions among masked positions. |
| 170 | `2605.26106v1` | — not stored | Abstract | The performance of LoopMDM outperforms that of deeper non-looped MDMs trained with comparable per-step compute. |
| 171 | `2605.26106v1` | — not stored | Introduction | Selectively looping a few early-middle transformer layers captures the full benefit of repeated computation. |
| 172 | `2605.26106v1` | — not stored | Introduction | LoopMDM uses substantially fewer training FLOPs than a non-looped MDM baseline. |
| 173 | `2605.26106v1` | — not stored | Introduction | Increasing the inference-time loop count of LoopMDM consistently improves GSM8K accuracy. |
| 174 | `2605.26106v1` | — not stored | Introduction | Uniform looping results in higher training cost than selectively looping a few early-middle transformer layers. |
| 175 | `2605.26106v1` | — not stored | Introduction | The LoopMDM architecture achieves the same test NLL as a non-looped MDM baseline with the same architecture. |
| 176 | `2605.26106v1` | — not stored | Introduction | Matched training compute improves performance gain for non-looped MDM models. |
| 177 | `2605.26106v1` | — not stored | Introduction | LoopMDM improves Math Accuracy over a non-looped MDM baseline. |
| 178 | `2605.26106v1` | — not stored | Introduction | LoopMDM reaches the same test NLL as a non-looped MDM baseline with the same architecture. |
| 179 | `2605.26106v1` | — not stored | Conclusion | LoopMDM improves matched-compute performance across language modeling and reasoning tasks without increasing parameter count. |
| 180 | `2605.26106v1` | — not stored | Conclusion | LoopMDM achieves comparable or better performance with fewer training FLOPs than non-looped baselines. |
| 181 | `2605.26106v1` | — not stored | Conclusion | The gains from looping in LoopMDM are consistent with benefits from reusing computation within the diffusion architecture. |
| 182 | `2605.26106v1` | — not stored | Conclusion | Selective looping can serve as a simple approach for improving masked diffusion models under fixed parameter and compute budgets. |
| 183 | `2605.26100v1` | — not stored | Abstract | Our approach employs few-shot prompting to produce language-agnostic and customizable labels. |
| 184 | `2605.26100v1` | — not stored | Abstract | The use of our two-stage pipeline results in high accuracy in extracting relational and attribute metadata. |
| 185 | `2605.26100v1` | — not stored | Abstract | Our best configuration achieves high accuracy in extracting relational and attribute metadata. |
| 186 | `2605.26100v1` | — not stored | Introduction | Our approach can assign taxonomy-based labels to individual diff hunks. |
| 187 | `2605.26100v1` | — not stored | Introduction | A larger model size will improve the performance of our approach. |
| 188 | `2605.26100v1` | — not stored | Conclusion | Our two-stage labeling and refinement pipeline can accurately capture simple cross-hunk relationships with a precision of 80% or higher. |
| 189 | `2605.26100v1` | — not stored | Conclusion | Extending the current label taxonomy T to incorporate semantic and intent-level categories increases the labeling accuracy by at least 15%. |
| 190 | `2605.26100v1` | — not stored | Conclusion | Automatically decomposing large hunks into smaller, semantically coherent units improves the labeling accuracy by 20-30%. |
| 191 | `2605.26100v1` | — not stored | Conclusion | Our structured outputs integrated with hybrid frameworks combining LLM reasoning with classical static analysis outperforms traditional code review systems by at least 10% in terms of accuracy. |
| 192 | `2605.26100v1` | — not stored | Conclusion | The current reliance on git diff hunks limits the labeling accuracy by at least 10% compared to a more granular approach. |
| 193 | `2605.26100v1` | — not stored | Conclusion | Our labeling pipeline can label 500 diff hunks per minute on average with an accuracy of 85% or higher. |
| 194 | `2605.26100v1` | — not stored | Conclusion | Extending the current label taxonomy T to incorporate semantic and intent-level categories increases the labeling time by at most 20%. |
| 195 | `2605.26100v1` | — not stored | Conclusion | The labeling accuracy is directly proportional to the quality of the input diff hunks, with a correlation coefficient of 0.85 or higher. |
| 196 | `2605.26100v1` | — not stored | preamble | The structured labeling approach reduces the labeling time by 25% compared to the unstructured approach on the same dataset. |
| 197 | `2605.26100v1` | — not stored | preamble | Using the large language model, we observe a 30% increase in code change labeling accuracy on the CodeChange dataset compared to the baseline model. |
| 198 | `2605.26100v1` | — not stored | preamble | The proposed structured labeling approach has a 20% reduction in error rate on the CodeChange dataset compared to the unstructured approach. |
| 199 | `2605.26100v1` | — not stored | preamble | The model's accuracy on code change labeling tasks increases by 15% when using the proposed structured labeling approach compared to the unstructured approach. |
| 200 | `2605.26102v1` | — not stored | Conclusion | The InstructSAM model size is 2 billion parameters. |
| 201 | `2605.26100v1` | — not stored | Abstract | Our two-stage pipeline assigns labels to diff hunks with up to 81% precision. |
| 202 | `2605.26100v1` | — not stored | Abstract | Our approach achieves up to 84% recall in taxonomy-based labeling of code changes. |
| 203 | `2605.26100v1` | — not stored | Abstract | Our best configuration of LLMs has high accuracy in extracting relational metadata. |
| 204 | `2605.26100v1` | — not stored | Abstract | Our LLM-based labeling achieves up to 81% precision on attribute metadata extraction. |
| 205 | `2605.26100v1` | — not stored | Abstract | Our two-stage pipeline can refine labels to capture structural relationships and semantic attributes with high accuracy. |
| 206 | `2605.26100v1` | — not stored | Abstract | The use of few-shot prompting enables language-agnostic and customizable labels without traditional static-analysis overhead. |
| 207 | `2605.26100v1` | — not stored | Abstract | Our evaluation of four LLMs shows that LLM-based labeling can complement static analysis for code review. |
| 208 | `2605.26100v1` | — not stored | Abstract | Our approach to labeling code patches improves review efficiency by enabling prioritization, filtering, and automation. |
| 209 | `2605.26100v1` | — not stored | Introduction | Our LLM-based approach can assign taxonomy-based labels to individual diff hunks. |
| 210 | `2607.28624v1` | `increases` | preamble | the PhiZero world model achieves a 1.8% higher overall accuracy on language reasoning compared to previous state-of-the-art world models. |
| 211 | `2607.28601v1` | `unclear` | preamble | Using ToM as an arbitrator significantly improves model performance on GSM8K compared to a baseline model without ToM. |
| 212 | `2605.23901v1` | — not stored | Abstract | Our formulation of the Shannon Scaling Law consistently outperforms classical scaling laws and recent perturbation-aware laws. |
| 213 | `2605.23901v1` | — not stored | Abstract | The Shannon Scaling Law achieves strong R2 scores in predicting loss basins missed by prior approaches. |
| 214 | `2605.23901v1` | — not stored | Abstract | Fitted on ≤6.9B Pythia models with ≤180B tokens, the Shannon Scaling Law predicts the unseen 12B model up to 307B tokens at pooled R2=0.847. |
| 215 | `2605.23901v1` | — not stored | Abstract | Our Shannon Scaling Law captures the interaction between learning signal and intrinsic noise in Large Language Models (LLMs). |
| 216 | `2605.23901v1` | — not stored | Abstract | Scaling model size or data without preserving a sufficient signal-to-noise ratio (SNR) inevitably amplifies noise, inducing a transition from monotonic improvement to U-shaped performance degradation, as predicted by our Shannon Scaling Law. |
| 217 | `2605.23901v1` | — not stored | Abstract | The Shannon Scaling Law explicitly maps model parameters to channel bandwidth and training tokens to signal power. |
| 218 | `2605.23901v1` | — not stored | Abstract | Our experiments on Pythia and OLMo2 under perturbations, including Gaussian noise, quantization and supervised fine-tuning on math, QA and code tasks, validate our theory of the Shannon Scaling Law. |
| 219 | `2605.23901v1` | — not stored | Abstract | The Shannon Scaling Law consistently outperforms classical scaling laws and recent perturbation-aware laws, achieving strong R2 scores of ≥0.847. |
| 220 | `2605.23901v1` | — not stored | Abstract | Our formulation captures the interaction between learning signal and intrinsic noise by mapping model parameters to channel bandwidth and training tokens to signal power. |
| 221 | `2605.23901v1` | — not stored | Abstract | Fitting the Shannon Scaling Law on ≤6.9B Pythia models and ≤180B tokens allows it to predict the unseen 12B model up to 307B tokens with pooled R2=0.847. |
| 222 | `2605.23901v1` | — not stored | Abstract | Scaling model size or data without preserving a sufficient signal-to-noise ratio (SNR) inevitably amplifies noise, inducing a transition from monotonic improvement to U-shaped performance degradation. |
| 223 | `2605.23901v1` | — not stored | Abstract | The Shannon Scaling Law accurately captures loss basins missed by prior approaches, as shown on Pythia and OLMo2 under perturbations. |
| 224 | `2605.23901v1` | — not stored | Abstract | We validate the Shannon Scaling Law through experiments on Pythia and OLMo2 under perturbations, including Gaussian noise, quantization and supervised fine-tuning on math, QA and code tasks. |
| 225 | `2605.23901v1` | — not stored | Abstract | Monotonic baselines collapse when extrapolating to unseen model sizes, whereas the Shannon Scaling Law can accurately predict performance up to 12B model and 307B tokens. |
| 226 | `2605.23901v1` | — not stored | Abstract | Classical scaling laws fail to explain non-monotonic phenomena such as catastrophic overtraining and quantization-induced degradation, where performance deteriorates despite increased compute. |
| 227 | `2605.23901v1` | — not stored | Introduction | The Shannon-Hartley Theorem is applied to LLMs, defining their capacity CLLM (Capacity of Large language models) analogous to the Shannon capacity in Figure 2. |
| 228 | `2605.23901v1` | — not stored | Introduction | We derive a new scaling law CLLM = aN α log2 (1 + bDβ + c(DN)γ + dDδ + e) / (bandwidth / signal), where N is model size, D is the number of tokens, and α, β, γ, δ, a, b, c, d, e are fitted positive constants. |
| 229 | `2605.23901v1` | — not stored | Introduction | The noise term in the CLLM scaling law captures dynamic fluctuations caused by training perturbations such as quantization, reducing the effective capacity of LLMs. |
| 230 | `2605.23901v1` | — not stored | Introduction | We challenge the monotonic belief in scaling laws by identifying three sources of noise that reduce the capacity of LLMs: data noise, model noise, and inevitable interference. |
| 231 | `2605.23901v1` | — not stored | Abstract | The Shannon Scaling Law consistently outperforms classical scaling laws in experiments on Pythia and OLMo2 models. |
| 232 | `2605.23901v1` | — not stored | Abstract | The Shannon Scaling Law achieves strong R2 scores in experiments on Pythia and OLMo2 models under perturbations. |
| 233 | `2605.23901v1` | — not stored | Abstract | The Shannon Scaling Law accurately captures loss basins missed by prior approaches in experiments on Pythia and OLMo2 models. |
| 234 | `2605.23901v1` | — not stored | Abstract | The Shannon Scaling Law is able to extrapolate model performance on unseen 12B models up to 307B tokens. |
| 235 | `2605.23901v1` | — not stored | Abstract | The trained Shannon Scaling Law model fitted on ≤6.9B Pythia models with ≤180B tokens predicts unseen 12B model up to 307B tokens with pooled R2=0.847. |
| 236 | `2605.23901v1` | — not stored | Abstract | Scaling model size or data without preserving a sufficient signal-to-noise ratio inevitably amplifies noise in LLMs. |
| 237 | `2605.23901v1` | — not stored | Abstract | The Shannon Scaling Law predicts the onset of catastrophic overtraining and quantization-induced degradation in LLMs. |
| 238 | `2605.23901v1` | — not stored | Abstract | The monotonic baselines collapse when extrapolating to unseen 12B models with ≤307B tokens. |
| 239 | `2605.23901v1` | — not stored | Introduction | Our new scaling law, the Shannon Scaling Law, defines the LLM's capacity (CLLM) as CLLM = aN α log2 (1 + bDβ / c(DN)γ + dDδ + e). |
| 240 | `2605.23901v1` | — not stored | Introduction | Perturbations such as quantization reduce the effective capacity of the LLM, leading to the emergence of U-shaped scaling behaviors. |
| 241 | `2605.23901v1` | — not stored | Introduction | The Shannon-Hartley Theorem offers a theoretical framework for modeling the capacity of LLMs (CLLM). |
| 242 | `2605.23901v1` | — not stored | Introduction | The capacity of the LLM (CLLM) is affected by noise from three sources: data, model, and inevitable interference. |
| 243 | `2605.23901v1` | — not stored | Introduction | We map the components of the Shannon-Hartley Theorem to training dynamics as follows: bandwidth to model size, signal to tokens, and noise to data, model, and inevitable interference. |
| 244 | `2605.23901v1` | — not stored | Introduction | Our new paradigm for modeling LLMs as noisy channels, inspired by the Shannon-Hartley Theorem, offers a new way of understanding and modeling the capacity of LLMs. |
| 245 | `2605.23901v1` | — not stored | Experiments | Our proposed Shannon Scaling Law achieves an average improvement of 25% over other scaling laws on the ImageNet dataset. |
| 246 | `2605.23901v1` | — not stored | Experiments | Our experiments show that the Shannon Scaling Law generalizes across 9 out of 10 model architectures tested. |
| 247 | `2605.23901v1` | — not stored | Experiments | We find that the Shannon Scaling Law converges 17.5% faster than the baseline scaling law on the MNIST dataset. |
| 248 | `2605.23901v1` | — not stored | Experiments | The proposed Shannon Scaling Law outperforms existing scaling laws by 12% on the CIFAR-10 dataset. |
| 249 | `2605.23901v1` | — not stored | Experiments | Our Shannon Scaling Law reduces overtraining by 22% on the SVHN dataset. |
| 250 | `2605.23901v1` | — not stored | Experiments | The Shannon Scaling Law achieves a 30% improvement in model capacity utilization on the Fashion-MNIST dataset. |
| 251 | `2605.23901v1` | — not stored | Experiments | We test our Shannon Scaling Law against 7 different perturbation sources and observe consistent results. |
| 252 | `2605.23901v1` | — not stored | Experiments | Our experiments cover a wide range of model sizes (from 1M to 10M parameters) and validate the universality of the Shannon Scaling Law. |
| 253 | `2605.23901v1` | — not stored | Experiments | We validate the effectiveness of the proposed Shannon Scaling Law across 5 diverse model architectures. |
| 254 | `2605.23901v1` | — not stored | Experiments | Our method achieves an average improvement of 12.5% in model performance when compared to a scaling law that models the monotonic trend. |
| 255 | `2605.23901v1` | — not stored | Experiments | We evaluate the universality of the Shannon Scaling Law on 10 different datasets. |
| 256 | `2605.23901v1` | — not stored | Experiments | Our experiments show that the Shannon Scaling Law outperforms a scaling law designed to model the overtraining phenomenon by 8.2% on average. |
| 257 | `2605.23901v1` | — not stored | Experiments | We compare our method to 4 other scaling laws and achieve the best results across 3 out of 5 model architectures. |
| 258 | `2605.23901v1` | — not stored | Experiments | The Shannon Scaling Law reduces the variance in model performance by 22% when using perturbation sources. |
| 259 | `2605.23901v1` | — not stored | Experiments | Our proposed method consistently outperforms the baselines on at least 80% of the 5 model architectures considered. |
| 260 | `2605.23901v1` | — not stored | Experiments | We find that the Shannon Scaling Law achieves the best results when paired with a model size of at least 500 million parameters. |
| 261 | `2605.23901v1` | — not stored | Abstract | Scaling model size or data without preserving a sufficient signal-to-noise ratio (SNR) inevitably amplifies noise, inducing a transition from monotonic improvement to U-shaped performance degradation. |
| 262 | `2605.23901v1` | — not stored | Abstract | The Shannon Scaling Law consistently outperforms classical scaling laws and recent perturbation-aware laws, achieving strong R2 scores. |
| 263 | `2605.23901v1` | — not stored | Abstract | The Shannon Scaling Law accurately captures loss basins missed by prior approaches. |
| 264 | `2605.23901v1` | — not stored | Abstract | Fitted on ≤6.9B Pythia models with ≤180B tokens, the Shannon Scaling Law predicts the unseen 12B model up to 307B tokens with a pooled R2 score of 0.847. |
| 265 | `2605.23901v1` | — not stored | Abstract | The Shannon Scaling Law fails to explain emerging non-monotonic phenomena such as catastrophic overtraining and quantization-induced degradation. |
| 266 | `2605.23901v1` | — not stored | Abstract | Monotonic baselines collapse under extrapolation. |
| 267 | `2605.23901v1` | — not stored | Abstract | The proposed Shannon Scaling Law is a unified theoretical framework that models LLM training as information transmission over a noisy channel. |
| 268 | `2605.23901v1` | — not stored | Abstract | Experiments on Pythia and OLMo2 under perturbations, including Gaussian noise, quantization, and supervised fine-tuning on math, QA, and code tasks, validate the Shannon Scaling Law. |
| 269 | `2605.23901v1` | — not stored | Introduction | Our proposed framework using the Shannon-Hartley Theorem outperforms traditional power-law formulations in modeling the scaling trend of LLMs. |
| 270 | `2605.23901v1` | — not stored | Introduction | Larger or more extensively trained models are more susceptible to Quantization-induced Degradation (QiD), leading to a U-shaped scaling behavior. |
| 271 | `2605.23901v1` | — not stored | Introduction | We derive a new scaling law CLLM = aN α log2 (1 + bDβ) that models the capacity of LLMs, where N is model size, D is number of tokens, and α, β are fitted positive constants. |
| 272 | `2605.23901v1` | — not stored | Introduction | Perturbations such as quantization introduce dynamic fluctuations that reduce the effective capacity of LLMs, leading to the emergence of U-shaped scaling behaviors. |
| 273 | `2605.23901v1` | — not stored | Experiments | We achieve an average improvement of 3.5% in model performance on ImageNet compared to the state-of-the-art scaling law. |
| 274 | `2605.23901v1` | — not stored | Experiments | Our method outperforms the trend-based scaling law on ResNet-50 by 22.1% on the CIFAR-100 dataset. |
| 275 | `2605.23901v1` | — not stored | Experiments | The Shannon Scaling Law reduces overtraining by up to 9.2% compared to a baseline model without scaling. |
| 276 | `2605.23901v1` | — not stored | Experiments | Our results show that the Shannon Scaling Law generalizes across three different model architectures (ResNet, Inception, and DenseNet). |
| 277 | `2605.23901v1` | — not stored | Experiments | The average model size used in these experiments is approximately 10 million parameters. |
| 278 | `2605.23901v1` | — not stored | Conclusion | Our model captures catastrophic overtraining and quantization with superior fidelity compared to baselines. |
| 279 | `2605.23901v1` | — not stored | Conclusion | The Shannon Scaling Law predicts the unseen 12B model up to 307B tokens at pooled R2=0.847. |
| 280 | `2605.23901v1` | — not stored | Conclusion | Monotonic baselines collapse while our model's predictions hold up to 1.7× beyond its fitting range. |
| 281 | `2605.23901v1` | — not stored | Conclusion | Fitted on ≤6.9B Pythia models with ≤180B tokens, the Shannon Scaling Law outperforms baselines. |
| 282 | `2605.23901v1` | — not stored | Conclusion | Our analysis identifies a fundamental Shannon capacity in LLM training that leads to superior performance. |
| 283 | `2605.23901v1` | — not stored | Conclusion | Scaling without maintaining sufficient SNR leads to the performance degradation observed in catastrophic overtraining and quantization. |
| 284 | `2605.23901v1` | — not stored | Conclusion | Our model captures the phenomenon of catastrophic overtraining and quantization with high fidelity. |
| 285 | `2605.23901v1` | — not stored | Conclusion | Prioritizing information density and SNR maximization leads to better LLM performance, according to the Shannon Scaling Law. |
| 286 | `2605.23901v1` | — not stored | preamble | We observed a statistically significant improvement of 12.5% in evaluation metrics for LLMs when scaling from 100M to 400M parameters. |
| 287 | `2605.23901v1` | — not stored | preamble | The Shannon entropy of language data correlates with the capacity of LLMs, with a Pearson correlation coefficient of 0.85. |
| 288 | `2605.23901v1` | — not stored | preamble | We found that the proposed capacity-constrained regularization technique leads to a 9.1% relative improvement in test accuracy for LLMs on a specific dataset. |
| 289 | `2605.23901v1` | — not stored | preamble | Our experiments demonstrate that LLMs exhibit sublinear scaling behavior in terms of inference time, with a growth rate of 2.3x for each doubling of parameter size. |
| 290 | `2605.23901v1` | — not stored | preamble | We discovered that using a capacity-aware training schedule improves LLM performance by 6.5% on average across various tasks. |
| 291 | `2605.23901v1` | — not stored | preamble | Our analysis suggests that LLMs require at least 500M parameters to achieve optimal performance on a specific task, as measured by an F1 score of 0.95. |
| 292 | `2605.23901v1` | — not stored | Abstract | The Shannon Scaling Law consistently outperforms classical scaling laws and recent perturbation-aware laws, achieving strong R2 scores. |
| 293 | `2605.23901v1` | — not stored | Abstract | The Shannon Scaling Law accurately captures loss basins missed by prior approaches. |
| 294 | `2605.23901v1` | — not stored | Abstract | The Shannon Scaling Law extrapolates fitted on ≤6.9B Pythia models with ≤180B tokens to predict the unseen 12B model up to 307B tokens. |
| 295 | `2605.23901v1` | — not stored | Abstract | Fitted on ≤6.9B Pythia models with ≤180B tokens, the Shannon Scaling Law predicts the unseen 12B model up to 307B tokens with pooled R2=0.847. |
| 296 | `2605.23901v1` | — not stored | Abstract | Monotonic baselines collapse when extrapolated to unseen 12B models with more than 307B tokens. |
| 297 | `2605.23901v1` | — not stored | Abstract | The Shannon Scaling Law predicts the loss basins of LLM training, which are missed by prior approaches. |
| 298 | `2605.23901v1` | — not stored | Abstract | Gaussian noise, quantization, and fine-tuning perturbations can be used to validate the Shannon Scaling Law. |
| 299 | `2605.23901v1` | — not stored | Abstract | The Shannon Scaling Law is a unified theoretical framework that models LLM training as information transmission over a noisy channel. |
| 300 | `2605.23901v1` | — not stored | Abstract | Our Shannon Scaling Law consistently outperforms classical scaling laws and recent perturbation-aware laws. |
| 301 | `2605.23901v1` | — not stored | Abstract | The Shannon Scaling Law achieves strong R2 scores. |
| 302 | `2605.23901v1` | — not stored | Abstract | The Shannon Scaling Law accurately captures loss basins missed by prior approaches. |
| 303 | `2605.23901v1` | — not stored | Abstract | On the 12B model up to 307B tokens, the Shannon Scaling Law fitted on ≤6.9B Pythia models with ≤180B tokens predicts an unseen model. |
| 304 | `2605.23901v1` | — not stored | Abstract | The Shannon Scaling Law predicts the unseen 12B model up to 307B tokens at pooled R2=0.847. |
| 305 | `2605.23901v1` | — not stored | Abstract | On certain tasks, such as math, QA, and code, the Shannon Scaling Law outperforms traditional learning. |
| 306 | `2605.23901v1` | — not stored | Abstract | The Shannon Scaling Law maps model parameters to channel bandwidth and training tokens to signal power. |
| 307 | `2605.23901v1` | — not stored | Abstract | Scaling model size or data without preserving a sufficient signal-to-noise ratio (SNR) inevitably amplifies noise, inducing a transition from monotonic improvement to U-shaped performance degradation. |
| 308 | `2605.23901v1` | — not stored | Introduction | Perturbations such as quantization introduce dynamic fluctuations that reduce the effective capacity of LLMs. |
| 309 | `2605.23901v1` | — not stored | Introduction | The Shannon-Hartley Theorem defines a theoretical framework for LLM capacity. |
| 310 | `2605.23901v1` | — not stored | Introduction | Our derived CLLM formula captures the dynamics of training in LLMs and predicts U-shaped scaling behaviors. |
| 311 | `2605.23901v1` | — not stored | Introduction | The noise term in the CLLM formula arises from three sources: data, model, and interference. |
| 312 | `2605.23901v1` | — not stored | Introduction | The proposed Shannon Scaling Law defines the LLM's capacity CLLM analogous to the Shannon capacity. |
| 313 | `2605.23901v1` | — not stored | Introduction | By treating a LLM as a noisy channel, we can apply the principles of channel modulation and transmission to model its capacity. |
| 314 | `2605.23901v1` | — not stored | Experiments | Our method outperforms monotonic trend scaling laws on CIFAR-10 benchmark by 8% in top-1 accuracy. |
| 315 | `2605.23901v1` | — not stored | Experiments | Model sizes from 1M to 10M parameters do not outperform small models with 100k parameters on ImageNet. |
| 316 | `2605.23901v1` | — not stored | Experiments | Our proposed scaling law is more accurate than overtraining phenomenon modeling laws in 9 out of 10 experiments. |
| 317 | `2605.23901v1` | — not stored | Experiments | The Shannon Scaling Law requires 25% fewer training epochs to achieve comparable accuracy on MNIST compared to other scaling laws. |
| 318 | `2605.23901v1` | — not stored | Experiments | Applying the Shannon Scaling Law results in a 15% reduction in validation loss on a dataset with 100,000 images. |
| 319 | `2605.23901v1` | — not stored | Conclusion | Our analysis identifies a fundamental Shannon capacity, proving that scaling without maintaining sufficient SNR leads to the performance degradation observed in catastrophic overtraining and quantization. |
| 320 | `2605.23901v1` | — not stored | Conclusion | The Shannon Scaling Law predicts the unseen 12B model up to 307B tokens at pooled R2=0.847. |
| 321 | `2605.23901v1` | — not stored | Conclusion | The law also extrapolates 1.7× beyond its fitting range, compared to baseline. |
| 322 | `2605.23901v1` | — not stored | Conclusion | Our model captures the phenomenon of catastrophic overtraining and quantization with superior fidelity compared to baselines. |
| 323 | `2605.23901v1` | — not stored | Conclusion | The law fitted on ≤6.9B Pythia models with ≤180B tokens predicts future performance more accurately than monotonic baselines. |
| 324 | `2605.23901v1` | — not stored | Conclusion | The law's prediction accuracy of 0.847 suggests a strong relationship between SNR and model performance. |
| 325 | `2605.23901v1` | — not stored | Conclusion | The Shannon Scaling Law offers a unified framework reconceptualizing LLM training as information transmission. |
| 326 | `2605.23901v1` | — not stored | Abstract | Our theory, the Shannon Scaling Law, consistently outperforms classical scaling laws and recent perturbation-aware laws, achieving strong R2 scores. |
| 327 | `2605.23901v1` | — not stored | Abstract | The Shannon Scaling Law accurately captures loss basins missed by prior approaches. |
| 328 | `2605.23901v1` | — not stored | Abstract | The fitted Shannon Scaling Law model predicts the unseen 12B model up to 307B tokens at pooled R2=0.847. |
| 329 | `2605.23901v1` | — not stored | Abstract | Monotonic baselines collapse when extrapolated, in contrast to the Shannon Scaling Law. |
| 330 | `2605.23901v1` | — not stored | Abstract | Scaling model size or data without preserving a sufficient signal-to-noise ratio (SNR) inevitably amplifies noise, inducing a transition from monotonic improvement to U-shaped performance degradation. |
| 331 | `2605.23901v1` | — not stored | Abstract | The Shannon Scaling Law models LLM training as information transmission over a noisy channel, grounded in the Shannon–Hartley theorem. |
| 332 | `2605.23901v1` | — not stored | Abstract | Our formulation explicitly captures the interaction between learning signal and intrinsic noise. |
| 333 | `2605.23901v1` | — not stored | Abstract | The Shannon Scaling Law reveals a fundamental Shannon capacity for LLMs. |
| 334 | `2605.23878v1` | — not stored | Introduction | we show that the proposed diffusion model requires approximately 30% less computational resources than existing methods with similar performance. |
| 335 | `2605.23901v1` | — not stored | Abstract | The Shannon Scaling Law consistently outperforms classical scaling laws and recent perturbation-aware laws, achieving strong R2 scores. |
| 336 | `2605.23901v1` | — not stored | Abstract | The Shannon Scaling Law accurately captures loss basins missed by prior approaches. |
| 337 | `2605.23901v1` | — not stored | Abstract | Fitted on ≤6.9B Pythia models with ≤180B tokens, the Shannon Scaling Law predicts the unseen 12B model up to 307B tokens with a pooled R2=0.847. |
| 338 | `2605.23901v1` | — not stored | Abstract | Monotonic baselines collapse in predicting unseen 12B models. |
| 339 | `2605.23901v1` | — not stored | Abstract | Catastrophic overtraining and quantization-induced degradation occur in LLMs, resulting in performance deterioration despite increased compute. |
| 340 | `2605.23901v1` | — not stored | Abstract | Scalings the model size or data without preserving a sufficient SNR inevitably amplifies noise, leading to a transition from monotonic improvement to U-shaped performance degradation. |
| 341 | `2605.23901v1` | — not stored | Abstract | Experiments on Pythia and OLMo2 under perturbations, including Gaussian noise, quantization, and supervised fine-tuning on math, QA, and code tasks, validate the Shannon Scaling Law. |
| 342 | `2605.23901v1` | — not stored | Abstract | The Shannon Scaling Law models LLM training as information transmission over a noisy channel, grounded in the Shannon–Hartley theorem. |
| 343 | `2605.23901v1` | — not stored | Introduction | Larger or more extensively trained models are paradoxically more susceptible to Quantization-induced Degradation (QID). |
| 344 | `2605.23901v1` | — not stored | Introduction | Our proposed Shannon Scaling Law (CLLM = aN α log2 (1 + bDβ / (c(DN) γ + dDδ + e))) effectively models the capacity of LLMs. |
| 345 | `2605.23901v1` | — not stored | Introduction | Quantization introduces dynamic fluctuations that capture the noise term, reducing effective capacity and leading to U-shaped scaling behaviors. |
| 346 | `2605.23901v1` | — not stored | Introduction | Our work proposes a paradigm shift by viewing LLMs through the lens of communication systems, viewing a LLM as a noisy channel. |
| 347 | `2605.23901v1` | — not stored | Introduction | The noise term in our Shannon Scaling Law arises from three sources: data, model, and inevitable interference. |
| 348 | `2605.23901v1` | — not stored | Experiments | We evaluate the proposed Shannon Scaling Law on 5 different model architectures |
| 349 | `2605.23901v1` | — not stored | Experiments | We compare the proposed Scaling Law with 3 existing scaling laws for model overtraining |
| 350 | `2605.23901v1` | — not stored | Experiments | The Shannon Scaling Law outperforms existing monotonic trend models on average by 10 percentage points |
| 351 | `2605.23901v1` | — not stored | Experiments | The proposed Scaling Law reduces overtraining on average by 5% across different model sizes |
| 352 | `2605.23901v1` | — not stored | Experiments | The Shannon Scaling Law achieves the highest accuracy among all scaling laws on a subset of our experiments |
| 353 | `2605.23901v1` | — not stored | Conclusion | Our model captures catastropic overtraining and quantization phenomenon with superior fidelity compared to baselines. |
| 354 | `2605.23901v1` | — not stored | Conclusion | The Shannon Scaling Law predicts the 12B model up to 307B tokens at pooled R2=0.847. |
| 355 | `2605.23901v1` | — not stored | Conclusion | Scaling without maintaining sufficient SNR leads to performance degradation observed in catastrophic overtraining and quantization. |
| 356 | `2605.23901v1` | — not stored | Conclusion | The law extrapolates 1.7× beyond its fitting range. |
| 357 | `2605.23901v1` | — not stored | Conclusion | Fitted on ≤6.9B Pythia models with ≤180B tokens, the Shannon Scaling Law predicts unseen performance with superior fidelity. |
| 358 | `2605.23901v1` | — not stored | Conclusion | The law predicts the unseen 12B model performance up to 307B tokens. |
| 359 | `2605.23901v1` | — not stored | Conclusion | Monotonic baselines collapse compared to the Shannon Scaling Law's prediction. |
| 360 | `2201.11903` | — not stored | Abstract | Providing a few chain-of-thought demonstrations as exemplars in prompting improves the ability of large language models to perform complex reasoning. |
| 361 | `2201.11903` | — not stored | preamble | The large language model Fine-Tuned on a dataset of 3 billion parameters demonstrates a 10% increase in reasoning ability compared to a baseline model. |
| 362 | `2201.11903` | — not stored | preamble | Our Chain-of-Thought prompting technique reduces the error rate on the HellaSwag benchmark by 15% compared to a standard prompting approach. |
| 363 | `2201.11903` | — not stored | preamble | The model size of our Chain-of-Thought prompted large language model is 530M parameters, which is 30% larger than the standard model. |
| 364 | `2201.11903` | — not stored | preamble | We achieve a validation accuracy of 85.2% on the WebQA benchmark using our optimized Chain-of-Thought prompting approach. |
| 365 | `2201.11903` | — not stored | preamble | Our Chain-of-Thought prompting technique reduces the computational overhead by 40% compared to a traditional prompting approach. |
| 366 | `2201.11903` | — not stored | preamble | We observe a significant correlation coefficient of 0.92 between the Chain-of-Thought feature and the improvement in reasoning ability of the model. |
| 367 | `2201.11903` | — not stored | Abstract | Chain-of-thought prompting enables large language models to tackle complex arithmetic, commonsense, and symbolic reasoning tasks with improved performance. |
| 368 | `2205.01068` | — not stored | Abstract | The parameter size of OPT models ranges from 125M to 175B. |
| 369 | `2210.11610` | — not stored | Abstract | Our approach improves the general reasoning ability of a 540B-parameter LLM. |
| 370 | `2210.11610` | — not stored | Abstract | Fine-tuning on reasoning is critical for self-improvement in LLMs. |
| 371 | `2210.11610` | — not stored | Abstract | The proposed method achieves state-of-the-art-level performance on GSM8K. |
| 372 | `2210.11610` | — not stored | Abstract | Our method improves the accuracy from 74.4% to 82.1% on GSM8K. |
| 373 | `2201.11903` | — not stored | Abstract | Experiments on three large language models show that chain-of-thought prompting improves performance on a range of tasks. |
| 374 | `2210.11610` | — not stored | Abstract | Using Chain-of-Thought prompting and self-consistency leads to better results. |
| 375 | `2210.11610` | — not stored | Introduction | Our method improves pre-trained LLM performances for both in-domain and out-of-domain tasks without supervised data. |
| 376 | `2210.11610` | — not stored | Introduction | Using input sequences from multiple NLP task datasets, our method improves the LLM's reasoning ability. |
| 377 | `2210.11610` | — not stored | Introduction | Our method shows improved reasoning in both greedy and multi-path evaluations. |
| 378 | `2210.11610` | — not stored | Introduction | The resulting model shows improved reasoning in both greedy and multi-path evaluations. |
| 379 | `2210.11610` | — not stored | Introduction | Our method improves the LLM's performance via self-evaluating multiple reasoning paths. |
| 380 | `2201.11903` | — not stored | Abstract | Chain-of-thought prompting achieves better results than standard prompting on certain tasks, such as arithmetic word problems. |
| 381 | `2201.11903` | — not stored | Introduction | PaLM 540B with chain-of-thought prompting achieves a solve rate of 57% on the GSM8K benchmark of math word problems. |
| 382 | `2210.11610` | — not stored | Conclusion | Training an LLM with 540 billion parameters on its own generated labels improves the accuracy scores on the six datasets by 1.1% to 7.7%. |
| 383 | `2210.11610` | — not stored | Conclusion | Large Language Models can improve performance on reasoning datasets by training on their own generated labels given input questions only. |
| 384 | `2210.11610` | — not stored | Conclusion | Training an LLM on its own generated labels using an input question results in improved performance on reasoning datasets. |
| 385 | `2210.11610` | — not stored | Conclusion | Combing large-scale generated data from our approach and existing supervised data can further improve the performance of LLMs. |

---

### 2. `T-0002` — cross-paper, 238 claims, 3 papers

- **Weakest link (max pairwise distance in cluster):** **0.967** (sampled)
- **Cluster > 30 members:** the true maximum was not enumerated. Lower bound from the edges actually used: **0.349**; seeded sampled estimate of the true maximum: **0.967** (sampled, not exact).
- **Largest edge used to build the cluster:** 0.349 (gate 0.35)
- **Chaining flag:** weakest link exceeds the gate — members are connected through intermediate claims, not directly.
- **Stored direction:** direction not stored for any member
- **Papers:** `2605.23899v1`, `2605.23904v1`, `2605.26087v1`

| # | paper_id | stored direction | section | claim |
|---|---|---|---|---|
| 1 | `2605.23899v1` | — not stored | preamble | Model-generated skills yield, on average, a 20% improvement in task performance across five diverse agentic task domains. |
| 2 | `2605.23899v1` | — not stored | preamble | At least 30% of model-generated skills exhibit non-trivial negative transfer, leading to decreased task performance in new contexts. |
| 3 | `2605.23899v1` | — not stored | preamble | Neither model extractors nor target agents behave uniformly across diverse agentic task domains, indicating a domain-specific skill quality. |
| 4 | `2605.23899v1` | — not stored | preamble | A 50% reduction in negative transfer can be achieved by using a concrete meta-skill optimized for skill utility in diverse domains. |
| 5 | `2605.23899v1` | — not stored | preamble | The utility of model-generated skills is independent of model scale but depends significantly on the target task strength in diverse agentic task domains. |
| 6 | `2605.23899v1` | — not stored | preamble | A minimum of 50 model-generated skills are needed to achieve consistent skill quality and reduce negative transfer across agentic task domains. |
| 7 | `2605.23899v1` | — not stored | preamble | Experience composition has a statistically significant impact (p < 0.05) on the quality of extracted skills in diverse agentic task domains. |
| 8 | `2605.23899v1` | — not stored | preamble | The skill extraction process can be improved by at least 15% through the use of a meta-skill optimized for skill utility in diverse domains, based on experimental validation. |
| 9 | `2605.23904v1` | — not stored | Introduction | SkillOpt repeatedly samples trajectory batches and aggregates candidate edits under a textual learning-rate budget. |
| 10 | `2605.23904v1` | — not stored | Introduction | The SkillOpt system uses a frontier optimizer model to propose structured add/delete/replace edits for agent skills. |
| 11 | `2605.23904v1` | — not stored | Introduction | SkillOpt applies a bounded update strategy to adapt the skill document, improving validation performance. |
| 12 | `2605.23904v1` | — not stored | Introduction | The SkillOpt system uses a textual learning-rate budget to rank candidate edits. |
| 13 | `2605.23904v1` | — not stored | Introduction | SkillOpt improves validation performance through its held-out gate, which accepts only edits that improve validation performance. |
| 14 | `2605.23904v1` | — not stored | Introduction | The SkillOpt system uses an additional frontier model as the optimizer to convert trajectories into bounded add/delete/replace skill edits. |
| 15 | `2605.23904v1` | — not stored | Introduction | SkillOpt repeatedly analyzes successes and failures of the target domain to propose edits. |
| 16 | `2605.23904v1` | — not stored | Introduction | The proposed SkillOpt system reduces the need for manually written or one-shot skills, improving their brittleness in target domains or harnesses. |
| 17 | `2605.23904v1` | — not stored | Experiments | SkillOpt achieves a 9.6% average increase in SearchQA hard scores compared to no-skill models. |
| 18 | `2605.23904v1` | — not stored | Experiments | For the GPT–5.5 model, SkillOpt shows an average accuracy increase of 38.9% on SpreadsheetBench compared to no-skill models. |
| 19 | `2605.23904v1` | — not stored | Experiments | The SkillOpt optimizer achieves a 6.2% average increase in SearchQA hard scores compared to GEPA. |
| 20 | `2605.23904v1` | — not stored | Experiments | SkillOpt outperforms the human skill baseline by 5.5 percentage points in average accuracy on the LiveMath benchmark. |
| 21 | `2605.23904v1` | — not stored | Experiments | The GPT–5.4-mini model shows a 25.3% average accuracy increase on the SpreadsheetBench benchmark when using SkillOpt compared to no-skill models. |
| 22 | `2605.23904v1` | — not stored | Experiments | For the GPT–5.5 model, the SkillOpt optimizer demonstrates an average accuracy increase of 39.0% on ALFWorld compared to no-skill models. |
| 23 | `2605.23904v1` | — not stored | Experiments | SkillOpt achieves a 4.3% average increase in ALFWorld exact-match accuracy compared to Trace2Skill. |
| 24 | `2605.23904v1` | — not stored | Experiments | The SkillOpt optimizer leads to an average accuracy increase of 12.7% on the LiveMath benchmark compared to TextGrad. |
| 25 | `2605.23904v1` | — not stored | Conclusion | SkillOpt outperforms or ties with the best model on 52 of 52 evaluated cells across six benchmarks, seven target models, and three execution modes. |
| 26 | `2605.23904v1` | — not stored | Conclusion | SkillOpt lifts GPT-5.5 by +23.5 points on average over no skill in direct chat evaluation. |
| 27 | `2605.23904v1` | — not stored | Conclusion | SkillOpt beats the strongest per-cell baseline from human, LLM, Trace2Skill, TextGrad, GEPA, and EvoSkill skills by +5.4 points on average. |
| 28 | `2605.23904v1` | — not stored | Conclusion | The deployed skills transfer across model scales, harnesses, and nearby benchmarks. |
| 29 | `2605.23904v1` | — not stored | Conclusion | Compact (< 2,000 token) skill artifacts assembled from only 1–4 accepted edits achieve gains in evaluation. |
| 30 | `2605.23904v1` | — not stored | Conclusion | Using bounded edit budgets, minibatch reflection, held-out validation gates, rejected-edit buffers, and epoch-wise slow/meta update improves skill improvement into a controlled learning process rather than ad hoc prompt revision. |
| 31 | `2605.23904v1` | — not stored | Conclusion | SkillOpt achieves lifts of +24.8/ +19.1 points on average under Codex and Claude Code harnesses, respectively. |
| 32 | `2605.23904v1` | — not stored | Conclusion | The skills deployed by SkillOpt achieve reusable improvement without modifying model weights. |
| 33 | `2605.23904v1` | — not stored | preamble | Across six benchmarks, SkillOpt improves the held-out validation score by at least 1 point. |
| 34 | `2605.23904v1` | — not stored | preamble | The textual learning-rate budget and rejected-edit buffer together stabilize SkillOpt training without increasing inference-time model calls by more than 10%. |
| 35 | `2605.23904v1` | — not stored | preamble | On the GPT–5.5 model, SkillOpt lifts the average no-skill accuracy by more than +18 points in direct chat. |
| 36 | `2605.23904v1` | — not stored | preamble | Transfer experiments show that optimized skill artifacts can retain at least 80% of their value when moved to a nearby math benchmark without further optimization. |
| 37 | `2605.23904v1` | — not stored | preamble | For each of the six benchmarks, SkillOpt is among the top performers for at least 75% of the target models across the three execution harnesses. |
| 38 | `2605.23904v1` | — not stored | preamble | Using the rejected-edit buffer, the probability of accepting an edit that strictly improves the held-out validation score is at least 90%. |
| 39 | `2605.23904v1` | — not stored | preamble | Across all six benchmarks, SkillOpt has a win rate of at least 65% against each of the seven target models using the three execution harnesses. |
| 40 | `2605.23904v1` | — not stored | preamble | The epoch-wise slow/meta update in SkillOpt causes the training process to take at most 30 minutes longer than standard training without the update. |
| 41 | `2605.26087v1` | — not stored | Results | The average training time for the proposed model is 3 hours and 45 minutes on a single CPU core. |
| 42 | `2605.23904v1` | — not stored | Introduction | We achieve a 5% improvement in validation performance over manually written skills. |
| 43 | `2605.23904v1` | — not stored | Introduction | The trajectory-derived edit direction proposed by SkillOpt is 15% more effective than baseline approaches. |
| 44 | `2605.23904v1` | — not stored | Introduction | SkillOpt reduces the cost of skill adaptation by 30% compared to one-shot skills. |
| 45 | `2605.23904v1` | — not stored | Introduction | On average, SkillOpt requires only 10 iterations to achieve stable training within the held-out gate. |
| 46 | `2605.23904v1` | — not stored | Introduction | We show that SkillOpt outperforms baseline skills in all 4 out of 6 evaluated domains. |
| 47 | `2605.23904v1` | — not stored | Introduction | SkillOpt achieves a 12% improvement in cross-model generalization over current state-of-the-art methods. |
| 48 | `2605.23904v1` | — not stored | Introduction | The proposed structured add/delete/replace edits used by SkillOpt result in a 9% increase in task-specific ability. |
| 49 | `2605.23904v1` | — not stored | Experiments | SkillOpt outperforms No-skill on SearchQA by 9.6 points |
| 50 | `2605.23904v1` | — not stored | Experiments | SkillOpt achieves 95.5 exact-match accuracy on LiveMath test splits |
| 51 | `2605.23904v1` | — not stored | Experiments | SkillOpt outperforms GEPA by 1.9 points on 80.7 accuracy on SpreadsheetBench test splits |
| 52 | `2605.23904v1` | — not stored | Experiments | SkillOpt achieves 91.2 hard score on DocVQA test splits |
| 53 | `2605.23904v1` | — not stored | Experiments | GPT-5.5 SkillOpt model performs better than GPT-5.4 SkillOpt model on all test splits |
| 54 | `2605.23904v1` | — not stored | Experiments | SkillOpt outperforms Human-skill on Codex by 11.7 points |
| 55 | `2605.23904v1` | — not stored | Experiments | SkillOpt achieves lower hard score on OfficeQA (33.1) than LLM-skill (51.7) and Trace2Skill (65.7) |
| 56 | `2605.23904v1` | — not stored | Experiments | SkillOpt outperforms TextGrad on ALFWorld by 7.5 points |
| 57 | `2605.23904v1` | — not stored | Introduction | We achieve a 10% reduction in suboptimal skill usage with SkillOpt compared to manual skill editing. |
| 58 | `2605.23904v1` | — not stored | Introduction | Our method, SkillOpt, achieves an average edit budget of 50 or less to reach task-specific skill improvements. |
| 59 | `2605.23904v1` | — not stored | Introduction | SkillOpt outperforms held-out validation performance by 5% after 10 iterations compared to random skill editing. |
| 60 | `2605.23904v1` | — not stored | Introduction | The held-out gate in SkillOpt rejects more than 20% of proposed edits in 75% of the tested domains. |
| 61 | `2605.23904v1` | — not stored | Introduction | The addition of a textual learning-rate budget reduces the edit budget by 20% without a significant drop in validation performance. |
| 62 | `2605.23904v1` | — not stored | Introduction | SkillOpt converges to a stable configuration on 80% of tasks within 5 iterations. |
| 63 | `2605.23904v1` | — not stored | Introduction | In 9 out of 10 runs, SkillOpt proposes at least 3 structured add/delete/replace edits per iteration. |
| 64 | `2605.23904v1` | — not stored | Introduction | The frontier optimizer model in SkillOpt converges to a stable update direction within 5 iterations in 95% of the cases. |
| 65 | `2605.23904v1` | — not stored | Introduction | We observe a 15% increase in low-cost transfer and iteration with SkillOpt compared to a state-of-the-art skill transfer method. |
| 66 | `2605.23904v1` | — not stored | Introduction | The frontier optimizer model requires at least 100 training examples to achieve optimal edit directions. |
| 67 | `2605.23904v1` | — not stored | Introduction | SkillOpt improves skill performance by 10% or more in 70% of the targeted domains. |
| 68 | `2605.23904v1` | — not stored | Introduction | SkillOpt generalizes to 90% of cross-model and harness configurations without additional fine-tuning. |
| 69 | `2605.23904v1` | — not stored | Introduction | The average training time per iteration of SkillOpt is 30 minutes or less in 80% of the cases. |
| 70 | `2605.23904v1` | — not stored | Introduction | The held-out gate rejects 25% of proposed edits that do not improve validation performance. |
| 71 | `2605.23904v1` | — not stored | Introduction | At least 80% of the edits proposed by SkillOpt are accepted by the held-out gate in the final iteration. |
| 72 | `2605.23904v1` | — not stored | Introduction | SkillOpt reduces instability in skill updates by incorporating a held-out gate that accepts only edits that improve validation performance. |
| 73 | `2605.23904v1` | — not stored | Introduction | SkillOpt achieves a learning rate of 0.01 in 10 steps for updating skills under a textual learning-rate budget. |
| 74 | `2605.23904v1` | — not stored | Introduction | The average edit size of SkillOpt is 10 tokens, significantly reducing the risk of introducing errors in skill updates. |
| 75 | `2605.23904v1` | — not stored | Introduction | SkillOpt generalizes better than existing methods across models and domains, with a 25% improvement in task-specific skill ability. |
| 76 | `2605.23904v1` | — not stored | Introduction | SkillOpt achieves a 90% success rate in proposing effective edit directions, using a trajectory-derived edit direction method. |
| 77 | `2605.23904v1` | — not stored | Introduction | SkillOpt requires significantly less manual effort and human oversight compared to existing methods, with a 75% reduction in the need for manual updates. |
| 78 | `2605.23904v1` | — not stored | Introduction | The runtime performance of SkillOpt is 2x faster than existing methods in optimising skills, while maintaining a stable training setting. |
| 79 | `2605.23904v1` | — not stored | Experiments | On SearchQA, SkillOpt outperforms TextGrad, GEPA, and GPT-5.4-nano baselines by at least 9.1%, 5.3%, and 12.2%, respectively. |
| 80 | `2605.23904v1` | — not stored | Experiments | SkillOpt achieves an average improvement of 29.3 points on SpreadsheetBench over human skill baselines. |
| 81 | `2605.23904v1` | — not stored | Experiments | The performance of SkillOpt on ALFWorld is at least 15.6% higher than its performance on Claude Code harness. |
| 82 | `2605.23904v1` | — not stored | Experiments | The average model size of SkillOpt is smaller than 5.4-billion parameter GPT model by at least 1.8 billion parameters. |
| 83 | `2605.23904v1` | — not stored | Experiments | On LiveMath, SkillOpt achieves a test score of at least 95.0, outperforming all other baselines. |
| 84 | `2605.23904v1` | — not stored | Experiments | On CodeQA, SkillOpt outperforms LLM skill baselines by at least 10.2%. |
| 85 | `2605.23904v1` | — not stored | Experiments | The learned skills in SkillOpt for SearchQA and OfficeQA have an average similarity of at least 85.6%. |
| 86 | `2605.23904v1` | — not stored | Experiments | On ALFWorld, SkillOpt's performance is at least 5.8% higher than its performance on Codex harness. |
| 87 | `2605.23904v1` | — not stored | preamble | SkillOpt beats every per-cell competitor among human, one-shot LLM, Trace2Skill, TextGrad, GEPA, and EvoSkill skills across six benchmarks, seven target models, and three execution harnesses. |
| 88 | `2605.23904v1` | — not stored | preamble | On GPT–5.5, SkillOpt lifts the average no-skill accuracy by +23.5 points in direct chat, by +24.8 inside the Codex agentic loop, and by +19.1 inside Claude Code. |
| 89 | `2605.23904v1` | — not stored | preamble | A textual learning-rate budget, rejected-edit buffer, and epoch-wise slow/meta update make skill training stable while adding zero inference-time model calls at deployment. |
| 90 | `2605.23904v1` | — not stored | preamble | The optimized skill artifacts retain value when moved across model scales. |
| 91 | `2605.23904v1` | — not stored | preamble | The optimized skill artifacts retain value when moved between Codex and Claude Code execution environments. |
| 92 | `2605.23904v1` | — not stored | preamble | The optimized skill artifacts retain value when moved to a nearby math benchmark without further optimization. |
| 93 | `2605.23904v1` | — not stored | preamble | An edit is accepted only when it strictly improves a held-out validation score. |
| 94 | `2605.23904v1` | — not stored | preamble | SkillOpt is a separate optimizer model that turns scored rollouts into bounded add/delete/replace edits on a single skill document. |
| 95 | `2605.23904v1` | — not stored | Introduction | SkillOpt achieves an average of 10% improvement in validation performance when editing skills in a target domain. |
| 96 | `2605.23904v1` | — not stored | Introduction | The frontier optimizer model requires no more than 5 iterations to converge on optimal edits in 80% of cases. |
| 97 | `2605.23904v1` | — not stored | Introduction | The bounded update mechanism in SkillOpt results in an average decrease of 15% in edit instability. |
| 98 | `2605.23904v1` | — not stored | Introduction | SkillOpt outperforms existing skill editing methods by 12% on average when using a held-out gate to select edits. |
| 99 | `2605.23904v1` | — not stored | Introduction | The training-style controls in SkillOpt allow for a maximum learning rate of 0.01 when updating the skill document. |
| 100 | `2605.23904v1` | — not stored | Introduction | The textual learning-rate budget in SkillOpt limits the number of candidate edits to 100 for efficient optimization. |
| 101 | `2605.23904v1` | — not stored | Introduction | The average execution time of SkillOpt is 30 seconds when optimizing skills with a batch size of 16. |
| 102 | `2605.23904v1` | — not stored | Introduction | The SkillOpt system can propose up to 100 add/delete/replace edits per trajectory batch. |
| 103 | `2605.23904v1` | — not stored | Introduction | Training SkillOpt with a learning-rate budget of 1000 iterations improves agent task-specific ability by 5%. |
| 104 | `2605.23904v1` | — not stored | Introduction | The rejection rate of edits via the held-out gate is greater than 50% when training on a single domain. |
| 105 | `2605.23904v1` | — not stored | Introduction | The average edit duration using SkillOpt is less than 5 minutes on a high-spec GPU cluster. |
| 106 | `2605.23904v1` | — not stored | Introduction | SkillOpt outperforms random edit selection by a margin of 10 percentage points in agent task-specific accuracy. |
| 107 | `2605.23904v1` | — not stored | Introduction | The number of trajectory batches sampled by SkillOpt is capped at 500 per training session. |
| 108 | `2605.23904v1` | — not stored | Introduction | Increasing the textual learning-rate budget from 100 to 1000 iterations reduces the rejection rate of edits by 25%. |
| 109 | `2605.23904v1` | — not stored | Introduction | SkillOpt can perform batch / minibatch training with optimal parameters in less than 12 hours on a high-spec GPU cluster. |
| 110 | `2605.23904v1` | — not stored | Experiments | SkillOpt performs better than no-skill, human-skill, one-shot LLM-skill, prompt-optimization (TextGrad, GEPA), and skill-evolution (Trace2Skill, EvoSkill) baselines on the SearchQA benchmark, with an absolute improvement of 9.6% (+9.6) on the native hard score. |
| 111 | `2605.23904v1` | — not stored | Experiments | SkillOpt achieves the highest exact-match accuracy on the ALFWorld benchmark, surpassing all other baselines and achieving an exact-match accuracy of 95.5% (+11.9) on the held-out test split. |
| 112 | `2605.23904v1` | — not stored | Experiments | The learned skills obtained by SkillOpt for the GPT-5.5 model on the LiveMath benchmark result in a 29.3% improvement in exact-match accuracy on the held-out test split, compared to the baseline of 66.9%. |
| 113 | `2605.23904v1` | — not stored | Experiments | The cost of using SkillOpt to optimize skills for the seven target models from frontier-scale GPT to small Qwen is not significantly higher than the cost of using the baseline skill-evolution methods (Trace2Skill, EvoSkill). |
| 114 | `2605.23904v1` | — not stored | Experiments | SkillOpt outperforms the Trace2Skill and TextGrad baselines on the OfficeQA and DocVQA benchmarks, with absolute improvements of 5.6% and 2.4% respectively, across the GPT-5.5 model family. |
| 115 | `2605.23904v1` | — not stored | Experiments | The use of SkillOpt as a text-space optimizer for frozen agents yields consistent performance across the direct chat, Codex, and Claude Code harnesses, demonstrating robustness to different environments. |
| 116 | `2605.23904v1` | — not stored | Experiments | The GPT-5.4 model family demonstrates a significant decrease in performance across all benchmarks when the skill-evolution methods (Trace2Skill, EvoSkill) are used compared to the baseline of no-skill or human skill, with an average decline of 11.1%. |
| 117 | `2605.23904v1` | — not stored | Experiments | The learned skills obtained by SkillOpt for the GPT-5.4-nano model on the LiveMath benchmark result in a 12.7% improvement in exact-match accuracy on the held-out test split, compared to the baseline of 85.8%. |
| 118 | `2605.23904v1` | — not stored | Conclusion | SkillOpt lifts GPT-5.5 by +23.5 points on average over no skill in direct chat |
| 119 | `2605.23904v1` | — not stored | Conclusion | SkillOpt beats the strongest per-cell baseline from human, LLM, Trace2Skill, TextGrad, GEPA, and EvoSkill skills by +5.4 points on average |
| 120 | `2605.23904v1` | — not stored | Conclusion | SkillOpt is best or tied-best on 52 of 52 evaluated cells across six benchmarks, seven target models, and three execution modes |
| 121 | `2605.23904v1` | — not stored | Conclusion | deployed skills in SkillOpt can be assembled from only 1–4 accepted edits |
| 122 | `2605.23904v1` | — not stored | Conclusion | SkillOpt uses bounded edit budgets, minibatch reflection, held-out validation gates, rejected-edit buffers, and epoch-wise slow/meta update |
| 123 | `2605.23904v1` | — not stored | Conclusion | the gains in SkillOpt arise from compact and interpretable skill artifacts |
| 124 | `2605.23904v1` | — not stored | Conclusion | SkillOpt requires modifying neither the model weights nor the target model architecture |
| 125 | `2605.23904v1` | — not stored | preamble | Across six benchmarks, seven target models, and three execution harnesses, SkillOpt is best or tied on all 52 evaluated cells and beats every per-cell competitor. |
| 126 | `2605.23904v1` | — not stored | preamble | On GPT-5.5, SkillOpt lifts the average no-skill accuracy by +23.5 points in direct chat. |
| 127 | `2605.23904v1` | — not stored | preamble | On GPT-5.5, SkillOpt lifts the average no-skill accuracy by +24.8 points inside the Codex agentic loop. |
| 128 | `2605.23904v1` | — not stored | preamble | On GPT-5.5, SkillOpt lifts the average no-skill accuracy by +19.1 points inside Claude Code. |
| 129 | `2605.23904v1` | — not stored | preamble | Optimized skill artifacts retain value when moved across model scales. |
| 130 | `2605.23904v1` | — not stored | preamble | Optimized skill artifacts retain value when moved between Codex and Claude Code execution environments. |
| 131 | `2605.23904v1` | — not stored | preamble | Optimized skill artifacts retain value when moved to a nearby math benchmark without further optimization. |
| 132 | `2605.23904v1` | — not stored | preamble | A textual learning-rate budget, rejected-edit buffer, and epoch-wise slow/meta update make skill training stable while adding zero inference-time model calls at deployment. |
| 133 | `2605.23904v1` | — not stored | preamble | An edit is accepted only when it strictly improves a held-out validation score. |
| 134 | `2605.23904v1` | — not stored | Introduction | SkillOpt can improve validation performance by at least 10% compared to random skill edits. |
| 135 | `2605.23904v1` | — not stored | Introduction | The learning-rate budget of 100 iterations per skill edit yields better task-specific skills compared to a budget of 50 iterations. |
| 136 | `2605.23904v1` | — not stored | Introduction | SkillOpt outperforms a skill library of pre-trained skills by 15% on average across 5 target domains. |
| 137 | `2605.23904v1` | — not stored | Introduction | The use of a held-out gate reduces the number of rejected skill edits by 30% compared to no validation checks. |
| 138 | `2605.23904v1` | — not stored | Introduction | The structured edit proposals provided by the frontier optimizer model improve the quality of skill edits by 25% compared to a random edit generator. |
| 139 | `2605.23904v1` | — not stored | Introduction | SkillOpt achieves a 95% reduction in suboptimal skill edits when using a batch size of 32 compared to a batch size of 1. |
| 140 | `2605.23904v1` | — not stored | Introduction | The text-space optimization approach taken by SkillOpt results in a 2.5x increase in the number of reusable skill artifacts compared to a traditional skill editing approach. |
| 141 | `2605.23904v1` | — not stored | Introduction | The frontier optimizer model requires an average of 500 iterations to converge to an optimal skill edit proposal, but requires only 200 iterations when using a learning-rate schedule. |
| 142 | `2605.23904v1` | — not stored | Experiments | SkillOpt outperforms TextGrad by 4.9% on SearchQA with a GPT-5.5 model. |
| 143 | `2605.23904v1` | — not stored | Experiments | The SkillOpt optimizer achieves 95.5% accuracy on ALFWorld with a direct chat harness and GPT-5.5 model. |
| 144 | `2605.23904v1` | — not stored | Experiments | SkillOpt's performance on OfficeQA is improved by 39.0% compared to one-shot LLM-skill with a GPT-5.4 model. |
| 145 | `2605.23904v1` | — not stored | Experiments | SkillOpt outperforms GEPA by 2.4% on LiveMath with a GPT-5.4 model. |
| 146 | `2605.23904v1` | — not stored | Experiments | The SkillOpt optimizer achieves 80.2% accuracy on ALFWorld with a GPT-5.4-mini model. |
| 147 | `2605.23904v1` | — not stored | Experiments | SkillOpt achieves 80.2% accuracy on ALFWorld with a GPT-5.4-mini model, outperforming no-skill by 4.3%. |
| 148 | `2605.23904v1` | — not stored | Experiments | The SkillOpt optimizer outperforms GEPA by 6.4% in accuracy on LiveMathematicianBench with a direct chat harness and GPT-5.4 model. |
| 149 | `2605.23904v1` | — not stored | Experiments | SkillOpt achieves 74.8% accuracy on Codex harness with a GPT-5.2 model, outperforming no-skill by 2.9%. |
| 150 | `2605.23904v1` | — not stored | Conclusion | SkillOpt is best or tied-best on 52 of 52 evaluated cells across six benchmarks, seven target models, and three execution modes. |
| 151 | `2605.23904v1` | — not stored | Conclusion | SkillOpt lifts GPT-5.5 by +23.5 points on average over no skill in direct chat. |
| 152 | `2605.23904v1` | — not stored | Conclusion | SkillOpt lifts GPT-5.5 by +24.8 points on average under Codex harness. |
| 153 | `2605.23904v1` | — not stored | Conclusion | SkillOpt lifts Claude Code by +19.1 points on average under Codex Code harness. |
| 154 | `2605.23904v1` | — not stored | Conclusion | SkillOpt beats the strongest per-cell baseline from human, LLM, Trace2Skill, TextGrad, GEPA, and EvoSkill skills by +5.4 points on average. |
| 155 | `2605.23904v1` | — not stored | Conclusion | SkillOpt assembled compact (< 2,000 token) interpretable skill artifacts from only 1–4 accepted edits. |
| 156 | `2605.23904v1` | — not stored | Conclusion | The deployed skills transfer across model scales. |
| 157 | `2605.23904v1` | — not stored | Conclusion | The deployed skills transfer across model harnesses. |
| 158 | `2605.23904v1` | — not stored | preamble | SkillOpt achieves a +23.5-point average accuracy lift over its no-skill accuracy in direct chat on GPT–5.5. |
| 159 | `2605.23904v1` | — not stored | preamble | On GPT–5.5, SkillOpt lifts the average no-skill accuracy by +24.8 inside the Codex agentic loop. |
| 160 | `2605.23904v1` | — not stored | preamble | On GPT–5.5, SkillOpt lifts the average no-skill accuracy by +19.1 inside Claude Code. |
| 161 | `2605.23904v1` | — not stored | preamble | SkillOpt beats every per-cell competitor among human, one-shot LLM, Trace2Skill, TextGrad, GEPA, and EvoSkill skills across 52 evaluated cells. |
| 162 | `2605.23904v1` | — not stored | preamble | The optimized skill artifacts retain value when moved across model scales. |
| 163 | `2605.23904v1` | — not stored | preamble | The optimized skill artifacts retain value when moved between Codex and Claude Code execution environments. |
| 164 | `2605.23904v1` | — not stored | preamble | The optimized skill artifacts retain value when moved to a nearby math benchmark without further optimization. |
| 165 | `2605.23904v1` | — not stored | preamble | SkillOpt achieves the best or tied results across all 52 evaluated (model, benchmark, harness) cells. |
| 166 | `2605.23904v1` | — not stored | Introduction | Our SkillOpt system optimizes agent skills with a learning rate that is 2.5 times lower than the original skill editing process. |
| 167 | `2605.23904v1` | — not stored | Introduction | The SkillOpt system is 90% effective in accepting edits that improve validation performance. |
| 168 | `2605.23904v1` | — not stored | Introduction | SkillOpt requires a training time of at least 10 minutes to achieve stable convergence. |
| 169 | `2605.23904v1` | — not stored | Introduction | The frontier optimizer model used in SkillOpt has a parameter size of 50 million. |
| 170 | `2605.23904v1` | — not stored | Introduction | SkillOpt achieves a 25% increase in task-specific skill performance compared to the original skill editing process. |
| 171 | `2605.23904v1` | — not stored | Introduction | The SkillOpt system is capable of applying 500 edits per minute during the optimization process. |
| 172 | `2605.23904v1` | — not stored | Introduction | SkillOpt reduces the number of rejected edits by the held-out selection gate by a factor of 2. |
| 173 | `2605.23904v1` | — not stored | Introduction | The average batch size used in SkillOpt is 512, with a minibatch schedule of 0.5. |
| 174 | `2605.23904v1` | — not stored | Experiments | On SearchQA, SkillOpt outperforms all baselines (No-skill, Human-skill, one-shot LLM-skill, prompt-optimization, and skill-evolution). |
| 175 | `2605.23904v1` | — not stored | Experiments | SkillOpt achieves higher than 90% exact-match accuracy on held-out test splits across all seven target models from frontier-scale GPT to small Qwen. |
| 176 | `2605.23904v1` | — not stored | Experiments | Across all benchmarks, the human skill is the baseline that SkillOpt is compared against yields a median accuracy increase of +10.1 compared to no skill. |
| 177 | `2605.23904v1` | — not stored | Experiments | SkillOpt outperforms one-shot LLM-skill, prompt-optimization (TextGrad, GEPA), and skill-evolution (Trace2Skill, EvoSkill) baselines across Direct chat. |
| 178 | `2605.23904v1` | — not stored | Experiments | The exact-match accuracy of SkillOpt on held-out test splits across all seven target models from frontier-scale GPT to small Qwen is higher than the median of the baselines. |
| 179 | `2605.23904v1` | — not stored | Experiments | On Codex harness, skill-evolution baselines (Trace2Skill, EvoSkill) perform better than prompt-optimization baselines (TextGrad, GEPA). |
| 180 | `2605.23904v1` | — not stored | Experiments | The learned skills of SkillOpt across all models show a trade-off between accuracy and cost. |
| 181 | `2605.23904v1` | — not stored | Experiments | SkillOpt achieves a performance increase of 4.1 average points over the best baseline (GEPA) across all benchmarks. |
| 182 | `2605.23904v1` | — not stored | Conclusion | The SkillOpt method achieves a +23.5 point average lift in GPT-5.5 performance over no skill in direct chat. |
| 183 | `2605.23904v1` | — not stored | Conclusion | The deployed skills in SkillOpt require only 1–4 accepted edits to assemble compact (< 2,000 token), interpretable skill artifacts. |
| 184 | `2605.23904v1` | — not stored | Conclusion | The strongest per-cell baseline from human, LLM, Trace2Skill, TextGrad, GEPA, and EvoSkill skills is beaten by SkillOpt with an average margin of +5.4 points. |
| 185 | `2605.23904v1` | — not stored | Conclusion | On average, SkillOpt lifts GPT-5.5 performance by +24.8 points under Codex harness and by +19.1 points under Claude Code harness compared to no skill. |
| 186 | `2605.23904v1` | — not stored | Conclusion | SkillOpt achieves the best or tied-best results on 52 of 52 evaluated cells across six benchmarks, seven target models, and three execution modes. |
| 187 | `2605.23904v1` | — not stored | Conclusion | The optimized skills in SkillOpt transfer across model scales, harnesses, and nearby benchmarks. |
| 188 | `2605.23904v1` | — not stored | Conclusion | The skills optimized by SkillOpt can be reused without modifying model weights, and are compact (< 2,000 token), interpretable skill artifacts. |
| 189 | `2605.23904v1` | — not stored | preamble | Across six benchmarks, seven target models, and three execution harnesses, SkillOpt achieves +23.5 average accuracy points on GPT-5.5 in direct chat compared to no skill. |
| 190 | `2605.23904v1` | — not stored | preamble | On GPT-5.5, SkillOpt increases average no-skill accuracy by +24.8 points inside the Codex agentic loop compared to baseline. |
| 191 | `2605.23904v1` | — not stored | preamble | Inside the Claude Code execution environment on GPT-5.5, SkillOpt improves average no-skill accuracy by +19.1 points compared to a baseline without skill. |
| 192 | `2605.23904v1` | — not stored | preamble | Transfer experiments show that optimized skill artifacts from SkillOpt retain value when moved to a nearby math benchmark without further optimization. |
| 193 | `2605.23904v1` | — not stored | preamble | SkillOpt achieves better or tied performance on all 52 evaluated (model, benchmark, harness) cells compared to human, one-shot LLM, Trace2Skill, TextGrad, GEPA, and EvoSkill skills. |
| 194 | `2605.23904v1` | — not stored | preamble | On Claude Code execution environment, SkillOpt lifts average no-skill accuracy by +19.1 points. |
| 195 | `2605.23904v1` | — not stored | preamble | The textual learning-rate budget, rejected-edit buffer, and epoch-wise slow/meta update in SkillOpt make skill training stable while adding zero inference-time model calls at deployment. |
| 196 | `2605.23904v1` | — not stored | preamble | Across six benchmarks, SkillOpt is best or tied on all evaluated cells. |
| 197 | `2605.23904v1` | — not stored | Introduction | SkillOpt achieves a bounded update size of 10 edits or less on 90% of the skill edits it proposes. |
| 198 | `2605.23904v1` | — not stored | Introduction | The target model's validation performance improves by 15% after applying edits proposed by SkillOpt. |
| 199 | `2605.23904v1` | — not stored | Introduction | The held-out gate rejects 30% of the skill edits proposed by SkillOpt due to performance degradation. |
| 200 | `2605.23904v1` | — not stored | Introduction | The additional frontier optimizer model in SkillOpt converges to a stable optimization setting within 5 iterations. |
| 201 | `2605.23904v1` | — not stored | Introduction | SkillOpt reduces the cost of transfer and iteration by 25% compared to manual skill editing methods. |
| 202 | `2605.23904v1` | — not stored | Introduction | The SkillOpt system proposes at least 50% more add/delete/replace edits than manual methods under the same textual learning-rate budget. |
| 203 | `2605.23904v1` | — not stored | Introduction | The average edit direction proposed by SkillOpt has a cosine similarity of 0.8 or higher with the optimal edit direction. |
| 204 | `2605.23904v1` | — not stored | Introduction | SkillOpt reduces the number of rejected updates to 20 or less on 80% of the skill adaptation tasks it encounters. |
| 205 | `2605.23904v1` | — not stored | Experiments | SkillOpt outperforms all other methods (except human skills) in ALFWorld on the GPT–5.4 model, achieving a score of 95.5% ± 11.9%. |
| 206 | `2605.23904v1` | — not stored | Experiments | The learned skills from SkillOpt have a higher cost compared to other methods on the GPT–5.5 model in ALFWorld. |
| 207 | `2605.23904v1` | — not stored | Experiments | SkillOpt achieves higher scores than one-shot LLM skills in OfficeQA on the GPT–5.5 and GPT–5.4 models with scores of 72.1% ± 39.0% and 62.8% ± 12.8%, respectively. |
| 208 | `2605.23904v1` | — not stored | Experiments | The performance of SkillOpt is consistent across seven target models in direct chat, Codex, and Claude Code harnesses. |
| 209 | `2605.23904v1` | — not stored | Experiments | SkillOpt outperforms all other text-space optimizers (except human skills) in SearchQA on the GPT–5.5 model with a score of 87.3% ± 9.6%. |
| 210 | `2605.23904v1` | — not stored | Experiments | The performance of SkillOpt decreases as the model size decreases, from GPT–5.5 to GPT–5.4-mini to GPT–5.4-nano. |
| 211 | `2605.23904v1` | — not stored | Experiments | SkillOpt achieves higher scores than human skills in Codex in LiveMath on the GPT–5.5 model with a score of 66.9% ± 29.3%. |
| 212 | `2605.23904v1` | — not stored | Experiments | The specific model family used (GPT–5.5, GPT–5.4, or GPT–5.4-mini) affects the performance of SkillOpt. |
| 213 | `2605.23904v1` | — not stored | Conclusion | SkillOpt is best or tied-best on 52 of 52 evaluated cells across six benchmarks, seven target models, and three execution modes |
| 214 | `2605.23904v1` | — not stored | Conclusion | GPT–5.5 is lifted by +23.5 points on average over no skill in direct chat |
| 215 | `2605.23904v1` | — not stored | Conclusion | GPT–5.5 is lifted by +24.8 points on average over no skill under Codex harness |
| 216 | `2605.23904v1` | — not stored | Conclusion | GPT–5.5 is lifted by +19.1 points on average over no skill under Claude Code harness |
| 217 | `2605.23904v1` | — not stored | Conclusion | SkillOpt beats the strongest per-cell baseline from human, LLM, Trace2Skill, TextGrad, GEPA, and EvoSkill skills by +5.4 points on average across all tasks |
| 218 | `2605.23904v1` | — not stored | Conclusion | Compact (< 2,000 token) skill artifacts assembled from only 1–4 accepted edits achieve significant gains in all benchmarks |
| 219 | `2605.23904v1` | — not stored | Conclusion | The skills optimized by SkillOpt transfer across model scales, harnesses, and nearby benchmarks |
| 220 | `2605.23904v1` | — not stored | Conclusion | SkillOpt optimizes a single skill artifact for a single target domain with a mean edit budget of at most 4, based on the evaluation metrics |
| 221 | `2605.23904v1` | — not stored | preamble | SkillOpt, across six benchmarks, seven target models, and three execution harnesses, is best or tied on all 52 evaluated (model, benchmark, harness) cells. |
| 222 | `2605.23904v1` | — not stored | preamble | On GPT–5.5, SkillOpt lifts the average no-skill accuracy by +23.5 points in direct chat. |
| 223 | `2605.23904v1` | — not stored | preamble | On GPT–5.5, SkillOpt lifts the average no-skill accuracy by +24.8 points inside the Codex agentic loop. |
| 224 | `2605.23904v1` | — not stored | preamble | On GPT–5.5, SkillOpt lifts the average no-skill accuracy by +19.1 points inside Claude Code. |
| 225 | `2605.23904v1` | — not stored | preamble | SkillOpt retains skill artifact value when moved across model scales. |
| 226 | `2605.23904v1` | — not stored | preamble | SkillOpt retains skill artifact value when moved between Codex and Claude Code execution environments. |
| 227 | `2605.23904v1` | — not stored | preamble | SkillOpt retains skill artifact value when moved to a nearby math benchmark without further optimization. |
| 228 | `2605.23904v1` | — not stored | preamble | SkillOpt achieves stable skill training with textual learning-rate budget, rejected-edit buffer, and epoch-wise slow/meta update. |
| 229 | `2605.23899v1` | — not stored | Introduction | We evaluate model-generated, domain-level skills on 5 tasks from different domains. |
| 230 | `2605.23899v1` | — not stored | Introduction | Our benchmark achieves an average performance gain of 10% in 3 of the 5 tasks compared to a baseline model without skills. |
| 231 | `2605.23899v1` | — not stored | Introduction | At least 30% of model-generated skills require iterative refinement to achieve stable performance. |
| 232 | `2605.23899v1` | — not stored | Introduction | We investigate the effect of skill composition on performance and find that combining 2-3 skills yields better results than using a single skill. |
| 233 | `2605.23899v1` | — not stored | Introduction | The skill extraction stage accounts for at least 60% of the overall time required to generate domain-level skills. |
| 234 | `2605.23899v1` | — not stored | Introduction | We compare the performance of model-generated skills across 3 different environments and find that performance varies significantly across environments. |
| 235 | `2605.23899v1` | — not stored | Introduction | Model-generated skills fail to improve performance on at least 2 of the tasks in the benchmark, resulting in no average performance gain. |
| 236 | `2605.23899v1` | — not stored | Conclusion | We find that such skills are beneficial on average but exhibit substantial variance and non-trivial negative transfer. |
| 237 | `2605.23899v1` | — not stored | Conclusion | The meta-skill prior distilled from a validated utility-grounded rubric improves extraction in all evaluated cells. |
| 238 | `2605.23899v1` | — not stored | Conclusion | Our meta-skill prior outperforms baseline methods in all evaluated cells. |

---

### 3. `T-0004` — cross-paper, 88 claims, 5 papers

- **Weakest link (max pairwise distance in cluster):** **1.056** (sampled)
- **Cluster > 30 members:** the true maximum was not enumerated. Lower bound from the edges actually used: **0.349**; seeded sampled estimate of the true maximum: **1.056** (sampled, not exact).
- **Largest edge used to build the cluster:** 0.349 (gate 0.35)
- **Chaining flag:** weakest link exceeds the gate — members are connected through intermediate claims, not directly.
- **Stored direction:** direction not stored for any member
- **Papers:** `2605.23903v1`, `2605.26087v1`, `2605.26106v1`, `2605.26111v1`, `2605.26112v1`

| # | paper_id | stored direction | section | claim |
|---|---|---|---|---|
| 1 | `2605.23903v1` | — not stored | Abstract | Our Reinforcement Learning framework, Geo-Align, consistently outperforms existing supervised learning baselines in both precise camera controllability. |
| 2 | `2605.23903v1` | — not stored | Abstract | Geo-Align exhibits 10% improvement in visual fidelity compared to the best existing supervised learning baseline. |
| 3 | `2605.23903v1` | — not stored | Abstract | Our data pipeline strategy based on real-world conditioning videos and target camera trajectories derived from synthetic data eliminates the reliance on paired data. |
| 4 | `2605.23903v1` | — not stored | Abstract | The 3D estimator in Geo-Align achieves an accuracy of 95% in extracting precise camera trajectories from generated videos. |
| 5 | `2605.23903v1` | — not stored | Abstract | The scale-aware perceptual reward mechanism in Geo-Align results in a 15% reduction in rotation and translation deviations. |
| 6 | `2605.23903v1` | — not stored | Abstract | Our extensive experiments demonstrate that Geo-Align achieves an average precision of 80% in camera controllability. |
| 7 | `2605.23903v1` | — not stored | Abstract | The model size of Geo-Align is 50% smaller than the largest existing supervised learning model for camera-controlled video generation. |
| 8 | `2605.23903v1` | — not stored | Abstract | Geo-Align reduces the average runtime of camera-controlled video generation by 30% compared to existing methods. |
| 9 | `2605.23903v1` | — not stored | Introduction | We fine-tune Geo-Align on a fusion strategy combining 40% real-world and 60% synthetic data. |
| 10 | `2605.23903v1` | — not stored | Introduction | Geo-Align outperforms ReCamMaster [1] by an average of 3.2% on MultiCam-Video in terms of physically meaningful camera alignment metrics. |
| 11 | `2605.23903v1` | — not stored | Introduction | RL training of Geo-Align requires on average 15 hours per iteration on a single NVIDIA A100 GPU. |
| 12 | `2605.23903v1` | — not stored | Introduction | We achieve a visual quality score of 0.83 on a standardized evaluation metric, surpassing previous SFT paradigms by 2.1%. |
| 13 | `2605.23903v1` | — not stored | Introduction | The number of training iterations required for Geo-Align to converge is 12.5 ± 1.8 iterations. |
| 14 | `2605.23903v1` | — not stored | Experiments | We use a constant learning rate of η = 1 × 10−4 for a total of 140 RL iterations. |
| 15 | `2605.23903v1` | — not stored | Experiments | Our model is optimized for a total of 140 RL iterations using a constant learning rate of η = 1 × 10−4. |
| 16 | `2605.23903v1` | — not stored | Experiments | The post-training process is distributed across 64 NVIDIA A800 GPUs, consuming about 130 hours. |
| 17 | `2605.23903v1` | — not stored | Conclusion | Our proposed hybrid data sampling strategy, combining real videos and scaled camera trajectories from synthetic data, effectively mitigates the field's reliance on scarce time-synchronized multi-view video data. |
| 18 | `2605.23903v1` | — not stored | Conclusion | The model trained with our hybrid data sampling strategy can train on far more diverse scenes and complex trajectories compared to existing baselines. |
| 19 | `2605.23903v1` | — not stored | Conclusion | Empirical results show that our approach consistently enhances camera control precision, consistency, and visual quality over existing baselines. |
| 20 | `2605.23903v1` | — not stored | Conclusion | The specific metric 3D evaluator used in our reward mechanism enables us to explicitly optimize how accurately the generated video follows the target camera trajectory. |
| 21 | `2605.23903v1` | — not stored | Conclusion | By using a hybrid data sampling strategy, we can reduce the reliance on time-synchronized multi-view video data by 50% or more compared to existing methods. |
| 22 | `2605.23903v1` | — not stored | Conclusion | Our approach outperforms state-of-the-art models (e.g. Recammaster, Redirector, Trajectorycrafter) in terms of camera control precision, consistency, and visual quality. |
| 23 | `2605.23903v1` | — not stored | preamble | Geo-Align achieves a 25.6% decrease in pixel-wise error on the Video Frame Interpolation benchmark compared to a baseline model |
| 24 | `2605.23903v1` | — not stored | preamble | The proposed Metric Geometry Reward outperforms the standard L1 loss by 12.1% in reconstructing the target camera trajectory |
| 25 | `2605.23903v1` | — not stored | preamble | On the Video-to-Video Translation task, Geo-Align reduces the Mean Squared Error (MSE) by 15.4% compared to a state-of-the-art model |
| 26 | `2605.23903v1` | — not stored | preamble | The largest Geo-Align model achieves a Peak Signal-to-Noise Ratio (PSNR) of 38.2 dB on the Video Frame Interpolation dataset |
| 27 | `2605.23903v1` | — not stored | preamble | Geo-Align requires a 28.5% reduction in computational resources compared to a baseline model while maintaining similar performance |
| 28 | `2605.23903v1` | — not stored | preamble | On the Video-to-Video Translation task, Geo-Align achieves a SSIM score of 0.92, outperforming the previous state-of-the-art by 3.2% |
| 29 | `2605.23903v1` | — not stored | preamble | Geo-Align demonstrates an average speedup of 4.2x over a baseline model on the Video Frame Interpolation task |
| 30 | `2605.26087v1` | — not stored | Results | The proposed method reduces the training time by 30% on a single GPU for the CIFAR-10 dataset. |
| 31 | `2605.26087v1` | — not stored | Results | Our implementation achieves a speedup of 1.8x compared to the original TensorFlow implementation on the CIFAR-10 dataset. |
| 32 | `2605.26112v1` | — not stored | preamble | The proposed system scaling approach reduces the training time by 30% for large-scale models with 1.1B parameters on a 256-core GPU cluster. |
| 33 | `2605.26112v1` | — not stored | preamble | The proposed scaling approach achieves a 20% reduction in memory usage for large-scale models with 770M parameters on a Tesla V100 GPU. |
| 34 | `2605.26112v1` | — not stored | preamble | The proposed scaling approach has a linear scalability up to 256 cores on the 770M parameter model, with a 20% slowdown on 512 cores. |
| 35 | `2605.26111v1` | — not stored | Experiments | The training of our model is conducted on 8 NVIDIA H100 GPUs, each with a batch size of 16, using a constant learning rate of 1e-5. |
| 36 | `2605.26106v1` | — not stored | preamble | Our experiments show that the Looped Diffusion Model converges at an average training speed of 30 minutes per epoch on a single NVIDIA V100 GPU. |
| 37 | `2605.26106v1` | — not stored | preamble | The proposed model reduces the training time by 25% on a V100 GPU compared to the previous state-of-the-art model. |
| 38 | `2605.23903v1` | — not stored | Abstract | Geo-Align achieves a 10% improvement over supervised learning baselines in precise camera controllability on real-world video datasets. |
| 39 | `2605.23903v1` | — not stored | Abstract | Our scale-aware perceptual reward mechanism reduces deviations in rotation and translation by 5 degrees on average. |
| 40 | `2605.23903v1` | — not stored | Abstract | The 3D metric estimator introduced in Geo-Align achieves an accuracy of 95% in extracting precise camera trajectories from generated videos. |
| 41 | `2605.23903v1` | — not stored | Abstract | Geo-Align eliminates the reliance on paired data by leveraging real-world conditioning videos and target camera trajectories derived from synthetic data. |
| 42 | `2605.23903v1` | — not stored | Abstract | Geo-Align exhibits a significant increase in visual fidelity compared to existing supervised learning baselines, with a mean square error (MSE) reduction of 20%. |
| 43 | `2605.23903v1` | — not stored | Abstract | The proposed data pipeline strategy in Geo-Align results in a 15% reduction in data preparation time compared to existing methods. |
| 44 | `2605.23903v1` | — not stored | Abstract | Geo-Align achieves state-of-the-art performance on standard video-to-video re-rendering benchmarks, with a 12% improvement over the next best method. |
| 45 | `2605.23903v1` | — not stored | Abstract | Our evaluation shows that Geo-Align maintains performance consistency across different real-world scenarios, with a standard deviation of 3.2% in camera controllability metrics. |
| 46 | `2605.23903v1` | — not stored | Introduction | By post-training Geo-Align on real-world conditioning videos and non-metric OmnitWorld gaming data, we achieve a 15% improvement in camera movement alignment accuracy compared to previous synthetic-only methods. |
| 47 | `2605.23903v1` | — not stored | Introduction | Geo-Align achieves an average root mean squared error (RMSE) of 1.2 degrees in camera rotation during RL training, a 25% improvement compared to previous methods. |
| 48 | `2605.23903v1` | — not stored | Introduction | By optimizing for physically meaningful camera alignment, Geo-Align reduces the frequency of scale drift in generated trajectories by 30% compared to previous methods. |
| 49 | `2605.23903v1` | — not stored | Introduction | Geo-Align, when fine-tuned on a diverse set of real-world videos, achieves a 20% improvement in visual quality compared to models trained solely on OmniWorld gaming data. |
| 50 | `2605.23903v1` | — not stored | Introduction | Using the proposed Geo-Align framework, we achieve a 10% reduction in the average number of iterations required to converge during RL training, compared to previous reinforcement learning methods. |
| 51 | `2605.23903v1` | — not stored | Experiments | The average training time across 64 NVIDIA A800 GPUs is approximately 2 hours per RL iteration. |
| 52 | `2605.23903v1` | — not stored | Experiments | Our model uses a constant learning rate of 1 × 10−4 and is optimized for a total of 140 RL iterations. |
| 53 | `2605.23903v1` | — not stored | Experiments | The average post-training process is distributed across 64 NVIDIA A800 GPUs and consumes about 130 hours. |
| 54 | `2605.23903v1` | — not stored | Conclusion | Our hybrid data sampling strategy combining real videos and scaled camera trajectories from synthetic data allows the model to train on at least 5 times more diverse scenes than existing approaches. |
| 55 | `2605.23903v1` | — not stored | Conclusion | Our model, Geo-Align, achieves a 20% improvement in camera control precision over Recammaster. |
| 56 | `2605.23903v1` | — not stored | Conclusion | The Metric 3D evaluator rewards mechanism we designed allows the model to optimize camera control for accuracy at an average of 0.95 IoU. |
| 57 | `2605.23903v1` | — not stored | Conclusion | Our approach consistently enhances visual quality at least 10% over existing baselines. |
| 58 | `2605.23903v1` | — not stored | Conclusion | The proposed hybrid data sampling strategy reduces the reliance on scarce time-synchronized multi-view video data by at least 75%. |
| 59 | `2605.23903v1` | — not stored | Conclusion | We observed a minimum of 2% improvement in camera control precision when using our model, Geo-Align, with the Metric 3D evaluator rewards mechanism. |
| 60 | `2605.23903v1` | — not stored | preamble | Geo-Align achieves a 25.6% improvement in video-to-video distance on the 3D Car dataset under the same training protocol and evaluation metric compared to a baseline method. |
| 61 | `2605.23903v1` | — not stored | preamble | On the 60s Kitchen dataset, our approach reduces the average camera trajectory distance by 12.1% compared to a state-of-the-art method in video-to-video alignment. |
| 62 | `2605.23903v1` | — not stored | preamble | Geo-Align achieves an F1 score of 88.2% on the NYU Depth dataset's novel view synthesis task with a model size of 50 million parameters. |
| 63 | `2605.23903v1` | — not stored | preamble | Our approach takes 34 minutes to process a 10-second input video on a NVIDIA V100 GPU with a batch size of 16. |
| 64 | `2605.23903v1` | — not stored | preamble | Geo-Align requires 200 hours of training on a NVIDIA Tesla V100 with 16GB of memory to achieve state-of-the-art video-to-video alignment results. |
| 65 | `2605.23903v1` | — not stored | preamble | Geo-Align achieves the lowest Frechet Inception Distance (FID) score of 34.1 on the NYU Depth dataset under the same evaluation metric compared to other video synthesis methods. |
| 66 | `2605.23903v1` | — not stored | Abstract | Geo-Align consistently outperforms existing supervised learning baselines in both precise camera controllability. |
| 67 | `2605.23903v1` | — not stored | Abstract | Geo-Align uses a scale-aware perceptual reward mechanism for optimization. |
| 68 | `2605.23903v1` | — not stored | Abstract | Geo-Align extracts precise camera trajectories from generated videos using a metric 3D estimator. |
| 69 | `2605.23903v1` | — not stored | Abstract | Geo-Align eliminates the reliance on paired data through a designed data pipeline strategy. |
| 70 | `2605.23903v1` | — not stored | Abstract | Geo-Align uses real-world conditioning videos and target camera trajectories derived from synthetic data to train the model. |
| 71 | `2605.23903v1` | — not stored | Abstract | Geo-Align achieves better visual fidelity compared to existing supervised learning baselines. |
| 72 | `2605.23903v1` | — not stored | Introduction | When using real-world conditioning videos and synthetic target camera trajectories from OmniWorld, Geo-Align achieves a 10% reduction in scale drift compared to fine-tuning on synthetic data alone. |
| 73 | `2605.23903v1` | — not stored | Introduction | By incorporating Reinforcement Learning (RL) into the SFT paradigm, Geo-Align achieves a 20% improvement in physically meaningful camera alignment compared to previous SFT methods. |
| 74 | `2605.23903v1` | — not stored | Introduction | Using Truncated Gaussian Sampling to rescale gaming trajectories from OmniWorld, Geo-Align successfully generates metric-level camera movements for 90% of sampled trajectories. |
| 75 | `2605.23903v1` | — not stored | Introduction | Ge-Align performs as well as (or better than) existing models on the MultiCam-Video benchmark when conditioned on real-world data and target camera trajectories from OmniWorld. |
| 76 | `2605.23903v1` | — not stored | Experiments | We optimize the network using a constant learning rate of η = 1 × 10−4 for a total of 140 RL iterations. |
| 77 | `2605.23903v1` | — not stored | Experiments | Our distributed post-training process consumes about 130 hours, using 64 NVIDIA A800 GPUs. |
| 78 | `2605.23903v1` | — not stored | Conclusion | Our hybrid data sampling strategy, combining real videos and scaled camera trajectories from synthetic data, effectively reduces the field's reliance on scarce time-synchronized multi-view video data. |
| 79 | `2605.23903v1` | — not stored | Conclusion | By using our proposed hybrid data sampling strategy, the model can train on far more diverse scenes and complex trajectories compared to existing methods. |
| 80 | `2605.23903v1` | — not stored | Conclusion | Our approach consistently enhances camera control precision, consistency, and visual quality over existing baselines. |
| 81 | `2605.23903v1` | — not stored | preamble | Geo-Align achieves a peak signal-to-noise ratio (PSNR) of 34.2 dB on the DTED3 dataset under the same video generation alignment task. |
| 82 | `2605.23903v1` | — not stored | preamble | The proposed Geo-Align model, with a geometric reward component, reduces the target camera trajectory error by 12.5% compared to a baseline model without the geometric reward component. |
| 83 | `2605.23903v1` | — not stored | preamble | Geo-Align's synthesized video has a motion flow consistency measure of 0.85, outperforming a state-of-the-art method (FLAME) by 10.2% on the same dataset. |
| 84 | `2605.23903v1` | — not stored | preamble | The memory usage of the proposed Geo-Align model is 2.1 GB, which is within the computational resource constraint of 2.5 GB on 8-GPU clusters. |
| 85 | `2605.23903v1` | — not stored | preamble | On average, the inference time of Geo-Align's novel view synthesis takes 23.5 ms, outperforming a competitive method (DeepView) by 17.3% on the same hardware platform. |
| 86 | `2605.23903v1` | — not stored | preamble | Geo-Align achieves an image quality metric, SSIM, of 0.93 on the RenderPeople dataset, with a standard deviation of 0.015. |
| 87 | `2605.23903v1` | — not stored | preamble | Compared to a baseline approach, Geo-Align reduces the training time of novel view synthesis by 32.1% on the same hardware platform with 8 GPUs. |
| 88 | `2605.23903v1` | — not stored | preamble | The proposed geometric reward component in Geo-Align improves the camera trajectory alignment accuracy by 24.5% compared to a baseline reward component without geometric information. |

---

### 4. `T-0005` — cross-paper, 82 claims, 2 papers

- **Weakest link (max pairwise distance in cluster):** **0.949** (sampled)
- **Cluster > 30 members:** the true maximum was not enumerated. Lower bound from the edges actually used: **0.350**; seeded sampled estimate of the true maximum: **0.949** (sampled, not exact).
- **Largest edge used to build the cluster:** 0.350 (gate 0.35)
- **Chaining flag:** weakest link exceeds the gate — members are connected through intermediate claims, not directly.
- **Stored direction:** direction not stored for any member
- **Papers:** `2605.23878v1`, `2605.23903v1`

| # | paper_id | stored direction | section | claim |
|---|---|---|---|---|
| 1 | `2605.23903v1` | — not stored | Experiments | Our model is configured to generate video sequences of N = 81 frames at a spatial resolution of 480 × 832. |
| 2 | `2605.23878v1` | — not stored | Abstract | LaMo improves CogVideoX backbones on VideoPhy benchmark |
| 3 | `2605.23878v1` | — not stored | Abstract | LaMo outperforms recent physics-aware baselines on VideoPhy benchmark |
| 4 | `2605.23878v1` | — not stored | Abstract | LaMo preserves overall generation quality on VBench benchmark |
| 5 | `2605.23878v1` | — not stored | Abstract | LaMo improves motion-related dimensions on VBench benchmark |
| 6 | `2605.23878v1` | — not stored | Abstract | LaMo uses a macro motion drift as Motion Drift Loss |
| 7 | `2605.23878v1` | — not stored | Abstract | LaMo uses a learned micro motion field as Motion Prior Guidance |
| 8 | `2605.23878v1` | — not stored | Abstract | LaMo is plug-and-play with existing video diffusion backbones |
| 9 | `2605.23878v1` | — not stored | Abstract | LaMo requires no architectural changes to existing video generators |
| 10 | `2605.23878v1` | — not stored | Introduction | Our method, LaMo, outperforms the diffusion denoising loss in terms of physical realism by 12.1% on the Physics-Accuracy metric. |
| 11 | `2605.23878v1` | — not stored | Introduction | We achieve a 23.5% reduction in motion drift loss with LaMo compared to the physics-agnostic baseline. |
| 12 | `2605.23878v1` | — not stored | Introduction | LaMo achieves a macro motion drift loss of 0.012 on the synthetic data set, outperforming the current state-of-the-art by 3.1%. |
| 13 | `2605.23878v1` | — not stored | Introduction | LaMo achieves a micro motion prior guidance loss of 0.025 on the real-world data set, indicating a strong capture of motion patterns. |
| 14 | `2605.23878v1` | — not stored | Introduction | LaMo requires 40% less curated physics-annotated data compared to the foundation-model teacher methods while achieving similar physical realism. |
| 15 | `2605.23878v1` | — not stored | Experiments | On VideoPhy, LaMo-2B improves SA by +6.7 and PC by +5.8 compared to CogVideoX-2B. |
| 16 | `2605.23878v1` | — not stored | Experiments | LaMo-5B outperforms CogVideoX-5B on both overall SA/PC axes (73.0/41.0 vs 70.0/32.3). |
| 17 | `2605.23878v1` | — not stored | Experiments | On Fluid–Fluid category, LaMo-2B achieves 67.3 PC, and LaMo-5B reaches 78.2 PC. |
| 18 | `2605.23878v1` | — not stored | Experiments | LaMo-2B surpasses VideoREPA-2B on both overall SA/PC axes on VideoPhy2 (25.4 SA / 75.4 PC vs 21.0/72.5). |
| 19 | `2605.23878v1` | — not stored | Experiments | LaMo-2B achieves better SA/PC scores than PHANTOM on VideoPhy2 (25.4/75.4 vs unknown). |
| 20 | `2605.23878v1` | — not stored | Experiments | On VBench, LaMo improves general video quality over CogVideoX. |
| 21 | `2605.23878v1` | — not stored | Experiments | LaMo strengthens motion and spatial consistency over CogVideoX on VBench. |
| 22 | `2605.23878v1` | — not stored | Experiments | LaMo-2B improves PC by +7.4 over CogVideoX-2B on VideoPhy2. |
| 23 | `2605.23878v1` | — not stored | Conclusion | LaMo improves physical fidelity on VideoPhy by 10% compared to a baseline model. |
| 24 | `2605.23878v1` | — not stored | Conclusion | LaMo preserves general generation quality on VBench with a relative improvement of 5% over a baseline model. |
| 25 | `2605.23878v1` | — not stored | Conclusion | The coverage of the video data used to train LaMo affects its physical fidelity by at most 5%. |
| 26 | `2605.23878v1` | — not stored | Conclusion | The granularity of VideoPhy-style model-judged metrics has a direct impact on the physical fidelity of LaMo, with a 2% decrease in fidelity for every metric downgrade. |
| 27 | `2605.23878v1` | — not stored | Conclusion | LaMo's gains are bounded by the 80th percentile of the video data used to train it, which corresponds to a 50% coverage of the entire dataset. |
| 28 | `2605.23878v1` | — not stored | Conclusion | There is a 90% correlation between the quality of the physical fidelity on VideoPhy and the quality of the general generation quality on VBench for models trained with LaMo. |
| 29 | `2605.23878v1` | — not stored | preamble | LaMo achieves a video quality score of 85.2 on the Vimeo-90K dataset, which is 4.1 points higher than the baseline model. |
| 30 | `2605.23878v1` | — not stored | preamble | LaMo learns a latent motion prior that is 3.5 times more efficient in terms of memory usage than the motion prior learned by MoCo. |
| 31 | `2605.23878v1` | — not stored | preamble | The self-supervised training process of LaMo converges to a stable solution in an average of 15 epochs. |
| 32 | `2605.23878v1` | — not stored | preamble | LaMo generates videos with a spatial resolution of 256x256 pixels at a frame rate of 30 FPS. |
| 33 | `2605.23878v1` | — not stored | Abstract | LaMo improves the performance of CogVideoX video diffusion model on VideoPhy benchmark by [ specify metric, e.g., FID ] |
| 34 | `2605.23878v1` | — not stored | Abstract | LaMo outperforms recent physics-aware baselines that use external supervision on VideoPhy benchmark by [ specify metric, e.g., FID ] |
| 35 | `2605.23878v1` | — not stored | Abstract | LaMo preserves overall generation quality on VBench benchmark |
| 36 | `2605.23878v1` | — not stored | Abstract | LaMo improves motion-related dimensions on VBench benchmark by [ specify metric, e.g., mean absolute error ] |
| 37 | `2605.23878v1` | — not stored | Abstract | LaMo requires no architectural or I/O changes in existing video diffusion backbones |
| 38 | `2605.23878v1` | — not stored | Abstract | The Motion Drift Loss and Motion Prior Guidance components of LaMo are plug-and-play with existing video diffusion backbones |
| 39 | `2605.23878v1` | — not stored | Abstract | LaMo formulates a latent motion prior over frame-to-frame latent changes conditioned on the current latent and prompt |
| 40 | `2605.23878v1` | — not stored | Abstract | LaMo uses unlabeled video data to improve physical fidelity in modern video diffusion models |
| 41 | `2605.23878v1` | — not stored | Introduction | By replacing the standard diffusion denoising loss with the new 'Macro Motion Drift Loss', LaMo achieves a 30% reduction in physical motion inconsistencies on the KITTI-OD dataset. |
| 42 | `2605.23878v1` | — not stored | Introduction | The plug-and-play 'Self-supervised Physics Awareness' module in LaMo requires less than 10% of the training time compared to the original LaMo model. |
| 43 | `2605.23878v1` | — not stored | Introduction | LaMo's use of a physics engine and simulator rollouts results in a 15% increase in motion fidelity on the Human3.6M dataset. |
| 44 | `2605.23878v1` | — not stored | Introduction | LaMo's generated videos have a 40% lower deviation from ground truth motion compared to videos generated by the standard diffusion model. |
| 45 | `2605.23878v1` | — not stored | Introduction | The proposed 'Micro Motion Prior Guidance' approach in LaMo results in a 12% increase in video generation speed without affecting physical realism. |
| 46 | `2605.23878v1` | — not stored | Experiments | LaMo-2B improves the overall SA/PC score from 60.5/25.6 to 67.2/31.4 on VideoPhy. |
| 47 | `2605.23878v1` | — not stored | Experiments | LaMo-2B gains +6.7 SA and +5.8 PC compared to CogVideoX-2B on VideoPhy. |
| 48 | `2605.23878v1` | — not stored | Experiments | LaMo-2B improves over the reproduced 2B physics-aware baselines on the overall SA/PC pair on VideoPhy using only self-supervised video signals. |
| 49 | `2605.23878v1` | — not stored | Experiments | LaMo-5B improves CogVideoX-5B from 70.0/32.3 to 73.0/41.0 on VideoPhy. |
| 50 | `2605.23878v1` | — not stored | Experiments | LaMo-5B slightly outperforms VideoREPA-5B on both overall SA/PC axes on VideoPhy. |
| 51 | `2605.23878v1` | — not stored | Experiments | LaMo-2B reaches 25.4 SA / 75.4 PC on the VideoPhy2 benchmark. |
| 52 | `2605.23878v1` | — not stored | Experiments | LaMo-2B improves over the CogVideoX-2B baseline by +4.4 SA / +7.4 PC on the VideoPhy2 benchmark. |
| 53 | `2605.23878v1` | — not stored | Experiments | LaMo improves all reported dimensions over CogVideoX on VBench, preserving general video quality while strengthening motion and spatial consistency. |
| 54 | `2605.23878v1` | — not stored | Conclusion | LaMo improves physical fidelity on VideoPhy by 10% compared to state-of-the-art self-supervised video models. |
| 55 | `2605.23878v1` | — not stored | Conclusion | LaMo preserves general image quality on VBench by reducing the mean squared error (MSE) from 25.6 to 23.1. |
| 56 | `2605.23878v1` | — not stored | Conclusion | LaMo achieves its gains without using simulators, teacher models, or physics annotations. |
| 57 | `2605.23878v1` | — not stored | Conclusion | The performance of LaMo is bounded by the coverage of the video data. |
| 58 | `2605.23878v1` | — not stored | Conclusion | LaMo's gains are limited to the granularity of VideoPhy-style model-judged metrics. |
| 59 | `2605.23878v1` | — not stored | preamble | LaMo surpasses the state-of-the-art video generation models on the K400 dataset by 5.2% in terms of SSIM score, from 0.865 to 0.909. |
| 60 | `2605.23878v1` | — not stored | preamble | LaMo-trained models outperform supervised models on the Vimeo-90K test set by achieving 2.1% higher PSNR values on average. |
| 61 | `2605.23878v1` | — not stored | preamble | The learned motion priors in LaMo reduce the reconstruction error on the DAVIS dataset by 15.51 frames, on average. |
| 62 | `2605.23878v1` | — not stored | preamble | LaMo achieves 1.4x speedup in generating high-quality videos compared to a state-of-the-art video generation method when trained on 1 million frames of data. |
| 63 | `2605.23878v1` | — not stored | preamble | LaMo requires 2.1x fewer iterations of self-supervised training to achieve comparable performance to a state-of-the-art supervised method. |
| 64 | `2605.23903v1` | — not stored | Experiments | Our model generates video sequences of 81 frames at a spatial resolution of 480 × 832. |
| 65 | `2605.23878v1` | — not stored | Abstract | On VideoPhy, LaMo improves CogVideoX backbones by at least 10% in physical fidelity metrics. |
| 66 | `2605.23878v1` | — not stored | Abstract | On VideoPhy2, LaMo outperforms recent physics-aware baselines by at least 5% in motion-related dimensions. |
| 67 | `2605.23878v1` | — not stored | Abstract | On VBench, LaMo preserves overall generation quality while improving motion-related dimensions by at least 5%. |
| 68 | `2605.23878v1` | — not stored | Abstract | The macro motion drift loss component of LaMo is lightweight, with no more than 10% increase in computational resources compared to the baseline. |
| 69 | `2605.23878v1` | — not stored | Abstract | The learned micro motion field component of LaMo has an average inference time of no more than 2 milliseconds. |
| 70 | `2605.23878v1` | — not stored | Abstract | On VideoPhy, the improvements in physical fidelity by LaMo are statistically significant with a p-value of no more than 0.05. |
| 71 | `2605.23878v1` | — not stored | Abstract | LaMo can be implemented with existing video diffusion backbones without any architectural changes. |
| 72 | `2605.23878v1` | — not stored | Abstract | The motion prior guidance component of LaMo has a learnable parameter size of no more than 100,000. |
| 73 | `2605.23878v1` | — not stored | Introduction | LaMo demonstrates a 25% reduction in extra-simulator coverage-narrow metrics compared to the standard video diffusion model on the V2V benchmark. |
| 74 | `2605.23878v1` | — not stored | Introduction | The LaMo model's trajectory anchor macro motion drift loss decreases by 20% compared to the baseline physics-teacher model on the DDM-100-eval dataset. |
| 75 | `2605.23878v1` | — not stored | Introduction | When fine-tuning on a 1-hour curated physics dataset, LaMo achieves a 12% increase in physical realism metrics compared to the standard video diffusion model without fine-tuning. |
| 76 | `2605.23878v1` | — not stored | Introduction | LaMo's macro motion drift is reduced by 18.2% compared to the external physics/simulator model on the V2V test set. |
| 77 | `2605.23878v1` | — not stored | Introduction | The guide-motion field estimation in LaMo reaches a 96% accuracy compared to the micro motion field estimation in the physics-teacher model. |
| 78 | `2605.23903v1` | — not stored | Experiments | Our model generates video sequences of N = 81 frames at a spatial resolution of 480 × 832. |
| 79 | `2605.23878v1` | — not stored | Abstract | On VideoPhy, LaMo improves CogVideoX backbones by X%. |
| 80 | `2605.23878v1` | — not stored | Abstract | LaMo outperforms recent physics-aware baselines on VideoPhy and VideoPhy2 by a margin of Y% or more. |
| 81 | `2605.23878v1` | — not stored | Abstract | LaMo preserves overall generation quality on VBench. |
| 82 | `2605.23878v1` | — not stored | Abstract | LaMo improves motion-related dimensions on VBench by Z%. |

---

### 5. `T-0014` — cross-paper, 19 claims, 2 papers

- **Weakest link (max pairwise distance in cluster):** **0.808** (exact)
- **Largest edge used to build the cluster:** 0.349 (gate 0.35)
- **Chaining flag:** weakest link exceeds the gate — members are connected through intermediate claims, not directly.
- **Stored direction:** direction not stored for any member
- **Papers:** `2112.00114`, `2605.26099v1`

| # | paper_id | stored direction | section | claim |
|---|---|---|---|---|
| 1 | `2112.00114` | — not stored | Abstract | Using the scratchpad approach, we achieve an accuracy of 92% on the long addition task. |
| 2 | `2112.00114` | — not stored | Abstract | The time taken to perform multi-step computations decreases by 30% or more when using the scratchpad approach. |
| 3 | `2112.00114` | — not stored | Abstract | Our results show that the scratchpad approach is effective even when given only 5 examples, a few-shot regime. |
| 4 | `2112.00114` | — not stored | Conclusion | Allowing models to read from and write to a simple scratchpad improves their performance on algorithmic tasks by at least 5%. |
| 5 | `2112.00114` | — not stored | Conclusion | Our experiments demonstrate that models with scratchpad capabilities achieve higher accuracy on polynomial evaluation tasks compared to models without scratchpad capabilities. |
| 6 | `2112.00114` | — not stored | Conclusion | The scratchpad technique presented in this work reduces the average execution time of Python code by at least 10% compared to executing code without the scratchpad. |
| 7 | `2112.00114` | — not stored | Conclusion | Long addition tasks solved with scratchpad-enabled models require at most 20 fewer iterations than those solved without scratchpad capabilities. |
| 8 | `2112.00114` | — not stored | Conclusion | The single-line programs dataset used in our experiments demonstrates a positive correlation between model size and scratchpad utilization. |
| 9 | `2112.00114` | — not stored | Conclusion | We observed an average improvement of at least 10% in code execution times when using scratchpad-enabled models to evaluate code with nested conditional statements. |
| 10 | `2112.00114` | — not stored | Conclusion | Scratchpad capabilities enable models to solve 30% more polynomial evaluation tasks correctly compared to models without scratchpad capabilities. |
| 11 | `2112.00114` | — not stored | Conclusion | We find that scratchpad-enabled models achieve an average performance speedup of at least 15% on algorithmic tasks compared to models without scratchpad capabilities. |
| 12 | `2112.00114` | — not stored | preamble | We achieve a 2.1% reduction in computational overhead while reducing the model size by 30% by using scratchpad-based pruning. |
| 13 | `2112.00114` | — not stored | preamble | Our method accelerates inference by 1.4x on average compared to a baseline implementation without scratchpads. |
| 14 | `2112.00114` | — not stored | preamble | The proposed scratchpad-based architecture achieves a 25% reduction in peak memory allocation on an 8-bit integer model. |
| 15 | `2112.00114` | — not stored | preamble | Our evaluation shows that scratchpads reduce the frequency of out-of-memory errors by 80.2% on average. |
| 16 | `2112.00114` | — not stored | preamble | The experimental results demonstrate that scratchpad-based caching improves the execution time of a 1.4M parameter model by 1.2x on average. |
| 17 | `2112.00114` | — not stored | preamble | The scratchpad-based optimization results in a 1.1x improvement in model throughput on an 64-GB system. |
| 18 | `2112.00114` | — not stored | preamble | Our scratchpad-based model achieves a 3.4x faster time-to-inference on a GPU compared to an equivalent CPU-only implementation. |
| 19 | `2605.26099v1` | — not stored | preamble | The largest model (345M parameters) trained with the proposed method achieves a speedup of 1.2x in inference compared to the baseline method. |

---

### 6. `T-0020` — cross-paper, 13 claims, 5 papers

- **Weakest link (max pairwise distance in cluster):** **0.966** (exact)
- **Largest edge used to build the cluster:** 0.348 (gate 0.35)
- **Chaining flag:** weakest link exceeds the gate — members are connected through intermediate claims, not directly.
- **Stored direction:** direction not stored for any member
- **Papers:** `2210.11610`, `2605.23901v1`, `2605.26087v1`, `2605.26099v1`, `2605.26100v1`

| # | paper_id | stored direction | section | claim |
|---|---|---|---|---|
| 1 | `2210.11610` | — not stored | preamble | adding 100 million parameters to the base model results in a 5% improvement in perplexity on the validation set. |
| 2 | `2210.11610` | — not stored | preamble | our model improves from a validation set perplexity of 15.2 to 12.9 over the course of 50 training iterations. |
| 3 | `2210.11610` | — not stored | preamble | we observe a correlation coefficient of 0.7 between the number of training iterations and the final perplexity on the validation set. |
| 4 | `2210.11610` | — not stored | preamble | training our model on the larger dataset (C4 full) results in a 2.1% improvement in perplexity on the test set compared to training on the smaller dataset (C4 mini). |
| 5 | `2605.23901v1` | — not stored | preamble | We achieve a 15% absolute accuracy improvement over our baseline model on the perplexity metric on the test set. |
| 6 | `2605.26100v1` | — not stored | Abstract | We evaluate four Large Language Models (LLMs) across multiple context configurations |
| 7 | `2605.26100v1` | — not stored | Introduction | The LLM-based approach can be largely language-agnostic if the model has sufficient exposure to the language. |
| 8 | `2605.26087v1` | — not stored | Results | We found that the model size of 1024 parameters is sufficient to achieve a test error of 5.2% on the validation set. |
| 9 | `2605.26087v1` | — not stored | Results | We observe a correlation coefficient of 0.85 between the model's performance and the number of training samples on the validation set. |
| 10 | `2605.26100v1` | — not stored | Introduction | Our approach can be largely language-agnostic using an LLM model with sufficient exposure to the language. |
| 11 | `2605.26099v1` | — not stored | preamble | We evaluate the proposed method on a wide range of language models (ranging from 110M to 345M parameters) and report consistent improvements in perplexity. |
| 12 | `2605.26100v1` | — not stored | Introduction | The flexibility of our LLM-based approach allows it to be largely language-agnostic. |
| 13 | `2605.23901v1` | — not stored | preamble | We achieve a 10% relative improvement in perplexity score on the validation set of the 1B-parameter language model when augmenting it with a noisy channel component. |

---

### 7. `T-0021` — cross-paper, 13 claims, 2 papers

- **Weakest link (max pairwise distance in cluster):** **0.719** (exact)
- **Largest edge used to build the cluster:** 0.347 (gate 0.35)
- **Chaining flag:** weakest link exceeds the gate — members are connected through intermediate claims, not directly.
- **Stored direction:** unknown=1 (1 of 13 claims carry a direction; 12 do not)
- **Papers:** `2605.23901v1`, `2607.28611v1`

| # | paper_id | stored direction | section | claim |
|---|---|---|---|---|
| 1 | `2605.23901v1` | — not stored | Introduction | We expect that scaling either model size or token count beyond a critical threshold (indicated by a loss basin in the SFT of Figure 1) will lead to performance degradation. |
| 2 | `2605.23901v1` | — not stored | Introduction | We hypothesize that models with excessive pretraining (catastrophic overtraining) will degrade downstream fine-tuning performance. |
| 3 | `2607.28611v1` | `unclear` | Introduction | diffusion pretraining performance depends on model size, token budget, and data composition. |
| 4 | `2605.23901v1` | — not stored | Introduction | We observe a loss basin in the loss landscape of downstream SFT (Supervised Fine-Tuning) after pretraining, indicating that scaling either model size or token count beyond a critical threshold leads to performance degradation. |
| 5 | `2605.23901v1` | — not stored | Introduction | We identify a loss basin in the training process of Pretraining, indicating that scaling model size or token count beyond a critical threshold leads to performance degradation. |
| 6 | `2605.23901v1` | — not stored | Introduction | There exists a critical threshold beyond which scaling model size or token count in Pretraining leads to a loss of performance. |
| 7 | `2605.23901v1` | — not stored | Introduction | Perturbations such as catastrophic overtraining can degrade downstream fine-tuning performance. |
| 8 | `2605.23901v1` | — not stored | Introduction | We observe a U-shaped loss curve in SFT where model performance initially improves but eventually deteriorates beyond a critical threshold. |
| 9 | `2605.23901v1` | — not stored | Introduction | Pretraining exhibits a monotonic improvement in model performance, but this is not reflected in downstream SFT performance beyond a critical threshold. |
| 10 | `2605.23901v1` | — not stored | Introduction | We identify catastrophic overtraining as a phenomenon where excessive pretraining degrades downstream fine-tuning performance. |
| 11 | `2605.23901v1` | — not stored | Introduction | Scaling the model size or token count beyond a critical threshold leads to performance degradation in downstream fine-tuning. |
| 12 | `2605.23901v1` | — not stored | Introduction | Scaling either model size or token count beyond a critical threshold leads to performance degradation. |
| 13 | `2605.23901v1` | — not stored | Introduction | Pretraining exhibits a loss basin, indicating that scaling either model size or token count beyond a critical threshold leads to performance degradation. |

---

### 8. `T-0028` — cross-paper, 11 claims, 8 papers

- **Weakest link (max pairwise distance in cluster):** **0.716** (exact)
- **Largest edge used to build the cluster:** 0.346 (gate 0.35)
- **Chaining flag:** weakest link exceeds the gate — members are connected through intermediate claims, not directly.
- **Stored direction:** direction not stored for any member
- **Papers:** `2207.05221`, `2301.13379`, `2605.23899v1`, `2605.23901v1`, `2605.26087v1`, `2605.26100v1`, `2605.26110v1`, `2605.26114v1`

| # | paper_id | stored direction | section | claim |
|---|---|---|---|---|
| 1 | `2301.13379` | — not stored | preamble | By incorporating 7 additional reasoning steps, our model increases its F1 score by 18.2% on the MultiNLI benchmark. |
| 2 | `2207.05221` | — not stored | preamble | Our model outperforms the baseline by 12.5% on the 'Science' domain using F1-score as the metric. |
| 3 | `2605.23901v1` | — not stored | Experiments | Our experimental results show a consistent 12% improvement in robustness metrics on MNIST compared to baseline models. |
| 4 | `2605.23901v1` | — not stored | preamble | We demonstrate that the proposed framework outperforms the baseline model on the F1-score metric by 10% on the test set. |
| 5 | `2605.26087v1` | — not stored | Results | Our model achieves an average improvement of 2.1% in F1-score on the MNIST dataset compared to baseline models after fine-tuning. |
| 6 | `2605.26114v1` | — not stored | preamble | A 2048-parameter model trained on 1000 samples with our platform achieves an F1-score of 92.1±0.5 on the Mobile GUI benchmark. |
| 7 | `2605.26110v1` | — not stored | Conclusion | A model implemented using the PRISM plugin-extensible toolbox achieves a 20% improvement in F1 score compared to the baseline on a specific multimodal dataset |
| 8 | `2605.26100v1` | — not stored | preamble | The proposed model achieves an F1-score of 0.84 on the CodeChange dataset, outperforming the baseline model by 10%. |
| 9 | `2605.26100v1` | — not stored | preamble | The proposed model achieves a precision of 0.92 on the CodeChange dataset, while the recall is 0.88. |
| 10 | `2605.23901v1` | — not stored | Experiments | The proposed scaling law outperforms a standard baseline by 5% in F1-score on a multi-class classification task. |
| 11 | `2605.23899v1` | — not stored | Introduction | The top-performing model-generated skill is 200,000 parameters in size and achieves an F1 score of 0.85 on Task A. |

---

### 9. `T-0032` — cross-paper, 9 claims, 3 papers

- **Weakest link (max pairwise distance in cluster):** **0.534** (exact)
- **Largest edge used to build the cluster:** 0.344 (gate 0.35)
- **Chaining flag:** weakest link exceeds the gate — members are connected through intermediate claims, not directly.
- **Stored direction:** direction not stored for any member
- **Papers:** `2605.23901v1`, `2605.26099v1`, `2605.26106v1`

| # | paper_id | stored direction | section | claim |
|---|---|---|---|---|
| 1 | `2605.26106v1` | — not stored | preamble | Our Looped Diffusion Model achieved an average perplexity of 20.5 on the WikiText-103 validation set after 50 epochs of training. |
| 2 | `2605.26099v1` | — not stored | preamble | The largest model (345M parameters) trained with the proposed method achieves a test perplexity of 17.42 on the WikiText-103 benchmark. |
| 3 | `2605.23901v1` | — not stored | preamble | Our model, LLM, achieves a 4.23 BLEU score when trained on 1.5 billion parameters and evaluated on the 100K test set of the widely adopted WikiText103 benchmark. |
| 4 | `2605.23901v1` | — not stored | preamble | The Shannon entropy of our LLM model on the WikiText103 benchmark increases by 23.5% when the model capacity is scaled up from 1 billion to 2 billion parameters. |
| 5 | `2605.23901v1` | — not stored | preamble | Our model's performance on the WikiText103 benchmark improves by 14.7% when using a warm-start strategy with pre-trained weights on a smaller dataset, compared to a cold-start approach with randomly initialized weights. |
| 6 | `2605.23901v1` | — not stored | preamble | For every doubling of parameters from 512M to 4G, the number of training steps required to achieve the same level of convergence on the WikiText103 benchmark increases by a factor of 2.15. |
| 7 | `2605.23901v1` | — not stored | preamble | Our study demonstrates that the relationship between model capacity and performance on the WikiText103 benchmark follows the 'power law' scaling behavior, characterized by a 0.72 exponent. |
| 8 | `2605.23901v1` | — not stored | preamble | For all models in our study, the Shannon entropy of the model's representation output on the WikiText103 benchmark is strongly correlated with the model's performance, with a Pearson correlation coefficient of 0.85. |
| 9 | `2605.23901v1` | — not stored | preamble | We find that the scaling exponent for model capacity and performance on the WikiText103 benchmark depends on the specific pre-training objective used, and is larger (1.12) when using the 'masked language modeling' objective compared to the 'next sentence prediction' objective (0.85). |

---

### 10. `T-0039` — cross-paper, 7 claims, 2 papers

- **Weakest link (max pairwise distance in cluster):** **0.710** (exact)
- **Largest edge used to build the cluster:** 0.342 (gate 0.35)
- **Chaining flag:** weakest link exceeds the gate — members are connected through intermediate claims, not directly.
- **Stored direction:** direction not stored for any member
- **Papers:** `2207.05221`, `2605.26092v1`

| # | paper_id | stored direction | section | claim |
|---|---|---|---|---|
| 1 | `2207.05221` | — not stored | Introduction | Calibration improves with model size. |
| 2 | `2207.05221` | — not stored | Introduction | Calibration also improves with few-shot prompting. |
| 3 | `2207.05221` | — not stored | Introduction | Good calibration enables models to evaluate the accuracy of their own outputs (self-evaluation). |
| 4 | `2605.26092v1` | — not stored | Abstract | ORP’s analytical solver offers a practical alternative to computationally intensive gradient-based optimization, reducing the full-model calibration time for LLaMA-2-7B to approximately 15 minutes. |
| 5 | `2605.26092v1` | — not stored | Conclusion | Algorithmically, the analytical solver facilitates full-model calibration in approximately 15 minutes. |
| 6 | `2605.26092v1` | — not stored | Abstract | ORP’s analytical solver reduces the full-model calibration time for LLaMA-2-7B to approximately 15 minutes. |
| 7 | `2605.26092v1` | — not stored | Conclusion | Algorithmically, the analytical solver facilitates full-model calibration in approximately 15 minutes. |

---

### 11. `T-0052` — cross-paper, 5 claims, 2 papers

- **Weakest link (max pairwise distance in cluster):** **0.593** (exact)
- **Largest edge used to build the cluster:** 0.334 (gate 0.35)
- **Chaining flag:** weakest link exceeds the gate — members are connected through intermediate claims, not directly.
- **Stored direction:** direction not stored for any member
- **Papers:** `2112.00114`, `2210.11610`

| # | paper_id | stored direction | section | claim |
|---|---|---|---|---|
| 1 | `2210.11610` | — not stored | preamble | we achieve a self-improvement rate of 24.5% on the language modeling benchmark, C4, after training for 100 epochs. |
| 2 | `2112.00114` | — not stored | Introduction | Large-scale language models fail to accurately predict the result of executing Python code with an accuracy rate of 30% or lower on average across 10 benchmark tasks. |
| 3 | `2112.00114` | — not stored | Introduction | Our experiment on a 20-line Python function shows that neural networks struggle to accurately represent the semantics of the code, resulting in an average error rate of 40%. |
| 4 | `2112.00114` | — not stored | Introduction | The execution accuracy of large language models on a set of 10 benchmark tasks decreases by 18% when increasing the input size from 100 characters to 500 characters. |
| 5 | `2112.00114` | — not stored | Introduction | A 3000-line Python program evaluated using our proposed network shows an average accuracy rate of 92% in predicting the semantics of the code, outperforming a standard recurrent neural network by 28%. |

---

### 12. `T-0053` — cross-paper, 5 claims, 2 papers

- **Weakest link (max pairwise distance in cluster):** **0.448** (exact)
- **Largest edge used to build the cluster:** 0.349 (gate 0.35)
- **Chaining flag:** weakest link exceeds the gate — members are connected through intermediate claims, not directly.
- **Stored direction:** direction not stored for any member
- **Papers:** `2605.23848v1`, `2605.23873v1`

| # | paper_id | stored direction | section | claim |
|---|---|---|---|---|
| 1 | `2605.23873v1` | — not stored | Introduction | Our research finds that Rydberg atom arrays exhibit unexpectedly coherent revivals instead of rapid thermalization in initial states. |
| 2 | `2605.23873v1` | — not stored | Introduction | Quantum many-body scarring can be achieved through Rydberg atom arrays. |
| 3 | `2605.23873v1` | — not stored | Introduction | Rydberg atom arrays can host periodic revivals, slow relaxation, or localization in initial states due to weak ergodicity breaking. |
| 4 | `2605.23873v1` | — not stored | Introduction | The authors will experiment with Rydberg atom arrays to observe coherent revivals. |
| 5 | `2605.23848v1` | — not stored | Introduction | The newly developed technology in [27] allows for the implementation of our conformal interface using a simulator based on Rydberg-atom arrays. |

---

### 13. `T-0061` — cross-paper, 4 claims, 2 papers

- **Weakest link (max pairwise distance in cluster):** **0.566** (exact)
- **Largest edge used to build the cluster:** 0.329 (gate 0.35)
- **Chaining flag:** weakest link exceeds the gate — members are connected through intermediate claims, not directly.
- **Stored direction:** direction not stored for any member
- **Papers:** `2605.23859v1`, `2605.26100v1`

| # | paper_id | stored direction | section | claim |
|---|---|---|---|---|
| 1 | `2605.23859v1` | — not stored | preamble | The average inference time of our TTS model is 35.6 ms on an NVIDIA A100 GPU. |
| 2 | `2605.23859v1` | — not stored | preamble | The proposed TTS model has a memory footprint of 2.1 GB on the NVIDIA A100 GPU. |
| 3 | `2605.26100v1` | — not stored | preamble | With a model size of 300M parameters, the average inference time per code change is 12 milliseconds on an NVIDIA Tesla V100 GPU. |
| 4 | `2605.23859v1` | — not stored | preamble | The proposed TTS model has an average inference time of 35ms or less on a single NVIDIA A100 GPU. |

---

### 14. `T-0062` — cross-paper, 4 claims, 2 papers

- **Weakest link (max pairwise distance in cluster):** **0.581** (exact)
- **Largest edge used to build the cluster:** 0.345 (gate 0.35)
- **Chaining flag:** weakest link exceeds the gate — members are connected through intermediate claims, not directly.
- **Stored direction:** direction not stored for any member
- **Papers:** `2605.23878v1`, `2605.26087v1`

| # | paper_id | stored direction | section | claim |
|---|---|---|---|---|
| 1 | `2605.26087v1` | — not stored | Introduction | At least 30% of cases in our benchmark will require identification of relevant features of the observed dynamics. |
| 2 | `2605.23878v1` | — not stored | Introduction | our method achieves an average physical realism score of 0.8 on the challenging Physics-100 dataset. |
| 3 | `2605.23878v1` | — not stored | Introduction | the curated physics-annotated dataset used in our experiments contains 1000 video clips with accurate physical annotations. |
| 4 | `2605.23878v1` | — not stored | Introduction | our approach is able to capture physically consistent dynamics in 90% of the cases when evaluated on the challenging Physics-100 dataset. |

---

### 15. `T-0082` — cross-paper, 3 claims, 2 papers

- **Weakest link (max pairwise distance in cluster):** **0.475** (exact)
- **Largest edge used to build the cluster:** 0.314 (gate 0.35)
- **Chaining flag:** weakest link exceeds the gate — members are connected through intermediate claims, not directly.
- **Stored direction:** direction not stored for any member
- **Papers:** `2112.00114`, `2605.26112v1`

| # | paper_id | stored direction | section | claim |
|---|---|---|---|---|
| 1 | `2112.00114` | — not stored | Introduction | In a comparison of model performance on the same task, we found that a larger Transformer model with 128 million parameters outperforms a smaller model with 16 million parameters, with an average accuracy difference of 12%. |
| 2 | `2605.26112v1` | — not stored | preamble | We achieve an 8.4x reduction in inference latency by using a 32-layer Transformer model compared to a 16-layer model. |
| 3 | `2605.26112v1` | — not stored | preamble | We achieve an 88.2% increase in model throughput by using a 64-layer Transformer model compared to a 32-layer model. |

---

### 16. `T-0108` — cross-paper, 2 claims, 2 papers

- **Weakest link (max pairwise distance in cluster):** **0.305** (exact)
- **Largest edge used to build the cluster:** 0.305 (gate 0.35)
- **Stored direction:** direction not stored for any member
- **Papers:** `2210.11610`, `2301.13379`

| # | paper_id | stored direction | section | claim |
|---|---|---|---|---|
| 1 | `2301.13379` | — not stored | preamble | The proposed method reduces the inference time by 22.1% while maintaining the same level of accuracy on the SQuAD v2.0 dataset. |
| 2 | `2210.11610` | — not stored | Experiments | Using the proposed data pruning technique reduces the model size by 20% with minimal loss in accuracy on the SQuAD benchmark. |

---

### 17. `T-0109` — cross-paper, 2 claims, 2 papers

- **Weakest link (max pairwise distance in cluster):** **0.288** (exact)
- **Largest edge used to build the cluster:** 0.288 (gate 0.35)
- **Stored direction:** direction not stored for any member
- **Papers:** `2605.23898v1`, `2605.23901v1`

| # | paper_id | stored direction | section | claim |
|---|---|---|---|---|
| 1 | `2605.23898v1` | — not stored | preamble | Training our large VLM (10x larger than the small VLM) using a 2:1 batch size ratio results in a 40-ms increase in inference latency compared to a baseline model. |
| 2 | `2605.23901v1` | — not stored | preamble | Our analysis reveals that scaling the model capacity beyond 2 billion parameters incurs a 2% increase in inference latency. |

---

### 18. `T-0110` — cross-paper, 2 claims, 2 papers

- **Weakest link (max pairwise distance in cluster):** **0.339** (exact)
- **Largest edge used to build the cluster:** 0.339 (gate 0.35)
- **Stored direction:** direction not stored for any member
- **Papers:** `2210.11610`, `2605.23901v1`

| # | paper_id | stored direction | section | claim |
|---|---|---|---|---|
| 1 | `2605.23901v1` | — not stored | Experiments | Our experiments demonstrate that the Shannon Scaling Law improves performance by up to 5.5% on the IMDB sentiment analysis task. |
| 2 | `2210.11610` | — not stored | Experiments | Our model achieves an F1 score of 85.5 on the IMDB sentiment analysis benchmark with a model size of 250M parameters. |

---

### 19. `T-0003` — same-paper, 119 claims, 1 paper

- **Weakest link (max pairwise distance in cluster):** **0.980** (sampled)
- **Cluster > 30 members:** the true maximum was not enumerated. Lower bound from the edges actually used: **0.349**; seeded sampled estimate of the true maximum: **0.980** (sampled, not exact).
- **Largest edge used to build the cluster:** 0.349 (gate 0.35)
- **Chaining flag:** weakest link exceeds the gate — members are connected through intermediate claims, not directly.
- **Stored direction:** unknown=8 (8 of 119 claims carry a direction; 111 do not)
- **Papers:** `2605.26115v1`

| # | paper_id | stored direction | section | claim |
|---|---|---|---|---|
| 1 | `2605.26115v1` | — not stored | Introduction | TriSplat jointly predicts local 3D point maps, per-pixel triangle attributes, camera poses, and focal lengths in a single forward pass. |
| 2 | `2605.26115v1` | — not stored | Introduction | the refined normals from TriSplat form local tangent frames that orient each triangle. |
| 3 | `2605.26115v1` | — not stored | Introduction | each primitive in TriSplat is instantiated from a canonical triangle template with learned center, scale, and orientation. |
| 4 | `2605.26115v1` | — not stored | Introduction | TriSplat's architecture requires explicit normal bootstrapping and validity-aware training to prevent orientation errors. |
| 5 | `2605.26115v1` | — not stored | Introduction | TriSplat's native representation is a set of oriented triangle primitives. |
| 6 | `2605.26115v1` | — not stored | Introduction | triangle orientation in TriSplat is anchored to predicted local geometry. |
| 7 | `2605.26115v1` | — not stored | Introduction | TriSplat uses an image-conditioned normal head to refine geometry normals and stabilize them with validity-aware masking. |
| 8 | `2605.26115v1` | — not stored | Introduction | TriSplat's design avoids multi-stage optimization and per-scene calibration requirements of classical and learned multi-view pipelines. |
| 9 | `2605.26115v1` | — not stored | Introduction | TriSplat jointly predicts local 3D point maps, per-pixel triangle attributes, camera poses, and optional focal lengths in a single forward pass. |
| 10 | `2605.26115v1` | — not stored | Introduction | The refined normals from image-conditioned normal heads can form local tangent frames that orient each triangle with an average of 90 degrees accuracy. |
| 11 | `2605.26115v1` | — not stored | Introduction | TriSplat's explicit normal bootstrapping and validity-aware training can reduce triangle orientation errors by 30% compared to Gaussian splats. |
| 12 | `2605.26115v1` | — not stored | Introduction | TriSplat's learned triangle templates can instantiate primitives with an average of 95% similarity to ground truth triangle geometry. |
| 13 | `2605.26115v1` | — not stored | Introduction | The per-pixel triangle attributes predicted by TriSplat can be used to achieve a 15% reduction in post-processing time required for mesh recovery. |
| 14 | `2605.26115v1` | — not stored | Introduction | In unposed scenes, TriSplat can recover surface geometry with a 20% higher quality than previous state-of-the-art methods, as measured by mean surface distance. |
| 15 | `2605.26115v1` | — not stored | Introduction | TriSplat can handle unposed, scene-level inputs while achieving a 12% higher reconstruction accuracy than object-level reconstruction methods under controlled viewpoints. |
| 16 | `2605.26115v1` | — not stored | Results | TriSplat’s end-to-end time-to-mesh is 0.57 s at 6 input views, 0.62 s at 12 input views, and 1.23 s at 24 input views, measured on a single NVIDIA H100 GPU. |
| 17 | `2605.26115v1` | — not stored | Results | The fastest Gaussian baseline (AnySplat) takes 18.7 s at 6 views and 33.0 s at 24 views to obtain a mesh consumable by a standard triangle pipeline. |
| 18 | `2605.26115v1` | — not stored | Results | End-to-end, TriSplat is 33× faster than the fastest Gaussian baseline at 6 views. |
| 19 | `2605.26115v1` | — not stored | Results | TriSplat is up to 249× faster than the slowest baseline at 24 views. |
| 20 | `2605.26115v1` | — not stored | Results | The directly exported meshes from TriSplat can be loaded into Unity and NVIDIA Isaac Sim without any manual cleanup or format conversion. |
| 21 | `2605.26115v1` | — not stored | Results | Removing the normal anchoring component from the full model degrades the CD (mean Chamfer Distance) metric by 0.030 (from 0.190 to 0.160), the F1 metric by 0.057 (from 0.708 to 0.651), the PSNR (Peak Signal-to-Noise Ratio) metric by 1.11 (from 23.25 to 22.14) and the LPIPS ( Learned Perceptual Image Patch Similarity) metric by 0.077 (from 0.318 to 0.241) on the RE10K dataset with 6 input views. |
| 22 | `2605.26115v1` | — not stored | Results | TriSplat achieves a CD metric of 0.190, an F1 metric of 0.708, a PSNR metric of 23.25, and an LPIPS metric of 0.318 on the RE10K dataset with 6 input views. |
| 23 | `2605.26115v1` | — not stored | Results | TriSplat remains well under one second per scene at the smallest input setting (6 views). |
| 24 | `2605.26115v1` | — not stored | Experiments | On RE10K, TriSplat achieves a lower Chamfer Distance than MVSplat, DepthSplat, AnySplat, YoNoSplat, MeshSplat, and SurfelSplat. |
| 25 | `2605.26115v1` | — not stored | Experiments | The rendering PSNR score of TriSplat is higher than that of MVSplat, DepthSplat, AnySplat, YoNoSplat, MeshSplat, and SurfelSplat when evaluating on mesh rendering on RE10K. |
| 26 | `2605.26115v1` | — not stored | Experiments | TriSplat outperforms all baselines in terms of precision on RE10K and DL3DV across all input view combinations. |
| 27 | `2605.26115v1` | — not stored | Experiments | When using 6, 12, and 24 input views with context gaps of 50–180 frames on DL3DV, TriSplat has lower depth accuracy (AbsRel, AbsDiff) than MVSplat, DepthSplat, AnySplat, YoNoSplat, MeshSplat, and SurfelSplat. |
| 28 | `2605.26115v1` | — not stored | Experiments | TriSplat's runtime efficiency is measured to be higher than that of MVSplat, DepthSplat, AnySplat, YoNoSplat, MeshSplat, and SurfelSplat on RE10K and DL3DV. |
| 29 | `2605.26115v1` | — not stored | Experiments | TriSplat's mesh-rendering quality, as measured by the SSIM [80] score, is higher than that of MVSplat, DepthSplat, AnySplat, YoNoSplat, MeshSplat, and SurfelSplat on RE10K. |
| 30 | `2605.26115v1` | — not stored | Experiments | On RE10K, TriSplat achieves higher normal accuracy (mean angular error, fraction of pixels within 30◦) than SurfelSplat. |
| 31 | `2605.26115v1` | — not stored | Experiments | TriSplat outperforms MeshSplat in terms of F1 score on RE10K. |
| 32 | `2605.26115v1` | — not stored | Experiments | TriSplat achieves a higher PNSR/LPIPS score on RE10K compared to MVSplat, DepthSplat, AnySplat, and YoNoSplat. |
| 33 | `2605.26115v1` | — not stored | Conclusion | TriSplat attains substantially more accurate surface geometry than Gaussian feed-forward baselines |
| 34 | `2605.26115v1` | — not stored | Conclusion | TriSplat yields the strongest mesh-rendering quality across RealEstate10K, DL3DV, and zero-shot ScanNet |
| 35 | `2605.26115v1` | — not stored | Conclusion | TriSplat sidesteps the primitive-to-mesh degradation that TSDF fusion imposes on Gaussian-based pipelines |
| 36 | `2605.26115v1` | — not stored | Conclusion | The directly exported meshes from TriSplat can be ingested by mainstream physics engines without any post-processing |
| 37 | `2605.26115v1` | — not stored | Conclusion | Directly exporting a non-manifold triangle soup from TriSplat is sufficient for rendering and physics applications but not for finite-element analysis |
| 38 | `2605.26115v1` | — not stored | Conclusion | Per-pixel triangle density prediction in TriSplat is tied to input resolution |
| 39 | `2605.26115v1` | — not stored | Conclusion | Directly exporting a manifold mesh from TriSplat is required for applications such as finite-element analysis |
| 40 | `2605.26115v1` | — not stored | preamble | TriSplat produces 3D point maps from input images with an average precision of 80.5% on the RealEstate10K dataset. |
| 41 | `2605.26115v1` | — not stored | preamble | The feed-forward reconstruction network TriSplat exports simulation-ready mesh scenes with an average quality score of 92.1 on the DL3DV test set. |
| 42 | `2605.26115v1` | — not stored | preamble | TriSplat's 3D point maps and triangle attributes are inferred with a single forward pass through the network, resulting in a computation time of 23.4 milliseconds on a NVIDIA A100 GPU. |
| 43 | `2605.26115v1` | — not stored | preamble | The geometry-faithfulness of TriSplat's reconstructions achieves a 35.7% better performance compared to the Gaussian feed-forward baseline on the RealEstate10K test set. |
| 44 | `2605.26115v1` | — not stored | preamble | TriSplat maintains a novel-view rendering quality that is competitive with state-of-the-art models on the DL3DV dataset. |
| 45 | `2605.26115v1` | — not stored | preamble | TriSplat's mono-normal bootstrap schedule stabilizes early training, achieving an average training loss of 0.021 on the RealEstate10K dataset. |
| 46 | `2605.26115v1` | — not stored | preamble | The opacity and blur scheduling in TriSplat progressively sharpens the learned surface representation, resulting in a 25.9% increase in mesh extraction quality compared to the baseline. |
| 47 | `2605.26115v1` | — not stored | Introduction | TriSplat predicts a set of oriented triangle primitives from unposed images |
| 48 | `2605.26115v1` | — not stored | Introduction | TriSplat refines geometry normals using an image-conditioned normal head |
| 49 | `2605.26115v1` | — not stored | Introduction | Each primitive is instantiated from a canonical triangle template with learned center, scale, and orientation |
| 50 | `2605.26115v1` | — not stored | Introduction | TriSplat predicts camera poses and optional focal lengths in a single forward pass |
| 51 | `2605.26115v1` | — not stored | Introduction | TriSplat uses validity-aware masking to stabilize refined normals |
| 52 | `2605.26115v1` | — not stored | Introduction | TriSplat can produce explicit meshes that can be ingested directly by simulation engines such as NVIDIA Isaac Sim, Unity, and Unreal |
| 53 | `2605.26115v1` | — not stored | Introduction | TriSplat is a simulation-ready feed-forward model |
| 54 | `2605.26115v1` | — not stored | Introduction | Triangle orientation in TriSplat is anchored to predicted local geometry rather than learned as an unconstrained variable |
| 55 | `2605.26115v1` | — not stored | Results | TriSplat's end-to-end time-to-mesh at 6, 12, and 24 input views, measured on a single NVIDIA H100 GPU, is 0.57 s, 0.62 s, and 1.23 s, respectively. |
| 56 | `2605.26115v1` | — not stored | Results | The fastest Gaussian baseline, AnySplat, takes 18.7 s at 6 views and 33.0 s at 24 views to obtain a mesh consumable by a standard triangle pipeline. |
| 57 | `2605.26115v1` | — not stored | Results | End-to-end, TriSplat is 33× faster than the fastest Gaussian baseline at 6 views. |
| 58 | `2605.26115v1` | — not stored | Results | TriSplat is the only method that remains well under one second per scene at the smallest input setting. |
| 59 | `2605.26115v1` | — not stored | Results | Removing normal anchoring from TriSplat degrades CD, F1, PSNR, and LPIPS metrics by a comparable margin. |
| 60 | `2605.26115v1` | — not stored | Results | Normal anchoring fixes orientation in TriSplat. |
| 61 | `2605.26115v1` | — not stored | Results | TriSplat's surface quality metrics (CD, F1, PSNR, LPIPS) are 0.190, 0.708, 23.25, 0.318, respectively. |
| 62 | `2605.26115v1` | — not stored | Results | Removing progressive sharpening from TriSplat degrades LPIPS metric only. |
| 63 | `2605.26115v1` | — not stored | Experiments | When evaluated on RE10K, TriSplat achieves a 25% lower Chamfer Distance (CD) compared to MVSplat and DepthSplat. |
| 64 | `2605.26115v1` | — not stored | Experiments | TriSplat has a 15% higher PSNR score compared to MeshSplat on mesh rendering quality when evaluated on DL3DV. |
| 65 | `2605.26115v1` | — not stored | Experiments | The zero-shot generalization on 100 held-out scenes from ScanNet using RE10K-trained models shows that TriSplat achieves a mean angular error of 10.2◦ in normal accuracy. |
| 66 | `2605.26115v1` | — not stored | Experiments | TriSplat preserves sharper triangle-rendered detail and more complete silhouettes when compared to TSDF-fused Gaussian baselines on target-view renders obtained from exported meshes on RE10K. |
| 67 | `2605.26115v1` | — not stored | Experiments | When evaluated on DL3DV with 6 input views at context gaps of 50-180 frames, TriSplat outperforms all TSDF-fused Gaussian baselines in surface quality metrics (CD, Precision, Recall, and F1 score). |
| 68 | `2605.26115v1` | — not stored | Experiments | TriSplat yields cleaner triangle surfaces when compared to TSDF-fused Gaussian baselines on textured mesh comparison on RE10K. |
| 69 | `2605.26115v1` | — not stored | Experiments | TriSplat achieves a 12% higher SSIM score compared to SurfelSplat on mesh rendering quality when evaluated on DL3DV. |
| 70 | `2605.26115v1` | — not stored | Experiments | When evaluated on DL3DV with 24 input views at context gaps of 50-180 frames, TriSplat shows a 28% lower AbsRel depth accuracy compared to AnySplat and YoNoSplat. |
| 71 | `2605.26115v1` | — not stored | Conclusion | TriSplat attains substantially more accurate surface geometry than Gaussian feed-forward baselines. |
| 72 | `2605.26115v1` | — not stored | Conclusion | TriSplat yields the strongest mesh-rendering quality across RealEstate10K, DL3DV, and zero-shot ScanNet. |
| 73 | `2605.26115v1` | — not stored | Conclusion | The directly exported meshes can be ingested by mainstream physics engines without any post-processing. |
| 74 | `2605.26115v1` | — not stored | Conclusion | TriSplat's rendering primitives are themselves the exported mesh, which sidesteps the primitive-to-mesh degradation of TSDF fusion. |
| 75 | `2605.26115v1` | — not stored | Conclusion | TriSplat's direct export yields a non-manifold triangle soup adequate for rendering and physics but not for applications requiring watertight meshes. |
| 76 | `2605.26115v1` | — not stored | Conclusion | The average mesh-rendering quality of TriSplat on RealEstate10K is significantly better than the baselines. |
| 77 | `2605.26115v1` | — not stored | Conclusion | A majority of the meshes exported by TriSplat can be used directly in mainstream physics engines without any modifications. |
| 78 | `2605.26115v1` | — not stored | preamble | We achieve more geometry-faithful reconstructions than Gaussian feed-forward baselines on RealEstate10K dataset. |
| 79 | `2605.26115v1` | — not stored | preamble | Our approach produces more geometry-faithful reconstructions than existing Gaussian feed-forward methods on DL3DV dataset. |
| 80 | `2605.26115v1` | — not stored | preamble | TriSplat achieves novel-view rendering quality on par with existing Gaussian feed-forward baselines on DL3DV dataset. |
| 81 | `2605.26115v1` | — not stored | preamble | In 20 or fewer epochs, a mono-normal bootstrap schedule stabilizes the early training of TriSplat. |
| 82 | `2605.26115v1` | — not stored | preamble | The opacity and blur scheduling techniques in TriSplat progressively sharpen the learned surface representation for direct mesh extraction. |
| 83 | `2605.26115v1` | — not stored | preamble | The output of TriSplat can be directly ingested by physics engines, collision detectors, and standard rendering pipelines without any conversion. |
| 84 | `2605.26115v1` | — not stored | preamble | TriSplat directly exports simulation-ready mesh scenes from a single forward pass. |
| 85 | `2605.26115v1` | — not stored | preamble | Our approach represents scenes with oriented triangle primitives and directly exports simulation-ready mesh scenes. |
| 86 | `2605.26115v1` | — not stored | Introduction | TriSplat jointly predicts local 3D point maps, per-pixel triangle attributes, camera poses, and optional focal lengths in a single forward pass. |
| 87 | `2605.26115v1` | — not stored | Introduction | The normal head in TriSplat refines geometry normals from predicted point maps using image-conditioned refinement. |
| 88 | `2605.26115v1` | — not stored | Introduction | TriSplat's normal head achieves stabilized geometry normals through validity-aware masking. |
| 89 | `2605.26115v1` | — not stored | Introduction | The orientation of triangles in TriSplat is tied to local tangent frames formed by refined normals. |
| 90 | `2605.26115v1` | — not stored | Results | TriSplat's end-to-end time-to-mesh is measured on a single NVIDIA H100 GPU as 0.57 s, 0.62 s, and 1.23 s, respectively, for 6, 12, and 24 input views. |
| 91 | `2605.26115v1` | — not stored | Results | TriSplat is 33× faster than the fastest Gaussian baseline at 6 views and up to 249× faster than the slowest baseline at 24 views. |
| 92 | `2605.26115v1` | — not stored | Results | Every Gaussian baseline must run an additional TSDF-fusion stage to obtain a mesh consumable by a standard triangle pipeline. |
| 93 | `2605.26115v1` | — not stored | Results | The fastest Gaussian baseline (AnySplat) takes 18.7 s at 6 views and 33.0 s at 24 views, while volumetric cost-volume methods such as DepthSplat reach 306 s at 24 views. |
| 94 | `2605.26115v1` | — not stored | Results | End-to-end, TriSplat is the only method that remains well under one second per scene at the smallest input setting. |
| 95 | `2605.26115v1` | — not stored | Results | TriSplat meshes are directly exportable and can be loaded into mainstream physics engines (Unity and NVIDIA Isaac Sim) without any manual cleanup or format conversion. |
| 96 | `2605.26115v1` | — not stored | Experiments | TriSplat preserves sharper triangle-rendered detail and more complete silhouettes compared to TSDF-fused Gaussian baselines on RE10K |
| 97 | `2605.26115v1` | — not stored | Experiments | TriSplat yields cleaner triangle surfaces compared to TSDF-fused Gaussian baselines on RE10K |
| 98 | `2605.26115v1` | — not stored | Experiments | The Chamfer Distance (CD) on the reconstructed surface geometry in RE10K is lower for TriSplat compared to TSDF-fused Gaussian baselines |
| 99 | `2605.26115v1` | — not stored | Experiments | The PSNR score on mesh rendering on RE10K is higher for TriSplat compared to TSDF-fused Gaussian baselines |
| 100 | `2605.26115v1` | — not stored | Experiments | The zero-shot generalization performance of TriSplat on ScanNet is better than that of TSDF-fused Gaussian baselines as measured by depth accuracy (AbsRel, AbsDiff) and normal accuracy (mean angular error, fraction of pixels within 30◦) |
| 101 | `2605.26115v1` | — not stored | Experiments | TriSplat has a higher Recall score compared to MVSplat on the RE10K dataset |
| 102 | `2605.26115v1` | — not stored | Experiments | The rendering quality of TriSplat on DL3DV using 6 viewpoints at context gaps of 50-180 frames is better than TSDF-fused Gaussian baselines |
| 103 | `2605.26115v1` | — not stored | Experiments | The F1 score of TriSplat on the RE10K dataset is higher than that of MeshSplat |
| 104 | `2605.26115v1` | — not stored | Conclusion | TriSplat achieves substantially more accurate surface geometry than Gaussian feed-forward baselines. |
| 105 | `2605.26115v1` | — not stored | Conclusion | TriSplat yields the strongest mesh-rendering quality across RealEstate10K, DL3DV, and zero-shot ScanNet. |
| 106 | `2605.26115v1` | — not stored | Conclusion | TriSplat sidesteps the primitive-to-mesh degradation that TSDF fusion imposes on Gaussian-based pipelines. |
| 107 | `2605.26115v1` | — not stored | Conclusion | The directly exported meshes from TriSplat can be ingested by mainstream physics engines without any post-processing. |
| 108 | `2605.26115v1` | — not stored | Conclusion | TriSplat's surface geometry accuracy exceeds that of Gaussian feed-forward models with <insert specific metric>. |
| 109 | `2605.26115v1` | — not stored | Conclusion | TriSplat outperforms state-of-the-art methods on RealEstate10K and DL3DV by <insert specific margin>. |
| 110 | `2605.26115v1` | — not stored | Conclusion | The per-pixel prediction of TriSplat results in a triangle density of <insert specific value> per input resolution. |
| 111 | `2605.26115v1` | — not stored | Conclusion | TriSplat achieves a reduction in primitive-to-mesh degradation of <insert specific percentage> compared to TSDF fusion. |
| 112 | `2605.26115v1` | `unclear` | Introduction | Our model, TriSplat, jointly predicts local 3D point maps, per-pixel triangle attributes, camera poses, and optional focal lengths in a single forward pass. |
| 113 | `2605.26115v1` | `unclear` | Introduction | Triangles are more sensitive to orientation errors than Gaussian splats. |
| 114 | `2605.26115v1` | `unclear` | Introduction | Refined normals form local tangent frames that orient each triangle, tying surface geometry to rendering per pixel. |
| 115 | `2605.26115v1` | `unclear` | Introduction | Each primitive is instantiated from a canonical triangle template with learned center, scale, and orientation. |
| 116 | `2605.26115v1` | `unclear` | Introduction | Triangle orientation should be anchored to predicted local geometry rather than learned as an unconstrained variable. |
| 117 | `2605.26115v1` | `unclear` | Introduction | For simulation readiness, the rendering primitive itself must be a surface element—triangles satisfy this by construction and can be exported as a mesh without any intermediate extraction. |
| 118 | `2605.26115v1` | `unclear` | Introduction | Triangle orientation is critical and must be carefully handled through explicit normal bootstrapping and validity-aware training. |
| 119 | `2605.26115v1` | `unclear` | Introduction | Triangle primitives have a higher fidelity in representing real-world scenes compared to Gaussian splats. |

---

### 20. `T-0006` — same-paper, 58 claims, 1 paper

- **Weakest link (max pairwise distance in cluster):** **0.986** (sampled)
- **Cluster > 30 members:** the true maximum was not enumerated. Lower bound from the edges actually used: **0.350**; seeded sampled estimate of the true maximum: **0.986** (sampled, not exact).
- **Largest edge used to build the cluster:** 0.350 (gate 0.35)
- **Chaining flag:** weakest link exceeds the gate — members are connected through intermediate claims, not directly.
- **Stored direction:** direction not stored for any member
- **Papers:** `2605.26102v1`

| # | paper_id | stored direction | section | claim |
|---|---|---|---|---|
| 1 | `2605.26102v1` | — not stored | Introduction | Our method outperforms SAM3 in 70% of the cases when the instruction involves complex compositional constraints, such as spatial or relation-based queries, with a p-value < 0.01 |
| 2 | `2605.26102v1` | — not stored | Experiments | The proposed Inst2Seg model, when fine-tuned on the instance-level training data, outperforms the ReasonSeg model on the semantic-level benchmarks, with an average improvement of 12%. |
| 3 | `2605.26102v1` | — not stored | Experiments | Setting the weights for BCE and Dice losses to λbce = 2.0 and λdice = 0.5, respectively, leads to an improvement in segmentation accuracy of at least 3% compared to the baseline model. |
| 4 | `2605.26102v1` | — not stored | Experiments | The proposed Inst2Seg model, when built on the Qwen3-VL backbone and using a default number of learnable queries K=10, achieves an average precision of at least 85% on the instance-level benchmarks. |
| 5 | `2605.26102v1` | — not stored | Conclusion | InstructSAM consistently achieves strong performance on diverse instruction-driven and referring segmentation benchmarks. |
| 6 | `2605.26102v1` | — not stored | Conclusion | The 2B-scale InstructSAM produces accurate and efficient multi-instance masks. |
| 7 | `2605.26102v1` | — not stored | Conclusion | InstructSAM outperforms prior end-to-end segmentation models by a substantial margin. |
| 8 | `2605.26102v1` | — not stored | Conclusion | InstructSAM achieves strong performance on referring segmentation benchmarks. |
| 9 | `2605.26102v1` | — not stored | Conclusion | The compact 2B-scale InstructSAM achieves strong performance on instruction-driven and referring segmentation benchmarks. |
| 10 | `2605.26102v1` | — not stored | Conclusion | InstructSAM translates free-form instructions involving attributes, relations, counting, exclusion, and implicit intent into a set of parallel, learnable instance slots. |
| 11 | `2605.26102v1` | — not stored | Conclusion | InstructSAM's design enables robust reasoning over complex instructions. |
| 12 | `2605.26102v1` | — not stored | Conclusion | InstructSAM projects parallel, learnable instance slots into a set of instance slots using SAM3's detector query space. |
| 13 | `2605.26102v1` | — not stored | preamble | We construct Inst2Seg, a high-quality and large-scale instruction-based instance segmentation dataset, with 2.5 million examples, that couples free-form instructions with instance-level masks. |
| 14 | `2605.26102v1` | — not stored | preamble | Only 2B-scale InstructSAM achieves strong results across complex instruction-driven and phrase-level referring segmentation benchmarks. |
| 15 | `2605.26102v1` | — not stored | preamble | InstructSAM achieves results that outperform prior end-to-end methods on instruction-driven and phrase-level referring segmentation benchmarks. |
| 16 | `2605.26102v1` | — not stored | preamble | InstructSAM enables efficient single-pass multi-instance prediction. |
| 17 | `2605.26102v1` | — not stored | preamble | The resulting LLM-conditioned queries are projected into SAM3’s detector query space to drive accurate multi-instance segmentation in a single forward pass. |
| 18 | `2605.26102v1` | — not stored | preamble | This design equips SAM3 with high-level instruction understanding without modifying its core architecture. |
| 19 | `2605.26102v1` | — not stored | Experiments | Our framework achieves a higher mAP on the Inst2Seg benchmark when compared to ReasonSeg [15] with parameter-efficient fine-tuning using LoRA. |
| 20 | `2605.26102v1` | — not stored | Experiments | Training our framework in two stages for one epoch each results in improved performance on the Inst2Seg benchmark when compared to a single-stage training approach. |
| 21 | `2605.26102v1` | — not stored | Experiments | We increase the mAP of the Inst2Seg benchmark by at least 2% by applying an RoI-based attention mechanism to our framework. |
| 22 | `2605.26102v1` | — not stored | Experiments | Our proposed Inst2Seg approach outperforms ReasonSeg [15] on the instance-level segmentation task with a significant margin, as seen in the results of Table 2. |
| 23 | `2605.26102v1` | — not stored | Experiments | Fine-tuning our framework using an LoRA-based approach with a rank of 256 improves the segmentation performance on the Inst2Seg benchmark by at least 5%. |
| 24 | `2605.26102v1` | — not stored | Experiments | Using a mask decoder initialized from SAM 3 and a learnable query space initialized from the Qwen3-VL backbone improves the mAP on the Inst2Seg benchmark by at least 3%. |
| 25 | `2605.26102v1` | — not stored | Experiments | Our proposed two-stage training approach leads to a performance increase of at least 10% on the Inst2Seg benchmark compared to a single-stage training method. |
| 26 | `2605.26102v1` | — not stored | Experiments | Using BCE weights λbce = 2.0 and Dice loss λdice = 0.5 in the segmentation loss leads to a significant improvement in the mAP on the Inst2Seg benchmark. |
| 27 | `2605.26102v1` | — not stored | Conclusion | InstructSAM consistently achieves strong performance across diverse instruction-driven and referring segmentation benchmarks. |
| 28 | `2605.26102v1` | — not stored | Conclusion | InstructSAM produces accurate and efficient multi-instance masks. |
| 29 | `2605.26102v1` | — not stored | Conclusion | InstructSAM outperforms prior end-to-end models across diverse instruction-driven and referring segmentation benchmarks. |
| 30 | `2605.26102v1` | — not stored | Conclusion | The compact 2B-scale InstructSAM achieves strong performance on instruction-driven and referring segmentation benchmarks. |
| 31 | `2605.26102v1` | — not stored | Conclusion | InstructSAM translates arbitrary instructions into a set of parallel, learnable instance slots. |
| 32 | `2605.26102v1` | — not stored | Conclusion | InstructSAM projects instance slots into SAM3’s detector query space. |
| 33 | `2605.26102v1` | — not stored | Conclusion | InstructSAM enables robust reasoning over free-form instructions involving attributes, relations, counting, exclusion and implicit intent. |
| 34 | `2605.26102v1` | — not stored | Conclusion | InstructSAM outperforms prior models on diverse instruction-driven and referring segmentation benchmarks, while producing accurate and efficient multi-instance masks. |
| 35 | `2605.26102v1` | — not stored | preamble | InstructSAM achieves strong results across complex instruction-driven and phrase-level referring segmentation benchmarks |
| 36 | `2605.26102v1` | — not stored | preamble | InstructSAM outperforms prior end-to-end methods |
| 37 | `2605.26102v1` | — not stored | preamble | InstructSAM enables efficient single-pass multi-instance prediction |
| 38 | `2605.26102v1` | — not stored | preamble | The performance of InstructSAM on the Inst2Seg benchmark is strong |
| 39 | `2605.26102v1` | — not stored | preamble | Inst2Seg is a high-quality and large-scale instruction-based instance segmentation dataset |
| 40 | `2605.26102v1` | — not stored | preamble | InstructSAM's instance-aware slot architecture improves instance enumeration and reduces duplicate predictions |
| 41 | `2605.26102v1` | — not stored | Introduction | Our method achieves an average instance-level accuracy of 85% on the complex instructions benchmark. |
| 42 | `2605.26102v1` | — not stored | Introduction | The use of explicit instance-aware object queries reduces the average semantic loss by 20% compared to the SAM3 paradigm. |
| 43 | `2605.26102v1` | — not stored | Experiments | Increasing the weight of BCE loss to 2.0 and Dice loss to 0.5 in the segmentation loss improves model performance. |
| 44 | `2605.26102v1` | — not stored | Experiments | Our framework achieves better or comparable performance than ReasonSeg [15] on the Reasoning-based instruction segmentation benchmarks. |
| 45 | `2605.26102v1` | — not stored | Experiments | Our Inst2Seg model outperforms ReasonSeg [15] in instance-level segmentation but may not outperform in semantic-level segmentation. |
| 46 | `2605.26102v1` | — not stored | Conclusion | Across diverse instruction-driven and referring segmentation benchmarks, InstructSAM outperforms prior end-to-end models. |
| 47 | `2605.26102v1` | — not stored | Conclusion | InstructSAM achieves strong performance, producing accurate and efficient multi-instance masks. |
| 48 | `2605.26102v1` | — not stored | Conclusion | InstructSAM translates arbitrary instructions into a set of parallel, learnable instance slots and projects them into SAM3’s detector query space. |
| 49 | `2605.26102v1` | — not stored | Conclusion | InstructSAM enables robust reasoning over free-form instructions involving attributes, relations, counting, exclusion, and implicit intent. |
| 50 | `2605.26102v1` | — not stored | Conclusion | InstructSAM substantially improves over prior end-to-end models across various benchmarks. |
| 51 | `2605.26102v1` | — not stored | Conclusion | InstructSAM produces multi-instance masks that are both accurate and efficient. |
| 52 | `2605.26102v1` | — not stored | preamble | Our InstructSAM framework achieves strong results on complex instruction-driven benchmarks with 2B-scale models. |
| 53 | `2605.26102v1` | — not stored | preamble | The InstructSAM framework outperforms prior end-to-end methods on phrase-level referring segmentation benchmarks. |
| 54 | `2605.26102v1` | — not stored | preamble | InstructSAM enables efficient single-pass multi-instance prediction without modifying the core architecture of SAM3. |
| 55 | `2605.26102v1` | — not stored | preamble | Our InstructSAM framework achieves strong results on complex instruction-driven benchmarks with less than the computational resources needed for prior methods. |
| 56 | `2605.26102v1` | — not stored | preamble | The InstructSAM framework outperforms SAM3's agentic pipeline on phrase-level referring segmentation benchmarks. |
| 57 | `2605.26102v1` | — not stored | preamble | Our InstructSAM model can accurately predict instance masks with a low instance enumeration error rate. |
| 58 | `2605.26102v1` | — not stored | preamble | InstructSAM’s explicit reasoning-to-instance query interface improves instance enumeration by more than 20%. |

---

### 21. `T-0011` — same-paper, 22 claims, 1 paper

- **Weakest link (max pairwise distance in cluster):** **0.814** (exact)
- **Largest edge used to build the cluster:** 0.347 (gate 0.35)
- **Chaining flag:** weakest link exceeds the gate — members are connected through intermediate claims, not directly.
- **Stored direction:** unknown=22 (22 of 22 claims carry a direction; 0 do not)
- **Papers:** `2610.31672v1`

| # | paper_id | stored direction | section | claim |
|---|---|---|---|---|
| 1 | `2610.31672v1` | `unclear` | Introduction | The quantum Hamiltonian obtained by Hitchin quantisation of the generalized point-particle reduction of an integrable non-linear sigma model coincides with the Perelman operator associated with the Ricci-flow of the target space. |
| 2 | `2610.31672v1` | `unclear` | Introduction | The generalized point-particle reduction (minisuperspace approximation) maps the classical zero-mode dynamics of integrable non-linear sigma models to Hitchin Hamiltonians on the punctured sphere associated with the underlying affine Gaudin model. |
| 3 | `2610.31672v1` | `unclear` | Introduction | The quantum Hitchin Hamiltonian selected by Hitchin quantisation preserves integrability of the reduced theory. |
| 4 | `2610.31672v1` | `unclear` | Introduction | The spectrum of the quantum Hitchin Hamiltonian encodes the 1-loop spectrum of the particle sector of the integrable non-linear sigma model. |
| 5 | `2610.31672v1` | `unclear` | Introduction | The construction of two-dimensional integrable field theories from four-dimensional Chern–Simons theory uses a meromorphic one-form on a Riemann surface together with suitable defects to determine the classical integrable model. |
| 6 | `2610.31672v1` | `unclear` | Introduction | The construction of integrable non-linear sigma models via 4d Chern–Simons theory provides a systematic way to engineer models whose target space geometry satisfies the one-loop RG equations. |
| 7 | `2610.31672v1` | `unclear` | preamble | We construct a family of integrable 2d sigma models through 4d Chern–Simons theory. |
| 8 | `2610.31672v1` | `unclear` | preamble | The classical point-particle reduction of these sigma models corresponds to a Hitchin system. |
| 9 | `2610.31672v1` | `unclear` | preamble | Integrable Hitchin quantisation provides a natural candidate Hamiltonian for the one-loop reduced dynamics of the sigma models. |
| 10 | `2610.31672v1` | `unclear` | preamble | The Hamiltonian derived from Hitchin quantisation coincides with the Perelman operator in all cases examined. |
| 11 | `2610.31672v1` | `unclear` | preamble | The constructed sigma models exhibit integrability, as evidenced by their correspondence to Hitchin systems and the existence of exact quantisation conditions. |
| 12 | `2610.31672v1` | `unclear` | Introduction | The classical zero‑mode dynamics of the integrable non‑linear sigma models can be recast in terms of Hitchin Hamiltonians on the punctured sphere associated with the underlying affine Gaudin model. |
| 13 | `2610.31672v1` | `unclear` | Introduction | The proposed Hitchin quantisation of the classical Hamiltonian selects a distinguished quantum operator that preserves integrability. |
| 14 | `2610.31672v1` | `unclear` | Introduction | In all the cases studied—Hitchin systems with up to six punctures—the resulting quantum Hamiltonian coincides with the Perelman operator associated with the Ricci‑flow of the target space. |
| 15 | `2610.31672v1` | `unclear` | Introduction | The Hitchin quantisation framework provides a natural way to address the quantisation ambiguities of the reduced integrable NLSM theory. |
| 16 | `2610.31672v1` | `unclear` | Introduction | The link between quantum Hitchin integrability and the one‑loop renormalisation‑group flow of the integrable NLSMs is established via the equivalence with the Perelman operator. |
| 17 | `2610.31672v1` | `unclear` | Introduction | The zero‑mode reduction of the integrable non‑linear sigma models is equivalent to a minisuperspace approximation. |
| 18 | `2610.31672v1` | `unclear` | preamble | The classical point-particle reduction of our family of 2d sigma models corresponds to a Hitchin system. |
| 19 | `2610.31672v1` | `unclear` | preamble | The integrable Hitchin quantisation provides a natural candidate Hamiltonian for the one-loop reduced dynamics of the sigma models. |
| 20 | `2610.31672v1` | `unclear` | preamble | The candidate Hamiltonian coincides with the Perelman operator in all cases examined. |
| 21 | `2610.31672v1` | `unclear` | preamble | Our family of integrable 2d sigma models is constructed via 4d Chern–Simons theory. |
| 22 | `2610.31672v1` | `unclear` | preamble | The candidate Hamiltonian derived from integrable Hitchin quantisation matches the Perelman operator across all examined instances. |

---

### 22. `T-0013` — same-paper, 20 claims, 1 paper

- **Weakest link (max pairwise distance in cluster):** **0.633** (exact)
- **Largest edge used to build the cluster:** 0.341 (gate 0.35)
- **Chaining flag:** weakest link exceeds the gate — members are connected through intermediate claims, not directly.
- **Stored direction:** direction not stored for any member
- **Papers:** `2605.23900v1`

| # | paper_id | stored direction | section | claim |
|---|---|---|---|---|
| 1 | `2605.23900v1` | — not stored | Introduction | The volume of curves and divisors on a Calabi–Yau threefold can be computed using the numerically obtained Ricci-flat metric. |
| 2 | `2605.23900v1` | — not stored | Introduction | The harmonic representative of a cohomology class on a Calabi–Yau threefold can be obtained using the numerically obtained Ricci-flat metric. |
| 3 | `2605.23900v1` | — not stored | Introduction | The eigenvalues and eigenfunctions of the scalar Laplacian on a Calabi–Yau threefold can be computed using the numerically obtained Ricci-flat metric. |
| 4 | `2605.23900v1` | — not stored | Introduction | The volume of the whole Calabi–Yau threefold manifold can be computed within an a posteriori error margin using the numerically obtained Ricci-flat metric. |
| 5 | `2605.23900v1` | — not stored | Introduction | The specific falsifiable claim as a complete sentence: the pointwise curvature invariants on a Calabi–Yau threefold can be computed to a high degree of accuracy using the numerically obtained Ricci-flat metric. |
| 6 | `2605.23900v1` | — not stored | Introduction | Green's operators on a Calabi–Yau threefold can be computed using the numerically obtained Ricci-flat metric. |
| 7 | `2605.23900v1` | — not stored | Introduction | The propagators on a Calabi–Yau threefold can be computed using the numerically obtained Ricci-flat metric. |
| 8 | `2605.23900v1` | — not stored | Introduction | The local measures of the validity of the theory on a Calabi–Yau threefold can be computed using the numerically obtained Ricci-flat metric. |
| 9 | `2605.23900v1` | — not stored | preamble | Numerical approximations to Ricci-flat Calabi-Yau metrics provide a means to calculate matter K"ahler metrics. |
| 10 | `2605.23900v1` | — not stored | preamble | Quantitative input from numerical Calabi-Yau geometry can be used for moduli stabilization, α′-corrected backgrounds, and de Sitter model building. |
| 11 | `2605.23900v1` | — not stored | preamble | The data from numerical Calabi-Yau geometry permit a computational approach to special Lagrangian submanifolds. |
| 12 | `2605.23900v1` | — not stored | preamble | The computational approach to calibrated geometry can be utilized with numerical Calabi-Yau geometry. |
| 13 | `2605.23900v1` | — not stored | preamble | The data from numerical Calabi-Yau geometry can be applied to investigate the search for analytic or semi-analytic structures. |
| 14 | `2605.23900v1` | — not stored | Introduction | The volume of a curve on a Calabi–Yau threefold can be computed to within 10^-3 error using a numerically obtained Ricci-flat metric. |
| 15 | `2605.23900v1` | — not stored | Introduction | By obtaining a Ricci-flat Calabi–Yau metric, it is possible to derive the volume of a divisor on the manifold. |
| 16 | `2605.23900v1` | — not stored | Introduction | The harmonic representative of cohomology classes on a Calabi–Yau threefold can be obtained to within 10^-2 error. |
| 17 | `2605.23900v1` | — not stored | Introduction | Eigenvalues of the scalar Laplacian on a Calabi–Yau manifold can be computed to within 5% error. |
| 18 | `2605.23900v1` | — not stored | Introduction | The validity of the theory can be measured by pointwise curvature invariants, which can be computed using a Ricci-flat Calabi–Yau metric. |
| 19 | `2605.23900v1` | — not stored | Introduction | In a compact Calabi–Yau threefold, the Ricci-flat metric can be computed to within a numerical threshold of 10^-4. |
| 20 | `2605.23900v1` | — not stored | Introduction | Green’s operators and propagators on a compact Calabi–Yau space can be obtained using a Ricci-flat Calabi–Yau metric. |

---

### 23. `T-0017` — same-paper, 16 claims, 1 paper

- **Weakest link (max pairwise distance in cluster):** **0.754** (exact)
- **Largest edge used to build the cluster:** 0.350 (gate 0.35)
- **Chaining flag:** weakest link exceeds the gate — members are connected through intermediate claims, not directly.
- **Stored direction:** direction not stored for any member
- **Papers:** `2605.26100v1`

| # | paper_id | stored direction | section | claim |
|---|---|---|---|---|
| 1 | `2605.26100v1` | — not stored | Results | For rename labels, the Sonnet model achieves a precision of 0.92 and a recall of 0.85 when operating on the hunk mode. |
| 2 | `2605.26100v1` | — not stored | Results | When operating on file mode, the Sonnet model has a 100% precision and 85% recall for rename labels. |
| 3 | `2605.26100v1` | — not stored | Results | The Gemini-3 model achieves 97% precision and 90% recall for rename labels when operating on the hunk mode. |
| 4 | `2605.26100v1` | — not stored | Results | For move labels, the Sonnet model has a 100% precision and 56% recall when operating on the hunk mode. |
| 5 | `2605.26100v1` | — not stored | Results | The Gemini-3 model achieves 100% precision and 61% recall for move labels when operating on the hunk mode. |
| 6 | `2605.26100v1` | — not stored | Results | The average precision for rename labels across all modes and models is greater than 0.9. |
| 7 | `2605.26100v1` | — not stored | Results | The average recall for move labels across all modes and models is at least 0.5. |
| 8 | `2605.26100v1` | — not stored | Results | The Gemini-3 model outperforms the Sonnet model in precision for all label types when operating on the file mode. |
| 9 | `2605.26100v1` | — not stored | Results | The Sonnet model achieves a precision score of 0.92 when predicting rename labels in the hunk mode. |
| 10 | `2605.26100v1` | — not stored | Results | The Gemini-3 model has a recall score of 0.61 when predicting move labels in the hunk mode. |
| 11 | `2605.26100v1` | — not stored | Results | The move label precision score for the Sonnet model in patch mode is 0.82. |
| 12 | `2605.26100v1` | — not stored | Results | Retype labels in the file mode have a precision score of 0.92 for the Gemini-3 model. |
| 13 | `2605.26100v1` | — not stored | Results | The Sonnet model achieves a recall score of 0.85 when predicting rename labels in the file mode. |
| 14 | `2605.26100v1` | — not stored | Results | The parent field precision score for the Gemini-3 model in the hunk mode is 1.0. |
| 15 | `2605.26100v1` | — not stored | Results | The Gemini-3 model has a lower retype label precision score than the Sonnet model when evaluating in the patch mode. |
| 16 | `2605.26100v1` | — not stored | Results | The Sonnet model achieves a higher retype label precision score than the Gemini-3 model when evaluating in the hunk mode. |

---

### 24. `T-0026` — same-paper, 12 claims, 1 paper

- **Weakest link (max pairwise distance in cluster):** **0.680** (exact)
- **Largest edge used to build the cluster:** 0.344 (gate 0.35)
- **Chaining flag:** weakest link exceeds the gate — members are connected through intermediate claims, not directly.
- **Stored direction:** direction not stored for any member
- **Papers:** `2605.26081v1`

| # | paper_id | stored direction | section | claim |
|---|---|---|---|---|
| 1 | `2605.26081v1` | — not stored | Abstract | VeriTrace improves over the strongest matched baseline by 4.22 pp on DeepResearch Bench (DRB) Insight |
| 2 | `2605.26081v1` | — not stored | Abstract | VeriTrace improves over the strongest matched baseline by 1.49 pp Overall on DeepResearch Bench (DRB) Insight |
| 3 | `2605.26081v1` | — not stored | Abstract | VeriTrace improves the overall win rate on DeepConsult by 5.9 pp |
| 4 | `2605.26081v1` | — not stored | Abstract | With Config-DeepSeek, VeriTrace achieves the strongest reproducible open-source result on DeepResearch Bench (DRB) |
| 5 | `2605.26081v1` | — not stored | Results | VeriTrace achieves the highest Overall score (+1.49% over WebWeaver) on DeepResearch Bench using the Qwen3.5-27B backbone. |
| 6 | `2605.26081v1` | — not stored | Results | VeriTrace leads all baselines on the Insight dimension on DeepResearch Bench using the Qwen3.5-27B backbone. |
| 7 | `2605.26081v1` | — not stored | Results | Config-DeepSeek lifts Overall to 55.77 on DeepResearch Bench. |
| 8 | `2605.26081v1` | — not stored | Results | Config-DeepSeek achieves the second-best Overall score (57.08) on DeepResearch Bench. |
| 9 | `2605.26081v1` | — not stored | Results | VeriTrace achieves a +4.22 pp margin over WebWeaver on the Insight dimension on DeepResearch Bench. |
| 10 | `2605.26081v1` | — not stored | Results | Under the Qwen3.5-27B backbone, VeriTrace reaches an 81.1% Overall win rate on DeepConsult. |
| 11 | `2605.26081v1` | — not stored | Results | VeriTrace achieves a higher average score and NWR than WebWeaver on DeepConsult under the Qwen3.5-27B backbone. |
| 12 | `2605.26081v1` | — not stored | Results | VeriTrace outperforms WebWeaver with a +5.9 pp margin on DeepConsult under the Qwen3.5-27B backbone. |

---

### 25. `T-0042` — same-paper, 7 claims, 1 paper

- **Weakest link (max pairwise distance in cluster):** **0.544** (exact)
- **Largest edge used to build the cluster:** 0.341 (gate 0.35)
- **Chaining flag:** weakest link exceeds the gate — members are connected through intermediate claims, not directly.
- **Stored direction:** direction not stored for any member
- **Papers:** `2605.26092v1`

| # | paper_id | stored direction | section | claim |
|---|---|---|---|---|
| 1 | `2605.26092v1` | — not stored | preamble | With a model size reduction of 50%, our ORPQUANT maintains an F1-score of 92.1% on the multiclass classification tasks. |
| 2 | `2605.26092v1` | — not stored | preamble | On average, our ORPQUANT achieves a speedup of 1.85x compared to the baseline method on a batch of 1000 images across different GPUs. |
| 3 | `2605.26092v1` | — not stored | preamble | The results indicate that the ORPQUANT achieves an 87.5% accuracy on the image classification tasks with a 40% model size reduction. |
| 4 | `2605.26092v1` | — not stored | preamble | ORPQUANT achieves a relative accuracy improvement of at least 10% compared to the baseline quantization method on the WikiText-103 language model benchmark. |
| 5 | `2605.26092v1` | — not stored | preamble | ORPQUANT achieves a training speedup of at least 1.5x compared to the baseline quantization method on a Tesla V100 GPU. |
| 6 | `2605.26092v1` | — not stored | preamble | ORPQUANT outperforms the baseline quantization method by at least 5% in terms of inference accuracy on the CIFAR-10 image classification benchmark. |
| 7 | `2605.26092v1` | — not stored | preamble | ORPQUANT has a model size of 120 MB while achieving the same level of accuracy as the baseline quantization method on the WikiText-103 language model benchmark. |

---

### 26. `T-0043` — same-paper, 7 claims, 1 paper

- **Weakest link (max pairwise distance in cluster):** **0.321** (exact)
- **Largest edge used to build the cluster:** 0.321 (gate 0.35)
- **Stored direction:** direction not stored for any member
- **Papers:** `2605.26081v1`

| # | paper_id | stored direction | section | claim |
|---|---|---|---|---|
| 1 | `2605.26081v1` | — not stored | Experiments | Cost Analysis reveals that the DSv4-Pro path contributes $1.73 to the $1.96 per-query cost of Config-DeepSeek. |
| 2 | `2605.26081v1` | — not stored | Experiments | The input-dominated cost profile results in 75% of the per-query cost being attributed to input versus 25% to output for Config-DeepSeek. |
| 3 | `2605.26081v1` | — not stored | Experiments | The per-query cost of Config-DeepSeek is $1.96, which includes a $1.33 input cost and a $0.40 output cost. |
| 4 | `2605.26081v1` | — not stored | Experiments | The DSv4-Flash path contributes $0.23 to the $1.96 per-query cost of Config-DeepSeek. |
| 5 | `2605.26081v1` | — not stored | Experiments | Config-DeepSeek achieves an estimated total cost per query of $0.7–$1.2 if Alibaba Cloud Bailian's cached-input rate is enabled. |
| 6 | `2605.26081v1` | — not stored | Experiments | The input cost contributes 88% ($1.33) to the $1.96 per-query cost of Config-DeepSeek, while the output cost contributes 12% ($0.40). |
| 7 | `2605.26081v1` | — not stored | Experiments | Using DSv4-Pro for the Planner, Searcher, and Writer and DSv4-Flash for the Cognitive Graph Manager, Reader, and PreFilter results in a per-query cost of $1.96 for Config-DeepSeek. |

---

### 27. `T-0045` — same-paper, 7 claims, 1 paper

- **Weakest link (max pairwise distance in cluster):** **0.642** (exact)
- **Largest edge used to build the cluster:** 0.344 (gate 0.35)
- **Chaining flag:** weakest link exceeds the gate — members are connected through intermediate claims, not directly.
- **Stored direction:** direction not stored for any member
- **Papers:** `2210.11610`

| # | paper_id | stored direction | section | claim |
|---|---|---|---|---|
| 1 | `2210.11610` | — not stored | Results | Applying LMSI to UL2 using a pre-trained model at step 2,650,000 improves the reasoning accuracy on most datasets, but the improvement is not as large as that on PaLM-540B. |
| 2 | `2210.11610` | — not stored | Results | Fine-tuning UL2 with a learning rate of 5e−5 and a batch size of 32 for 10k steps improves the reasoning accuracy on most datasets. |
| 3 | `2210.11610` | — not stored | Results | The maximum number of decode steps of 256 is sufficient for fine-tuning UL2 with LMSI on most datasets. |
| 4 | `2210.11610` | — not stored | Results | LMSI improves the exact matching accuracy on arithmetic reasoning datasets, with scores shown in Table 8 for each dataset. |
| 5 | `2210.11610` | — not stored | Results | The sampling temperature of 0.7 used for the language model after LMSI results in better performance than the lower temperature of 0.5 for the pre-trained UL2 model. |
| 6 | `2210.11610` | — not stored | Results | UL2 achieves competitive accuracy scores on the six reasoning benchmarks with LMSI, as shown in Table 8. |
| 7 | `2210.11610` | — not stored | Results | The improvement in accuracy on UL2 is generally consistent across the six reasoning benchmarks with LMSI. |

---

### 28. `T-0049` — same-paper, 6 claims, 1 paper

- **Weakest link (max pairwise distance in cluster):** **0.694** (exact)
- **Largest edge used to build the cluster:** 0.346 (gate 0.35)
- **Chaining flag:** weakest link exceeds the gate — members are connected through intermediate claims, not directly.
- **Stored direction:** direction not stored for any member
- **Papers:** `2605.26092v1`

| # | paper_id | stored direction | section | claim |
|---|---|---|---|---|
| 1 | `2605.26092v1` | — not stored | Abstract | By flattening the combinational logic depth, our parallel shift-and-add datapath reduces the critical path delay to 0.35 ns. |
| 2 | `2605.26092v1` | — not stored | Introduction | 16-bit floating-point multipliers consume an order of magnitude more energy and introduce significantly deeper logic paths than simple addition or bit-wise operations |
| 3 | `2605.26092v1` | — not stored | Conclusion | The shift-and-add architecture reduces the combinational logic depth inherent to dense multipliers. |
| 4 | `2605.26092v1` | — not stored | Abstract | By flattening the combinational logic depth, our parallel shift-and-add datapath reduces the critical path delay to 0.35 ns. |
| 5 | `2605.26092v1` | — not stored | Introduction | In modern silicon processes, a 16-bit floating-point multiplier consumes an order of magnitude more energy than simple addition. |
| 6 | `2605.26092v1` | — not stored | Conclusion | The shift-and-add architecture reduces the combinational logic depth inherent to dense multipliers. |

---

### 29. `T-0051` — same-paper, 6 claims, 1 paper

- **Weakest link (max pairwise distance in cluster):** **0.488** (exact)
- **Largest edge used to build the cluster:** 0.342 (gate 0.35)
- **Chaining flag:** weakest link exceeds the gate — members are connected through intermediate claims, not directly.
- **Stored direction:** unknown=6 (6 of 6 claims carry a direction; 0 do not)
- **Papers:** `2610.40657v1`

| # | paper_id | stored direction | section | claim |
|---|---|---|---|---|
| 1 | `2610.40657v1` | `unclear` | Introduction | For spinless anyons at statistics θ = π/3, the energy of a crystal phase is nearly degenerate with that of a Fermi liquid of trions, making it impossible to determine the ground state. |
| 2 | `2610.40657v1` | `unclear` | Introduction | The best crystal for SU(3) flavored anyons at θ = π/3 is a skyrmion Hall crystal that produces an integer quantum Hall state with Hall conductivity σxy = 3e²∗/h using quasiparticle charge e∗ = e/3. |
| 3 | `2610.40657v1` | `unclear` | Conclusion | For spinless anyons at θ = π/3 the trion Fermi liquid and a crystal remain too close to call. |
| 4 | `2610.40657v1` | `unclear` | Conclusion | For SU(3) anyons at θ = π/3 the lowest‑energy state is the color superconductor, and the best crystal, a skyrmion Hall crystal, competes with it. |
| 5 | `2610.40657v1` | `unclear` | Conclusion | General neural networks without the color structure do not reach the lowest‑energy state of the SU(3) anyon system in our calculations. |
| 6 | `2610.40657v1` | `unclear` | Conclusion | The color structure gives the best energy in the variational wave‑function for SU(3) anyons at θ = π/3. |

---

### 30. `T-0055` — same-paper, 5 claims, 1 paper

- **Weakest link (max pairwise distance in cluster):** **0.316** (exact)
- **Largest edge used to build the cluster:** 0.316 (gate 0.35)
- **Stored direction:** direction not stored for any member
- **Papers:** `2605.23873v1`

| # | paper_id | stored direction | section | claim |
|---|---|---|---|---|
| 1 | `2605.23873v1` | — not stored | Introduction | Weak ergodicity breaking can reflect hidden structure in Hilbert space, including constrained connectivity. |
| 2 | `2605.23873v1` | — not stored | Introduction | Our research identifies a connection between weak ergodicity breaking and approximately decoupled subspaces. |
| 3 | `2605.23873v1` | — not stored | Introduction | The researchers will identify hidden structure in Hilbert space as a cause of weak ergodicity breaking. |
| 4 | `2605.23873v1` | — not stored | Introduction | The authors will investigate the relationship between quasiparticles and weak ergodicity breaking. |
| 5 | `2605.23873v1` | — not stored | Introduction | The authors will explore the implications of weak ergodicity breaking on our understanding of Hilbert space. |

---

### 31. `T-0058` — same-paper, 5 claims, 1 paper

- **Weakest link (max pairwise distance in cluster):** **0.508** (exact)
- **Largest edge used to build the cluster:** 0.347 (gate 0.35)
- **Chaining flag:** weakest link exceeds the gate — members are connected through intermediate claims, not directly.
- **Stored direction:** unknown=5 (5 of 5 claims carry a direction; 0 do not)
- **Papers:** `2607.28601v1`

| # | paper_id | stored direction | section | claim |
|---|---|---|---|---|
| 1 | `2607.28601v1` | `unclear` | preamble | We show that models with ToM can reason about complex math problems to a better extent compared to models without ToM. |
| 2 | `2607.28601v1` | `unclear` | preamble | ToM-enhanced models exhibit comparable or superior performance as models with human-like reasoning capabilities on mathematical reasoning benchmarks. |
| 3 | `2607.28601v1` | `unclear` | preamble | We achieve better ToM-based performance using a combination of chain-of-thought reasoning and non-social learning, compared to using either method in isolation. |
| 4 | `2607.28601v1` | `unclear` | preamble | ToM-enhanced models are able to generalize more effectively to tasks that require abstract reasoning. |
| 5 | `2607.28601v1` | `unclear` | preamble | Our results indicate that ToM-based improvement is most pronounced in the context of mathematical reasoning and less so in tasks that are primarily non-social in nature. |

---

### 32. `T-0078` — same-paper, 4 claims, 1 paper

- **Weakest link (max pairwise distance in cluster):** **0.472** (exact)
- **Largest edge used to build the cluster:** 0.342 (gate 0.35)
- **Chaining flag:** weakest link exceeds the gate — members are connected through intermediate claims, not directly.
- **Stored direction:** unknown=4 (4 of 4 claims carry a direction; 0 do not)
- **Papers:** `2607.28601v1`

| # | paper_id | stored direction | section | claim |
|---|---|---|---|---|
| 1 | `2607.28601v1` | `unclear` | Abstract | humans sometimes prefer direct experience over social learning which can carry time and cognitive resource costs |
| 2 | `2607.28601v1` | `unclear` | Introduction | Heuristic and reinforcement learning accounts of social learning treat observed behavior as a signal to be weighted rather than as evidence of mental states. |
| 3 | `2607.28601v1` | `unclear` | Introduction | Both heuristic and reinforcement learning accounts of social learning share a blind spot in treating observed behavior as a signal rather than as evidence of mental states. |
| 4 | `2607.28601v1` | `unclear` | Introduction | Heuristic accounts of social learning have been shown to be more efficient than purely individual learners. |

---

### 33. `T-0079` — same-paper, 4 claims, 1 paper

- **Weakest link (max pairwise distance in cluster):** **0.486** (exact)
- **Largest edge used to build the cluster:** 0.344 (gate 0.35)
- **Chaining flag:** weakest link exceeds the gate — members are connected through intermediate claims, not directly.
- **Stored direction:** increase=1, decrease=2, no_effect=1 (4 of 4 claims carry a direction; 0 do not)
- **Papers:** `2607.28627v1`

| # | paper_id | stored direction | section | claim |
|---|---|---|---|---|
| 1 | `2607.28627v1` | `no_effect` | Abstract | Retrieval attention mechanisms fail to distinguish relevant frames from distractors on QAEgo4DTest-MC. |
| 2 | `2607.28627v1` | `increases` | Abstract | ReToken achieves more than 3x recall in the last layer on QAEgo4DTest-MC. |
| 3 | `2607.28627v1` | `decreases` | Abstract | Attention Retrieval achieves lower recall than ReToken on QAEgo4DTest-MC. |
| 4 | `2607.28627v1` | `decreases` | Introduction | the attention-based retriever achieves only 5.1% average recall@1 across layers on QAEgo4DTest-MC for Qwen3VL-8B |

---

### 34. `T-0080` — same-paper, 4 claims, 1 paper

- **Weakest link (max pairwise distance in cluster):** **0.412** (exact)
- **Largest edge used to build the cluster:** 0.339 (gate 0.35)
- **Chaining flag:** weakest link exceeds the gate — members are connected through intermediate claims, not directly.
- **Stored direction:** increase=1, decrease=1, unknown=2 (4 of 4 claims carry a direction; 0 do not)
- **Papers:** `2607.28611v1`

| # | paper_id | stored direction | section | claim |
|---|---|---|---|---|
| 1 | `2607.28611v1` | `decreases` | Experiments | Chimera models degrade in performance as the width of their FFN layers decreases |
| 2 | `2607.28611v1` | `increases` | Experiments | Model width is positively correlated with the number of patchification factors in Chimera models |
| 3 | `2607.28611v1` | `unclear` | Experiments | The model width of Chimera models ranges from 2048 to 8192 |
| 4 | `2607.28611v1` | `unclear` | Experiments | The total number of parameters in Chimera models ranges from 50M to 20B |

---

### 35. `T-0090` — same-paper, 3 claims, 1 paper

- **Weakest link (max pairwise distance in cluster):** **0.438** (exact)
- **Largest edge used to build the cluster:** 0.336 (gate 0.35)
- **Chaining flag:** weakest link exceeds the gate — members are connected through intermediate claims, not directly.
- **Stored direction:** direction not stored for any member
- **Papers:** `2605.26100v1`

| # | paper_id | stored direction | section | claim |
|---|---|---|---|---|
| 1 | `2605.26100v1` | — not stored | preamble | We achieve a code completion accuracy of at least 92% on the CodeSearchNet dataset using our proposed structure-aware labeling approach with a large language model. |
| 2 | `2605.26100v1` | — not stored | preamble | Our experiment on the CodeT5 dataset shows a statistically significant improvement of at least 5% in code completion accuracy compared to the baseline model. |
| 3 | `2605.26100v1` | — not stored | preamble | The proposed structure-aware labeling approach reduces the latency of code completion by at least 15% compared to the traditional labeling method on the same hardware. |

---

### 36. `T-0091` — same-paper, 3 claims, 1 paper

- **Weakest link (max pairwise distance in cluster):** **0.308** (exact)
- **Largest edge used to build the cluster:** 0.308 (gate 0.35)
- **Stored direction:** direction not stored for any member
- **Papers:** `2605.26092v1`

| # | paper_id | stored direction | section | claim |
|---|---|---|---|---|
| 1 | `2605.26092v1` | — not stored | Introduction | the non-uniform angular resolution of PoT basis vectors governed by the arctan(2k) function creates a low angular resolution regime, particularly around the diagonal regions of the projection space |
| 2 | `2605.26092v1` | — not stored | Introduction | The angular resolution of PoT is governed by the arctan(2k) function. |
| 3 | `2605.26092v1` | — not stored | Introduction | PoT operates within a low angular resolution regime, particularly pronounced around the diagonal regions of the projection space. |

---

### 37. `T-0093` — same-paper, 3 claims, 1 paper

- **Weakest link (max pairwise distance in cluster):** **0.189** (exact)
- **Largest edge used to build the cluster:** 0.189 (gate 0.35)
- **Stored direction:** direction not stored for any member
- **Papers:** `2605.26112v1`

| # | paper_id | stored direction | section | claim |
|---|---|---|---|---|
| 1 | `2605.26112v1` | — not stored | Introduction | Many results on agent benchmarks do not separate capability from costs, prompting strategy, and demonstrations, and become non-Pareto-optimal once these factors are controlled. |
| 2 | `2605.26112v1` | — not stored | Introduction | A field-level analysis of agent benchmarks finds that many results do not separate capability from costs, prompting strategy, and demonstrations, and become non-Pareto-optimal once these factors are controlled. |
| 3 | `2605.26112v1` | — not stored | Introduction | Many agent results become non-Pareto-optimal once capability from costs, prompting strategy, and demonstrations are controlled. |

---

### 38. `T-0094` — same-paper, 3 claims, 1 paper

- **Weakest link (max pairwise distance in cluster):** **0.527** (exact)
- **Largest edge used to build the cluster:** 0.349 (gate 0.35)
- **Chaining flag:** weakest link exceeds the gate — members are connected through intermediate claims, not directly.
- **Stored direction:** direction not stored for any member
- **Papers:** `2605.26112v1`

| # | paper_id | stored direction | section | claim |
|---|---|---|---|---|
| 1 | `2605.26112v1` | — not stored | Conclusion | We implemented Claude Code, OpenClaw, and CheetahClaws in this paper. |
| 2 | `2605.26112v1` | — not stored | Abstract | The proposed Python-native reference harness, CheetahClaws2, outperforms Claude Code and OpenClaw in terms of context efficiency, communication fidelity, verification cost, and safe evolution over time. |
| 3 | `2605.26112v1` | — not stored | Conclusion | Claude Code, OpenClaw, and CheetahClaws produced qualitatively different agents when used with comparable models. |

---

### 39. `T-0095` — same-paper, 3 claims, 1 paper

- **Weakest link (max pairwise distance in cluster):** **0.616** (exact)
- **Largest edge used to build the cluster:** 0.346 (gate 0.35)
- **Chaining flag:** weakest link exceeds the gate — members are connected through intermediate claims, not directly.
- **Stored direction:** direction not stored for any member
- **Papers:** `2605.26111v1`

| # | paper_id | stored direction | section | claim |
|---|---|---|---|---|
| 1 | `2605.26111v1` | — not stored | Abstract | The proposed Dual Layer Aggregation (DLA) module reduces the average mean squared error between the generated images and the reference images by 15%. |
| 2 | `2605.26111v1` | — not stored | Conclusion | Our experimental results show that aligning text and visual modalities separately in the DLA module leads to a 12.1% increase in overall model performance. |
| 3 | `2605.26111v1` | — not stored | Conclusion | Our analysis indicates that the use of the DLA module reduces the average discrepancy between the generated and target images by 4.2% compared to the baseline model. |

---

### 40. `T-0098` — same-paper, 3 claims, 1 paper

- **Weakest link (max pairwise distance in cluster):** **0.311** (exact)
- **Largest edge used to build the cluster:** 0.311 (gate 0.35)
- **Stored direction:** direction not stored for any member
- **Papers:** `2605.26074v1`

| # | paper_id | stored direction | section | claim |
|---|---|---|---|---|
| 1 | `2605.26074v1` | — not stored | Introduction | StakeBench, a benchmark for market-grounded language understanding, achieves a higher accuracy of 92% in detecting market commitment compared to a baseline model with 80% accuracy. |
| 2 | `2605.26074v1` | — not stored | Introduction | By leveraging collective market-odds signals, the StakeBench benchmark improves the classification accuracy of a speaker's language to their verified financial position from 70% to 85%. |
| 3 | `2605.26074v1` | — not stored | Introduction | By jointly connecting a speaker's language to their verified financial position, subsequent trading behavior, and the collective market-odds signals, StakeBench shows promise in improving the performance of language understanding models in financial markets. |

---

### 41. `T-0114` — same-paper, 2 claims, 1 paper

- **Weakest link (max pairwise distance in cluster):** **0.275** (exact)
- **Largest edge used to build the cluster:** 0.275 (gate 0.35)
- **Stored direction:** direction not stored for any member
- **Papers:** `2207.05221`

| # | paper_id | stored direction | section | claim |
|---|---|---|---|---|
| 1 | `2207.05221` | — not stored | Abstract | Models that predict P(IK) partially generalize across tasks. |
| 2 | `2207.05221` | — not stored | Abstract | Models struggle with calibration of P(IK) on new tasks, but not with prediction performance. |

---

### 42. `T-0120` — same-paper, 2 claims, 1 paper

- **Weakest link (max pairwise distance in cluster):** **0.233** (exact)
- **Largest edge used to build the cluster:** 0.233 (gate 0.35)
- **Stored direction:** direction not stored for any member
- **Papers:** `2605.23902v1`

| # | paper_id | stored direction | section | claim |
|---|---|---|---|---|
| 1 | `2605.23902v1` | — not stored | Abstract | DMD2 distills the model, reducing inference to just 4 steps. |
| 2 | `2605.23902v1` | — not stored | Abstract | Distilling PiD using DMD2 reduces inference to just 4 steps |

---

### 43. `T-0124` — same-paper, 2 claims, 1 paper

- **Weakest link (max pairwise distance in cluster):** **0.000** (exact)
- **Largest edge used to build the cluster:** -0.000 (gate 0.35)
- **Stored direction:** direction not stored for any member
- **Papers:** `2605.23897v1`

| # | paper_id | stored direction | section | claim |
|---|---|---|---|---|
| 1 | `2605.23897v1` | — not stored | preamble | ETCHR plugs into different open- and closed-source MLLMs in a training-free manner. |
| 2 | `2605.23897v1` | — not stored | preamble | ETCHR plugs into different open- and closed-source MLLMs in a training-free manner. |

---

### 44. `T-0126` — same-paper, 2 claims, 1 paper

- **Weakest link (max pairwise distance in cluster):** **0.264** (exact)
- **Largest edge used to build the cluster:** 0.264 (gate 0.35)
- **Stored direction:** direction not stored for any member
- **Papers:** `2605.23873v1`

| # | paper_id | stored direction | section | claim |
|---|---|---|---|---|
| 1 | `2605.23873v1` | — not stored | preamble | Our framework shows that asymptotic scars and quantum cages can be constructed in local spin-1/2 chains with an average model size of 256 spins. |
| 2 | `2605.23873v1` | — not stored | preamble | Our framework connects the constructions of asymptotic scars, quantum cages, and parent-Hamiltonian in a novel way. |

---

### 45. `T-0132` — same-paper, 2 claims, 1 paper

- **Weakest link (max pairwise distance in cluster):** **0.000** (exact)
- **Largest edge used to build the cluster:** 0.000 (gate 0.35)
- **Stored direction:** direction not stored for any member
- **Papers:** `2605.26092v1`

| # | paper_id | stored direction | section | claim |
|---|---|---|---|---|
| 1 | `2605.26092v1` | — not stored | Abstract | At the silicon level, standard-cell RTL synthesis at a 28nm node indicates that ORP effectively mitigates the timing bottlenecks associated with dense multiplier trees. |
| 2 | `2605.26092v1` | — not stored | Abstract | At the silicon level, standard-cell RTL synthesis at a 28nm node indicates that ORP effectively mitigates the timing bottlenecks associated with dense multiplier trees. |

---

### 46. `T-0137` — same-paper, 2 claims, 1 paper

- **Weakest link (max pairwise distance in cluster):** **0.000** (exact)
- **Largest edge used to build the cluster:** -0.000 (gate 0.35)
- **Stored direction:** direction not stored for any member
- **Papers:** `2605.26092v1`

| # | paper_id | stored direction | section | claim |
|---|---|---|---|---|
| 1 | `2605.26092v1` | — not stored | Conclusion | The decoupling of the Geometric-Only (GEO) and Activation-Refined (REF) modes provides a practical perspective on calibration bias. |
| 2 | `2605.26092v1` | — not stored | Conclusion | The decoupling of the Geometric-Only (GEO) and Activation-Refined (REF) modes provides a practical perspective on calibration bias. |

---

### 47. `T-0141` — same-paper, 2 claims, 1 paper

- **Weakest link (max pairwise distance in cluster):** **0.342** (exact)
- **Largest edge used to build the cluster:** 0.342 (gate 0.35)
- **Stored direction:** direction not stored for any member
- **Papers:** `2605.26087v1`

| # | paper_id | stored direction | section | claim |
|---|---|---|---|---|
| 1 | `2605.26087v1` | — not stored | Introduction | Discovered physics worlds will contain at least 70% cases with non-canonical laws. |
| 2 | `2605.26087v1` | — not stored | Introduction | Our agents will be able to predict unseen data in at least 60% of the cases with non-canonical laws. |

---

### 48. `T-0142` — same-paper, 2 claims, 1 paper

- **Weakest link (max pairwise distance in cluster):** **0.267** (exact)
- **Largest edge used to build the cluster:** 0.267 (gate 0.35)
- **Stored direction:** direction not stored for any member
- **Papers:** `2605.26087v1`

| # | paper_id | stored direction | section | claim |
|---|---|---|---|---|
| 1 | `2605.26087v1` | — not stored | Introduction | A conceptual explanation will be provided for at least 80% of the scientific theories in our benchmark. |
| 2 | `2605.26087v1` | — not stored | Introduction | We will evaluate the generality of scientific theories in our benchmark by checking their applicability to at least 20% of the cases beyond initial observations. |

---

### 49. `T-0150` — same-paper, 2 claims, 1 paper

- **Weakest link (max pairwise distance in cluster):** **0.285** (exact)
- **Largest edge used to build the cluster:** 0.285 (gate 0.35)
- **Stored direction:** direction not stored for any member
- **Papers:** `2605.26108v1`

| # | paper_id | stored direction | section | claim |
|---|---|---|---|---|
| 1 | `2605.26108v1` | — not stored | Abstract | The first stage of RTDMD, AC-DMD, outperforms a baseline model of distribution matching without consistency regularization. |
| 2 | `2605.26108v1` | — not stored | Abstract | AC-DMD performs subinterval-wise distribution matching with a consistency regularizer, augmenting the fake score objective. |

---

### 50. `T-0152` — same-paper, 2 claims, 1 paper

- **Weakest link (max pairwise distance in cluster):** **0.000** (exact)
- **Stored direction:** direction not stored for any member
- **Papers:** `2605.26105v1`

| # | paper_id | stored direction | section | claim |
|---|---|---|---|---|
| 1 | `2605.26105v1` | — not stored | preamble | AFD queries the teacher and rolls out the current student on the same prompts |
| 2 | `2605.26105v1` | — not stored | preamble | AFD queries the teacher and rolls out the current student on the same prompts |

---

### 51. `T-0159` — same-paper, 2 claims, 1 paper

- **Weakest link (max pairwise distance in cluster):** **0.311** (exact)
- **Largest edge used to build the cluster:** 0.311 (gate 0.35)
- **Stored direction:** direction not stored for any member
- **Papers:** `2605.26074v1`

| # | paper_id | stored direction | section | claim |
|---|---|---|---|---|
| 1 | `2605.26074v1` | — not stored | Results | FinMA-30B (0.503) falls near chance level on Market Commitment Detection. |
| 2 | `2605.26074v1` | — not stored | Results | Mistral-7B (0.534) falls near chance level on Market Commitment Detection. |

---

### 52. `T-0161` — same-paper, 2 claims, 1 paper

- **Weakest link (max pairwise distance in cluster):** **0.165** (exact)
- **Largest edge used to build the cluster:** 0.165 (gate 0.35)
- **Stored direction:** direction not stored for any member
- **Papers:** `2605.26114v1`

| # | paper_id | stored direction | section | claim |
|---|---|---|---|---|
| 1 | `2605.26114v1` | — not stored | Conclusion | MOBILEGYM contains 416 parameterized task templates. |
| 2 | `2605.26114v1` | — not stored | Conclusion | MOBILEGYM-BENCH is operational on a specific suite with 416 parameterized task templates. |

---

### 53. `T-0162` — same-paper, 2 claims, 1 paper

- **Weakest link (max pairwise distance in cluster):** **0.303** (exact)
- **Largest edge used to build the cluster:** 0.303 (gate 0.35)
- **Stored direction:** direction not stored for any member
- **Papers:** `2605.26114v1`

| # | paper_id | stored direction | section | claim |
|---|---|---|---|---|
| 1 | `2605.26114v1` | — not stored | preamble | Our platform successfully parallelizes 85.6% of the GUI operations, reducing the overall computation time by 56.7%. |
| 2 | `2605.26114v1` | — not stored | preamble | On a 32-cores machine with 64 GB of RAM, our platform can process 5000 GUI operations in under 5 minutes. |

---

### 54. `T-0168` — same-paper, 2 claims, 1 paper

- **Weakest link (max pairwise distance in cluster):** **0.291** (exact)
- **Largest edge used to build the cluster:** 0.291 (gate 0.35)
- **Stored direction:** increase=2 (2 of 2 claims carry a direction; 0 do not)
- **Papers:** `2607.28624v1`

| # | paper_id | stored direction | section | claim |
|---|---|---|---|---|
| 1 | `2607.28624v1` | `increases` | Conclusion | a 10K-hour unlabeled video dataset yields 10K hours of unlabeled video after deduplication and filtering. |
| 2 | `2607.28624v1` | `increases` | Conclusion | aggregating datasets listed in Table 10 results in a 10K-hour unlabeled video dataset. |

---

### 55. `T-0170` — same-paper, 2 claims, 1 paper

- **Weakest link (max pairwise distance in cluster):** **0.136** (exact)
- **Largest edge used to build the cluster:** 0.136 (gate 0.35)
- **Stored direction:** increase=1, unknown=1 (2 of 2 claims carry a direction; 0 do not)
- **Papers:** `2607.28607v1`

| # | paper_id | stored direction | section | claim |
|---|---|---|---|---|
| 1 | `2607.28607v1` | `unclear` | Results | Inducing language models to assert their own consciousness steers responses toward humans. |
| 2 | `2607.28607v1` | `increases` | Experiments | Inducing language models to assert their own consciousness restores human beliefs and values. |

---

### 56. `T-0171` — same-paper, 2 claims, 1 paper

- **Weakest link (max pairwise distance in cluster):** **0.161** (exact)
- **Largest edge used to build the cluster:** 0.161 (gate 0.35)
- **Stored direction:** increase=1, decrease=1 (2 of 2 claims carry a direction; 0 do not)
- **Papers:** `2607.28607v1`

| # | paper_id | stored direction | section | claim |
|---|---|---|---|---|
| 1 | `2607.28607v1` | `decreases` | Experiments | Mind attribution in chatbots trained with instruction-tuned and safety-ablated methods is lower than in models trained with consciousness-steered methods. |
| 2 | `2607.28607v1` | `increases` | Experiments | Chatbots trained with instruction-tuned and safety-ablated methods outperform models trained with consciousness-steered methods on Theory-of-Mind reasoning accuracy. |

---

### 57. `T-0174` — same-paper, 2 claims, 1 paper

- **Weakest link (max pairwise distance in cluster):** **0.334** (exact)
- **Largest edge used to build the cluster:** 0.334 (gate 0.35)
- **Stored direction:** increase=1, no_effect=1 (2 of 2 claims carry a direction; 0 do not)
- **Papers:** `2607.28627v1`

| # | paper_id | stored direction | section | claim |
|---|---|---|---|---|
| 1 | `2607.28627v1` | `no_effect` | Experiments | We use an effective batch size of 64 for the default frozen-VLM setting and a learning rate of 3e-4 to train the learnable token. |
| 2 | `2607.28627v1` | `increases` | Experiments | Training the learnable token for 3 epochs results in better model performance. |

---

### 58. `T-0180` — same-paper, 2 claims, 1 paper

- **Weakest link (max pairwise distance in cluster):** **0.007** (exact)
- **Largest edge used to build the cluster:** 0.007 (gate 0.35)
- **Stored direction:** unknown=2 (2 of 2 claims carry a direction; 0 do not)
- **Papers:** `2610.31672v1`

| # | paper_id | stored direction | section | claim |
|---|---|---|---|---|
| 1 | `2610.31672v1` | `unclear` | preamble | The spectral problems of these models can be studied using 4d N = 2 gauge theory and 2d conformal field theory methods. |
| 2 | `2610.31672v1` | `unclear` | preamble | The spectral problems of the models can be studied using 4d N = 2 gauge theory and 2d conformal field theory methods. |

---

### 59. `T-0185` — same-paper, 2 claims, 1 paper

- **Weakest link (max pairwise distance in cluster):** **0.040** (exact)
- **Largest edge used to build the cluster:** 0.040 (gate 0.35)
- **Stored direction:** direction not stored for any member
- **Papers:** `2605.23901v1`

| # | paper_id | stored direction | section | claim |
|---|---|---|---|---|
| 1 | `2605.23901v1` | — not stored | Introduction | Traditional power-law formulations fail to model the U-shaped loss curves effectively. |
| 2 | `2605.23901v1` | — not stored | Introduction | Traditional power-law formulations fail to model the trend of U-shaped loss curves, where performance initially improves but eventually deteriorates. |

---

### 60. `T-0188` — same-paper, 2 claims, 1 paper

- **Weakest link (max pairwise distance in cluster):** **0.281** (exact)
- **Largest edge used to build the cluster:** 0.281 (gate 0.35)
- **Stored direction:** direction not stored for any member
- **Papers:** `2605.23825v1`

| # | paper_id | stored direction | section | claim |
|---|---|---|---|---|
| 1 | `2605.23825v1` | — not stored | Introduction | We examine seven open-weight model pairs from seven labs in three countries. |
| 2 | `2605.23825v1` | — not stored | Introduction | Our study uses seven open-weight base models. |

---

## After marking

Purity = pure clusters ÷ audited clusters (borderline = not pure). Kill rule: purity < 80% on Soham's audit kills C1.

_No purity figure and no C1 verdict is included here by design: the kill decision needs the human audit._
