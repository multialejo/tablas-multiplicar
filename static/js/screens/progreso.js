// 6 · Progreso (padres) · 6b estado vacío. Solo lectura.
import { api } from "../api.js";
import { STATUS, plural, screen, topbar } from "../ui.js";

const N = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10];

function heatmap(facts) {
  const st = new Map(facts.map((f) => [`${f.a},${f.b}`, f.status]));
  const get = (a, b) => st.get(a <= b ? `${a},${b}` : `${b},${a}`); // simétrico
  let html = `<span class="ax"></span>${N.map((n) => `<span class="ax">${n}</span>`).join("")}`;
  for (const a of N) {
    html += `<span class="ax">${a}</span>`;
    for (const b of N) {
      const s = STATUS[get(a, b)];
      html += `<span class="c ${s.cls}" role="gridcell" aria-label="${a} por ${b}: ${s.label}">${a * b}</span>`;
    }
  }
  return `<div class="heat" role="grid" aria-label="Mapa de calor de tablas 1 a 10">${html}</div>`;
}

const legend = `<div class="legend">
  <span><i class="k g"></i>Dominada</span>
  <span><i class="k y"></i>En proceso (rayas)</span>
  <span><i class="k r"></i>Refuerzo (puntos)</span>
  <span><i class="k n"></i>Sin datos</span></div>`;

function weekCard(p) {
  const max = Math.max(1, ...p.week.map((d) => d.ops));
  const bars = p.week.map((d) => d.ops
    ? `<div><i style="height:${Math.max(3, Math.round((d.ops / max) * 100))}%" aria-hidden="true"></i><span aria-label="${d.label}: ${d.ops} operaciones">${d.label}</span></div>`
    : `<div><i class="zero" style="height:3%" aria-hidden="true"></i><span aria-label="${d.label}: sin práctica">${d.label}</span></div>`).join("");
  return `<div class="card">
    <h3>Esta semana</h3>
    <p>Practicó <b>${plural(p.week_days, "día", "días")}</b> · <b>${p.week_ops}</b> operaciones · racha <b>${plural(p.streak, "día", "días")}</b></p>
    <div class="bars" style="margin-top:var(--s2)">${bars}</div>
  </div>`;
}

export async function render(root) {
  const p = await api.progress();
  const side = p.has_data
    ? `<div style="display:flex;flex-direction:column;gap:var(--s3)">${weekCard(p)}</div>`
    : `<div class="empty">Aún no hay intentos.<br>El mapa se irá coloreando a medida que se practique.<br><br>
         <a class="btn primary" href="#seleccion">Practicar</a></div>`;
  screen(root, `
    ${topbar("Progreso", { back: "#inicio" })}
    <div class="body">
      <div class="split">
        <div><h3>Mapa de tablas</h3>${heatmap(p.facts)}<div style="margin-top:var(--s1)">${legend}</div></div>
        ${side}
      </div>
    </div>`, { cls: "wide progreso", title: "Progreso" });
}
