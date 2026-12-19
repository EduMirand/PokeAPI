(() => {
  if (Api.getToken()) { location.replace("/dashboard.html"); return; }

  const $ = (s) => document.querySelector(s);
  const forms = { login: $("#form-login"), register: $("#form-register") };
  const tabs = { login: $("#tab-login"), register: $("#tab-register") };
  const message = $("#message");

  function show(which) {
    for (const k in forms) {
      forms[k].hidden = k !== which;
      tabs[k].setAttribute("aria-selected", String(k === which));
    }
    setMessage();
  }

  function setMessage(text, kind = "error") {
    message.hidden = !text;
    message.textContent = text || "";
    message.className = `alert alert--${kind}`;
  }

  function setFieldErrors(form, errors = {}) {
    form.querySelectorAll("input").forEach((i) => {
      const msg = errors[i.name] || "";
      const errEl = form.querySelector(`[data-for="${i.name}"]`);
      if (errEl) errEl.textContent = msg;
      i.setAttribute("aria-invalid", msg ? "true" : "false");
    });
  }

  tabs.login.onclick = () => show("login");
  tabs.register.onclick = () => show("register");

  // Mostrar / ocultar contraseñas
  document.querySelectorAll("[data-toggle-pw]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const input = btn.parentElement.querySelector("input");
      const hidden = input.type === "password";
      input.type = hidden ? "text" : "password";
      btn.textContent = hidden ? "Ocultar" : "Ver";
      btn.setAttribute("aria-label", hidden ? "Ocultar contraseña" : "Mostrar contraseña");
    });
  });

  const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

  function evaluatePassword(pw) {
    return {
      len: pw.length >= 8,
      upper: /[A-Z]/.test(pw),
      lower: /[a-z]/.test(pw),
      digit: /\d/.test(pw),
      special: /[^A-Za-z0-9\s]/.test(pw),
      nospace: pw.length > 0 && !/\s/.test(pw),
    };
  }

  function updatePasswordMeter(pw) {
    const checks = evaluatePassword(pw);
    const rulesList = $("#pw-rules");
    const fill = $("#pw-strength-fill");
    const label = $("#pw-strength-label");

    let passed = 0;
    rulesList.querySelectorAll("li").forEach((li) => {
      const ok = checks[li.dataset.rule];
      li.classList.toggle("is-ok", ok);
      if (ok) passed++;
    });

    if (!pw) {
      fill.style.width = "0%";
      fill.style.background = "var(--error)";
      label.textContent = "Sin definir";
      return;
    }

    const pct = Math.round((passed / 6) * 100);
    fill.style.width = `${pct}%`;
    if (passed <= 3) {
      fill.style.background = "var(--error)";
      label.textContent = "Débil";
    } else if (passed <= 5) {
      fill.style.background = "var(--gold)";
      label.textContent = "Media";
    } else {
      fill.style.background = "var(--ok)";
      label.textContent = "Fuerte";
    }
  }

  forms.register.password.addEventListener("input", (e) => {
    updatePasswordMeter(e.target.value);
  });

  function validateRegister(d) {
    const e = {};
    if (!d.first_name.trim()) e.first_name = "Escribe tu nombre.";
    if (!d.last_name.trim()) e.last_name = "Escribe tu apellido.";
    if (!EMAIL_RE.test(d.email)) e.email = "Ingresa un correo válido.";

    const pw = d.password;
    const checks = evaluatePassword(pw);
    if (!checks.len) e.password = "Usa al menos 8 caracteres.";
    else if (new TextEncoder().encode(pw).length > 72) e.password = "La contraseña no puede superar 72 bytes.";
    else if (!checks.nospace) e.password = "La contraseña no puede contener espacios.";
    else if (!checks.upper) e.password = "Incluye al menos una letra mayúscula.";
    else if (!checks.lower) e.password = "Incluye al menos una letra minúscula.";
    else if (!checks.digit) e.password = "Incluye al menos un número.";
    else if (!checks.special) e.password = "Incluye al menos un carácter especial.";

    if (d.password !== d.confirm_password) e.confirm_password = "Las contraseñas no coinciden.";
    return e;
  }

  async function submit(form, fn) {
    const btn = form.querySelector("button[type=submit]");
    btn.disabled = true;
    try { await fn(); } finally { btn.disabled = false; }
  }

  forms.login.addEventListener("submit", (ev) => {
    ev.preventDefault();
    const d = Object.fromEntries(new FormData(forms.login));
    const errors = {};
    if (!EMAIL_RE.test(d.email)) errors.email = "Ingresa un correo válido.";
    if (!d.password) errors.password = "Escribe tu contraseña.";
    setFieldErrors(forms.login, errors);
    if (Object.keys(errors).length) return;

    submit(forms.login, async () => {
      try {
        const token = await Api.request("/api/auth/login", { method: "POST", body: d, auth: false });
        Api.saveSession(token);
        location.href = "/dashboard.html";
      } catch (err) {
        setMessage(err.general);
        setFieldErrors(forms.login, err.fields);
      }
    });
  });

  forms.register.addEventListener("submit", (ev) => {
    ev.preventDefault();
    const d = Object.fromEntries(new FormData(forms.register));
    const errors = validateRegister(d);
    setFieldErrors(forms.register, errors);
    if (Object.keys(errors).length) return;

    submit(forms.register, async () => {
      try {
        await Api.request("/api/auth/register", { method: "POST", body: d, auth: false });
        forms.register.reset();
        updatePasswordMeter("");
        show("login");
        forms.login.email.value = d.email;
        setMessage("Cuenta creada. Ahora inicia sesión.", "ok");
        forms.login.password.focus();
      } catch (err) {
        setMessage(err.general);
        setFieldErrors(forms.register, err.status === 409 ? { email: err.general } : err.fields);
      }
    });
  });
})();
