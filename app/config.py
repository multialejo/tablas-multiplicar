import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = Path(os.environ.get("MULTIPLICAR_DB", ROOT / "data" / "multiplicar.db"))
STATIC_DIR = ROOT / "static"
PLAYER_ID = 1  # un solo niño; se guarda por si luego se amplía
TIME_LIMITS_S = (10, 20)  # y None = sin límite
TIME_LIMIT_DEFAULT_S = 20
MAX_ANSWER_MS = 60_000  # tope del tiempo registrado sin límite (para que la media no se dispare)
QUESTIONS_MIN, QUESTIONS_MAX, QUESTIONS_DEFAULT = 5, 30, 12
GAMES = [  # solo los disponibles, en el orden del menú
    {"id": "trivia", "name": "Trivia"},
    {"id": "vf", "name": "Verdadero o Falso"},
    {"id": "completar", "name": "Completar la tabla"},
    {"id": "memoria", "name": "Relación"},
]
