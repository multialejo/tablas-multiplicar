#!/usr/bin/env bash
# Añade "Tablas de multiplicar" al menú de apps de esta cuenta (cualquier escritorio
# que siga el estándar freedesktop). Uso: scripts/install-launcher.sh [--remove]
# Si mueves la carpeta del proyecto, vuelve a ejecutarlo.
set -euo pipefail

ROOT="$(cd "$(dirname "$(readlink -f "$0")")/.." && pwd)"
DATA="${XDG_DATA_HOME:-$HOME/.local/share}"
ID="tablas-multiplicar"
DESKTOP="$DATA/applications/$ID.desktop"
ICON="$DATA/icons/hicolor/scalable/apps/$ID.svg"

refresh() {
  if command -v update-desktop-database >/dev/null; then
    update-desktop-database "$DATA/applications" >/dev/null 2>&1 || true
  fi
  if command -v gtk-update-icon-cache >/dev/null; then
    gtk-update-icon-cache -f -t "$DATA/icons/hicolor" >/dev/null 2>&1 || true
  fi
}

if [[ ${1:-} == --remove ]]; then
  rm -f "$DESKTOP" "$ICON"
  refresh
  echo "Lanzador eliminado."
  exit 0
fi

# Valor de Exec entre comillas según la especificación: escapar \ " ` $ y doblar %.
exec_arg() {
  local s
  # shellcheck disable=SC2016  # literal patterns
  s=$(printf '%s' "$1" | sed -e 's/\\/\\\\/g' -e 's/"/\\"/g' -e 's/`/\\`/g' -e 's/\$/\\$/g' -e 's/%/%%/g')
  printf '"%s"' "$s"
}

mkdir -p "$(dirname "$DESKTOP")" "$(dirname "$ICON")"
chmod +x "$ROOT/scripts/launch.sh" "$ROOT/scripts/run.sh"
cp "$ROOT/static/assets/icon.svg" "$ICON"

cat >"$DESKTOP" <<EOF
[Desktop Entry]
Type=Application
Name=Tablas de multiplicar
Comment=Practicar las tablas jugando
Exec=$(exec_arg "$ROOT/scripts/launch.sh")
Icon=$ID
Terminal=false
Categories=Education;
StartupWMClass=127.0.0.1
EOF

if command -v desktop-file-validate >/dev/null; then
  desktop-file-validate "$DESKTOP"
fi
refresh
echo "Lanzador instalado: $DESKTOP"
