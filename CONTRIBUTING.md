# Contributing to agent-watchdog

Thanks for being here. This project exists because a demo that works on Friday and a
system that still works the following Tuesday are not the same thing, and the gap between
them is mostly *boring operational discipline* that rarely gets written down. Contributions
that close that gap are the most valuable kind.

## The one rule that matters

**Standard library only.** Reliability tooling must not be the thing that breaks because a
transitive dependency moved. If a change would add a third-party runtime dependency, it
probably belongs in an adapter (see the roadmap), not in the core three modules.

## Ground rules

- Keep it small and readable. Every module should be something a stranger can read in one
  sitting and trust.
- Every decision is a **pure function**. If you can't unit-test it without mocking the
  world, it's the wrong shape.
- Match the existing style (dataclasses, type hints, plain `unittest`). Don't reformat
  files you aren't otherwise changing.

## Running the tests

```bash
python -m pip install -e .
python -m unittest discover -s tests -v
```

No pytest, no extra setup — the suite is plain `unittest` on purpose, so it runs anywhere
Python does. CI runs the same command on Linux, macOS and Windows across several Python
versions; the Windows/POSIX split matters because `guard` uses `msvcrt` on Windows and
`fcntl` elsewhere, and both paths need to be exercised.

## What makes a good change

- **A failing test first**, encoding *why* the behavior matters — not just what it does. A
  test that can't fail when the policy changes is not testing anything.
- **A concrete symptom in the issue.** "My watcher spun up 40 copies after a slow tick" is
  gold. "It would be cool if…" is fine too, but the symptom-shaped issues are what get
  built first.
- **One focused PR.** Bug fix doesn't need surrounding cleanup; a feature doesn't need
  three speculative options.

## Pull requests

1. Fork, branch off `master`.
2. Add or adjust tests. `python -m unittest discover -s tests -v` must stay green.
3. Keep the diff tight and describe the *why* in the PR body.
4. CI must pass on all platforms before merge.

## Reporting a failure mode

The single most useful thing you can open an issue with is a specific "local AI died on
day three" story: what you were running, what the machine looked like when it went wrong
(slow? duplicated processes? noisy alerts?), and what you did to recover. Those stories are
how the roadmap gets prioritized.

## License

By contributing you agree your work is released under the project's [MIT License](LICENSE).
