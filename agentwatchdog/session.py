"""Session lifecycle policy: decide when to keep, compact, or rotate an agent session.

A long-lived local AI agent session (a Claude Code / Codex / local-LLM harness) silently
degrades as its context grows and as it runs for days: answer quality drifts, cost creeps,
compactions pile up, and one crash throws away everything un-checkpointed. "It feels old"
is not a plan. This module turns that into a deterministic decision from measurable axes.

The policy is deliberately boring so it can be unit-tested and trusted:

    ROTATE  -- any HARD axis is at/over its limit (ctx, turns, age, compactions, mem, cost)
    COMPACT -- no hard limit hit, but context has crossed the soft warn ratio
    KEEP    -- room to spare
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import List

KEEP = "KEEP"
COMPACT = "COMPACT"
ROTATE = "ROTATE"


@dataclass
class Thresholds:
    """Per-session limits. Defaults are sane for an interactive coding agent."""

    max_ctx_tokens: int = 100_000
    max_turns: int = 200
    max_age_days: float = 7.0
    max_compactions_per_day: float = 2.0
    max_mem_mb: float = 200.0
    max_cost_per_day_usd: float = 6.0
    # Soft warn: recommend COMPACT once ctx crosses this fraction of max_ctx_tokens.
    compact_at_ratio: float = 0.8


@dataclass
class Metrics:
    """What you measure about the session right now. Missing axes default to 0 (ignored)."""

    ctx_tokens: int = 0
    turns: int = 0
    age_days: float = 0.0
    compactions_per_day: float = 0.0
    mem_mb: float = 0.0
    cost_per_day_usd: float = 0.0


@dataclass
class Decision:
    action: str
    reasons: List[str] = field(default_factory=list)

    def __str__(self) -> str:  # pragma: no cover - trivial
        if not self.reasons:
            return self.action
        return "%s (%s)" % (self.action, "; ".join(self.reasons))


def decide(metrics: Metrics, thresholds: Thresholds | None = None) -> Decision:
    """Return a :class:`Decision` for the given session metrics."""
    t = thresholds or Thresholds()

    hard: List[str] = []
    if t.max_ctx_tokens and metrics.ctx_tokens >= t.max_ctx_tokens:
        hard.append("ctx %d>=%d" % (metrics.ctx_tokens, t.max_ctx_tokens))
    if t.max_turns and metrics.turns >= t.max_turns:
        hard.append("turns %d>=%d" % (metrics.turns, t.max_turns))
    if t.max_age_days and metrics.age_days >= t.max_age_days:
        hard.append("age %.1fd>=%.1fd" % (metrics.age_days, t.max_age_days))
    if t.max_compactions_per_day and metrics.compactions_per_day >= t.max_compactions_per_day:
        hard.append("compactions %.1f/d>=%.1f/d" % (metrics.compactions_per_day, t.max_compactions_per_day))
    if t.max_mem_mb and metrics.mem_mb >= t.max_mem_mb:
        hard.append("mem %.0fMB>=%.0fMB" % (metrics.mem_mb, t.max_mem_mb))
    if t.max_cost_per_day_usd and metrics.cost_per_day_usd >= t.max_cost_per_day_usd:
        hard.append("cost $%.2f/d>=$%.2f/d" % (metrics.cost_per_day_usd, t.max_cost_per_day_usd))

    if hard:
        return Decision(ROTATE, hard)

    soft: List[str] = []
    if t.max_ctx_tokens and metrics.ctx_tokens >= t.compact_at_ratio * t.max_ctx_tokens:
        soft.append("ctx %d>=%.0f%% of %d" % (
            metrics.ctx_tokens, t.compact_at_ratio * 100, t.max_ctx_tokens))
    if soft:
        return Decision(COMPACT, soft)

    return Decision(KEEP, [])
