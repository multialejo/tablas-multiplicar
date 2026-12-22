// Armazón común de los juegos: sesión, barra de tiempo, feedback, confirmación de salida
// y guarda del botón "atrás". Cada juego solo aporta su pregunta y su feedback.
import { api } from "./api.js";
import { playSuccess } from "./sound.js";
import { session } from "./state.js";
import { screen, topbar } from "./ui.js";

/** Cronómetro que se puede pausar (el tiempo en pausa no suma). */
export class Stopwatch {
  constructor() { this.acc = 0; this.since = null; }
  start() { if (this.since == null) this.since = performance.now(); }
  pause() { if (this.since != null) { this.acc += performance.now() - this.since; this.since = null; } }
  get ms() { return this.acc + (this.since != null ? performance.now() - this.since : 0); }
}

/** Mensaje de feedback (4a/4b): acierto breve y neutro; fallo sin rojo y con la respuesta. */
export const fbOk = (head) => `<div class="fb ok"><b>${head}</b>Correcto</div>`;
export const fbMiss = (text) => `<div class="fb miss"><b>${text}</b></div>`;

/**
 * Juega una sesión de `game`:
 *   id, title, exitTitle        "trivia", "Trivia", "¿Salir de la trivia?"
 *   cls                         clases extra de la pantalla (p. ej. "fixed")
 *   next(ctx)                   prepara la siguiente pregunta (puede pedir una ronda al servidor)
 *   question()                  HTML de la pregunta (sin barra de tiempo ni "Salir")
 *   bind(root, ctx)             conecta la pregunta; para responder llama a ctx.answer(intento)
 *   timeout()                   intento cuando se acaba el tiempo (answer: null)
 *   record(res, intento)        guarda el resultado en el estado del juego (opcional)
 *   feedback(res)               HTML del feedback (sin avance, "Continuar" ni "Salir")
 *   key(e, ctx)                 teclado durante la pregunta (opcional)
 * ctx: { sid, api, answer, armGuard }
 */
export async function runGame(root, { isCurrent }, game) {
  const s = await api.startSession(game.id);
  if (!isCurrent()) return;
  const LIMIT_MS = s.time_limit_ms; // null = sin límite: sin barra ni fallo por tiempo

  const total = new Stopwatch();   // duración de la sesión sin pausas
  let qTime = null;                // cronómetro de la pregunta
  let raf = 0;
  let view = "question";           // question | feedback | confirm
  let busy = false;
  let result = null;               // última respuesta del servidor
  let closed = false;
  let resumeView = "question";     // a dónde vuelve "Seguir jugando"

  // Guarda del historial: el botón/gesto "atrás" del teléfono abre la
  // confirmación en vez de sacar al niño de la sesión.
  const GUARD = { gameGuard: true };
  const armGuard = () => { if (!history.state?.gameGuard) history.pushState(GUARD, "", location.href); };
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
    if (history.state?.gameGuard) {
      window.addEventListener("popstate", () => location.replace(target), { once: true });
      history.back();
    } else {
      location.replace(target);
    }
  }

  const ctx = { sid: s.id, api, answer: (a) => answer(a), armGuard };
  const frame = (body, cls = "") => `${topbar(game.title)}<div class="body ${cls}">${body}</div>`;
  const show = (body, cls) => {
    screen(root, frame(body, cls), { cls: game.cls || "", title: game.title });
  };

  total.start();

  async function nextQuestion() {
    await game.next(ctx);
    if (closed) return;
    qTime = new Stopwatch();
    if (view === "confirm") return void (resumeView = "question"); // "atrás" durante la carga
    showQuestion();
  }

  function showQuestion() {
    view = "question";
    show(`
      ${LIMIT_MS ? '<div class="timer" role="timer" aria-label="Tiempo restante"><div class="progress"><i></i></div></div>' : ""}
      ${game.question()}
      <button type="button" class="link center" id="end" style="margin-top:var(--s3)">Salir</button>`);
    game.bind(root, ctx);
    root.querySelector("#end").onclick = confirmExit;
    qTime.start(); // el tiempo corre desde que aparece la pregunta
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
      if (left <= 0) return void answer(game.timeout()); // fallo por tiempo
      raf = requestAnimationFrame(step);
    };
    step();
  }

  async function answer(attempt) {
    if (busy || view !== "question") return;
    armGuard();
    busy = true;
    qTime.pause();
    cancelAnimationFrame(raf);
    const time_ms = attempt.answer == null ? LIMIT_MS : Math.round(qTime.ms);
    try {
      result = await api.attempt(s.id, { ...attempt, time_ms });
    } finally {
      busy = false;
    }
    if (closed) return;
    game.record?.(result, attempt);
    if (result.correct) playSuccess();
    if (view === "confirm") return void (resumeView = "feedback"); // "atrás" durante el envío
    showFeedback();
  }

  function showFeedback() {
    view = "feedback";
    const r = result;
    const pct = Math.round((r.index / r.n) * 100);
    // "Continuar" justo bajo el mensaje, lejos del borde inferior (botón atrás de Android)
    show(`
      <div><div class="progress" role="progressbar" aria-valuemin="0" aria-valuemax="${r.n}" aria-valuenow="${r.index}"><i style="width:${pct}%"></i></div>
        <p class="muted small" style="margin-top:6px;text-align:right">${r.index} de ${r.n}</p></div>
      ${game.feedback(r)}
      <button type="button" class="btn primary" id="go">Continuar</button>
      <div class="grow"></div>
      <button type="button" class="link center" id="end">Salir</button>`);
    root.querySelector("#go").onclick = () => { armGuard(); proceed(); };
    root.querySelector("#end").onclick = confirmExit;
  }

  async function proceed() {
    if (busy) return;
    busy = true;
    try {
      if (result.done) {
        total.pause();
        session.summary = await api.complete(s.id, total.ms);
        session.game = game.id; // "Reintentar" en el Resumen vuelve a este juego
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
    show(`
      <div class="grow"></div>
      <h2 class="center">${game.exitTitle}</h2>
      <button type="button" class="btn primary" id="stay">Seguir jugando</button>
      <button type="button" class="link center" id="leave" style="margin-top:var(--s3)">Salir</button>
      <div class="grow"></div>`, "confirm");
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

  // Teclado en escritorio: el juego maneja la pregunta; Enter continúa en el feedback.
  const onKey = (e) => {
    if (view === "question" && !busy) game.key?.(e, ctx);
    else if (view === "feedback" && e.key === "Enter" && !e.target.closest?.("button, a")) proceed();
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
