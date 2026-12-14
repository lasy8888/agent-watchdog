"""Single-instance guard so a scheduled daemon can never pile up duplicate copies.

Runaway duplication is one of the most common reasons a "local AI" setup degrades over a
week. A watcher fires every few minutes; one slow tick overlaps the next; now two copies
are alive, then four, then dozens — each re-reading state, each touching the GPU, each
spawning helpers. The machine doesn't crash, it just slowly chokes, and the symptom
("everything is slow") points nowhere near the cause.

A cross-platform exclusive lock on a per-name lock file makes duplication structurally
impossible: at most one instance per name, on Windows and POSIX alike. The lock is held by
the OS for the lifetime of the process, so even an uncaught crash releases it instantly —
no stale-PID guessing required.
"""
from __future__ import annotations

import contextlib
import os
import sys
import tempfile
from typing import Iterator, Optional, Sequence

__all__ = ["AlreadyRunning", "single_instance", "run"]


class AlreadyRunning(Exception):
    """Raised when another instance already holds the named lock."""


def _default_lock_dir() -> str:
    base = os.environ.get("AGENT_WATCHDOG_DIR") or os.path.join(
        tempfile.gettempdir(), "agent-watchdog-locks"
    )
    os.makedirs(base, exist_ok=True)
    return base


def _lock_path(name: str, lock_dir: Optional[str]) -> str:
    d = lock_dir or _default_lock_dir()
    safe = "".join(c if c.isalnum() or c in "-_." else "_" for c in name)
    return os.path.join(d, safe + ".lock")


if os.name == "nt":  # Windows
    import msvcrt

    def _acquire(fh) -> None:
        fh.seek(0)
        try:
            msvcrt.locking(fh.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError as e:
            raise AlreadyRunning(str(e))

    def _release(fh) -> None:
        try:
            fh.seek(0)
            msvcrt.locking(fh.fileno(), msvcrt.LK_UNLCK, 1)
        except OSError:
            pass

else:  # POSIX
    import fcntl

    def _acquire(fh) -> None:
        try:
            fcntl.flock(fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as e:
            raise AlreadyRunning(str(e))

    def _release(fh) -> None:
        try:
            fcntl.flock(fh.fileno(), fcntl.LOCK_UN)
        except OSError:
            pass


@contextlib.contextmanager
def single_instance(name: str, lock_dir: Optional[str] = None) -> Iterator[None]:
    """Hold the exclusive lock for ``name`` for the duration of the ``with`` block.

    Raises :class:`AlreadyRunning` if another instance already holds it.
    """
    path = _lock_path(name, lock_dir)
    fh = open(path, "a+")
    try:
        _acquire(fh)
        fh.seek(0)
        fh.truncate()
        fh.write(str(os.getpid()))
        fh.flush()
        yield
    finally:
        _release(fh)
        fh.close()


def run(name: str, argv: Sequence[str], lock_dir: Optional[str] = None) -> int:
    """Run ``argv`` under the single-instance guard; skip cleanly (rc=0) if already running."""
    try:
        with single_instance(name, lock_dir):
            import subprocess

            return subprocess.call(list(argv))
    except AlreadyRunning:
        print("[guard] '%s' already running; skipping this tick" % name, file=sys.stderr)
        return 0
