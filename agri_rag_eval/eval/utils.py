from __future__ import annotations

import datetime as dt
import statistics
from typing import Iterable


def now_ts() -> str:
    return dt.datetime.now().isoformat(timespec="seconds")


def pct(values: list[float], p: float) -> float | None:
    if not values:
        return None
    values = sorted(values)
    k = int((p / 100.0) * (len(values) - 1))
    return values[k]


def mean(values: Iterable[float]) -> float | None:
    vals = list(values)
    if not vals:
        return None
    return statistics.mean(vals)
