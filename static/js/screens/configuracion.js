// 2b · Configuración global (2b′: Elegir tablas · 2c: descartar cambios al salir)
import { api } from "../api.js";
import { prefs } from "../state.js";
import { backButton, screen, topbar } from "../ui.js";

const MIN = 5, MAX = 30;
const TABLES = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10];
const MODES = [["recommended", "Recomendadas"], ["all", "Todas"], ["manual", "Elegir"]];
const TIMES = [[null, "Sin límite"], [20, "20 s"], [10, "10 s"]];

/** "2, 3, 6 y 7" */
const list = (xs) => (xs.length > 1 ? `${xs.slice(0, -1).join(", ")} y ${xs.at(-1)}` : String(xs[0] ?? ""));

const radios = (name, opts) => opts.map(([v, label]) =>
  `<button type="button" class="chip" role="radio" data-${name}="${v}">${label}</button>`).join("");

/** Radiogroup accesible: un solo tabindex y flechas para moverse (y elegir). */
function radiogroup(group, onPick) {
  const items = [...group.querySelectorAll('[role="radio"]')];
  items.forEach((el, i) => {
    el.onclick = () => onPick(el);
    el.onkeydown = (e) => {
      const d = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[e.key];
      if (!d) return;
      e.preventDefault();
      const next = items[(i + d + items.length) % items.length];
      next.focus();
      onPick(next);
    };
  });
}

function syncRadios(group, isOn) {
  group.querySelectorAll('[role="radio"]').forEach((el) => {
    const on = isOn(el);
    el.classList.toggle("on", on);
    el.setAttribute("aria-checked", String(on));
    el.tabIndex = on ? 0 : -1;
  });
}

export async function render(root) {
  const saved = await api.settings();
  const draft = {
    tables_mode: saved.tables_mode,
    // Primera vez en Elegir: las recomendadas
    tables_manual: new Set(saved.tables_mode === "manual" ? saved.tables_manual : saved.recommended),
    questions_per_game: saved.questions_per_game,
    time_limit_s: saved.time_limit_s,
    sound: saved.sound,
  };
  const recommended = saved.recommended;

  const same = (a, b) => a.size === b.size && [...a].every((x) => b.has(x));
  const dirty = () =>
    draft.tables_mode !== saved.tables_mode ||
    draft.questions_per_game !== saved.questions_per_game ||
    draft.time_limit_s !== saved.time_limit_s ||
    draft.sound !== saved.sound ||
    (draft.tables_mode === "manual" && !same(draft.tables_manual, new Set(saved.tables_manual)));
  const valid = () => draft.tables_mode !== "manual" || draft.tables_manual.size > 0;

  async function save() {
    const manual = draft.tables_manual.size ? [...draft.tables_manual] : saved.tables_manual; // se recuerda lo elegido
    const r = await api.saveSettings({
      tables_mode: draft.tables_mode,
      tables_manual: manual,
      questions_per_game: draft.questions_per_game,
      time_limit_s: draft.time_limit_s,
      sound: draft.sound,
    });
    prefs.sound = r.sound;
    location.hash = "#seleccion";
  }

  function withBack(label, onBack) {
    const b = document.createElement("template");
    b.innerHTML = backButton(label);
    const btn = b.content.firstElementChild;
    btn.onclick = onBack;
    root.querySelector(".topbar .back").replaceWith(btn);
  }

  function showForm() {
    screen(root, `
      ${topbar("Configuración")}
      <div class="body">
        <div><h3 id="t-label">Tablas</h3>
          <div class="chips three" role="radiogroup" aria-labelledby="t-label" id="modes">${radios("mode", MODES)}</div>
          <div class="chips" role="group" aria-label="Tablas elegidas" id="picks" style="margin-top:var(--s1)">
            ${TABLES.map((t) => `<button type="button" class="chip" role="checkbox" data-t="${t}">${t}</button>`).join("")}
          </div>
          <p class="muted" style="margin-top:var(--s1)" id="hint" aria-live="polite"></p>
        </div>
        <div><h3 id="q-label">Preguntas por partida</h3>
          <div class="stepper" role="group" aria-labelledby="q-label">
            <button type="button" class="step" data-d="-1" aria-label="Menos preguntas">−</button>
            <output aria-live="polite"></output>
            <button type="button" class="step" data-d="1" aria-label="Más preguntas">+</button>
          </div>
        </div>
        <div><h3 id="time-label">Tiempo por pregunta</h3>
          <div class="chips three" role="radiogroup" aria-labelledby="time-label" id="times">${radios("time", TIMES)}</div>
        </div>
        <div><h3>Sonido</h3>
          <button type="button" class="check-row" role="checkbox" id="sound">
            <span class="box" aria-hidden="true"></span><span>Sonidos de acierto y final</span>
          </button>
        </div>
        <div class="grow"></div>
        <button type="button" class="btn primary" id="save">Guardar</button>
      </div>`, { cls: "config", title: "Configuración" });

    // ← con cambios sin guardar pasa a 2c
    withBack("Volver", () => (dirty() ? showDiscard() : (location.hash = "#seleccion")));

    radiogroup(root.querySelector("#modes"), (el) => { draft.tables_mode = el.dataset.mode; update(); });
    radiogroup(root.querySelector("#times"), (el) => {
      draft.time_limit_s = el.dataset.time === "null" ? null : Number(el.dataset.time);
      update();
    });
    root.querySelectorAll("#picks .chip").forEach((chip) => {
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
    root.querySelector("#sound").onclick = () => { draft.sound = !draft.sound; update(); };
    root.querySelector("#save").onclick = save;
    update();
  }

  function update() {
    const manual = draft.tables_mode === "manual";
    syncRadios(root.querySelector("#modes"), (el) => el.dataset.mode === draft.tables_mode);
    syncRadios(root.querySelector("#times"), (el) => el.dataset.time === String(draft.time_limit_s));

    // Los números solo con Elegir; ocultos se recuerdan
    const picks = root.querySelector("#picks");
    picks.hidden = !manual;
    picks.querySelectorAll(".chip").forEach((c) => {
      const on = draft.tables_manual.has(Number(c.dataset.t));
      c.classList.toggle("on", on);
      c.setAttribute("aria-checked", String(on));
    });
    const n = draft.tables_manual.size;
    root.querySelector("#hint").textContent =
      draft.tables_mode === "recommended" ? `Las que más cuestan: ${list(recommended)}.`
      : draft.tables_mode === "all" ? "Del 1 al 10."
      : n === 0 ? "Elige al menos una tabla" : `${n} de 10`;

    root.querySelector(".stepper output").textContent = draft.questions_per_game;
    root.querySelector('.step[data-d="-1"]').disabled = draft.questions_per_game <= MIN;
    root.querySelector('.step[data-d="1"]').disabled = draft.questions_per_game >= MAX;

    const sound = root.querySelector("#sound");
    sound.setAttribute("aria-checked", String(draft.sound));
    sound.querySelector(".box").classList.toggle("on", draft.sound);

    root.querySelector("#save").disabled = !dirty() || !valid();
  }

  function showDiscard() {
    screen(root, `
      ${topbar("Configuración")}
      <div class="body confirm">
        <div class="grow"></div>
        <h2 class="center">Tienes cambios sin guardar</h2>
        <button type="button" class="btn primary" id="save" ${valid() ? "" : "disabled"}>Guardar</button>
        <a class="link center" href="#seleccion">Descartar</a>
        <div class="grow"></div>
      </div>`, { cls: "config fixed", title: "Configuración" });
    // ← "Seguir editando": vuelve al formulario sin perder los cambios
    withBack("Seguir editando", showForm);
    root.querySelector("#save").onclick = save;
  }

  showForm();
}
