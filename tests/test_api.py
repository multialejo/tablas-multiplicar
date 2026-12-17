import random
from datetime import datetime, timedelta

import pytest
from fastapi.testclient import TestClient

from app import db
from app.clock import FixedClock
from app.main import create_app
from app.repo import Store

START = datetime(2026, 12, 17, 18, 0)  # jueves


@pytest.fixture
def env(tmp_path):
    clock = FixedClock(START)
    path = tmp_path / "t.db"
    client = TestClient(create_app(path, clock, random.Random(42)))
    return client, clock, path


def play(client, game="trivia", right=True, ms=1500, timeout_at=()):
    """Juega una sesión completa. Devuelve (id, preguntas, respuestas de attempt)."""
    s = client.post("/api/sessions", json={"game": game}).json()
    qs, res = [], []
    for i in range(s["n"]):
        q = client.get(f"/api/sessions/{s['id']}/next").json()
        qs.append(q)
        ok = right(q) if callable(right) else right
        answer = None if i in timeout_at else (q["a"] * q["b"] if ok else q["a"] * q["b"] + 1)
        r = client.post(f"/api/sessions/{s['id']}/attempts",
                        json={"a": q["a"], "b": q["b"], "answer": answer, "time_ms": ms}).json()
        res.append(r)
    return s, qs, res


def test_defaults_and_settings(env):
    client, *_ = env
    s = client.get("/api/settings").json()
    assert s["tables_mode"] == "recommended" and s["recommended"] == [2, 3, 6, 7]
    assert s["questions_per_game"] == 12
    assert client.put("/api/settings", json={"tables_mode": "manual", "tables_manual": [],
                                             "questions_per_game": 12}).status_code == 422
    assert client.put("/api/settings", json={"tables_mode": "all", "tables_manual": [],
                                             "questions_per_game": 31}).status_code == 422
    r = client.put("/api/settings", json={"tables_mode": "manual", "tables_manual": [9, 7, 7],
                                          "questions_per_game": 5}).json()
    assert r["tables_manual"] == [7, 9] and r["questions_per_game"] == 5
    assert client.get("/api/games").json() == [{"id": "trivia", "name": "Trivia"}]


def test_question_shape(env):
    client, *_ = env
    s = client.post("/api/sessions", json={"game": "trivia"}).json()
    assert s["tables"] == [2, 3, 6, 7] and s["n"] == 12
    q = client.get(f"/api/sessions/{s['id']}/next").json()
    assert q["a"] * q["b"] in q["options"] and len(q["options"]) == 4
    assert {q["a"], q["b"]} & {2, 3, 6, 7}
    assert q["index"] == 1 and q["n"] == 12
    assert client.post("/api/sessions", json={"game": "bingo"}).status_code == 404


def test_full_session_summary_and_streak(env):
    client, *_ = env
    assert client.get("/api/home").json() == {"streak": 0}
    assert client.get("/api/progress").json()["has_data"] is False
    s, qs, res = play(client, right=lambda q: q["index"] > 2)  # 2 fallos
    assert res[-1]["done"] is True
    sid = s["id"]
    assert client.get(f"/api/sessions/{sid}/next").status_code == 409
    summ = client.post(f"/api/sessions/{sid}/complete", json={"active_ms": 161000}).json()
    assert summ["correct"] == 10 and summ["total"] == 12 and summ["stars"] == 2
    assert summ["duration_ms"] == 161000 and summ["mean_ms"] == 1500
    assert client.post(f"/api/sessions/{sid}/complete", json={"active_ms": 1}).status_code == 409
    assert client.get("/api/home").json() == {"streak": 1}
    p = client.get("/api/progress").json()
    assert p["has_data"] and p["week_ops"] == 12 and p["week_days"] == 1
    assert p["week"][3]["ops"] == 12  # jueves
    assert len(p["facts"]) == 55


def test_failed_fact_reappears(env):
    client, *_ = env
    s = client.post("/api/sessions", json={"game": "trivia"}).json()
    shown = []
    for i in range(6):
        q = client.get(f"/api/sessions/{s['id']}/next").json()
        f = tuple(sorted((q["a"], q["b"])))
        shown.append(f)
        wrong = i == 0
        client.post(f"/api/sessions/{s['id']}/attempts",
                    json={"a": q["a"], "b": q["b"], "answer": 0 if wrong else q["a"] * q["b"], "time_ms": 1000})
    assert shown[3] == shown[0]


def test_timeout_recorded_as_wrong(env):
    client, _, path = env
    s, _, res = play(client, timeout_at={0})
    assert res[0]["correct"] is False
    summ = client.post(f"/api/sessions/{s['id']}/complete", json={"active_ms": 1}).json()
    assert summ["mean_ms"] == 1500  # el fallo por tiempo no cuenta en la media
    conn = db.connect(path)
    row = conn.execute("SELECT answer, time_ms, correct FROM attempts ORDER BY id LIMIT 1").fetchone()
    assert tuple(row) == (None, 10000, 0)


def test_discarded_session_does_not_count(env):
    client, _, path = env
    s = client.post("/api/sessions", json={"game": "trivia"}).json()
    q = client.get(f"/api/sessions/{s['id']}/next").json()
    client.post(f"/api/sessions/{s['id']}/attempts", json={"a": q["a"], "b": q["b"], "answer": 0, "time_ms": 900})
    assert client.post(f"/api/sessions/{s['id']}/complete", json={"active_ms": 1}).status_code == 409
    assert client.post(f"/api/sessions/{s['id']}/discard").status_code == 204
    assert client.post(f"/api/sessions/{s['id']}/discard").status_code == 409
    assert client.get("/api/home").json()["streak"] == 0
    assert client.get("/api/progress").json()["week_ops"] == 0
    conn = db.connect(path)
    assert conn.execute("SELECT COUNT(*) FROM attempts").fetchone()[0] == 1  # se guarda igual
    assert conn.execute("SELECT COUNT(*) FROM fact_state").fetchone()[0] == 0


def test_attempt_validation(env):
    client, *_ = env
    s = client.post("/api/sessions", json={"game": "trivia"}).json()
    r = client.post(f"/api/sessions/{s['id']}/attempts", json={"a": 9, "b": 9, "answer": 81, "time_ms": 1})
    assert r.status_code == 409  # 9×9 no está en 2, 3, 6, 7
    assert client.get("/api/sessions/999/next").status_code == 404


def test_streak_over_days_and_rebuild(env):
    client, clock, path = env
    for day in range(3):
        clock.at = START + timedelta(days=day)
        s, *_ = play(client, ms=1000 + 1000 * day)
        client.post(f"/api/sessions/{s['id']}/complete", json={"active_ms": 1})
    assert client.get("/api/home").json()["streak"] == 3
    clock.at = START + timedelta(days=3)  # hoy sin jugar: se mantiene
    assert client.get("/api/home").json()["streak"] == 3
    clock.at = START + timedelta(days=5)
    assert client.get("/api/home").json()["streak"] == 0
    store = Store(db.connect(path), clock, random.Random())
    assert store.rebuild_fact_state() == store.boxes()


def test_improved_and_recommended(env):
    client, clock, _ = env
    client.put("/api/settings", json={"tables_mode": "manual", "tables_manual": [1],
                                      "questions_per_game": 30})
    # 1ª sesión lenta y con errores; 2ª perfecta y rápida
    s, *_ = play(client, right=lambda q: q["index"] % 3 != 0, ms=4000)
    client.post(f"/api/sessions/{s['id']}/complete", json={"active_ms": 1})
    clock.at = START + timedelta(days=1)
    s, *_ = play(client, right=True, ms=800)
    summ = client.post(f"/api/sessions/{s['id']}/complete", json={"active_ms": 1}).json()
    assert summ["stars"] == 3
    order = {"rojo": 0, "amarillo": 1, "verde": 2}
    assert all(order[x["after"]] > order[x["before"]] for x in summ["improved"])
    # ≥ 20 intentos: las recomendadas dejan de ser las fijas
    assert client.get("/api/settings").json()["recommended"] != [2, 3, 6, 7]
