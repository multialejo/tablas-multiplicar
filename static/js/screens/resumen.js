// 5 · Resumen de sesión
import { playEnd } from "../sound.js";
import { session } from "../state.js";
import { STATUS, fmtDuration, fmtSeconds, icon, op, screen, topbar } from "../ui.js";

const dot = (st) => `<i class="k dot ${STATUS[st].cls}"></i>`;
const cap = (s) => s[0].toUpperCase() + s.slice(1);

function row(item, improved) {
  const [a, b] = item.shown;
  const label = improved
    ? `De ${STATUS[item.before].label} a ${STATUS[item.after].label}`
    : "Refuerzo";
  const marks = improved ? `${dot(item.before)}→${dot(item.after)}` : dot(item.after);
  return `<div class="row"><span>${op(a, b)}</span><span class="states" role="img" aria-label="${cap(label)}">${marks}</span></div>`;
}

export function render(root) {
  const s = session.summary;
  if (!s) return void location.replace("#inicio");
  const stars = "★".repeat(s.stars) + "☆".repeat(3 - s.stars);
  const lists = [
    s.improved.length ? `<h3>Mejoraron</h3>${s.improved.map((x) => row(x, true)).join("")}` : "",
    s.reinforce.length ? `<h3>Por reforzar</h3>${s.reinforce.map((x) => row(x, false)).join("")}` : "",
  ].join("");
  screen(root, `
    ${topbar("Sesión terminada")}
    <div class="body">
      <p class="stars" role="img" aria-label="${s.stars} de 3 estrellas">${stars.split("").join(" ")}</p>
      <div class="stats card">
        <div class="stat"><b>${s.correct}/${s.total}</b><span>Aciertos</span></div>
        <div class="stat"><b>${fmtDuration(s.duration_ms)}</b><span>Tiempo</span></div>
        <div class="stat"><b>${fmtSeconds(s.mean_ms)}</b><span>Media</span></div>
      </div>
      ${lists
        ? `<div class="card scroll" tabindex="0" role="region" aria-label="Hechos de la sesión">${lists}</div>`
        : `<p class="muted center small">El mapa de progreso se actualiza con cada sesión completada.</p><div class="grow"></div>`}
      <div class="actions-row">
        <a class="btn primary act" href="#${session.game || "seleccion"}">${icon("ico-retry")}Reintentar</a>
        <a class="btn nav act" href="#inicio">${icon("ico-home")}Volver a inicio</a>
      </div>
    </div>`, { cls: "fixed resumen", title: "Sesión terminada" });
  // Solo al llegar desde la sesión, no al volver a esta pantalla
  if (!s.played) { s.played = true; playEnd(); }
}
