import random
from collections import Counter
from datetime import date, timedelta

from app.engine import facts, history, leitner, recommend, rounds, selector, status, summary, trivia, vf
from app.engine.leitner import Box
from app.engine.selector import FactInfo
from app.engine.status import GRAY, GREEN, RED, YELLOW

TODAY = date(2026, 12, 17)  # jueves


# ---------- hechos ----------
def test_55_facts_and_eligible():
    assert len(facts.ALL_FACTS) == 55
    assert len(facts.eligible([7])) == 10
    assert len(facts.eligible([2, 3])) == 19  # 2×3 compartido
    assert facts.normalize(7, 6) == (6, 7)
    assert len(set(facts.facts_of_table(5))) == 10


# ---------- semáforo ----------
def test_status_gray_under_two():
    assert status.status([(True, 1000)]) == GRAY
    assert status.status([(True, 1000)] * 2) == GREEN


def test_status_green_requires_no_errors_and_fast_median():
    assert status.status([(True, 1000)] * 10) == GREEN
    assert status.status([(True, 1000)] * 9 + [(False, 1000)]) == YELLOW  # 90 % no es > 90 %
    assert status.status([(True, 3000)] * 5) == YELLOW  # mediana 3000 no es < 3000


def test_status_red_and_window():
    assert status.status([(False, 1000)] * 4 + [(True, 1000)] * 6) == RED  # 60 %
    assert status.status([(False, 1000)] * 3 + [(True, 1000)] * 7) == YELLOW  # 70 %
    # solo cuentan los últimos 10
    assert status.status([(False, 1000)] * 20 + [(True, 1000)] * 10) == GREEN


# ---------- Leitner ----------
def test_leitner_transitions():
    b = Box()
    assert leitner.is_due(b, TODAY)
    b = leitner.apply(b, True, 1500, TODAY)
    assert b == Box(2, TODAY + timedelta(days=1))
    assert leitner.apply(b, True, 3000, TODAY).box == 2  # lento: se queda
    assert leitner.apply(Box(5, TODAY), True, 100, TODAY) == Box(5, TODAY + timedelta(days=21))
    f = leitner.apply(Box(4, TODAY), False, 10000, TODAY)
    assert f == Box(1, TODAY) and leitner.is_due(f, TODAY)
    assert leitner.days_overdue(Box(3, TODAY - timedelta(days=10)), TODAY) == 10


# ---------- selección ----------
def info(f, st=GRAY, box=Box(), err=0):
    return FactInfo(f, st, box, err)


def test_groups():
    fut = Box(3, TODAY + timedelta(days=2))
    assert selector.group_of(info((1, 1)), TODAY) == selector.REFUERZO
    assert selector.group_of(info((1, 1), RED, fut), TODAY) == selector.REFUERZO
    assert selector.group_of(info((1, 1), YELLOW, fut), TODAY) == selector.PROCESO
    assert selector.group_of(info((1, 1), GREEN, fut), TODAY) == selector.DOMINADOS
    assert selector.group_of(info((1, 1), GREEN, Box(3, TODAY)), TODAY) == selector.REFUERZO


def test_weight():
    i = info((1, 1), RED, Box(1, TODAY - timedelta(days=30)), err=4)
    assert selector.weight(i, TODAY) == 1 + 8 + 7


def test_never_same_twice():
    infos = [info(f) for f in facts.eligible([7])]
    rng = random.Random(1)
    hist = []
    for _ in range(200):
        f = selector.next_fact(infos, hist, TODAY, rng)
        if hist:
            assert f != hist[-1][0]
        hist.append((f, True))


def test_group_mix_and_fallback():
    fut = Box(3, TODAY + timedelta(days=5))
    infos = ([info((7, k), RED, Box(1, TODAY)) for k in range(1, 5)]
             + [info((7, k), YELLOW, fut) for k in range(5, 8)]
             + [info((7, k), GREEN, fut) for k in range(8, 11)])
    grp = {i.fact: selector.group_of(i, TODAY) for i in infos}
    rng = random.Random(3)
    c = Counter(grp[selector.next_fact(infos, [], TODAY, rng)] for _ in range(5000))
    assert abs(c[selector.REFUERZO] / 5000 - 0.6) < 0.03
    assert abs(c[selector.PROCESO] / 5000 - 0.3) < 0.03
    # sin refuerzo: cae en el siguiente grupo
    only_green = [info((7, k), GREEN, fut) for k in range(1, 11)]
    assert selector.next_fact(only_green, [], TODAY, rng) in {i.fact for i in only_green}


def test_failed_fact_reappears_three_later_once():
    hist = [((6, 7), False), ((2, 3), True), ((3, 3), True)]
    assert selector.pending_reappearance(hist[:2]) is None
    assert selector.pending_reappearance(hist) == (6, 7)
    hist.append(((6, 7), False))  # reaparece y vuelve a fallar
    hist += [((2, 2), True), ((2, 4), True), ((2, 5), True)]
    assert selector.pending_reappearance(hist) is None  # una sola vez por sesión


def test_reappearance_already_shown_naturally():
    hist = [((6, 7), False), ((2, 3), True), ((6, 7), True), ((3, 3), True)]
    assert selector.pending_reappearance(hist) is None


def test_reappearance_not_twice_in_a_row():
    # dos fallos programados para la misma posición: sale el primero, luego el otro
    hist = [((6, 7), False), ((2, 3), False), ((3, 3), True), ((4, 4), True)]
    assert selector.pending_reappearance(hist) == (6, 7)
    hist.append(((6, 7), True))
    assert selector.pending_reappearance(hist) == (2, 3)


def test_first_question_is_new_when_available():
    old = Box(1, TODAY - timedelta(days=30))
    infos = [info((7, k), RED, old, err=10) for k in range(1, 10)] + [info((7, 10))]
    for seed in range(200):
        assert selector.next_fact(infos, [], TODAY, random.Random(seed)) == (7, 10)


def test_no_new_facts_uses_normal_draw():
    old = Box(1, TODAY - timedelta(days=1))
    infos = [info((7, k), RED, old) for k in range(1, 11)]
    picks = {selector.next_fact(infos, [], TODAY, random.Random(s)) for s in range(50)}
    assert len(picks) > 1


def test_new_fact_forced_only_at_start():
    old = Box(1, TODAY - timedelta(days=30))
    infos = [info((7, k), RED, old, err=10) for k in range(1, 10)] + [info((7, 10))]
    hist = [((7, 1), True)]
    picks = [selector.next_fact(infos, hist, TODAY, random.Random(s)) for s in range(200)]
    assert picks.count((7, 10)) < 50


# ---------- rondas (Completar, Relación) ----------
def test_table_round_shape():
    tables = [2, 3, 6, 7]
    infos = [info(f) for f in facts.eligible(tables)]
    for seed in range(200):
        table, holes = rounds.table_round(infos, [], tables, 12, TODAY, random.Random(seed))
        assert table in tables
        assert len(holes) in (3, 4) and holes == sorted(holes) and len(set(holes)) == len(holes)
        assert all(1 <= h <= 10 for h in holes)
    _, holes = rounds.table_round(infos, [], tables, 2, TODAY, random.Random(0))
    assert len(holes) == 2  # no pasa de las preguntas que quedan


def test_table_round_starts_with_reappearance():
    infos = [info(f) for f in facts.eligible([2, 3, 6, 7])]
    hist = [((6, 7), False), ((2, 3), True), ((3, 3), True)]
    for seed in range(50):
        table, holes = rounds.table_round(infos, hist, [2, 3, 6, 7], 9, TODAY, random.Random(seed))
        assert table in (6, 7) and (13 - table) in holes  # el 6 × 7 fallado va en esta ronda


def test_board_round_distinct_products():
    infos = [info(f) for f in facts.ALL_FACTS]
    for seed in range(300):
        board = rounds.board_round(infos, [], 12, TODAY, random.Random(seed))
        assert len(board) == 6 and len(set(board)) == 6
        assert len({a * b for a, b in board}) == 6
    assert len(rounds.board_round(infos, [], 4, TODAY, random.Random(1))) == 4


def test_board_round_small_pool():
    infos = [info(f) for f in facts.eligible([1])]  # 1×1 … 1×10: productos distintos
    assert len(rounds.board_round(infos, [], 30, TODAY, random.Random(2))) == 6


# ---------- trivia ----------
def test_trivia_options_all_facts():
    rng = random.Random(0)
    for a in range(1, 11):
        for b in range(1, 11):
            opts = trivia.options(a, b, rng)
            assert len(opts) == 4 == len(set(opts))
            assert a * b in opts
            assert all(1 <= o <= 100 for o in opts)


def test_trivia_fill_for_1x1():
    assert sorted(trivia.options(1, 1, random.Random(0))) == [1, 2, 3, 11]


# ---------- resumen ----------
def test_vf_claims_half_true_and_false_ones_are_neighbors():
    rng = random.Random(3)
    claims = [(a, b, vf.claim(a, b, rng)) for _ in range(40) for a, b in facts.ALL_FACTS]
    true = sum(c == a * b for a, b, c in claims)
    assert 0.45 < true / len(claims) < 0.55
    for a, b, c in claims:
        assert 1 <= c <= 100
        if c != a * b:  # distractor de Trivia
            assert c in trivia.options(a, b, random.Random(0)) or abs(c - a * b) in (1, 2, 10, a, b)


def test_vf_is_correct():
    assert vf.is_correct(9, 6, 54, True) and not vf.is_correct(9, 6, 54, False)
    assert vf.is_correct(7, 3, 24, False) and not vf.is_correct(7, 3, 24, True)


def test_stars():
    assert summary.stars(10, 12) == 2
    assert summary.stars(11, 12) == 3
    assert summary.stars(12, 12) == 3
    assert summary.stars(8, 12) == 1
    assert summary.stars(0, 12) == 1


def test_mean_excludes_timeouts():
    assert summary.mean_ms([(42, 2000), (None, 10000), (40, 4000)]) == 3000
    assert summary.mean_ms([(None, 10000)]) is None


def test_changes():
    before = {(7, 8): YELLOW, (3, 9): RED, (1, 1): GRAY, (6, 7): RED, (2, 2): GREEN}
    after = {(7, 8): GREEN, (3, 9): YELLOW, (1, 1): GREEN, (6, 7): RED, (2, 2): GREEN}
    improved, reinforce = summary.changes(before, after)
    # salir de gris también cuenta; gris→rojo va solo en "por reforzar"
    assert [x["fact"] for x in improved] == [(3, 9), (1, 1), (7, 8)]
    assert [x["fact"] for x in reinforce] == [(6, 7)]


# ---------- racha y semana ----------
def test_streak():
    d = lambda n: TODAY - timedelta(days=n)
    assert history.streak(set(), TODAY) == 0
    assert history.streak({d(0), d(1), d(2)}, TODAY) == 3
    assert history.streak({d(1), d(2)}, TODAY) == 2  # hoy aún no, ayer sí
    assert history.streak({d(2), d(3)}, TODAY) == 0
    assert history.streak({d(0), d(2)}, TODAY) == 1


def test_week_monday_to_sunday():
    w = history.week({TODAY: 12, TODAY - timedelta(days=3): 5}, TODAY)
    assert [x["label"] for x in w] == list("LMXJVSD")
    assert w[0]["day"] == "2026-12-14" and w[0]["ops"] == 5 and w[3]["ops"] == 12


# ---------- recomendadas ----------
def test_recommended_default_and_weakest():
    assert recommend.recommended({}, 19) == [2, 3, 6, 7]
    st = {f: GREEN for f in facts.ALL_FACTS}
    for f in facts.facts_of_table(9):
        st[f] = RED
    for f in facts.facts_of_table(8):
        st[f] = YELLOW
    # 9 > 8 > (tablas que comparten hechos con 9 y 8 empatan: gana la menor)
    assert recommend.recommended(st, 50) == [1, 2, 8, 9]
