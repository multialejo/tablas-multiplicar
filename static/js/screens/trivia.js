// 3 · Trivia · 4a/4b Retroalimentación · 3c Confirmar salida
import { api } from "../api.js";
import { playSuccess } from "../sound.js";
import { op, screen, topbar } from "../ui.js";
import { session } from "../state.js";

/** Cronómetro que se puede pausar (el tiempo en pausa no suma). */
class Stopwatch {
  constructor() { this.acc = 0; this.since = null; }
  start() { if (this.since == null) this.since = performance.now(); }
  pause() { if (this.since != null) { this.acc += performance.now() - this.since; this.since = null; } }
  get ms() { return this.acc + (this.since != null ? performance.now() - this.since : 0); }
}

export async function render(root, { isCurrent }) {
  const s = await api.startSession("trivia");
  if (!isCurrent()) return;
  const LIMIT_MS = s.time_limit_ms; // null = sin límite: sin barra ni fallo por tiempo

  const total = new Stopwatch();   // duración de la sesión sin pausas
  let q = null;                    // pregunta actual
  let qTime = null;                // cronómetro de la pregunta
  let raf = 0;
  let view = "question";           // question | feedback | confirm
  let busy = false;
  let feedback = null;             // última respuesta del servidor
  let closed = false;
  let resumeView = "question";     // a dónde vuelve "Seguir jugando"

  // Guarda del historial: el botón/gesto "atrás" del teléfono abre la
  // confirmación en vez de sacar al niño de la sesión.
  const GUARD = { triviaGuard: true };
  const armGuard = () => { if (!history.state?.triviaGuard) history.pushState(GUARD, "", location.href); };
  const onPop = () => {
    if (closed) return;
    armGuard();
    if (view !== "confirm") confirmExit();
  };
  window.addEventListener("popstate", onPop);
  armGuard();

  /** Salida a propósito: quita la guarda y navega sin dejar entradas sobrantes. */
  function leave(target) {
    closed = true;
    window.removeEventListener("popstate", onPop);
    if (history.state?.triviaGuard) {
      window.addEventListener("popstate", () => location.replace(target), { once: true });
      history.back();
    } else {
      location.replace(target);
    }
  }

  total.start();

  const frame = (body, cls = "") => `${topbar("Trivia")}<div class="body ${cls}">${body}</div>`;

  async function nextQuestion() {
    q = await api.next(s.id);
    if (closed) return;
    qTime = new Stopwatch();
    if (view === "confirm") return void (resumeView = "question"); // "atrás" durante la carga
    showQuestion();
  }

  function showQuestion() {
    view = "question";
    screen(root, frame(`
      ${LIMIT_MS ? '<div class="timer" role="timer" aria-label="Tiempo restante"><div class="progress"><i></i></div></div>' : ""}
      <div class="op" aria-live="polite">${op(q.a, q.b)}<small>¿Cuánto es?</small></div>
      <div class="grow"></div>
      <div class="answers">
        ${q.options.map((o) => `<button type="button" class="btn" data-v="${o}">${o}</button>`).join("")}
      </div>
      <button type="button" class="link center" id="end" style="margin-top:var(--s3)">Salir</button>`), { title: "Trivia" });
    root.querySelectorAll(".answers .btn").forEach((b) => (b.onclick = () => { armGuard(); answer(Number(b.dataset.v)); }));
    root.querySelector("#end").onclick = confirmExit;
    qTime.start(); // el tiempo corre desde que aparecen las opciones
    tick();
  }

  function tick() {
    cancelAnimationFrame(raf);
    if (!LIMIT_MS) return;
    const bar = root.querySelector(".timer i");
    const step = () => {
      if (view !== "question" || closed) return;
      const left = Math.max(0, 1 - qTime.ms / LIMIT_MS);
      bar.style.transform = `scaleX(${left})`;
      if (left <= 0) return void answer(null); // fallo por tiempo
      raf = requestAnimationFrame(step);
    };
    step();
  }

  async function answer(value) {
    if (busy || view !== "question") return;
    busy = true;
    qTime.pause();
    cancelAnimationFrame(raf);
    const time_ms = value == null ? LIMIT_MS : Math.round(qTime.ms);
    try {
      feedback = await api.attempt(s.id, { a: q.a, b: q.b, answer: value, time_ms });
    } finally {
      busy = false;
    }
    if (closed) return;
    if (feedback.correct) playSuccess();
    if (view === "confirm") return void (resumeView = "feedback"); // "atrás" durante el envío
    showFeedback();
  }

  function showFeedback() {
    view = "feedback";
    const f = feedback;
    const pct = Math.round((f.index / f.n) * 100);
    const msg = f.correct
      ? `<div class="fb ok"><b>${f.expected}</b>Correcto</div>`
      : `<div class="fb miss"><b>¡Casi! ${op(q.a, q.b)} es ${f.expected}</b></div>`;
    screen(root, frame(`
      <div><div class="progress" role="progressbar" aria-valuemin="0" aria-valuemax="${f.n}" aria-valuenow="${f.index}"><i style="width:${pct}%"></i></div>
        <p class="muted small" style="margin-top:6px;text-align:right">${f.index} de ${f.n}</p></div>
      <div class="op">${op(q.a, q.b)}<small>&nbsp;</small></div>
      <div role="status">${msg}</div>
      <button type="button" class="btn primary" id="go">Continuar</button>
      <div class="grow"></div>
      <button type="button" class="link center" id="end">Salir</button>`), { title: "Trivia" });
    root.querySelector("#go").onclick = () => { armGuard(); proceed(); };
    root.querySelector("#end").onclick = confirmExit;
  }

  async function proceed() {
    if (busy) return;
    busy = true;
    try {
      if (feedback.done) {
        total.pause();
        session.summary = await api.complete(s.id, total.ms);
        leave("#resumen");
      } else {
        await nextQuestion();
      }
    } finally {
      busy = false;
    }
  }

  function confirmExit() {
    if (view === "confirm") return;
    if (view === "question" || view === "feedback") resumeView = view;
    view = "confirm";
    cancelAnimationFrame(raf);
    qTime?.pause();
    total.pause();
    screen(root, frame(`
      <div class="grow"></div>
      <h2 class="center">¿Salir de la trivia?</h2>
      <button type="button" class="btn primary" id="stay">Seguir jugando</button>
      <button type="button" class="link center" id="leave" style="margin-top:var(--s3)">Salir</button>
      <div class="grow"></div>`, "confirm"), { title: "Trivia" });
    root.querySelector("#stay").onclick = () => {
      armGuard();
      total.start();
      resumeView === "feedback" ? showFeedback() : showQuestion(); // retoma donde estaba
    };
    root.querySelector("#leave").onclick = async () => {
      closed = true;
      await api.discard(s.id).catch(() => {});
      leave("#inicio");
    };
  }

  // Teclado en escritorio: 1–4 eligen respuesta, Enter continúa.
  const onKey = (e) => {
    if (view === "question" && /^[1-4]$/.test(e.key)) {
      root.querySelectorAll(".answers .btn")[Number(e.key) - 1]?.click();
    } else if (view === "feedback" && e.key === "Enter" && !e.target.closest?.("button, a")) {
      proceed();
    }
  };
  document.addEventListener("keydown", onKey);

  await nextQuestion();

  return () => {
    if (!closed) api.discard(s.id).catch(() => {}); // desmontada sin terminar: no dejar la sesión abierta
    closed = true;
    cancelAnimationFrame(raf);
    window.removeEventListener("popstate", onPop);
    document.removeEventListener("keydown", onKey);
  };
}
