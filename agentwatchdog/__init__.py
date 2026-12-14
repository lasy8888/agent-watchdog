"""agent-watchdog — the reliability layer for local AI agents.

Three small, dependency-free building blocks that keep a fleet of long-running local
agents alive and trustworthy:

* :mod:`agentwatchdog.session` — decide KEEP / COMPACT / ROTATE from measurable axes
* :mod:`agentwatchdog.guard`   — single-instance lock so scheduled daemons can't pile up
* :mod:`agentwatchdog.notify`  — cooldown / escalation / recovery alert gate
"""
from .session import COMPACT, KEEP, ROTATE, Decision, Metrics, Thresholds, decide
from .guard import AlreadyRunning, run as guarded_run, single_instance
from .notify import decide as notify_decide

__version__ = "0.1.0"

__all__ = [
    "KEEP",
    "COMPACT",
    "ROTATE",
    "Decision",
    "Metrics",
    "Thresholds",
    "decide",
    "AlreadyRunning",
    "guarded_run",
    "single_instance",
    "notify_decide",
    "__version__",
]
