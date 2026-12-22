"""Acceso a datos y reglas que combinan el motor con la base de datos."""
import json
import random
import sqlite3
from collections import defaultdict
from datetime import date, datetime

from . import config
from .clock import Clock
from .engine import history, leitner, recommend, rounds, selector, summary, trivia, vf
from .engine.facts import ALL_FACTS, TABLES, Fact, eligible, normalize
from .engine.leitner import Box
from .engine.status import GRAY, errors, status

P = config.PLAYER_ID


class Conflict(Exception):
    """Operación no válida para el estado actual de la sesión."""


class NotFound(Exception):
    pass


class Store:
    def __init__(self, conn: sqlite3.Connection, clock: Clock, rng: random.Random):
        self.conn, self.clock, self.rng = conn, clock, rng

    # ---------- configuración ----------
    def settings(self) -> dict:
        row = self.conn.execute("SELECT * FROM settings WHERE player_id = ?", (P,)).fetchone()
        if row is None:
            self.conn.execute("INSERT INTO settings (player_id) VALUES (?)", (P,))
            self.conn.commit()
            return self.settings()
        return {
            "tables_mode": row["tables_mode"],
            "tables_manual": json.loads(row["tables_manual"]),
            "questions_per_game": row["questions_per_game"],
            "time_limit_s": row["time_limit_s"],
            "sound": bool(row["sound"]),
            "recommended": self.recommended(),
        }

    def save_settings(self, mode: str, manual: list[int], questions: int,
                      time_limit_s: int | None, sound: bool) -> dict:
        self.settings()  # asegura la fila
        self.conn.execute(
            """UPDATE settings SET tables_mode = ?, tables_manual = ?, questions_per_game = ?,
                                   time_limit_s = ?, sound = ? WHERE player_id = ?""",
            (mode, json.dumps(sorted(set(manual))), questions, time_limit_s, int(sound), P),
        )
        self.conn.commit()
        return self.settings()

    def recommended(self) -> list[int]:
        recent, total = self._completed_recent()
        return recommend.recommended({f: status(r) for f, r in recent.items()}, total)

    def current_tables(self) -> list[int]:
        s = self.settings()
        if s["tables_mode"] == "all":
            return list(TABLES)
        if s["tables_mode"] == "manual":
            return s["tables_manual"]
        return s["recommended"]

    # ---------- estado de los hechos ----------
    def _completed_recent(self) -> tuple[dict[Fact, list[tuple[bool, int]]], int]:
        """Intentos de sesiones completadas por hecho (orden cronológico) y su total."""
        rows = self.conn.execute(
            """SELECT a.fact_a, a.fact_b, a.correct, a.time_ms FROM attempts a
               JOIN sessions s ON s.id = a.session_id
               WHERE s.status = 'completed' AND a.player_id = ? ORDER BY a.id""",
            (P,),
        ).fetchall()
        by_fact: dict[Fact, list[tuple[bool, int]]] = defaultdict(list)
        for r in rows:
            by_fact[(r["fact_a"], r["fact_b"])].append((bool(r["correct"]), r["time_ms"]))
        return by_fact, len(rows)

    def statuses(self) -> dict[Fact, str]:
        recent, _ = self._completed_recent()
        return {f: status(recent.get(f, [])) for f in ALL_FACTS}

    def boxes(self) -> dict[Fact, Box]:
        rows = self.conn.execute(
            "SELECT fact_a, fact_b, box, next_review FROM fact_state WHERE player_id = ?", (P,)
        ).fetchall()
        return {(r["fact_a"], r["fact_b"]): Box(r["box"], date.fromisoformat(r["next_review"])) for r in rows}

    def rebuild_fact_state(self) -> dict[Fact, Box]:
        """Recalcula las cajas desde el historial completo (trazabilidad)."""
        rows = self.conn.execute(
            """SELECT a.fact_a, a.fact_b, a.correct, a.time_ms, a.created_at FROM attempts a
               JOIN sessions s ON s.id = a.session_id
               WHERE s.status = 'completed' AND a.player_id = ? ORDER BY s.ended_at, s.id, a.id""",
            (P,),
        ).fetchall()
        state: dict[Fact, Box] = {}
        for r in rows:
            f = (r["fact_a"], r["fact_b"])
            day = datetime.fromisoformat(r["created_at"]).date()
            state[f] = leitner.apply(state.get(f, Box()), bool(r["correct"]), r["time_ms"], day)
        return state

    # ---------- sesiones ----------
    def create_session(self, game: str) -> dict:
        tables = self.current_tables()
        st = self.settings()
        n, limit = st["questions_per_game"], st["time_limit_s"]
        cur = self.conn.execute(
            """INSERT INTO sessions (player_id, game, status, tables, n_questions, time_limit_s, started_at)
               VALUES (?, ?, 'active', ?, ?, ?, ?)""",
            (P, game, json.dumps(tables), n, limit, self.clock.now().isoformat()),
        )
        self.conn.commit()
        return {"id": cur.lastrowid, "game": game, "tables": tables, "n": n,
                "time_limit_ms": None if limit is None else limit * 1000}

    def session(self, sid: int) -> sqlite3.Row:
        row = self.conn.execute("SELECT * FROM sessions WHERE id = ? AND player_id = ?", (sid, P)).fetchone()
        if row is None:
            raise NotFound(f"Sesión {sid} no existe")
        return row

    def _active(self, sid: int) -> sqlite3.Row:
        s = self.session(sid)
        if s["status"] != "active":
            raise Conflict(f"La sesión {sid} ya está {s['status']}")
        return s

    def session_attempts(self, sid: int) -> list[sqlite3.Row]:
        return self.conn.execute("SELECT * FROM attempts WHERE session_id = ? ORDER BY id", (sid,)).fetchall()

    def next_question(self, sid: int) -> dict:
        """Siguiente pregunta (o ronda de preguntas, en los juegos con tablero) según el juego."""
        s = self._active(sid)
        done = self.session_attempts(sid)
        if len(done) >= s["n_questions"]:
            raise Conflict("La sesión ya tiene todas sus preguntas")
        recent, _ = self._completed_recent()
        boxes = self.boxes()
        infos = [
            selector.FactInfo(f, status(recent.get(f, [])), boxes.get(f, Box()), errors(recent.get(f, [])))
            for f in eligible(json.loads(s["tables"]))
        ]
        hist = [((r["fact_a"], r["fact_b"]), bool(r["correct"])) for r in done]
        payload = getattr(self, f"_next_{s['game']}")(s, infos, hist, s["n_questions"] - len(done))
        return {**payload, "index": len(done) + 1, "n": s["n_questions"]}

    def _next_trivia(self, s, infos, hist, remaining: int) -> dict:
        fact = selector.next_fact(infos, hist, self.clock.today(), self.rng)
        a, b = selector.shown_order(fact, self.rng)
        return {"a": a, "b": b, "options": trivia.options(a, b, self.rng)}

    def _next_vf(self, s, infos, hist, remaining: int) -> dict:
        fact = selector.next_fact(infos, hist, self.clock.today(), self.rng)
        a, b = selector.shown_order(fact, self.rng)
        return {"a": a, "b": b, "claim": vf.claim(a, b, self.rng)}

    def _next_completar(self, s, infos, hist, remaining: int) -> dict:
        """Ronda de Completar la tabla: cada hueco es una pregunta (a = tabla, b = hueco)."""
        table, holes = rounds.table_round(infos, hist, json.loads(s["tables"]), remaining,
                                          self.clock.today(), self.rng)
        return {"table": table, "holes": holes}

    def _next_memoria(self, s, infos, hist, remaining: int) -> dict:
        """Tablero de Relación: parejas en el orden del motor y 12 cartas boca arriba mezcladas."""
        facts = rounds.board_round(infos, hist, remaining, self.clock.today(), self.rng)
        pairs = [selector.shown_order(f, self.rng) for f in facts]
        cards = [{"a": a, "b": b} for a, b in pairs] + [{"value": a * b} for a, b in pairs]
        self.rng.shuffle(cards)
        return {"pairs": [{"a": a, "b": b} for a, b in pairs], "cards": cards}

    def add_attempt(self, sid: int, a: int, b: int, answer: int | None, time_ms: int,
                    claim: int | None = None) -> dict:
        s = self._active(sid)
        done = self.session_attempts(sid)
        n = s["n_questions"]
        if len(done) >= n:
            raise Conflict("La sesión ya tiene todas sus preguntas")
        fact = normalize(a, b)
        tables = set(json.loads(s["tables"]))
        if not (fact[0] in tables or fact[1] in tables) or not (1 <= a <= 10 and 1 <= b <= 10):
            raise Conflict("El hecho no pertenece a las tablas de la sesión")
        limit_ms = config.MAX_ANSWER_MS if s["time_limit_s"] is None else s["time_limit_s"] * 1000
        if answer is None:
            if s["time_limit_s"] is None:
                raise Conflict("Sin límite de tiempo no hay fallo por tiempo")
            time_ms = limit_ms
        time_ms = max(0, min(int(time_ms), limit_ms))
        if s["game"] == "vf":  # answer: 1 = Verdadero, 0 = Falso
            if claim is None or answer not in (None, 0, 1):
                raise Conflict("V/F necesita la carta (claim) y un veredicto 0/1")
            correct = answer is not None and vf.is_correct(a, b, claim, bool(answer))
        else:
            claim = None
            correct = answer == a * b
        self.conn.execute(
            """INSERT INTO attempts (session_id, player_id, game, created_at, fact_a, fact_b,
                                     shown_a, shown_b, answer, claim, correct, time_ms)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (sid, P, s["game"], self.clock.now().isoformat(), fact[0], fact[1], a, b, answer, claim,
             int(correct), time_ms),
        )
        self.conn.commit()
        return {"correct": correct, "expected": a * b, "index": len(done) + 1, "n": n,
                "done": len(done) + 1 >= n}

    def complete(self, sid: int, active_ms: int) -> dict:
        s = self._active(sid)
        rows = self.session_attempts(sid)
        if len(rows) < s["n_questions"]:
            raise Conflict("Faltan preguntas por responder")
        facts_in_session = {(r["fact_a"], r["fact_b"]) for r in rows}
        before = {f: st for f, st in self.statuses().items() if f in facts_in_session}

        boxes = self.boxes()
        for r in rows:  # cajas: se procesan los intentos en orden
            f = (r["fact_a"], r["fact_b"])
            day = datetime.fromisoformat(r["created_at"]).date()
            boxes[f] = leitner.apply(boxes.get(f, Box()), bool(r["correct"]), r["time_ms"], day)
        self.conn.executemany(
            "INSERT OR REPLACE INTO fact_state VALUES (?, ?, ?, ?, ?)",
            [(P, f[0], f[1], boxes[f].box, boxes[f].next_review.isoformat()) for f in facts_in_session],
        )
        self.conn.execute(
            "UPDATE sessions SET status = 'completed', ended_at = ?, active_ms = ? WHERE id = ?",
            (self.clock.now().isoformat(), max(0, int(active_ms)), sid),
        )
        self.conn.commit()

        after = {f: st for f, st in self.statuses().items() if f in facts_in_session}
        shown = {(r["fact_a"], r["fact_b"]): (r["shown_a"], r["shown_b"]) for r in rows}
        improved, reinforce = summary.changes(before, after)
        fmt = lambda items: [{**x, "shown": shown[x["fact"]]} for x in items]
        n_ok = sum(r["correct"] for r in rows)
        return {
            "correct": n_ok,
            "total": len(rows),
            "stars": summary.stars(n_ok, len(rows)),
            "duration_ms": max(0, int(active_ms)),
            "mean_ms": summary.mean_ms([(r["answer"], r["time_ms"]) for r in rows]),
            "improved": fmt(improved),
            "reinforce": fmt(reinforce),
        }

    def discard(self, sid: int) -> None:
        self._active(sid)
        self.conn.execute(
            "UPDATE sessions SET status = 'discarded', ended_at = ? WHERE id = ?",
            (self.clock.now().isoformat(), sid),
        )
        self.conn.commit()

    # ---------- racha, histórico y mapa ----------
    def _ops_by_day(self) -> dict[date, int]:
        rows = self.conn.execute(
            """SELECT substr(a.created_at, 1, 10) AS day, COUNT(*) AS n FROM attempts a
               JOIN sessions s ON s.id = a.session_id
               WHERE s.status = 'completed' AND a.player_id = ? GROUP BY day""",
            (P,),
        ).fetchall()
        return {date.fromisoformat(r["day"]): r["n"] for r in rows}

    def _practiced_days(self) -> set[date]:
        rows = self.conn.execute(
            "SELECT DISTINCT substr(ended_at, 1, 10) AS day FROM sessions WHERE status = 'completed' AND player_id = ?",
            (P,),
        ).fetchall()
        return {date.fromisoformat(r["day"]) for r in rows}

    def streak(self) -> int:
        return history.streak(self._practiced_days(), self.clock.today())

    def progress(self) -> dict:
        today = self.clock.today()
        st = self.statuses()
        week = history.week(self._ops_by_day(), today)
        week_days = {date.fromisoformat(d["day"]) for d in week}
        return {
            "facts": [{"a": a, "b": b, "status": st[(a, b)]} for a, b in ALL_FACTS],
            "has_data": any(v != GRAY for v in st.values()) or bool(self._practiced_days()),
            "streak": self.streak(),
            "week": week,
            "week_days": len(self._practiced_days() & week_days),
            "week_ops": sum(d["ops"] for d in week),
        }
