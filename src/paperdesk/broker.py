"""A cash ledger that fills only against prices the caller already has."""

from __future__ import annotations

from dataclasses import dataclass, field

from paperdesk.allocate import Target
from paperdesk.errors import ConfigError


@dataclass(frozen=True)
class Fill:
    date: str
    symbol: str
    side: str
    qty: float
    price: float
    strategy: str

    def as_dict(self) -> dict[str, float | str]:
        return {
            "date": self.date,
            "symbol": self.symbol,
            "side": self.side,
            "qty": round(self.qty, 8),
            "price": round(self.price, 8),
            "strategy": self.strategy,
        }


@dataclass
class PaperBroker:
    cash: float
    mode: str = "paper"
    positions: dict[str, float] = field(default_factory=dict)
    fills: list[Fill] = field(default_factory=list)

    def __post_init__(self) -> None:
        if self.mode != "paper":
            raise ConfigError(
                "PaperBroker 只接受 mode=paper，没有实盘路由。"
                " / PaperBroker accepts only mode=paper and has no live route."
            )

    def equity(self, marks: dict[str, float]) -> float:
        value = self.cash
        for symbol, qty in self.positions.items():
            if symbol not in marks:
                raise ConfigError(f"missing mark for {symbol}")
            value += qty * marks[symbol]
        return value

    def weights(self, marks: dict[str, float]) -> dict[str, float]:
        equity = self.equity(marks)
        if equity == 0:
            return {}
        return {
            symbol: qty * marks[symbol] / equity
            for symbol, qty in sorted(self.positions.items())
            if abs(qty) > 1e-12
        }

    def rebalance(
        self,
        targets: list[Target] | tuple[Target, ...],
        marks: dict[str, float],
        slippage_bps: float,
        date: str,
    ) -> list[Fill]:
        if self.mode != "paper":
            raise ConfigError("refusing to fill because mode is not paper")
        equity = self.equity(marks)
        desired: dict[str, Target] = {}
        for target in targets:
            desired[target.symbol] = target
        symbols = sorted(set(self.positions) | set(desired))
        made: list[Fill] = []
        for symbol in symbols:
            mark = marks[symbol]
            current = self.positions.get(symbol, 0.0)
            if symbol in desired and mark > 0 and equity > 0:
                want = desired[symbol].weight * equity / mark
                strategy = desired[symbol].strategy
            else:
                want = 0.0
                strategy = "flatten"
            delta = want - current
            if abs(delta) * mark < 0.01:
                continue
            price = _fill_price(mark, delta, slippage_bps)
            self.cash -= delta * price
            new_qty = current + delta
            if abs(new_qty) * mark < 0.01:
                self.positions.pop(symbol, None)
                new_qty = 0.0
            else:
                self.positions[symbol] = new_qty
            fill = Fill(
                date=date,
                symbol=symbol,
                side="buy" if delta > 0 else "sell",
                qty=abs(delta),
                price=price,
                strategy=strategy,
            )
            self.fills.append(fill)
            made.append(fill)
        return made


def _fill_price(mark: float, delta: float, slippage_bps: float) -> float:
    slip = slippage_bps / 10_000.0
    if delta > 0:
        return mark * (1.0 + slip)
    if delta < 0:
        return mark * (1.0 - slip)
    return mark
