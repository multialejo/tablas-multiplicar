"""Selección de la siguiente pregunta (refuerzo / en proceso / dominados)."""
import random
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date

from . import leitner
from .facts import Fact
from .status import GREEN, RED, YELLOW

REFUERZO, PROCESO, DOMINADOS = "refuerzo", "proceso", "dominados"
GROUP_ORDER = [REFUERZO, PROCESO, DOMINADOS]
GROUP_PROB = {REFUERZO: 0.6, PROCESO: 0.3, DOMINADOS: 0.1}
REAPPEAR_AFTER = 3
MAX_OVERDUE = 7


@dataclass(frozen=True)
class FactInfo:
    fact: Fact
    status: str
    box: leitner.Box
    errors: int  # errores en los últimos 10


def is_new(info: FactInfo) -> bool:
    """Sin intentos en sesiones completadas (aún sin caja)."""
    return info.box.next_review is None


def group_of(info: FactInfo, today: date) -> str:
    if leitner.is_due(info.box, today) or info.status == RED:
        return REFUERZO
    if info.status == YELLOW:
        return PROCESO
    if info.status == GREEN:
        return DOMINADOS
    return REFUERZO  # gris no vencido: aún sin datos suficientes


def weight(info: FactInfo, today: date) -> int:
    return 1 + 2 * info.errors + min(leitner.days_overdue(info.box, today), MAX_OVERDUE)


def pending_reappearance(history: Sequence[tuple[Fact, bool]]) -> Fact | None:
    """Hecho fallado que toca repetir ahora (3 preguntas después, una vez por sesión)."""
    pos = len(history)
    scheduled: set[Fact] = set()
    pending: list[tuple[int, Fact]] = []  # (posición objetivo, hecho)
    for i, (fact, correct) in enumerate(history):
        # Si reaparece (forzado o no) después del fallo, la reaparición queda cumplida.
        pending = [(p, f) for p, f in pending if f != fact]
        if not correct and fact not in scheduled:
            scheduled.add(fact)
            pending.append((i + REAPPEAR_AFTER, fact))
    last = history[-1][0] if history else None
    for target, fact in sorted(pending):
        if target <= pos and fact != last:
            return fact
    return None


def next_fact(
    infos: Sequence[FactInfo],
    history: Sequence[tuple[Fact, bool]],
    today: date,
    rng: random.Random,
) -> Fact:
    """infos: estado previo a la sesión de los hechos elegibles. history: intentos de la sesión."""
    forced = pending_reappearance(history)
    if forced is not None:
        return forced

    if not history:  # al menos un hecho nuevo por sesión: la primera pregunta
        new = [i for i in infos if is_new(i)]
        if new:
            return rng.choice(new).fact

    last = history[-1][0] if history else None
    fact = draw([i for i in infos if i.fact != last], today, rng)
    # Solo queda el último hecho (no debería ocurrir: cada tabla aporta 10 hechos).
    return fact if fact is not None else infos[0].fact


def draw(infos: Sequence[FactInfo], today: date, rng: random.Random) -> Fact | None:
    """Sorteo por grupos (refuerzo 60 % / en proceso 30 % / dominados 10 %) y peso dentro del grupo."""
    groups: dict[str, list[FactInfo]] = {g: [] for g in GROUP_ORDER}
    for info in infos:
        groups[group_of(info, today)].append(info)
    drawn = rng.choices(GROUP_ORDER, weights=[GROUP_PROB[g] for g in GROUP_ORDER])[0]
    start = GROUP_ORDER.index(drawn)
    for k in range(len(GROUP_ORDER)):
        members = groups[GROUP_ORDER[(start + k) % len(GROUP_ORDER)]]
        if members:
            return rng.choices(members, weights=[weight(m, today) for m in members])[0].fact
    return None


def shown_order(fact: Fact, rng: random.Random) -> tuple[int, int]:
    a, b = fact
    return (a, b) if rng.random() < 0.5 else (b, a)
