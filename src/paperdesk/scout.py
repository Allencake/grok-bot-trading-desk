"""Rank symbols. A high score is not a trade."""

from __future__ import annotations

from dataclasses import dataclass

from paperdesk.bars import Bar
from paperdesk.metrics import sample_std, window_returns


@dataclass(frozen=True)
class ScoutNote:
    symbol: str
    as_of: str
    realized_vol: float | None
    trend: float | None
    avg_volume: float
    score: float
    window: str

    def as_dict(self) -> dict[str, float | str | None]:
        return {
            "symbol": self.symbol,
            "as_of": self.as_of,
            "realized_vol": None if self.realized_vol is None else round(self.realized_vol, 6),
            "trend": None if self.trend is None else round(self.trend, 6),
            "avg_volume": round(self.avg_volume, 2),
            "score": round(self.score, 6),
            "window": self.window,
        }


def _sma(bars: list[Bar], window: int) -> float | None:
    if len(bars) < window:
        return None
    return sum(bar.close for bar in bars[-window:]) / window


def inspect(symbol: str, bars: list[Bar], window_name: str) -> ScoutNote:
    as_of = bars[-1].date if bars else ""
    vol = sample_std(window_returns(bars, 20))
    fast = _sma(bars, 8)
    slow = _sma(bars, 21)
    trend = None
    if fast is not None and slow is not None and bars[-1].close:
        trend = (fast - slow) / bars[-1].close
    volume_slice = bars[-20:] if bars else []
    avg_volume = sum(bar.volume for bar in volume_slice) / len(volume_slice) if volume_slice else 0.0
    score = 0.0
    if vol is not None and trend is not None and vol >= 0.002:
        score = abs(trend) / vol
        if vol > 0.06:
            score *= 0.25
    return ScoutNote(
        symbol=symbol,
        as_of=as_of,
        realized_vol=vol,
        trend=trend,
        avg_volume=avg_volume,
        score=score,
        window=window_name,
    )


def rank(books: dict[str, list[Bar]], window_name: str) -> list[ScoutNote]:
    notes = [inspect(symbol, bars, window_name) for symbol, bars in books.items() if bars]
    notes.sort(key=lambda note: (-note.score, note.symbol))
    return notes
