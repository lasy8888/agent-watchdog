"""Command-line entry point: ``agent-watchdog <session|guard|notify> ...``."""
from __future__ import annotations

import argparse
import json
import sys

from . import __version__
from .guard import run as guarded_run
from .notify import decide as notify_decide
from .session import Metrics, Thresholds, decide


def _cmd_session(a: argparse.Namespace) -> int:
    thresholds = Thresholds(
        max_ctx_tokens=a.max_ctx,
        max_turns=a.max_turns,
        max_age_days=a.max_age,
        max_compactions_per_day=a.max_compactions,
        max_mem_mb=a.max_mem,
        max_cost_per_day_usd=a.max_cost,
    )
    metrics = Metrics(
        ctx_tokens=a.ctx,
        turns=a.turns,
        age_days=a.age,
        compactions_per_day=a.compactions,
        mem_mb=a.mem,
        cost_per_day_usd=a.cost,
    )
    d = decide(metrics, thresholds)
    if a.json:
        print(json.dumps({"action": d.action, "reasons": d.reasons}))
    else:
        print(d)
    # exit code: 0 KEEP, 10 COMPACT, 20 ROTATE  (handy for scripting)
    return {"KEEP": 0, "COMPACT": 10, "ROTATE": 20}[d.action]


def _cmd_guard(a: argparse.Namespace) -> int:
    if not a.cmd:
        print("guard: no command given after --", file=sys.stderr)
        return 2
    return guarded_run(a.name, a.cmd)


def _cmd_notify(a: argparse.Namespace) -> int:
    res = notify_decide(
        a.state, a.key, a.level,
        cooldown_min=a.cooldown,
        escalate_h=a.escalate,
    )
    if a.json:
        print(json.dumps(res))
    else:
        print(res["action"] + ("" if not res.get("reason") else " (" + res["reason"] + ")"))
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="agent-watchdog",
        description="The reliability layer for local AI agents.",
    )
    p.add_argument("--version", action="version", version="agent-watchdog " + __version__)
    sub = p.add_subparsers(dest="command", required=True)

    s = sub.add_parser("session", help="recommend KEEP / COMPACT / ROTATE for a session")
    s.add_argument("--ctx", type=int, default=0, help="current context tokens")
    s.add_argument("--turns", type=int, default=0)
    s.add_argument("--age", type=float, default=0.0, help="session age in days")
    s.add_argument("--compactions", type=float, default=0.0, help="compactions per day")
    s.add_argument("--mem", type=float, default=0.0, help="resident memory in MB")
    s.add_argument("--cost", type=float, default=0.0, help="cost per day in USD")
    s.add_argument("--max-ctx", type=int, default=100_000)
    s.add_argument("--max-turns", type=int, default=200)
    s.add_argument("--max-age", type=float, default=7.0)
    s.add_argument("--max-compactions", type=float, default=2.0)
    s.add_argument("--max-mem", type=float, default=200.0)
    s.add_argument("--max-cost", type=float, default=6.0)
    s.add_argument("--json", action="store_true")
    s.set_defaults(func=_cmd_session)

    g = sub.add_parser("guard", help="run a command under a single-instance lock")
    g.add_argument("--name", required=True, help="unique name for this daemon")
    g.add_argument("cmd", nargs=argparse.REMAINDER, help="-- <command> [args...]")
    g.set_defaults(func=_cmd_guard)

    n = sub.add_parser("notify", help="cooldown / escalation / recovery gate for alerts")
    n.add_argument("--state", required=True, help="path to the JSON state file")
    n.add_argument("--key", required=True, help="alert key (e.g. service name)")
    n.add_argument("--level", required=True, help="alert|warning|critical (firing) or ok (resolved)")
    n.add_argument("--cooldown", type=float, default=30.0, help="cooldown minutes")
    n.add_argument("--escalate", type=float, default=4.0, help="escalation hours")
    n.add_argument("--json", action="store_true")
    n.set_defaults(func=_cmd_notify)

    return p


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    # allow `guard --name x -- cmd ...`: strip a leading "--" in the remainder
    if "--" in argv:
        i = argv.index("--")
        argv = argv[:i] + argv[i + 1:]
    a = build_parser().parse_args(argv)
    return a.func(a)


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
