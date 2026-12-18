# agent-watchdog

[![CI](https://github.com/lasy8888/agent-watchdog/actions/workflows/ci.yml/badge.svg)](https://github.com/lasy8888/agent-watchdog/actions/workflows/ci.yml)

**The reliability layer for local AI agents.**

You can build an agent that works for an hour. Keeping a *fleet* of them alive and
trustworthy for a week is a different discipline — it's operations, not prompting, and
almost nobody writes it down. `agent-watchdog` is a small, dependency-free toolkit for the
part everyone hits and nobody prepared for: **what happens on day three, when a session
has grown old, a daemon has quietly cloned itself, and the alerts have become noise.**

> Not another agent framework. No orchestrator, no graph, no prompt library. Just the
> three boring guarantees that decide whether your local AI still works next Monday.

---

## The three failure modes this fixes

| Symptom you'll recognize | Root cause | The fix |
|---|---|---|
| "It used to be sharp; now its answers drift and it costs a fortune." | A long-lived session's context keeps growing until quality degrades and every turn is expensive. | **Session lifecycle** → decide `KEEP` / `COMPACT` / `ROTATE` from measurable axes. |
| "The machine gets slower every day and I can't find why." | A scheduled watcher overlapped itself; now dozens of copies are running, each touching the GPU. | **Single-instance guard** → an OS lock so a daemon can never clone itself. |
| "I muted the alerts because there were too many — then missed the real one." | Naive automation forwards every anomaly; humans tune out and real incidents get lost. | **Alert gate** → cooldown + escalation + recovery, so a channel stays trustworthy. |

## What's inside

```python
from agentwatchdog.session import decide, Metrics          # KEEP / COMPACT / ROTATE
from agentwatchdog.guard import single_instance            # singleton daemon lock
from agentwatchdog.notify import decide as notify_decide   # cooldown/escalation/recovery
```

Three tiny modules, no third-party dependencies, pure standard library, works on Windows,
macOS and Linux.

### 1. Session lifecycle

A deterministic policy instead of a vibe. Thresholds are configurable; defaults are sane
for an interactive coding agent.

```bash
$ agent-watchdog session --ctx 85000
COMPACT (ctx 85000≥80% of 100000)

$ agent-watchdog session --ctx 120000 --cost 7
ROTATE (ctx 120000≥100000; cost $7.00/d≥$6.00/d)
```

`ROTATE` = any hard axis breached (ctx, turns, age, compactions/day, memory, cost/day).
`COMPACT` = context crossed the soft warn ratio. Exit codes (`0`/`10`/`20`) make it easy to
drive from a cron job or a shell prompt.

### 2. Single-instance guard

Wrap any scheduled command so a slow tick can't stack on the next one:

```bash
$ agent-watchdog guard --name my-watcher -- python my_watcher.py
[guard] 'my-watcher' already running; skipping this tick
```

The lock is held by the OS for the process's lifetime, so even an uncaught crash releases
it instantly — no stale-PID detection needed.

### 3. Alert gate

Channel-agnostic state machine. It returns an **action** (`send` / `suppress` / `escalate`
/ `recovery`); you route it to IM, email, or on-call however you like.

```bash
$ agent-watchdog notify --state alerts.json --key db-latency --level critical
send (new)          # ... 5 min later, same problem ...
$ agent-watchdog notify --state alerts.json --key db-latency --level critical
suppress (cooldown)
```

## Quickstart

```bash
pip install agentwatchdog        # PyPI distribution name; the command is still `agent-watchdog`
agent-watchdog session --ctx 95000
```

Or from source:

```bash
git clone https://github.com/lasy8888/agent-watchdog
cd agent-watchdog
python -m pip install -e .
python -m unittest discover -s tests -v
agent-watchdog session --ctx 95000
```

Python 3.8+. No dependencies.

## Who this is for

- People running **Claude Code / Codex / Cursor agents / local LLM harnesses** as always-on
  workers, not one-off chat.
- Anyone whose "it works on my machine" setup has to survive **Tuesday, unattended**.
- Homelab and self-hosted-AI folks who want **ops discipline** without a monitoring stack.

## Architecture & the wider pattern

The toolkit is the *portable* core. The full operating model — a squad of role-based agent
sessions coordinated over a message bus, kept alive by an OS-level watchdog, gated by
evidence — is written up in [`docs/PATTERNS.md`](docs/PATTERNS.md):

![architecture](docs/assets/architecture.png)

## Design principles

- **Deterministic over clever.** Every decision is a pure function you can unit-test.
- **Standard library only.** Reliability tooling should not be the thing that breaks.
- **Fail loud, recover quietly.** Surface the real alert once; send one "ok" when it clears.
- **Surgical.** Small modules you can vendor, read in one sitting, and trust.

## Status

`v0.1.0` — the three core building blocks, tested, MIT-licensed. Roadmap in
[`docs/PATTERNS.md`](docs/PATTERNS.md#roadmap): a `watchdog run` supervisor that ties the
three together, and adapters for common agent harnesses.

## Contributing

Issues and PRs welcome — see [`CONTRIBUTING.md`](CONTRIBUTING.md) for how to run the tests
and what makes a good change. If you've been burned by a specific "local AI died on day
three" failure, open an issue describing the *symptom* — that's the most useful input for
what to build next.

Background: [*Why your local AI agent dies on day three*](docs/blog/2026-12-14-why-local-ai-agents-die.md).

## License

MIT. See [LICENSE](LICENSE).
