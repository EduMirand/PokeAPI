(() => {
  if (!Api.getToken()) { location.replace("/index.html"); return; }

  const $ = (s) => document.querySelector(s);
  const grid = $("#grid"), statusEl = $("#status"), pager = $("#pager"), modal = $("#modal");
  const qInput = $("#q"), clearBtn = $("#clear-q"), regionBox = $("#region-filters");
  const user = Api.getUser();
  if (user) $("#user-name").textContent = `${user.first_name} ${user.last_name}`;

  $("#logout").onclick = () => { Api.clearSession(); location.href = "/index.html"; };

  const TYPE_COLORS = {
    normal: "#7d7d6b", fire: "#d9531e", water: "#3c78d8", electric: "#b8860b", grass: "#3d8b37",
    ice: "#3d9ca6", fighting: "#a52a2a", poison: "#8e44ad", ground: "#a07a3a", flying: "#5d6fd1",
    psychic: "#d6336c", bug: "#6d8a1f", rock: "#8a7a3a", ghost: "#5a4a8a", dragon: "#4b3fd1",
    dark: "#4a3b34", steel: "#5f7b8c", fairy: "#c2548f",
  };
  const TYPE_NAMES_ES = {
    normal: "Normal", fire: "Fuego", water: "Agua", electric: "Eléctrico", grass: "Planta",
    ice: "Hielo", fighting: "Lucha", poison: "Veneno", ground: "Tierra", flying: "Volador",
    psychic: "Psíquico", bug: "Bicho", rock: "Roca", ghost: "Fantasma", dragon: "Dragón",
    dark: "Siniestro", steel: "Acero", fairy: "Hada",
  };
  const STAT_LABELS = {
    hp: "PS", attack: "Ataque", defense: "Defensa", "special-attack": "At. especial",
    "special-defense": "Def. especial", speed: "Velocidad",
  };
  const REGION_LABELS = {
    "": "todas las regiones", kanto: "Gen I · Kanto", johto: "Gen II · Johto", hoenn: "Gen III · Hoenn",
    sinnoh: "Gen IV · Sinnoh", teselia: "Gen V · Teselia (Unova)", kalos: "Gen VI · Kalos",
    alola: "Gen VII · Alola", galar: "Gen VIII · Galar (e Hisui)", hisui: "Gen VIII · Hisui",
    paldea: "Gen IX · Paldea",
  };

  const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const formatName = (name) => String(name).replace(/-/g, " ");
  const typeChips = (types) =>
    `<div class="types">${types.map((t) => `<span class="type" style="background:${TYPE_COLORS[t] || "#555"}">${esc(TYPE_NAMES_ES[t] || t)}</span>`).join("")}</div>`;

  let state = { q: "", region: "", page: 1, pages: 1 };
  let requestId = 0;

  async function load() {
    const id = ++requestId;
    grid.setAttribute("aria-busy", "true");
    grid.innerHTML = Array(6).fill('<div class="skeleton"></div>').join("");
    statusEl.textContent = "Buscando…";
    try {
      const params = new URLSearchParams({ q: state.q, page: state.page });
      if (state.region) params.set("region", state.region);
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
    const regionTxt = state.region ? ` en ${REGION_LABELS[state.region] || state.region}` : "";
    statusEl.textContent = state.q
      ? `${total} resultado${total === 1 ? "" : "s"} para «${state.q}»${regionTxt}`
      : `${total} Pokémon${regionTxt}`;

    if (!results.length) {
      grid.innerHTML = `<div class="empty" style="grid-column:1/-1">No encontramos ningún Pokémon con esos filtros. Prueba con otro nombre, número o región.</div>`;
      pager.hidden = true;
      return;
    }

    grid.innerHTML = results.map((p) => {
      const regionPill = p.region
        ? `<span class="poke__region">${esc(p.region)}${p.generation ? ` · ${esc(p.generation.replace("Generación ", "Gen "))}` : ""}</span>`
        : "";
      const formBadge = p.forms && p.forms.length > 1
        ? `<span class="badge-form">${p.forms.length} formas</span>`
        : p.form_label
          ? `<span class="badge-form">${esc(p.form_label)}</span>`
          : "";
      const genusLine = p.category ? `<span class="poke__genus">${esc(p.category)}</span>` : "";
      return `
        <button class="poke" data-name="${esc(p.name)}">
          <div class="poke__top">
            <span class="poke__num">#${String(p.id).padStart(4, "0")}</span>
            ${regionPill}
          </div>
          <div class="poke__art">
            ${formBadge}
            <img src="${esc(p.image || "")}" alt="${esc(formatName(p.name))}" loading="lazy">
          </div>
          <span class="poke__name">${esc(formatName(p.name))}</span>
          ${genusLine}
          ${typeChips(p.types)}
        </button>`;
    }).join("");

    pager.hidden = pages <= 1;
    $("#page-info").textContent = `Página ${page} de ${pages}`;
    $("#prev").disabled = page <= 1;
    $("#next").disabled = page >= pages;
  }

  // Búsqueda en tiempo real con debounce
  let timer;
  qInput.addEventListener("input", (e) => {
    clearBtn.hidden = !e.target.value;
    clearTimeout(timer);
    timer = setTimeout(() => { state.q = e.target.value.trim(); state.page = 1; load(); }, 300);
  });

  clearBtn.addEventListener("click", () => {
    qInput.value = "";
    clearBtn.hidden = true;
    state.q = "";
    state.page = 1;
    load();
    qInput.focus();
  });

  regionBox.addEventListener("click", (e) => {
    const chip = e.target.closest(".chip");
    if (!chip) return;
    regionBox.querySelectorAll(".chip").forEach((c) => c.setAttribute("aria-pressed", String(c === chip)));
    state.region = chip.dataset.region || "";
    state.page = 1;
    load();
  });

  $("#prev").onclick = () => { state.page--; load(); window.scrollTo({ top: 0, behavior: "smooth" }); };
  $("#next").onclick = () => { state.page++; load(); window.scrollTo({ top: 0, behavior: "smooth" }); };

  function renderModal(p) {
    const hiddenSet = new Set(p.hidden_abilities || []);
    const abilitiesHtml = (p.abilities || []).map((a) => {
      const label = esc(formatName(a));
      return hiddenSet.has(a)
        ? `<span class="ability-chip">${label}<em>(Oculta)</em></span>`
        : `<span class="ability-chip">${label}</span>`;
    }).join("");

    const statsHtml = Object.entries(p.stats || {}).map(([k, v]) => `
      <div class="stat">
        <span>${esc(STAT_LABELS[k] || k)}</span>
        <b>${v}</b>
        <div class="stat__bar"><i style="width:${Math.min(100, (v / 200) * 100)}%"></i></div>
      </div>`).join("");

    const badges = [];
    if (p.region || p.generation) {
      badges.push(`<span class="badge-pill">${esc([p.region, p.generation].filter(Boolean).join(" · "))}</span>`);
    }
    if (p.form_label) {
      badges.push(`<span class="badge-pill badge-pill--accent">${esc(p.form_label)}</span>`);
    }
    if (p.classification && p.classification !== "Estándar") {
      badges.push(`<span class="badge-pill badge-pill--gold">${esc(p.classification)}</span>`);
    }

    const descriptionText = p.description
      ? esc(p.description)
      : "Descripción en español no disponible.";

    const originNote = p.origin_region && p.region && p.origin_region !== p.region
      ? `Especie originaria de ${esc(p.origin_region)} · Variante de ${esc(p.region)}`
      : p.category
        ? esc(p.category)
        : "";

    const formsHtml = p.forms && p.forms.length > 1
      ? `<div class="forms-bar" role="group" aria-label="Formas del Pokémon">
           <span class="forms-bar__label">Formas:</span>
           ${p.forms.map((f) => `<button type="button" class="chip form-chip" data-form-name="${esc(f.name)}" aria-pressed="${f.name === p.name}">${esc(f.label)}</button>`).join("")}
         </div>`
      : "";

    modal.innerHTML = `
      <div class="detail">
        <div class="detail__head">
          <div>
            <span class="poke__num">#${String(p.species_id || p.id).padStart(4, "0")}</span>
            <h3 id="m-title">${esc(formatName(p.species_name || p.name))}</h3>
            <div class="detail__title-row">${badges.join("")}</div>
          </div>
          <button class="close" aria-label="Cerrar" id="m-close">×</button>
        </div>

        ${formsHtml}

        <div class="detail__hero">
          <div class="detail__art-box">
            <img id="m-img" src="${esc(p.image || "")}" alt="${esc(formatName(p.name))}">
            <div class="detail__media-actions">
              ${p.shiny_image ? '<button type="button" class="mini-btn" id="m-shiny" aria-pressed="false">✨ Shiny</button>' : ""}
              ${p.cry_url ? '<button type="button" class="mini-btn" id="m-cry">🔊 Grito</button>' : ""}
            </div>
          </div>

          <div class="detail__summary">
            <div>
              ${typeChips(p.types || [])}
              ${originNote ? `<div class="detail__meta-line" style="margin-top:.55rem">${originNote}</div>` : ""}
            </div>
            <p class="detail__desc">${descriptionText}</p>
          </div>
        </div>

        <div class="facts">
          <div><b>${p.height} m</b><span>Altura</span></div>
          <div><b>${p.weight} kg</b><span>Peso</span></div>
          <div><b>${p.base_experience ?? "—"}</b><span>Exp. base</span></div>
          <div><b>${esc(p.habitat || "Desconocido")}</b><span>Hábitat</span></div>
          <div><b>${esc((p.egg_groups || []).join(", ") || "—")}</b><span>Grupos huevo</span></div>
          <div><b>${p.moves_count ?? "—"}</b><span>Movimientos</span></div>
        </div>

        <div class="detail__abilities">
          <b>Habilidades:</b> ${abilitiesHtml || "<span>—</span>"}
        </div>

        <div class="stats-box">
          <div class="stats-box__head">
            <span>Estadísticas base</span>
            <span class="poke__num">Total: ${p.stats_total ?? 0}</span>
          </div>
          ${statsHtml}
        </div>
      </div>`;

    $("#m-close").onclick = () => modal.close();

    const shinyBtn = $("#m-shiny");
    if (shinyBtn && p.shiny_image) {
      shinyBtn.onclick = () => {
        const isShiny = shinyBtn.getAttribute("aria-pressed") === "true";
        shinyBtn.setAttribute("aria-pressed", String(!isShiny));
        $("#m-img").src = !isShiny ? p.shiny_image : (p.image || "");
      };
    }

    const cryBtn = $("#m-cry");
    if (cryBtn && p.cry_url) {
      cryBtn.onclick = () => {
        const audio = new Audio(p.cry_url);
        audio.volume = 0.5;
        audio.play().catch(() => {});
      };
    }

    modal.querySelectorAll(".form-chip").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const target = btn.dataset.formName;
        if (!target || target === p.name) return;
        modal.querySelectorAll(".form-chip").forEach((b) => { b.disabled = true; });
        try {
          const formData = await Api.request(`/api/pokemon/${encodeURIComponent(target)}`);
          renderModal(formData);
        } catch (err) {
          statusEl.textContent = err.general;
          modal.querySelectorAll(".form-chip").forEach((b) => { b.disabled = false; });
        }
      });
    });
  }

  grid.addEventListener("click", async (e) => {
    const card = e.target.closest(".poke");
    if (!card) return;
    try {
      const p = await Api.request(`/api/pokemon/${encodeURIComponent(card.dataset.name)}`);
      renderModal(p);
      modal.showModal();
    } catch (err) {
      statusEl.textContent = err.general;
    }
  });

  modal.addEventListener("click", (e) => { if (e.target === modal) modal.close(); });

  load();
})();
