// Cliente de la API del motor.
async function req(method, path, body) {
  const res = await fetch(`/api${path}`, {
    method,
    headers: body ? { "Content-Type": "application/json" } : {},
    body: body ? JSON.stringify(body) : undefined,
  });
  if (!res.ok) throw new Error(`${method} ${path}: ${res.status}`);
  return res.status === 204 ? null : res.json();
}

export const api = {
  home: () => req("GET", "/home"),
  settings: () => req("GET", "/settings"),
  saveSettings: (s) => req("PUT", "/settings", s),
  games: () => req("GET", "/games"),
  startSession: (game) => req("POST", "/sessions", { game }),
  next: (id) => req("GET", `/sessions/${id}/next`),
  attempt: (id, a) => req("POST", `/sessions/${id}/attempts`, a),
  complete: (id, activeMs) => req("POST", `/sessions/${id}/complete`, { active_ms: Math.round(activeMs) }),
  discard: (id) => req("POST", `/sessions/${id}/discard`),
  progress: () => req("GET", "/progress"),
};
