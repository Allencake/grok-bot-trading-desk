"""Turn an accepted rule's latest signal into capped paper weights."""

from __future__ import annotations

from dataclasses import dataclass

from paperdesk.bars import Bar
from paperdesk.config import Settings
from paperdesk.metrics import sample_std, window_returns
from paperdesk.reasons import Reason
from paperdesk.strategies import Strategy


@dataclass(frozen=True)
class Target:
    symbol: str
    strategy: str
    weight: float


def cap_weights(raw: list[float], cap: float, gross: float) -> list[float]:
    """Scale positive weights to `gross`, then clip each name to `cap`."""

    if not raw or gross <= 0:
        return [0.0 for _ in raw]
    total = sum(raw)
    if total <= 0:
        return [0.0 for _ in raw]
    weights = [item / total * gross for item in raw]
    for _ in range(len(weights) + 1):
        overflow = 0.0
        free: list[int] = []
        for index, weight in enumerate(weights):
            if weight > cap + 1e-12:
                overflow += weight - cap
                weights[index] = cap
            else:
                free.append(index)
        if overflow <= 1e-12 or not free:
            break
        room = sum(cap - weights[index] for index in free)
        if room <= 1e-12:
            break
        for index in free:
            weights[index] += overflow * (cap - weights[index]) / room
    total_now = sum(weights)
    if total_now > gross + 1e-12:
        weights = [weight * gross / total_now for weight in weights]
    return weights


def inverse_vol_weights(
    vols: dict[str, float],
    *,
    cap: float,
    gross: float,
) -> dict[str, float]:
    names = sorted(symbol for symbol, vol in vols.items() if vol > 0)
    raw = [1.0 / vols[symbol] for symbol in names]
    capped = cap_weights(raw, cap, gross)
    return dict(zip(names, capped))


def propose_targets(
    history: dict[str, list[Bar]],
    chosen: dict[str, Strategy],
    settings: Settings,
    *,
    vol_window: int = 20,
) -> tuple[list[Target], list[Reason]]:
    notes: list[Reason] = []
    signals: dict[str, float] = {}
    vols: dict[str, float] = {}
    for symbol, strategy in sorted(chosen.items()):
        bars = history[symbol]
        signal = strategy.fn(bars)
        if signal is None:
            signal = 0.0
        if signal < 0 and not settings.allow_short:
            notes.append(
                Reason(
                    "short_blocked",
                    f"{symbol} 的 {strategy.zh} 给出负信号。默认不允许做空，记为观望。",
                    f"{symbol} {strategy.en} signaled short. Shorting is off, so the target is flat.",
                )
            )
            signal = 0.0
        signals[symbol] = signal
        vol = sample_std(window_returns(bars, vol_window))
        if signal != 0 and (vol is None or vol <= 1e-8):
            notes.append(
                Reason(
                    "no_vol",
                    f"{symbol} 最近波动不足，无法分配纸面权重。",
                    f"{symbol} does not have enough recent variation to size a paper weight.",
                )
            )
            continue
        if signal != 0 and vol is not None:
            vols[symbol] = vol
    if not vols:
        return [], notes
    bare = inverse_vol_weights(
        vols,
        cap=settings.max_symbol_weight,
        gross=settings.deployable_gross,
    )
    targets = [
        Target(symbol, chosen[symbol].name, bare[symbol] * (1.0 if signals[symbol] > 0 else -1.0))
        for symbol in bare
        if abs(bare[symbol]) > 1e-12
    ]
    return targets, notes
