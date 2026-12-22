#!/usr/bin/env bash
# Abre el juego desde el menú de apps: arranca el servidor si no está corriendo
# y abre la app en una ventana propia (o en el navegador por defecto).
cd "$(dirname "$(readlink -f "$0")")/.." || exit 1

# Las sesiones de escritorio no siempre cargan el PATH de la shell del usuario.
export PATH="$HOME/.local/bin:$HOME/.cargo/bin:$PATH"

PORT="${PORT:-17865}"
URL="http://127.0.0.1:$PORT/"
APP="Tablas de multiplicar"

notify() {
  command -v notify-send >/dev/null && notify-send -u critical "$APP" "$1"
  echo "$APP: $1" >&2
}

is_up() {
  if command -v curl >/dev/null; then
    curl -fs -o /dev/null --max-time 2 "${URL}api/games"
  else
    (exec 3<>"/dev/tcp/127.0.0.1/$PORT") 2>/dev/null
  fi
}

if ! is_up; then
  if ! command -v uv >/dev/null; then
    notify "No se encontró 'uv'. Instálalo para poder arrancar el juego."
    exit 1
  fi
  mkdir -p data
  setsid scripts/run.sh >data/server.log 2>&1 </dev/null &
  for _ in $(seq 1 66); do
    is_up && break
    sleep 0.3
  done
  if ! is_up; then
    notify "No se pudo arrancar el servidor (ver data/server.log)."
    exit 1
  fi
fi

for b in google-chrome-stable google-chrome chromium chromium-browser \
  brave brave-browser microsoft-edge-stable vivaldi; do
  if command -v "$b" >/dev/null; then
    setsid "$b" --app="$URL" >/dev/null 2>&1 </dev/null &
    exit 0
  fi
done

exec xdg-open "$URL"
