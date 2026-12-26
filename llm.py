# llm.py
"""
Resilient LLM call router for AXION.

Phase 3 upgrades:
  - Exponential backoff with jitter on rate limits (replaces fixed 60s/120s/180s sleep)
  - Provider fallback chain: if primary is exhausted, try next provider
  - Optional in-process cache (LLM_CACHE_ENABLED=true in .env)
  - Per-call timing via LLMCallTimer
  - Metrics integration (rate_limit_events, call latency)
  - Improved rate-limit detection covering all three provider error formats

Step 2, Lever 4:
  - Per-stage routing table (config.LLM_ROUTING): one primary lane, today's
    transport fallback lanes, and an optional escalation lane.
  - A stage may retry ONCE on its escalation lane when the primary response
    trips a deterministic output trigger (empty / unparseable / schema
    violation). The escalated row carries parent_call_id + escalation_reason.
"""

from __future__ import annotations

import inspect
import logging
import random
import threading
import time
from typing import Callable

import config
from config import (
    ANTHROPIC_API_KEY, CLAUDE_MODEL,
    GEMINI_API_KEY, GEMINI_MODEL, GEMINI_THINKING_BUDGET,
    GROQ_API_KEY, GROQ_MODEL,
    LLM_PROVIDER_CHAIN, LLM_CACHE_ENABLED, LLM_PROVIDER_COOLDOWN_SECONDS,
)

logger = logging.getLogger(__name__)

# Exponential back-off: attempt index → seconds to wait before retry.
# Jitter of ±3 seconds is added per attempt to avoid thundering-herd.
_RETRY_DELAYS = [5, 15, 45, 120, 300]

# Transient server errors clear quickly, so they get a shorter schedule.
_TRANSIENT_RETRY_DELAYS = [2, 5, 10]

# Providers that just failed hard (quota spent, decommissioned model, bad key)
# are skipped for a cooldown window.
#
# Why: exhausting the retry schedule above costs ~185s per call. A provider on a
# free-tier daily cap would therefore add ~3 minutes to *every* LLM call in the
# application, for the rest of the day, even though the fallback provider is
# healthy. Measured live on 2026-10-17: with Groq capped, a 286-pair eval run
# would have taken hours instead of minutes.
_cooldown_until: dict[str, float] = {}
_cooldown_lock = threading.Lock()


# ─── Cost ledger: usage capture ──────────────────────────────────────────────
# The provider SDKs return a usage object on every response, and the router used
# to throw it away, so production token counting was exactly zero. Each provider
# caller now parks the usage numbers in thread-local storage; call_llm() reads
# them back once and writes a single ledger row (see utils/cost_ledger.py).
# Return types are unchanged, so no caller sees a difference.

_usage_local = threading.local()

# Attempt accounting for the ledger cross-check against utils.metrics.
# metrics.llm_calls_total counts *billable attempts* (a retried attempt that
# later succeeds is counted once, at the success), and the ledger writes a row at
# exactly those points, so the two numbers are directly comparable.
_router_stats = {"invocations": 0, "attempts": 0, "retries": 0, "cache_hits": 0}


def _capture_usage(
    provider: str,
    model: str,
    prompt_tokens: int | None = None,
    completion_tokens: int | None = None,
    cached_tokens: int | None = None,
    finish_reason: str | None = None,
) -> None:
    """Record the usage numbers of the attempt that just completed."""
    _usage_local.value = {
        "provider": provider,
        "model": model,
        "prompt_tokens": prompt_tokens,
        "completion_tokens": completion_tokens,
        "cached_tokens": cached_tokens,
    }
    if finish_reason:
        _usage_local.value["finish_reason"] = finish_reason


# Model id per provider, used when a provider caller does not park its own
# usage (stubbed callers in tests, and any future caller that forgets).
_MODELS = {"groq": GROQ_MODEL, "gemini": GEMINI_MODEL, "claude": CLAUDE_MODEL}


def _take_usage() -> dict | None:
    """Read and clear the parked usage (never carries over between calls)."""
    usage = getattr(_usage_local, "value", None)
    _usage_local.value = None
    return usage


def _peek_usage() -> dict | None:
    """Read the parked usage without clearing it (cache store needs tokens)."""
    return getattr(_usage_local, "value", None)


# ─── Stage routing (Step 2, Lever 4) ─────────────────────────────────────────

def _lane_provider(lane: str) -> str:
    """Validate one "provider:model" routing lane and return its provider.

    The router binds model ids per provider (config.LLM_MODELS), so a lane may
    name a model but cannot override what the provider actually serves. A lane
    that disagrees with the provider's configured model is a config bug and
    fails before any provider call rather than silently using the wrong model.
    """
    provider, sep, model = str(lane).partition(":")
    provider, model = provider.strip(), model.strip()
    if not sep or not provider or not model:
        raise ValueError(f"routing lane {lane!r} must be 'provider:model'")
    configured = _MODELS.get(provider)
    if configured is None:
        raise ValueError(
            f"routing lane {lane!r} names unknown provider {provider!r}"
        )
    if model != configured:
        raise ValueError(
            f"routing lane {lane!r} names model {model!r}, but {provider} is "
            f"configured for {configured!r}; change that provider's model "
            f"constant or route to a provider that serves the model"
        )
    return provider


def _stage_policy(stage: str | None) -> dict | None:
    """The live routing policy for `stage`, or None for the shipped default.

    While config.LLM_ROUTING still equals the shipped table, the router keeps
    today's provider-chain code path. Only replacing the table (a run opting
    in) activates per-stage primary/fallback lanes and escalation.
    """
    table = getattr(config, "LLM_ROUTING", None)
    default = getattr(config, "DEFAULT_LLM_ROUTING", None)
    if not table or not default or table == default:
        return None
    return table.get(stage or "")


def _caller_module() -> str | None:
    """First module outside the router — identifies call sites without a tag."""
    frame = inspect.currentframe()
    try:
        frame = frame.f_back if frame else None
        while frame is not None:
            module = frame.f_globals.get("__name__", "")
            if module != __name__ and not module.startswith("utils.cost_ledger"):
                return module
            frame = frame.f_back
    finally:
        del frame
    return None


def _record_ledger(
    *,
    provider: str,
    model: str,
    context: str,
    latency_ms: float | None,
    ok: bool,
    error: str | None = None,
    parent_call_id: int | None = None,
    escalation_reason: str | None = None,
    cache_hit: bool = False,
) -> int | None:
    """The single ledger hook: one row per billable attempt.

    Returns the row id so a fallback attempt can record which call caused it.
    Swallows every error — accounting must never break an LLM call.
    """
    try:
        from utils import cost_ledger as ledger

        usage = _take_usage()
        # The model id that actually answered beats the configured default.
        actual_model = (usage or {}).get("model") or model

        return ledger.record_llm_call(
            provider=provider,
            model=actual_model,
            usage=usage,
            latency_ms=latency_ms,
            context=context,
            caller_module=_caller_module(),
            ok=ok,
            error=error,
            parent_call_id=parent_call_id,
            escalation_reason=escalation_reason,
            cache_hit=cache_hit,
        )
    except Exception as exc:  # noqa: BLE001
        logger.error(f"[llm] cost ledger hook failed ({exc})")
        return None


def _content_cache_lookup(
    stage: str,
    template_version: str,
    prompt: str,
    providers: list[str],
) -> tuple[str, str, dict] | None:
    """First stored response for (stage, model, version, prompt), or None."""
    try:
        from utils import llm_cache

        for provider in providers:
            model = _MODELS.get(provider, provider)
            entry = llm_cache.get_content_cached(
                stage, model, template_version, prompt
            )
            if entry is not None:
                return provider, model, entry
    except Exception as exc:  # noqa: BLE001 - cache must never break a call
        logger.warning(f"[llm] content cache lookup failed ({exc})")
    return None


def _content_cache_store(
    stage: str,
    template_version: str,
    prompt: str,
    provider: str,
    response: str,
    usage: dict | None,
) -> None:
    """Store a successful response so a repeat of this exact input is a hit."""
    try:
        from utils import llm_cache

        llm_cache.set_content_cached(
            stage=stage,
            model=_MODELS.get(provider, provider),
            template_version=template_version,
            prompt=prompt,
            response=response,
            prompt_tokens=int((usage or {}).get("prompt_tokens") or 0),
            completion_tokens=int((usage or {}).get("completion_tokens") or 0),
        )
    except Exception as exc:  # noqa: BLE001 - cache must never break a call
        logger.warning(f"[llm] content cache store failed ({exc})")


def router_stats() -> dict:
    """Process-local router counters (invocations / attempts / retries)."""
    return dict(_router_stats)


def _in_cooldown(provider: str) -> bool:
    with _cooldown_lock:
        until = _cooldown_until.get(provider, 0.0)
    return time.monotonic() < until


def _start_cooldown(provider: str, reason: str) -> None:
    """Skip `provider` for the cooldown window after a hard failure."""
    with _cooldown_lock:
        _cooldown_until[provider] = time.monotonic() + LLM_PROVIDER_COOLDOWN_SECONDS
    logger.warning(
        f"[llm] [{provider}] taken out of rotation for "
        f"{LLM_PROVIDER_COOLDOWN_SECONDS}s ({reason})."
    )


def reset_cooldowns() -> None:
    """Clear the cooldown state (tests, and after a config/key change)."""
    with _cooldown_lock:
        _cooldown_until.clear()


# ─── Rate-limit detection ─────────────────────────────────────────────────────

def _is_rate_limit(exc: Exception) -> bool:
    """Return True if exception looks like a provider rate-limit error."""
    msg = str(exc).lower()
    return any(
        kw in msg for kw in (
            "rate_limit", "rate limit", "ratelimit",
            "429", "too many requests",
            "quota", "resource_exhausted",
        )
    )


def _is_transient(exc: Exception) -> bool:
    """
    Return True for server-side hiccups that are worth retrying.

    Providers return these routinely under load (e.g. Gemini
    "503 UNAVAILABLE: this model is currently experiencing high demand").
    Treating them as permanent ended the whole fallback chain on a single
    unlucky response.
    """
    msg = str(exc).lower()
    return any(
        kw in msg for kw in (
            "503", "502", "504", "500",
            "unavailable", "overloaded", "internal error", "internal server",
            "timeout", "timed out", "connection reset", "connection aborted",
            "service unavailable", "try again later",
        )
    )


# ─── Per-provider call implementations ───────────────────────────────────────

def _call_groq(prompt: str, max_tokens: int) -> str:
    from groq import Groq
    client = Groq(api_key=GROQ_API_KEY)
    kwargs = {
        "model": GROQ_MODEL,
        "max_tokens": max_tokens,
        "messages": [{"role": "user", "content": prompt}],
    }
    # Reasoning models (openai/gpt-oss-*, qwen3-*) otherwise spend the whole
    # max_tokens budget on hidden reasoning and can return empty content.
    if "gpt-oss" in GROQ_MODEL or "qwen3" in GROQ_MODEL:
        kwargs["reasoning_effort"] = "low"
    response = client.chat.completions.create(**kwargs)
    usage = getattr(response, "usage", None)
    details = getattr(usage, "prompt_tokens_details", None) if usage else None
    _capture_usage(
        "groq",
        GROQ_MODEL,
        prompt_tokens=getattr(usage, "prompt_tokens", None),
        completion_tokens=getattr(usage, "completion_tokens", None),
        cached_tokens=getattr(details, "cached_tokens", None),
        finish_reason=getattr(response.choices[0], "finish_reason", None),
    )
    return (response.choices[0].message.content or "").strip()


def _call_gemini(prompt: str, max_tokens: int) -> str:
    from google import genai

    client = genai.Client(api_key=GEMINI_API_KEY)
    response = client.models.generate_content(
        model=GEMINI_MODEL,
        contents=prompt,
        config=_gemini_generation_config(max_tokens),
    )
    # Gemini bills thinking tokens as output, so they belong in the output
    # count even when they never appear in the text.
    meta = getattr(response, "usage_metadata", None)
    if meta is not None:
        candidates = getattr(meta, "candidates_token_count", None) or 0
        thoughts = getattr(meta, "thoughts_token_count", None) or 0
        _capture_usage(
            "gemini",
            GEMINI_MODEL,
            prompt_tokens=getattr(meta, "prompt_token_count", None),
            completion_tokens=candidates + thoughts,
            cached_tokens=getattr(meta, "cached_content_token_count", None),
        )
    if not response.text:
        # Blocked or thought-only completion. Raise instead of letting
        # `None.strip()` escape as an AttributeError so the fallback chain
        # treats this as a provider failure.
        reason = None
        if response.candidates:
            reason = getattr(response.candidates[0], "finish_reason", None)
        raise ValueError(f"[gemini] returned no text (finish_reason={reason})")
    return response.text.strip()


def _gemini_generation_config(max_tokens: int):
    """Build the Gemini generation config for a short-answer call."""
    from google.genai import types

    kwargs = {"max_output_tokens": max_tokens}
    if not GEMINI_MODEL.startswith(("gemini-2.0", "gemini-1.5")):
        # 2.5+/3.x models support thinking control; 2.0 and older reject it.
        kwargs["thinking_config"] = types.ThinkingConfig(
            thinking_budget=GEMINI_THINKING_BUDGET
        )
    return types.GenerateContentConfig(**kwargs)


def _call_claude(prompt: str, max_tokens: int) -> str:
    import anthropic
    client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
    response = client.messages.create(
        model=CLAUDE_MODEL,
        max_tokens=max_tokens,
        messages=[{"role": "user", "content": prompt}],
    )
    usage = getattr(response, "usage", None)
    _capture_usage(
        "claude",
        CLAUDE_MODEL,
        prompt_tokens=getattr(usage, "input_tokens", None),
        completion_tokens=getattr(usage, "output_tokens", None),
        cached_tokens=getattr(usage, "cache_read_input_tokens", None),
    )
    return response.content[0].text.strip()


_PROVIDERS = {
    "groq":   _call_groq,
    "gemini": _call_gemini,
    "claude": _call_claude,
}


# ─── Main entry point ─────────────────────────────────────────────────────────

def call_llm(
    prompt: str,
    max_tokens: int = 1500,
    retries: int = 5,
    context: str = "",
    stage: str | None = None,
    template_version: str = "v1",
    *,
    providers: list[str] | tuple[str, ...] | None = None,
    parent_call_id: int | None = None,
    escalation_reason: str | None = None,
    trigger_check: Callable[[str], str | None] | None = None,
) -> str:
    """
    Route a prompt through the configured LLM provider chain.

    Args:
        prompt:     The prompt string.
        max_tokens: Maximum tokens for the response.
        retries:    How many times to retry per provider before moving to the next.
        context:    Optional tag for log messages (e.g. "reader.extract_claims").
        stage:      Cache/ledger stage override; resolved from context/caller
                    when omitted (see utils.cost_ledger.resolve_stage_call_site).
        template_version: Bump when a prompt template changes, so the content
                    cache misses instead of serving a stale answer.
        providers:  Explicit `"provider:model"` lanes for this call. Used by the
                    one-shot escalation path; when omitted the stage's routing
                    policy (or today's chain) picks the lanes.
        parent_call_id: Ledger id of the attempt that caused this call. Set by
                    the escalation path; the row records it as its parent.
        escalation_reason: Machine-readable trigger code for a model escalation.
                    Also disables any further escalation for this call.
        trigger_check: Stage-supplied deterministic output classifier. It returns
                    a trigger code when the response is unusable; the router
                    then retries the call ONCE on the stage's escalation lane.

    Returns:
        The LLM response as a stripped string.

    Raises:
        Exception: When all providers in the chain are exhausted after retries.
    """
    # The in-process LRU does not write a ledger row, so it is only used when
    # the SQLite content cache (which does account each hit) is off.
    use_sqlite_cache = bool(config.LLM_CACHE_SQLITE_ENABLED)

    tag = f"[llm:{context}]" if context else "[llm]"
    try:
        from utils import cost_ledger as _ledger
        resolved_stage, resolved_call_site = _ledger.resolve_stage_call_site(
            context, _caller_module()
        )
    except Exception:  # noqa: BLE001 - accounting/caching must never break a call
        resolved_stage, resolved_call_site = (context or "unknown"), "unknown"
    if stage:
        resolved_stage = stage

    # ── Metrics import (lazy, won't fail if metrics module unavailable) ───────
    try:
        from utils.metrics import metrics as _metrics
    except Exception:
        _metrics = None

    # ── Provider chain: explicit lanes, stage policy, else today's chain ──────
    policy = _stage_policy(resolved_stage)
    if providers is not None:
        chain = [_lane_provider(lane) for lane in providers]
    elif policy is not None:
        chain = [_lane_provider(policy["primary"])]
        chain.extend(_lane_provider(lane) for lane in (policy.get("fallback") or ()))
        # Validate the escalation lane up front: a config typo must fail this
        # call before any provider is billed, not surface later as a transport
        # failure attributed to the primary attempt.
        if policy.get("escalation"):
            _lane_provider(policy["escalation"])
    else:
        # Today's exact path: primary first, then the rest of the chain.
        primary = config.LLM_PROVIDER
        chain = list(LLM_PROVIDER_CHAIN) if LLM_PROVIDER_CHAIN else [primary]
        if primary not in chain:
            chain.insert(0, primary)

    # ── Optional in-process cache lookup (keyed on the first lane) ────────────
    if LLM_CACHE_ENABLED and not use_sqlite_cache:
        from utils.llm_cache import get_cached, set_cached
        cached = get_cached(_MODELS.get(chain[0], chain[0]), prompt)
        if cached is not None:
            return cached

    last_error: Exception | None = None

    # Ledger bookkeeping for this invocation: the row id of the previous failed
    # attempt (so a fallback can record what caused it) and the model actually
    # used, which is per provider rather than per chain.
    _router_stats["invocations"] += 1
    # An escalated call starts its parent chain at the primary attempt's row.
    parent_row_id: int | None = parent_call_id

    # Skip providers that are in a post-failure cooldown — unless that would
    # leave nothing to try, in which case run the chain as-is (better a slow
    # attempt than a guaranteed failure).
    active_chain = [p for p in chain if not _in_cooldown(p)]
    if not active_chain:
        active_chain = chain
    elif len(active_chain) < len(chain):
        skipped = [p for p in chain if p not in active_chain]
        logger.info(f"{tag} Skipping {skipped} (in cooldown after a recent failure).")

    # ── Content-addressed cache lookup ────────────────────────────────────────
    # A hit is not a provider call: it returns the stored response and writes
    # one audit row with cache_hit=1, cost 0, and the would-have-been tokens
    # recorded as saved rather than spent.
    if use_sqlite_cache:
        hit = _content_cache_lookup(resolved_stage, template_version, prompt, active_chain)
        if hit is not None:
            hit_provider, hit_model, entry = hit
            _router_stats["cache_hits"] += 1
            logger.info(
                f"{tag} Cache hit for stage={resolved_stage!r} "
                f"model={hit_model!r} — provider call skipped."
            )
            _capture_usage(
                provider=hit_provider,
                model=hit_model,
                prompt_tokens=entry.get("prompt_tokens") or 0,
                completion_tokens=entry.get("completion_tokens") or 0,
            )
            _record_ledger(
                provider=hit_provider,
                model=hit_model,
                context=context,
                latency_ms=0.0,
                ok=True,
                cache_hit=True,
                parent_call_id=parent_call_id,
                escalation_reason=escalation_reason,
            )
            return entry["response"]

    # ── Provider fallback loop ────────────────────────────────────────────────
    for provider in active_chain:
        caller = _PROVIDERS.get(provider)
        if caller is None:
            logger.warning(f"{tag} Unknown provider '{provider}', skipping.")
            continue

        for attempt in range(retries):
            t0 = time.perf_counter()
            _router_stats["attempts"] += 1
            _take_usage()  # clear anything a previous attempt left behind
            try:
                result = caller(prompt, max_tokens)
                if not result or not result.strip():
                    # An empty completion is a provider failure, not a valid
                    # answer — surface it so the fallback chain can proceed.
                    raise ValueError(f"[{provider}] returned an empty response")
                usage_snapshot = _peek_usage()
                partial = (resolved_stage == "extraction" and
                           (usage_snapshot or {}).get("finish_reason") == "length")
                if partial:
                    from utils.llm_parser import complete_claims_prefix
                    logger.warning(f"{tag} Extraction truncated, retaining complete entries only")
                    result = complete_claims_prefix(result)
                elapsed_ms = (time.perf_counter() - t0) * 1000

                logger.debug(
                    f"{tag} [{provider}] call completed in {elapsed_ms:.0f}ms"
                )

                if _metrics:
                    _metrics.record_llm_call(
                        provider=provider,
                        duration_ms=elapsed_ms,
                        success=True,
                    )

                # Evaluate the stage's deterministic output trigger before the
                # response is cached: a response that trips the trigger must not
                # be served as a clean cache hit on the next identical prompt.
                # An escalated call passes trigger_check=None, so a second
                # trigger failure is returned as-is and fails like today.
                trigger = None
                escalation_lane = None
                if trigger_check is not None and escalation_reason is None:
                    trigger = trigger_check(result)
                    configured_lane = (policy or {}).get("escalation")
                    if (trigger and configured_lane
                            and trigger in ((policy or {}).get("triggers") or ())):
                        escalation_lane = configured_lane

                row_id = _record_ledger(
                    provider=provider,
                    model=_MODELS.get(provider, provider),
                    context=context,
                    latency_ms=elapsed_ms,
                    ok=True,
                    parent_call_id=parent_row_id,
                    escalation_reason=escalation_reason,
                )

                # ── Cache store (only answers that passed the trigger) ───────
                if escalation_lane is None and not partial:
                    if LLM_CACHE_ENABLED and not use_sqlite_cache:
                        set_cached(provider, prompt, result)
                    elif use_sqlite_cache:
                        _content_cache_store(
                            resolved_stage, template_version, prompt, provider, result,
                            usage_snapshot,
                        )

                # ── One-shot model escalation ────────────────────────────────
                if escalation_lane is not None and row_id is not None:
                    logger.warning(
                        f"{tag} [{provider}] output tripped {trigger}; "
                        f"escalating once to {escalation_lane}."
                    )
                    return call_llm(
                        prompt,
                        max_tokens=max_tokens,
                        retries=1,
                        context=context,
                        stage=resolved_stage,
                        template_version=template_version,
                        providers=(escalation_lane,),
                        parent_call_id=row_id,
                        escalation_reason=trigger,
                        trigger_check=None,
                    )

                return result

            except Exception as exc:
                elapsed_ms = (time.perf_counter() - t0) * 1000

                rate_limited = _is_rate_limit(exc)
                # Server-side hiccups (503/502/504, timeouts, dropped
                # connections) are retried on a short back-off: they usually
                # clear in seconds, and treating them as permanent used to fail
                # the whole chain on a single "model is experiencing high
                # demand" response.
                transient = (not rate_limited) and _is_transient(exc)

                if rate_limited or transient:
                    if rate_limited and _metrics:
                        _metrics.record_rate_limit(provider)

                    if attempt < retries - 1:
                        schedule = _RETRY_DELAYS if rate_limited else _TRANSIENT_RETRY_DELAYS
                        base_delay = schedule[min(attempt, len(schedule) - 1)]
                        jitter = random.uniform(-3.0, 3.0)
                        delay = max(1.0, base_delay + jitter)
                        _router_stats["retries"] += 1
                        logger.warning(
                            f"{tag} [{provider}] "
                            f"{'Rate-limited' if rate_limited else 'Temporarily unavailable'}"
                            f" ({exc}). Retry {attempt + 1}/{retries} in {delay:.0f}s…"
                        )
                        time.sleep(delay)
                        continue

                    reason = "rate limit" if rate_limited else "provider unavailable"
                    logger.warning(
                        f"{tag} [{provider}] retries exhausted after {retries} attempts "
                        f"({reason}). Trying next provider."
                    )
                    if _metrics:
                        _metrics.record_llm_call(
                            provider=provider,
                            duration_ms=elapsed_ms,
                            success=False,
                            rate_limited=rate_limited,
                        )
                    parent_row_id = _record_ledger(
                        provider=provider,
                        model=_MODELS.get(provider, provider),
                        context=context,
                        latency_ms=elapsed_ms,
                        ok=False,
                        error=f"{reason} after {retries} attempts: {exc}",
                        parent_call_id=parent_row_id,
                        escalation_reason=escalation_reason,
                    )
                    last_error = exc
                    _start_cooldown(provider, reason)
                    break   # move to next provider

                else:
                    # Permanent error (dead model name, bad key, malformed
                    # request…): this provider is unusable right now, so fall
                    # through to the next provider instead of failing the whole
                    # chain — one stale model name must not take down every
                    # LLM call in the application.
                    logger.error(
                        f"{tag} [{provider}] Non-retriable error: {exc}"
                    )
                    if _metrics:
                        _metrics.record_llm_call(
                            provider=provider,
                            duration_ms=elapsed_ms,
                            success=False,
                        )
                    parent_row_id = _record_ledger(
                        provider=provider,
                        model=_MODELS.get(provider, provider),
                        context=context,
                        latency_ms=elapsed_ms,
                        ok=False,
                        error=f"non-retriable error: {exc}",
                        parent_call_id=parent_row_id,
                        escalation_reason=escalation_reason,
                    )
                    last_error = exc
                    _start_cooldown(provider, "non-retriable error")
                    break   # move to next provider

    raise Exception(
        f"All LLM providers exhausted after retries. "
        f"Chain tried: {active_chain}. "
        f"Consider checking API keys or rate limit quotas."
    ) from last_error
