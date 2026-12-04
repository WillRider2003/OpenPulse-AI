"use strict";

const adminEstado = {tab:"resumen", grupoUsuarios:"miembros", usuarios:1, consultaUsuarios:0, registros:1, limites:null};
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
  const mostrar = (boton) => {
    const destino = `#admin-${boton.dataset.adminTab}`;
    if (location.hash === destino) seleccionarAdmin(boton.dataset.adminTab);
    else location.hash = destino;
  };
  $$("[data-admin-tab]").forEach(boton => { boton.onclick = () => mostrar(boton); });
  $("#adminRefresh").onclick = (e) => tareaAdmin(e.currentTarget, cargarResumenAdmin);
  $("#adminUserFilter").onsubmit = (e) => {
    e.preventDefault();
    tareaAdmin(e.submitter, () => cargarUsuariosAdmin(1));
  };
  $$("[data-admin-grupo]").forEach((boton) => {
    boton.onclick = () => tareaAdmin(null, () => seleccionarGrupoUsuarios(boton.dataset.adminGrupo));
  });
  ["#adminUserAccess", "#adminUserDelivery", "#adminUserSort"].forEach((selector) => {
    $(selector).onchange = () => tareaAdmin(null, () => cargarUsuariosAdmin(1));
  });
  $("#adminUserClear").onclick = () => {
    $("#adminUserFilter").reset();
    tareaAdmin(null, () => cargarUsuariosAdmin(1));
  };
  $("#adminSmtpLink").href = new URL("/admin/", S.cfg.enlaces.keycloak_cuenta).href;
  $("#adminAbrirInv").onclick = () => {
    $("#adminInvStatus").hidden = true;
    $("#adminInvPending").hidden = true;
    $("#adminInvDialog").showModal();
  };
  $("#adminInvForm").onsubmit = invitarDesdeAdmin;
  $("#adminUserPrev").onclick = () => tareaAdmin(null, () => cargarUsuariosAdmin(adminEstado.usuarios - 1));
  $("#adminUserNext").onclick = () => tareaAdmin(null, () => cargarUsuariosAdmin(adminEstado.usuarios + 1));
  $("#adminUsers").onclick = (e) => {
    const boton = e.target.closest("[data-admin-cuenta]");
    if (!boton) return;
    if (boton.dataset.historialInv === "true") historialEnvioInvitacion(boton);
    else if (boton.dataset.cerrarSesiones === "true") cerrarSesionesAdmin(boton);
    else if (boton.dataset.borrarInv === "true") borrarDesdeAdmin(boton);
    else if (boton.dataset.reenviarInv === "true") reenviarDesdeAdmin(boton);
    else if (boton.dataset.restablecer2fa === "true") restablecer2faAdmin(boton);
    else cambiarCuentaAdmin(boton);
  };
  $("#adminUsers").addEventListener("toggle", (evento) => {
    const menu = evento.target;
    if (menu.matches("details.admin-row-menu") && menu.open) {
      $$("details.admin-row-menu[open]", $("#adminUsers")).forEach((otro) => { if (otro !== menu) otro.open = false; });
    }
  }, true);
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
    usuarios: () => seleccionarGrupoUsuarios(location.hash === "#admin-invitaciones" ? "invitaciones" : "miembros"),
    configuracion: cargarPoliticaAdmin,
    auditoria: () => cargarLogsAdmin(1),
    equipos: cargarEquiposAdmin,
  }[tab]);
}

async function cargarResumenAdmin() {
  cargarSeguimientoAdmin();
  const [resumen, estado] = await Promise.all([api("/api/admin/resumen"), api("/api/estado")]);
  adminEstado.limites = resumen;
  $("#adminSessions").textContent = resumen.sesiones;
  $("#adminEvents").textContent = resumen.eventos_hoy;
  $("#adminTimeout").textContent = resumen.politica.minutos + " min";
  $("#adminActividad").innerHTML = resumen.actividad.map((fila) => `<li><div><b>${esc(fila.evento)}</b>
    <small>${esc(fila.categoria)}${fila.actor ? " · " + esc(fila.actor) : ""}</small></div>
    <time>${esc(adminFecha.format(new Date(fila.fecha)))}</time></li>`).join("")
    || '<li class="workspace-empty">Todavía no hay actividad registrada hoy.</li>';
  const servicios = estado.servicios || [];
  $("#adminServicesCount").textContent = servicios.filter(s => s.estado === "ok").length + "/" + servicios.length;
  $("#adminServices").innerHTML = servicios.map((s) => {
    const estado = {ok:"Disponible", caido:"Sin respuesta", degradado:"Degradado"}[s.estado] || "Sin datos";
    const clase = s.estado === "ok" ? "ok" : s.estado === "caido" ? "caido" : "degradado";
    return `<div class="admin-service"><div><b>${esc(s.nombre)}</b><small>${esc(s.detalle)}</small></div>
      <div class="admin-service-status"><span class="pill ${clase}">${estado}</span>
        ${Number.isFinite(s.ms) ? `<span class="admin-ms">${esc(s.ms)} ms</span>` : ""}</div></div>`;
  }).join("") || '<p class="workspace-empty">Aún no hay comprobaciones de servicios.</p>';
}

async function cargarSeguimientoAdmin() {
  const [cuentas, emergencias] = await Promise.allSettled([
    api("/api/admin/usuarios?grupo=invitaciones"), api("/api/emergencias"),
  ]);
  const totales = cuentas.value?.totales;
  $("#adminFollowMembers").textContent = totales ? `${totales.miembros} en el directorio` : "Revisa el directorio";
  const sinEnvio = (totales?.pendientes || 0) + (totales?.vencidas || 0);
  $("#adminFollowInvites").textContent = totales ? `${sinEnvio} requieren revisar el envío · ${totales.invitaciones} por activar` : "Revisa el estado del envío";
  $("#adminFollowEmergency").textContent = emergencias.status === "fulfilled"
    ? emergencias.value.privacidad ? "Privacidad activada" : `${(emergencias.value.hilos || []).filter(h => h.estado !== "resuelto").length} incidentes pendientes · ext. ${emergencias.value.extension}`
    : "Revisa la disponibilidad del canal";
}

function seleccionarGrupoUsuarios(grupo) {
  const hash = grupo === "invitaciones" ? "#admin-invitaciones" : "#admin-usuarios";
  if (location.hash !== hash) history.replaceState(null, "", hash);
  adminEstado.grupoUsuarios = grupo;
  $$("[data-admin-grupo]").forEach((boton) => {
    boton.setAttribute("aria-pressed", String(boton.dataset.adminGrupo === grupo));
  });
  return cargarUsuariosAdmin(1);
}

async function cargarUsuariosAdmin(pagina) {
  const consulta = ++adminEstado.consultaUsuarios;
  const grupo = adminEstado.grupoUsuarios;
  const invitaciones = grupo === "invitaciones";
  const lista = $("#adminUsers");
  const columnas = invitaciones ? 5 : 4;
  $("#adminInviteColumn").hidden = !invitaciones;
  $("#adminInviteFilter").hidden = !invitaciones;
  $("#adminUserHelp").textContent = invitaciones
    ? "Cuentas por incorporar. El acceso y el estado del correo se muestran por separado."
    : "Cuentas del sistema, incluidas las que ya completaron su invitación.";
  $("#adminUserPrev").disabled = $("#adminUserNext").disabled = true;
  $("#adminUserTotal").textContent = "Consultando directorio…";
  $("#adminUserPage").textContent = "";
  lista.innerHTML = `<tr><td colspan="${columnas}">Cargando cuentas…</td></tr>`;
  const parametros = new URLSearchParams({
    pagina, grupo, buscar:$("#adminUserSearch").value, acceso:$("#adminUserAccess").value,
    envio:invitaciones ? $("#adminUserDelivery").value : "todos", orden:$("#adminUserSort").value,
  });
  let datos;
  try { datos = await api("/api/admin/usuarios?" + parametros); }
  catch (error) {
    if (consulta !== adminEstado.consultaUsuarios) return;
    $("#adminUserTotal").textContent = "Directorio sin actualizar";
    lista.innerHTML = `<tr><td colspan="${columnas}">No se pudo cargar esta vista.</td></tr>`;
    throw error;
  }
  if (consulta !== adminEstado.consultaUsuarios) return;
  adminEstado.usuarios = datos.pagina;
  $("#adminUserTotal").textContent = `${datos.total} ${datos.total === 1 ? "resultado" : "resultados"}`;
  $("#adminUserPage").textContent = `Página ${datos.pagina} de ${datos.paginas}`;
  $("#adminUserPrev").disabled = datos.pagina <= 1;
  $("#adminUserNext").disabled = !datos.siguiente;
  for (const [selector, total] of [["#adminCountMembers",datos.totales.miembros],["#adminCountInvites",datos.totales.invitaciones]]) {
    const contador = $(selector);
    contador.textContent = String(total);
    contador.hidden = false;
  }
  const estados = {enviada:["Aceptada por SMTP","ok"], pendiente:["Pendiente de envío","wait"], vencida:["Vencida","caido"], activada:["Activada","ok"]};
  lista.innerHTML = datos.usuarios.map((u) => `<tr>
    <td data-label="Usuario"><b>${esc(u.usuario)}</b></td>
    <td data-label="Nombre y correo"><span class="directory-person">${esc(u.nombre) || "—"}
      ${u.correo && !u.correo.endsWith(".example") ? `<small>${esc(u.correo)}</small>` : ""}</span></td>
    <td data-label="Acceso">${u.protegida ? '<span class="sub">Cuenta de gestión</span>' :
      `<span class="directory-access"><span class="pill ${u.habilitada ? "ok" : "caido"}">${u.habilitada ? "Activa" : "Suspendida"}</span>
      ${invitaciones ? "" : `<small>${esc(u.sesiones_portal)} ${u.sesiones_portal === 1 ? "sesión del portal" : "sesiones del portal"}</small>`}</span>`}</td>
    ${invitaciones ? `<td data-label="Invitación"><span class="pill ${estados[u.invitacion]?.[1] || "wait"}">${estados[u.invitacion]?.[0] || "—"}</span>
      ${u.ultimo_envio ? `<small class="sub directorio-fecha">Último intento · ${esc(adminFecha.format(new Date(u.ultimo_envio * 1000)))} UTC</small>` : ""}</td>` : ""}
    <td data-label="Acciones">${u.protegida ? '<span class="sub">Administradora</span>' :
      `<details class="admin-row-menu"><summary class="btn sm"><span>Gestionar</span>${icon("chev")}</summary><div class="admin-user-actions">
        ${u.habilitada && (["pendiente","vencida"].includes(u.invitacion) || u.invitacion === "enviada" && !u.ultimo_envio) ? `<button type="button" class="btn sm" data-admin-cuenta="${esc(u.id)}" data-reenviar-inv="true">${icon("mail")}${u.invitacion === "pendiente" ? "Reenviar" : "Renovar enlace"}</button>` : ""}
        ${invitaciones ? `<button type="button" class="btn sm" data-admin-cuenta="${esc(u.id)}" data-historial-inv="true">Ver intentos</button>` : ""}
        ${invitaciones && u.invitacion !== "activada" ?
          `<button type="button" class="btn sm danger" data-admin-cuenta="${esc(u.id)}" data-usuario="${esc(u.usuario)}"
            data-borrar-inv="true">${icon("trash")}Eliminar invitación</button>` :
          `<button type="button" class="btn sm" data-admin-cuenta="${esc(u.id)}" data-usuario="${esc(u.usuario)}"
            data-restablecer2fa="true">${icon("shield")}Restablecer 2FA</button>
           <button type="button" class="btn sm" data-admin-cuenta="${esc(u.id)}" data-usuario="${esc(u.usuario)}"
            data-cerrar-sesiones="true">${icon("logout")}Cerrar sesiones</button>`}
        <button type="button" class="btn sm ${u.habilitada ? "danger" : ""}" data-admin-cuenta="${esc(u.id)}"
          data-usuario="${esc(u.usuario)}" data-habilitar="${!u.habilitada}">${u.habilitada ? "Suspender" : "Reactivar"}</button>
      </div></details>`}</td></tr>`
  ).join("") || `<tr><td colspan="${columnas}">${invitaciones ? "No hay invitaciones para estos filtros." : "No hay usuarios del sistema para estos filtros."}</td></tr>`;
}

function historialEnvioInvitacion(boton) {
  return tareaAdmin(boton, async () => {
    const r = await api(`/api/admin/usuarios/${encodeURIComponent(boton.dataset.adminCuenta)}/invitacion/envios`);
    const texto = r.envios.map(e => `${adminFecha.format(new Date(e.fecha * 1000))} UTC · ${e.detalle}`).join("\n");
    await dialogo({titulo:"Intentos de envío", texto:texto || "No hay intentos registrados para esta invitación.", soloAviso:true, aceptar:"Cerrar"});
  });
}

async function invitarDesdeAdmin(evento) {
  evento.preventDefault();
  const formulario = evento.currentTarget, boton = evento.submitter;
  const estado = $("#adminInvStatus");
  boton.disabled = true;
  $("#adminInvPending").hidden = true;
  estado.hidden = false;
  estado.textContent = "Registrando la cuenta en Keycloak…";
  estado.classList.remove("is-error");
  try {
    const alta = await mutarCuenta("/api/admin/usuarios/invitar", "POST", Object.fromEntries(new FormData(formulario)));
    formulario.reset();
    estado.hidden = true;
    if (alta.enviada) {
      $("#adminInvDialog").close();
      avisoAdmin(`Invitación enviada para ${alta.usuario}.`);
      $("#adminUserFilter").reset();
    } else {
      $("#adminInvPendingText").textContent = `${alta.usuario} ya figura en el directorio.`;
      $("#adminInvPending").hidden = false;
      $("#adminInvFind").onclick = () => {
        $("#adminUserFilter").reset();
        $("#adminUserSearch").value = alta.usuario;
        $("#adminInvDialog").close();
        tareaAdmin(null, () => seleccionarGrupoUsuarios("invitaciones"));
      };
    }
    try {
      if (alta.enviada) await seleccionarGrupoUsuarios("invitaciones");
      else await cargarUsuariosAdmin(1);
    }
    catch (error) { avisoAdmin(error.message, true); }
  } catch (error) {
    estado.textContent = error.message;
    estado.classList.add("is-error");
  } finally { boton.disabled = false; }
}

async function reenviarDesdeAdmin(boton) {
  await tareaAdmin(boton, async () => {
    const id = encodeURIComponent(boton.dataset.adminCuenta);
    const resultado = await mutarCuenta(`/api/admin/usuarios/${id}/reenviar-invitacion`, "POST");
    await cargarUsuariosAdmin(adminEstado.usuarios);
    avisoAdmin(resultado.mensaje, !resultado.enviada);
  });
}

async function borrarDesdeAdmin(boton) {
  const cuenta = boton.dataset.usuario;
  if (!await dialogo({
    titulo:"Eliminar invitación permanentemente", aceptar:"Eliminar invitación",
    texto:`Se eliminarán la invitación y la cuenta provisional de ${cuenta}. El enlace de activación dejará de funcionar.`,
  })) return;
  await tareaAdmin(boton, async () => {
    const id = encodeURIComponent(boton.dataset.adminCuenta);
    await mutarCuenta(`/api/admin/usuarios/${id}/invitacion`, "DELETE");
    await cargarUsuariosAdmin(adminEstado.usuarios);
    avisoAdmin(`Invitación de ${cuenta} eliminada.`);
  });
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

async function cerrarSesionesAdmin(boton) {
  const cuenta = boton.dataset.usuario;
  if (!await dialogo({titulo:"Cerrar sesiones", aceptar:"Cerrar sesiones",
    texto:`Se cerrará el acceso actual de ${cuenta} en el portal y Keycloak. Si la cuenta está activa, podrá volver a iniciar sesión.`})) return;
  await tareaAdmin(boton, async () => {
    const id = encodeURIComponent(boton.dataset.adminCuenta);
    const datos = await mutarCuenta(`/api/admin/usuarios/${id}/cerrar-sesiones`, "POST");
    await cargarUsuariosAdmin(adminEstado.usuarios);
    const total = datos.sesiones_portal;
    const texto = `${cuenta}: ${total} ${total === 1 ? "sesión del portal cerrada" : "sesiones del portal cerradas"}.`;
    avisoAdmin(datos.keycloak_confirmado ? texto + " Keycloak confirmó el cierre." : texto + " Keycloak no confirmó el cierre de SSO.", !datos.keycloak_confirmado);
  });
}

async function restablecer2faAdmin(boton) {
  const cuenta = boton.dataset.usuario;
  const confirmado = await dialogo({
    titulo: "Restablecer verificación en dos pasos",
    texto: `Se retirarán los autenticadores de ${cuenta} y se cerrarán sus sesiones. La próxima vez que ingrese con su contraseña, deberá configurar un autenticador nuevo.`,
    aceptar: "Restablecer 2FA",
  });
  if (!confirmado) return;
  await tareaAdmin(boton, async () => {
    const id = encodeURIComponent(boton.dataset.adminCuenta);
    await api(`/api/admin/usuarios/${id}/restablecer-2fa`, {
      method: "POST",
      headers: {"X-CSRF-Token": S.yo.csrf},
    });
    avisoAdmin(`${cuenta} deberá configurar su autenticador al volver a iniciar sesión.`);
  });
}

async function cargarPoliticaAdmin() {
  actualizarPrivacidadAdmin();
  const politica = await api("/api/politica");
  $("#adminMinutes").value = politica.minutos;
  $("#adminLocalAi").checked = politica.ia_local;
  $("#adminExternalAi").checked = politica.ia_externa;
}

async function actualizarPrivacidadAdmin() {
  const estado = $("#adminEmergencyState");
  estado.className = "pill wait";
  estado.textContent = "Consultando privacidad…";
  try {
    const {privacidad} = await api("/api/emergencias");
    estado.className = privacidad ? "pill wait" : "pill ok";
    estado.textContent = privacidad ? "Canal cerrado por privacidad" : "Canal de emergencias abierto";
  } catch {
    estado.textContent = "Estado sin confirmar";
  }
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
