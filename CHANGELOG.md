# Changelog

All notable changes to this project are documented here. The format is based on
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to
[Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Planned
- `watchdog run` — a supervisor that composes the three modules: guard the tick, sample
  session health, emit through the alert gate.
- Adapters to read live context/cost from common agent harnesses.
- Reference systemd / Windows Task Scheduler / launchd examples.

## [0.1.1] - 2026-12-18

### Changed
- PyPI distribution name is `agentwatchdog` (the name `agent-watchdog` is already taken
  on PyPI by an unrelated project). The CLI command is still `agent-watchdog`.

## [0.1.0] - 2026-12-14

### Added
- `agentwatchdog.session` — deterministic `KEEP` / `COMPACT` / `ROTATE` policy from
  measurable axes (context, turns, age, compactions/day, memory, cost/day).
- `agentwatchdog.guard` — cross-platform single-instance lock (`msvcrt` on Windows,
  `fcntl` on POSIX); a daemon cannot clone itself.
- `agentwatchdog.notify` — channel-agnostic alert gate with cooldown, escalation and
  recovery, plus JSON state persistence and dedupe-by-problem keys.
- `agent-watchdog` CLI with `session` (exit codes `0`/`10`/`20`), `guard`, and `notify`.
- 19 unit tests (standard library `unittest` only).
- Docs: `README`, `docs/PATTERNS.md` (the wider operating model), architecture diagram.

[Unreleased]: https://github.com/lasy8888/agent-watchdog/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/lasy8888/agent-watchdog/releases/tag/v0.1.0
