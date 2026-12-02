"""Validator gates. They score a past window; they do not predict profits."""

from __future__ import annotations

from dataclasses import dataclass

from paperdesk.bars import Bar
from paperdesk.metrics import (
    count_turns,
    equity_curve,
    max_drawdown,
    net_returns,
    positions_from_signals,
    sharpe,
    signal_series,
)
from paperdesk.reasons import Reason
from paperdesk.strategies import Strategy


@dataclass(frozen=True)
class WindowStats:
    bars: int
    trades: int
    sharpe: float
    drawdown: float
    total_return: float


@dataclass(frozen=True)
class ScreenRules:
    check_split: float = 0.70
    min_check_bars: int = 15
    min_trades: int = 1
    max_check_drawdown: float = 0.25
    min_check_sharpe: float = 0.0
    divergence_fit_sharpe: float = 1.0
    cost_bps: float = 5.0
    holdout_ratio: float = 0.30
    shortlist: int = 3


@dataclass(frozen=True)
class Screen:
    symbol: str
    strategy: str
    strategy_zh: str
    strategy_en: str
    accepted: bool
    reasons: tuple[Reason, ...]
    fit: WindowStats
    check: WindowStats


def holdout_start(n_bars: int, ratio: float = 0.30) -> int:
    holdout = int(round(n_bars * ratio))
    holdout = max(30, holdout)
    holdout = min(holdout, max(1, n_bars // 3))
    return n_bars - holdout


def _stats(returns: list[float], positions: list[float], start: int, end: int) -> WindowStats:
    piece = returns[start:end]
    curve = equity_curve(piece, start=1.0)
    total = 0.0 if not curve else curve[-1] - 1.0
    return WindowStats(
        bars=max(0, end - start),
        trades=count_turns(positions, start, end),
        sharpe=sharpe(piece),
        drawdown=max_drawdown(curve),
        total_return=total,
    )


def screen_symbol(
    symbol: str,
    bars: list[Bar],
    strategy: Strategy,
    rules: ScreenRules,
) -> Screen:
    signals = signal_series(bars, strategy.fn)
    positions = positions_from_signals(signals)
    returns = net_returns(bars, signals, rules.cost_bps)
    fit_end = int(len(bars) * rules.check_split)
    fit_end = min(max(fit_end, 1), len(bars) - 1)
    fit = _stats(returns, positions, 0, fit_end)
    check = _stats(returns, positions, fit_end, len(bars))
    reasons: list[Reason] = []
    if check.bars < rules.min_check_bars:
        reasons.append(
            Reason(
                "short_check",
                f"检查段只有 {check.bars} 根 K 线，少于 {rules.min_check_bars}。",
                f"Check window has {check.bars} bars, fewer than {rules.min_check_bars}.",
            )
        )
    if check.trades < rules.min_trades:
        reasons.append(
            Reason(
                "too_few_trades",
                f"检查段仓位变化 {check.trades} 次，少于下限 {rules.min_trades}。",
                f"Check window changed position {check.trades} times; minimum is {rules.min_trades}.",
            )
        )
    if check.drawdown > rules.max_check_drawdown + 1e-12:
        reasons.append(
            Reason(
                "drawdown",
                f"检查段回撤 {check.drawdown:.2%}，超过上限 {rules.max_check_drawdown:.2%}。",
                f"Check-window drawdown {check.drawdown:.2%} exceeds {rules.max_check_drawdown:.2%}.",
            )
        )
    if check.sharpe < rules.min_check_sharpe:
        reasons.append(
            Reason(
                "weak_check",
                f"检查段夏普 {check.sharpe:.2f}，低于下限 {rules.min_check_sharpe:.2f}。这只是样本统计，不是预期收益。",
                f"Check-window Sharpe {check.sharpe:.2f} is below {rules.min_check_sharpe:.2f}. This is a sample statistic, not an expected return.",
            )
        )
    if fit.sharpe > rules.divergence_fit_sharpe and check.sharpe < 0:
        reasons.append(
            Reason(
                "divergence",
                "拟合段看起来很好，检查段夏普为负，两者背离，不予通过。",
                "The fit window looks strong and the check window Sharpe is negative, so the rule is rejected.",
            )
        )
    return Screen(
        symbol=symbol,
        strategy=strategy.name,
        strategy_zh=strategy.zh,
        strategy_en=strategy.en,
        accepted=not reasons,
        reasons=tuple(reasons),
        fit=fit,
        check=check,
    )
