"""Cartas de Verdadero o Falso: cerca de la mitad verdaderas; las falsas usan un distractor de Trivia."""
import random

from . import trivia

P_TRUE = 0.5


def claim(a: int, b: int, rng: random.Random) -> int:
    """Producto que muestra la carta: el correcto o un producto vecino (p. ej. 7 × 3 = 24)."""
    correct = a * b
    if rng.random() < P_TRUE:
        return correct
    return rng.choice([o for o in trivia.options(a, b, rng) if o != correct])


def is_correct(a: int, b: int, shown: int, verdict: bool) -> bool:
    """Acierta si juzga bien la carta."""
    return verdict == (shown == a * b)
