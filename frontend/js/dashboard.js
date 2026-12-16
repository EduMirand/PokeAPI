(() => {
  if (!Api.getToken()) { location.replace("/index.html"); return; }

  const $ = (s) => document.querySelector(s);
  const grid = $("#grid"), statusEl = $("#status"), pager = $("#pager"), modal = $("#modal");
  const user = Api.getUser();
  if (user) $("#user-name").textContent = `${user.first_name} ${user.last_name}`;

  $("#logout").onclick = () => { Api.clearSession(); location.href = "/index.html"; };

  const TYPE_COLORS = {
    normal: "#7d7d6b", fire: "#d9531e", water: "#3c78d8", electric: "#b8860b", grass: "#3d8b37",
    ice: "#3d9ca6", fighting: "#a52a2a", poison: "#8e44ad", ground: "#a07a3a", flying: "#5d6fd1",
    psychic: "#d6336c", bug: "#6d8a1f", rock: "#8a7a3a", ghost: "#5a4a8a", dragon: "#4b3fd1",
    dark: "#4a3b34", steel: "#5f7b8c", fairy: "#c2548f",
  };
  const STAT_LABELS = {
    hp: "PS", attack: "Ataque", defense: "Defensa", "special-attack": "At. especial",
    "special-defense": "Def. especial", speed: "Velocidad",
  };

  const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const typeChips = (types) =>
    `<div class="types">${types.map((t) => `<span class="type" style="background:${TYPE_COLORS[t] || "#555"}">${esc(t)}</span>`).join("")}</div>`;

  let state = { q: "", page: 1, pages: 1 };
  let requestId = 0;

  async function load() {
    const id = ++requestId; // descarta respuestas viejas si el usuario sigue escribiendo
    grid.setAttribute("aria-busy", "true");
    grid.innerHTML = Array(6).fill('<div class="skeleton"></div>').join("");
    statusEl.textContent = "Buscando…";
    try {
      const params = new URLSearchParams({ q: state.q, page: state.page });
      const data = await Api.request(`/api/pokemon?${params}`);
      if (id !== requestId) return;
      state.pages = data.pages;
      render(data);
    } catch (err) {
      if (id !== requestId) return;
      grid.innerHTML = `<div class="empty alert alert--error" style="grid-column:1/-1">${esc(err.general)}</div>`;
      statusEl.textContent = "";
      pager.hidden = true;
    } finally {
      if (id === requestId) grid.setAttribute("aria-busy", "false");
    }
  }

  function render(data) {
    const { results, total, page, pages } = data;
    statusEl.textContent = state.q
      ? `${total} resultado${total === 1 ? "" : "s"} para «${state.q}»`
      : `${total} Pokémon en total`;

    if (!results.length) {
      grid.innerHTML = `<div class="empty" style="grid-column:1/-1">No encontramos ningún Pokémon con «${esc(state.q)}». Prueba con otra parte del nombre o con su número.</div>`;
      pager.hidden = true;
      return;
    }
    grid.innerHTML = results.map((p) => `
      <button class="poke" data-name="${esc(p.name)}">
        <img src="${esc(p.image || "")}" alt="${esc(p.name)}" loading="lazy">
        <span class="poke__num">#${String(p.id).padStart(4, "0")}</span>
        <span class="poke__name">${esc(p.name)}</span>
        ${typeChips(p.types)}
      </button>`).join("");

    pager.hidden = pages <= 1;
    $("#page-info").textContent = `Página ${page} de ${pages}`;
    $("#prev").disabled = page <= 1;
    $("#next").disabled = page >= pages;
  }

  // Búsqueda en tiempo real con debounce
  let timer;
  $("#q").addEventListener("input", (e) => {
    clearTimeout(timer);
    timer = setTimeout(() => { state.q = e.target.value.trim(); state.page = 1; load(); }, 300);
  });
  $("#prev").onclick = () => { state.page--; load(); window.scrollTo({ top: 0 }); };
  $("#next").onclick = () => { state.page++; load(); window.scrollTo({ top: 0 }); };

  grid.addEventListener("click", async (e) => {
    const card = e.target.closest(".poke");
    if (!card) return;
    try {
      const p = await Api.request(`/api/pokemon/${encodeURIComponent(card.dataset.name)}`);
      const stats = Object.entries(p.stats).map(([k, v]) => `
        <div class="stat"><span>${esc(STAT_LABELS[k] || k)}</span><b>${v}</b>
        <div class="stat__bar"><i style="width:${Math.min(100, (v / 180) * 100)}%"></i></div></div>`).join("");
      modal.innerHTML = `
        <div class="detail">
          <div class="detail__head">
            <div><span class="poke__num">#${String(p.id).padStart(4, "0")}</span><h3 id="m-title">${esc(p.name)}</h3></div>
            <button class="close" aria-label="Cerrar" id="m-close">×</button>
          </div>
          <img src="${esc(p.image || "")}" alt="${esc(p.name)}">
          ${typeChips(p.types)}
          <div class="facts">
            <div><b>${p.height} m</b><span>Altura</span></div>
            <div><b>${p.weight} kg</b><span>Peso</span></div>
            <div><b>${p.base_experience ?? "—"}</b><span>Exp. base</span></div>
          </div>
          <div><b>Habilidades:</b> ${p.abilities.map(esc).join(", ")}</div>
          <div>${stats}</div>
        </div>`;
      modal.showModal();
      $("#m-close").onclick = () => modal.close();
    } catch (err) {
      statusEl.textContent = err.general;
    }
  });
  modal.addEventListener("click", (e) => { if (e.target === modal) modal.close(); });

  load();
})();
