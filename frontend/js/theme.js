// Gestión compartida de tema (Modo Claro Editorial / Modo Noche) en localStorage.
const Theme = (() => {
  const STORAGE_KEY = "pokedex_theme";

  function getPreferred() {
    const saved = localStorage.getItem(STORAGE_KEY);
    if (saved === "light" || saved === "dark") return saved;
    return window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches
      ? "dark"
      : "light";
  }

  function apply(theme) {
    document.documentElement.dataset.theme = theme;
    document.querySelectorAll("[data-theme-toggle]").forEach((btn) => {
      const isDark = theme === "dark";
      btn.setAttribute("aria-pressed", String(isDark));
      btn.innerHTML = isDark
        ? '<span aria-hidden="true">☀️</span><span>Modo día</span>'
        : '<span aria-hidden="true">🌙</span><span>Modo noche</span>';
    });
  }

  function toggle() {
    const next = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
    localStorage.setItem(STORAGE_KEY, next);
    apply(next);
  }

  function bind() {
    apply(getPreferred());
    document.querySelectorAll("[data-theme-toggle]").forEach((btn) => {
      btn.addEventListener("click", toggle);
    });
  }

  // Aplicar de inmediato para evitar parpadeo antes del DOMContentLoaded.
  document.documentElement.dataset.theme = getPreferred();
  document.addEventListener("DOMContentLoaded", bind);

  return { getPreferred, apply, toggle, bind };
})();
