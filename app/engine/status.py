"""Semáforo por hecho, sobre los últimos 10 intentos de sesiones completadas."""
from collections.abc import Sequence
from statistics import median

GRAY, RED, YELLOW, GREEN = "gris", "rojo", "amarillo", "verde"
# Orden para "subió" / "peor a mejor". Gris (sin datos) es el punto de partida: salir de gris cuenta como mejora.
RANK = {RED: 0, YELLOW: 1, GREEN: 2, GRAY: -1}

WINDOW = 10
MIN_ATTEMPTS = 2
FAST_MS = 3000


def status(recent: Sequence[tuple[bool, int]]) -> str:
    """recent: (correcto, tiempo_ms) de los últimos intentos, en orden cronológico."""
    last = list(recent)[-WINDOW:]
    if len(last) < MIN_ATTEMPTS:
        return GRAY
    acc = sum(1 for ok, _ in last if ok) / len(last)
    if acc > 0.9 and median(ms for _, ms in last) < FAST_MS:
        return GREEN
    if acc < 0.7:
        return RED
    return YELLOW


def errors(recent: Sequence[tuple[bool, int]]) -> int:
    return sum(1 for ok, _ in list(recent)[-WINDOW:] if not ok)
