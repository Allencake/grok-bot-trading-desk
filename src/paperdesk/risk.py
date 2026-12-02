"""Hard limits applied before any paper fill.

Caps bind the order. A later close can mark a weight slightly outside the cap
until the next bar is sized again.
"""

from __future__ import annotations

from dataclasses import dataclass

from paperdesk.allocate import Target
from paperdesk.config import Settings
from paperdesk.errors import ConfigError
from paperdesk.reasons import Reason


@dataclass(frozen=True)
class RiskDecision:
    targets: tuple[Target, ...]
    notes: tuple[Reason, ...]
    halt: bool


def assert_paper(mode: str) -> None:
    if mode != "paper":
        raise ConfigError(
            "拒绝非 paper 模式。执行交易员没有实盘接口。"
            " / Refusing a non-paper mode. The execution trader has no live route."
        )


def review_targets(targets: list[Target], settings: Settings) -> RiskDecision:
    assert_paper(settings.mode)
    if settings.kill_switch:
        return RiskDecision(
            (),
            (
                Reason(
                    "kill_switch",
                    "暂停开关是打开的。本轮纸面目标全部清零，不下任何新风险。",
                    "The kill switch is on. Paper targets are flat and no new risk is added.",
                ),
            ),
            True,
        )
    notes: list[Reason] = []
    cleaned: list[Target] = []
    for target in targets:
        weight = target.weight
        if weight < 0 and not settings.allow_short:
            notes.append(
                Reason(
                    "short_blocked",
                    f"风控拒绝 {target.symbol} 的负权重。",
                    f"Risk blocked a negative weight in {target.symbol}.",
                )
            )
            continue
        cap = settings.max_symbol_weight
        if abs(weight) > cap + 1e-12:
            notes.append(
                Reason(
                    "weight_clipped",
                    f"{target.symbol} 权重 {weight:.2%} 超过单名上限 {cap:.2%}，已截断。",
                    f"{target.symbol} weight {weight:.2%} exceeded the {cap:.2%} name cap and was clipped.",
                )
            )
            weight = cap if weight > 0 else -cap
        cleaned.append(Target(target.symbol, target.strategy, weight))
    gross_cap = settings.deployable_gross
    gross = sum(abs(item.weight) for item in cleaned)
    if gross > gross_cap + 1e-12 and gross > 0:
        scale = gross_cap / gross
        cleaned = [
            Target(item.symbol, item.strategy, item.weight * scale) for item in cleaned
        ]
        notes.append(
            Reason(
                "gross_scaled",
                f"总敞口超过可部署上限 {gross_cap:.2%}，已按比例缩小。",
                f"Gross exposure exceeded the deployable cap {gross_cap:.2%} and was scaled down.",
            )
        )
    return RiskDecision(tuple(cleaned), tuple(notes), False)


def breach_reason(
    equity: float,
    peak: float,
    day_start: float,
    settings: Settings,
) -> Reason | None:
    if peak > 0 and (peak - equity) / peak >= settings.max_drawdown_pct - 1e-12:
        return Reason(
            "max_drawdown",
            f"纸面权益自峰值回撤达到 {settings.max_drawdown_pct:.2%} 上限，立即清仓并暂停。",
            f"Paper equity drawdown reached the {settings.max_drawdown_pct:.2%} halt. Flatten and stop.",
        )
    if day_start > 0 and (day_start - equity) / day_start >= settings.max_daily_loss_pct - 1e-12:
        return Reason(
            "daily_loss",
            f"当日纸面亏损达到 {settings.max_daily_loss_pct:.2%} 上限，立即清仓并暂停。",
            f"The paper day's loss reached the {settings.max_daily_loss_pct:.2%} halt. Flatten and stop.",
        )
    return None
