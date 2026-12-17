// 1 · Inicio (1b: racha en 0)
import { api } from "../api.js";
import { icon, plural, screen } from "../ui.js";

export async function render(root) {
  const { streak } = await api.home();
  const zero = streak === 0;
  screen(root, `
    <div class="body home">
      <h1 class="home-title">Tablas de<br><span>multiplicar</span></h1>
      <div class="home-logo">${icon("logo", "0 0 200 200").replace('aria-hidden="true"', 'role="img" aria-label="Logo: Tablas de multiplicar"')}
        ${zero ? '<p class="home-hint">Juega hoy para empezar tu racha</p>' : ""}</div>
      <div class="home-actions">
        <span class="home-chip streak${zero ? " zero" : ""}" role="img" aria-label="Racha: ${plural(streak, "día", "días")}">${icon("ico-fire")}<b>${streak}</b></span>
        <a class="home-play" href="#seleccion">${icon("ico-play")}JUGAR</a>
        <a class="home-chip stats" href="#progreso" aria-label="Estadísticas">${icon("ico-bars")}</a>
      </div>
    </div>`, { title: "Inicio" });
}
