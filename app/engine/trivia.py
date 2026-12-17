"""Opciones de Trivia: correcto + 3 distractores vecinos."""
import random


def options(a: int, b: int, rng: random.Random) -> list[int]:
    correct = a * b
    neighbors: list[int] = []
    for v in ((a - 1) * b, (a + 1) * b, a * (b - 1), a * (b + 1)):
        if 1 <= v <= 100 and v != correct and v not in neighbors:
            neighbors.append(v)
    rng.shuffle(neighbors)
    distractors = neighbors[:3]
    for d in (1, -1, 2, -2, 10, -10):
        if len(distractors) == 3:
            break
        v = correct + d
        if 1 <= v <= 100 and v not in distractors and v != correct:
            distractors.append(v)
    opts = [correct, *distractors]
    rng.shuffle(opts)
    return opts
