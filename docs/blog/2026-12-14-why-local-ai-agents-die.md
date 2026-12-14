# Why your local AI agent dies on day three

*2026-12-14 · launch note for [agent-watchdog](../..)*

Every few weeks someone posts a setup that looks incredible. An always-on agent that reads
their inbox, refactors their code, watches their servers, maybe runs a little side business
while they sleep. They wrote it on a Saturday, it ran beautifully for a few hours, and the
post is a screenshot of green checkmarks. What the post never shows is what the same
machine looks like on Tuesday.

That gap — between "works for an afternoon" and "still works unattended a week later" — is
not a capability problem. The model is good enough. The gap is operations, and almost
nobody writes down what running a small fleet of agents actually demands.

I've been running this stuff long enough to have watched it fail in the same three ways,
over and over, and none of those failures look like a crash. That's the trap. Things don't
explode; they rot.

## The session gets old and quietly gets worse

The first time it happens you don't notice, because nothing errors. A long-lived agent
session — one conversation that's been going for days — keeps accumulating context. Every
turn re-reads the whole history. Response time creeps up. Token cost creeps up. And the
quality, which is the part that actually matters, drifts: instructions from the top of the
session get fuzzy, earlier decisions get contradicted, and the agent starts confidently
re-litigating things you settled three days ago.

None of this triggers an alarm. It just gets a little dumber every day, and because the
degradation is gradual you blame yourself for not prompting well enough.

The fix is to stop treating a session as free context that only gets richer, and start
treating it as a perishable resource. Measure it — context size, turn count, wall-clock
age, how often it's been compacted, memory, cost per day — and rotate it *before* the pain,
not after. A fresh session plus a short handoff note beats a 140k-token session that's
forgotten what it's doing. The decision itself should be a pure function of those numbers
so it can't drift into "vibes."

## The daemon clones itself

This one is nasty because the symptom points nowhere near the cause. You put a watcher on
a timer — every five minutes, do the thing. One tick runs long. The next timer fires while
the first is still working. Now there are two. Then four. Nothing is technically wrong;
each process does its job. But they re-read the same state, re-touch the same GPU or
database, re-spawn the same helpers, and the machine just… gets slower. Every day a little
slower. When you finally look at `top`, the top consumer is your own watcher, running forty
copies, none of which will tell you it shouldn't exist.

The fix is boring and absolute: every scheduled worker holds an OS-level exclusive lock for
its lifetime. A second instance exits cleanly — "already running" — and does nothing. Not an
error, not a retry, just a no-op tick. The OS releases the lock on crash, so you don't need
stale-PID detection or a supervisor. It's one file.

## The alerts become noise, and you mute the wrong thing

If you automate detection, the default failure is that it forwards everything. A transient
blip fires an alert. It clears, fires again, clears. After a day of that the channel is
muted, and the one alert that mattered — the database that actually fell over — lands in a
channel nobody is reading.

Alerting is a state machine, not a `print`. The same problem should fire once, stay quiet
for a cooldown, and re-fire louder if it's *still* unresolved after a few hours. The moment
it clears, send exactly one "ok" and then shut up. And the dedupe key should be per
*problem*, not per *detection*, or every probe that happens to notice the same outage
counts as a new incident.

## The part that's actually hard

Those three are the small, shippable pieces, and they're what [agent-watchdog](..) is —
three standard-library modules you can vendor, read in one sitting, and trust:
[session lifecycle](../../README.md#1-session-lifecycle),
[single-instance guard](../../README.md#2-single-instance-guard), and an
[alert gate](../../README.md#3-alert-gate).

The bigger discipline is behind them, and it's the part I think most people underrate.
Running a real local setup that lasts comes down to a handful of unglamorous habits:

- **Own your infrastructure.** If a base tool can break, repairing it is the agent's job,
  not a human's ticket. Detect, auto-fix, re-verify, and only escalate if the fix fails.
- **Verify with evidence, not prose.** Automation that says "pass" or sends messages on
  your behalf is dangerous the moment it's wrong. Make every conclusion point at an
  objective reading — a real row, a real request, a real number. If you don't have the
  number, say "not measured" instead of writing a plausible sentence.
- **One bus, not ad-hoc nudges.** The moment two agents work in parallel, side channels rot.
  Put cross-session traffic on one queue with dedupe and send ≠ delivered.
- **Diagnose in layers, distrust the checkmark.** "The network is down" is usually one of
  four independent things being down. A health check that returns "ok" may only prove a
  gateway is reachable; the real query can still hang.

That operating model — role-based sessions over a bus, kept alive by an OS-level watchdog,
gated by evidence — is written up in [docs/PATTERNS.md](../../docs/PATTERNS.md). The
toolkit is deliberately just the portable core, the boxed layer in the middle of it.

## If this rings a bell

The most useful thing you can send me is a specific story: what you were running, what the
machine looked like when it went wrong, and how you dug out. Those are the reports that tell
me what to build next. Open an issue — "my watcher had forty copies and I couldn't find
why" is exactly the kind of sentence this project was started from.

The point of all of it is the same: a local AI that only works while a human babysits it is
a hobby. The rest is just deciding, deliberately, what happens on day three.
