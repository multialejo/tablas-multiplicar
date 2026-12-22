# Tablas de multiplicar

Coleccion de juegos para practicar las tablas (trivia, verdadero o falso, completado y relacionar). En cada sesion de practica se registra cada  respuesta, se calcula el dominio de cada combinación (semáforo) y se elige la siguiente pregunta con [el sistema de repaso espaciado de Leitner.](https://es.wikipedia.org/wiki/Sistema_de_Leitner)

![image-20261222172625382](./static/assets/image-20261222172625382.png)

**Cómo aprende el juego:** cada combinación (por ejemplo 7×8) vive en una "caja" según qué tan segura la sabes. Si la aciertas, sube de caja y te la preguntamos con menos frecuencia; si fallas, vuelve a la primera y reaparece pronto. Así dedicas el tiempo a lo que todavía cuesta y no a repetir lo que ya dominas. El mapa de arriba muestra ese avance: verde es lo dominado, amarillo lo que va en proceso y rojo lo que necesita refuerzo.

## Arrancar

```bash
uv sync
scripts/run.sh            
```

### Abrir desde el menú de apps

```bash
scripts/install-launcher.sh           
```

Funciona en cualquier escritorio Linux que siga el estándar freedesktop (GNOME, KDE, Hyprland…).

![image-20261222172400661](./static/assets/image-20261222172400661.png)

Al abrirlo, `scripts/launch.sh` arranca el servidor si no está corriendo (log en `data/server.log`)
y abre el juego en una ventana propia si hay un navegador tipo Chromium; si no, en el navegador
por defecto. El servidor sigue activo al cerrar la ventana (así los móviles siguen pudiendo
entrar); para pararlo: `pkill -f "uvicorn app.main"`. 

Quitar el lanzador:`scripts/install-launcher.sh --remove`. Si mueves la carpeta del proyecto, vuelve a instalarlo.

## Estructura

| Ruta | Qué hay |
|---|---|
| `app/engine/` | Lógica pura: hechos, semáforo, cajas Leitner, selección, opciones de Trivia, cartas V/F, rondas de Completar y Relación, resumen, racha, recomendadas |
| `app/repo.py` | SQLite + reglas que combinan motor y datos (sesiones, intentos, progreso) |
| `app/api.py` | API REST en `/api` |
| `static/` | Frontend vanilla (SPA por hash, mismas rutas que los wireframes). `js/game.js` es el armazón común de los juegos |

