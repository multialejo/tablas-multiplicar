// Único sonido de la app: éxito breve al acertar.
const ok = new Audio("assets/success.mp3");
ok.preload = "auto";

export function playSuccess() {
  ok.currentTime = 0;
  ok.play().catch(() => {});
}
