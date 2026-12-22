// Sonidos: éxito breve al acertar y fanfarria al terminar la sesión. Se apagan en Configuración.
import { prefs } from "./state.js";

const ok = new Audio("assets/apple-pay.mp3");
const end = new Audio("assets/game-success-3.mp3");
ok.preload = end.preload = "auto";

function play(audio) {
  if (!prefs.sound) return;
  audio.currentTime = 0;
  audio.play().catch(() => {});
}

export const playSuccess = () => play(ok);
export const playEnd = () => play(end);
