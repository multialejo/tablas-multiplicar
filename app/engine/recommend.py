"""Tablas recomendadas: las 4 más débiles."""
from collections.abc import Mapping

from .facts import Fact, TABLES, facts_of_table
from .status import GRAY, GREEN, RED, YELLOW

DEFAULT = [2, 3, 6, 7]
MIN_ATTEMPTS = 20
WEAKNESS = {RED: 3, YELLOW: 2, GRAY: 1, GREEN: 0}


def recommended(statuses: Mapping[Fact, str], completed_attempts: int) -> list[int]:
    if completed_attempts < MIN_ATTEMPTS:
        return list(DEFAULT)
    score = {t: sum(WEAKNESS[statuses.get(f, GRAY)] for f in facts_of_table(t)) for t in TABLES}
    top = sorted(TABLES, key=lambda t: (-score[t], t))[:4]
    return sorted(top)
