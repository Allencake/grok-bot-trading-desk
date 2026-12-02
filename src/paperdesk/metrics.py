"""Close-to-close screening math.

Signals are lagged by one bar: the decision at the close of bar t can affect
the position only from bar t+1 onward. This is a screen, not the paper fill
(the ledger fills at the next open).
"""

from __future__ import annotations

import math
from collections.abc import Sequence

from paperdesk.bars import Bar


def signal_series(bars: Sequence[Bar], fn) -> list[float | None]:
    seen: list[float | None] = []
    for index in range(len(bars)):
        seen.append(fn(bars[: index + 1]))
    return seen


def positions_from_signals(signals: Sequence[float | None]) -> list[float]:
    """Hold yesterday's signal through today's bar. The first bar is flat."""

    positions: list[float] = []
    held = 0.0
    for signal in signals:
        positions.append(held)
        if signal is not None:
            held = float(signal)
    return positions


def simple_returns(bars: Sequence[Bar]) -> list[float]:
    returns = [0.0]
    for earlier, later in zip(bars, bars[1:]):
        if earlier.close == 0:
            returns.append(0.0)
        else:
            returns.append(later.close / earlier.close - 1.0)
    return returns


def net_returns(
    bars: Sequence[Bar],
    signals: Sequence[float | None],
    cost_bps: float,
) -> list[float]:
    positions = positions_from_signals(signals)
    raw = simple_returns(bars)
    cost = cost_bps / 10_000.0
    out: list[float] = []
    previous = 0.0
    for position, ret in zip(positions, raw):
        turnover = abs(position - previous)
        out.append(position * ret - turnover * cost)
        previous = position
    return out


def equity_curve(returns: Sequence[float], start: float = 1.0) -> list[float]:
    equity = start
    curve: list[float] = []
    for ret in returns:
        equity *= 1.0 + ret
        curve.append(equity)
    return curve


def max_drawdown(curve: Sequence[float]) -> float:
    """Peak-to-trough fraction, never negative. 0.12 means a 12% decline."""

    peak = 0.0
    worst = 0.0
    for value in curve:
        if value > peak:
            peak = value
        if peak > 0:
            worst = max(worst, (peak - value) / peak)
    return worst


def sharpe(returns: Sequence[float], periods: float = 252.0) -> float:
    """Sample Sharpe. Zero when variance is missing. Not a forecast."""

    if len(returns) < 2:
        return 0.0
    mean = sum(returns) / len(returns)
    var = sum((item - mean) ** 2 for item in returns) / (len(returns) - 1)
    if var <= 1e-18:
        return 0.0
    return mean / math.sqrt(var) * math.sqrt(periods)


def count_turns(positions: Sequence[float], start: int, end: int) -> int:
    turns = 0
    for index in range(max(start, 1), end):
        if positions[index] != positions[index - 1]:
            turns += 1
    return turns


def sample_std(values: Sequence[float]) -> float | None:
    if len(values) < 2:
        return None
    mean = sum(values) / len(values)
    var = sum((item - mean) ** 2 for item in values) / (len(values) - 1)
    return math.sqrt(var)


def window_returns(bars: Sequence[Bar], window: int) -> list[float]:
    if len(bars) < window + 1:
        return []
    start = len(bars) - window
    out: list[float] = []
    for index in range(start, len(bars)):
        previous = bars[index - 1].close
        out.append(0.0 if previous == 0 else bars[index].close / previous - 1.0)
    return out
