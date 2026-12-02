"""Local daily bars and the synthetic demo series.

Demo files are generated, not downloaded. Nothing in this module opens a
network connection.
"""

from __future__ import annotations

import csv
import random
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path

from paperdesk.errors import DataError

COLUMNS = ("date", "open", "high", "low", "close", "volume")

DEMO_START = date(2024, 1, 2)
DEMO_BARS = 180
DEMO_SPECS: tuple[tuple[str, int, float, float, float], ...] = (
    ("ALFA", 11, 100.0, 0.0004, 0.012),
    ("BRAVO", 29, 80.0, 0.0, 0.016),
    ("CHARLIE", 47, 50.0, -0.00015, 0.014),
    ("DELTA", 71, 120.0, 0.00025, 0.018),
)


@dataclass(frozen=True)
class Bar:
    date: str
    open: float
    high: float
    low: float
    close: float
    volume: float

    def validate(self) -> None:
        if self.high < max(self.open, self.close) - 1e-9:
            raise DataError(f"{self.date} high is below open/close")
        if self.low > min(self.open, self.close) + 1e-9:
            raise DataError(f"{self.date} low is above open/close")
        if self.low <= 0 or self.close <= 0 or self.open <= 0:
            raise DataError(f"{self.date} prices must stay positive")
        if self.volume < 0:
            raise DataError(f"{self.date} volume is negative")


def _weekday_dates(start: date, count: int) -> list[date]:
    days: list[date] = []
    cursor = start
    while len(days) < count:
        if cursor.weekday() < 5:
            days.append(cursor)
        cursor += timedelta(days=1)
    return days


def synthesize(
    symbol: str,
    *,
    n: int = DEMO_BARS,
    seed: int,
    start: float,
    drift: float,
    vol: float,
    start_date: date = DEMO_START,
) -> list[Bar]:
    """Build a deterministic random walk. `symbol` is recorded by the caller."""

    del symbol  # filenames carry the symbol; the series itself is just bars
    rng = random.Random(seed)
    days = _weekday_dates(start_date, n)
    prev_close = float(start)
    bars: list[Bar] = []
    for day in days:
        shock = rng.gauss(drift, vol)
        close = max(0.5, prev_close * (1.0 + shock))
        open_ = prev_close
        spread = abs(rng.gauss(0.0, vol)) * close * 0.35
        high = max(open_, close) + spread
        low = max(0.05, min(open_, close) - spread)
        volume = round(10_000.0 + rng.random() * 20_000.0, 2)
        bar = Bar(
            date=day.isoformat(),
            open=round(open_, 6),
            high=round(high, 6),
            low=round(low, 6),
            close=round(close, 6),
            volume=volume,
        )
        bar.validate()
        bars.append(bar)
        prev_close = close
    return bars


def demo_books() -> dict[str, list[Bar]]:
    books: dict[str, list[Bar]] = {}
    for symbol, seed, start, drift, vol in DEMO_SPECS:
        books[symbol] = synthesize(
            symbol, seed=seed, start=start, drift=drift, vol=vol
        )
    align_books(books)
    return books


def write_csv(path: Path, bars: list[Bar]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=COLUMNS)
        writer.writeheader()
        for bar in bars:
            writer.writerow(
                {
                    "date": bar.date,
                    "open": f"{bar.open:.6f}",
                    "high": f"{bar.high:.6f}",
                    "low": f"{bar.low:.6f}",
                    "close": f"{bar.close:.6f}",
                    "volume": f"{bar.volume:.2f}",
                }
            )


def write_demo(directory: Path) -> list[Path]:
    written: list[Path] = []
    for symbol, bars in demo_books().items():
        path = directory / f"{symbol}.csv"
        write_csv(path, bars)
        written.append(path)
    return written


def load_csv(path: Path) -> list[Bar]:
    with path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames is None:
            raise DataError(f"{path} is empty")
        missing = [name for name in COLUMNS if name not in reader.fieldnames]
        if missing:
            raise DataError(f"{path} missing columns: {', '.join(missing)}")
        bars: list[Bar] = []
        for row in reader:
            try:
                bar = Bar(
                    date=row["date"].strip(),
                    open=float(row["open"]),
                    high=float(row["high"]),
                    low=float(row["low"]),
                    close=float(row["close"]),
                    volume=float(row["volume"]),
                )
            except (TypeError, ValueError) as exc:
                raise DataError(f"{path} has a bad row: {exc}") from exc
            bar.validate()
            bars.append(bar)
    if len(bars) < 2:
        raise DataError(f"{path} needs at least two bars")
    return bars


def load_dir(path: Path) -> dict[str, list[Bar]]:
    if not path.is_dir():
        raise DataError(f"data directory not found: {path}")
    files = sorted(path.glob("*.csv"))
    if not files:
        raise DataError(f"no csv files in {path}")
    books = {file.stem: load_csv(file) for file in files}
    align_books(books)
    return books


def align_books(books: dict[str, list[Bar]]) -> list[str]:
    if not books:
        raise DataError("no symbols")
    dates: list[str] | None = None
    for symbol, bars in sorted(books.items()):
        series = [bar.date for bar in bars]
        for earlier, later in zip(series, series[1:]):
            if earlier >= later:
                raise DataError(f"{symbol} dates must be strictly increasing")
        if dates is None:
            dates = series
        elif series != dates:
            raise DataError(f"{symbol} does not share the calendar of the other files")
    assert dates is not None
    return dates
