"""Cajas tipo Leitner (1 a 5) y fechas de repaso."""
from dataclasses import dataclass
from datetime import date, timedelta

INTERVAL_DAYS = {1: 0, 2: 1, 3: 3, 4: 7, 5: 21}
FAST_MS = 3000


@dataclass(frozen=True)
class Box:
    box: int = 1
    next_review: date | None = None  # None = hecho nuevo (vencido)


def apply(state: Box, correct: bool, time_ms: int, day: date) -> Box:
    if not correct:
        box = 1
    elif time_ms < FAST_MS:
        box = min(state.box + 1, 5)
    else:
        box = state.box
    return Box(box, day + timedelta(days=INTERVAL_DAYS[box]))


def is_due(state: Box, today: date) -> bool:
    return state.next_review is None or state.next_review <= today


def days_overdue(state: Box, today: date) -> int:
    if state.next_review is None:
        return 0
    return max(0, (today - state.next_review).days)
