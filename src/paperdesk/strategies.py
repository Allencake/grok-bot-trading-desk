"""Three transparent rules. Each returns +1, 0, -1, or None when not ready.

The functions only read the bars they are given.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass

from paperdesk.bars import Bar

SignalFn = Callable[[Sequence[Bar]], float | None]


def _closes(bars: Sequence[Bar]) -> list[float]:
    return [bar.close for bar in bars]


def _mean(values: Sequence[float]) -> float:
    return sum(values) / len(values)


def sma_cross(bars: Sequence[Bar], fast: int = 8, slow: int = 21) -> float | None:
    closes = _closes(bars)
    if len(closes) < slow:
        return None
    fast_mean = _mean(closes[-fast:])
    slow_mean = _mean(closes[-slow:])
    if fast_mean > slow_mean:
        return 1.0
    if fast_mean < slow_mean:
        return -1.0
    return 0.0


def band_revert(bars: Sequence[Bar], window: int = 20, entry: float = 1.0) -> float | None:
    if len(bars) < window:
        return None
    closes = _closes(bars)[-window:]
    mean = _mean(closes)
    var = sum((price - mean) ** 2 for price in closes) / window
    if var <= 1e-18:
        return 0.0
    zscore = (closes[-1] - mean) / var**0.5
    if zscore >= entry:
        return -1.0
    if zscore <= -entry:
        return 1.0
    return 0.0


def range_break(bars: Sequence[Bar], window: int = 20) -> float | None:
    if len(bars) < window + 1:
        return None
    history = bars[-(window + 1) : -1]
    last = bars[-1].close
    highest = max(bar.high for bar in history)
    lowest = min(bar.low for bar in history)
    if last > highest:
        return 1.0
    if last < lowest:
        return -1.0
    return 0.0


@dataclass(frozen=True)
class Strategy:
    name: str
    zh: str
    en: str
    fn: SignalFn


STRATEGIES: tuple[Strategy, ...] = (
    Strategy("sma_cross", "均线交叉", "Moving-average cross", sma_cross),
    Strategy("band_revert", "偏离回归", "Band reversion", band_revert),
    Strategy("range_break", "区间突破", "Range break", range_break),
)


def strategy_by_name(name: str, strategies: Sequence[Strategy] = STRATEGIES) -> Strategy:
    for item in strategies:
        if item.name == name:
            return item
    known = ", ".join(item.name for item in strategies)
    raise KeyError(f"unknown strategy {name}; known: {known}")
