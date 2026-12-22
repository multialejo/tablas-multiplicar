// Estado en memoria compartido entre pantallas (no persiste al recargar).
export const session = { summary: null, game: null };

/** Preferencias que se usan fuera de Configuración (se cargan al arrancar y al guardar). */
export const prefs = { sound: true };
