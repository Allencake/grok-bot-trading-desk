"""Command line for the paper desk. There is no live-order command."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

from paperdesk import __version__
from paperdesk.bars import load_dir, write_demo
from paperdesk.briefing import render_briefing
from paperdesk.config import load_settings
from paperdesk.cycle import run_demo, run_step
from paperdesk.errors import ConfigError, DataError, DeskError
from paperdesk.paths import find_root
from paperdesk.schedule import due_report, fresh_state, stamp

ABOUT = """label: demo / 演示 / sample
These CSV files are synthetic daily bars written by `python -m paperdesk write-demo`.
它们是合成日线，不是交易所行情，不是实盘记录，也不是交易建议。
Do not treat the path as a forecast or as a track record.
"""


def main(argv: list[str] | None = None) -> int:
    parser = _parser()
    args = parser.parse_args(argv)
    try:
        return args.handler(args)
    except (ConfigError, DataError, DeskError) as exc:
        print(str(exc), file=sys.stderr)
        return 2


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="paperdesk",
        description="Paper-only research desk. Refuses any mode other than paper.",
    )
    parser.add_argument("--env-file", default=None, help="optional dotenv path")
    parser.add_argument("--version", action="version", version=f"paperdesk {__version__}")
    commands = parser.add_subparsers(dest="command", required=True)

    demo = commands.add_parser("demo", help="freeze a pre-holdout selection and replay it on paper")
    demo.add_argument("--data", default=None, help="directory of csv bars")
    demo.add_argument("--out", default=None, help="where to write briefing.md and cycle.json")
    demo.set_defaults(handler=_demo)

    step = commands.add_parser("step", help="paper-fill only bars the ledger has not processed")
    step.add_argument("--data", default=None)
    step.add_argument("--ledger", default=None)
    step.add_argument("--out", default=None, help="directory for step.json")
    step.set_defaults(handler=_step)

    tick = commands.add_parser("tick", help="report which roles are due on the wall clock")
    tick.add_argument("--state", default=None)
    tick.add_argument("--now", default=None, help="ISO datetime, used for catch-up and tests")
    tick.add_argument("--commit", action="store_true", help="stamp the due roles as run")
    tick.set_defaults(handler=_tick)

    limits = commands.add_parser("limits", help="print the active paper limits")
    limits.set_defaults(handler=_limits)

    write = commands.add_parser("write-demo", help="rewrite the synthetic demo csv files")
    write.add_argument("--out", default=None)
    write.set_defaults(handler=_write_demo)

    reset = commands.add_parser("reset", help="delete the paper ledger and the roster state")
    reset.add_argument("--ledger", default=None)
    reset.add_argument("--state", default=None)
    reset.set_defaults(handler=_reset)
    return parser


def _root() -> Path:
    return find_root()


def _settings(args):
    root = _root()
    if args.env_file:
        dotenv = Path(args.env_file)
    else:
        candidate = root / ".env"
        dotenv = candidate if candidate.is_file() else None
    return load_settings(dotenv=dotenv), root


def _data_dir(args, settings, root: Path) -> Path:
    if args.data:
        return Path(args.data)
    configured = Path(settings.data_dir)
    if not configured.is_absolute():
        configured = root / configured
    return configured


def _label(path: Path) -> str:
    return "demo" if path.name == "demo" else "local-csv"


def _dump(path: Path, payload) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(payload, str):
        path.write_text(payload, encoding="utf-8")
    else:
        path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _demo(args) -> int:
    settings, root = _settings(args)
    data = _data_dir(args, settings, root)
    books = load_dir(data)
    result = run_demo(books, settings, data_label=_label(data))
    briefing = render_briefing(result)
    out = Path(args.out) if args.out else root / "var"
    _dump(out / "briefing.md", briefing)
    _dump(out / "cycle.json", result.to_dict())
    print(briefing)
    print(f"wrote {out / 'briefing.md'}")
    return 0


def _step(args) -> int:
    settings, root = _settings(args)
    data = _data_dir(args, settings, root)
    books = load_dir(data)
    ledger_path = Path(args.ledger) if args.ledger else root / "var" / "ledger.json"
    ledger = None
    if ledger_path.is_file():
        ledger = json.loads(ledger_path.read_text(encoding="utf-8"))
    result, state = run_step(books, settings, ledger, data_label=_label(data))
    _dump(ledger_path, state)
    out = Path(args.out) if args.out else ledger_path.parent
    _dump(out / "step.json", result.to_dict())
    briefing = render_briefing(result)
    _dump(out / "step.md", briefing)
    print(briefing)
    print(f"wrote {ledger_path}")
    return 0


def _tick(args) -> int:
    settings, root = _settings(args)
    del settings
    state_path = Path(args.state) if args.state else root / "var" / "roster.json"
    if state_path.is_file():
        state = json.loads(state_path.read_text(encoding="utf-8"))
    else:
        state = fresh_state()
    if state.get("mode", "paper") != "paper":
        raise ConfigError("roster mode must stay paper")
    now = datetime.fromisoformat(args.now) if args.now else datetime.now()
    report = due_report(state, now)
    if args.commit:
        state = stamp(state, report, now)
        _dump(state_path, state)
        report["committed"] = True
    else:
        report["committed"] = False
    text = json.dumps(report, ensure_ascii=False, indent=2)
    print(text)
    print("mode: paper")
    if report["due"] or report["briefing_due"]:
        print("有角色到期。请只打开对应的职责书，并用 paperdesk demo 或 step 取得数字。")
        print("Roles are due. Open only those briefs and take numbers from paperdesk demo or step.")
    else:
        print("没有到期的角色。")
        print("No role is due.")
    return 0


def _limits(args) -> int:
    settings, _root_path = _settings(args)
    payload = {
        "mode": settings.mode,
        "starting_cash": settings.starting_cash,
        "slippage_bps": settings.slippage_bps,
        "max_symbol_weight": settings.max_symbol_weight,
        "max_gross_exposure": settings.max_gross_exposure,
        "deployable_gross": settings.deployable_gross,
        "max_daily_loss_pct": settings.max_daily_loss_pct,
        "max_drawdown_pct": settings.max_drawdown_pct,
        "kill_switch": settings.kill_switch,
        "allow_short": settings.allow_short,
        "data_dir": settings.data_dir,
        "live_orders": False,
        "note_zh": "这些是纸面上限。程序没有实盘下单通道。",
        "note_en": "These are paper limits. The program has no live order path.",
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    print("mode: paper")
    return 0


def _write_demo(args) -> int:
    _settings(args)
    root = _root()
    out = Path(args.out) if args.out else root / "data" / "demo"
    written = write_demo(out)
    (out / "ABOUT.txt").write_text(ABOUT, encoding="utf-8")
    for path in written:
        print(path)
    return 0


def _reset(args) -> int:
    _settings(args)
    root = _root()
    ledger = Path(args.ledger) if args.ledger else root / "var" / "ledger.json"
    state = Path(args.state) if args.state else root / "var" / "roster.json"
    for path in (ledger, state):
        if path.is_file():
            path.unlink()
            print(f"removed {path}")
        else:
            print(f"absent {path}")
    print("mode: paper")
    print("纸面账本已清空。合成行情文件还在。")
    print("Paper ledger cleared. The synthetic bar files were left in place.")
    return 0
