import random
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from . import config, db
from .api import router
from .clock import Clock


def create_app(db_path: Path = config.DB_PATH, clock: Clock | None = None,
               rng: random.Random | None = None) -> FastAPI:
    db.init(db_path)
    app = FastAPI(title="Tablas de multiplicar")
    app.state.db_path = db_path
    app.state.clock = clock or Clock()
    app.state.rng = rng or random.Random()
    app.include_router(router)
    app.mount("/", StaticFiles(directory=config.STATIC_DIR, html=True), name="static")
    return app


