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
    assert r["time_limit_s"] == 20 and r["sound"] is True
    assert [g["id"] for g in client.get("/api/games").json()] == ["trivia", "vf", "completar", "memoria"]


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
    assert tuple(row) == (None, 20000, 0)  # 20 s por defecto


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
    order = {"gris": -1, "rojo": 0, "amarillo": 1, "verde": 2}
    assert all(order[x["after"]] > order[x["before"]] for x in summ["improved"])
    # ≥ 20 intentos: las recomendadas dejan de ser las fijas
    assert client.get("/api/settings").json()["recommended"] != [2, 3, 6, 7]


def test_time_limit_and_sound_settings(env):
    client, _, path = env
    base = {"tables_mode": "all", "tables_manual": [], "questions_per_game": 5}
    assert client.put("/api/settings", json={**base, "time_limit_s": 15}).status_code == 422
    r = client.put("/api/settings", json={**base, "time_limit_s": 10, "sound": False}).json()
    assert r["time_limit_s"] == 10 and r["sound"] is False
    s, _, res = play(client, timeout_at={0}, ms=99_000)
    assert s["time_limit_ms"] == 10_000
    conn = db.connect(path)
    times = [r["time_ms"] for r in conn.execute("SELECT time_ms FROM attempts ORDER BY id")]
    assert times == [10_000] * 5  # el fallo por tiempo y los demás quedan en el límite

    # Sin límite: no hay fallo por tiempo y el tiempo se acota a 60 s
    r = client.put("/api/settings", json={**base, "time_limit_s": None}).json()
    assert r["time_limit_s"] is None
    s = client.post("/api/sessions", json={"game": "trivia"}).json()
    assert s["time_limit_ms"] is None
    q = client.get(f"/api/sessions/{s['id']}/next").json()
    url = f"/api/sessions/{s['id']}/attempts"
    assert client.post(url, json={"a": q["a"], "b": q["b"], "answer": None, "time_ms": 1}).status_code == 409
    client.post(url, json={"a": q["a"], "b": q["b"], "answer": q["a"] * q["b"], "time_ms": 500_000})
    assert conn.execute("SELECT time_ms FROM attempts ORDER BY id DESC LIMIT 1").fetchone()[0] == 60_000


def test_migration_adds_new_columns(tmp_path):
    path = tmp_path / "old.db"
    conn = db.connect(path)
    conn.executescript("""
      CREATE TABLE settings (player_id INTEGER PRIMARY KEY, tables_mode TEXT NOT NULL DEFAULT 'recommended',
        tables_manual TEXT NOT NULL DEFAULT '[2,3,6,7]', questions_per_game INTEGER NOT NULL DEFAULT 12);
      CREATE TABLE sessions (id INTEGER PRIMARY KEY, player_id INTEGER NOT NULL, game TEXT NOT NULL,
        status TEXT NOT NULL, tables TEXT NOT NULL, n_questions INTEGER NOT NULL, started_at TEXT NOT NULL,
        ended_at TEXT, active_ms INTEGER);
      INSERT INTO settings (player_id, questions_per_game) VALUES (1, 7);
      INSERT INTO sessions (player_id, game, status, tables, n_questions, started_at)
        VALUES (1, 'trivia', 'completed', '[2]', 7, '2026-12-17T18:00:00');
    """)
    conn.commit(); conn.close()
    db.init(path)
    db.init(path)  # idempotente
    conn = db.connect(path)
    st = conn.execute("SELECT questions_per_game, time_limit_s, sound FROM settings").fetchone()
    assert tuple(st) == (7, 20, 1)
    assert conn.execute("SELECT time_limit_s FROM sessions").fetchone()[0] == 10


def test_vf_session(env):
    client, _, path = env
    s = client.post("/api/sessions", json={"game": "vf"}).json()
    url = f"/api/sessions/{s['id']}"
    seen_true = seen_false = 0
    for i in range(s["n"]):
        q = client.get(f"{url}/next").json()
        assert set(q) == {"a", "b", "claim", "index", "n"}
        truth = q["claim"] == q["a"] * q["b"]
        seen_true += truth; seen_false += not truth
        verdict = None if i == 0 else int(truth if i % 2 else not truth)  # 1.ª por tiempo, luego alterna
        r = client.post(f"{url}/attempts", json={"a": q["a"], "b": q["b"], "answer": verdict,
                                                 "claim": q["claim"], "time_ms": 1200}).json()
        assert r["correct"] is (verdict is not None and i % 2 == 1)
        assert r["expected"] == q["a"] * q["b"]
    assert seen_true and seen_false
    summ = client.post(f"{url}/complete", json={"active_ms": 1}).json()
    assert summ["correct"] == s["n"] // 2
    conn = db.connect(path)
    row = conn.execute("SELECT game, answer, claim FROM attempts ORDER BY id DESC LIMIT 1").fetchone()
    assert row["game"] == "vf" and row["answer"] in (0, 1) and row["claim"] is not None


def test_vf_requires_claim_and_binary_verdict(env):
    client, *_ = env
    s = client.post("/api/sessions", json={"game": "vf"}).json()
    q = client.get(f"/api/sessions/{s['id']}/next").json()
    url = f"/api/sessions/{s['id']}/attempts"
    base = {"a": q["a"], "b": q["b"], "time_ms": 900}
    assert client.post(url, json={**base, "answer": 1}).status_code == 409
    assert client.post(url, json={**base, "answer": 7, "claim": q["claim"]}).status_code == 409


def test_completar_session(env):
    client, *_ = env
    s = client.post("/api/sessions", json={"game": "completar"}).json()
    url = f"/api/sessions/{s['id']}"
    answered, rounds_seen = 0, 0
    while answered < s["n"]:
        r = client.get(f"{url}/next").json()
        assert set(r) == {"table", "holes", "index", "n"} and r["index"] == answered + 1
        assert r["table"] in s["tables"] and 1 <= len(r["holes"]) <= 4
        assert answered + len(r["holes"]) <= s["n"]
        rounds_seen += 1
        for h in r["holes"]:
            res = client.post(f"{url}/attempts", json={"a": r["table"], "b": h, "answer": r["table"] * h,
                                                       "time_ms": 1500}).json()
            answered += 1
            assert res["correct"] and res["index"] == answered
    assert res["done"] and rounds_seen >= 3
    assert client.post(f"{url}/complete", json={"active_ms": 1}).json()["correct"] == s["n"]


def test_memoria_session(env):
    client, *_ = env
    client.put("/api/settings", json={"tables_mode": "all", "tables_manual": [], "questions_per_game": 13})
    s = client.post("/api/sessions", json={"game": "memoria"}).json()
    url = f"/api/sessions/{s['id']}"
    sizes = []
    while sum(sizes) < s["n"]:
        r = client.get(f"{url}/next").json()
        pairs = [(p["a"], p["b"]) for p in r["pairs"]]
        sizes.append(len(pairs))
        assert len({a * b for a, b in pairs}) == len(pairs)  # sin productos repetidos
        ops = sorted((c["a"], c["b"]) for c in r["cards"] if "a" in c)
        values = sorted(c["value"] for c in r["cards"] if "value" in c)
        assert ops == sorted(pairs) and values == sorted(a * b for a, b in pairs)
        for i, (a, b) in enumerate(pairs):  # la 1.ª pareja de cada tablero, mal emparejada
            wrong = pairs[(i + 1) % len(pairs)]
            answer = a * b if i or len(pairs) == 1 else wrong[0] * wrong[1]
            client.post(f"{url}/attempts", json={"a": a, "b": b, "answer": answer, "time_ms": 1500})
    assert sizes == [6, 6, 1]  # 13 parejas: 2 tableros llenos y uno de una
    assert client.post(f"{url}/complete", json={"active_ms": 1}).json()["correct"] == 11
