/* OpenPulse AI - Portal unificado (sin dependencias externas) */
"use strict";

const ICONOS = {
  close: '<path d="m6 6 12 12M18 6 6 18"/>',
  calendar: '<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M16 3v4M8 3v4M3 10h18m-12 5h.01m6 0h.01m-6 3h.01"/>',
  search: '<circle cx="10.5" cy="10.5" r="6.5"/><path d="m16 16 4 4"/>',
  key: '<circle cx="8" cy="15" r="4"/><path d="m11 12 8-8 2 2-2 2 1.5 1.5L18 12l-2-2-3 3"/>',
  bell: '<path d="M18 8a6 6 0 1 0-12 0c0 7-3 7-3 9h18c0-2-3-2-3-9"/><path d="M10 21h4"/>',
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
const PALETA = ["g", "b", "p", "o", "r"];
const PAGINAS = { resumen: "Resumen", telefonia: "Telefonía", "chat-video": "Chat y video", nube: "Nube privada", asistente: "Asistente IA", operacion: "Operación y SLA", notificaciones: "Notificaciones", calendario: "Calendario", emergencias: "Emergencias", proyectos: "Proyectos y avisos", actas: "Actas de reunión", cuenta: "Mi perfil", admin: "Panel de administración" };
const ADMIN_SECCIONES = {admin:"resumen", "admin-resumen":"resumen", "admin-usuarios":"usuarios", "admin-invitaciones":"usuarios", "admin-configuracion":"configuracion", "admin-auditoria":"auditoria", "admin-equipos":"equipos"};
const VISTAS_MIEMBROS = new Set(["telefonia", "chat-video", "nube", "actas", "notificaciones", "calendario", "proyectos"]);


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
    const detalle = typeof datos.detail === "string" ? datos.detail : datos.detail?.[0]?.msg;
    return datos.error || detalle || `Error HTTP ${r.status}`;
  } catch (_) { return `Error HTTP ${r.status}`; }
}

async function api(ruta, opciones = {}) {
  const r = await fetch(ruta, { credentials: "same-origin", ...opciones });
  if (r.status === 401) { salirDelPortal(); throw new Error("Sesión expirada"); }
  const tipo = r.headers.get("content-type") || "";
  if (!r.ok) throw Object.assign(new Error(await errorApi(r)), {status:r.status});
  return tipo.includes("json") ? await r.json() : await r.text();
}

/* ------------------------------------------------------------------ estado global */
const S = { yo: null, cfg: null, acta: null, presencia: {}, estado: null };

const avisoSesion = "openpulse-cierre-sesion";
let alarmaSesion;
let verificandoSesion = false;
function ocultarPortal() {
  document.documentElement.classList.add("sesion-oculta");
}

function salirDelPortal() {
  ocultarPortal();
  location.replace("/");
}

function programarVencimiento(datos) {
  clearTimeout(alarmaSesion);
  if (datos.vence) {
    alarmaSesion = setTimeout(comprobarSesion, Math.max((datos.vence - datos.ahora) * 1000 + 250, 250));
  }
}

async function comprobarSesion() {
  if (!S.yo?.requiere_login || verificandoSesion) return;
  verificandoSesion = true;
  try {
    const respuesta = await fetch("/api/yo", {cache:"no-store", credentials:"same-origin"});
    if (!respuesta.ok) return;
    const datos = await respuesta.json();
    if (!datos.autenticado || datos.csrf !== S.yo.csrf) {
      ocultarPortal();
      location.replace("/login?error=session");
      return;
    }
    programarVencimiento(datos);
    aplicarPolitica(await api("/api/politica"));
  } catch (_) { /* La siguiente revisión vuelve a intentar la comprobación. */ }
  finally { verificandoSesion = false; }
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

document.addEventListener("click", evento => {
  const boton = evento.target.closest("[data-cerrar-dialog]");
  boton?.closest("dialog")?.close("cancel");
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

const ENLACE_ACUERDO = /^proyectos\/([a-f0-9-]{36})\/([0-9]{1,10})$/;
function ir() {
  const enlaceAcuerdo = location.hash.slice(1).match(ENLACE_ACUERDO);
  const enlaceAgenda = location.hash.slice(1).match(ENLACE_AGENDA);
  let p = enlaceAcuerdo ? "proyectos" : enlaceAgenda ? "calendario" : location.hash.slice(1) || "resumen";
  if (S.yo?.administrador && VISTAS_MIEMBROS.has(p)) {
    p = "resumen";
    history.replaceState(null, "", "#resumen");
  }
  const esAdmin = Object.hasOwn(ADMIN_SECCIONES, p);
  const pagina = esAdmin ? (S.yo?.administrador ? "admin" : "resumen")
    : Object.hasOwn(PAGINAS, p) && (!["notificaciones", "emergencias", "proyectos", "calendario"].includes(p) || S.yo?.usuario?.sub) ? p : "resumen";
  if (!S.cfg) return;
  const vista = pagina === "actas" ? "asistente" : pagina;
  $$("[data-page]").forEach((s) => s.classList.toggle("hidden", s.dataset.page !== vista));
  $$(".nav a[data-p]").forEach((a) => {
    a.classList.toggle("on", a.dataset.p === pagina);
    if (a.dataset.p === pagina) a.setAttribute("aria-current", "page");
    else a.removeAttribute("aria-current");
  });
  if (vista === "asistente") tab(pagina === "actas" ? "actas" : "chat");
  $("#crumb").textContent = S.yo.administrador && pagina === "asistente" ? "Asistente de administración" : PAGINAS[pagina];
  menuAbierto(false);
  if (pagina === "operacion" || pagina === "resumen") cargarEstado();
  if (pagina === "resumen") cargarInicioTrabajo();
  if (pagina === "operacion") cargarMonitoreo();
  if (pagina === "admin") seleccionarAdmin(ADMIN_SECCIONES[p]);
  if (pagina === "notificaciones") abrirBandeja();
  if (pagina === "calendario") abrirCalendario(enlaceAgenda?.[2], enlaceAgenda?.[1] ? "proyecto" : "reunion");
  if (pagina === "emergencias") abrirEmergencias();
  if (pagina === "proyectos") abrirEspacios(enlaceAcuerdo);
  if (pagina === "actas") cargarProyectosActa();
  if (pagina === "telefonia") { cargarLlamadas(); cargarGrabaciones(); }
  if (pagina === "resumen" || pagina === "telefonia" || pagina === "chat-video") sincronizarPresencia();
  if (pagina === "chat-video") { cargarReunionesHoy(); cargarSalas(); }
  if (pagina === "nube" && !$("#nubeFrame").getAttribute("src")) $("#nubeFrame").src = S.cfg.enlaces.archivos;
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
  $(".nav a[data-p='admin']").classList.toggle("hidden", !S.yo.administrador);
  if (S.yo.administrador) {
    $('[data-page="cuenta"]').classList.add("perfil-admin");
    $('[data-page="asistente"]').classList.add("admin-assistant");
    $("#perfilDatosTitulo").textContent = "Foto de perfil";
    $$("[data-miembro]").forEach((elemento) => elemento.classList.add("hidden"));
    $$("[data-gestion]").forEach((elemento) => elemento.classList.remove("hidden"));
    $("#navEquipo").textContent = "Supervisión";
    $("#inicioDescripcion").textContent = "Consulta la presencia del equipo, el estado de los servicios y la actividad del portal.";
    $("#chatEmptyTitle").textContent = "¿Qué necesitas gestionar?";
    $("#chatEmptyLead").textContent = "Consulta sobre usuarios, auditoría y seguridad del portal.";
    $("#chatIn").placeholder = "Pregunta sobre usuarios, auditoría o servicios…";
    $('[data-p="asistente"]').lastChild.textContent = "Asistente de administración";
  }
  iniciarAdmin();
  if (S.yo.requiere_login) {
    programarVencimiento(S.yo);
    setInterval(comprobarSesion, 15000);
    document.addEventListener("visibilitychange", () => { if (!document.hidden) comprobarSesion(); });
  }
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
          <span>Mi perfil</span>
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
  $$("[data-link]").forEach(a => {
    const enlace = S.cfg.enlaces[a.dataset.link];
    a.href = enlace || "#";
    if (!enlace && ["grafana","uptime"].includes(a.dataset.link)) a.classList.add("hidden");
  });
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
  if (!S.yo.administrador) prepararTeclado();
  $("#callPrev").onclick = () => cargarLlamadas(paginaLlamadas - 1);
  $("#callNext").onclick = () => cargarLlamadas(paginaLlamadas + 1);
  iniciarPerfil();
  iniciarEspacios();
  iniciarEmergencias();
  iniciarTelefono();
  if (S.yo.administrador) {
    $("#refreshTeamPresence").onclick = sincronizarPresencia;
    setInterval(sincronizarPresencia, 15000);
  } else {
    iniciarNotificaciones();
    iniciarCalendario();
    $("#inicioBuscar").onclick = async () => {
      const persona = await elegirContacto("chat");
      if (persona) await abrirChatContacto(persona);
    };
    iniciarTalk();
    iniciarChatNativo();
  }
  $$("[data-refresh]").forEach((b) => { b.onclick = () => {
    cargarEstado();
    if (location.hash === "#operacion") cargarMonitoreo();
  }; });
  $("#exportServices").onclick = exportarServicios;
  iniciarChat();
  if (!S.yo.administrador) iniciarActas();
  $$(".tabs button[data-tab]").forEach((b) => { b.onclick = () => { location.hash = b.dataset.tab === "actas" ? "#actas" : "#asistente"; }; });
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
  const extensiones = new Set([S.cfg.sip.eco, S.cfg.sip.grupo, S.cfg.sip.buzon, S.cfg.extension_administracion, ...S.cfg.equipo.map((persona) => persona.ext)]);
  $("#openKeypad").onclick = () => {
    destino.value = principal.value;
    destino.setCustomValidity("");
    ventana.showModal();
    destino.focus();
  };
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
  if (S.yo.administrador) return S.cfg.extension_administracion;
  const u = S.yo && S.yo.usuario ? S.yo.usuario.usuario : "";
  const p = S.cfg.equipo.find((x) => x.kc === u || x.nc === u);
  return p ? p.ext : "";
}

function pintarDirectorio() {
  const usuario = S.yo.usuario.usuario;
  const filas = S.cfg.equipo.map((p, i) => {
    const tono = PALETA[i % PALETA.length];
    const propia = [p.kc,p.nc].includes(usuario);
    return `<div class="row"><div class="av pastel ${tono}">${esc(iniciales(p.nombre))}<span class="pres-dot" data-pres-dot="${esc(p.nc)}" style="background:var(--muted)" aria-hidden="true"></span></div>
      <div class="who"><b>${esc(p.nombre)}${propia ? '<span class="me">TÚ</span>' : ""}</b><span>${esc(p.rol)} · <span class="pres-inline" data-pres-txt="${esc(p.nc)}">Consultando…</span></span></div>
      ${p.ext ? `<span class="ext">${esc(p.ext)}</span>` : ""}
      ${S.yo.administrador || propia || !p.ext ? "" : `<button class="btn sm" data-llamar="${esc(p.ext)}">${icon("phone")}Llamar</button>`}</div>`;
  }).join("");
  $("#dirResumen").innerHTML = filas;
  $("#dirTel").innerHTML = filas;
}

function tab(nombre) {
  $$(".tabs button[data-tab]").forEach((b) => {
    b.classList.toggle("on", b.dataset.tab === nombre);
    b.setAttribute("aria-pressed", String(b.dataset.tab === nombre));
  });
  $("#assistantPageTitle").textContent = S.yo.administrador ? "Asistente de administración"
    : nombre === "actas" ? "Actas de reunión" : "Asistente IA";
  $("#assistantPageLead").textContent = S.yo.administrador
    ? "Guía para gestionar el acceso, auditar cambios y supervisar los servicios de OpenPulse."
    : nombre === "actas"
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
    <tr><td data-label="Servicio"><b>${esc(s.nombre)}</b></td><td data-label="Componente">${esc(s.detalle)}</td><td data-label="Estado"><span class="pill ${s.estado}">${TXT_ESTADO[s.estado]}</span></td>
    <td data-label="Respuesta" class="latency-cell">${s.estado === "caido" ? "—" : `${Number(s.ms)} ms`}</td><td data-label="Detalle" class="crumbs">${esc(notaServicio(s.nota))}</td></tr>`).join("");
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
    const origen = datos.medidas.exportador === 1 ? "Exportador operativo" : "Exportador sin respuesta";
    const voz = datos.medidas.voz_activa || 0;
    $("#monitorStatus").textContent = `${origen} · ${voz} canales de voz con RTCP válido · cobertura mensual ${decimalEs.format(datos.cobertura_30d_pct)} %.`;
    pintarSerie($("#promDisponibilidad"), datos.series.disponibilidad, " %", 100);
    pintarSerie($("#promLatencia"), datos.series.latencia, " ms");
    for (const tarjeta of $$('[data-metrica]')) {
      const medida = tarjeta.dataset.metrica;
      const valor = datos.medidas[medida];
      const estado = $(".pill", tarjeta);
      const [cumple, unidad, aviso] = METAS_PROMETHEUS[medida];
      const clasificacion = !Number.isFinite(valor) ? "wait" : cumple(valor) ? "ok" : aviso?.(valor) ? "degradado" : "caido";
      estado.className = `pill ${clasificacion}`;
      const sinDatos = medida === "disponibilidad" ? "Cobertura insuficiente en 30 días"
        : tarjeta.dataset.sla === "voz" && medida !== "marcado" ? "Sin muestra RTCP" : "Sin medición";
      estado.textContent = clasificacion === "wait" ? sinDatos : medida === "marcado"
        ? `${decimalEs.format(valor)} · ${clasificacion === "ok" ? "Configurado" : "Distinto de EF"}`
        : `${decimalEs.format(valor)}${unidad} · ${{ ok: "Cumple", degradado: "Cerca del límite", caido: "Fuera de meta" }[clasificacion]}`;
    }
    pintarDetalleServicios(datos);
    pintarSeguridad(datos.seguridad, datos.medidas);
  } catch (error) {
    $("#monitorStatus").textContent = error.message;
    for (const tarjeta of $$('[data-metrica]')) {
      const estado = $(".pill", tarjeta);
      estado.className = "pill wait";
      estado.textContent = "Sin actualización";
    }
  }
}

/* ------------------------------------------------------------------ chat con el asistente */
function formato(t) {
  return String(t).split("```").map((parte, indice) => indice % 2
    ? `<pre><code>${esc(parte.replace(/^[\w+-]{0,24}\n/, ""))}</code></pre>`
    : esc(parte).replace(/\[([^\]\n]+)\]\(#([a-z0-9/-]+)\)/g, (marca, etiqueta, pagina) => {
      const permitido = Object.hasOwn(ADMIN_SECCIONES, pagina) ? S.yo?.administrador
        : Object.hasOwn(PAGINAS, pagina) && (!S.yo?.administrador || !VISTAS_MIEMBROS.has(pagina));
      return permitido || !S.yo?.administrador && ENLACE_ACUERDO.test(pagina) ? `<a class="chat-guide-link" href="#${pagina}">${etiqueta}</a>` : marca;
    }).replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>").replace(/`([^`]+)`/g, "<code>$1</code>"))
    .join("");
}

const C = { items: [], actual: null, ocupada: false, vacio: null };

async function iniciarChat() {
  const input = $("#chatIn");
  C.vacio = $("#chatEmpty");
  cabeceraChat();
  $$("[data-asistente-contacto]", C.vacio).forEach((boton) => {
    boton.onclick = async () => {
      const modo = boton.dataset.asistenteContacto;
      const persona = await elegirContacto(modo);
      if (persona) await ejecutarOrdenContacto({modo, personas:[persona]});
    };
  });
  $("#assistantForm").onsubmit = (e) => { e.preventDefault(); enviarChat(); };
  input.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && !e.shiftKey && !e.isComposing) { e.preventDefault(); enviarChat(); }
  });
  input.addEventListener("input", () => {
    input.style.height = "auto";
    input.style.height = Math.min(input.scrollHeight, 140) + "px";
  });
  C.destacadas = S.cfg.preguntas_frecuentes || $$("#chips .chip").map(boton => boton.textContent);
  const usarPregunta = boton => {
    if (!boton || C.ocupada) return;
    input.value = boton.textContent;
    enviarChat();
  };
  $("#chips").onclick = evento => usarPregunta(evento.target.closest(".chip"));
  if (S.yo.administrador) prepararGuiaAdmin(usarPregunta);
  pintarPreguntas(C.destacadas);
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
  $("#chatMode").onchange = actualizarModoChat;
  aplicarPolitica(S.cfg.politica);
  if (S.yo.requiere_login) {
    try { C.items = await api("/api/conversaciones"); }
    catch (error) { estadoChat(`No se pudo cargar el historial. ${error.message}`); }
  } else {
    $("#chatSearch").disabled = true;
  }
  pintarHistorial();
}

function prepararGuiaAdmin(usarPregunta) {
  const dialog = $("#chatGuideDialog");
  const grupos = S.cfg.guia_administracion?.length ? S.cfg.guia_administracion
    : [{titulo:"Procedimientos", preguntas:C.destacadas}];
  C.iniciales = grupos.map(grupo => grupo.preguntas[0]).filter(Boolean).slice(0, 3);
  $("#chatGuideGroups").innerHTML = grupos.map(grupo => `
    <details class="admin-guide-group">
      <summary>${esc(grupo.titulo)}<span>${grupo.preguntas.length}</span></summary>
      <ul>${grupo.preguntas.map(pregunta => `<li><button type="button" data-guide-question>${esc(pregunta)}</button></li>`).join("")}</ul>
    </details>`).join("");
  $("#chatGuideOpen").onclick = () => dialog.showModal();
  dialog.onclick = evento => {
    const pregunta = evento.target.closest("[data-guide-question]");
    if (pregunta && !C.ocupada) {
      dialog.close();
      usarPregunta(pregunta);
    } else if (evento.target.closest(".admin-guide-links a")) {
      dialog.close();
    }
  };
}

function pintarPreguntas(preguntas = [], relacionadas = false) {
  const lista = $("#chips");
  if (S.yo.administrador && preguntas.length) preguntas = relacionadas ? preguntas.slice(0, 2) : C.iniciales;
  const encabezado = S.yo.administrador ? "Sugerencias" : "Preguntas frecuentes";
  $("#chatSuggestions").classList.toggle("hidden", !preguntas.length);
  $("#chatFaqTitle").textContent = relacionadas ? "Preguntas relacionadas" : encabezado;
  $("#chatFaqTitle").classList.toggle("hidden", !preguntas.length);
  lista.classList.toggle("hidden", !preguntas.length);
  lista.replaceChildren(...preguntas.map((pregunta) => {
    const boton = document.createElement("button");
    boton.type = "button";
    boton.className = "chip";
    boton.textContent = pregunta;
    return boton;
  }));
}

function aplicarPolitica(politica) {
  S.cfg.politica = politica || {ia_local:true, ia_externa:true};
  const {ia_local, ia_externa} = S.cfg.politica;
  const disponible = S.yo.requiere_login && Boolean(S.cfg.proveedores_externos?.length);
  $("#chatExternalOption").hidden = !disponible;
  $("#chatExternal").disabled = !disponible || !ia_externa;
  if ($("#chatExternal").disabled) $("#chatLocal").checked = true;
  $("#chatPolicyNotice").textContent = [
    !ia_local && "IA local deshabilitada por el administrador.",
    !ia_externa && "IA externa deshabilitada por el administrador.",
  ].filter(Boolean).join(" ");
  $("#genBtn").disabled = !ia_local || Boolean(A.procesando);
  actualizarModoChat();
}

function actualizarModoChat() {
  const externos = S.cfg.proveedores_externos || [];
  $("#chatModeNotice").textContent = $("#chatExternal").checked
    ? `Para preguntas fuera de la guía, solo se envía el mensaje actual a ${externos.join(", ")}. La selección vale para un envío.`
    : S.cfg.ollama_disponible
      ? "Las preguntas frecuentes se responden desde la guía."
      : "Modo ligero. Las preguntas del portal se responden desde la guía.";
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
  $("#chatProvider").textContent = C.actual?.proveedor
    || (S.yo.administrador ? "Guía de administración e IA local" : "Guía de OpenPulse e IA local");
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
  const relacionadas = item?.relacionadas || [];
  const visibles = S.yo.administrador ? relacionadas.filter(pregunta => C.destacadas.includes(pregunta)) : relacionadas;
  if (item?.mensajes.length && visibles.length) pintarPreguntas(visibles, true);
  else pintarPreguntas(C.destacadas);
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
  $("#chatMode").disabled = ocupada;
  $("#assistantForm").setAttribute("aria-busy", String(ocupada));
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
  const { id, titulo, fijada, mensajes, proveedor, relacionadas = [] } = item;
  if (S.yo.requiere_login) {
    try {
      await api(`/api/conversaciones/${id}`, {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ titulo, fijada, mensajes, proveedor, relacionadas }),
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
  const orden = S.yo.administrador ? null : leerOrdenContacto(texto, contactosDisponibles);
  if (orden) {
    bloquearChat(true);
    try { await ejecutarOrdenContacto(orden); }
    finally { bloquearChat(false); }
    return;
  }
  const actual = C.actual || { id: idChat(), titulo: texto.slice(0, 75), fijada: false, mensajes: [], proveedor: "" };
  const mensajes = [...actual.mensajes, { role: "user", content: texto }].slice(-16);
  const modo = $("#chatExternal").checked ? "externo" : "local";
  $("#chatLocal").checked = true;
  actualizarModoChat();
  input.value = "";
  input.style.height = "auto";
  C.vacio.remove();
  pintarPreguntas();
  bloquearChat(true);
  const pregunta = burbuja("user", texto);
  const respuesta = burbuja("assistant", "");
  respuesta.classList.add("typing");
  estadoChat("Consultando al asistente…");
  let contenido = "", proveedor = "", terminado = false;
  let relacionadas = [];
  try {
    const r = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json", Accept: "application/x-ndjson" },
      body: JSON.stringify({ mensajes, modo }),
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
        $("#chatProvider").textContent = proveedor;
      } else if (evento.tipo === "relacionadas" && Array.isArray(evento.preguntas)) {
        relacionadas = evento.preguntas.filter(pregunta => typeof pregunta === "string").slice(0, 3);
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
    await guardarChat({ ...actual, mensajes: historial.slice(-32), proveedor, relacionadas });
    pintarPreguntas(relacionadas, true);
  } catch (error) {
    estadoChat(error.message);
    respuesta.remove();
    pregunta.remove();
    if (!C.actual?.mensajes.length) {
      $("#msgs").append(C.vacio);
      pintarPreguntas(C.destacadas);
    } else {
      pintarPreguntas(C.actual.relacionadas, true);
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
  $("#actaTareaCampo").classList.remove("hidden");
  if (A.url) URL.revokeObjectURL(A.url);
  A.url = URL.createObjectURL(f);
  $("#dropName").innerHTML = `${icon("check")} <b>${esc(f.name)}</b> · ${(f.size / 1048576).toFixed(1)} MB`;
}

async function cargarProyectosActa() {
  if (!S.yo?.usuario?.sub) return;
  const selector = $("#actaProyecto");
  const previa = selector.value;
  try {
    const {proyectos} = await api("/api/espacios");
    selector.replaceChildren(new Option("Sala general de actas", ""),
                             ...proyectos.filter(p => !p.archivado).map(p => new Option(p.nombre, p.id)));
    if ([...selector.options].some(o => o.value === previa)) selector.value = previa;
  } catch { /* El flujo habitual de actas sigue disponible. */ }
}

function segundosCita(cita) {
  const buscada = norm(cita);
  const segmento = buscada && S.acta.segmentos.find(s => norm(s.text).includes(buscada));
  if (!segmento || !/^\d+:\d{2}:\d{2}$/.test(segmento.start || "")) return null;
  const [h,m,s] = segmento.start.split(":").map(Number);
  return h*3600 + m*60 + s;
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
  $("#actaLimite").textContent = `Hasta ${S.cfg.max_audio_min} minutos y ${S.cfg.max_audio_mb} MB por archivo.`;
  $("#dlFuente").onclick = () => descargarTexto(S.acta.transcripcion,
    S.acta.tarea === "translate" ? "Traduccion_EN.txt" : "Transcripcion.txt", "text/plain");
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
  if (A.procesando) return;
  const texto = $("#actaTexto").value.trim();
  if (!A.archivo && !texto) { mostrarError("#genErr", "Sube o graba un audio, o pega el texto de la reunión."); return; }
  $("#genErr").classList.add("hidden");
  const fd = new FormData();
  const tarea = A.archivo ? $("#actaTarea").value : "transcribe";
  if (A.archivo) fd.append("audio", A.archivo, A.archivo.name); else fd.append("texto", texto);
  fd.append("tarea", tarea);
  const fase = tarea === "translate" ? "Traduciendo a inglés con Whisper"
    : A.archivo ? "Procesando el audio" : "Preparando la fuente";
  A.procesando = true;
  $("#genBtn").disabled = true;
  const t0 = Date.now();
  const tick = setInterval(() => {
    const s = Math.round((Date.now() - t0) / 1000);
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
    A.procesando = false;
    $("#genBtn").disabled = S.cfg.politica?.ia_local === false;
    $("#genInfo").textContent = "";
  }
}

function mostrarError(sel, msg) { const e = $(sel); e.textContent = msg; e.classList.remove("hidden"); }

function mostrarRevision() {
  const { acta, metricas, segmentos, tarea, idioma_original } = S.acta;
  const traduccion = tarea === "translate";
  $("#actaFuenteTitulo").textContent = traduccion ? "Traducción al inglés" : "Fuente de la reunión";
  $("#trans").lang = S.acta.idioma_salida || "es";
  const nota = $("#actaModoNota");
  nota.textContent = traduccion
    ? "La traducción es una referencia. Escucha el audio original para confirmar nombres, cifras y citas antes de publicar."
    : "La fuente está lista. Completa el resumen y agrega los acuerdos que confirmes al revisarla.";
  nota.classList.toggle("hidden", Boolean(metricas.llm_modelo));
  pasos(2);
  $("#actaIn").classList.add("hidden");
  $("#actaRev").classList.remove("hidden");
  $("#pubMsg").classList.add("hidden");
  $("#revOk").checked = false; $("#pubOk").disabled = true;
  const ok = acta.acuerdos.filter((a) => a.verificado).length;
  const medidas = [];
  if (idioma_original) {
    const idiomas = new Intl.DisplayNames(["es"], {type: "language"});
    medidas.push(["Whisper", metricas.whisper_modelo], ["Idioma original", idiomas.of(idioma_original)],
      ["Audio", `${metricas.duracion_audio_s} s`], [traduccion ? "Traducción" : "Transcripción", `${metricas.stt_s} s`]);
  }
  if (metricas.llm_modelo) {
    medidas.push(["Redacción", `${metricas.llm_modelo} · ${metricas.llm_s} s`],
      ["Acuerdos con respaldo", `${ok}/${acta.acuerdos.length}`]);
  }
  $("#metrics").innerHTML = medidas.map(([k, v]) => `<span class="metric">${esc(k)}: <b>${esc(v)}</b></span>`).join("");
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
      <label class="f">Cita de la fuente
        <textarea class="in" data-k="cita" rows="1" maxlength="1500">${esc(a.cita)}</textarea>
      </label>
    </div>`).join("");
  $("#acBody").innerHTML = html || `<p class="crumbs">${S.acta.metricas.llm_modelo ? "No se identificaron acuerdos explícitos." : "Agrega los acuerdos que verifiques en la fuente."}</p>`;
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
    const proyecto = modo === "aprobada" ? $("#actaProyecto").value : "";
    const datos = {acta, modo, revisado:$("#revOk").checked, titulo:S.acta.titulo, transcripcion:S.acta.transcripcion};
    if (proyecto) {
      datos.proyecto = proyecto;
      S.acta.revision ||= idChat();
      datos.revision = S.acta.revision;
      datos.acta = {...acta, acuerdos:acta.acuerdos.map(a => ({...a, marca_s:segundosCita(a.cita)}))};
    }
    const r = proyecto ? await mutarCuenta("/api/actas/publicar", "POST", datos) : await api("/api/actas/publicar", {
      method:"POST", headers:{"Content-Type":"application/json"}, body:JSON.stringify(datos),
    });
    let estadoAudio = "";
    if (r.revision && A.archivo) {
      const fuente = new FormData();
      fuente.append("audio", A.archivo);
      try {
        await api("/api/actas/" + encodeURIComponent(r.revision) + "/audio",
                  {method:"PUT", headers:{"X-CSRF-Token":S.yo.csrf}, body:fuente});
      } catch {
        estadoAudio = " El acta quedó guardada. Vuelve a pulsar Aprobar para reintentar adjuntar el audio.";
      }
    }
    pasos(modo === "aprobada" ? 4 : 2);
    msg.className = "alert ok";
    msg.innerHTML = r.proyecto
      ? `Acta guardada en el proyecto. Sus acuerdos están listos para asignar.${estadoAudio} <a class="link" href="#proyectos">Ir a proyectos</a>`
      : `${modo === "aprobada" ? "Acta aprobada y publicada" : "Borrador enviado"} en la sala «${esc(r.sala)}». <a class="link" href="${esc(r.url_acceso || r.url)}" target="_blank" rel="noopener">Abrir en Talk</a>`;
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
  const metodo = S.acta.metricas.llm_modelo
    ? `Borrador redactado con ${S.acta.metricas.llm_modelo}.`
    : "Acta preparada en una plantilla editable.";
  const l = [`# Acta — ${S.acta.titulo}`, "", `> ${metodo} ${$("#revOk").checked ? "Revisada por " + S.yo.usuario.nombre : "BORRADOR pendiente de revisión humana"}.`, "",
    "## Resumen", "", a.resumen, "", "## Temas", "", ...a.temas.map((t) => `- ${t}`), "", "## Acuerdos", "",
    "| # | Acción | Responsable | Fecha | Cita |", "|---|---|---|---|---|",
    ...a.acuerdos.map((x, i) => `| ${i + 1} | ${x.accion} | ${x.responsable} | ${x.fecha} | "${(x.cita || "").replace(/\|/g, "/")}" |`), "",
    S.acta.tarea === "translate" ? "## Traducción al inglés" : "## Fuente", "",
    ...S.acta.segmentos.map((s) => `- [${s.start}] ${s.text}`)];
  descargarTexto(l.join("\n"), `Acta_${S.acta.titulo.replace(/[^\w-]+/g, "_")}.md`, "text/markdown");
}

function descargarTexto(texto, nombre, tipo) {
  const url = URL.createObjectURL(new Blob([texto], { type: `${tipo};charset=utf-8` }));
  const enlace = Object.assign(document.createElement("a"), { href: url, download: nombre });
  enlace.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

function reiniciarActa() {
  S.acta = null; A.archivo = null;
  if (A.url) URL.revokeObjectURL(A.url);
  A.url = null;
  $("#actaTarea").value = "transcribe";
  $("#actaTareaCampo").classList.add("hidden");
  $("#dropName").textContent = ""; $("#actaTexto").value = ""; $("#fileIn").value = "";
  $("#actaRev").classList.add("hidden"); $("#actaIn").classList.remove("hidden");
  pasos(1);
}

/* ------------------------------------------------------------------ Talk: salas y presencia */
const ESTADOS = {
  online: ["En línea", "var(--ok)"], away: ["Ausente", "var(--warn)"], dnd: ["No molestar", "var(--bad)"],
  busy: ["Ocupado", "var(--accent)"], offline: ["Desconectado", "var(--muted)"], llamada: ["En una llamada", "var(--accent)"],
  desconocido: ["Sin datos de presencia", "var(--muted)"],
};

function estadoPresencia(persona) {
  const estado = S.presencia[persona];
  const [etiqueta, color] = ESTADOS[estado?.en_llamada ? "llamada" : estado?.estado] || ESTADOS.desconocido;
  if (estado?.portal && estado.nextcloud) return [etiqueta, color, "Portal y Nextcloud"];
  if (estado?.portal) return [etiqueta, color, "Portal"];
  return [etiqueta, color, estado?.nextcloud ? "Nextcloud" : ""];
}

function actualizarDirectorio() {
  $$('[data-pres-txt]').forEach((elemento) => {
    const [etiqueta, color, origen] = estadoPresencia(elemento.dataset.presTxt);
    elemento.textContent = etiqueta;
    elemento.style.color = color;
    elemento.title = origen || etiqueta;
  });
  $$('[data-pres-dot]').forEach((elemento) => {
    elemento.style.background = estadoPresencia(elemento.dataset.presDot)[1];
  });
}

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

// Talk se muestra dentro del portal (iframe); Caddy permite que Nextcloud se incruste solo aqui (:8445)
function abrirTalkAqui(url, titulo, desplazar = true) {
  const marco = $("#talkFrame");
  $("#talkTitulo").textContent = titulo || "Conversaciones";
  $("#talkNueva").href = url;
  if (marco.dataset.url !== url) { marco.dataset.url = url; marco.src = url; }
  marco.dataset.token = (url.match(/\/call\/([a-z0-9]+)/i) || [])[1] || "";
  $("#talkPanel").classList.remove("hidden");
  if (!desplazar) return;
  if (location.hash !== "#chat-video") location.hash = "#chat-video";
  setTimeout(() => $("#talkPanel").scrollIntoView({ behavior: "smooth", block: "start" }), 50);
}

function iniciarTalk() {
  const abrirCon = async (boton, pedir, titulo) => {
    boton.disabled = true;
    try {
      const r = await pedir();
      abrirTalkAqui(r.url_acceso || r.url, titulo(r));
      return r;
    } catch (e) {
      mostrarError("#reunionInfo", e.message);
      $("#reunionInfo").className = "alert err";
    } finally {
      boton.disabled = false;
    }
  };
  document.addEventListener("click", (e) => {
    const b = e.target.closest("[data-copiar-inv]");
    if (b) { e.preventDefault(); copiarTexto(b.dataset.copiarInv, b, "Invitación copiada"); }
    const t = e.target.closest("[data-talk-url]");
    if (t) { e.preventDefault(); abrirTalkAqui(t.dataset.talkUrl, t.dataset.talkTitulo); }
  });
  $("#talkGrabar").onclick = alternarGrabacionReunion;
  $("#nubeInicio").onclick = () => { $("#nubeFrame").src = S.cfg.enlaces.archivos; };
  $("#talkCerrar").onclick = () => {
    if (GR.rec?.state === "recording") GR.rec.stop();   // al cerrar la reunión, la grabación se procesa sola
    const marco = $("#talkFrame");
    marco.src = "about:blank";
    delete marco.dataset.url;
    $("#talkPanel").classList.add("hidden");
  };
  $("#btnSalaActas").onclick = () => abrirCon($("#btnSalaActas"), () => api("/api/talk/sala-actas"), () => `Sala «${S.cfg.sala_actas}»`);
  $("#btnReunion").onclick = async () => {
    const r = await abrirCon($("#btnReunion"), () => api("/api/talk/reunion", { method: "POST" }), (x) => x.nombre);
    if (!r) return;
    const info = $("#reunionInfo");
    info.className = "alert ok";
    info.innerHTML = `Sala creada: <b>${esc(r.nombre)}</b>. Pulsa <b>Iniciar llamada</b> en el recuadro de Talk de abajo. Enlace para invitar a un cliente (no necesita cuenta):
      <div class="dial" style="margin-top:8px"><input class="in" id="reunionUrl" readonly value="${esc(r.url)}"><button class="btn sm" type="button" id="reunionCopiar">${icon("copy")}Copiar enlace</button></div>
      <div style="margin-top:8px">${botonesCompartir(r.nombre, r.url)}</div>`;
    $("#reunionCopiar").onclick = () => copiarTexto($("#reunionUrl").value, $("#reunionCopiar"), "Enlace copiado");
    cargarReunionesHoy();
  };
  $("#reunionesRefrescar").onclick = cargarReunionesHoy;
  $("#presRefrescar").onclick = sincronizarPresencia;
  $("#refreshTeamPresence").onclick = sincronizarPresencia;
  setInterval(sincronizarPresencia, 15000);
  document.addEventListener("visibilitychange", () => { if (!document.hidden) sincronizarPresencia(); });
  anunciarPresencia();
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
        <button class="btn sm mint" type="button" data-talk-url="${esc(r.url_acceso || r.url)}" data-talk-titulo="${esc(r.nombre)}">${icon("video")}Abrir aquí</button>
        ${botonesCompartir(r.nombre, r.url)}
      </div>
    </div>`).join("");
}

function anunciarPresencia() {
  if (!S.yo?.csrf || S.yo.administrador || document.hidden) return Promise.resolve();
  return api("/api/presencia/latido", {
    method:"POST", headers:{"Content-Type":"application/json", "X-CSRF-Token":S.yo.csrf},
    body: JSON.stringify({llamada: Boolean(T.t0)}),
  }).catch(() => {});
}

let presenciaEnCurso = false;
async function sincronizarPresencia() {
  if (document.hidden || presenciaEnCurso) return;
  presenciaEnCurso = true;
  try {
    await anunciarPresencia();
    if (["", "#resumen", "#telefonia", "#chat-video"].includes(location.hash)) await cargarPresencia();
  } finally { presenciaEnCurso = false; }
}

async function cargarPresencia() {
  let d;
  try { d = await api("/api/presencia"); } catch (e) {
    S.presencia = {};
    actualizarDirectorio();
    $("#teamPresenceStamp").textContent = "Presencia no disponible";
    $("#presHora").textContent = "Presencia no disponible";
    $("#presencia").innerHTML = `<div class="row crumbs">No se pudo leer la presencia: ${esc(e.message)}</div>`;
    return;
  }
  S.presencia = d.presencia || {};
  actualizarDirectorio();
  const mia = miExtension();
  $("#presencia").innerHTML = S.cfg.equipo.map((p, i) => {
    const e = S.presencia[p.nc] || {};
    const [txt, color, origen] = estadoPresencia(p.nc);
    const tono = PALETA[i % PALETA.length];
    const msg = [e.icono, e.mensaje].filter(Boolean).join(" ");
    const yo = p.ext === mia;
    return `<div class="row">
      <div class="av pastel ${tono}">${esc(iniciales(p.nombre))}<span class="pres-dot" style="background:${color}"></span></div>
      <div class="who"><b>${esc(p.nombre)}${yo ? '<span class="me">TÚ</span>' : ""}</b><span style="color:${color};font-weight:600">${esc(txt)}</span>${origen ? `<span> · ${esc(origen)}</span>` : ""}${msg ? `<span> · ${esc(msg)}</span>` : ""}</div>
      ${yo || S.yo.administrador ? "" : `<button class="btn sm" type="button" data-chat-con="${esc(p.nc)}">${icon("msg")}Chat</button>
      ${p.ext ? `<button class="btn sm" data-llamar="${esc(p.ext)}">${icon("phone")}Llamar</button>` : ""}`}
    </div>`;
  }).join("");
  const activos = Object.values(S.presencia).filter(persona => persona.portal || persona.nextcloud).length;
  $("#teamPresenceStamp").textContent = `${activos} con actividad · actualizado ${d.hora}`;
  $("#presHora").textContent = `${d.nextcloud_disponible ? "Portal y Nextcloud" : "Portal · Nextcloud sin respuesta"} · actualizado ${d.hora}`;
}

/* ------------------------------------------------------------------ telefono del portal (WebRTC + JsSIP) */
const T = { ua: null, cfg: null, sesion: null, registrado: false, quien: "", t0: 0, timer: null,
  tono: null, llamada: null, muestras: new Map() };

function estadoTel(tipo, texto) {
  if (S.yo.administrador) {
    $("#emergenciaTelefono").textContent = tipo === "ok"
      ? "Teléfono de recepción conectado."
      : `Teléfono de recepción · ${texto}`;
    return;
  }
  const p = $("#telEstado");
  p.className = `pill ${tipo}`;
  p.textContent = texto;
  pintarVozEmergencia();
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
  if (ext === S.cfg.extension_administracion) return "Administración OpenPulse";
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

async function marcar(ext) {
  if (S.yo.administrador) return;
  if (ext === S.cfg.extension_administracion) {
    try {
      const estado = await api("/api/emergencias");
      if (estado.privacidad) {
        aviso({titulo:"Canal de emergencias cerrado", texto:"Administración tiene activado el modo de privacidad."});
        return;
      }
    } catch (error) {
      aviso({titulo:"No se pudo comprobar el canal", texto:error.message});
      return;
    }
  }
  if (T.sesion) return;
  if (!T.registrado) { avisoSinTelefono(ext); return; }
  T.quien = nombreDe(ext);
  T.haciaEmergencia = ext === S.cfg.extension_administracion;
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
  T.grabando = false; T.grabo = false;
  const entrante = s.direction === "incoming";
  if (entrante) {
    T.haciaEmergencia = false;
    const id = s.remote_identity;
    T.quien = id.display_name || nombreDe(id.uri.user);
  }
  T.t0 = 0;
  T.muestras.clear();
  T.calidad = {muestras:0, paquetes:0, recibidos:0, perdidos:0, jitter:0, conJitter:0, rtt_ms:null};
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
  s.on("accepted", () => { if (T.sesion === s) { tono(false); T.t0 = Date.now(); barra("en_llamada"); anunciarPresencia(); } });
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
  anunciarPresencia();
  T.sesion = null;
  clearInterval(T.timer);
  let resumen = "";
  if (llamada && S.yo?.usuario?.sub && !S.yo.administrador) {
    const duracion = inicio ? Math.min(86400, Math.max(0, Math.floor((Date.now() - inicio) / 1000))) : 0;
    const resultado = inicio ? "contestada" : llamada.direccion === "entrante" ? "perdida" : "sin_conexion";
    const q = T.calidad;
    const redondear = valor => Math.round(valor * 10) / 10;
    const calidad = q?.paquetes ? {muestras:q.muestras, paquetes:q.paquetes,
      jitter_ms:q.conJitter ? redondear(q.jitter/q.conJitter) : null,
      perdida_pct:redondear(100*q.perdidos/q.paquetes), rtt_ms:q.rtt_ms, audio_recibido:q.recibidos > 0} : null;
    resumen = calidad ? `${calidad.audio_recibido ? "Audio recibido" : "Sin paquetes de audio recibidos"} · ${calidad.muestras} muestras · pérdida ${calidad.perdida_pct} % · jitter ${calidad.jitter_ms ?? "—"} ms`
                      : inicio ? "La llamada se conectó. El navegador no recogió muestras de audio." : "No hubo una llamada conectada para medir.";
    mutarCuenta("/api/llamadas","POST",{ ...llamada, duracion, resultado, calidad }).then(() => { cargarLlamadas(1); cargarNotificaciones(); }).catch(() => {});
  }
  barra("fin", msg);
  if (resumen) {
    const info = document.createElement("p");
    info.className = "cb-quality";
    info.textContent = resumen;
    $("#callBar").append(info);
    const cerrar = document.createElement("button");
    cerrar.type = "button";
    cerrar.className = "btn sm ghost-dark";
    cerrar.textContent = "Cerrar resumen";
    cerrar.onclick = () => $("#callBar").classList.add("hidden");
    $(".cb-acts",$("#callBar")).append(cerrar);
  } else setTimeout(() => { if (!T.sesion && !$("#callBar .cb-quality")) $("#callBar").classList.add("hidden"); }, 3000);
  if (T.grabo) { T.grabo = false; T.grabando = false; setTimeout(avisarGrabacion, 2500); }
}

let paginaLlamadas = 1;
let consultaLlamadas = 0;
async function cargarLlamadas(pagina = paginaLlamadas) {
  const consulta = ++consultaLlamadas;
  const lista = $("#callHistory");
  try {
    const datos = await api(`/api/llamadas?pagina=${pagina}`);
    if (consulta !== consultaLlamadas) return;
    paginaLlamadas = datos.pagina;
    $("#callPrev").disabled = paginaLlamadas <= 1;
    $("#callNext").disabled = paginaLlamadas >= datos.paginas;
    $("#callPage").textContent = datos.total ? `Página ${datos.pagina} de ${datos.paginas} · ${datos.total} llamadas` : "Sin llamadas";
    const nombres = { contestada: ["Contestada", "ok"], perdida: ["Perdida en el portal", "caido"], sin_conexion: ["Sin conexión", "wait"] };
    lista.innerHTML = datos.llamadas.map((item) => {
      const [estado, clase] = nombres[item.resultado];
      return `<li><div><b>${esc(item.contacto)}</b><span>${item.direccion === "entrante" ? "Entrante" : "Saliente"} · ${esc(new Date(item.fecha).toLocaleString("es-PE"))}</span></div>
        <span>${item.duracion ? `${item.duracion} s` : "—"}${item.calidad ? `<small class="sub">Pérdida ${item.calidad.perdida_pct} % · jitter ${item.calidad.jitter_ms ?? "—"} ms</small>` : ""}</span><span class="pill ${clase}">${estado}</span></li>`;
    }).join("") || '<li>No hay llamadas registradas en el portal.</li>';
  } catch (_) {
    if (consulta === consultaLlamadas) {
      const error = document.createElement("li");
      error.textContent = "No se pudo leer el historial.";
      lista.replaceChildren(error);
    }
  }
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
      const previo = T.muestras.get(m.id) || [0,0];
      if (previo && m.packetsReceived >= previo[0]) {
        recibidos += m.packetsReceived - previo[0];
        perdidos += Math.max(0, m.packetsLost - previo[1]);
      }
      T.muestras.set(m.id, [m.packetsReceived, m.packetsLost]);
    });
    const total = recibidos + perdidos;
    if (total && T.calidad) {
      T.calidad.muestras += 1;
      T.calidad.paquetes += total;
      T.calidad.recibidos += recibidos;
      T.calidad.perdidos += perdidos;
      if (jitter != null) { T.calidad.jitter += jitter; T.calidad.conJitter += 1; }
      estadisticas.forEach(m => {
        if (m.type === "transport" && m.selectedCandidatePairId) {
          const par = estadisticas.get(m.selectedCandidatePairId);
          if (Number.isFinite(par?.currentRoundTripTime)) T.calidad.rtt_ms = Math.round(par.currentRoundTripTime * 1000);
        }
      });
    }
    indicador.textContent = `${T.calidad?.recibidos ? "Audio recibido" : "Esperando audio"} · jitter ${jitter == null ? "—" : `${decimalEs.format(jitter)} ms`} · pérdida ${total ? `${decimalEs.format(100 * perdidos / total)} %` : "—"}`;
  } catch (_) { indicador.textContent = "El navegador no pudo leer las estadísticas RTP."; }
}

function barra(estado, msg = "") {
  const b = $("#callBar");
  const textos = { llamando: "Llamando…", timbrando: "Timbrando…", entrante: "Llamada entrante", en_llamada: "En llamada · cifrada", fin: msg };
  let botones = "";
  if (estado === "entrante") {
    botones = `<button class="btn mint" id="cbContestar">${icon("phone")}Contestar</button><button class="btn danger" id="cbColgar">Rechazar</button>`;
  } else if (estado === "en_llamada") {
    const grabable = !S.yo.administrador && !T.haciaEmergencia;
    botones = `<button class="btn ghost-dark" id="cbMute">${icon("mic")}<span>Silenciar</span></button>${grabable ? `<button class="btn ghost-dark${T.grabando ? " grabando" : ""}" id="cbGrabar" title="Graba la llamada (*3) para generar el acta con la IA">${icon(T.grabando ? "stop" : "spark")}<span>${T.grabando ? "Detener" : "Grabar"}</span></button><button class="btn ghost-dark" id="cbDtmf" aria-expanded="false" aria-controls="cbTonos">Teclado</button>` : ""}<button class="btn danger" id="cbColgar">${icon("phone")}Colgar</button>`;
  } else if (estado !== "fin") {
    botones = `<button class="btn danger" id="cbColgar">${icon("phone")}Colgar</button>`;
  }
  b.innerHTML = `<div class="cb-top"><div class="av" style="background:var(--mint);color:var(--mint-ink)">${esc(iniciales(T.quien) || "?")}</div>
      <div><b>${esc(T.quien)}</b><span>${esc(textos[estado])}${estado === "en_llamada" ? ' · <span id="cbT">0:00</span>' : ""}</span></div></div>
    ${estado === "en_llamada" ? `<p class="cb-quality" id="cbCalidad">Esperando estadísticas RTP…</p>
      <div class="cb-dtmf" id="cbTonos" hidden>${[..."123456789*0#"].map(t => `<button type="button" class="btn ghost-dark" data-tono="${t}">${t}</button>`).join("")}</div>
      <p id="cbDtmfEstado" class="cb-quality" role="status">${T.grabando ? '<span class="rec"><span class="dot"></span>Grabando la llamada · ambas partes oyen un pitido cada 15 s</span>' : ""}</p>` : ""}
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
    if (dtmf) dtmf.onclick = () => { tonos.hidden = !tonos.hidden; dtmf.setAttribute("aria-expanded", String(!tonos.hidden)); };
    $$("[data-tono]", tonos).forEach((tecla) => { tecla.onclick = () => {
      try {
        const disponible = sesion.connection?.getSenders().some(sender => sender.track?.kind === "audio" && sender.dtmf?.canInsertDTMF);
        if (!disponible) throw new Error("DTMF no negociado");
        sesion.sendDTMF(tecla.dataset.tono, { transportType: "RFC2833" });
        $("#cbDtmfEstado").textContent = "Tono enviado";
      } catch (_) { $("#cbDtmfEstado").textContent = "No se pudo enviar el tono. Comprueba que la llamada esté conectada."; }
    }; });
    const grabar = $("#cbGrabar");
    if (grabar) grabar.onclick = () => {
      try {
        const disponible = sesion.connection?.getSenders().some(sender => sender.track?.kind === "audio" && sender.dtmf?.canInsertDTMF);
        if (!disponible) throw new Error("DTMF no negociado");
        sesion.sendDTMF("*3", { transportType: "RFC2833", duration: 160, interToneGap: 120 });   // automixmon de Asterisk
        T.grabando = !T.grabando;
        if (T.grabando) T.grabo = true;
        barra("en_llamada");
      } catch (_) { $("#cbDtmfEstado").textContent = "No se pudo activar la grabación. Comprueba que la llamada esté conectada."; }
    };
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

/* ------------------------------------------------------------------ chat nativo (Talk como la propia persona) */
const CH = { salas: [], activa: null, ultimo: 0, gen: 0, ids: new Set(), previos: null,
  llamadas: new Map(), ignoradas: new Set(), timbre: null };

const miUid = () => S.yo?.usuario?.usuario || "";
const personaDe = (uid) => (S.cfg.contactos_chat || S.cfg.equipo).find((p) => p.nc === uid);
const dormir = (ms) => new Promise((r) => setTimeout(r, ms));
const enChat = () => location.hash === "#chat-video" && !document.hidden;

function iniciarChatNativo() {
  iniciarSelectorContacto();
  $("#chatForm").onsubmit = (e) => { e.preventDefault(); enviarMensaje(); };
  $("#chatTexto").addEventListener("keydown", (e) => {
    if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); enviarMensaje(); }
  });
  $("#chatTexto").addEventListener("input", (e) => { e.target.style.height = "auto"; e.target.style.height = Math.min(e.target.scrollHeight, 140) + "px"; });
  document.addEventListener("click", (e) => {
    const s = e.target.closest("[data-chat-sala]");
    if (s) { e.preventDefault(); abrirSala(s.dataset.chatSala); pedirPermisoAvisos(); }
    const c = e.target.closest("[data-chat-con]");
    if (c) { e.preventDefault(); chatCon(c.dataset.chatCon); }
    const v = e.target.closest("[data-video-sala]");
    if (v) { e.preventDefault(); unirseVideo(v.dataset.videoSala); }
    const r = e.target.closest("[data-resumir-sala]");
    if (r) { e.preventDefault(); resumirSala(r.dataset.resumirSala, r); }
    const x = e.target.closest("[data-borrar-msg]");
    if (x) { e.preventDefault(); borrarMensaje(x.dataset.borrarMsg, x); }
    const programar = e.target.closest("[data-programar-sala]");
    if (programar) abrirFormularioAgenda({chat:programar.dataset.programarSala});
    if (e.target.closest("[data-chat-volver]")) { e.preventDefault(); $("#chatApp").classList.remove("abierta"); $("#chatApp").scrollIntoView({ block: "start" }); }
  });
  cargarSalas();
  setInterval(cargarSalas, 6000);
}

async function cargarSalas() {
  let d;
  try { d = await api("/api/talk/salas"); } catch (e) {
    $("#chatSalas").innerHTML = `<div class="row crumbs">No se pudo conectar con Talk: ${esc(e.message)}
      <a class="btn sm mint" style="margin-top:8px" href="/auth/login">Reconectar chat</a></div>`;
    return;
  }
  avisarNovedades(d);
  CH.salas = d.salas;
  pintarSalas();
  pintarContador(d.no_leidos);
  if (CH.activa) pintarCabecera();
}

function pintarContador(n) {
  const a = $('.nav a[data-p="chat-video"]');
  let b = a.querySelector(".nav-badge");
  if (!n) { if (b) b.remove(); document.title = "OpenPulse AI"; return; }
  if (!b) { b = document.createElement("span"); b.className = "nav-badge"; a.append(b); }
  b.textContent = n > 99 ? "99+" : String(n);
  document.title = `(${n}) OpenPulse AI`;
}

function avatarSala(s, i) {
  const tono = PALETA[i % PALETA.length];
  if (s.tipo === 1) return `<div class="av pastel ${tono}">${esc(iniciales(s.nombre))}</div>`;
  return `<div class="av pastel ${tono}">${icon(s.tipo === 3 ? "video" : "users")}</div>`;
}

function pintarSalas() {
  const cont = $("#chatSalas");
  if (!CH.salas.length) { cont.innerHTML = `<div class="row crumbs">Aún no tienes conversaciones. Elige a alguien en «+ Nuevo chat».</div>`; return; }
  cont.innerHTML = CH.salas.map((s, i) => {
    const u = s.ultimo;
    const prev = u ? (u.sistema ? u.texto : `${u.nombre}: ${u.texto}`) : "";
    return `<button type="button" class="chat-sala${s.token === CH.activa ? " on" : ""}" data-chat-sala="${esc(s.token)}">
      ${avatarSala(s, i)}
      <span class="cs-txt"><b>${esc(s.nombre)}</b><small>${s.en_llamada ? `${icon("video")} Videollamada en curso` : esc(prev)}</small></span>
      ${s.no_leidos ? `<span class="cs-badge${s.mencion ? " men" : ""}">${s.no_leidos}</span>` : ""}
    </button>`;
  }).join("");
}

function pintarCabecera() {
  const s = CH.salas.find((x) => x.token === CH.activa);
  if (!s) return;
  const p = s.tipo === 1 ? personaDe(s.contraparte) : null;
  const [txt, color] = estadoPresencia(p?.nc);
  const sub = p ? `<span data-pres-txt="${esc(p.nc)}" style="color:${color}">${esc(txt)}</span>` : `<span>${s.tipo === 3 ? "Sala pública" : "Grupo"}</span>`;
  $("#chatCab").innerHTML = `<button class="btn sm chat-volver" type="button" data-chat-volver title="Volver a las conversaciones" aria-label="Volver a las conversaciones">${icon("chev")}</button>
    <div class="who"><b>${esc(s.nombre)}</b>${sub}</div><div class="sp"></div>
    ${p?.ext ? `<button class="btn sm" type="button" data-llamar="${esc(p.ext)}" title="Llamar a ${esc(p.nombre)} (${esc(p.ext)})">${icon("phone")}Llamar</button>` : ""}
    <button class="btn sm" type="button" data-programar-sala="${esc(s.token)}" aria-haspopup="dialog">${icon("calendar")}Programar reunión</button>
    <button class="btn sm" type="button" data-resumir-sala="${esc(s.token)}" title="La IA local redacta un resumen con acuerdos a partir del chat">${icon("spark")}Resumir con IA</button>
    <button class="btn sm mint" type="button" data-video-sala="${esc(s.token)}" title="${s.en_llamada ? "Unirme a la videollamada" : "Iniciar videollamada"}">${icon("video")}${s.en_llamada ? "Unirme a la videollamada" : "Videollamada"}</button>`;
}

async function chatCon(uid) {
  try {
    const r = await api("/api/talk/directo", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ usuario: uid }) });
    if (location.hash !== "#chat-video") location.hash = "#chat-video";
    await cargarSalas();
    if (!r.sala.token) throw new Error("Talk no devolvió una conversación.");
    abrirSala(r.sala.token);
    return true;
  } catch (e) {
    aviso({ titulo: "No se pudo abrir el chat", texto: e.message, icono: "alert" });
    return false;
  }
}

const hora = (t) => new Date(t * 1000).toLocaleTimeString("es-PE", { hour: "2-digit", minute: "2-digit" });

// Eventos internos de Talk que no se muestran como mensaje (los borrados actualizan la burbuja original)
const EVENTOS_OCULTOS = new Set(["message_deleted", "message_edited", "reaction", "reaction_deleted", "reaction_revoked", "history_cleared"]);

function marcarBorrado(id) {
  const el = $(`#chatMsgs [data-id="${CSS.escape(String(id))}"]`);
  if (!el || el.classList.contains("borrado")) return;
  el.classList.add("borrado");
  el.querySelector("p").textContent = el.classList.contains("mio") ? "Eliminaste este mensaje" : "Se eliminó este mensaje";
  el.querySelector(".msg-borrar")?.remove();
}

function agregarMensajes(lista) {
  const cont = $("#chatMsgs");
  const abajo = cont.scrollHeight - cont.scrollTop - cont.clientHeight < 80;
  let anterior = cont.lastElementChild?.dataset.autor || "";
  for (const m of lista) {
    if (!m.id || CH.ids.has(m.id)) continue;
    CH.ids.add(m.id);
    CH.ultimo = Math.max(CH.ultimo, m.id);
    if (m.sistema && EVENTOS_OCULTOS.has(m.evento)) {
      if (m.evento === "message_deleted" && m.padre) marcarBorrado(m.padre);
      continue;
    }
    const el = document.createElement("div");
    el.dataset.id = m.id;
    if (m.sistema) {
      el.className = "msg sis";
      el.innerHTML = `<span>${esc(m.texto)} · ${hora(m.fecha)}</span>`;
      anterior = "";
    } else {
      const mio = m.autor === miUid();
      el.className = `msg${mio ? " mio" : ""}${m.borrado ? " borrado" : ""}`;
      el.dataset.autor = m.autor;
      const texto = m.borrado ? (mio ? "Eliminaste este mensaje" : "Se eliminó este mensaje") : m.texto;
      const borrar = mio && !m.borrado
        ? `<button class="msg-borrar" type="button" data-borrar-msg="${esc(m.id)}" title="Eliminar para todos" aria-label="Eliminar mensaje">${icon("trash")}</button>` : "";
      el.innerHTML = `${!mio && anterior !== m.autor ? `<b>${esc(m.nombre)}</b>` : ""}<p>${esc(texto)}</p><time>${hora(m.fecha)}</time>${borrar}`;
      anterior = m.autor;
    }
    cont.append(el);
  }
  if (abajo || lista.some((m) => m.autor === miUid())) cont.scrollTop = cont.scrollHeight;
}

async function borrarMensaje(id, boton) {
  const ok = await dialogo({ titulo: "Eliminar mensaje", texto: "Se eliminará para todos los participantes de la conversación. Talk solo permite eliminar tus mensajes de las últimas 6 horas.", aceptar: "Eliminar para todos" });
  if (!ok) return;
  boton.disabled = true;
  try {
    await api(`/api/talk/salas/${encodeURIComponent(CH.activa)}/mensajes/${encodeURIComponent(id)}`, { method: "DELETE" });
    marcarBorrado(id);
  } catch (e) {
    boton.disabled = false;
    aviso({ titulo: "No se eliminó el mensaje", texto: e.message, icono: "alert" });
  }
}

async function abrirSala(token) {
  $("#chatApp").classList.add("abierta");   // en el celular la conversación ocupa toda la tarjeta (como WhatsApp)
  if (matchMedia("(max-width: 760px)").matches) $("#chatApp").scrollIntoView({ block: "start" });
  CH.activa = token; CH.ultimo = 0; CH.ids.clear();
  cargarAgendaChat(token);
  const gen = ++CH.gen;
  pintarSalas(); pintarCabecera();
  $("#chatMsgs").innerHTML = `<div class="crumbs" style="padding:16px">Cargando mensajes…</div>`;
  ["#chatTexto", "#chatEnviar"].forEach((s) => { $(s).disabled = false; });
  let d;
  try { d = await api(`/api/talk/salas/${encodeURIComponent(token)}/mensajes`); } catch (e) {
    $("#chatMsgs").innerHTML = `<div class="crumbs" style="padding:16px">No se pudieron leer los mensajes: ${esc(e.message)}</div>`;
    return;
  }
  if (gen !== CH.gen) return;
  $("#chatMsgs").innerHTML = "";
  agregarMensajes(d.mensajes);
  $("#chatMsgs").scrollTop = $("#chatMsgs").scrollHeight;
  const s = CH.salas.find((x) => x.token === token);
  if (s) { s.no_leidos = 0; pintarSalas(); pintarContador(CH.salas.reduce((a, x) => a + x.no_leidos, 0)); }
  if (matchMedia("(min-width: 761px)").matches) $("#chatTexto").focus();   // en el celular no abrir el teclado solo
  escuchar(gen);
}

async function escuchar(gen) {
  // Espera larga (long polling) de Talk: el mensaje aparece apenas llega, sin recargar
  while (gen === CH.gen) {
    if (!enChat() || !CH.ultimo) { await dormir(2500); if (!CH.ultimo && enChat() && gen === CH.gen) await recargarSala(gen); continue; }
    try {
      const d = await api(`/api/talk/salas/${encodeURIComponent(CH.activa)}/mensajes?desde=${CH.ultimo}&esperar=1`);
      if (gen !== CH.gen) return;
      agregarMensajes(d.mensajes);
    } catch (_) { await dormir(4000); }
  }
}

async function recargarSala(gen) {
  try {
    const d = await api(`/api/talk/salas/${encodeURIComponent(CH.activa)}/mensajes`);
    if (gen === CH.gen) agregarMensajes(d.mensajes);
  } catch (_) { /* reintenta en la siguiente vuelta */ }
}

async function enviarMensaje() {
  const caja = $("#chatTexto");
  const texto = caja.value.trim();
  if (!texto || !CH.activa) return;
  caja.value = ""; caja.style.height = "auto";
  try {
    const r = await api(`/api/talk/salas/${encodeURIComponent(CH.activa)}/mensajes`, {
      method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ texto }),
    });
    agregarMensajes([r.mensaje]);
  } catch (e) {
    caja.value = texto;
    aviso({ titulo: "No se envió el mensaje", texto: e.message, icono: "alert" });
  }
}

function unirseVideo(token) {
  const s = CH.salas.find((x) => x.token === token);
  quitarAviso(`llamada-${token}`);
  abrirTalkAqui(`${S.cfg.enlaces.nextcloud_https}/call/${token}`, `Videollamada · ${s ? s.nombre : "Talk"}`);
}

/* Preparación de actas desde chat o desde una grabación de Talk. */
function llevarAActa(titulo, { texto = "", archivo = null, irAhora = true } = {}) {
  reiniciarActa();
  $("#actaTitulo").value = titulo;
  if (archivo) elegirArchivo(archivo); else $("#actaTexto").value = texto;
  if (irAhora) location.hash = "#actas";
  return generarActa();
}

async function resumirSala(token, boton) {
  const s = CH.salas.find((x) => x.token === token);
  boton.disabled = true;
  try {
    const r = await api(`/api/talk/salas/${encodeURIComponent(token)}/transcripcion`);
    if (!r.mensajes) { aviso({ titulo: "No hay mensajes para resumir", texto: "Esta conversación aún no tiene mensajes escritos.", icono: "alert" }); return; }
    llevarAActa(`Resumen del chat «${s ? s.nombre : "Talk"}» · ${new Date().toLocaleDateString("es-PE")}`, { texto: r.texto });
  } catch (e) {
    aviso({ titulo: "No se pudo leer el chat", texto: e.message, icono: "alert" });
  } finally { boton.disabled = false; }
}

const GR = { rec: null, flujos: [], ctx: null, trozos: [], t0: 0, timer: null, token: "", titulo: "" };

async function avisarEnSala(token, texto) {
  if (!token) return;
  try {
    await api(`/api/talk/salas/${encodeURIComponent(token)}/mensajes`, {
      method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ texto }),
    });
  } catch (_) { /* el aviso en el chat es informativo */ }
}

async function alternarGrabacionReunion() {
  if (GR.rec && GR.rec.state === "recording") { GR.rec.stop(); return; }
  if (!navigator.mediaDevices?.getDisplayMedia || !window.MediaRecorder) {
    await dialogo({ titulo: "Grabación no disponible", texto: "Usa Chrome o Edge actualizados por HTTPS para grabar la reunión.", soloAviso: true });
    return;
  }
  const ok = await dialogo({ titulo: "Grabar la reunión",
    texto: "Se grabará el audio de esta pestaña (los demás participantes) y tu micrófono. En la ventana que aparece elige «Esta pestaña» y activa «Compartir audio de la pestaña». Se avisará en el chat de la sala que la reunión se está grabando; al detener, se prepara la fuente para que completes o revises el acta antes de publicarla.",
    aceptar: "Empezar" });
  if (!ok) return;
  let pantalla;
  try {
    pantalla = await navigator.mediaDevices.getDisplayMedia({ video: true, audio: true, preferCurrentTab: true, selfBrowserSurface: "include", systemAudio: "include" });
  } catch (_) { return; }
  if (!pantalla.getAudioTracks().length) {
    pantalla.getTracks().forEach((t) => t.stop());
    await dialogo({ titulo: "Falta el audio de la pestaña", texto: "Vuelve a intentarlo y activa «Compartir audio de la pestaña» al elegir esta pestaña.", soloAviso: true });
    return;
  }
  let mic = null;
  try { mic = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true } }); } catch (_) { /* solo la pestaña */ }
  const ctx = new AudioContext();
  const destino = ctx.createMediaStreamDestination();
  ctx.createMediaStreamSource(new MediaStream(pantalla.getAudioTracks())).connect(destino);
  if (mic) ctx.createMediaStreamSource(mic).connect(destino);
  const tipo = ["audio/webm;codecs=opus", "audio/webm", "audio/ogg"].find((t) => MediaRecorder.isTypeSupported(t)) || "";
  Object.assign(GR, { ctx, flujos: [pantalla, mic].filter(Boolean), trozos: [], t0: Date.now(),
    token: $("#talkFrame").dataset.token || "", titulo: $("#talkTitulo").textContent || "Reunión" });
  GR.rec = new MediaRecorder(destino.stream, tipo ? { mimeType: tipo } : undefined);
  GR.rec.ondataavailable = (e) => { if (e.data.size) GR.trozos.push(e.data); };
  GR.rec.onstop = terminarGrabacionReunion;
  pantalla.getVideoTracks().forEach((t) => { t.onended = () => { if (GR.rec?.state === "recording") GR.rec.stop(); }; });
  GR.rec.start(1000);
  $("#talkGrabar").innerHTML = `${icon("stop")}Detener grabación`;
  $("#talkGrabar").classList.add("on");
  GR.timer = setInterval(() => {
    const s = Math.round((Date.now() - GR.t0) / 1000);
    $("#talkRecInfo").innerHTML = `<span class="rec"><span class="dot"></span>Grabando ${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}</span>`;
  }, 500);
  avisarEnSala(GR.token, `🔴 ${S.yo.usuario.nombre} está grabando esta reunión para generar el acta con la IA local del Estudio (el audio no sale del servidor).`);
}

async function terminarGrabacionReunion() {
  clearInterval(GR.timer);
  GR.flujos.forEach((f) => f.getTracks().forEach((t) => t.stop()));
  try { GR.ctx.close(); } catch (_) { /* ya cerrado */ }
  $("#talkGrabar").innerHTML = `${icon("mic")}Grabar reunión`;
  $("#talkGrabar").classList.remove("on");
  $("#talkRecInfo").textContent = "";
  const blob = new Blob(GR.trozos, { type: GR.rec.mimeType || "audio/webm" });
  const ext = (blob.type.includes("ogg") ? "ogg" : "webm");
  const nombre = `reunion_${new Date().toISOString().slice(0, 16).replace(/[:T]/g, "-")}.${ext}`;
  avisarEnSala(GR.token, `⏹ Grabación detenida. El acta se revisará antes de publicarse en la sala «${S.cfg.sala_actas}».`);
  GR.rec = null;
  if (!blob.size) { aviso({ titulo: "La grabación quedó vacía", texto: "No se capturó audio.", icono: "alert" }); return; }
  // La reunión sigue: el acta se genera en segundo plano y se avisa cuando está lista para revisar
  const titulo = GR.titulo.replace(/^Videollamada · /, "Reunión · ") + ` · ${new Date().toLocaleDateString("es-PE")}`;
  $("#talkRecInfo").innerHTML = `<span class="rec"><span class="spinner"></span>Generando el acta… puedes seguir en la reunión</span>`;
  aviso({ id: "acta-proceso", titulo: "Preparando el acta", texto: "Whisper está procesando el audio de la reunión.", icono: "spark" });
  await llevarAActa(titulo, { archivo: new File([blob], nombre, { type: blob.type }), irAhora: false });
  $("#talkRecInfo").textContent = "";
  quitarAviso("acta-proceso");
  if (S.acta) {
    aviso({ id: "acta-lista", fijo: true, icono: "check", titulo: "Acta lista para revisar", texto: titulo,
      acciones: [["Revisar ahora", () => { location.hash = "#actas"; }, "mint"], ["Más tarde", () => {}, ""]] });
  } else {
    aviso({ id: "acta-lista", fijo: true, icono: "alert", titulo: "No se pudo generar el acta",
      texto: $("#genErr").textContent || "Revisa que la IA esté encendida.",
      acciones: [["Ver detalle", () => { location.hash = "#actas"; }, ""]] });
  }
}

/* grabaciones de llamadas telefónicas (*3) -> acta con IA */
async function cargarGrabaciones() {
  const lista = $("#grabLista");
  let d;
  try { d = await api("/api/grabaciones"); } catch (e) { lista.innerHTML = `<li>No se pudieron leer las grabaciones: ${esc(e.message)}</li>`; return; }
  lista.innerHTML = d.grabaciones.map((g) => `<li class="grab-item">
      <div><b>Llamada con ${esc(g.con)}</b><span>${esc(new Date(g.fecha).toLocaleString("es-PE"))} · ${Math.floor(g.segundos / 60)}:${String(g.segundos % 60).padStart(2, "0")}</span></div>
      <audio controls preload="none" src="/api/grabaciones/${encodeURIComponent(g.nombre)}"></audio>
      <span class="grab-acts"><button class="btn sm mint" type="button" data-grab-acta="${esc(g.nombre)}" data-grab-con="${esc(g.con)}">${icon("spark")}Generar acta</button>
      <button class="btn sm" type="button" data-grab-borrar="${esc(g.nombre)}" title="Borrar grabación">${icon("trash")}</button></span></li>`).join("")
    || "<li>Aún no hay grabaciones. Durante una llamada pulsa «Grabar».</li>";
}

async function actaDeGrabacion(nombre, con) {
  try {
    const r = await fetch(`/api/grabaciones/${encodeURIComponent(nombre)}`, { credentials: "same-origin" });
    if (!r.ok) throw new Error(await errorApi(r));
    const blob = await r.blob();
    llevarAActa(`Llamada con ${con} · ${new Date().toLocaleDateString("es-PE")}`, { archivo: new File([blob], nombre, { type: "audio/wav" }) });
  } catch (e) { aviso({ titulo: "No se pudo abrir la grabación", texto: e.message, icono: "alert" }); }
}

async function avisarGrabacion() {
  try {
    const d = await api("/api/grabaciones");
    const g = d.grabaciones[0];
    if (!g || Date.now() - new Date(g.fecha).getTime() > 3 * 3600 * 1000) return;
    aviso({ id: "grabacion-lista", fijo: true, icono: "mic", titulo: `Llamada con ${g.con} grabada`,
      texto: "¿Generar el acta con la IA local? La revisas antes de publicarla.",
      acciones: [["Generar acta", () => actaDeGrabacion(g.nombre, g.con), "mint"], ["Más tarde", () => {}, ""]] });
    if (location.hash === "#telefonia") cargarGrabaciones();
  } catch (_) { /* la grabación sigue en Telefonía */ }
}

document.addEventListener("click", async (e) => {
  const a = e.target.closest("[data-grab-acta]");
  if (a) { e.preventDefault(); actaDeGrabacion(a.dataset.grabActa, a.dataset.grabCon); return; }
  const b = e.target.closest("[data-grab-borrar]");
  if (b) {
    e.preventDefault();
    if (!(await dialogo({ titulo: "Borrar grabación", texto: "Se borrará el audio de esta llamada del servidor.", aceptar: "Borrar" }))) return;
    try { await api(`/api/grabaciones/${encodeURIComponent(b.dataset.grabBorrar)}`, { method: "DELETE" }); } catch (err) { aviso({ titulo: "No se pudo borrar", texto: err.message, icono: "alert" }); }
    cargarGrabaciones();
  }
  if (e.target.closest("#grabRefrescar")) cargarGrabaciones();
});

/* avisos globales: se ven en cualquier sección del portal */
function avisarNovedades(d) {
  const previos = CH.previos;
  CH.previos = new Map(d.salas.map((s) => [s.token, s.no_leidos]));
  if (previos) {
    for (const s of d.salas) {
      const antes = previos.get(s.token) ?? 0;
      const viendo = s.token === CH.activa && enChat();
      if (s.no_leidos > antes && !viendo && s.ultimo && !s.ultimo.sistema) {
        aviso({ id: `msg-${s.token}`, titulo: s.tipo === 1 ? s.nombre : `${s.ultimo.nombre} · ${s.nombre}`, texto: s.ultimo.texto,
          icono: "msg", acciones: [["Abrir", () => { location.hash = "#chat-video"; abrirSala(s.token); }, "mint"]] });
      }
    }
  }
  const activas = new Set();
  const enRecuadro = !$("#talkPanel").classList.contains("hidden") ? $("#talkFrame").dataset.token : "";
  for (const s of d.llamadas || []) {
    const clave = `${s.token}:${s.llamada_desde}`;
    activas.add(s.token);
    // Quien inició o ya está en la llamada (en el recuadro de Talk) no recibe el aviso de "te está llamando"
    if (s.token === enRecuadro) { CH.ignoradas.add(clave); quitarAviso(`llamada-${s.token}`); continue; }
    if (CH.ignoradas.has(clave) || CH.llamadas.has(s.token)) continue;
    CH.llamadas.set(s.token, clave);
    aviso({ id: `llamada-${s.token}`, fijo: true, icono: "video",
      titulo: s.tipo === 1 ? `${s.nombre} te está llamando` : `Videollamada en «${s.nombre}»`,
      texto: s.tipo === 1 ? "Videollamada entrante" : "Hay una llamada en curso en esta conversación",
      acciones: [["Unirme", () => unirseVideo(s.token), "mint"], ["Ignorar", () => CH.ignoradas.add(clave), ""]] });
  }
  for (const token of [...CH.llamadas.keys()]) if (!activas.has(token)) { CH.llamadas.delete(token); quitarAviso(`llamada-${token}`); }
  timbreChat($$('#avisos [data-aviso^="llamada-"]').length > 0);
}

function aviso({ id = "", titulo, texto = "", icono = "msg", acciones = [], fijo = false }) {
  const cont = $("#avisos");
  let el = id ? cont.querySelector(`[data-aviso="${CSS.escape(id)}"]`) : null;
  if (!el) { el = document.createElement("div"); el.className = "aviso"; if (id) el.dataset.aviso = id; cont.prepend(el); }
  el.innerHTML = `<div class="aviso-ico">${icon(icono)}</div><div class="aviso-txt"><b>${esc(titulo)}</b><span>${esc(texto)}</span><div class="aviso-acts"></div></div>
    <button class="aviso-x" type="button" aria-label="Cerrar aviso">×</button>`;
  const acts = el.querySelector(".aviso-acts");
  acciones.forEach(([txt, fn, clase]) => {
    const b = document.createElement("button");
    b.type = "button"; b.className = `btn sm ${clase}`; b.textContent = txt;
    b.onclick = () => { fn(); quitarAviso(el); };
    acts.append(b);
  });
  el.querySelector(".aviso-x").onclick = () => {
    if (id.startsWith("llamada-")) CH.ignoradas.add(CH.llamadas.get(id.slice(8)) || "");
    quitarAviso(el);
  };
  clearTimeout(el._t);
  if (!fijo) el._t = setTimeout(() => quitarAviso(el), 9000);
  if (document.hidden && "Notification" in window && Notification.permission === "granted") {
    try { new Notification(titulo, { body: texto, tag: id || undefined }); } catch (_) { /* sin notificación del sistema */ }
  }
}

function quitarAviso(el) {
  if (typeof el === "string") el = $(`#avisos [data-aviso="${CSS.escape(el)}"]`);
  if (!el) return;
  el.remove();
  timbreChat($$('#avisos [data-aviso^="llamada-"]').length > 0);
}

function pedirPermisoAvisos() {
  if ("Notification" in window && Notification.permission === "default") Notification.requestPermission().catch(() => {});
}

function timbreChat(activar) {
  if (!activar) { if (CH.timbre) { clearInterval(CH.timbre.iv); CH.timbre.ctx.close(); CH.timbre = null; } return; }
  if (CH.timbre) return;
  try {
    const ctx = new (window.AudioContext || window.webkitAudioContext)();
    const sonar = () => [0, 0.18].forEach((t, i) => {
      const o = ctx.createOscillator(), g = ctx.createGain();
      o.frequency.value = i ? 784 : 659; g.gain.value = 0.06;
      o.connect(g); g.connect(ctx.destination);
      o.start(ctx.currentTime + t); o.stop(ctx.currentTime + t + 0.16);
    });
    sonar();
    CH.timbre = { ctx, iv: setInterval(sonar, 2000) };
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
  $("#slaVentana").textContent = `Últimas 24 h · cobertura mínima equivalente a ${decimalEs.format(datos.ventana_horas ?? 0)} h · SLA 30 días: ${decimalEs.format(datos.cobertura_30d_pct ?? 0)} % de cobertura`;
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
