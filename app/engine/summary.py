"""Resumen de sesión."""
from collections.abc import Mapping, Sequence

from .facts import Fact
from .status import GRAY, RANK, RED


def stars(correct: int, total: int) -> int:
    pct = correct / total if total else 0
    if pct >= 0.9:
        return 3
    if pct >= 0.7:
        return 2
    return 1


def mean_ms(attempts: Sequence[tuple[int | None, int]]) -> int | None:
    """attempts: (respuesta, tiempo_ms). Los fallos por tiempo (respuesta None) no cuentan."""
    times = [ms for ans, ms in attempts if ans is not None]
    return round(sum(times) / len(times)) if times else None


def changes(before: Mapping[Fact, str], after: Mapping[Fact, str]):
    """Devuelve (mejoraron, por_reforzar), ordenados de peor a mejor."""
    improved = [
        {"fact": f, "before": before[f], "after": after[f]}
        for f in after
        if before[f] != GRAY and after[f] != GRAY and RANK[after[f]] > RANK[before[f]]
    ]
    improved.sort(key=lambda x: (RANK[x["after"]], RANK[x["before"]], x["fact"]))
    reinforce = [{"fact": f, "before": before[f], "after": RED} for f in after if after[f] == RED]
    reinforce.sort(key=lambda x: x["fact"])
    return improved, reinforce
