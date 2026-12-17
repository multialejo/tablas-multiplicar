// 2b · Configuración global (2c: descartar cambios al salir)
import { api } from "../api.js";
import { screen, topbar } from "../ui.js";

const MIN = 5, MAX = 30;
const TABLES = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10];

export async function render(root) {
  const saved = await api.settings();
  const draft = {
    tables_mode: saved.tables_mode,
    tables_manual: new Set(saved.tables_manual),
    questions_per_game: saved.questions_per_game,
  };
  const recommended = saved.recommended;

  const same = (a, b) => a.size === b.size && [...a].every((x) => b.has(x));
  const dirty = () =>
    draft.tables_mode !== saved.tables_mode ||
    draft.questions_per_game !== saved.questions_per_game ||
    !same(draft.tables_manual, new Set(saved.tables_manual));
  const valid = () => draft.tables_mode !== "manual" || draft.tables_manual.size > 0;

  async function save() {
    await api.saveSettings({
      tables_mode: draft.tables_mode,
      tables_manual: [...draft.tables_manual],
      questions_per_game: draft.questions_per_game,
    });
    location.hash = "#seleccion";
  }

  function showForm() {
    screen(root, `
      ${topbar("Configuración")}
      <div class="body">
        <div><h3>Tablas</h3>
          <button type="button" class="check-row" role="checkbox" data-mode="recommended">
            <span class="box" aria-hidden="true"></span><span>Recomendadas</span><span class="tag">${recommended.join(", ")}</span>
          </button>
          <button type="button" class="check-row" role="checkbox" data-mode="all">
            <span class="box" aria-hidden="true"></span><span>Seleccionar todas</span><span class="tag">10</span>
          </button>
          <div class="chips" role="group" aria-label="Tablas elegidas a mano" style="margin-top:var(--s1)">
            ${TABLES.map((t) => `<button type="button" class="chip" data-t="${t}">${t}</button>`).join("")}
          </div>
          <div class="chips-meta">
            <p class="muted small" id="hint"></p>
            <p class="muted small" id="count" aria-live="polite"></p>
          </div>
        </div>
        <div><h3 id="q-label">Preguntas por partida</h3>
          <div class="stepper" role="group" aria-labelledby="q-label">
            <button type="button" class="step" data-d="-1" aria-label="Menos preguntas">−</button>
            <output aria-live="polite"></output>
            <button type="button" class="step" data-d="1" aria-label="Más preguntas">+</button>
          </div>
        </div>
        <div class="grow"></div>
        <button type="button" class="btn primary" id="save">Guardar</button>
      </div>`, { title: "Configuración" });

    // ← con cambios sin guardar pasa a 2c
    const back = document.createElement("button");
    back.type = "button"; back.className = "back link"; back.textContent = "←";
    back.setAttribute("aria-label", "Volver");
    back.onclick = () => (dirty() ? showDiscard() : (location.hash = "#seleccion"));
    root.querySelector(".topbar .back").replaceWith(back);

    root.querySelectorAll(".check-row").forEach((row) => {
      row.onclick = () => {
        const m = row.dataset.mode;
        draft.tables_mode = draft.tables_mode === m ? "manual" : m; // se excluyen entre sí
        update();
      };
    });
    root.querySelectorAll(".chip").forEach((chip) => {
      chip.onclick = () => {
        const t = Number(chip.dataset.t);
        draft.tables_manual.has(t) ? draft.tables_manual.delete(t) : draft.tables_manual.add(t);
        update();
      };
    });
    root.querySelectorAll(".step").forEach((b) => {
      b.onclick = () => {
        draft.questions_per_game = Math.min(MAX, Math.max(MIN, draft.questions_per_game + Number(b.dataset.d)));
        update();
      };
    });
    root.querySelector("#save").onclick = save;
    update();
  }

  function update() {
    const manual = draft.tables_mode === "manual";
    root.querySelectorAll(".check-row").forEach((row) => {
      const on = draft.tables_mode === row.dataset.mode;
      row.setAttribute("aria-checked", String(on));
      row.querySelector(".box").classList.toggle("on", on);
    });
    const chips = root.querySelector(".chips");
    chips.classList.toggle("disabled", !manual);
    chips.setAttribute("aria-disabled", String(!manual));
    chips.querySelectorAll(".chip").forEach((c) => {
      const on = draft.tables_manual.has(Number(c.dataset.t));
      c.classList.toggle("on", on);
      c.setAttribute("aria-pressed", String(on));
      c.disabled = !manual;
    });
    const n = draft.tables_manual.size;
    root.querySelector("#hint").textContent = !manual
      ? "Desmarca las opciones de arriba para elegir a mano."
      : n === 0 ? "Elige al menos una tabla" : "";
    root.querySelector("#count").textContent = manual ? `${n} de 10` : "";
    root.querySelector(".stepper output").textContent = draft.questions_per_game;
    root.querySelector('.step[data-d="-1"]').disabled = draft.questions_per_game <= MIN;
    root.querySelector('.step[data-d="1"]').disabled = draft.questions_per_game >= MAX;
    root.querySelector("#save").disabled = !dirty() || !valid();
  }

  function showDiscard() {
    screen(root, `
      ${topbar("Configuración")}
      <div class="body">
        <div class="grow"></div>
        <h2 class="center">¿Descartar los cambios?</h2>
        <div class="grow"></div>
        <button type="button" class="btn primary" id="save" ${valid() ? "" : "disabled"}>Guardar</button>
        <a class="link center" href="#seleccion">Descartar</a>
      </div>`, { title: "Configuración" });
    root.querySelector("#save").onclick = save;
  }

  showForm();
}
