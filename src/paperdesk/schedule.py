"""Wall-clock roster. This does not place orders; it only says who is due."""

from __future__ import annotations

from datetime import datetime, timedelta

TASKS: tuple[str, ...] = (
    "scout",
    "research",
    "validate",
    "portfolio",
    "risk",
    "execute",
)

CADENCE: dict[str, timedelta] = {
    "scout": timedelta(hours=1),
    "research": timedelta(hours=24),
    "validate": timedelta(hours=6),
    "portfolio": timedelta(minutes=15),
    "risk": timedelta(minutes=15),
    "execute": timedelta(minutes=15),
}


def fresh_state() -> dict:
    return {
        "mode": "paper",
        "last_runs": {name: None for name in TASKS},
        "last_briefing_slot": None,
    }


def briefing_slot(now: datetime) -> str:
    """Two slots: 08:00 and 20:00 on the computer that runs the desk."""

    if now.hour >= 20:
        day = now.date()
        hour = 20
    elif now.hour >= 8:
        day = now.date()
        hour = 8
    else:
        day = now.date() - timedelta(days=1)
        hour = 20
    return f"{day.isoformat()}T{hour:02d}"


def _parse(value: str | None) -> datetime | None:
    if not value:
        return None
    return datetime.fromisoformat(value)


def due_report(
    state: dict,
    now: datetime,
) -> dict:
    due: list[str] = []
    waiting: list[dict[str, int | str]] = []
    last_runs = state.get("last_runs") or {}
    for name in TASKS:
        last = _parse(last_runs.get(name))
        cadence = CADENCE[name]
        if last is None or now - last >= cadence:
            due.append(name)
        else:
            remaining = int((last + cadence - now).total_seconds())
            waiting.append({"task": name, "next_in_seconds": max(0, remaining)})
    slot = briefing_slot(now)
    return {
        "mode": "paper",
        "now": now.isoformat(timespec="minutes"),
        "due": due,
        "waiting": waiting,
        "briefing_due": state.get("last_briefing_slot") != slot,
        "briefing_slot": slot,
    }


def stamp(state: dict, report: dict, now: datetime) -> dict:
    updated = {
        "mode": "paper",
        "last_runs": dict(state.get("last_runs") or {name: None for name in TASKS}),
        "last_briefing_slot": state.get("last_briefing_slot"),
    }
    stamped = now.isoformat(timespec="minutes")
    for name in report["due"]:
        updated["last_runs"][name] = stamped
    if report["briefing_due"]:
        updated["last_briefing_slot"] = report["briefing_slot"]
    return updated
