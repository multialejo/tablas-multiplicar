"""Racha e histórico semanal."""
from collections.abc import Mapping, Set
from datetime import date, timedelta


def streak(days: Set[date], today: date) -> int:
    yesterday = today - timedelta(days=1)
    if today in days:
        d = today
    elif yesterday in days:
        d = yesterday
    else:
        return 0
    n = 0
    while d in days:
        n += 1
        d -= timedelta(days=1)
    return n


def week(ops_by_day: Mapping[date, int], today: date) -> list[dict]:
    monday = today - timedelta(days=today.weekday())
    labels = "LMXJVSD"
    return [
        {"day": (monday + timedelta(days=i)).isoformat(), "label": labels[i],
         "ops": ops_by_day.get(monday + timedelta(days=i), 0)}
        for i in range(7)
    ]
