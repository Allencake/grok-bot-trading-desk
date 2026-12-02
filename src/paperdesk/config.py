"""Limits for the paper desk. Live mode is rejected on purpose."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from paperdesk.errors import ConfigError

DEFAULTS = {
    "TRADING_MODE": "paper",
    "PAPER_STARTING_CASH": "100000",
    "PAPER_SLIPPAGE_BPS": "5",
    "MAX_SYMBOL_WEIGHT": "0.25",
    "MAX_GROSS_EXPOSURE": "1.0",
    "MAX_DAILY_LOSS_PCT": "0.03",
    "MAX_DRAWDOWN_PCT": "0.15",
    "KILL_SWITCH": "false",
    "ALLOW_SHORT": "false",
    "DATA_DIR": "data/demo",
}


@dataclass(frozen=True)
class Settings:
    mode: str
    starting_cash: float
    slippage_bps: float
    max_symbol_weight: float
    max_gross_exposure: float
    max_daily_loss_pct: float
    max_drawdown_pct: float
    kill_switch: bool
    allow_short: bool
    data_dir: str

    @property
    def deployable_gross(self) -> float:
        """Leave a little cash so simulated slippage cannot borrow."""

        return min(self.max_gross_exposure, 0.98)


def parse_dotenv(text: str) -> dict[str, str]:
    found: dict[str, str] = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        found[key.strip()] = value.strip()
    return found


def _as_bool(value: str, key: str) -> bool:
    token = value.strip().lower()
    if token in {"1", "true", "yes", "on"}:
        return True
    if token in {"0", "false", "no", "off"}:
        return False
    raise ConfigError(f"{key} must be true or false, got {value!r}")


def _as_float(value: str, key: str) -> float:
    try:
        return float(value)
    except ValueError as exc:
        raise ConfigError(f"{key} must be a number, got {value!r}") from exc


def _check_fraction(value: float, key: str) -> None:
    if value < 0 or value > 1:
        raise ConfigError(f"{key} must be between 0 and 1")


def load_settings(
    env: dict[str, str] | None = None,
    dotenv: Path | None = None,
) -> Settings:
    merged = dict(DEFAULTS)
    if dotenv is not None and dotenv.is_file():
        merged.update(parse_dotenv(dotenv.read_text(encoding="utf-8")))
    overlay = os.environ if env is None else env
    for key, value in overlay.items():
        if key in DEFAULTS and value is not None:
            merged[key] = str(value)

    mode = merged["TRADING_MODE"].strip().lower()
    if mode != "paper":
        raise ConfigError(
            "TRADING_MODE 只能是 paper。本程序没有实盘下单通道，"
            "不会读取交易所密钥，也不会发送订单。"
            " / TRADING_MODE must be paper. This program has no live order path."
        )

    settings = Settings(
        mode=mode,
        starting_cash=_as_float(merged["PAPER_STARTING_CASH"], "PAPER_STARTING_CASH"),
        slippage_bps=_as_float(merged["PAPER_SLIPPAGE_BPS"], "PAPER_SLIPPAGE_BPS"),
        max_symbol_weight=_as_float(merged["MAX_SYMBOL_WEIGHT"], "MAX_SYMBOL_WEIGHT"),
        max_gross_exposure=_as_float(merged["MAX_GROSS_EXPOSURE"], "MAX_GROSS_EXPOSURE"),
        max_daily_loss_pct=_as_float(merged["MAX_DAILY_LOSS_PCT"], "MAX_DAILY_LOSS_PCT"),
        max_drawdown_pct=_as_float(merged["MAX_DRAWDOWN_PCT"], "MAX_DRAWDOWN_PCT"),
        kill_switch=_as_bool(merged["KILL_SWITCH"], "KILL_SWITCH"),
        allow_short=_as_bool(merged["ALLOW_SHORT"], "ALLOW_SHORT"),
        data_dir=merged["DATA_DIR"].strip() or "data/demo",
    )
    if settings.starting_cash <= 0:
        raise ConfigError("PAPER_STARTING_CASH must be positive")
    if settings.slippage_bps < 0:
        raise ConfigError("PAPER_SLIPPAGE_BPS cannot be negative")
    for key, value in (
        ("MAX_SYMBOL_WEIGHT", settings.max_symbol_weight),
        ("MAX_GROSS_EXPOSURE", settings.max_gross_exposure),
        ("MAX_DAILY_LOSS_PCT", settings.max_daily_loss_pct),
        ("MAX_DRAWDOWN_PCT", settings.max_drawdown_pct),
    ):
        _check_fraction(value, key)
    return settings
