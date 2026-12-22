// 9 · Relación · 9b Acierto · 9c Fallo
// 12 cartas boca arriba (6 operaciones y sus 6 resultados). Cada pareja es una pregunta.
import { fbMiss, fbOk, runGame } from "../game.js";
import { op } from "../ui.js";

export function render(root, opts) {
  let board = null;   // { pairs: [{a,b}], cards: [{a,b} | {value}] }
  let state = [];     // por pareja: null | "done" | "shown"
  let sel = null;     // índice de la carta elegida
  let last = null;    // pareja de la última respuesta

  const product = (c) => (c.value ?? c.a * c.b);
  const pairOf = (c) => board.pairs.findIndex((p) => p.a * p.b === product(c)); // un tablero no repite productos
  const isRes = (c) => c.value != null;

  function grid(live) {
    const cards = board.cards.map((c, i) => {
      const st = state[pairOf(c)];
      const text = isRes(c) ? c.value : op(c.a, c.b);
      const name = isRes(c) ? String(c.value) : `${c.a} por ${c.b}`;
      const cls = `mem${isRes(c) ? " res" : ""}${st ? ` ${st}` : ""}${live && i === sel ? " on" : ""}`;
      const label = st === "done" ? ` aria-label="${name}: pareja hecha"` : st === "shown" ? ` aria-label="${name}: pareja correcta"` : "";
      if (!live || st) return `<span class="${cls}"${label}>${text}</span>`;
      return `<button type="button" class="${cls}" data-i="${i}" aria-pressed="${i === sel}">${text}</button>`;
    }).join("");
    return `<div class="mem-grid" role="group" aria-label="Tablero de Relación">${cards}</div>`;
  }

  function paintSel() {
    document.querySelectorAll(".mem-grid button.mem").forEach((b) => {
      const on = Number(b.dataset.i) === sel;
      b.classList.toggle("on", on);
      b.setAttribute("aria-pressed", String(on));
    });
  }

  function tap(i, answer) {
    const c = board.cards[i];
    if (sel === null || sel === i) { sel = sel === i ? null : i; return paintSel(); }
    const first = board.cards[sel];
    if (isRes(first) === isRes(c)) { sel = i; return paintSel(); } // mismo tipo: cambia la elegida
    // Intento sobre el hecho de la carta elegida primero; la respuesta es el producto de la segunda
    last = pairOf(first);
    const { a, b } = board.pairs[last];
    answer({ a, b, answer: product(c) });
  }

  return runGame(root, opts, {
    id: "memoria",
    title: "Relación",
    exitTitle: "¿Salir de Relación?",
    cls: "board",

    async next({ api, sid }) {
      sel = null;
      if (board && state.some((s) => !s)) return;
      // Tablero completo (o primera vez): uno nuevo
      board = await api.next(sid);
      state = board.pairs.map(() => null);
    },

    question: () => `${grid(true)}<div class="grow"></div>`,

    bind(root, { answer }) {
      root.querySelectorAll(".mem-grid button.mem").forEach((b) => (b.onclick = () => tap(Number(b.dataset.i), answer)));
    },

    // Tiempo agotado: fallo sobre la carta elegida o, sin ninguna, sobre la siguiente pareja del motor
    timeout() {
      last = sel !== null ? pairOf(board.cards[sel]) : state.findIndex((s) => !s);
      const { a, b } = board.pairs[last];
      return { a, b, answer: null };
    },

    record(res) { state[last] = res.correct ? "done" : "shown"; sel = null; },

    feedback(r) {
      const { a, b } = board.pairs[last];
      return `${grid(false)}
        <div role="status">${r.correct ? fbOk(`${op(a, b)} = ${r.expected}`) : fbMiss(`¡Casi! ${op(a, b)} es ${r.expected}`)}</div>`;
    },
  });
}
