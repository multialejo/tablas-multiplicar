// 8 · Completar la tabla · 8b Acierto · 8c Fallo
// Cada hueco es una pregunta con su propia barra; se rellenan en orden con el pad integrado.
import { fbMiss, fbOk, runGame } from "../game.js";
import { op } from "../ui.js";

const MAX_DIGITS = 3;
const KS = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10];

export function render(root, opts) {
  let round = null;   // { table, holes: [b…] }
  let pos = 0;        // hueco activo (índice en holes)
  let typed = "";     // lo escrito en el hueco activo
  let marks = {};     // b → "done" | "shown"

  const active = () => round.holes[pos];

  /** Tabla en 2 columnas (×1…×5 | ×6…×10). `live`: hay un hueco activo. */
  function table(live) {
    const t = round.table;
    const cells = KS.map((k) => {
      const label = op(t, k);
      const v = t * k;
      if (!round.holes.includes(k)) return `<div class="cell"><span>${label}</span><b>${v}</b></div>`;
      if (marks[k] === "done") return `<div class="cell done" aria-label="${t} por ${k}: ${v}, correcto"><span>${label}</span><b>${v}</b></div>`;
      if (marks[k] === "shown") return `<div class="cell shown" aria-label="${t} por ${k}: la respuesta es ${v}"><span>${label}</span><b>${v}</b></div>`;
      if (live && k === active()) {
        return `<div class="cell hole on" aria-label="${t} por ${k}: hueco activo${typed ? `, escrito ${typed}` : ""}"><span>${label}</span><b class="slot" id="slot">${typed || "&nbsp;"}</b></div>`;
      }
      return `<div class="cell hole" aria-label="${t} por ${k}: hueco"><span>${label}</span><b class="slot">&nbsp;</b></div>`;
    }).join("");
    return `<h2>Tabla del ${t}</h2><div class="tbl" role="group" aria-label="Tabla del ${t}">${cells}</div>`;
  }

  /** Refresca el hueco activo y OK sin redibujar la pantalla. */
  function paint() {
    const slot = document.getElementById("slot");
    if (!slot) return;
    slot.innerHTML = typed || "&nbsp;";
    const k = active();
    slot.closest(".cell").setAttribute("aria-label", `${round.table} por ${k}: hueco activo${typed ? `, escrito ${typed}` : ""}`);
    document.getElementById("ok").disabled = !typed;
  }

  function press(key, answer) {
    if (key === "ok") {
      if (typed) answer({ a: round.table, b: active(), answer: Number(typed) });
      return;
    }
    if (key === "del") typed = typed.slice(0, -1);
    else if (typed.length < MAX_DIGITS) typed = (typed + key).replace(/^0+(?=\d)/, "");
    paint();
  }

  return runGame(root, opts, {
    id: "completar",
    title: "Completar la tabla",
    exitTitle: "¿Salir de Completar la tabla?",
    cls: "board",

    async next({ api, sid }) {
      typed = "";
      if (round && pos + 1 < round.holes.length) return void pos++;
      // Al terminar los huecos de la tabla, otra tabla
      round = await api.next(sid);
      pos = 0;
      marks = {};
    },

    question: () => `
      ${table(true)}
      <div class="grow"></div>
      <div class="pad" role="group" aria-label="Teclado numérico">
        ${[1, 2, 3, 4, 5, 6, 7, 8, 9].map((d) => `<button type="button" class="btn" data-k="${d}">${d}</button>`).join("")}
        <button type="button" class="btn" data-k="del" aria-label="Borrar">⌫</button><button type="button" class="btn" data-k="0">0</button><button type="button" class="btn primary" data-k="ok" id="ok" disabled>OK</button>
      </div>`,

    bind(root, { answer }) {
      root.querySelectorAll(".pad .btn").forEach((b) => (b.onclick = () => press(b.dataset.k, answer)));
      paint(); // al volver de la confirmación, conserva lo escrito
    },

    timeout: () => ({ a: round.table, b: active(), answer: null }),

    record(res) { marks[active()] = res.correct ? "done" : "shown"; },

    feedback: (r) => `
      ${table(false)}
      <div role="status">${r.correct ? fbOk(r.expected) : fbMiss(`¡Casi! ${op(round.table, active())} es ${r.expected}`)}</div>`,

    // Teclado físico: cifras, Retroceso y Enter
    key(e, { answer }) {
      if (/^\d$/.test(e.key)) press(e.key, answer);
      else if (e.key === "Backspace") press("del", answer);
      else if (e.key === "Enter" && !e.target.closest?.("button, a")) press("ok", answer);
    },
  });
}
