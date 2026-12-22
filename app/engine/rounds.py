"""Rondas de los juegos con tablero: varias preguntas elegidas a la vez con el mismo motor.

La primera pregunta de la ronda sale de selector.next_fact (reaparición de fallos, hecho nuevo
al empezar la sesión, grupos y pesos); las demás, del mismo sorteo por grupos con las
restricciones del tablero. Cada hueco o pareja es una pregunta normal (cuenta en las N).
"""
import random
from collections.abc import Collection, Sequence
from datetime import date

from . import selector
from .facts import Fact, facts_of_table
from .selector import FactInfo

TABLE_HOLES = (3, 4)
BOARD_PAIRS = 6


def _fill(first: Fact, pool: Sequence[FactInfo], size: int, today: date, rng: random.Random,
          ok=lambda f, picked: True) -> list[Fact]:
    picked = [first]
    while len(picked) < size:
        candidates = [i for i in pool if i.fact not in picked and ok(i.fact, picked)]
        fact = selector.draw(candidates, today, rng)
        if fact is None:
            break
        picked.append(fact)
    return picked


def table_round(infos: Sequence[FactInfo], history: Sequence[tuple[Fact, bool]], tables: Collection[int],
                remaining: int, today: date, rng: random.Random) -> tuple[int, list[int]]:
    """Completar la tabla: (tabla, multiplicadores de los 3–4 huecos, en orden)."""
    first = selector.next_fact(infos, history, today, rng)
    table = rng.choice([t for t in dict.fromkeys(first) if t in tables])
    in_table = set(facts_of_table(table))
    size = min(remaining, rng.choice(TABLE_HOLES))
    facts = _fill(first, [i for i in infos if i.fact in in_table], size, today, rng)
    other = lambda f: f[1] if f[0] == table else f[0]
    return table, sorted(other(f) for f in facts)


def board_round(infos: Sequence[FactInfo], history: Sequence[tuple[Fact, bool]],
                remaining: int, today: date, rng: random.Random) -> list[Fact]:
    """Relación: hasta 6 hechos sin productos repetidos (nunca 3 × 4 y 2 × 6 juntos)."""
    first = selector.next_fact(infos, history, today, rng)
    size = min(remaining, BOARD_PAIRS)
    distinct = lambda f, picked: f[0] * f[1] not in {a * b for a, b in picked}
    return _fill(first, infos, size, today, rng, distinct)
