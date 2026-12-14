# Patterns for running a local AI agent fleet

Most writing about AI agents is about *capability*: better prompts, better tools, better
models. This is the other half — the **operating discipline** that decides whether a setup
that demos beautifully on Friday still works, unattended, the following Tuesday.

These are the patterns `agent-watchdog` is extracted from. They are deliberately
tool-agnostic: you can apply them whether you run one agent or a squad, on a laptop or a
homelab box. The three that are small enough to ship as code live in the toolkit; the rest
are practices.

---

## 1. Treat a session as a perishable resource

An interactive agent session is not free context that keeps getting better. As it grows it
gets **slower, costlier, and measurably dumber** — attention dilutes, earlier instructions
drift, and every turn re-pays for the whole history.

**Rule:** define hard axes and rotate before you feel the pain.

- context tokens, turn count, wall-clock age, compactions per day, memory, cost per day
- **hard limit on any axis → rotate** (start a fresh session, carry over a short handoff)
- **soft warn on context → compact** (summarize, keep going)
- rotate on a *schedule* (e.g. a quiet daily window), not only when it's already degraded

This is `agentwatchdog.session`. The important part is that the decision is a **pure
function of numbers**, so it can be tested and cannot drift.

> A session you can't describe the state of is a session you've already lost. Checkpoint
> after every significant step; a handoff note (in-progress / open / evidence / next) is
> what makes rotation cheap instead of catastrophic.

## 2. A daemon must be structurally incapable of cloning itself

The single most common way a local AI box degrades over a week is silent process
duplication: a scheduled watcher fires on an interval, one tick runs long, the next
overlaps it, and copies multiply. Each one re-reads state, re-touches the GPU, re-spawns
helpers. Nothing crashes — it just slowly chokes, and the symptom ("everything is slow")
points nowhere near the cause.

**Rule:** every scheduled worker runs under a single-instance guard.

- hold an **OS-level exclusive lock** for the process lifetime (released even on crash)
- a second instance exits `0` with "already running" — a no-op, not an error
- this is one file, no daemon, no supervisor

This is `agentwatchdog.guard`.

## 3. Alerts must earn attention

If automation forwards every anomaly it detects, the operator mutes the channel within a
day and the one alert that mattered gets lost. Alerting is a **state machine**, not a
`print`.

**Rule:** route every alert through cooldown + escalation + recovery.

- **cooldown** — same firing alert at most once per N minutes
- **escalation** — an alert still unresolved after H hours re-fires, louder
- **recovery** — exactly one "ok" the moment a firing alert clears (and silence otherwise)
- **dedupe key** — one key per *problem*, not per *detection*

This is `agentwatchdog.notify`. It is channel-agnostic: it decides, you deliver.

## 4. Verify with evidence, not with prose ("the three gates")

Automation that decides "pass / fail" or sends messages on your behalf is dangerous the
moment it's wrong. Make it prove itself:

1. **Criterion self-test** — every check carries a trivially-true control (a parser sanity
   assertion). If the control fails, or the reading contains `异常|None|查询失败`, the only
   allowed verdict is *"verifier failed, reading untrustworthy"* — never a business verdict.
2. **Provenance** — the list of things being checked is generated **from the execution
   record** (e.g. rows with status `EXECUTED`), never statically inferred from a config
   file or an image's contents.
3. **Egress gate** — messages go to the owner by default; anything outward needs an
   explicit `allow_external` and a passing gate. **Corrections are never auto-sent** — they
   go to a human first.

The deeper rule behind all three: **a conclusion must point to objective readings —
code path, business step, real data, live traffic. If you don't have the number, say "not
measured", don't fill the gap with a plausible-sounding sentence.**

## 5. Diagnose outages in layers, and distrust the green checkmark

"Network is down" is almost always "one of four independent things is down." Test them
separately, because they fail independently and one layer being up says nothing about the
others:

- **public internet** vs **private network / VPN** vs **the data segment behind it**
- a health probe that returns "ok" may only prove a *gateway* is reachable; the real query
  can still hang. **Always verify with a real payload, not a `SELECT 1`-style liveness ping.**
- when a check that shares a dependency (e.g. a bastion session) goes down, every consumer
  of it goes down together — fix the dependency, not each consumer.

Corollary for host-level stalls: before blaming the application, **measure the host** —
available memory, page-in rate, and *how many copies of each daemon are running* — then
look at the app.

## 6. Own the infrastructure; automate the repair

A "local AI" that only works when a human babysits it is a hobby. If a base tool (a DB
gateway, an auth window, a query proxy) can break, then:

- the repair is the AI's job, not a human's ticket
- every repair path is **detect → auto-fix → re-verify → only escalate if it still fails**
- repairs are logged to a ledger so the same fix isn't re-derived next time
- a repair that needs a human (a login/MFA) posts **one** actionable message, then waits —
  it does not spam

## 7. Coordinate through one bus, not ad-hoc nags

When more than one agent works in parallel, side channels rot fast. Put all
cross-session traffic on **one message bus** with: queue delivery at the recipient's turn
boundary, dedupe (same sender+target+body within a window), an ID chain for
request→reply→close, and **send ≠ delivered** (a queued message on an offline pane is not a
conversation). Keep one thread per topic; don't re-send the same line.

## 8. Roles beat a monolith — but only where there's real parallelism

A small set of **role sessions** (a dispatcher that only routes, an analyst, an executor,
a watchdog that only heals and rotates) each with a narrow mandate, coordinated over the
bus, scales better than one giant context doing everything. The *watchdog* role is
deliberately limited: it heals infrastructure and rotates sessions; it does **not** make
business decisions or touch production changes.

But don't add agents for their own sake — **prove the value against a "one agent +
parallel compute" baseline** before splitting a role out.

---

## Architecture

The toolkit (`session` / `guard` / `notify`) is the portable core — the boxed layer in the
diagram below. The wider model is: humans give *input / direction / acceptance*; a squad of
role sessions coordinate over a bus; an OS-level watchdog keeps the whole thing alive
regardless of whether any session is online.

![architecture](assets/architecture.png)

## Roadmap

- [x] `session` — KEEP / COMPACT / ROTATE policy (v0.1.0)
- [x] `guard` — cross-platform single-instance lock (v0.1.0)
- [x] `notify` — cooldown / escalation / recovery gate (v0.1.0)
- [ ] `run` — a supervisor that composes the three: guard the tick, sample session health,
      emit through the gate
- [ ] adapters: read live ctx/cost from common agent harnesses
- [ ] reference systemd unit / Windows Task Scheduler / launchd examples

Contributions that describe a concrete "local AI died on day three" symptom are the most
valuable thing you can open an issue with.
