"use strict";

const canalEmergencias = {
  hilo:null, consulta:0, cambios:false, guardando:false, enviando:false, privacidad:null, hilos:[]
};
const ESTADOS_EMERGENCIA = {
  nuevo:{titulo:"Nuevo", color:"degradado"},
  atencion:{titulo:"En atención", color:"emergency-in-progress"},
  resuelto:{titulo:"Resuelto", color:"ok"}
};
const fechaEmergencia = new Intl.DateTimeFormat("es-PE", {dateStyle:"short", timeStyle:"short"});

function iniciarEmergencias() {
  if (!S.yo.usuario.sub) return;
  $$("[data-extension-emergencia]").forEach(elemento => { elemento.textContent = S.cfg.extension_administracion; });
  for (const selector of ['[data-p="emergencias"]', "#emergenciaResumen"]) $(selector).classList.remove("hidden");
  if (S.yo.administrador) {
    $("#emergenciaGrid").classList.add("emergency-admin");
    pintarBandejaVacia(true, "Cargando conversaciones…");
    $("#emergenciaIntro").textContent = "Atiende incidencias urgentes por texto o llamadas de voz entrantes.";
  }
  $("#emergenciaLlamar").onclick = async () => {
    const extension = S.cfg.extension_administracion;
    if (await dialogo({titulo:"Llamada de emergencia", texto:`¿Llamar a Administración en la extensión ${extension}?`,
                       aceptar:"Llamar"})) await marcar(extension);
  };
  $("#emergenciaEscribir").onclick = () => $("#emergenciaEnviar").elements.texto.focus();
  $("#emergenciaReintentar").onclick = abrirEmergencias;
  $("#emergenciaFiltro").onchange = () => {
    pintarHilosEmergencias(canalEmergencias.hilos);
    abrirEmergencias();
  };
  $("#emergenciaCaso").onchange = async evento => {
    const select = evento.target;
    const hilo = canalEmergencias.hilo;
    if (!hilo) return;
    select.disabled = true;
    $("#emergenciaError").textContent = "";
    try {
      await mutarCuenta("/api/admin/emergencias/" + encodeURIComponent(hilo) + "/estado", "PUT", {estado:select.value});
    } catch (error) {
      $("#emergenciaError").textContent = error.message;
    } finally {
      await abrirEmergencias();
    }
  };
  $("#emergenciaPrivada").onchange = () => { canalEmergencias.cambios = true; };
  $("#emergenciaPrivacidad").onsubmit = guardarPrivacidadEmergencias;
  $("#emergenciaEnviar").onsubmit = enviarEmergencia;
  setInterval(() => {
    if (location.hash === "#emergencias" && !document.hidden) abrirEmergencias();
  }, 7000);
}

async function guardarPrivacidadEmergencias(evento) {
  evento.preventDefault();
  const boton = evento.submitter;
  const campo = $("#emergenciaPrivada");
  canalEmergencias.guardando = boton.disabled = campo.disabled = true;
  const estado = $("#emergenciaPrivacidadEstado");
  estado.textContent = "";
  try {
    await mutarCuenta("/api/admin/privacidad-emergencias", "PUT", {activa:campo.checked});
    canalEmergencias.cambios = false;
    estado.textContent = "Privacidad guardada.";
    await abrirEmergencias();
  } catch (error) {
    estado.textContent = textoFalloEmergencia(error);
  } finally {
    canalEmergencias.guardando = false;
    boton.disabled = campo.disabled = canalEmergencias.privacidad === null;
  }
}

async function enviarEmergencia(evento) {
  evento.preventDefault();
  const formulario = evento.currentTarget;
  const boton = evento.submitter;
  const ruta = "/api/emergencias/mensajes" + consultaHiloEmergencia();
  const texto = formulario.elements.texto.value.trim();
  if (!texto || canalEmergencias.enviando) return;
  canalEmergencias.enviando = boton.disabled = true;
  $("#emergenciaError").textContent = "";
  try {
    await mutarCuenta(ruta, "POST", {texto});
    formulario.reset();
  } catch (error) {
    $("#emergenciaError").textContent = textoFalloEmergencia(error);
  } finally {
    canalEmergencias.enviando = false;
    await abrirEmergencias();
  }
}

function consultaHiloEmergencia() {
  return S.yo.administrador && canalEmergencias.hilo ? "?hilo=" + encodeURIComponent(canalEmergencias.hilo) : "";
}

function pintarHilosEmergencias(hilos) {
  const lista = $("#emergenciaHilos");
  canalEmergencias.hilos = hilos;
  const filtro = $("#emergenciaFiltro").value;
  const filtrados = filtro === "todos" ? hilos : hilos.filter(hilo => (hilo.estado || "nuevo") === filtro);
  const activa = filtrados.find(hilo => hilo.id === canalEmergencias.hilo) || filtrados[0];
  if (canalEmergencias.hilo !== (activa?.id || null)) {
    $("#emergenciaEnviar").reset();
    $("#emergenciaMensajes").textContent = activa ? "Cargando mensajes…" : "No hay conversaciones con este estado.";
  }
  canalEmergencias.hilo = activa?.id || null;
  pintarBandejaVacia(!hilos.length, "Los mensajes del equipo aparecerán aquí cuando se inicie una conversación.");
  $("#emergenciaHilosTotal").textContent = `${filtrados.length} de ${hilos.length}`;
  const filas = filtrados.map(hilo => {
    const estado = ESTADOS_EMERGENCIA[hilo.estado] || ESTADOS_EMERGENCIA.nuevo;
    return `<li><button class="btn" type="button" data-hilo-emergencia="${esc(hilo.id)}" aria-pressed="${hilo === activa}">
      <strong>${esc(hilo.nombre)}</strong><span class="pill ${estado.color}">${estado.titulo}</span><small>${esc(hilo.usuario)}</small>
    </button></li>`;
  }).join("");
  if (lista.innerHTML !== filas) lista.innerHTML = filas;
  lista.onclick = (evento) => {
    const boton = evento.target.closest("[data-hilo-emergencia]");
    if (!boton || canalEmergencias.enviando || boton.dataset.hiloEmergencia === canalEmergencias.hilo) return;
    canalEmergencias.hilo = boton.dataset.hiloEmergencia;
    const formulario = $("#emergenciaEnviar");
    formulario.reset();
    formulario.elements.texto.disabled = $("button", formulario).disabled = true;
    $("#emergenciaMensajes").textContent = "Cargando mensajes…";
    $("#emergenciaError").textContent = "";
    abrirEmergencias();
  };
  $("#emergenciaChatTitulo").textContent = activa ? activa.nombre : "Mensajes de emergencia";
  const selector = $("#emergenciaCaso");
  selector.disabled = !activa;
  if (activa) selector.value = activa.estado || "nuevo";
  pintarIncidente(activa);
}

function pintarMensajesEmergencias(mensajes) {
  const panel = $("#emergenciaMensajes");
  const cercaDelFinal = panel.scrollHeight - panel.clientHeight - panel.scrollTop < 50;
  const html = mensajes.map(mensaje => {
    const propio = Boolean(mensaje.administracion) === S.yo.administrador;
    const autor = propio ? "Tú" : mensaje.administracion ? "Administración" : $("#emergenciaChatTitulo").textContent;
    const fecha = new Date(mensaje.fecha * 1000);
    return `<div class="emergency-message${propio ? " own" : ""}"><div><b>${esc(autor)}</b>
      <time datetime="${fecha.toISOString()}">${esc(fechaEmergencia.format(fecha))}</time></div>
      <p>${esc(mensaje.texto)}</p></div>`;
  }).join("") || '<p class="workspace-empty">Aún no hay mensajes en esta conversación.</p>';
  if (panel.innerHTML === html) return;
  panel.innerHTML = html;
  if (cercaDelFinal) panel.scrollTop = panel.scrollHeight;
}

function pintarIncidente(incidente) {
  const detalles = [];
  if (ESTADOS_EMERGENCIA[incidente?.estado]) detalles.push(ESTADOS_EMERGENCIA[incidente.estado].titulo);
  if (incidente?.primera_respuesta) {
    const segundos = Math.max(0, incidente.primera_respuesta - incidente.inicio);
    detalles.push(segundos < 60 ? `Primera respuesta en ${segundos} s` : `Primera respuesta en ${Math.floor(segundos/60)} min`);
  }
  $("#emergenciaCasoResumen").textContent = detalles.join(" · ");
}

function pintarBandejaVacia(vacia, detalle) {
  $("#emergenciaBandejaVacia").hidden = !vacia;
  $("#emergenciaBandejaDetalle").textContent = detalle;
  $("#emergenciaGrid").classList.toggle("hidden", vacia);
}

function textoFalloEmergencia(error) {
  return error.status >= 500 || error instanceof TypeError ? "El canal perdió la conexión. Reintenta en unos segundos." : error.message;
}

function pintarVozEmergencia() {
  if (S.yo.administrador) return;
  const abierta = canalEmergencias.privacidad === false;
  $("#emergenciaLlamar").disabled = !abierta;
  const ayuda = abierta
    ? T.registrado ? "Teléfono web listo en este dispositivo." : "Si el teléfono web no está listo, puedes intentar con Linphone."
    : "";
  const salida = $("#emergenciaVoz");
  if (salida.textContent !== ayuda) salida.textContent = ayuda;
}

async function abrirEmergencias() {
  if (!S.yo?.usuario?.sub) return;
  const consulta = ++canalEmergencias.consulta;
  const form = $("#emergenciaEnviar");
  const texto = form.elements.texto;
  const enviar = $("button", form);
  const escribir = $("#emergenciaEscribir");
  const privacidad = $("#emergenciaPrivada");
  const estado = $("#emergenciaEstado");
  const reintento = $("#emergenciaReconexion");
  const fallo = $("#emergenciaFallo");
  let datos;
  try {
    datos = await api("/api/emergencias");
  } catch (error) {
    if (consulta !== canalEmergencias.consulta) return;
    canalEmergencias.privacidad = null;
    pintarVozEmergencia();
    estado.textContent = "No se pudo verificar el estado del canal";
    estado.dataset.canal = "error";
    fallo.textContent = textoFalloEmergencia(error);
    reintento.hidden = false;
    privacidad.disabled = $("#emergenciaPrivacidad button").disabled = true;
    escribir.disabled = texto.disabled = enviar.disabled = true;
    if (S.yo.administrador && !canalEmergencias.hilo) {
      pintarBandejaVacia(true, "Reintenta la conexión para cargar la bandeja.");
    }
    return;
  }
  if (consulta !== canalEmergencias.consulta) return;
  canalEmergencias.privacidad = datos.privacidad;
  estado.dataset.canal = datos.privacidad ? "cerrado" : "abierto";
  const aviso = datos.privacidad ? "Canal cerrado · historial disponible" : "Canal abierto · voz y mensajes urgentes";
  if (estado.textContent !== aviso) estado.textContent = aviso;
  reintento.hidden = true;
  pintarVozEmergencia();
  if (S.yo.administrador) {
    if (!canalEmergencias.cambios) privacidad.checked = datos.privacidad;
    privacidad.disabled = $("#emergenciaPrivacidad button").disabled = canalEmergencias.guardando;
    pintarHilosEmergencias(datos.hilos);
    if (!canalEmergencias.hilo) {
      texto.disabled = enviar.disabled = true;
      return;
    }
  } else {
    pintarIncidente(datos.incidente);
  }
  if (datos.privacidad) escribir.disabled = texto.disabled = enviar.disabled = true;
  try {
    const lectura = await api("/api/emergencias/mensajes" + consultaHiloEmergencia());
    if (consulta !== canalEmergencias.consulta) return;
    pintarMensajesEmergencias(lectura.mensajes);
    escribir.disabled = texto.disabled = datos.privacidad;
    enviar.disabled = datos.privacidad || canalEmergencias.enviando;
  } catch (_) {
    if (consulta !== canalEmergencias.consulta) return;
    fallo.textContent = "Los mensajes no se pudieron cargar. Reintenta en unos segundos.";
    reintento.hidden = false;
    escribir.disabled = texto.disabled = enviar.disabled = true;
  }
}
