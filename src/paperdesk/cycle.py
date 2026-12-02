"""Research replay and a one-bar paper step.

A decision never sees the bar it trades. `demo` freezes the selection made
before the holdout, then replays that holdout. `step` fills only bars the
ledger has not processed.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field

from paperdesk.allocate import propose_targets
from paperdesk.bars import Bar, align_books
from paperdesk.broker import Fill, PaperBroker
from paperdesk.config import Settings
from paperdesk.metrics import max_drawdown
from paperdesk.reasons import Reason
from paperdesk.errors import ConfigError, DataError
from paperdesk.risk import breach_reason, review_targets
from paperdesk.scout import ScoutNote, rank
from paperdesk.screen import Screen, ScreenRules, holdout_start, screen_symbol
from paperdesk.strategies import STRATEGIES, Strategy, strategy_by_name


@dataclass
class CycleResult:
    mode: str
    data_label: str
    scout: list[ScoutNote]
    latest_scout: list[ScoutNote]
    screens: list[Screen]
    skipped: list[str]
    admissions: dict[str, str]
    starting_cash: float
    ending_equity: float
    max_drawdown: float
    fills: list[Fill]
    halted: bool
    halt_notes: list[Reason]
    risk_notes: list[Reason]
    ending_weights: dict[str, float]
    equity_curve: list[dict[str, float | str]] = field(default_factory=list)
    window_start: str = ""
    window_end: str = ""
    unchanged: bool = False

    def to_dict(self) -> dict:
        return {
            "mode": self.mode,
            "data_label": self.data_label,
            "disclaimer_zh": (
                "数字来自本地 K 线的纸面复盘，是演示或研究记录，不是实盘盈亏，也不是收益承诺。"
            ),
            "disclaimer_en": (
                "Figures come from a paper replay of local bars. They are a demo or a "
                "research record, not live profit, and not a promise."
            ),
            "scout": [note.as_dict() for note in self.scout],
            "latest_scout": [note.as_dict() for note in self.latest_scout],
            "skipped": list(self.skipped),
            "screens": [_screen_dict(item) for item in self.screens],
            "admissions": dict(sorted(self.admissions.items())),
            "starting_cash": round(self.starting_cash, 2),
            "ending_equity": round(self.ending_equity, 2),
            "max_drawdown": round(self.max_drawdown, 6),
            "fills": [fill.as_dict() for fill in self.fills],
            "halted": self.halted,
            "halt_notes": [note.as_dict() for note in self.halt_notes],
            "risk_notes": [note.as_dict() for note in self.risk_notes],
            "ending_weights": {
                key: round(value, 6) for key, value in sorted(self.ending_weights.items())
            },
            "equity_curve": self.equity_curve,
            "window_start": self.window_start,
            "window_end": self.window_end,
            "unchanged": self.unchanged,
        }


def _screen_dict(item: Screen) -> dict:
    return {
        "symbol": item.symbol,
        "strategy": item.strategy,
        "strategy_zh": item.strategy_zh,
        "strategy_en": item.strategy_en,
        "accepted": item.accepted,
        "reasons": [reason.as_dict() for reason in item.reasons],
        "fit": _window_dict(item.fit),
        "check": _window_dict(item.check),
    }


def _window_dict(stats) -> dict[str, float | int]:
    return {
        "bars": stats.bars,
        "trades": stats.trades,
        "sharpe": round(stats.sharpe, 4),
        "drawdown": round(stats.drawdown, 6),
        "total_return": round(stats.total_return, 6),
    }


def _unique(notes: Sequence[Reason]) -> list[Reason]:
    seen: set[tuple[str, str]] = set()
    kept: list[Reason] = []
    for note in notes:
        key = (note.code, note.zh)
        if key in seen:
            continue
        seen.add(key)
        kept.append(note)
    return kept


def select(
    books: dict[str, list[Bar]],
    rules: ScreenRules,
    exclusive_end: int,
    strategies: Sequence[Strategy] = STRATEGIES,
) -> tuple[list[ScoutNote], list[Screen], list[str], dict[str, Strategy]]:
    """Rank and screen bars[:exclusive_end]. Later bars are not readable here."""

    if exclusive_end < 2:
        raise ConfigError("need at least two bars before a paper decision")
    sample = {symbol: bars[:exclusive_end] for symbol, bars in books.items()}
    notes = rank(sample, "selection")
    shortlist = [note.symbol for note in notes[: rules.shortlist]]
    skipped = [note.symbol for note in notes if note.symbol not in shortlist]
    screens: list[Screen] = []
    chosen: dict[str, Strategy] = {}
    pool = list(strategies)
    for symbol in shortlist:
        accepted: list[Screen] = []
        for strategy in pool:
            result = screen_symbol(symbol, sample[symbol], strategy, rules)
            screens.append(result)
            if result.accepted:
                accepted.append(result)
        if not accepted:
            continue
        best = sorted(
            accepted,
            key=lambda item: (-item.check.sharpe, item.check.drawdown, item.strategy),
        )[0]
        chosen[symbol] = strategy_by_name(best.strategy, pool)
    return notes, screens, skipped, chosen


def _apply_day(
    broker: PaperBroker,
    books: dict[str, list[Bar]],
    index: int,
    chosen: dict[str, Strategy],
    settings: Settings,
    *,
    halted: bool,
    peak: float,
    day_start: float,
) -> tuple[bool, float, float, list[Reason], list[Reason]]:
    symbols = list(books)
    bar_date = books[symbols[0]][index].date
    opens = {symbol: books[symbol][index].open for symbol in symbols}
    closes = {symbol: books[symbol][index].close for symbol in symbols}
    notes: list[Reason] = []
    halt_notes: list[Reason] = []
    if halted or settings.kill_switch:
        if broker.positions:
            broker.rebalance((), opens, settings.slippage_bps, bar_date)
        halted = True
    else:
        history = {symbol: books[symbol][:index] for symbol in symbols}
        raw, propose_notes = propose_targets(history, chosen, settings)
        notes.extend(propose_notes)
        decision = review_targets(raw, settings)
        notes.extend(decision.notes)
        if decision.halt:
            halted = True
            halt_notes.extend(decision.notes)
            broker.rebalance((), opens, settings.slippage_bps, bar_date)
        else:
            broker.rebalance(list(decision.targets), opens, settings.slippage_bps, bar_date)
    equity = broker.equity(closes)
    peak = max(peak, equity)
    if not halted:
        reason = breach_reason(equity, peak, day_start, settings)
        if reason is not None:
            broker.rebalance((), closes, settings.slippage_bps, bar_date)
            halted = True
            halt_notes.append(reason)
            equity = broker.equity(closes)
    return halted, peak, equity, notes, halt_notes


def run_demo(
    books: dict[str, list[Bar]],
    settings: Settings,
    *,
    rules: ScreenRules | None = None,
    data_label: str = "demo",
    strategies: Sequence[Strategy] | None = None,
) -> CycleResult:
    rules = rules or ScreenRules()
    pool = STRATEGIES if strategies is None else strategies
    dates = align_books(books)
    cut = holdout_start(len(dates), rules.holdout_ratio)
    notes, screens, skipped, chosen = select(books, rules, cut, pool)
    broker = PaperBroker(cash=settings.starting_cash, mode=settings.mode)
    peak = settings.starting_cash
    day_start = settings.starting_cash
    halted = bool(settings.kill_switch)
    risk_notes: list[Reason] = []
    halt_notes: list[Reason] = []
    if settings.kill_switch:
        halt_notes.append(review_targets([], settings).notes[0])
    curve: list[dict[str, float | str]] = []
    for index in range(cut, len(dates)):
        halted, peak, equity, notes_now, halt_now = _apply_day(
            broker,
            books,
            index,
            chosen,
            settings,
            halted=halted,
            peak=peak,
            day_start=day_start,
        )
        risk_notes.extend(notes_now)
        halt_notes.extend(halt_now)
        day_start = equity
        curve.append({"date": dates[index], "equity": round(equity, 2)})
    last_marks = {symbol: bars[-1].close for symbol, bars in books.items()}
    values = [settings.starting_cash, *[float(row["equity"]) for row in curve]]
    return CycleResult(
        mode=settings.mode,
        data_label=data_label,
        scout=notes,
        latest_scout=rank(books, "latest"),
        screens=screens,
        skipped=skipped,
        admissions={symbol: item.name for symbol, item in sorted(chosen.items())},
        starting_cash=settings.starting_cash,
        ending_equity=broker.equity(last_marks),
        max_drawdown=max_drawdown(values),
        fills=list(broker.fills),
        halted=halted,
        halt_notes=_unique(halt_notes),
        risk_notes=_unique(risk_notes),
        ending_weights=broker.weights(last_marks),
        equity_curve=curve,
        window_start=dates[cut],
        window_end=dates[-1],
    )


def empty_ledger(settings: Settings) -> dict:
    return {
        "mode": "paper",
        "cash": settings.starting_cash,
        "positions": {},
        "fills": [],
        "peak_equity": settings.starting_cash,
        "day_start_equity": settings.starting_cash,
        "halted": bool(settings.kill_switch),
        "last_processed_date": None,
    }


def normalize_ledger(ledger: dict | None, settings: Settings) -> dict:
    if not ledger:
        return empty_ledger(settings)
    if ledger.get("mode", "paper") != "paper":
        raise ConfigError("ledger mode must stay paper / 账本模式必须保持 paper")
    return {
        "mode": "paper",
        "cash": float(ledger.get("cash", settings.starting_cash)),
        "positions": {
            key: float(value) for key, value in dict(ledger.get("positions") or {}).items()
        },
        "fills": list(ledger.get("fills") or []),
        "peak_equity": float(ledger.get("peak_equity", settings.starting_cash)),
        "day_start_equity": float(ledger.get("day_start_equity", settings.starting_cash)),
        "halted": bool(ledger.get("halted", False)) or bool(settings.kill_switch),
        "last_processed_date": ledger.get("last_processed_date"),
    }


def run_step(
    books: dict[str, list[Bar]],
    settings: Settings,
    ledger: dict | None,
    *,
    rules: ScreenRules | None = None,
    data_label: str = "demo",
    strategies: Sequence[Strategy] | None = None,
) -> tuple[CycleResult, dict]:
    """Fill bars the ledger has not seen. The same date does not fill twice."""

    rules = rules or ScreenRules()
    pool = STRATEGIES if strategies is None else strategies
    dates = align_books(books)
    state = normalize_ledger(ledger, settings)
    last = state.get("last_processed_date")
    if last is None:
        pending = [len(dates) - 1]
    else:
        pending = [index for index, day in enumerate(dates) if day > last]
    if not pending or pending == [0]:
        if last is not None and last not in dates:
            raise DataError("ledger date is not in the bar files / 账本日期不在行情文件里")
        return _unchanged(books, settings, state, data_label), state

    broker = PaperBroker(cash=float(state["cash"]), mode="paper")
    broker.positions = dict(state["positions"])
    halted = bool(state["halted"])
    peak = float(state["peak_equity"])
    if pending[0] > 0:
        previous_marks = {
            symbol: books[symbol][pending[0] - 1].close for symbol in books
        }
        day_start = broker.equity(previous_marks)
    else:
        day_start = float(state["day_start_equity"])
    new_fills: list[Fill] = []
    risk_notes: list[Reason] = []
    halt_notes: list[Reason] = []
    curve: list[dict[str, float | str]] = []
    notes: list[ScoutNote] = []
    screens: list[Screen] = []
    skipped: list[str] = []
    chosen: dict[str, Strategy] = {}
    if settings.kill_switch:
        halt_notes.append(review_targets([], settings).notes[0])
    start_equity = day_start
    for index in pending:
        if index == 0:
            continue
        notes, screens, skipped, chosen = select(books, rules, index, pool)
        if halted or settings.kill_switch:
            chosen = {}
        before = len(broker.fills)
        halted, peak, equity, notes_now, halt_now = _apply_day(
            broker,
            books,
            index,
            chosen,
            settings,
            halted=halted,
            peak=peak,
            day_start=day_start,
        )
        new_fills.extend(broker.fills[before:])
        risk_notes.extend(notes_now)
        halt_notes.extend(halt_now)
        day_start = equity
        curve.append({"date": dates[index], "equity": round(equity, 2)})
        state["last_processed_date"] = dates[index]

    last_date = state["last_processed_date"]
    last_index = dates.index(last_date)
    last_marks = {symbol: books[symbol][last_index].close for symbol in books}
    state.update(
        {
            "mode": "paper",
            "cash": round(broker.cash, 8),
            "positions": {key: round(value, 8) for key, value in broker.positions.items()},
            "peak_equity": peak,
            "day_start_equity": day_start,
            "halted": halted,
            "fills": list(state.get("fills") or []) + [fill.as_dict() for fill in new_fills],
        }
    )
    result = CycleResult(
        mode="paper",
        data_label=data_label,
        scout=notes,
        latest_scout=rank(books, "latest"),
        screens=screens,
        skipped=skipped,
        admissions={symbol: item.name for symbol, item in sorted(chosen.items())},
        starting_cash=settings.starting_cash,
        ending_equity=broker.equity(last_marks),
        max_drawdown=max_drawdown([start_equity, *[float(row["equity"]) for row in curve]]),
        fills=new_fills,
        halted=halted,
        halt_notes=_unique(halt_notes),
        risk_notes=_unique(risk_notes),
        ending_weights=broker.weights(last_marks),
        equity_curve=curve,
        window_start=dates[pending[0]],
        window_end=last_date or "",
        unchanged=False,
    )
    return result, state


def _unchanged(books, settings, state, data_label) -> CycleResult:
    dates = align_books(books)
    last = state.get("last_processed_date") or dates[-1]
    index = dates.index(last)
    marks = {symbol: books[symbol][index].close for symbol in books}
    broker = PaperBroker(cash=float(state["cash"]), mode="paper")
    broker.positions = dict(state.get("positions") or {})
    return CycleResult(
        mode="paper",
        data_label=data_label,
        scout=[],
        latest_scout=rank(books, "latest"),
        screens=[],
        skipped=[],
        admissions={},
        starting_cash=settings.starting_cash,
        ending_equity=broker.equity(marks),
        max_drawdown=0.0,
        fills=[],
        halted=bool(state.get("halted")),
        halt_notes=[],
        risk_notes=[],
        ending_weights=broker.weights(marks),
        window_start=last,
        window_end=last,
        unchanged=True,
    )
