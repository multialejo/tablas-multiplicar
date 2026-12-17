"""Hechos: pares no ordenados (a, b) con a <= b, tablas del 1 al 10."""
from collections.abc import Iterable

Fact = tuple[int, int]
TABLES = range(1, 11)
ALL_FACTS: list[Fact] = [(a, b) for a in TABLES for b in TABLES if a <= b]  # 55


def normalize(x: int, y: int) -> Fact:
    return (x, y) if x <= y else (y, x)


def eligible(tables: Iterable[int]) -> list[Fact]:
    """Hechos que contienen alguna de las tablas elegidas."""
    t = set(tables)
    return [f for f in ALL_FACTS if f[0] in t or f[1] in t]


def facts_of_table(t: int) -> list[Fact]:
    """Los 10 hechos de la tabla t (t×1 … t×10)."""
    return [normalize(t, k) for k in TABLES]
