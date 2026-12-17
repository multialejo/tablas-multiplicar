import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = Path(os.environ.get("MULTIPLICAR_DB", ROOT / "data" / "multiplicar.db"))
STATIC_DIR = ROOT / "static"
PLAYER_ID = 1  # un solo niño; se guarda por si luego se amplía
TIMEOUT_MS = 10_000
QUESTIONS_MIN, QUESTIONS_MAX, QUESTIONS_DEFAULT = 5, 30, 12
GAMES = [{"id": "trivia", "name": "Trivia"}]  # solo los disponibles
