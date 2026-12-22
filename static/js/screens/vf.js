// 7 · Verdadero o Falso · 7b Acierto · 7c Fallo (la salida es la misma confirmación 3c)
import { fbMiss, fbOk, runGame } from "../game.js";
import { op } from "../ui.js";

const YES = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12.5l4.5 4.5L19 7.5"/></svg>';
const NO = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6.5 6.5l11 11M17.5 6.5l-11 11"/></svg>';

export function render(root, opts) {
  let q = null; // { a, b, claim }

  const eq = () => `${op(q.a, q.b)} = ${q.claim}`;
  const label = () => `${q.a} por ${q.b} igual a ${q.claim}`;

  return runGame(root, opts, {
    id: "vf",
    title: "Verdadero o Falso",
    exitTitle: "¿Salir de Verdadero o Falso?",

    async next({ api, sid }) { q = await api.next(sid); },

    question: () => `
      <div class="grow"></div>
      <div class="eq-card" role="img" aria-label="${label()}" aria-live="polite">${eq()}<small>¿Es verdad?</small></div>
      <div class="grow"></div>
      <div class="answers two">
        <button type="button" class="btn vf-yes" data-v="1">${YES}<span>Verdadero</span></button><button type="button" class="btn vf-no" data-v="0">${NO}<span>Falso</span></button>
      </div>`,

    bind(root, { answer }) {
      root.querySelectorAll(".answers .btn").forEach((b) =>
        (b.onclick = () => answer({ a: q.a, b: q.b, claim: q.claim, answer: Number(b.dataset.v) })));
    },

    timeout: () => ({ a: q.a, b: q.b, claim: q.claim, answer: null }),

    feedback(r) {
      const truth = q.claim === r.expected;
      const right = `${op(q.a, q.b)} es ${r.expected}`;
      if (r.correct) {
        return `
          <div class="eq-card" role="img" aria-label="${label()}">${eq()}<small>&nbsp;</small></div>
          <div role="status">${fbOk(truth ? "Verdadero" : `Falso · ${right}`)}</div>`;
      }
      // Fallo: la carta se atenúa (y se tacha si era falsa) y siempre se da la multiplicación correcta
      return `
        <div class="eq-card off" role="img" aria-label="${label()}, era ${truth ? "verdadero" : "falso"}">${truth ? eq() : `<s>${eq()}</s>`}<small>Era ${truth ? "verdadero" : "falso"}</small></div>
        <div role="status">${fbMiss(truth ? `¡Casi! ${op(q.a, q.b)} sí es ${r.expected}` : `¡Casi! ${right}`)}</div>`;
    },

    // V/1 = Verdadero, F/2 = Falso
    key(e) {
      const k = e.key.toLowerCase();
      const v = k === "v" || k === "1" ? "1" : k === "f" || k === "2" ? "0" : null;
      if (v) document.querySelector(`.answers .btn[data-v="${v}"]`)?.click();
    },
  });
}
