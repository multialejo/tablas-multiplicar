// 3 · Trivia · 4a/4b Retroalimentación · 3c Confirmar salida
import { fbMiss, fbOk, runGame } from "../game.js";
import { op } from "../ui.js";

export function render(root, opts) {
  let q = null; // pregunta actual

  return runGame(root, opts, {
    id: "trivia",
    title: "Trivia",
    exitTitle: "¿Salir de la trivia?",

    async next({ api, sid }) { q = await api.next(sid); },

    question: () => `
      <div class="op" aria-live="polite">${op(q.a, q.b)}<small>¿Cuánto es?</small></div>
      <div class="grow"></div>
      <div class="answers">
        ${q.options.map((o) => `<button type="button" class="btn" data-v="${o}">${o}</button>`).join("")}
      </div>`,

    bind(root, { answer }) {
      root.querySelectorAll(".answers .btn").forEach((b) =>
        (b.onclick = () => answer({ a: q.a, b: q.b, answer: Number(b.dataset.v) })));
    },

    timeout: () => ({ a: q.a, b: q.b, answer: null }),

    feedback: (r) => `
      <div class="op">${op(q.a, q.b)}<small>&nbsp;</small></div>
      <div role="status">${r.correct ? fbOk(r.expected) : fbMiss(`¡Casi! ${op(q.a, q.b)} es ${r.expected}`)}</div>`,

    // 1–4 eligen respuesta
    key(e) {
      if (/^[1-4]$/.test(e.key)) document.querySelectorAll(".answers .btn")[Number(e.key) - 1]?.click();
    },
  });
}
