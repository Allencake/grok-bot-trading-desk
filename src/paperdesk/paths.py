from __future__ import annotations

import os
from pathlib import Path


def find_root() -> Path:
    override = os.environ.get("PAPERDESK_ROOT")
    if override:
        return Path(override).resolve()
    here = Path(__file__).resolve()
    for candidate in here.parents:
        if (candidate / "bots").is_dir() and (candidate / "src" / "paperdesk").is_dir():
            return candidate
    raise FileNotFoundError("cannot locate the paperdesk repo root")
