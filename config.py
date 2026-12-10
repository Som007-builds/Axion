import copy
import os
from dotenv import load_dotenv
from pathlib import Path

load_dotenv()

# ─── LLM ─────────────────────────────────────────────────────
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
CLAUDE_MODEL = "claude-sonnet-4-20250514"

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")

# Output tokens Gemini 2.5+/3.x may spend on hidden "thinking" before answering.
# Measured 2026-10-17 on gemini-3.8-flash: ~110-130 tokens even for a
# two-character reply, which is enough to consume a small max_tokens budget and
# return empty text. Axion's prompts ask for short JSON, so thinking is waste.
# 0 disables it; -1 lets the model decide.
GEMINI_THINKING_BUDGET = int(os.getenv("GEMINI_THINKING_BUDGET", "0"))

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GROQ_MODEL = "openai/gpt-oss-20b"

# Primary provider: "groq", "gemini", or "claude"
LLM_PROVIDER = "groq"

# Provider fallback chain — tried in order when the primary is rate-limited.
# Set to a single-element list to disable fallback.
LLM_PROVIDER_CHAIN = ["groq", "gemini"]

# After a provider fails hard (quota spent, decommissioned model, bad key), skip
# it for this many seconds instead of paying the full retry schedule on every
# subsequent call. Free-tier Groq caps are daily, so retrying it 5 times (~185s)
# per call just makes every request slow.
LLM_PROVIDER_COOLDOWN_SECONDS = int(os.getenv("LLM_PROVIDER_COOLDOWN_SECONDS", "300"))

# LLM cache: set to True to enable in-process response caching (saves API calls
# for repeated identical prompts, e.g. during dev / repeated contradiction checks)
LLM_CACHE_ENABLED = os.getenv("LLM_CACHE_ENABLED", "false").lower() == "true"

# Content-addressed SQLite cache for LLM responses (Step 2, Lever 1). Off by
# default so production behaviour is unchanged. Key = hash of (stage, model,
# prompt template version, normalised prompt), stored in the ledger DB's own
# `llm_cache` table — never inside `llm_calls`. A hit returns the stored
# response and writes an `llm_calls` row with `cache_hit=1`, cost 0, and the
# would-have-been tokens recorded as saved rather than spent.
LLM_CACHE_SQLITE_ENABLED = os.getenv(
    "LLM_CACHE_SQLITE_ENABLED", "false"
).lower() == "true"

# ─── Model routing (Step 2, Lever 4) ─────────────────────────
# Per-stage routing policy, keyed by the canonical stage name the router
# resolves (utils.cost_ledger.STAGES). Each policy is:
#
#   primary    one lane, "provider:model" — the stage's first choice
#   fallback   lanes tried in order only when the primary fails at the
#              transport level (today's provider chain); they are NOT equal
#              primary lanes
#   escalation one lane retried ONCE when the primary response trips one of
#              the stage's deterministic output triggers; None = no escalation
#   triggers   machine-readable codes that may fire an escalation; each comes
#              from a signal the stage already produces (see
#              agents.contradiction.escalation_trigger), never a model score
#
# Shipped default = today: Groq primary, Gemini as the existing last-resort
# fallback, and no escalation configured. Merging this table changes nothing
# until a run opts in with a different policy. Step 1 measured Gemini at
# 39 calls / 2 ok under the free-tier 20-request/day cap and repeated 503s, so
# it is deliberately a fallback lane here — never an equal primary lane.
ESCALATION_UNPARSEABLE_OUTPUT = "UNPARSEABLE_OUTPUT"
ESCALATION_SCHEMA_VIOLATION = "SCHEMA_VIOLATION"
ESCALATION_EMPTY_RESPONSE = "EMPTY_RESPONSE"
ESCALATION_TRIGGERS = (
    ESCALATION_UNPARSEABLE_OUTPUT,
    ESCALATION_SCHEMA_VIOLATION,
    ESCALATION_EMPTY_RESPONSE,
)

LLM_MODELS = {
    "groq": GROQ_MODEL,
    "gemini": GEMINI_MODEL,
    "claude": CLAUDE_MODEL,
}

# Today's effective chain: LLM_PROVIDER_CHAIN with the configured primary
# inserted first when it is missing — the same rule llm.call_llm applies.
_DEFAULT_LANE_CHAIN = (
    list(LLM_PROVIDER_CHAIN) if LLM_PROVIDER_CHAIN else [LLM_PROVIDER]
)
if LLM_PROVIDER not in _DEFAULT_LANE_CHAIN:
    _DEFAULT_LANE_CHAIN.insert(0, LLM_PROVIDER)


def _lane(provider: str) -> str:
    """One routing lane: the provider plus the model it is configured for."""
    return f"{provider}:{LLM_MODELS[provider]}"


# Keep in sync with utils.cost_ledger.STAGES; tests/test_model_routing.py
# asserts the two tuples stay identical.
ROUTING_STAGES = (
    "extraction",
    "check_pair",
    "gap_finder",
    "planner",
    "reflector",
    "synthesizer",
    "temporal",
    "experiment_recommender",
)

LLM_ROUTING: dict[str, dict] = {
    stage: {
        "primary": _lane(_DEFAULT_LANE_CHAIN[0]),
        "fallback": tuple(_lane(p) for p in _DEFAULT_LANE_CHAIN[1:]),
        "escalation": None,
        "triggers": (),
    }
    for stage in ROUTING_STAGES
}

# Snapshot of the shipped table. While the live LLM_ROUTING still equals this,
# the router keeps today's exact provider-chain code path, so the default is
# byte-identical to the pre-routing behaviour; only an opt-in replacement
# activates per-stage routing and escalation.
DEFAULT_LLM_ROUTING = copy.deepcopy(LLM_ROUTING)

# ─── Paths ───────────────────────────────────────────────────
BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "data"
DB_PATH = DATA_DIR / "db" / "axion.db"
PAPERS_DIR = DATA_DIR / "papers"
CHROMA_DIR = Path(os.getenv("CHROMA_DIR") or str(DATA_DIR / "db" / "chroma"))
# Optional prefix for every Chroma collection. Empty preserves the historical
# names exactly; a deployment sets e.g. CHROMA_PREFIX="corpus_a_" to isolate
# its vectors inside a shared Chroma directory.
CHROMA_PREFIX = os.getenv("CHROMA_PREFIX", "").strip()

# ─── Embeddings ──────────────────────────────────────────────
EMBEDDING_MODEL = "all-MiniLM-L6-v2"
CHUNK_SIZE = 800
CHUNK_OVERLAP = 100

# ─── Agent settings ──────────────────────────────────────────
MAX_CLAIMS_PER_PAPER = 8

# Maximum ChromaDB distance (1 − cosine similarity) for a candidate pair to
# reach the LLM judgment stage.
#
# Measured on the live 2,389-claim index (2026-10-17): nearest-neighbour
# distances run 0.00–0.63 (p50 0.33), so the historical gate of 0.95 admitted
# **100%** of neighbours — every claim was judged against 8 arbitrary
# neighbours regardless of relevance, which is a root cause of the ~1.8%
# audited contradiction precision. 0.35 ≈ cosine similarity 0.65: it keeps the
# nearest neighbour for ~96% of claims while dropping ~45% of the least
# comparable pairs (and the LLM calls they would have cost).
CONTRADICTION_MAX_DISTANCE = float(os.getenv("CONTRADICTION_MAX_DISTANCE", "0.35"))

# Bounded concurrency for check_pair (Step 2, Lever 3). Groq/Gemini standard
# endpoints take one prompt per call, so this is request coalescing, not
# batching: it cuts wall-clock, not tokens. 1 = sequential (today's behaviour).
CHECK_PAIR_CONCURRENCY = max(1, int(os.getenv("CHECK_PAIR_CONCURRENCY", "1")))

# Deprecated alias kept so older configs/tests keep importing successfully.
CONTRADICTION_THRESHOLD = CONTRADICTION_MAX_DISTANCE

# ─── Neo4j ───────────────────────────────────────────────────
# Keep these defaults in sync with docker-compose.yml (host port 7887,
# container name axion_neo4j) so a fresh `docker compose up` works.
NEO4J_URI = os.getenv("NEO4J_URI", "bolt://localhost:7887")
NEO4J_USER = os.getenv("NEO4J_USERNAME", os.getenv("NEO4J_USER", "neo4j"))
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD", "")
NEO4J_CONTAINER_NAME = os.getenv("NEO4J_CONTAINER_NAME", "axion_neo4j")
# Unset/empty keeps the driver default database, which is exactly what
# today's driver.session() call uses. Set it to pin a named database.
NEO4J_DATABASE = os.getenv("NEO4J_DATABASE") or None

# ─── API / CORS ──────────────────────────────────────────────
ALLOWED_ORIGINS = os.getenv("ALLOWED_ORIGINS", "http://localhost:3000,http://localhost:5173").split(",")

# ─── Scheduler ───────────────────────────────────────────────
# Set SCHEDULER_ENABLED=true to run the periodic ingestion scheduler inside
# the API process. Requires a SINGLE API worker (apscheduler is in-process),
# e.g. `uvicorn api.main:app --workers 1`.
SCHEDULER_ENABLED = os.getenv("SCHEDULER_ENABLED", "false").lower() == "true"
SCHEDULER_INTERVAL_HOURS = int(os.getenv("SCHEDULER_INTERVAL_HOURS", "6"))
SCHEDULER_PAPERS_PER_RUN = int(os.getenv("SCHEDULER_PAPERS_PER_RUN", "5"))
SCHEDULER_TOPICS = [
    "chain of thought prompting LLM",
    "in-context learning large language models",
    "LLM reasoning benchmark evaluation",
    "instruction tuning language models",
    "RLHF reinforcement learning human feedback"
]
# Narrow topics surface better papers. Add or change as the graph grows.

# ─── Q&A ─────────────────────────────────────────────────────
# Maximum retrieve→reflect iterations for one research question. Two keeps the
# planner/retriever/reflector fan-out bounded while still allowing one query
# refinement. Set higher only with a matching cost budget.
QA_MAX_ITERATIONS = int(os.getenv("QA_MAX_ITERATIONS", "2"))

# Cache the plan and final report in the content-cache store, keyed by question
# + corpus identity + graph revision. A skipped-only ingestion does not move the
# revision, so cached answers stay valid; any run that inserts claims does.
QA_CACHE_ENABLED = os.getenv("QA_CACHE_ENABLED", "true").lower() == "true"

# ─── Job queue ───────────────────────────────────────────────
# Explicit backend selector: "rq" or "inline". Empty means auto (today's
# behaviour): use RQ when Redis is reachable, otherwise in-process threads.
# With "rq", an unreachable Redis is a submit error, never a silent downgrade
# to inline execution. The resolved mode is logged at startup.
JOB_BACKEND = os.getenv("JOB_BACKEND", "").strip().lower()
if JOB_BACKEND not in ("", "rq", "inline"):
    raise ValueError(
        f"JOB_BACKEND must be \"rq\", \"inline\", or empty (got {JOB_BACKEND!r})"
    )

# Redis URL for the durable job queue (RQ) and cross-process job/progress
# state. When empty the API falls back to an in-process thread backend: the
# same job API, but jobs are lost on restart and state is per-process.
# docker-compose sets this to redis://redis:6379/0.
REDIS_URL = os.getenv("REDIS_URL", "")

# How long finished job records (and their results) are kept, in seconds.
JOB_TTL_SECONDS = int(os.getenv("JOB_TTL_SECONDS", "86400"))

# Maximum wall-clock time for a single queued job, in seconds. Multi-paper
# ingestion and multi-iteration research queries are both slow; 30 minutes is
# generous without letting a wedged job hold a worker forever.
JOB_TIMEOUT_SECONDS = int(os.getenv("JOB_TIMEOUT_SECONDS", "1800"))

# ─── Security ────────────────────────────────────────────────
# Shared secret required by write/compute endpoints: POST /api/query,
# POST /api/experiments/{id}/design, POST /api/confidence/recalculate and the
# ingestion triggers. The frontend sends it from its server-side proxy as the
# `X-API-Key` header, so it never reaches the browser bundle.
# Empty ⇒ those endpoints fail closed (503), never open to anonymous callers.
API_KEY = os.getenv("AXION_API_KEY", "")

# Legacy shared secret for the ingestion trigger endpoints. Still accepted
# (header `X-Trigger-Secret`) for backwards compatibility; prefer AXION_API_KEY.
TRIGGER_SECRET = os.getenv("TRIGGER_SECRET", "")