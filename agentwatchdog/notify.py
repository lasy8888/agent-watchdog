"""Alert noise control: cooldown, escalation, and recovery for automated alerts.

Naive automation forwards every anomaly it detects, and the operator drowns; within a day
they mute the channel, and the one alert that actually mattered goes unread. Good alerting
is not "send on every detection" — it is a small state machine:

  * **cooldown**  — don't repeat the same firing alert more than once per N minutes
  * **escalation** — an alert that stays unresolved re-fires (louder) every H hours
  * **recovery**  — emit exactly one "ok" notice the moment a firing alert clears

This module is channel-agnostic: :func:`decide` returns an *action* and you route it
wherever you like (IM, email, on-call). State lives in a small JSON file so it survives
process restarts.
"""
from __future__ import annotations

import json
import os
import time
from typing import Optional

__all__ = ["decide", "load_state", "save_state"]

# Levels that count as "firing" (an active problem). Anything else is treated as "resolved".
FIRING_LEVELS = {"alert", "warning", "critical", "fire"}

SEND = "send"
SUPPRESS = "suppress"
ESCALATE = "escalate"
RECOVERY = "recovery"


def load_state(path: str) -> dict:
    if not os.path.exists(path):
        return {}
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def save_state(path: str, state: dict) -> None:
    d = os.path.dirname(os.path.abspath(path))
    os.makedirs(d, exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=1, sort_keys=True)
    os.replace(tmp, path)


def decide(
    state_path: str,
    key: str,
    level: str,
    now: Optional[float] = None,
    cooldown_min: float = 30.0,
    escalate_h: float = 4.0,
) -> dict:
    """Return ``{"action": ..., "reason": ...}`` for an alert ``key`` at ``level``.

    ``level`` in :data:`FIRING_LEVELS` means a problem is active; anything else means it
    has cleared (recovery). ``now`` is injectable for testing.
    """
    now = time.time() if now is None else now
    state = load_state(state_path)
    e = state.get(key)
    firing = str(level).lower() in FIRING_LEVELS

    if not firing:
        if e and e.get("firing"):
            e["firing"] = False
            e["first_ts"] = None
            e["escalated_ts"] = None
            save_state(state_path, state)
            return {"action": RECOVERY, "reason": "cleared"}
        return {"action": SUPPRESS, "reason": "no active alert"}

    # New firing alert?
    if not e or not e.get("firing"):
        state[key] = {
            "firing": True,
            "first_ts": now,
            "sent_ts": now,
            "escalated_ts": None,
        }
        save_state(state_path, state)
        return {"action": SEND, "reason": "new"}

    # Ongoing alert: escalate loudest first, then respect cooldown for plain repeats.
    if now - e["first_ts"] >= escalate_h * 3600.0:
        last_esc = e.get("escalated_ts")
        if last_esc is None or now - last_esc >= escalate_h * 3600.0:
            e["escalated_ts"] = now
            e["sent_ts"] = now
            save_state(state_path, state)
            return {"action": ESCALATE, "reason": "unresolved ≥%.0fh" % escalate_h}

    if now - (e.get("sent_ts") or 0) < cooldown_min * 60.0:
        save_state(state_path, state)
        return {"action": SUPPRESS, "reason": "cooldown"}

    e["sent_ts"] = now
    save_state(state_path, state)
    return {"action": SEND, "reason": "repeat after cooldown"}
