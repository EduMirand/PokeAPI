// Cliente mínimo para hablar con el backend FastAPI (mismo origen).
const Api = (() => {
  const KEY = "pokedex_token";
  const USER = "pokedex_user";

  const getToken = () => localStorage.getItem(KEY);
  const getUser = () => JSON.parse(localStorage.getItem(USER) || "null");
  const saveSession = (t) => {
    localStorage.setItem(KEY, t.access_token);
    localStorage.setItem(USER, JSON.stringify(t.user));
  };
  const clearSession = () => {
    localStorage.removeItem(KEY);
    localStorage.removeItem(USER);
  };

  // Convierte errores de FastAPI (string o lista de 422) en {campo: mensaje} y un texto general.
  function parseError(status, body) {
    const fields = {};
    let general = "Ocurrió un error inesperado. Intenta de nuevo.";
    if (body && typeof body.detail === "string") {
      general = body.detail;
    } else if (body && Array.isArray(body.detail)) {
      general = "Revisa los campos marcados.";
      for (const e of body.detail) {
        const field = e.loc[e.loc.length - 1];
        const msg = String(e.msg).replace(/^Value error, /, "");
        const key = typeof field === "string" && field !== "body" ? field : "confirm_password";
        fields[key] = fields[key] || msg;
      }
    }
    return { status, general, fields };
  }

  async function request(path, { method = "GET", body, auth = true } = {}) {
    const headers = {};
    if (body) headers["Content-Type"] = "application/json";
    if (auth && getToken()) headers["Authorization"] = `Bearer ${getToken()}`;
    let res;
    try {
      res = await fetch(path, { method, headers, body: body ? JSON.stringify(body) : undefined });
    } catch {
      throw { status: 0, general: "No hay conexión con el servidor.", fields: {} };
    }
    const data = await res.json().catch(() => null);
    if (!res.ok) {
      if (res.status === 401 && auth) {
        clearSession();
        if (!location.pathname.endsWith("index.html") && location.pathname !== "/") location.href = "/index.html";
      }
      throw parseError(res.status, data);
    }
    return data;
  }

  return { getToken, getUser, saveSession, clearSession, request };
})();
