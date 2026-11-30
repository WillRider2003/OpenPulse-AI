/* OpenPulse AI - Portal unificado (sin dependencias externas) */
"use strict";

const ICONOS = {
  moon: '<path d="M20.9 13.4A9 9 0 0 1 10.6 3.1a9 9 0 1 0 10.3 10.3Z"/>',
  edit: '<path d="m16 3 5 5L9 20l-6 1 1-6Z"/><path d="m13 6 5 5"/>',
  pin: '<path d="m16 3 5 5-4 2-2 5v2l-8-8h2l5-2ZM10 14l-7 7"/>',
  grid: '<rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="14" y="14" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/>',
  phone: '<path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6 19.79 19.79 0 0 1-3.07-8.67A2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72 12.84 12.84 0 0 0 .7 2.81 2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45 12.84 12.84 0 0 0 2.81.7A2 2 0 0 1 22 16.92z"/>',
  msg: '<path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/>',
  cloud: '<path d="M17.5 19H9a7 7 0 1 1 6.71-9h1.79a4.5 4.5 0 1 1 0 9Z"/>',
  spark: '<path d="m12 3-1.9 5.8a2 2 0 0 1-1.3 1.3L3 12l5.8 1.9a2 2 0 0 1 1.3 1.3L12 21l1.9-5.8a2 2 0 0 1 1.3-1.3L21 12l-5.8-1.9a2 2 0 0 1-1.3-1.3Z"/>',
  chart: '<path d="M3 3v18h18"/><path d="m19 9-5 5-4-4-3 3"/>',
  pulse: '<path d="M22 12h-4l-3 9L9 3l-3 9H2"/>',
  users: '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/>',
  refresh: '<path d="M3 12a9 9 0 0 1 9-9 9.75 9.75 0 0 1 6.74 2.74L21 8"/><path d="M21 3v5h-5"/><path d="M21 12a9 9 0 0 1-9 9 9.75 9.75 0 0 1-6.74-2.74L3 16"/><path d="M8 16H3v5"/>',
  mic: '<path d="M12 2a3 3 0 0 0-3 3v7a3 3 0 0 0 6 0V5a3 3 0 0 0-3-3Z"/><path d="M19 10v2a7 7 0 0 1-14 0v-2"/><line x1="12" x2="12" y1="19" y2="22"/>',
  video: '<path d="m22 8-6 4 6 4V8Z"/><rect width="14" height="12" x="2" y="6" rx="2"/>',
  file: '<path d="M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7Z"/><path d="M14 2v4a2 2 0 0 0 2 2h4"/><path d="M16 13H8"/><path d="M16 17H8"/><path d="M10 9H8"/>',
  ext: '<path d="M15 3h6v6"/><path d="M10 14 21 3"/><path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"/>',
  login: '<path d="M15 3h4a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2h-4"/><polyline points="10 17 15 12 10 7"/><line x1="15" x2="3" y1="12" y2="12"/>',
  logout: '<path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4"/><polyline points="16 17 21 12 16 7"/><line x1="21" x2="9" y1="12" y2="12"/>',
  send: '<path d="m22 2-7 20-4-9-9-4Z"/><path d="M22 2 11 13"/>',
  upload: '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="17 8 12 3 7 8"/><line x1="12" x2="12" y1="3" y2="15"/>',
  down: '<path d="M12 3v12m-5-5 5 5 5-5M4 16v4h16v-4"/>',
  check: '<path d="M20 6 9 17l-5-5"/>',
  alert: '<path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3"/><path d="M12 9v4"/><path d="M12 17h.01"/>',
  chev: '<path d="m9 18 6-6-6-6"/>',
  globe: '<circle cx="12" cy="12" r="10"/><path d="M12 2a14.5 14.5 0 0 0 0 20 14.5 14.5 0 0 0 0-20"/><path d="M2 12h20"/>',
  menu: '<line x1="4" x2="20" y1="12" y2="12"/><line x1="4" x2="20" y1="6" y2="6"/><line x1="4" x2="20" y1="18" y2="18"/>',
  stop: '<rect width="14" height="14" x="5" y="5" rx="2"/>',
  shield: '<path d="M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z"/>',
  plus: '<path d="M5 12h14"/><path d="M12 5v14"/>',
  trash: '<path d="M3 6h18"/><path d="M19 6v14c0 1-1 2-2 2H7c-1 0-2-1-2-2V6"/><path d="M8 6V4c0-1 1-2 2-2h4c1 0 2 1 2 2v2"/>',
  copy: '<rect width="14" height="14" x="8" y="8" rx="2"/><path d="M4 16c-1.1 0-2-.9-2-2V4c0-1.1.9-2 2-2h10c1.1 0 2 .9 2 2"/>',
  mail: '<rect width="20" height="16" x="2" y="4" rx="2"/><path d="m22 7-8.97 5.7a1.94 1.94 0 0 1-2.06 0L2 7"/>',
};
const PALETA = [["#e6f7f0", "#0f8a5f"], ["#e8f0fe", "#2563eb"], ["#f1ecfe", "#7c3aed"], ["#fff3e6", "#d97706"], ["#fdecef", "#be123c"]];
const PAGINAS = { resumen: "Resumen", telefonia: "Telefonía", "chat-video": "Chat y video", nube: "Nube privada", asistente: "Asistente IA", operacion: "Operación y SLA", actas: "Actas de reunión", cuenta: "Mi cuenta" };

const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const esc = (t) => String(t ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const icon = (n) => `<svg class="i" viewBox="0 0 24 24">${ICONOS[n] || ""}</svg>`;
const iniciales = (n) => String(n).split(/\s+/).filter((p) => /^[A-Za-zÁÉÍÓÚÑáéíóúñ]/.test(p)).map((p) => p[0]).slice(0, 2).join("").toUpperCase();

function pintarIconos(raiz = document) {
  $$("svg[data-i]", raiz).forEach((s) => { s.setAttribute("viewBox", "0 0 24 24"); s.innerHTML = ICONOS[s.dataset.i] || ""; });
}

async function errorApi(r) {
  try {
    const datos = await r.json();
    return datos.error || datos.detail?.[0]?.msg || `Error HTTP ${r.status}`;
  } catch (_) { return `Error HTTP ${r.status}`; }
}

async function api(ruta, opciones = {}) {
  const r = await fetch(ruta, { credentials: "same-origin", ...opciones });
  if (r.status === 401) { salirDelPortal(); throw new Error("Sesión expirada"); }
  const tipo = r.headers.get("content-type") || "";
  if (!r.ok) throw new Error(await errorApi(r));
  return tipo.includes("json") ? await r.json() : await r.text();
}

/* ------------------------------------------------------------------ estado global */
const S = { yo: null, cfg: null, acta: null, presencia: {}, estado: null };

const avisoSesion = "openpulse-cierre-sesion";
function ocultarPortal() {
  document.documentElement.classList.add("sesion-oculta");
}

function salirDelPortal() {
  ocultarPortal();
  location.replace("/");
}

window.addEventListener("pagehide", () => { if (S.yo?.requiere_login) ocultarPortal(); });
window.addEventListener("pageshow", async (event) => {
  if (!event.persisted) return;
  try {
    const response = await fetch("/api/yo", { cache: "no-store", credentials: "same-origin" });
    const yo = response.ok ? await response.json() : null;
    if (!yo?.autenticado || yo.csrf !== S.yo?.csrf) return salirDelPortal();
    document.documentElement.classList.remove("sesion-oculta");
  } catch (_) { salirDelPortal(); }
});
window.addEventListener("storage", (event) => {
  if (event.key === avisoSesion && event.newValue) salirDelPortal();
});

function dialogo({ titulo, texto, aceptar = "Aceptar", valor, soloAviso = false }) {
  const ventana = $("#actionDialog");
  if (ventana.open) return Promise.resolve(null);
  const campo = $("#actionValue");
  const pideTexto = valor !== undefined;
  $("#actionTitle").textContent = titulo;
  $("#actionText").textContent = texto;
  $("#actionAccept").textContent = aceptar;
  $("#actionCancel").hidden = soloAviso;
  $("#actionField").hidden = !pideTexto;
  campo.value = valor ?? "";
  campo.required = pideTexto;
  ventana.returnValue = "";
  return new Promise((resolve) => {
    ventana.addEventListener("close", () => {
      resolve(ventana.returnValue === "accept" ? (pideTexto ? campo.value.trim() : true) : null);
    }, { once: true });
    ventana.showModal();
    if (pideTexto) { campo.focus(); campo.select(); }
  });
}

/* ------------------------------------------------------------------ navegacion */
function menuAbierto(abierto) {
  $("#side").classList.toggle("open", abierto);
  $("#sideBackdrop").classList.toggle("hidden", !abierto);
  $("#menuBtn").setAttribute("aria-expanded", String(abierto));
}

function ir() {
  const p = location.hash.slice(1) || "resumen";
  const pagina = Object.hasOwn(PAGINAS, p) ? p : "resumen";
  if (!S.cfg) return;
  const vista = pagina === "actas" ? "asistente" : pagina;
  $$("[data-page]").forEach((s) => s.classList.toggle("hidden", s.dataset.page !== vista));
  $$(".nav a[data-p]").forEach((a) => {
    a.classList.toggle("on", a.dataset.p === pagina);
    if (a.dataset.p === pagina) a.setAttribute("aria-current", "page");
    else a.removeAttribute("aria-current");
  });
  if (vista === "asistente") tab(pagina === "actas" ? "actas" : "chat");
  $("#crumb").textContent = PAGINAS[pagina];
  menuAbierto(false);
  if (pagina === "operacion" || pagina === "resumen") cargarEstado();
  if (pagina === "operacion") cargarMonitoreo();
  if (pagina === "telefonia") cargarLlamadas();
  if (pagina === "resumen" || pagina === "telefonia" || pagina === "chat-video") cargarPresencia();
  if (pagina === "chat-video") cargarReunionesHoy();
  window.scrollTo(0, 0);
}

function mostrarGate(err) {
  $$("[data-page]").forEach((s) => s.classList.add("hidden"));
  $("#gate").classList.remove("hidden");
  $("#crumb").textContent = "Acceso";
  if (err) { $("#gateErr").textContent = err; $("#gateErr").classList.remove("hidden"); }
  $("#userBox").innerHTML = `<a class="btn" href="/login">${icon("login")}Conectar cuenta</a>`;
}

/* ------------------------------------------------------------------ arranque */
async function iniciar() {
  pintarIconos();
  $("#menuBtn").onclick = () => menuAbierto(!$("#side").classList.contains("open"));
  $("#sideBackdrop").onclick = () => { menuAbierto(false); $("#menuBtn").focus(); };
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && $("#side").classList.contains("open")) {
      menuAbierto(false); $("#menuBtn").focus();
    }
  });
  $(".skip-link").onclick = (e) => { e.preventDefault(); $("#workspace").focus(); };
  const qs = new URLSearchParams(location.search);
  if (qs.get("error")) history.replaceState(null, "", "/portal" + location.hash);
  try {
    S.yo = await api("/api/yo");
  } catch (e) { mostrarGate("No se pudo contactar al portal."); return; }
  if (!S.yo.autenticado) {
    mostrarGate(qs.get("error") ? "No se completó el inicio de sesión. Inténtalo de nuevo." : "");
    return;
  }
  try { S.cfg = await api("/api/config"); } catch (e) { mostrarGate(e.message); return; }
  const u = S.yo.usuario;

  $("#userBox").innerHTML = `
    <div class="user-menu">
      <button class="user-trigger" id="userMenuBtn"
        type="button" aria-expanded="false"
        aria-controls="userMenu" aria-label="Abrir menú de usuario">
        <div class="av">${esc(iniciales(u.nombre || u.usuario))}</div>
        <div class="user-info">
          <b>${esc(u.nombre || u.usuario)}</b>
          <span>${esc(u.usuario)}</span>
        </div>
        ${icon("chev")}
      </button>
      <div class="user-dropdown hidden" id="userMenu">
        <a class="account-link" href="#cuenta">
          ${icon("users")}
          <span>Mi cuenta</span>
        </a>
        ${S.yo.requiere_login ? `
          <form id="logoutForm" action="/auth/logout" method="post">
            <input type="hidden" name="csrf" value="${esc(S.yo.csrf)}">
            <button type="submit" class="logout-link">${icon("logout")}Cerrar sesión</button>
          </form>
        ` : ""}
      </div>
    </div>`;
  const userBtn = $("#userMenuBtn");
  const userMenu = $("#userMenu");
  $("#logoutForm")?.addEventListener("submit", () => {
    ocultarPortal();
    try { localStorage.setItem(avisoSesion, String(Date.now())); } catch (_) { /* la sesión se revoca en el servidor */ }
    T.ua?.stop();
  });

  const correo = u.email && !u.email.endsWith(".example") ? u.email : "";
  $("#accountEmail").textContent = correo ? `${correo} · ${u.email_verificado ? "Verificado" : "Sin verificar"}` : "Sin correo de recuperación vinculado";
  $("#disableMfa").disabled = !S.yo.requiere_login;
  $("#disableMfa").onclick = async () => {
    if (await dialogo({ titulo: "Desactivar verificación en dos pasos", aceptar: "Abrir configuración",
      texto: "En Keycloak, abre Autenticador y elige Eliminar. Keycloak puede pedirte que confirmes tu identidad. Tu cuenta quedará protegida solo por la contraseña si retiras el único autenticador." })) {
      location.assign(S.cfg.enlaces.keycloak_seguridad);
    }
  };

  userBtn.onclick = () => {
    const abierto = userBtn.getAttribute("aria-expanded") === "true";
    userBtn.setAttribute("aria-expanded", String(!abierto));
    userMenu.classList.toggle("hidden", abierto);
  };

  document.addEventListener("click", (e) => {
    if (!e.target.closest(".user-menu")) {
      userBtn.setAttribute("aria-expanded", "false");
      userMenu.classList.add("hidden");
    }
  });
  $$("[data-link]").forEach((a) => { a.href = S.cfg.enlaces[a.dataset.link] || "#"; });
  $$("[data-sala]").forEach((e) => { e.textContent = S.cfg.sala_actas; });
  $$("[data-modelo]").forEach((e) => { e.textContent = S.cfg.modelo; });
  pintarDirectorio();
  $("#kpiEquipo").textContent = String(S.cfg.equipo.length);
  $("#kpiExtension").textContent = miExtension() || "Sin asignar";
  $("#sipCfg").innerHTML = `<dt>Dominio (UDP)</dt><dd>${esc(S.cfg.sip.udp)}</dd><dt>Dominio (TLS)</dt><dd>${esc(S.cfg.sip.tls)}</dd>
     <dt>Usuario</dt><dd>${esc(miExtension() || "tu extensión")}</dd><dt>Contraseña</dt><dd>la de tu extensión</dd><dt>Cifrado</dt><dd>SRTP</dd>`;
  document.addEventListener("click", (e) => {
    const b = e.target.closest("[data-llamar]");
    if (b) { e.preventDefault(); marcar(b.dataset.llamar); }
  });
  prepararTeclado();
  iniciarTelefono();
  iniciarTalk();
  $$("[data-refresh]").forEach((b) => { b.onclick = () => {
    cargarEstado();
    if (location.hash === "#operacion") cargarMonitoreo();
  }; });
  $("#exportServices").onclick = exportarServicios;
  iniciarChat();
  iniciarActas();
  $$(".tabs button").forEach((b) => { b.onclick = () => { location.hash = b.dataset.tab === "actas" ? "#actas" : "#asistente"; }; });
  window.addEventListener("hashchange", ir);
  ir();
  setInterval(() => {
    if (document.hidden) return;
    if (["", "#resumen", "#operacion"].includes(location.hash)) cargarEstado();
    if (location.hash === "#operacion") cargarMonitoreo();
  }, 30000);
}

function prepararTeclado() {
  const principal = $("#telNum");
  const destino = $("#keypadNum");
  const ventana = $("#keypadDialog");
  const extensiones = new Set([S.cfg.sip.eco, S.cfg.sip.grupo, S.cfg.sip.buzon, ...S.cfg.equipo.map((persona) => persona.ext)]);
  $("#openKeypad").onclick = () => {
    destino.value = principal.value;
    destino.setCustomValidity("");
    ventana.showModal();
    destino.focus();
  };
  $("#closeKeypad").onclick = () => ventana.close();
  for (const valor of "1234567890⌫") {
    const tecla = document.createElement("button");
    tecla.className = "btn";
    tecla.type = "button";
    tecla.textContent = valor;
    if (valor === "⌫") tecla.setAttribute("aria-label", "Borrar último dígito");
    tecla.onclick = () => {
      destino.value = valor === "⌫" ? destino.value.slice(0, -1) : (destino.value + valor).slice(0, 4);
      destino.setCustomValidity("");
    };
    $("#telTeclado").append(tecla);
  }
  for (const [formulario, campo] of [["#telForm", principal], ["#keypadForm", destino]]) {
    campo.oninput = () => { campo.value = campo.value.replace(/\D/g, ""); campo.setCustomValidity(""); };
    $(formulario).onsubmit = (event) => {
      event.preventDefault();
      const numero = campo.value;
      campo.setCustomValidity(extensiones.has(numero) ? "" : "Elige una extensión del directorio, 600 para eco, 610 para grupo o 620 para buzón.");
      if (!campo.reportValidity()) return;
      principal.value = numero;
      principal.setCustomValidity("");
      if (ventana.open) ventana.close();
      marcar(numero);
    };
  }
}

const sip = (ext) => `sip:${ext}@${S.cfg.host}`;
function miExtension() {
  const u = S.yo && S.yo.usuario ? S.yo.usuario.usuario : "";
  const p = S.cfg.equipo.find((x) => x.kc === u || x.nc === u);
  return p ? p.ext : "";
}

function pintarDirectorio() {
  const mia = miExtension();
  const filas = S.cfg.equipo.map((p, i) => {
    const [bg, fg] = PALETA[i % PALETA.length];
    const e = S.presencia[p.nc];
    const [txt, color] = e ? (ESTADOS[e.en_llamada ? "llamada" : e.estado] || ESTADOS.offline) : ["", "#9ca3af"];
    return `<div class="row"><div class="av" style="background:${bg};color:${fg};position:relative">${esc(iniciales(p.nombre))}<span class="pres-dot" data-pres-dot="${esc(p.nc)}" style="background:${color}" title="${esc(txt || "Sin datos")}"></span></div>
      <div class="who"><b>${esc(p.nombre)}${p.ext === mia ? '<span class="me">TÚ</span>' : ""}</b><span>${esc(p.rol)}${txt ? ` · <span class="pres-inline" data-pres-txt="${esc(p.nc)}" style="color:${color}">${esc(txt)}</span>` : `<span class="pres-inline" data-pres-txt="${esc(p.nc)}"></span>`}</span></div>
      <span class="ext">${esc(p.ext)}</span>
      <button class="btn sm" data-llamar="${esc(p.ext)}" ${p.ext === mia ? 'style="visibility:hidden"' : ""}>${icon("phone")}Llamar</button></div>`;
  }).join("");
  $("#dirResumen").innerHTML = filas;
  $("#dirTel").innerHTML = filas;
}

function tab(nombre) {
  $$(".tabs button").forEach((b) => {
    b.classList.toggle("on", b.dataset.tab === nombre);
    b.setAttribute("aria-pressed", String(b.dataset.tab === nombre));
  });
  $("#assistantPageTitle").textContent = nombre === "actas" ? "Actas de reunión" : "Asistente IA";
  $("#assistantPageLead").textContent = nombre === "actas"
    ? "Obtén un borrador local, comprueba los acuerdos y apruébalo antes de enviarlo a Talk."
    : "Consulta cómo usar la plataforma y prepara borradores para tu equipo.";
  $$("[data-tabp]").forEach((p) => p.classList.toggle("hidden", p.dataset.tabp !== nombre));
}

/* ------------------------------------------------------------------ estado de servicios */
const TXT_ESTADO = { ok: "Disponible", degradado: "Degradado", caido: "Sin respuesta" };
const notaServicio = (nota) => ({ ConnectError: "No se pudo conectar", ConnectTimeout: "Tiempo de conexión agotado",
  ReadTimeout: "Tiempo de espera agotado", OSError: "Conexión no disponible" })[nota] || nota;
let ultimaConsulta = 0;
async function cargarEstado() {
  if (!S.cfg) return;
  const consulta = ++ultimaConsulta;
  let d;
  try { d = await api("/api/estado"); } catch (e) {
    if (consulta === ultimaConsulta) $("#estadoHora").textContent = e.message;
    return;
  }
  if (consulta !== ultimaConsulta) return;
  S.estado = d;
  $("#exportServices").disabled = false;
  $("#kpiServicios").textContent = `${d.servicios.filter((s) => s.estado === "ok").length}/${d.servicios.length}`;
  const clave = ["nextcloud", "asterisk", "ollama", "whisper"];
  const ico = { nextcloud: "cloud", asterisk: "phone", ollama: "spark", whisper: "mic" };
  $("#estadoResumen").innerHTML = d.servicios.filter((s) => clave.includes(s.id)).map((s) => `
    <div class="row"><div class="ico g">${icon(ico[s.id])}</div>
      <div class="who"><b>${esc(s.nombre)}</b><span>${esc(s.detalle)}${s.nota ? " · " + esc(notaServicio(s.nota)) : ""}</span></div>
      <span class="pill ${s.estado}">${TXT_ESTADO[s.estado]}</span></div>`).join("");
  $("#estadoTabla").innerHTML = d.servicios.map((s) => `
    <tr><td><b>${esc(s.nombre)}</b></td><td>${esc(s.detalle)}</td><td><span class="pill ${s.estado}">${TXT_ESTADO[s.estado]}</span></td>
    <td class="latency-cell">${s.estado === "caido" ? "—" : `${Number(s.ms)} ms`}</td><td class="crumbs">${esc(notaServicio(s.nota))}</td></tr>`).join("");
  $("#estadoHora").textContent = `Última comprobación: ${new Date(d.hora).toLocaleTimeString("es-PE")}`;
  pintarGraficos(d.servicios);
}

function pintarGraficos(servicios) {
  const estados = ["ok", "degradado", "caido"];
  const conteos = estados.map((estado) => servicios.filter((servicio) => servicio.estado === estado).length);
  const total = servicios.length;
  const proporcion = (valor) => total ? 100 * valor / total : 0;
  const anillo = $("#availabilityRing");
  anillo.style.setProperty("--available", `${proporcion(conteos[0])}%`);
  anillo.style.setProperty("--reachable", `${proporcion(conteos[0] + conteos[1])}%`);
  anillo.classList.toggle("has-data", total > 0);
  $("#availabilityValue").textContent = total ? `${Math.round(proporcion(conteos[0]))}%` : "—";
  $("#availabilityLegend").innerHTML = estados.map((estado, i) =>
    `<li class="${estado}"><span class="legend-dot"></span><span>${TXT_ESTADO[estado]}</span><b>${conteos[i]}</b></li>`).join("");

  const resultados = servicios.filter((s) => s.estado === "ok" && Number.isFinite(s.ms))
    .sort((a, b) => b.ms - a.ms);
  const maximo = resultados[0]?.ms || 1;
  $("#latencyChart").innerHTML = resultados.map((s) => `<li><span>${esc(s.nombre)}</span>
    <span class="latency-track" aria-hidden="true"><span style="width:${Math.max(0, s.ms * 100 / maximo)}%"></span></span>
    <b>${s.ms} ms</b></li>`).join("") || '<li class="sub">Aún no hay servicios disponibles.</li>';
}

function exportarServicios() {
  if (!S.estado) return;
  const celda = (value) => {
    const text = String(value ?? "");
    const seguro = typeof value !== "number" && /^[\s\uFEFF]*[=+@-]/.test(text) ? "'" + text : text;
    return `"${seguro.replace(/"/g, '""')}"`;
  };
  const columnas = ["Comprobación (UTC)", "Servicio", "Componente", "Estado", "Respuesta (ms)", "Detalle"];
  const filas = S.estado.servicios.map((s) => [S.estado.hora, s.nombre, s.detalle, TXT_ESTADO[s.estado],
    s.estado === "caido" ? "" : s.ms, notaServicio(s.nota)]);
  const csv = [columnas, ...filas].map((linea) => linea.map(celda).join(";")).join("\r\n");
  const url = URL.createObjectURL(new Blob(["\uFEFF", csv, "\r\n"], { type: "text/csv;charset=utf-8" }));
  const descarga = document.createElement("a");
  descarga.href = url;
  descarga.download = `openpulse-servicios-${S.estado.hora.slice(0, 10)}.csv`;
  descarga.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

// [cumple la meta, unidad, cerca del limite]: entre la meta y el limite de aviso el estado es "degradado"
const METAS_PROMETHEUS = {
  disponibilidad: [value => value >= 99.5, " %", value => value >= 99.0],
  latencia: [value => value <= 1000, " ms", value => value <= 1500],
  jitter: [value => value <= 30, " ms", value => value <= 40], perdida: [value => value <= 1, " %", value => value <= 2],
  mos: [value => value >= 4, "", value => value >= 3.6], llamadas: [value => value >= 95, " %", value => value >= 90],
  marcado: [value => value === 46, ""],
};
const decimalEs = new Intl.NumberFormat("es", { maximumFractionDigits: 2 });

function pintarSerie(contenedor, puntos, unidad, techo) {
  if (!puntos?.length) {
    contenedor.textContent = "Sin series disponibles";
    return;
  }
  const ultimo = puntos.at(-1)[1];
  const alto = techo ?? Math.max(1, ...puntos.map(([, valor]) => valor));
  const inicio = puntos[0][0];
  const lapso = Math.max(1, puntos.at(-1)[0] - inicio);
  const linea = puntos.map(([tiempo, valor]) => `${(8 + 304 * (tiempo - inicio) / lapso).toFixed(1)},${(74 - 65 * valor / alto).toFixed(1)}`).join(" ");
  contenedor.innerHTML = `<strong>${decimalEs.format(ultimo)}${unidad}</strong><svg class="prom-chart" viewBox="0 0 320 82" aria-hidden="true">
    <path d="M8 74H312M8 42H312M8 9H312"/><polyline points="${linea}"/></svg>
    <div class="prom-axis"><span>Hace hasta 30 min</span><span>Última muestra</span></div>`;
}

async function cargarMonitoreo() {
  try {
    const datos = await api("/api/monitoreo");
    $("#monitorStatus").textContent = "Últimos 30 minutos de los servicios instrumentados.";
    pintarSerie($("#promDisponibilidad"), datos.series.disponibilidad, " %", 100);
    pintarSerie($("#promLatencia"), datos.series.latencia, " ms");
    for (const tarjeta of $$('[data-metrica]')) {
      const medida = tarjeta.dataset.metrica;
      const valor = datos.medidas[medida];
      const estado = $(".pill", tarjeta);
      const [cumple, unidad, aviso] = METAS_PROMETHEUS[medida];
      const clasificacion = !Number.isFinite(valor) ? "wait" : cumple(valor) ? "ok" : aviso?.(valor) ? "degradado" : "caido";
      estado.className = `pill ${clasificacion}`;
      estado.textContent = clasificacion === "wait" ? "Sin medición" : medida === "marcado"
        ? `${decimalEs.format(valor)} · ${clasificacion === "ok" ? "Configurado" : "Distinto de EF"}`
        : `${decimalEs.format(valor)}${unidad} · ${{ ok: "Cumple", degradado: "Cerca del límite", caido: "Fuera de meta" }[clasificacion]}`;
    }
    pintarDetalleServicios(datos);
    pintarSeguridad(datos.seguridad, datos.medidas);
  } catch (error) {
    $("#monitorStatus").textContent = error.message;
  }
}

/* ------------------------------------------------------------------ chat con el asistente */
function formato(t) {
  return String(t).split("```").map((parte, indice) => indice % 2
    ? `<pre><code>${esc(parte.replace(/^[\w+-]{0,24}\n/, ""))}</code></pre>`
    : esc(parte).replace(/\*\*(.+?)\*\*/g, "<b>$1</b>").replace(/`([^`]+)`/g, "<code>$1</code>"))
    .join("");
}

const C = { items: [], actual: null, ocupada: false, vacio: null };

async function iniciarChat() {
  const input = $("#chatIn");
  C.vacio = $("#chatEmpty");
  $("#chatForm").onsubmit = (e) => { e.preventDefault(); enviarChat(); };
  input.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && !e.shiftKey && !e.isComposing) { e.preventDefault(); enviarChat(); }
  });
  input.addEventListener("input", () => {
    input.style.height = "auto";
    input.style.height = Math.min(input.scrollHeight, 140) + "px";
  });
  $$("#chips .chip").forEach((boton) => { boton.onclick = () => { input.value = boton.textContent; enviarChat(); }; });
  $("#chatClear").onclick = () => abrirConversacion(null);
  $("#chatSearch").oninput = pintarHistorial;
  $("#chatHistoryToggle").onclick = () => historialAbierto(!$(".conversation-list").classList.contains("history-open"));
  $("#chatRename").onclick = async () => {
    if (!C.actual) return;
    const titulo = await dialogo({ titulo: "Renombrar conversación", texto: "Elige un nombre para encontrarla en el historial.",
      aceptar: "Guardar", valor: C.actual.titulo });
    if (!titulo) return;
    if (titulo.length > 100) { estadoChat("El título admite hasta 100 caracteres."); return; }
    await guardarChat({ ...C.actual, titulo });
  };
  $("#chatPin").onclick = () => guardarChat({ ...C.actual, fijada: !C.actual.fijada });
  $("#chatDelete").onclick = async () => {
    const id = C.actual?.id;
    if (!id || !await dialogo({ titulo: "Eliminar conversación", texto: "Se quitará de tu historial.", aceptar: "Eliminar" })) return;
    try {
      await api(`/api/conversaciones/${id}`, { method: "DELETE" });
      C.items = C.items.filter((item) => item.id !== id);
      abrirConversacion(null);
      estadoChat("Conversación eliminada.");
    } catch (error) { estadoChat(error.message); }
  };
  const externos = S.cfg.proveedores_externos || [];
  $("#chatExternalRow").hidden = !externos.length;
  $("#chatExternal").onchange = () => {
    const aviso = $("#chatExternalNotice");
    aviso.hidden = !$("#chatExternal").checked;
    aviso.textContent = `Si el servicio local falla, se enviarán los mensajes recientes a ${externos.join(", ")}. Usa información de prueba.`;
  };
  if (S.yo.requiere_login) {
    try { C.items = await api("/api/conversaciones"); }
    catch (error) { estadoChat(`No se pudo cargar el historial. ${error.message}`); }
  } else {
    $("#chatSearch").disabled = true;
  }
  pintarHistorial();
}

function historialAbierto(abierto) {
  $(".conversation-list").classList.toggle("history-open", abierto);
  $("#chatHistoryToggle").setAttribute("aria-expanded", String(abierto));
}

function estadoChat(texto) {
  $("#chatStatus").textContent = texto;
}

function pintarHistorial() {
  const lista = $("#chatHistory");
  const filtro = $("#chatSearch").value.trim().toLocaleLowerCase("es");
  const items = [...C.items]
    .filter((c) => c.titulo.toLocaleLowerCase("es").includes(filtro))
    .sort((a, b) => Number(b.fijada) - Number(a.fijada));
  lista.replaceChildren();
  if (!items.length) {
    const vacio = document.createElement("li");
    vacio.className = "history-empty";
    vacio.textContent = filtro ? "Sin coincidencias" : "Todavía no hay conversaciones guardadas";
    lista.append(vacio);
  }
  items.forEach((item) => {
    const li = document.createElement("li");
    const boton = document.createElement("button");
    boton.type = "button";
    boton.disabled = C.ocupada;
    boton.setAttribute("aria-current", item.id === C.actual?.id ? "true" : "false");
    const etiqueta = document.createElement("span");
    etiqueta.textContent = item.titulo;
    boton.innerHTML = icon(item.fijada ? "pin" : "msg");
    boton.append(etiqueta);
    boton.addEventListener("click", () => { abrirConversacion(item); historialAbierto(false); });
    li.append(boton);
    lista.append(li);
  });
}

function cabeceraChat() {
  $("#chatTitle").textContent = C.actual?.titulo || "Nueva conversación";
  $("#chatProvider").textContent = C.actual?.proveedor || "IA local por defecto";
  $("#chatActions").hidden = !C.actual || !S.yo.requiere_login;
  $("#chatPin").setAttribute("aria-pressed", String(Boolean(C.actual?.fijada)));
  $("#chatPin").setAttribute("aria-label", C.actual?.fijada ? "Desfijar conversación" : "Fijar conversación");
}

function abrirConversacion(item) {
  if (C.ocupada) return;
  C.actual = item;
  const mensajes = $("#msgs");
  mensajes.replaceChildren();
  if (item?.mensajes.length) item.mensajes.forEach((m) => burbuja(m.role, m.content));
  else mensajes.append(C.vacio);
  $("#chips").classList.toggle("hidden", Boolean(item?.mensajes.length));
  estadoChat("");
  cabeceraChat();
  pintarHistorial();
}

function burbuja(rol, texto) {
  const d = document.createElement("div");
  d.className = `msg ${rol}`;
  d.innerHTML = `<div class="msg-sender">${rol === "user" ? "Tú" : "Asistente OpenPulse"}</div><div class="msg-content">${formato(texto)}</div>`;
  $("#msgs").append(d);
  $("#msgs").scrollTop = $("#msgs").scrollHeight;
  return d;
}

function bloquearChat(ocupada) {
  C.ocupada = ocupada;
  ["chatClear", "chatSend", "chatRename", "chatPin", "chatDelete"].forEach((id) => { $(`#${id}`).disabled = ocupada; });
  $("#chatForm").setAttribute("aria-busy", String(ocupada));
  pintarHistorial();
}

function idChat() {
  const bytes = crypto.getRandomValues(new Uint8Array(16));
  bytes[6] = (bytes[6] & 15) | 64;
  bytes[8] = (bytes[8] & 63) | 128;
  const hex = Array.from(bytes, (value) => value.toString(16).padStart(2, "0")).join("");
  return [hex.slice(0, 8), hex.slice(8, 12), hex.slice(12, 16), hex.slice(16, 20), hex.slice(20)].join("-");
}

async function guardarChat(item, seleccionar = true) {
  const { id, titulo, fijada, mensajes, proveedor } = item;
  if (S.yo.requiere_login) {
    try {
      await api(`/api/conversaciones/${id}`, {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ titulo, fijada, mensajes, proveedor }),
      });
    } catch (error) {
      estadoChat(`No se guardó el historial. ${error.message}`);
      if (!C.ocupada) return;
    }
  }
  C.items = [item, ...C.items.filter((c) => c.id !== id)];
  if (seleccionar) C.actual = item;
  cabeceraChat();
  pintarHistorial();
}

async function enviarChat() {
  const input = $("#chatIn");
  const texto = input.value.trim();
  if (C.ocupada || !texto) return;
  if (texto.length > 4000) { estadoChat("El mensaje admite hasta 4000 caracteres."); return; }
  const actual = C.actual || { id: idChat(), titulo: texto.slice(0, 75), fijada: false, mensajes: [], proveedor: "" };
  const mensajes = [...actual.mensajes, { role: "user", content: texto }].slice(-16);
  const externo = $("#chatExternal").checked;
  $("#chatExternal").checked = false;
  $("#chatExternalNotice").hidden = true;
  input.value = "";
  input.style.height = "auto";
  C.vacio.remove();
  $("#chips").classList.add("hidden");
  bloquearChat(true);
  const pregunta = burbuja("user", texto);
  const respuesta = burbuja("assistant", "");
  respuesta.classList.add("typing");
  estadoChat("Generando respuesta…");
  let contenido = "", proveedor = "", terminado = false;
  try {
    const r = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json", Accept: "application/x-ndjson" },
      body: JSON.stringify({ mensajes, permitir_externo: externo }),
    });
    if (r.status === 401) { mostrarGate("Tu sesión expiró."); return; }
    if (!r.ok || !r.body) throw new Error(await errorApi(r));
    const lector = r.body.getReader();
    const dec = new TextDecoder();
    const procesar = (linea) => {
      if (!linea.trim()) return;
      const evento = JSON.parse(linea);
      if (evento.tipo === "texto") {
        contenido += evento.texto;
        $(".msg-content", respuesta).innerHTML = formato(contenido);
        $("#msgs").scrollTop = $("#msgs").scrollHeight;
      } else if (evento.tipo === "proveedor") {
        proveedor = evento.nombre;
        $("#chatProvider").textContent = `${proveedor}${evento.externo ? " · Externo" : " · Local"}`;
      } else if (evento.tipo === "error") {
        throw new Error(evento.mensaje);
      } else if (evento.tipo === "fin") terminado = true;
    };
    let pendiente = "";
    try {
      for (;;) {
        const { value, done } = await lector.read();
        pendiente += dec.decode(value, { stream: !done });
        const lineas = pendiente.split("\n");
        pendiente = lineas.pop();
        lineas.forEach(procesar);
        if (done) { procesar(pendiente); break; }
      }
    } finally { await lector.cancel().catch(() => {}); }
    if (!terminado || !contenido.trim()) throw new Error("La respuesta no se completó.");
    const historial = [...actual.mensajes, { role: "user", content: texto }, { role: "assistant", content: contenido.trim().slice(0, 4000) }];
    estadoChat("Respuesta completada.");
    await guardarChat({ ...actual, mensajes: historial.slice(-32), proveedor });
  } catch (error) {
    estadoChat(error.message);
    respuesta.remove();
    pregunta.remove();
    if (!C.actual?.mensajes.length) {
      $("#msgs").append(C.vacio);
      $("#chips").classList.remove("hidden");
    }
    cabeceraChat();
    if (!input.value) input.value = texto;
  } finally {
    respuesta.classList.remove("typing");
    bloquearChat(false);
    input.focus();
  }
}

/* ------------------------------------------------------------------ actas */
const A = { archivo: null, url: null, grabador: null, trozos: [], t0: 0, timer: null };

function pasos(n) {
  $$(".step").forEach((s) => {
    const k = +s.dataset.step;
    s.classList.toggle("on", k === n);
    s.classList.toggle("done", k < n);
  });
}

function elegirArchivo(f) {
  if (!f) return;
  if (!f.size || !/\.(wav|mp3|m4a|ogg|webm|flac|aac|mp4)$/i.test(f.name) || f.size > S.cfg.max_audio_mb * 1048576) {
    mostrarError("#genErr", `Selecciona un audio compatible de hasta ${S.cfg.max_audio_mb} MB.`);
    return;
  }
  $("#genErr").classList.add("hidden");
  A.archivo = f;
  if (A.url) URL.revokeObjectURL(A.url);
  A.url = URL.createObjectURL(f);
  $("#dropName").innerHTML = `${icon("check")} <b>${esc(f.name)}</b> · ${(f.size / 1048576).toFixed(1)} MB`;
}

function iniciarActas() {
  const drop = $("#drop"), fileIn = $("#fileIn");
  drop.onclick = () => fileIn.click();
  fileIn.onchange = () => elegirArchivo(fileIn.files[0]);
  drop.ondragover = (e) => { e.preventDefault(); drop.classList.add("over"); };
  drop.ondragleave = () => drop.classList.remove("over");
  drop.ondrop = (e) => { e.preventDefault(); drop.classList.remove("over"); elegirArchivo(e.dataTransfer.files[0]); };
  $("#recBtn").onclick = alternarGrabacion;
  $("#genBtn").onclick = generarActa;
  $("#acAdd").onclick = () => { leerRevision(); S.acta.acta.acuerdos.push({ accion: "", responsable: "", fecha: "No mencionado", cita: "", respaldo: 0, verificado: false }); pintarAcuerdos(); };
  $("#revOk").onchange = () => { $("#pubOk").disabled = !$("#revOk").checked; };
  $("#pubOk").onclick = () => publicar("aprobada");
  $("#pubDraft").onclick = () => publicar("borrador");
  $("#dlMd").onclick = descargarMd;
  $("#actaReset").onclick = async () => {
    if (await dialogo({ titulo: "Descartar borrador", texto: "Se perderán los cambios que aún no hayas guardado.", aceptar: "Descartar" })) reiniciarActa();
  };
  if (!window.isSecureContext) {
    $("#recInfo").textContent = "Para grabar aquí entra por https://IP:8445 (el navegador exige HTTPS para el micrófono).";
  }
}

async function alternarGrabacion() {
  if (A.grabador && A.grabador.state === "recording") { A.grabador.stop(); return; }
  if (!navigator.mediaDevices || !window.isSecureContext) {
    await dialogo({ titulo: "Micrófono no disponible", texto: "Abre el portal por HTTPS para grabar desde el micrófono.", soloAviso: true });
    return;
  }
  try {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    A.trozos = [];
    A.grabador = new MediaRecorder(stream);
    A.grabador.ondataavailable = (e) => { if (e.data.size) A.trozos.push(e.data); };
    A.grabador.onstop = () => {
      stream.getTracks().forEach((t) => t.stop());
      clearInterval(A.timer);
      const blob = new Blob(A.trozos, { type: A.grabador.mimeType || "audio/webm" });
      elegirArchivo(new File([blob], `grabacion_${new Date().toISOString().slice(0, 16).replace(/[:T]/g, "-")}.webm`, { type: blob.type }));
      $("#recBtn").innerHTML = `${icon("mic")}Grabar de nuevo`;
      $("#recInfo").textContent = "Grabación lista.";
    };
    A.grabador.start(1000);
    A.t0 = Date.now();
    $("#recBtn").innerHTML = `${icon("stop")}Detener`;
    A.timer = setInterval(() => {
      const s = Math.round((Date.now() - A.t0) / 1000);
      $("#recInfo").innerHTML = `<span class="rec"><span class="dot"></span>Grabando ${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}</span>`;
    }, 500);
  } catch (e) {
    await dialogo({ titulo: "Micrófono no disponible", texto: "Revisa el permiso de micrófono en tu navegador.", soloAviso: true });
  }
}

async function generarActa() {
  const texto = $("#actaTexto").value.trim();
  if (!A.archivo && !texto) { mostrarError("#genErr", "Sube o graba un audio, o pega el texto de la reunión."); return; }
  $("#genErr").classList.add("hidden");
  const fd = new FormData();
  if (A.archivo) fd.append("audio", A.archivo, A.archivo.name); else fd.append("texto", texto);
  $("#genBtn").disabled = true;
  const t0 = Date.now();
  const tick = setInterval(() => {
    const s = Math.round((Date.now() - t0) / 1000);
    const fase = A.archivo && s < 15 ? "Transcribiendo con Whisper" : `Redactando el borrador con ${S.cfg.modelo}`;
    $("#genInfo").innerHTML = `<span class="rec"><span class="spinner"></span>${fase}… ${s} s</span>`;
  }, 500);
  try {
    S.acta = await api("/api/actas/procesar", { method: "POST", body: fd });
    S.acta.titulo = $("#actaTitulo").value.trim() || "Reunión";
    mostrarRevision();
  } catch (e) {
    mostrarError("#genErr", e.message);
  } finally {
    clearInterval(tick);
    $("#genBtn").disabled = false;
    $("#genInfo").textContent = "";
  }
}

function mostrarError(sel, msg) { const e = $(sel); e.textContent = msg; e.classList.remove("hidden"); }

function mostrarRevision() {
  const { acta, metricas, segmentos } = S.acta;
  pasos(2);
  $("#actaIn").classList.add("hidden");
  $("#actaRev").classList.remove("hidden");
  $("#pubMsg").classList.add("hidden");
  $("#revOk").checked = false; $("#pubOk").disabled = true;
  const ok = acta.acuerdos.filter((a) => a.verificado).length;
  $("#metrics").innerHTML = [
    ["Whisper", metricas.whisper_modelo], ["Audio", `${metricas.duracion_audio_s} s`], ["Transcripción", `${metricas.stt_s} s`],
    ["LLM", metricas.llm_modelo], ["Redacción", `${metricas.llm_s} s`], ["Acuerdos con respaldo", `${ok}/${acta.acuerdos.length}`],
  ].map(([k, v]) => `<span class="metric">${esc(k)}: <b>${esc(v)}</b></span>`).join("");
  $("#revResumen").value = acta.resumen || "";
  $("#revTemas").value = (acta.temas || []).join("; ");
  pintarAcuerdos();
  $("#trans").innerHTML = segmentos.map((s, i) =>
    `<div class="seg" data-seg="${i}"><button data-t="${esc(s.start)}">${esc(s.start)}</button><span>${esc(s.text)}</span></div>`).join("");
  $$("#trans [data-t]").forEach((b) => { b.onclick = () => reproducir(b.dataset.t); });
  const pl = $("#player");
  if (A.url) { pl.src = A.url; pl.classList.remove("hidden"); } else pl.classList.add("hidden");
  window.scrollTo({ top: 0, behavior: "smooth" });
}

function pintarAcuerdos() {
  const html = S.acta.acta.acuerdos.map((a, i) => `
    <div class="ac ${a.verificado ? "" : "rev"}" data-ac="${i}">
      <div class="ac-top">
        <span class="ac-n">${i + 1}</span>
        <button class="badge ${a.verificado ? "ok" : "rev"}" data-buscar="${i}" title="Ver y escuchar en la transcripción">${a.verificado ? "Respaldado" : "REVISAR"} · ${Math.round((a.respaldo || 0) * 100)} %</button>
        <span class="sp"></span>
        <button class="btn sm danger" data-del="${i}" title="Quitar acuerdo">${icon("trash")}</button>
      </div>
      <label class="f">Acción</label>
      <textarea class="in" data-k="accion" rows="1">${esc(a.accion)}</textarea>
      <div class="ac-2">
        <div><label class="f">Responsable</label><textarea class="in" data-k="responsable" rows="1">${esc(a.responsable)}</textarea></div>
        <div><label class="f">Fecha</label><textarea class="in" data-k="fecha" rows="1">${esc(a.fecha)}</textarea></div>
      </div>
      <div class="cita">Cita del audio: “${esc(a.cita)}”</div>
    </div>`).join("");
  $("#acBody").innerHTML = html || `<p class="crumbs">No se identificaron acuerdos explícitos.</p>`;
  $$("#acBody textarea").forEach((t) => { ajustarAlto(t); t.addEventListener("input", () => ajustarAlto(t)); });
  $$("#acBody [data-del]").forEach((b) => { b.onclick = () => { leerRevision(); S.acta.acta.acuerdos.splice(+b.dataset.del, 1); pintarAcuerdos(); }; });
  $$("#acBody [data-buscar]").forEach((b) => { b.onclick = () => resaltarCita(S.acta.acta.acuerdos[+b.dataset.buscar].cita); });
}

function ajustarAlto(t) { t.style.height = "auto"; t.style.height = t.scrollHeight + 2 + "px"; }

function leerRevision() {
  const a = S.acta.acta;
  a.resumen = $("#revResumen").value.trim();
  a.temas = $("#revTemas").value.split(";").map((t) => t.trim()).filter(Boolean);
  $$("#acBody [data-ac]").forEach((tr) => {
    const ac = a.acuerdos[+tr.dataset.ac];
    $$("[data-k]", tr).forEach((inp) => { ac[inp.dataset.k] = inp.value.trim(); });
  });
  return a;
}

const norm = (t) => String(t).toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, "").replace(/[^a-z0-9]+/g, " ").trim();
function resaltarCita(cita) {
  const palabras = new Set(norm(cita).split(" ").filter((w) => w.length > 3));
  let mejor = -1, puntaje = 0;
  S.acta.segmentos.forEach((s, i) => {
    const p = norm(s.text).split(" ").filter((w) => palabras.has(w)).length;
    if (p > puntaje) { puntaje = p; mejor = i; }
  });
  $$("#trans .seg").forEach((s) => s.classList.remove("hl"));
  if (mejor < 0) {
    dialogo({ titulo: "No se encontró la cita", texto: "Para verificar el acuerdo, escucha el audio de la reunión.", soloAviso: true });
    return;
  }
  const el = $(`#trans [data-seg="${mejor}"]`);
  el.classList.add("hl");
  el.scrollIntoView({ block: "center", behavior: "smooth" });
  reproducir(S.acta.segmentos[mejor].start);
}

function reproducir(hhmmss) {
  const pl = $("#player");
  if (!A.url || !hhmmss || hhmmss.includes("-")) return;
  const [h, m, s] = hhmmss.split(":").map(Number);
  pl.currentTime = h * 3600 + m * 60 + s;
  pl.play();
}

async function publicar(modo) {
  const acta = leerRevision();
  const msg = $("#pubMsg");
  msg.className = "alert hidden";
  $("#pubOk").disabled = $("#pubDraft").disabled = true;
  try {
    const r = await api("/api/actas/publicar", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ acta, modo, revisado: $("#revOk").checked, titulo: S.acta.titulo, transcripcion: S.acta.transcripcion }),
    });
    pasos(modo === "aprobada" ? 4 : 2);
    msg.className = "alert ok";
    msg.innerHTML = `${modo === "aprobada" ? "Acta aprobada y publicada" : "Borrador enviado"} en la sala «${esc(r.sala)}». <a class="link" href="${esc(r.url_acceso || r.url)}" target="_blank" rel="noopener">Abrir en Talk</a>`;
    pintarAcuerdos();
  } catch (e) {
    msg.className = "alert err";
    msg.textContent = e.message;
  } finally {
    $("#pubDraft").disabled = false;
    $("#pubOk").disabled = !$("#revOk").checked;
  }
}

function descargarMd() {
  const a = leerRevision();
  const l = [`# Acta — ${S.acta.titulo}`, "", `> Generada con IA local (${S.cfg.modelo} + Whisper). ${$("#revOk").checked ? "Revisada por " + S.yo.usuario.nombre : "BORRADOR pendiente de revisión humana"}.`, "",
    "## Resumen", "", a.resumen, "", "## Temas", "", ...a.temas.map((t) => `- ${t}`), "", "## Acuerdos", "",
    "| # | Acción | Responsable | Fecha | Cita |", "|---|---|---|---|---|",
    ...a.acuerdos.map((x, i) => `| ${i + 1} | ${x.accion} | ${x.responsable} | ${x.fecha} | "${(x.cita || "").replace(/\|/g, "/")}" |`), "",
    "## Transcripción", "", ...S.acta.segmentos.map((s) => `- [${s.start}] ${s.text}`)];
  const url = URL.createObjectURL(new Blob([l.join("\n")], { type: "text/markdown" }));
  const enlace = Object.assign(document.createElement("a"), { href: url, download: `Acta_${S.acta.titulo.replace(/[^\w-]+/g, "_")}.md` });
  enlace.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

function reiniciarActa() {
  S.acta = null; A.archivo = null;
  $("#dropName").textContent = ""; $("#actaTexto").value = ""; $("#fileIn").value = "";
  $("#actaRev").classList.add("hidden"); $("#actaIn").classList.remove("hidden");
  pasos(1);
}

/* ------------------------------------------------------------------ Talk: salas y presencia */
const ESTADOS = {
  online: ["En línea", "#16a34a"], away: ["Ausente", "#d97706"], dnd: ["No molestar", "#dc2626"],
  busy: ["Ocupado", "#7c3aed"], offline: ["Desconectado", "#9ca3af"], invisible: ["Desconectado", "#9ca3af"], llamada: ["En una llamada", "#7c3aed"],
};

function invitacionTexto(nombre, url) {
  return `Hola, te invito a la videollamada «${nombre}» de OpenPulse AI (Estudio Contable Andes).\nIngresa desde tu navegador sin necesidad de cuenta:\n${url}`;
}

async function copiarTexto(texto, boton, etiquetaOk = "Copiado") {
  try {
    await navigator.clipboard.writeText(texto);
  } catch (_) {
    const tmp = document.createElement("textarea");
    tmp.value = texto;
    tmp.style.position = "fixed";
    tmp.style.opacity = "0";
    document.body.append(tmp);
    tmp.select();
    document.execCommand("copy");
    tmp.remove();
  }
  if (boton) {
    const prev = boton.innerHTML;
    boton.innerHTML = `${icon("check")}${esc(etiquetaOk)}`;
    setTimeout(() => { boton.innerHTML = prev; }, 2000);
  }
}

function botonesCompartir(nombre, url) {
  const txt = invitacionTexto(nombre, url);
  const wa = `https://wa.me/?text=${encodeURIComponent(txt)}`;
  const mail = `mailto:?subject=${encodeURIComponent("Invitación a videollamada · " + nombre)}&body=${encodeURIComponent(txt)}`;
  return `<div class="share-acts">
    <button class="btn sm" type="button" data-copiar-inv="${esc(txt)}">${icon("copy")}Copiar invitación</button>
    <a class="btn sm wa" href="${esc(wa)}" target="_blank" rel="noopener">${icon("msg")}WhatsApp</a>
    <a class="btn sm" href="${esc(mail)}">${icon("mail")}Correo</a>
  </div>`;
}

function iniciarTalk() {
  // La ventana se abre en el clic (si no, el navegador la bloquea) y se le asigna la URL al recibirla
  const abrirCon = async (boton, pedir) => {
    const ventana = window.open("about:blank", "_blank");
    if (ventana) ventana.opener = null;
    boton.disabled = true;
    try {
      const r = await pedir();
      if (ventana) ventana.location.href = r.url_acceso || r.url; else location.href = r.url_acceso || r.url;
      return r;
    } catch (e) {
      if (ventana) ventana.close();
      mostrarError("#reunionInfo", e.message);
      $("#reunionInfo").className = "alert err";
    } finally {
      boton.disabled = false;
    }
  };
  document.addEventListener("click", (e) => {
    const b = e.target.closest("[data-copiar-inv]");
    if (b) { e.preventDefault(); copiarTexto(b.dataset.copiarInv, b, "Invitación copiada"); }
  });
  $("#btnSalaActas").onclick = () => abrirCon($("#btnSalaActas"), () => api("/api/talk/sala-actas"));
  $("#btnReunion").onclick = async () => {
    const r = await abrirCon($("#btnReunion"), () => api("/api/talk/reunion", { method: "POST" }));
    if (!r) return;
    const info = $("#reunionInfo");
    info.className = "alert ok";
    info.innerHTML = `Sala creada: <b>${esc(r.nombre)}</b>. Pulsa <b>Iniciar llamada</b> en Talk. Enlace para invitar a un cliente (no necesita cuenta):
      <div class="dial" style="margin-top:8px"><input class="in" id="reunionUrl" readonly value="${esc(r.url)}"><button class="btn sm" type="button" id="reunionCopiar">${icon("copy")}Copiar enlace</button></div>
      <div style="margin-top:8px">${botonesCompartir(r.nombre, r.url)}</div>`;
    $("#reunionCopiar").onclick = () => copiarTexto($("#reunionUrl").value, $("#reunionCopiar"), "Enlace copiado");
    cargarReunionesHoy();
  };
  $("#reunionesRefrescar").onclick = cargarReunionesHoy;
  $("#presRefrescar").onclick = cargarPresencia;
  setInterval(() => {
    if (!document.hidden && ["", "#resumen", "#telefonia", "#chat-video"].includes(location.hash)) cargarPresencia();
  }, 30000);
}

async function cargarReunionesHoy() {
  const cont = $("#reunionesHoy");
  if (!cont) return;
  let d;
  try { d = await api("/api/talk/reuniones-hoy"); } catch (e) {
    cont.innerHTML = `<div class="row crumbs">No se pudieron cargar las salas de hoy: ${esc(e.message)}</div>`;
    return;
  }
  $("#reunionesFecha").textContent = `Salas públicas de Talk · ${d.fecha}`;
  if (!d.reuniones || !d.reuniones.length) {
    cont.innerHTML = `<div class="row crumbs">Aún no se han creado salas de videollamada hoy. Pulsa <b>Nueva videollamada</b> arriba para generar una.</div>`;
    return;
  }
  cont.innerHTML = d.reuniones.map((r) => `
    <div class="row reunion-row">
      <div class="ico p">${icon("video")}</div>
      <div class="who"><b>${esc(r.nombre)}</b><span><a class="link" href="${esc(r.url_acceso || r.url)}" target="_blank" rel="noopener">${esc(r.url)}</a>${r.hora ? ` · última actividad ${esc(r.hora)}` : ""}</span></div>
      <div class="share-acts">
        <a class="btn sm mint" href="${esc(r.url_acceso || r.url)}" target="_blank" rel="noopener">${icon("ext")}Abrir</a>
        ${botonesCompartir(r.nombre, r.url)}
      </div>
    </div>`).join("");
}

async function cargarPresencia() {
  let d;
  try { d = await api("/api/presencia"); } catch (e) {
    $("#presencia").innerHTML = `<div class="row crumbs">No se pudo leer la presencia: ${esc(e.message)}</div>`;
    return;
  }
  S.presencia = d.presencia || {};
  pintarDirectorio();
  const mia = miExtension();
  $("#presencia").innerHTML = S.cfg.equipo.map((p, i) => {
    const e = S.presencia[p.nc] || { estado: "offline" };
    const [txt, color] = ESTADOS[e.en_llamada ? "llamada" : e.estado] || ESTADOS.offline;
    const [bg, fg] = PALETA[i % PALETA.length];
    const msg = [e.icono, e.mensaje].filter(Boolean).join(" ");
    const yo = p.ext === mia;
    return `<div class="row">
      <div class="av" style="background:${bg};color:${fg};position:relative">${esc(iniciales(p.nombre))}<span class="pres-dot" style="background:${color}"></span></div>
      <div class="who"><b>${esc(p.nombre)}${yo ? '<span class="me">TÚ</span>' : ""}</b><span style="color:${color};font-weight:600">${esc(txt)}</span>${msg ? `<span> · ${esc(msg)}</span>` : ""}</div>
      ${yo ? "" : `<a class="btn sm" href="${esc(S.cfg.enlaces.nextcloud_https)}/apps/spreed/?callUser=${encodeURIComponent(p.nc)}" target="_blank" rel="noopener">${icon("msg")}Chat</a>
      <button class="btn sm" data-llamar="${esc(p.ext)}">${icon("phone")}Llamar</button>`}
    </div>`;
  }).join("");
  $("#presHora").textContent = `Estados de Nextcloud · actualizado ${d.hora}`;
}

/* ------------------------------------------------------------------ telefono del portal (WebRTC + JsSIP) */
const T = { ua: null, cfg: null, sesion: null, registrado: false, quien: "", t0: 0, timer: null,
  tono: null, llamada: null, muestras: new Map() };

function estadoTel(tipo, texto) {
  const p = $("#telEstado");
  p.className = `pill ${tipo}`;
  p.textContent = texto;
}

async function iniciarTelefono() {
  if (typeof JsSIP === "undefined") { estadoTel("caido", "Librería SIP no cargada"); return; }
  if (!window.isSecureContext) {
    estadoTel("wait", "Solo por HTTPS");
    $("#telNota").innerHTML = `Para llamar desde el navegador entra por <a class="link" href="https://${esc(S.cfg.host)}:8445/portal#telefonia">https://${esc(S.cfg.host)}:8445</a> (el navegador exige HTTPS para usar el micrófono).`;
    return;
  }
  try { T.cfg = await api("/api/sip"); } catch (e) { estadoTel("caido", "Sin datos SIP"); return; }
  if (!T.cfg.disponible) { estadoTel("wait", "No disponible"); $("#telNota").textContent = T.cfg.motivo; return; }
  estadoTel("wait", "Conectando…");
  const socket = new JsSIP.WebSocketInterface(`wss://${location.host}${T.cfg.ws_ruta}`);
  T.ua = new JsSIP.UA({
    sockets: [socket],
    uri: `sip:${T.cfg.usuario_sip}@${T.cfg.dominio}`,
    password: T.cfg.clave,
    display_name: S.yo.usuario.nombre,
    register: true,
    register_expires: 300,
    session_timers: false,
    user_agent: "OpenPulse Portal (JsSIP)",
  });
  T.ua.on("registered", () => { T.registrado = true; estadoTel("ok", `En línea · ext. ${T.cfg.ext}`); });
  T.ua.on("unregistered", () => { T.registrado = false; estadoTel("wait", "Desconectado"); });
  T.ua.on("registrationFailed", (e) => { T.registrado = false; estadoTel("caido", "Registro rechazado"); $("#telNota").textContent = `Asterisk rechazó el registro (${e.cause}). ¿Se ejecutó setup.ps1 después de actualizar?`; });
  T.ua.on("disconnected", () => { T.registrado = false; estadoTel("caido", "Sin conexión"); });
  T.ua.on("newRTCSession", (e) => nuevaSesion(e.session));
  T.ua.start();
  window.addEventListener("beforeunload", () => { try { T.ua.stop(); } catch (_) { /* nada */ } });
}

function nombreDe(ext) {
  const interno = { "600": "Prueba de eco", "610": "Grupo OpenPulse", "620": "Buzón de voz" }[ext];
  if (interno) return interno;
  const p = S.cfg.equipo.find((x) => x.ext === ext);
  return p ? p.nombre : `Ext. ${ext}`;
}

const opcionesMedia = () => ({
  mediaConstraints: { audio: true, video: false },
  pcConfig: { iceServers: T.cfg.ice, iceTransportPolicy: "relay" },
  rtcOfferConstraints: { offerToReceiveAudio: true, offerToReceiveVideo: false },
});

function marcar(ext) {
  if (T.sesion) return;
  if (!T.registrado) { avisoSinTelefono(ext); return; }
  T.quien = nombreDe(ext);
  try {
    T.ua.call(`sip:${ext}@${T.cfg.dominio}`, opcionesMedia());
  } catch (e) {
    barra("fin", "No se pudo iniciar la llamada: " + e.message);
  }
}

function avisoSinTelefono(ext) {
  // No abrir el enlace sip: sin avisar: en Windows puede abrir otra aplicacion (p. ej. Teams)
  const motivo = !window.isSecureContext
    ? `El teléfono del portal solo funciona por HTTPS. Entra por <a class="link" href="https://${esc(S.cfg.host)}:8445/portal#telefonia">https://${esc(S.cfg.host)}:8445</a>.`
    : `El teléfono del portal no está en línea (${esc($("#telEstado").textContent)}).`;
  T.quien = nombreDe(ext);
  barra("fin", "");
  $("#callBar").innerHTML = `<div class="cb-top"><div class="av" style="background:#fde68a;color:#92400e">!</div>
      <div><b>No se pudo llamar a ${esc(T.quien)}</b><span>${motivo}</span></div></div>
    <div class="cb-acts"><a class="btn ghost-dark" href="${esc(sip(ext))}">${icon("phone")}Abrir en Linphone</a><button class="btn ghost-dark" id="cbCerrar">Cerrar</button></div>`;
  $("#cbCerrar").onclick = () => $("#callBar").classList.add("hidden");
}

function nuevaSesion(s) {
  if (T.sesion) { s.terminate({ status_code: 486, reason_phrase: "Busy Here" }); return; }
  T.sesion = s;
  const entrante = s.direction === "incoming";
  if (entrante) {
    const id = s.remote_identity;
    T.quien = id.display_name || nombreDe(id.uri.user);
  }
  T.t0 = 0;
  T.muestras.clear();
  T.llamada = { id: idChat(), direccion: entrante ? "entrante" : "saliente", contacto: String(T.quien).slice(0, 120) || "Extensión" };
  // No esperar a que termine toda la recoleccion ICE: con el primer candidato "relay" (TURN) ya se puede llamar
  let listo = null;
  s.on("icecandidate", (e) => {
    if (/ typ relay /.test(e.candidate.candidate)) { clearTimeout(listo); listo = setTimeout(() => e.ready(), 250); }
  });
  const conectarAudio = (pc) => pc.addEventListener("track", (ev) => { $("#remoteAudio").srcObject = ev.streams[0]; });
  if (s.connection) conectarAudio(s.connection);
  s.on("peerconnection", (e) => conectarAudio(e.peerconnection));
  s.on("progress", () => { if (!entrante) barra("timbrando"); });
  s.on("accepted", () => { if (T.sesion === s) { tono(false); T.t0 = Date.now(); barra("en_llamada"); } });
  s.on("ended", () => fin("Llamada finalizada"));
  s.on("failed", (e) => {
    const motivo = { Busy: "Ocupado", Rejected: "Rechazada", Canceled: "Cancelada", "Unavailable": "No disponible", "Not Found": "Extensión no encontrada", "User Denied Media Access": "Permiso de micrófono denegado" }[e.cause] || e.cause;
    fin(motivo);
  });
  barra(entrante ? "entrante" : "llamando");
  if (entrante) tono(true);
}

function fin(msg) {
  tono(false);
  const llamada = T.llamada;
  const inicio = T.t0;
  T.llamada = null;
  T.t0 = 0;
  T.sesion = null;
  clearInterval(T.timer);
  if (llamada && S.yo?.usuario?.sub) {
    const duracion = inicio ? Math.min(86400, Math.max(0, Math.floor((Date.now() - inicio) / 1000))) : 0;
    const resultado = inicio ? "contestada" : llamada.direccion === "entrante" ? "perdida" : "sin_conexion";
    api("/api/llamadas", { method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ ...llamada, duracion, resultado }) }).then(cargarLlamadas).catch(() => {});
  }
  barra("fin", msg);
  setTimeout(() => { if (!T.sesion) $("#callBar").classList.add("hidden"); }, 3000);
}

async function cargarLlamadas() {
  const lista = $("#callHistory");
  try {
    const datos = await api("/api/llamadas");
    const nombres = { contestada: ["Contestada", "ok"], perdida: ["Perdida en el portal", "caido"], sin_conexion: ["Sin conexión", "wait"] };
    lista.innerHTML = datos.map((item) => {
      const [estado, clase] = nombres[item.resultado];
      return `<li><div><b>${esc(item.contacto)}</b><span>${item.direccion === "entrante" ? "Entrante" : "Saliente"} · ${esc(new Date(item.fecha).toLocaleString("es-PE"))}</span></div>
        <span>${item.duracion ? `${item.duracion} s` : "—"}</span><span class="pill ${clase}">${estado}</span></li>`;
    }).join("") || '<li>No hay llamadas registradas en el portal.</li>';
  } catch (_) { lista.textContent = "No se pudo leer el historial."; }
}

async function actualizarCalidad(sesion) {
  const indicador = $("#cbCalidad");
  if (!indicador || !sesion?.connection) return;
  try {
    const estadisticas = await sesion.connection.getStats();
    if (T.sesion !== sesion || !indicador.isConnected) return;
    let recibidos = 0, perdidos = 0, jitter = null;
    estadisticas.forEach((m) => {
      if (m.type !== "inbound-rtp" || (m.kind || m.mediaType) !== "audio") return;
      if (Number.isFinite(m.jitter) && m.packetsReceived > 0) jitter = Math.max(jitter ?? 0, m.jitter * 1000);
      if (!Number.isFinite(m.packetsReceived) || !Number.isFinite(m.packetsLost)) return;
      const previo = T.muestras.get(m.id);
      if (previo && m.packetsReceived >= previo[0]) {
        recibidos += m.packetsReceived - previo[0];
        perdidos += Math.max(0, m.packetsLost - previo[1]);
      }
      T.muestras.set(m.id, [m.packetsReceived, m.packetsLost]);
    });
    const total = recibidos + perdidos;
    indicador.textContent = `Audio recibido · jitter ${jitter == null ? "—" : `${decimalEs.format(jitter)} ms`} · pérdida ${total ? `${decimalEs.format(100 * perdidos / total)} %` : "—"}`;
  } catch (_) { indicador.textContent = "El navegador no pudo leer las estadísticas RTP."; }
}

function barra(estado, msg = "") {
  const b = $("#callBar");
  const textos = { llamando: "Llamando…", timbrando: "Timbrando…", entrante: "Llamada entrante", en_llamada: "En llamada · cifrada", fin: msg };
  let botones = "";
  if (estado === "entrante") {
    botones = `<button class="btn mint" id="cbContestar">${icon("phone")}Contestar</button><button class="btn danger" id="cbColgar">Rechazar</button>`;
  } else if (estado === "en_llamada") {
    botones = `<button class="btn ghost-dark" id="cbMute">${icon("mic")}<span>Silenciar</span></button><button class="btn ghost-dark" id="cbDtmf" aria-expanded="false" aria-controls="cbTonos">Teclado</button><button class="btn danger" id="cbColgar">${icon("phone")}Colgar</button>`;
  } else if (estado !== "fin") {
    botones = `<button class="btn danger" id="cbColgar">${icon("phone")}Colgar</button>`;
  }
  b.innerHTML = `<div class="cb-top"><div class="av" style="background:var(--mint);color:var(--mint-ink)">${esc(iniciales(T.quien) || "?")}</div>
      <div><b>${esc(T.quien)}</b><span>${esc(textos[estado])}${estado === "en_llamada" ? ' · <span id="cbT">0:00</span>' : ""}</span></div></div>
    ${estado === "en_llamada" ? `<p class="cb-quality" id="cbCalidad">Esperando estadísticas RTP…</p>
      <div class="cb-dtmf" id="cbTonos" hidden>${[..."123456789*0#"].map(t => `<button type="button" class="btn ghost-dark" data-tono="${t}">${t}</button>`).join("")}</div>
      <p id="cbDtmfEstado" class="cb-quality" role="status"></p>` : ""}
    <div class="cb-acts">${botones}</div>`;
  b.classList.remove("hidden");
  const colgar = $("#cbColgar");
  if (colgar) colgar.onclick = () => { try { T.sesion && T.sesion.terminate(); } catch (_) { fin("Llamada finalizada"); } };
  const contestar = $("#cbContestar");
  if (contestar) contestar.onclick = () => { tono(false); T.sesion.answer(opcionesMedia()); };
  const mute = $("#cbMute");
  if (mute) mute.onclick = () => {
    const silenciado = T.sesion.isMuted().audio;
    if (silenciado) T.sesion.unmute({ audio: true }); else T.sesion.mute({ audio: true });
    mute.querySelector("span").textContent = silenciado ? "Silenciar" : "Activar micrófono";
  };
  if (estado === "en_llamada") {
    const sesion = T.sesion;
    const dtmf = $("#cbDtmf"), tonos = $("#cbTonos");
    dtmf.onclick = () => { tonos.hidden = !tonos.hidden; dtmf.setAttribute("aria-expanded", String(!tonos.hidden)); };
    $$("[data-tono]", tonos).forEach((tecla) => { tecla.onclick = () => {
      try {
        const disponible = sesion.connection?.getSenders().some(sender => sender.track?.kind === "audio" && sender.dtmf?.canInsertDTMF);
        if (!disponible) throw new Error("DTMF no negociado");
        sesion.sendDTMF(tecla.dataset.tono, { transportType: "RFC2833" });
        $("#cbDtmfEstado").textContent = "Tono enviado";
      } catch (_) { $("#cbDtmfEstado").textContent = "No se pudo enviar el tono. Comprueba que la llamada esté conectada."; }
    }; });
    clearInterval(T.timer);
    let siguienteCalidad = 0;
    T.timer = setInterval(() => {
      const s = Math.floor((Date.now() - T.t0) / 1000);
      const e = $("#cbT");
      if (e) e.textContent = `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;
      if (s >= siguienteCalidad) { siguienteCalidad = s + 2; actualizarCalidad(sesion); }
    }, 500);
  }
}

function tono(activar) {
  if (!activar) { if (T.tono) { clearInterval(T.tono.iv); T.tono.ctx.close(); T.tono = null; } return; }
  try {
    const ctx = new (window.AudioContext || window.webkitAudioContext)();
    const sonar = () => {
      [440, 480].forEach((f) => {
        const o = ctx.createOscillator(), g = ctx.createGain();
        o.frequency.value = f; g.gain.value = 0.05;
        o.connect(g); g.connect(ctx.destination);
        o.start(); o.stop(ctx.currentTime + 1.2);
      });
    };
    sonar();
    T.tono = { ctx, iv: setInterval(sonar, 3000) };
  } catch (_) { /* sin audio: solo aviso visual */ }
}

iniciar();

/* ---------- detalle por servicio y seguridad (Operacion y SLA) ---------- */
const hhmm = (t) => new Date(t * 1000).toLocaleTimeString("es-PE", { hour: "2-digit", minute: "2-digit" });

function pintarDetalleServicios(datos) {
  // Disponibilidad: puntos sobre una escala 95-100 % con la meta (99,5 %) marcada. No son barras,
  // asi que la escala recortada no exagera longitudes.
  const MIN = 95;
  const pos = (p) => Math.max(0, Math.min(100, (p - MIN) / (100 - MIN) * 100));
  const disp = Object.entries(datos.servicios?.disponibilidad || {}).sort(([a], [b]) => a.localeCompare(b));
  $("#slaVentana").textContent = `Ventana medida: ${decimalEs.format(datos.ventana_horas ?? 0)} h (máx. 24 h) · meta ≥ 99,5 %`;
  $("#slaDisp").innerHTML = disp.length ? `
    <div class="dot-axis"><span></span><span class="axis-scale"><i style="left:0">95 %</i><i style="left:${pos(99.5)}%">meta 99,5 % ┆</i></span><span></span></div>
    ${disp.map(([nombre, pct]) => `
    <div class="dot-row" title="${esc(nombre)}: ${decimalEs.format(pct)} % disponible">
      <span class="dot-lbl">${esc(nombre)}</span>
      <span class="dot-track"><i class="dot-meta" style="left:${pos(99.5)}%"></i><i class="dot" style="left:${pos(pct)}%"></i></span>
      <span class="dot-val">${decimalEs.format(pct)} %</span>
    </div>`).join("")}` : `<p class="sub">Sin datos de disponibilidad en Prometheus.</p>`;

  // Latencia: un minigrafico por servicio, todos del mismo color (el nombre identifica la serie)
  const series = Object.entries(datos.servicios?.latencia || {}).sort(([a], [b]) => a.localeCompare(b));
  $("#slaLat").innerHTML = series.length ? series.map(([nombre, pts]) => {
    if (!pts.length) return "";
    const W = 300, H = 44, P = 3;
    const t0 = pts[0][0], t1 = pts.at(-1)[0];
    const vmax = Math.max(...pts.map((p) => p[1]), 1) * 1.15;
    const x = (t) => P + (t - t0) / Math.max(1, t1 - t0) * (W - 2 * P);
    const y = (v) => H - P - v / vmax * (H - 2 * P);
    const meta = vmax > 1000 ? `<line class="spark-meta" x1="${P}" x2="${W - P}" y1="${y(1000)}" y2="${y(1000)}"/>` : "";
    const paso = (W - 2 * P) / pts.length;
    const zonas = pts.map((p) => `<rect x="${(x(p[0]) - paso / 2).toFixed(1)}" y="0" width="${paso.toFixed(1)}" height="${H}"><title>${esc(nombre)} · ${hhmm(p[0])} · ${decimalEs.format(p[1])} ms</title></rect>`).join("");
    const ult = pts.at(-1)[1], mx = Math.max(...pts.map((p) => p[1]));
    return `<div class="spark-row">
      <span class="dot-lbl">${esc(nombre)}</span>
      <svg class="spark" viewBox="0 0 ${W} ${H}" preserveAspectRatio="none" role="img" aria-label="Latencia de ${esc(nombre)}: actual ${decimalEs.format(ult)} ms, máxima ${decimalEs.format(mx)} ms">${meta}<polyline points="${pts.map((p) => `${x(p[0]).toFixed(1)},${y(p[1]).toFixed(1)}`).join(" ")}"/><g class="spark-hit">${zonas}</g></svg>
      <span class="dot-val">${decimalEs.format(ult)} ms<small>máx. ${decimalEs.format(mx)}</small></span>
    </div>`;
  }).join("") : `<p class="sub">Sin datos de latencia en Prometheus.</p>`;
}

function pintarSeguridad(seg = {}, medidas = {}) {
  const f = seg.fail2ban || {}, d = seg.descartes || {};
  const n = (v) => Number.isFinite(v) ? decimalEs.format(v) : "—";
  const total = Object.values(d).reduce((a, b) => a + b, 0);
  const tarjeta = (titulo, valor, detalle) => `<article class="card card-b"><h3>${titulo}</h3><strong>${valor}</strong><p class="sub">${detalle}</p></article>`;
  const hay = Object.keys(f).length || Object.keys(d).length || Number.isFinite(medidas.bloqueos);
  $("#slaSeg").innerHTML = hay ? [
    tarjeta("IPs bloqueadas ahora", n(f.bloqueadas_ahora ?? medidas.bloqueos), "fail2ban: bloqueo de 1 h tras 3 fallos"),
    tarjeta("Bloqueos en total", n(f.bloqueos_totales), "desde que arrancó fail2ban"),
    tarjeta("Intentos fallidos", n(f.fallos_totales), "autenticación SIP rechazada"),
    tarjeta("Paquetes descartados", n(Object.keys(d).length ? total : medidas.descartes),
      `lista negra ${n(d.lista_negra ?? 0)} · límite UDP ${n(d.limite_sip_udp ?? 0)} · límite TLS ${n(d.limite_sip_tls ?? 0)}`),
  ].join("") : `<p class="sub">Sin medición: fail2ban o nftables no responden en la central.</p>`;
}
