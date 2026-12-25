# Axion — Full System Guide (right now)

**Snapshot:** content verified 2026-10-24. Eval complete; ready for a controlled
walkthrough with caveats. This file replaces the previous point-in-time status
report.

This is the operational guide to Axion **as it exists today**: what the system
is, what is in it, how to start it, verify it and troubleshoot it — and what is
honestly *not* true yet. It is written for whoever has to run or review the
system, not to sell it.

Companion documents:

| Document | Authoritative for |
| :--- | :--- |
| [README](../README.md) | Product overview |
| [Technical reference](TECHNICAL-REFERENCE.md) | Install steps, API and configuration reference |
| `eval/README.md` | Evaluation harness usage, dataset caveats, targets |
| `CONTRIBUTING.md` / `SECURITY.md` | Development workflow / security posture |
| **this file** | The system *right now*: run it, verify it, operate it |

---

## 1. What Axion is

Axion turns a set of research papers into a **queryable, connected map of what
they claim** — and where those claims conflict. It fetches papers from arXiv,
extracts atomic claims with provenance (section, evidence span, structured
fields), stores them in a graph (Neo4j) and a vector index (ChromaDB), then uses
an LLM to judge which cross-paper claim pairs *support*, *contradict*, or are
*unrelated* to each other. From that graph it derives research gaps,
contradiction-resolving experiment proposals, consensus evolution over time, and
citation-weighted confidence.

Two things make it more than a document Q&A bot: everything is **claim-level with
provenance**, and the headline workflow is **contradiction-first** — surface the
conflict, explain it, and propose the minimal experiment that would settle it.

**Honest posture:** the pipeline works end to end, is tested and authenticated,
and the contradiction classifier now has a pre-registered four-variant pilot
(§11). That pilot is still too small to support a production precision claim,
and the system remains a self-hosted prototype, not a multi-tenant product
(§13).

---

## 2. Right-now snapshot (verified 2026-10-24)

| Area | State |
| :--- | :--- |
| **Live corpus** | 52 papers · 2,451 claims · 224 `CONTRADICTS` · 132 `SUPPORTS` (frozen V1 baseline, restore-verified); prior snapshot also recorded 93 `RELATED_TO`, 18 gaps, 36 experiment designs |
| **Stack** | 5 Compose services defined; **not running at last check** (Docker daemon stopped). API and web were smoke-tested locally on 2026-10-23 |
| **API** | 23 routes (22 under `/api` + `/healthz`), OpenAPI at `/docs`; `/api/health` returned `200` with Neo4j + Chroma connected and 2,451 claims |
| **Auth** | Shared `AXION_API_KEY` on every write/compute route **and** job polling; fail-closed |
| **Background work** | Durable RQ + Redis queue, separate `worker` process; `202` + `GET /api/jobs/{id}`; cross-process verified |
| **LLM chain** | `groq` (`openai/gpt-oss-20b`) → `gemini` (`gemini-3.8-flash`, thinking disabled); Claude available, not in the chain. Credentials are configured through the environment; live quota is not guaranteed |
| **Tests** | **252 passed / 12 deselected** offline; **15** judge-ablation tests; integration suite needs live services; CI on every push |
| **Frontend** | Next.js 16.2.6 (standalone), React 19, TS 5.7, Tailwind v4; `pnpm lint` 0 errors (2 known warnings); `pnpm build` passes |
| **Eval** | **Complete**: four-variant judge ablation on 286 reviewed pairs + 224-row audit; pre-registered report, summary, chart data and 1,144-line cache under `eval/results/` |
| **Walkthrough posture** | Ready for a controlled, scripted walkthrough; not a hands-off live run or production launch (§2.1) |

### 2.1 Walkthrough readiness (2026-10-24)

**Ready:** offline eval walkthrough, graph/UI browsing on the existing corpus,
API health, frontend production build.

**Not ready without a runbook:** the Compose stack is stopped; live LLM calls
depend on provider quota; only 4 confirmed contradictions exist in the audit.

**Minimum verification path:** start Docker Desktop → `docker compose up -d --build` →
wait for health → open `http://localhost:3000` → run one known query → show the
contradiction view and `eval/results/ablation_summary.md`. Do not ingest papers
or run a fresh multi-paper query during a live walkthrough unless quota and
latency are known.

---

## 3. Start it

### 3.1 Docker Compose — the supported path

```bash
cp .env.example .env          # then fill in the values below
docker compose up -d --build  # build both images and start all five services
docker compose ps             # expect: neo4j/redis/api/web healthy, worker up
```

> At the 2026-10-24 check the Docker daemon was stopped and no services were
> running. Start Docker Desktop before this command.

Required in `.env` before first start:

| Variable | Why |
| :--- | :--- |
| `NEO4J_PASSWORD` | Neo4j refuses to start without it |
| `AXION_API_KEY` | Write/compute routes fail **closed** (503) without it |
| `GROQ_API_KEY` and/or `GEMINI_API_KEY` | Without one, ingestion and queries fail on the first LLM call |

Endpoints once up: API `http://localhost:8000` (`/docs` for OpenAPI), web UI
`http://localhost:3000`, Neo4j Browser `http://localhost:7474` (bolt `7887`),
Redis `127.0.0.1:6389`. Neo4j and Redis are loopback-bound; the API and web are
published on all interfaces.

Frontend notes: `NEXT_PUBLIC_API_URL` is baked in at **build** time; changing it
needs `docker compose build web`. The web server also needs its own
`AXION_API_URL=http://api:8000` and `AXION_API_KEY` (both set by Compose from the
root `.env`) so its server-side proxy can attach the key.

### 3.2 Local development (no Docker)

```bash
python -m venv venv && venv\Scripts\activate      # Windows
pip install -r requirements.txt -r requirements-dev.txt
docker compose up -d neo4j redis                  # datastores only
python -m uvicorn api.main:app --reload --port 8000
cd axion && pnpm install && pnpm dev              # separate terminal
```

Optional: `python -m jobs.worker` in a third terminal to consume queued jobs
locally. On Windows the worker automatically uses RQ's `SimpleWorker` (no
`os.fork`), so per-job timeouts are not enforced there. Without `REDIS_URL` the
API runs all jobs in-process instead — fine for development, but jobs are then
lost on restart and invisible to other processes.

### 3.3 CLI — batch operations

```bash
python main.py --mode ingest --query "chain of thought prompting" --n 10
python main.py --mode contradict     # judge claim pairs + recalc confidence
python main.py --mode gaps           # discover research gaps
python main.py --mode experiments    # design experiments for contradictions
python main.py --mode query          # run a coordinator query from the shell
python main.py --mode confidence     # recompute confidence
python main.py --mode citations      # refresh citation weights
python main.py --mode schedule       # run one scheduler cycle in the foreground
python main.py --mode backup         # Neo4j backup (host-side, shells out to Docker)
```

### 3.4 Verify the deployment

```bash
python scripts/queue_smoke.py     # auth on job routes + submits a query, reports
                                  # whether the worker claims it (queued -> running)
python eval/measure_gate.py       # offline: replays the retrieval gate over the
                                  # live vector index; no LLM, no writes
pytest                            # the offline suite (252 tests)
```

The smoke script needs the API key (reads `AXION_API_KEY` or the repo-root
`.env`) and submits a **real** query, so it consumes LLM quota.

---

## 4. Architecture

### 4.1 Services (docker-compose.yml, project `axion`)

| Service | Image | Port(s) | Role |
| :--- | :--- | :--- | :--- |
| `neo4j` | `neo4j:5.18-community` | `127.0.0.1:7887` bolt, `7474` browser | Graph store; APOC enabled; schema initialised on boot |
| `redis` | `redis:7.4-alpine` | `127.0.0.1:6389` | Durable job registry + queue + cross-process progress mirror |
| `api` | root `Dockerfile` | `8000` | FastAPI, single Uvicorn worker, reads/writes the graph, enqueues jobs, every request path except heavy work |
| `worker` | same image as `api` | — | `python -m jobs.worker`; executes ingestion and research-query jobs |
| `web` | `axion/Dockerfile` | `3000` | Next.js standalone UI + server-side proxy that holds the API key |

State lives outside the containers: Neo4j in the `neo4j_data` volume, ChromaDB
vectors and downloaded PDFs in the bind-mounted `./data`, and Hugging Face model
weights in the `hf_cache` volume. Job state lives in Redis (TTL-bounded).

> ChromaDB is opened by two processes (API reads, worker writes) over `./data`.
> SQLite/WAL handles that, but keep the **worker at 1 replica** while
> `SCHEDULER_ENABLED=true`, and treat the graph as the source of truth.

### 4.2 One ingestion cycle, step by step

1. **Fetch** (`ingestion/arxiv_client.py`) — topic search on arXiv, PDF download
   with retry/backoff.
2. **Parse** (`ingestion/pdf_parser.py`) — text extraction, section split,
   chunking (800 chars, 100 overlap).
3. **Chunk embeddings** — `paper_chunks` collection in ChromaDB.
4. **Extract claims** (`agents/reader.py`, LLM, ≤ 8 per section, ≥ 20 chars) —
   structured claim + evidence span + section, persisted to Neo4j with
   `EXTRACTED_FROM`, and embedded into the `claims` collection.
5. **Retrieve candidates** (`embeddings/store.py`) — top-8 nearest claims by
   cosine distance; same-paper and same-claim pairs are skipped, and only pairs
   within `CONTRADICTION_MAX_DISTANCE` (0.35) reach the judge.
6. **Judge** (`agents/contradiction.py`, LLM + deterministic guard) — returns
   `CONTRADICTS` / `SUPPORTS` / `UNRELATED` with an explanation, confidence, and a
   three-part decomposition; a `CONTRADICTS` verdict is **demoted** unless all
   three decomposition flags are true.
7. **Persist relationships** — non-`UNRELATED` verdicts become `CONTRADICTS` /
   `SUPPORTS` edges in Neo4j.
8. **Gaps** (`agents/gap_finder.py`, LLM) — open questions from future-work and
   limitation sections, linked to claims by `RELATED_TO`.
9. **Experiments** (`agents/experiment_recommender.py`, LLM) — a minimal
   experiment design stored as JSON on the contradiction edge.
10. **Confidence** (`agents/confidence_updater.py`) — heuristic propagation
    (`base + 0.08·supports − 0.12·contradictions`).

A **research query** (Coordinator v2) plans → retrieves → reflects (≤ 3
iterations) → synthesises a cited report; it runs as a queued job, never inside
the HTTP request.

### 4.3 Component map

| Component | Path | Responsibility | LLM? |
| :--- | :--- | :--- | :--: |
| arXiv client | `ingestion/arxiv_client.py` | topic search, PDF download | ❌ |
| PDF parser | `ingestion/pdf_parser.py` | text, sections, chunks | ❌ |
| Scheduler | `ingestion/scheduler.py` | periodic/custom ingestion; **enqueues** when a queue exists | ❌ |
| Progress tracker | `ingestion/progress.py` | status + logs for the UI, mirrored via Redis | ❌ |
| Reader | `agents/reader.py` | structured claim extraction + provenance | ✅ |
| Contradiction agent | `agents/contradiction.py` | candidate gate + relationship adjudication + demotion guard | ✅ |
| Gap finder | `agents/gap_finder.py` | gaps from future work + claim clusters | ✅ |
| Experiment recommender | `agents/experiment_recommender.py` | minimal resolving-experiment design | ✅ |
| Confidence updater | `agents/confidence_updater.py` | heuristic propagation | ❌ |
| Temporal agent | `agents/temporal.py` | consensus evolution, dispute timelines | ✅ |
| Citation agent | `agents/citation.py` | Semantic Scholar counts + weighting helper | ❌ |
| Coordinator v2 | `agents/coordinator_v2.py` (+ planner/reflector/synthesizer) | multi-step question answering | ✅ |
| Graph layer | `graph/neo4j_client.py`, `neo4j_queries.py`, `neo4j_schema.py` | driver, Cypher, schema | ❌ |
| Vector layer | `embeddings/store.py` | `claims` + `paper_chunks` collections | ❌ |
| Job queue | `jobs/` (`backend`, `store`, `tasks`, `worker`, `redis_conn`) | durable queue + worker, in-process fallback | ❌ |
| LLM router | `llm.py` | provider chain, retries, cooldown, optional cache | — |
| API | `api/main.py`, `api/models.py` | 22 `/api` routes + `/healthz` | — |
| Frontend | `axion/` | six-view workspace + server-side proxy | — |

---

## 5. Data model

### 5.1 Neo4j (graph store)

- **Nodes:** `Paper` (unique `arxiv_id`), `Claim` (unique `claim_id`),
  `Gap` (unique `gap_id`); `Benchmark` / `Dataset` / `Method` constraints exist
  but **no code populates those nodes**.
- **Edges:** `EXTRACTED_FROM` (claim → paper), `CONTRADICTS`, `SUPPORTS`,
  `RELATED_TO` (claim ↔ claim / gap).
- **Claim properties:** text, `section`, `evidence_span`, `base_confidence`,
  `confidence`, `paper_year`, structured fields (`subject`, `metric`,
  `direction`, …), and provenance links.
- **Experiment designs** are stored as JSON on the `CONTRADICTS` edge, not as
  separate nodes.
- Indexes cover year, section, confidence, subject, metric and direction.
- Schema is created idempotently at startup (`graph/neo4j_schema.py`).

### 5.2 Redis (queue + shared job state)

| Key | Contents |
| :--- | :--- |
| `rq:queue:axion` | pending jobs (RQ) |
| `axion:job:<id>` | job record: `{id, kind, status, created_at, started_at, finished_at, result, error}` |
| `axion:jobs:index` | ZSET of job ids by creation time |
| ingestion progress keys | the UI progress mirror |

Job records expire after `JOB_TTL_SECONDS` (default 1 day). The API and the
worker share this state, which is why job polling survives an API restart.

### 5.3 ChromaDB (vector store) and files

- `claims` — one 384-dim embedding per claim (`all-MiniLM-L6-v2`, computed locally).
- `paper_chunks` — section chunks used for retrieval during synthesis.
- `data/papers/` downloaded PDFs · `data/db/chroma/` vector store ·
  `data/backups/` Neo4j backups.

---

## 6. API surface

Base URL `http://localhost:8000`. OpenAPI: `/docs`, `/redoc`, `/openapi.json`.
🔑 = requires `X-API-Key: <AXION_API_KEY>`; if the key is unset the route
returns **503** (fail-closed), and a wrong/missing key returns **401**. The
legacy `X-Trigger-Secret` header is still accepted on the ingestion triggers.
Global rate limit 60/min per IP, with tighter per-route limits below.

| Method | Path | Purpose | Auth | Limit |
| :--- | :--- | :--- | :--: | :--- |
| GET | `/healthz` | liveness; always 200 while serving | — | — |
| GET | `/api/health` | readiness; 503 if Neo4j/Chroma unreachable | — | — |
| GET | `/api/metrics` | in-memory metrics summary | — | — |
| GET | `/api/stats` | graph counts | — | — |
| GET | `/api/claims` | list claims (`limit`, `offset`) | — | — |
| GET | `/api/claims/{id}/provenance` | full provenance chain for a claim | — | — |
| GET | `/api/contradictions` | contradictions (`min_confidence`, `limit`) | — | — |
| GET | `/api/experiments/{contradiction_id}` | stored experiment design | — | — |
| POST | `/api/experiments/{contradiction_id}/design` | design + store an experiment | 🔑 | 5/min |
| GET | `/api/gaps` | gaps (`?source=`) | — | — |
| POST | `/api/query` | **enqueue** a research query → `202 {job_id}` | 🔑 | 10/min |
| GET | `/api/jobs` | recent jobs, newest first (`limit` ≤ 100) | 🔑 | — |
| GET | `/api/jobs/{job_id}` | job status + result | 🔑 | — |
| GET | `/api/temporal/evolution` | consensus evolution (`topic`, years) | — | — |
| GET | `/api/temporal/disputes` | dispute timeline (`topic`) | — | — |
| GET | `/api/confidence/distribution` | confidence histogram | — | — |
| GET | `/api/confidence/most-changed` | biggest confidence moves | — | — |
| POST | `/api/confidence/recalculate` | recompute confidence for all claims | 🔑 | 2/min |
| GET | `/api/ingestion/status` | last run + running flag (queue-aware) | — | — |
| GET | `/api/ingestion/progress` | live progress + logs (Redis-mirrored) | — | — |
| POST | `/api/ingestion/trigger` | **enqueue** one ingestion cycle → `202` | 🔑 | 2/min |
| POST | `/api/ingestion/custom` | **enqueue** `{topic, limit}` (1–50) → `202` | 🔑 | 5/min |
| GET | `/api/graph` | nodes/edges for the graph canvas | — | — |

The frontend never sees the key. Write/compute calls go through the Next.js
route handler `axion/app/api/backend/[...path]/route.ts`, which matches an
explicit **method + path allowlist** (5 POST patterns + `GET jobs/{id}`),
attaches the key server-side, and returns 404 for anything else — so it cannot
be used as an open proxy. Read-only endpoints are called directly from the
browser.

---

## 7. Background jobs — the contract

Every long operation is a job. The request returns immediately; the client polls.

```bash
# submit (also used by ingestion triggers)
curl -X POST http://localhost:8000/api/query \
  -H "Content-Type: application/json" -H "X-API-Key: $AXION_API_KEY" \
  -d '{"question": "Do larger models benefit more from chain-of-thought prompting?"}'
# -> {"job_id":"...","status":"queued","backend":"rq"}

# poll
curl http://localhost:8000/api/jobs/<job_id> -H "X-API-Key: $AXION_API_KEY"
# -> {"id","kind","status","created_at","started_at","finished_at","result","error","backend"}
```

- `status` ∈ `queued` · `running` · `completed` · `failed`.
- **Two backends, one contract:** `backend: "rq"` when `REDIS_URL` is set (jobs
  are durable and executed by the worker process); `backend: "inline"` otherwise
  (thread pool in the API process — development only).
- **Failure text is sanitized:** clients see
  `"Job failed. Check the server logs for details."`; the full exception is
  logged (`docker compose logs worker`).
- **Ingestion exclusivity:** the scheduler enqueues instead of running, and
  `active_ingestion_job()` reads the shared registry, so a second ingestion
  request gets `409` while one is active — across processes.
- **Retries:** RQ re-queues a job whose worker was killed mid-flight; a job
  killed while `running` is retried when a worker returns.
- **Timeouts:** `JOB_TIMEOUT_SECONDS` (1800) is handed to RQ; per-job timeout
  enforcement requires `os.fork` (Linux containers), not Windows `SimpleWorker`.
- Internal `_payload` is stripped from every API response (`public_view`), so job
  polling cannot leak the submitted question payload beyond the job's own result.

---

## 8. LLM layer

| Setting | Value today |
| :--- | :--- |
| Chain | `["groq", "gemini"]` (Claude is configured but not in the chain) |
| Groq model | `openai/gpt-oss-20b` (reasoning models run with `reasoning_effort=low`) |
| Gemini model | `gemini-3.8-flash` with `GEMINI_THINKING_BUDGET=0` (Gemini 3.x otherwise burns ~110–130 hidden thought tokens per call) |
| Transient errors | retried on a short schedule (2 s / 5 s / 10 s) |
| Rate limits | retried on the **same** provider first (5 attempts at 5 s / 15 s / 45 s / 120 s / 300 s), then fall through to the next provider |
| Hard failures | provider is **benched** for `LLM_PROVIDER_COOLDOWN_SECONDS` (300 s), so a dead provider does not cost retry time on every call |
| Cache | optional in-process `LLM_CACHE_ENABLED` (default off) |
| Observable via | `/api/metrics` (calls, tokens, timings) and structured logs |

If **every** provider is unavailable the chain raises
`All LLM providers exhausted after retries. Chain tried: [...]` → the stage fails
cleanly, the error is logged and listed under `STAGE FAILURES` in the run summary.
Free-tier quota, not provider health, is the binding constraint in practice: a full
pass spends Groq's 200,000 tokens/day and Gemini's 20 requests/day, and both have
been observed capping out mid-run (2026-10-17). An exhausted attempt still writes a
ledger row with `ok=0` and `cost_usd=0`, so it is auditable but never billed.

Re-running the same `--run-id … --stages <name>` therefore resumes rather than
restarts: the stage skips every item that already has an `ok=1` ledger row
(`item_id` scope), and only the remaining items call the provider. Do not loop a
rate-limited stage by hand — stop at the wall and resume once quota returns.

---

## 9. Configuration

All of it comes from `.env` (loaded by `config.py`). The values that matter:

| Variable | Default | Meaning |
| :--- | :--- | :--- |
| `NEO4J_URI` / `NEO4J_USERNAME` / `NEO4J_PASSWORD` | `bolt://localhost:7887` / `neo4j` / — | graph connection (password required) |
| `GROQ_API_KEY` / `GEMINI_API_KEY` / `ANTHROPIC_API_KEY` | — | LLM credentials |
| `GEMINI_MODEL` / `GEMINI_THINKING_BUDGET` | `gemini-3.8-flash` / `0` | Gemini model + thinking budget |
| `LLM_PROVIDER_COOLDOWN_SECONDS` | `300` | provider bench time after a hard failure |
| `LLM_CACHE_ENABLED` | `false` | in-process response cache |
| `AXION_API_KEY` | — (fail-closed) | shared secret for write/compute **and** job routes |
| `TRIGGER_SECRET` | — | legacy `X-Trigger-Secret` alias |
| `REDIS_URL` | — (⇒ in-process jobs) | queue + shared job state (Compose sets the bundled Redis) |
| `JOB_TTL_SECONDS` / `JOB_TIMEOUT_SECONDS` | `86400` / `1800` | job retention / job timeout |
| `CONTRADICTION_MAX_DISTANCE` | `0.35` | max cosine distance that reaches the LLM judge |
| `SCHEDULER_ENABLED` / `SCHEDULER_INTERVAL_HOURS` / `SCHEDULER_PAPERS_PER_RUN` | `false` / `6` / `5` | periodic ingestion in the API process (single process only) |
| `ALLOWED_ORIGINS` | `http://localhost:3000,http://localhost:5173` | CORS allow-list |
| `NEXT_PUBLIC_API_URL` | `http://localhost:8000` | browser → API base (build-time, public) |
| `AXION_API_URL` | `http://localhost:8000` | web server → API base (runtime, e.g. `http://api:8000` in Compose) |
| `LOG_LEVEL` / `LOG_FORMAT` | `INFO` / `text` | logging |

Non-env constants in `config.py`: embedding model `all-MiniLM-L6-v2`,
`CHUNK_SIZE=800`, `CHUNK_OVERLAP=100`, `MAX_CLAIMS_PER_PAPER=8`,
`GROQ_MODEL=openai/gpt-oss-20b`, the scheduler topics (all LLM-related).

---

## 10. Testing and CI

```bash
pytest                  # offline suite: 252 passed, 12 deselected (no services needed)
pytest eval/tests/test_judge_ablation.py -q   # 15 offline ablation tests
pytest -m integration   # opt-in: needs live Neo4j + ChromaDB (and sometimes LLM)
pytest tests/test_jobs.py -q          # queue + worker policy
pytest tests/test_llm_router.py -q    # provider fallback, cooldown, retries
cd axion; pnpm lint; pnpm build       # frontend: 0 lint errors, type-checked build
```

CI (`.github/workflows/ci.yml`) runs the offline backend suite and a frontend
production build on every push/PR to `main`. Coverage is not measured.

What is **not** covered: view-level frontend tests, a load/soak test, and any
test that needs real provider quota.

---

## 11. Evaluation state (the honest version)

Two questions, two answers.

**Retrieval — measured, deterministic.** `eval/measure_gate.py` replays the
production top-8 search over all 2,451 claims (11,891 unique pairs):

| Gate | Pairs sent to the judge | Claims with a candidate |
| ---: | ---: | ---: |
| `0.95` (previous) | **100 %** — the gate was inert | 100 % |
| `0.35` (current) | **42.4 %** — 5,044 pairs (57.6 % fewer judge calls) | 80.2 % |

Pair distances: min 0.000, p50 0.380, p90 0.540, p99 0.647, max 0.769.

**Judging — measured in a pre-registered four-variant pilot (2026-10-23).**
The full reviewed set is `eval/Data/axion_pairs.csv` (286 cross-paper pairs:
4 `CONTRADICTS` / 11 `SUPPORTS` / 271 `UNRELATED`). The primary metric is the
224-row human audit `eval/Data/contradicts_review_labeled.csv` (220 verified
false positives, 4 confirmed contradictions).

Primary audit result:

| Variant | Configuration | FPs stopped / 220 | TP kept / 4 |
| :--- | :--- | ---: | ---: |
| A | gate 0.95; old prompt; guard off; `groq/openai/gpt-oss-20b` | 208/220 | 3/4 |
| B | gate 0.35; old prompt; guard off; `groq/openai/gpt-oss-20b` | 219/220 | 0/4 |
| C | gate 0.35; current prompt; guard on; `groq/openai/gpt-oss-20b` | 220/220 | 1/4 |
| D | gate 0.35; current prompt; guard on; `gemini/gemini-3.8-flash` | 220/220 | 0/4 |

Full-set `CONTRADICTS` metrics (precision / recall / macro F1):

| Variant | Flagged | TP | FP | Precision (95% CI) | Recall (95% CI) | Macro F1 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| A | 15 | 3 | 12 | 0.200 [0.070, 0.452] | 0.750 [0.301, 0.954] | 0.532 |
| B | 1 | 0 | 1 | 0.000 [0.000, 0.793] | 0.000 [0.000, 0.490] | 0.354 |
| C | 1 | 1 | 0 | 1.000 [0.207, 1.000] | 0.250 [0.046, 0.699] | 0.514 |
| D | 0 | 0 | 0 | n/a | 0.000 [0.000, 0.490] | 0.380 |

What the pilot says:

- **C suppresses all 220 verified false positives but keeps only 1/4 confirmed
  contradictions.** A keeps 3/4 but leaves 12 verified false positives. B keeps
  0/4; D flags nothing on the full set, so its precision is undefined.
- **The 0.35 gate drops pair `124`** (distance `0.501931`), one of the four
  confirmed contradictions, before B/C/D judge it. A's 0.95 gate keeps it.
- **A/B self-consistency is 22/34** on gate-passing pairs (0.647 [0.479, 0.785]);
  12 verdicts flip with the same model and prompt. A single run is not stable.
- **C's guard did nothing on this dataset** (0 demotions); C-without-guard is
  identical to C. The B-vs-C difference is attributable to the prompt, not the
  guard.
- **18 of 24 pairwise comparisons are `within noise`** under overlapping Wilson
  95% intervals; this is a descriptive screen, not a hypothesis test.

Read this as **pilot evidence, not a production estimate**:

- Only 4 confirmed positives; one-pair changes move precision and recall a lot.
- 62 of the 286 full-set rows come from `labeled_pairs_cleaned` with unverified
  negative provenance; the primary audit uses only the 224 reviewed rows.
- D changes both provider and model, so it is not a clean estimate of model
  strength. A–C use the current `openai/gpt-oss-20b`; the original 1.8% production
  figure came from `llama-3.1-8b-instant` at gate 0.95 with the old prompt, so the
  model swap is unmeasured.
- More reviewed positives, replicate runs, and a same-model baseline are needed
  before claiming a stable ranking.

Artifacts: `eval/results/judge_ablation.md` (pre-registered report),
`eval/results/judge_ablation.json` (machine-readable),
`eval/results/ablation_summary.md` (summary),
`eval/results/ablation_chart_data.json` (chart aggregates), and
`eval/results/ablation_cache.jsonl` (1,144 rows; resumable).

---

## 12. Security posture

- **Shared-key auth**, not accounts. One `AXION_API_KEY` gates everything that
  spends tokens, mutates the graph, or returns job results; it fails closed.
- **The key stays server-side.** It is held by the Next.js server and injected
  by the proxy route; it is never part of the browser bundle. Verified: no secret
  in any served JS chunk.
- **Datastores are loopback-bound** (Neo4j, Redis). The API and web UI are not.
- **Errors are generic** to clients and detailed in logs.
- **Secrets are environment-only.** `.env` is gitignored and keys are never
  committed or bundled into the client. Rotate any credential that has been
  shared outside its deployment.
- **Not present:** TLS/reverse proxy, per-user identity, quotas, secret manager,
  scheduled backups, APOC restriction.

Do not expose this stack to an untrusted network as-is.

---

## 13. What is not true yet (do not claim it)

1. **No production-grade contradiction-quality number.** A pre-registered pilot
   exists (§11), but only 4 confirmed positives and C keeps 1/4; do not claim
   high precision or a stable variant ranking.
2. **No per-user auth or multi-tenancy.** One shared key, no accounts, roles, or
   quotas.
3. **No production deployment story.** Plain HTTP, no reverse proxy, no domain,
   backups are manual and host-side.
4. **No durable metrics/observability.** `/api/metrics` resets on restart; no
   tracing, alerting or persistent store.
5. **Single-process ingestion.** The scheduler and metrics are process-local; the
   worker must stay at 1 replica while the scheduler is enabled.
6. **No human-in-the-loop correction** — nothing can be accepted, rejected or
   edited from the UI, and no feedback reaches the system.
7. **Feature gaps:** no export (PDF/Markdown/CSV), no notifications, no
   collaboration, no mobile/offline mode, no multilingual support, query history
   is browser-local, gaps carry no stored confidence.
8. **Coverage is ML/LLM-flavoured** (the default scheduler topics are all
   LLM-related); no domain guarantees.
9. **No migration framework** — schema changes are ad-hoc scripts.
10. **Live LLM features depend on provider quota.** Provider credentials are
    configured, but a
    fresh multi-paper run can still hit free-tier limits.

---

## 14. Troubleshooting

| Symptom | Check |
| :--- | :--- |
| Compute routes return **503** | `AXION_API_KEY` unset on the server — it fails closed by design |
| Compute routes return **401** in the UI | The web server's `AXION_API_KEY` differs from the API's |
| Jobs stay **queued** forever | `docker compose logs worker` — it needs `REDIS_URL` and prints `*** Listening on axion`; run `python scripts/queue_smoke.py` |
| A job is **running** but never finishes | LLM retries/cooldowns; with every provider dead it fails after several minutes. Check `docker compose logs worker` for the real error |
| Query returns a generic failure | The full exception is only in the worker logs (client text is sanitized on purpose) |
| `/api/health` returns 503 | Neo4j or ChromaDB unreachable; check `docker compose ps` and `NEO4J_PASSWORD` |
| Frontend cannot reach the API | `NEXT_PUBLIC_API_URL` is baked in at build time — rebuild the `web` image |
| `pytest` fails on collection | You're running integration tests without services; use plain `pytest` (they're deselected) |
| Port conflicts | Host ports in use: 7887, 7474, 8000, 6389, 3000 |
| Worker crash-loops with `'str' object has no attribute 'decode'` | Fixed — upgrade past commit `82526c3` (the Redis client must run in bytes mode) |

---

## 15. Ownership of facts

If this file and another doc disagree, trust them in this order:
`README.md` (usage) → this file (current operation) → `CONTRIBUTING.md`
(workflow). Anything about evaluation results lives in
`eval/results/judge_ablation.md`; harness semantics and targets live in
`eval/README.md`.

**Repository naming.** The project is **Axion**. Only the local checkout folder
may still be named `schimesh`; a legacy Docker volume named
`scimesh_neo4j_data` is no longer referenced by `docker-compose.yml`.
