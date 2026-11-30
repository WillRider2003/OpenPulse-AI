"use strict";

const adminEstado = {tab:"resumen", usuarios:1, registros:1, limites:null};
const adminFecha = new Intl.DateTimeFormat("es-PE", {dateStyle:"short", timeStyle:"medium", timeZone:"UTC"});

function avisoAdmin(texto, error = false) {
  const aviso = $("#adminStatus");
  aviso.classList.toggle("is-error", error);
  aviso.textContent = texto;
}

async function tareaAdmin(boton, ejecutar) {
  if (boton) boton.disabled = true;
  try {
    avisoAdmin("");
    await ejecutar();
  } catch (error) {
    avisoAdmin(error.message, true);
  } finally {
    if (boton) boton.disabled = false;
  }
}

function adminGuardar(ruta, datos) {
  return api(ruta, {
    method:"PUT",
    headers:{"Content-Type":"application/json", "X-CSRF-Token": S.yo.csrf},
    body:JSON.stringify(datos),
  });
}

function iniciarAdmin() {
  if (!S.yo.administrador) return;
  const mostrar = (boton) => seleccionarAdmin(boton.dataset.adminTab);
  $$("[data-admin-tab]").forEach(boton => { boton.onclick = () => mostrar(boton); });
  $("#adminRefresh").onclick = (e) => tareaAdmin(e.currentTarget, cargarResumenAdmin);
  $("#adminUserFilter").onsubmit = (e) => {
    e.preventDefault();
    tareaAdmin(e.submitter, () => cargarUsuariosAdmin(1));
  };
  $("#adminUserPrev").onclick = () => tareaAdmin(null, () => cargarUsuariosAdmin(adminEstado.usuarios - 1));
  $("#adminUserNext").onclick = () => tareaAdmin(null, () => cargarUsuariosAdmin(adminEstado.usuarios + 1));
  $("#adminUsers").onclick = (e) => {
    const boton = e.target.closest("[data-admin-cuenta]");
    if (boton) cambiarCuentaAdmin(boton);
  };
  $("#adminPolicy").onsubmit = (e) => {
    e.preventDefault();
    tareaAdmin(e.submitter, guardarPoliticaAdmin);
  };
  $("#adminLogFilter").onsubmit = (e) => {
    e.preventDefault();
    tareaAdmin(e.submitter, () => cargarLogsAdmin(1));
  };
  $("#adminLogPrev").onclick = () => tareaAdmin(null, () => cargarLogsAdmin(adminEstado.registros - 1));
  $("#adminLogNext").onclick = () => tareaAdmin(null, () => cargarLogsAdmin(adminEstado.registros + 1));
  $("#adminExport").onclick = (e) => tareaAdmin(e.currentTarget, descargarLogAdmin);
}

function seleccionarAdmin(tab) {
  adminEstado.tab = tab;
  $$("[data-admin-tab]").forEach((boton) => {
    const activo = boton.dataset.adminTab === tab;
    boton.classList.toggle("on", activo);
    boton.setAttribute("aria-pressed", String(activo));
  });
  $$("[data-admin-panel]").forEach(panel => panel.classList.toggle("hidden", panel.dataset.adminPanel !== tab));
  tareaAdmin(null, {
    resumen: cargarResumenAdmin,
    usuarios: () => cargarUsuariosAdmin(1),
    configuracion: cargarPoliticaAdmin,
    auditoria: () => cargarLogsAdmin(1),
  }[tab]);
}

async function cargarResumenAdmin() {
  const [resumen, estado] = await Promise.all([api("/api/admin/resumen"), api("/api/estado")]);
  adminEstado.limites = resumen;
  $("#adminSessions").textContent = resumen.sesiones;
  $("#adminEvents").textContent = resumen.eventos_hoy;
  $("#adminTimeout").textContent = resumen.politica.minutos + " min";
  const servicios = estado.servicios || [];
  $("#adminServicesCount").textContent = servicios.filter(s => s.estado === "ok").length + "/" + servicios.length;
  $("#adminServices").innerHTML = servicios.map((s) => {
    const estado = {ok:"Disponible", caido:"Sin respuesta", degradado:"Degradado"}[s.estado] || "Sin datos";
    const clase = s.estado === "ok" ? "ok" : s.estado === "caido" ? "caido" : "degradado";
    return `<div class="admin-service"><div><b>${esc(s.nombre)}</b><small>${esc(s.detalle)}</small></div>
      <span class="pill ${clase}">${estado}</span><span class="admin-ms">${esc(s.ms)} ms</span></div>`;
  }).join("");
}

async function cargarUsuariosAdmin(pagina) {
  const parametros = new URLSearchParams({pagina, buscar:$("#adminUserSearch").value});
  const datos = await api("/api/admin/usuarios?" + parametros);
  adminEstado.usuarios = pagina;
  $("#adminUserPage").textContent = "Página " + pagina;
  $("#adminUserPrev").disabled = pagina <= 1;
  $("#adminUserNext").disabled = !datos.siguiente;
  $("#adminUsers").innerHTML = datos.usuarios.map((u) => `<tr>
    <td data-label="Usuario"><b>${esc(u.usuario)}</b></td><td data-label="Nombre">${esc(u.nombre) || "—"}</td>
    <td data-label="Estado"><span class="pill ${u.habilitada ? "ok" : "caido"}">${u.habilitada ? "Activa" : "Suspendida"}</span></td>
    <td data-label="Acción">${u.protegida ? '<span class="sub">Administradora</span>' :
      `<button type="button" class="btn sm ${u.habilitada ? "danger" : ""}" data-admin-cuenta="${esc(u.id)}"
          data-usuario="${esc(u.usuario)}" data-habilitar="${!u.habilitada}">${u.habilitada ? "Suspender" : "Reactivar"}</button>`}</td></tr>`
  ).join("") || '<tr><td colspan="4">No hay cuentas para este filtro.</td></tr>';
}

async function cambiarCuentaAdmin(boton) {
  const habilitada = boton.dataset.habilitar === "true";
  const accion = habilitada ? "Reactivar" : "Suspender";
  const cuenta = boton.dataset.usuario;
  if (!await dialogo({titulo:accion + " cuenta", aceptar:accion,
    texto:habilitada ? `Se restablecerá el acceso de ${cuenta}.` : `Se bloqueará el acceso de ${cuenta} y se cerrarán sus sesiones del portal.`})) return;
  await tareaAdmin(boton, async () => {
    const datos = await adminGuardar("/api/admin/usuarios/" + encodeURIComponent(boton.dataset.adminCuenta), {habilitada});
    await cargarUsuariosAdmin(adminEstado.usuarios);
    avisoAdmin(datos.revocada ? "Cuenta actualizada." : "Cuenta suspendida. Keycloak no confirmó el cierre de sus otras sesiones.", !datos.revocada);
  });
}

async function cargarPoliticaAdmin() {
  const politica = await api("/api/politica");
  $("#adminMinutes").value = politica.minutos;
  $("#adminLocalAi").checked = politica.ia_local;
  $("#adminExternalAi").checked = politica.ia_externa;
}

async function guardarPoliticaAdmin() {
  const minutos = $("#adminMinutes").valueAsNumber;
  if (!Number.isInteger(minutos) || minutos < 5 || minutos > 480) throw new Error("Escribe un número entero entre 5 y 480.");
  aplicarPolitica(await adminGuardar("/api/admin/configuracion", {
    minutos, ia_local:$("#adminLocalAi").checked, ia_externa:$("#adminExternalAi").checked,
  }));
  avisoAdmin("Configuración guardada.");
  comprobarSesion();
}

function consultaLogsAdmin() {
  const desde = $("#adminLogFrom").value;
  const hasta = $("#adminLogTo").value;
  if (!desde || !hasta || desde > hasta || desde < adminEstado.limites.minimo || hasta > adminEstado.limites.hoy) {
    throw new Error("Selecciona un intervalo válido dentro de los últimos seis meses.");
  }
  return new URLSearchParams({desde, hasta, categoria:$("#adminLogCategory").value, buscar:$("#adminLogSearch").value});
}

async function cargarLogsAdmin(pagina) {
  if (!adminEstado.limites) adminEstado.limites = await api("/api/admin/resumen");
  const {minimo, hoy} = adminEstado.limites;
  for (const input of [$("#adminLogFrom"), $("#adminLogTo")]) { input.min = minimo; input.max = hoy; }
  $("#adminLogFrom").value ||= minimo;
  $("#adminLogTo").value ||= hoy;
  const parametros = consultaLogsAdmin();
  parametros.set("pagina", String(pagina));
  const datos = await api("/api/admin/logs?" + parametros);
  adminEstado.registros = pagina;
  $("#adminLogPage").textContent = `${datos.total} ${datos.total === 1 ? "evento" : "eventos"} · página ${pagina}`;
  $("#adminLogPrev").disabled = pagina <= 1;
  $("#adminLogNext").disabled = pagina * 30 >= datos.total;
  $("#adminLogs").innerHTML = datos.filas.map((fila) => `<tr>
    <td data-label="Fecha UTC"><time datetime="${esc(fila.fecha)}">${esc(adminFecha.format(new Date(fila.fecha)))}</time></td><td data-label="Categoría">${esc(fila.categoria)}</td>
    <td data-label="Evento"><b>${esc(fila.evento)}</b></td><td data-label="Actor">${esc(fila.actor) || "—"}</td><td data-label="Resultado">${esc(fila.resultado)}</td><td data-label="Detalle">${esc(fila.detalle) || "—"}</td></tr>`
  ).join("") || '<tr><td colspan="6">No hay eventos para este intervalo.</td></tr>';
}

async function descargarLogAdmin() {
  const respuesta = await fetch("/api/admin/logs.csv?" + consultaLogsAdmin(), {credentials:"same-origin", cache:"no-store"});
  if (!respuesta.ok) throw new Error(await errorApi(respuesta));
  const url = URL.createObjectURL(await respuesta.blob());
  const enlace = document.createElement("a");
  enlace.href = url;
  enlace.download = "openpulse-auditoria.csv";
  enlace.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
  avisoAdmin("CSV de auditoría descargado.");
}
