# Tablas de multiplicar

Motor casero para practicar las tablas del 1 al 10: registra cada intento, calcula el
dominio de cada hecho (semáforo) y elige la siguiente pregunta con repaso espaciado tipo
Leitner. Sobre ese motor hay 4 juegos: Trivia, Verdadero o Falso, Completar la tabla y Relación.

- Especificación: página de Notion "Juegos de multiplicacion".
- Diseño: `../wireframes` (wireframes y `GUIA-UX-UI.md`; si difieren, gana el wireframe).
  Excepción acordada: en el feedback de los juegos, "Continuar" va justo debajo del mensaje
  (lejos del borde inferior, por el botón atrás de Android) y "Salir" queda abajo.
  Ajustes tras la prueba con el niño (también difieren del wireframe): iconos de juegos de 88 px,
  Resumen con "Reintentar" (mismo juego) y "Volver a inicio" en vez de "Otra sesión" y "Salir",
  cartas de Relación más grandes con la elegida resaltada en azul, y la tabla de Completar más
  alta que el pad.

## Arrancar

```bash
uv sync
scripts/run.sh            # http://<IP-del-equipo>:17865 desde cualquier dispositivo de la red de casa
```

Variables: `PORT` (por defecto 17865) y `MULTIPLICAR_DB` (por defecto `data/multiplicar.db`).
Si el móvil no llega, abre el puerto 17865 en el cortafuegos del equipo.

### Abrir desde el menú de apps

```bash
scripts/install-launcher.sh           # una vez por cuenta; añade "Tablas de multiplicar" al menú
```

Funciona en cualquier escritorio Linux que siga el estándar freedesktop (GNOME, KDE, Hyprland…).
Al abrirlo, `scripts/launch.sh` arranca el servidor si no está corriendo (log en `data/server.log`)
y abre el juego en una ventana propia si hay un navegador tipo Chromium; si no, en el navegador
por defecto. El servidor sigue activo al cerrar la ventana (así los móviles siguen pudiendo
entrar); para pararlo: `pkill -f "uvicorn app.main"`. Quitar el lanzador:
`scripts/install-launcher.sh --remove`. Si mueves la carpeta del proyecto, vuelve a instalarlo.

## Configuración

Global para todos los juegos (pantalla Configuración): tablas (Recomendadas · Todas · Elegir),
preguntas por partida (5–30), tiempo por pregunta (Sin límite · 20 s · 10 s; cada sesión guarda
el suyo) y sonido. Las columnas nuevas se añaden solas a una base antigua al arrancar (`db.migrate`).

## Pruebas

```bash
uv run pytest
```

## Estructura

| Ruta | Qué hay |
|---|---|
| `app/engine/` | Lógica pura: hechos, semáforo, cajas Leitner, selección, opciones de Trivia, cartas V/F, rondas de Completar y Relación, resumen, racha, recomendadas |
| `app/repo.py` | SQLite + reglas que combinan motor y datos (sesiones, intentos, progreso) |
| `app/api.py` | API REST en `/api` |
| `static/` | Frontend vanilla (SPA por hash, mismas rutas que los wireframes). `js/game.js` es el armazón común de los juegos |

## Datos

Todo vive en un único archivo SQLite. **Respaldo** = copiar `data/multiplicar.db` con el
servidor detenido. La tabla `attempts` es la fuente de verdad; `fact_state` (cajas) es una
caché que se puede reconstruir desde el historial (`Store.rebuild_fact_state`).
