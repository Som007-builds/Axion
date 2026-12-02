# utils/price_table_seed.py
"""
Verified list prices for the AXION cost ledger.

Every row here was read off the vendor's own pricing page on ``CHECKED_DATE``.
Nothing in this file is estimated, extrapolated, or copied from memory: a model
without a verified public price does not get a row, because a guessed price is
worse than a visibly missing one.

Price basis
-----------
``input_usd_per_mtok`` / ``output_usd_per_mtok`` / ``cached_input_usd_per_mtok``
are **list prices** per million tokens, in USD. Free-tier spend (Groq, Gemini)
is frequently $0.00, but the ledger prices every call at list price anyway —
otherwise the "cost fell by N%" claim would be an artifact of a free quota it
could not reproduce.

Tiers
-----
``max_prompt_tokens`` is the inclusive upper bound of the tier: a call whose
prompt is at or below that many tokens is priced at this row. ``NULL`` means the
tier is unbounded, so a model whose price does not depend on prompt length is a
single unbounded row. Claude Haiku 5.5 is the only length-priced model here: it
has a bounded tier 1 (≤ 100,000 tokens) and an unbounded tier 2, and the router
must never assume tier 1.

Adding a row
------------
Read the price off the vendor page, add the row with the page URL and the date
you checked it, and bump ``SEED_VERSION`` so existing ledgers re-seed.
"""

from __future__ import annotations

# Date (ISO-8601) on which every row below was read from its source URL.
CHECKED_DATE = "2026-11-22"

# Bump when any row below changes so an existing ledger picks the change up.
SEED_VERSION = "2026-11-22.1"

GROQ_GPT_OSS_20B_SOURCE = (
    "https://console.groq.com/docs/model/openai/gpt-oss-20b"
    " (PRICING block: Input $0.075, Cached Input $0.037, Output $0.30 per 1M tokens)"
)
ANTHROPIC_HAIKU_5_5_SOURCE = (
    "https://platform.claude.com/docs/en/about-claude/pricing"
    " (Claude Haiku 5.5 row: tier split at 100,000 prompt tokens)"
)
GOOGLE_GEMINI_3_8_FLASH_SOURCE = (
    "https://ai.google.dev/gemini-api/docs/pricing"
    " (Gemini 3.8 Flash, Standard paid tier, per 1M tokens)"
)


# ── Verified rows ────────────────────────────────────────────────────────────
# provider, model, tier, max_prompt_tokens, input, output, cached_input,
# source, note
PRICE_ROWS: list[dict] = [
    {
        "provider": "groq",
        "model": "openai/gpt-oss-20b",
        "tier": 1,
        "max_prompt_tokens": None,
        "input_usd_per_mtok": 0.075,
        "output_usd_per_mtok": 0.30,
        "cached_input_usd_per_mtok": 0.037,
        "source": GROQ_GPT_OSS_20B_SOURCE,
        "checked_date": CHECKED_DATE,
        "note": (
            "Flat rate, no prompt-length tiering. Free tier bills $0.00; "
            "the ledger still records the list price."
        ),
    },
    {
        "provider": "claude",
        "model": "claude-haiku-5-5",
        "tier": 1,
        "max_prompt_tokens": 100_000,
        "input_usd_per_mtok": 0.10,
        "output_usd_per_mtok": 0.50,
        "cached_input_usd_per_mtok": 0.01,
        "source": ANTHROPIC_HAIKU_5_5_SOURCE,
        "checked_date": CHECKED_DATE,
        "note": (
            "Prompts up to and including 100,000 tokens. 'Cached input' is the "
            "Hits and refreshes rate. Tier 2 applies above the threshold."
        ),
    },
    {
        "provider": "claude",
        "model": "claude-haiku-5-5",
        "tier": 2,
        "max_prompt_tokens": None,
        "input_usd_per_mtok": 0.50,
        "output_usd_per_mtok": 2.50,
        "cached_input_usd_per_mtok": 0.05,
        "source": ANTHROPIC_HAIKU_5_5_SOURCE,
        "checked_date": CHECKED_DATE,
        "note": (
            "Prompts over 100,000 tokens. Prompt length counts all input "
            "tokens, cache reads included, so tier is decided per request."
        ),
    },
    {
        "provider": "gemini",
        "model": "gemini-3.8-flash",
        "tier": 1,
        "max_prompt_tokens": None,
        "input_usd_per_mtok": 0.75,
        "output_usd_per_mtok": 3.75,
        "cached_input_usd_per_mtok": 0.075,
        "source": GOOGLE_GEMINI_3_8_FLASH_SOURCE,
        "checked_date": CHECKED_DATE,
        "note": (
            "V1 provider chain fallback (config.GEMINI_MODEL default). Standard "
            "paid tier; output price includes thinking tokens; context caching "
            "$0.075 per 1M tokens plus storage. Introductory pricing "
            "$0.75/$3.75/$0.075 is valid through 2026-12-31 and rises to "
            "$1.50/$7.50/$0.15 on 2027-01-01 — re-verify and re-seed before "
            "then. Free tier bills $0.00; the ledger still records list price."
        ),
    },
]


def rows_for(provider: str, model: str) -> list[dict]:
    """Return the price rows for one provider/model, ordered by tier."""
    return sorted(
        (r for r in PRICE_ROWS if r["provider"] == provider and r["model"] == model),
        key=lambda r: r["tier"],
    )
