// Utilidades de interfaz compartidas por las pantallas.
export const STATUS = {
  verde: { cls: "g", label: "dominada" },
  amarillo: { cls: "y", label: "en proceso" },
  rojo: { cls: "r", label: "necesita refuerzo" },
  gris: { cls: "n", label: "sin datos" },
};

export const icon = (id, viewBox = "0 0 24 24") =>
  `<svg viewBox="${viewBox}" aria-hidden="true"><use href="#${id}"/></svg>`;

/** Barra superior: ← volver · título · espacio o botón de ícono. */
export const backButton = (label = "Volver") =>
  `<button type="button" class="back" aria-label="${label}">${icon("ico-back")}</button>`;

export function topbar(title, { back = null, backLabel = "Volver", right = "" } = {}) {
  const b = back
    ? `<a class="back" href="${back}" aria-label="${backLabel}">${icon("ico-back")}</a>`
    : `<span class="back"></span>`;
  return `<header class="topbar">${b}<span class="title">${title}</span>${right || '<span class="spacer"></span>'}</header>`;
}

export function screen(root, html, { cls = "", title } = {}) {
  root.innerHTML = `<section class="screen ${cls}">${html}</section>`;
  if (title) document.title = `${title} · Tablas de multiplicar`;
  return root.firstElementChild;
}

export const loading = (root) => (root.innerHTML = `<div class="loading">Cargando…</div>`);

export const op = (a, b) => `${a} × ${b}`;

export function plural(n, one, many) {
  return `${n} ${n === 1 ? one : many}`;
}

export function fmtDuration(ms) {
  const s = Math.round(ms / 1000);
  return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;
}

export function fmtSeconds(ms) {
  return ms == null ? "—" : `${(ms / 1000).toLocaleString("es", { maximumFractionDigits: 1, minimumFractionDigits: 1 })} s`;
}

export function errorBox(root) {
  root.innerHTML = `<section class="screen">${topbar("Error", { back: "#inicio" })}
    <div class="body"><div class="grow"></div>
    <div class="empty">No se pudo conectar con el servidor.<br>Revisa que esté encendido y vuelve a intentarlo.</div>
    <div class="grow"></div><button class="btn primary" type="button" id="retry">Reintentar</button></div></section>`;
  root.querySelector("#retry").onclick = () => location.reload();
}
