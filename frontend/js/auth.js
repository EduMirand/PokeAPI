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
      form.querySelector(`[data-for="${i.name}"]`).textContent = msg;
      i.setAttribute("aria-invalid", msg ? "true" : "false");
    });
  }

  tabs.login.onclick = () => show("login");
  tabs.register.onclick = () => show("register");

  const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

  function validateRegister(d) {
    const e = {};
    if (!d.first_name.trim()) e.first_name = "Escribe tu nombre.";
    if (!d.last_name.trim()) e.last_name = "Escribe tu apellido.";
    if (!EMAIL_RE.test(d.email)) e.email = "Ingresa un correo válido.";
    if (d.password.length < 8) e.password = "Usa al menos 8 caracteres.";
    else if (!/[A-Za-z]/.test(d.password) || !/\d/.test(d.password)) e.password = "Incluye letras y números.";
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
