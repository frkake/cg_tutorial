"""パフォーマンス計測ユーティリティ."""
from __future__ import annotations

import time
from collections.abc import Iterator
from contextlib import contextmanager


class Timer:
    """簡易的なストップウォッチ."""

    def __init__(self, name: str = "timer") -> None:
        self.name = name
        self._start: float | None = None
        self.elapsed: float = 0.0

    def start(self) -> None:
        self._start = time.perf_counter()

    def stop(self) -> float:
        assert self._start is not None, "Timer.start() を先に呼んでください"
        self.elapsed = time.perf_counter() - self._start
        self._start = None
        return self.elapsed

    def __enter__(self) -> Timer:
        self.start()
        return self

    def __exit__(self, *exc: object) -> None:
        self.stop()


@contextmanager
def timed(name: str = "block") -> Iterator[Timer]:
    """with 構文で計測するためのコンテキストマネージャ."""
    t = Timer(name)
    t.start()
    try:
        yield t
    finally:
        t.stop()
