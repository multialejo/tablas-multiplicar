from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field

from . import config, db
from .repo import Conflict, NotFound, Store

router = APIRouter(prefix="/api")


def get_store(request: Request):
    st = request.app.state
    conn = db.connect(st.db_path)
    try:
        yield Store(conn, st.clock, st.rng)
    finally:
        conn.close()


def guard(fn, *args):
    try:
        return fn(*args)
    except NotFound as e:
        raise HTTPException(404, str(e))
    except Conflict as e:
        raise HTTPException(409, str(e))


class SettingsIn(BaseModel):
    tables_mode: Literal["recommended", "all", "manual"]
    tables_manual: list[int] = Field(default_factory=list)
    questions_per_game: int = Field(ge=config.QUESTIONS_MIN, le=config.QUESTIONS_MAX)
    time_limit_s: Literal[10, 20] | None = config.TIME_LIMIT_DEFAULT_S  # None = sin límite
    sound: bool = True


class SessionIn(BaseModel):
    game: str


class AttemptIn(BaseModel):
    a: int = Field(ge=1, le=10)
    b: int = Field(ge=1, le=10)
    answer: int | None  # None = tiempo agotado; en V/F, 1 = Verdadero y 0 = Falso
    claim: int | None = None  # V/F: producto que mostraba la carta
    time_ms: int = Field(ge=0)


class CompleteIn(BaseModel):
    active_ms: int = Field(ge=0)


@router.get("/home")
def home(store: Store = Depends(get_store)):
    return {"streak": store.streak()}


@router.get("/settings")
def get_settings(store: Store = Depends(get_store)):
    return store.settings()


@router.put("/settings")
def put_settings(body: SettingsIn, store: Store = Depends(get_store)):
    manual = [t for t in body.tables_manual if 1 <= t <= 10]
    if body.tables_mode == "manual" and not manual:
        raise HTTPException(422, "Elige al menos una tabla")
    return store.save_settings(body.tables_mode, manual, body.questions_per_game, body.time_limit_s, body.sound)


@router.get("/games")
def games():
    return config.GAMES


@router.post("/sessions", status_code=201)
def create_session(body: SessionIn, store: Store = Depends(get_store)):
    if body.game not in {g["id"] for g in config.GAMES}:
        raise HTTPException(404, "Juego no disponible")
    return store.create_session(body.game)


@router.get("/sessions/{sid}/next")
def next_question(sid: int, store: Store = Depends(get_store)):
    return guard(store.next_question, sid)


@router.post("/sessions/{sid}/attempts")
def attempt(sid: int, body: AttemptIn, store: Store = Depends(get_store)):
    return guard(store.add_attempt, sid, body.a, body.b, body.answer, body.time_ms, body.claim)


@router.post("/sessions/{sid}/complete")
def complete(sid: int, body: CompleteIn, store: Store = Depends(get_store)):
    return guard(store.complete, sid, body.active_ms)


@router.post("/sessions/{sid}/discard", status_code=204)
def discard(sid: int, store: Store = Depends(get_store)):
    guard(store.discard, sid)


@router.get("/progress")
def progress(store: Store = Depends(get_store)):
    return store.progress()
