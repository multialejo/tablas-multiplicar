// Router por hash: mismas rutas que los wireframes.
import { errorBox, loading } from "./ui.js";
import { api } from "./api.js";
import { prefs } from "./state.js";
import * as inicio from "./screens/inicio.js";
import * as practica from "./screens/practica.js";
import * as configuracion from "./screens/configuracion.js";
import * as trivia from "./screens/trivia.js";
import * as vf from "./screens/vf.js";
import * as completar from "./screens/completar.js";
import * as memoria from "./screens/memoria.js";
import * as resumen from "./screens/resumen.js";
import * as progreso from "./screens/progreso.js";

const routes = {
  inicio,
  seleccion: practica,
  "seleccion-elegir": configuracion,
  trivia,
  vf,
  completar,
  memoria,
  resumen,
  progreso,
};

const root = document.getElementById("app");
let cleanup = null;
let renderId = 0;

async function render() {
  const name = location.hash.slice(1) || "inicio";
  const mod = routes[name];
  if (!mod) return void location.replace("#inicio");
  if (cleanup) { try { cleanup(); } catch {} cleanup = null; }
  const id = ++renderId;
  loading(root);
  try {
    const c = await mod.render(root, { isCurrent: () => id === renderId });
    if (id === renderId) cleanup = c || null;
    else if (c) c();
  } catch (err) {
    console.error(err);
    if (id === renderId) errorBox(root);
  }
}

// Preferencias globales (sonido): sin bloquear el arranque.
api.settings().then((st) => (prefs.sound = st.sound)).catch(() => {});

window.addEventListener("hashchange", render);
render();
