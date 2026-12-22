// 2 · Práctica: menú de juegos. Un toque en la tarjeta empieza el juego.
import { api } from "../api.js";
import { icon, screen, topbar } from "../ui.js";

export async function render(root) {
  const games = await api.games();
  const gear = `<a class="icon-btn" href="#seleccion-elegir" aria-label="Configuración">${icon("ico-gear")}</a>`;
  screen(root, `
    ${topbar("Escoge un juego", { back: "#inicio", right: gear })}
    <div class="body">
      <nav class="games" aria-label="Juegos">
        ${games.map((g) => `<a class="game" href="#${g.id}">${icon(`game-${g.id}`, "0 0 100 100")}<span>${g.name}</span></a>`).join("")}
      </nav>
    </div>`, { cls: "practica", title: "Práctica" });
}
