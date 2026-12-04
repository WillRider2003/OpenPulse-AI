"use strict";

const canalEmergencias = {hilo: null, consulta: 0, cambios: false, guardando: false, enviando: false};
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
  $("#emergenciaReintentar").onclick = abrirEmergencias;
  $("#emergenciaCaso").onchange = async evento => {
    const select = evento.target;
    const hilo = canalEmergencias.hilo;
    if (!hilo) return;
    select.disabled = true;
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
    boton.disabled = campo.disabled = !$("#emergenciaReconexion").hidden;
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
  const activa = hilos.find(hilo => hilo.id === canalEmergencias.hilo) || hilos[0];
  canalEmergencias.hilo = activa?.id || null;
  pintarBandejaVacia(!activa, "Los mensajes del equipo aparecerán aquí cuando se inicie una conversación.");
  $("#emergenciaHilosTotal").textContent = String(hilos.length);
  const filas = hilos.map(hilo => `<li><button class="btn" type="button" data-hilo-emergencia="${esc(hilo.id)}"
    aria-pressed="${hilo === activa}"><span>${esc(hilo.nombre)}</span><small>${esc(hilo.usuario)}</small></button></li>`).join("")
    || "";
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
  const estados = {nuevo:"Nuevo", atencion:"En atención", resuelto:"Resuelto"};
  const detalles = [];
  if (incidente?.estado) detalles.push(estados[incidente.estado]);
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

async function abrirEmergencias() {
  if (!S.yo?.usuario?.sub) return;
  const consulta = ++canalEmergencias.consulta;
  const form = $("#emergenciaEnviar");
  const privacidad = $("#emergenciaPrivada");
  const estado = $("#emergenciaEstado");
  const reintento = $("#emergenciaReconexion");
  try {
    const datos = await api("/api/emergencias");
    if (consulta !== canalEmergencias.consulta) return;
    reintento.hidden = true;
    const aviso = datos.privacidad
      ? "Modo de privacidad activado. Solo se puede consultar el historial."
      : "Canal abierto para mensajes urgentes y llamadas de voz.";
    if (estado.textContent !== aviso) estado.textContent = aviso;
    $("#emergenciaLlamar").disabled = datos.privacidad;
    if (S.yo.administrador) {
      if (!canalEmergencias.cambios) privacidad.checked = datos.privacidad;
      privacidad.disabled = $("#emergenciaPrivacidad button").disabled = canalEmergencias.guardando;
      pintarHilosEmergencias(datos.hilos);
    } else pintarIncidente(datos.incidente);
    const puedeLeer = !S.yo.administrador || Boolean(canalEmergencias.hilo);
    if (!puedeLeer) return;
    const lectura = await api("/api/emergencias/mensajes" + consultaHiloEmergencia());
    if (consulta === canalEmergencias.consulta) {
      pintarMensajesEmergencias(lectura.mensajes);
      form.elements.texto.disabled = datos.privacidad;
      $("button", form).disabled = datos.privacidad || canalEmergencias.enviando;
    }
  } catch (error) {
    if (consulta !== canalEmergencias.consulta) return;
    estado.textContent = "Estado sin confirmar";
    $("#emergenciaFallo").textContent = textoFalloEmergencia(error);
    reintento.hidden = false;
    if (S.yo.administrador) {
      privacidad.disabled = $("#emergenciaPrivacidad button").disabled = true;
      if (!canalEmergencias.hilo) pintarBandejaVacia(true, "Reintenta la conexión para cargar la bandeja.");
    }
    $("#emergenciaLlamar").disabled = true;
    form.elements.texto.disabled = $("button", form).disabled = true;
  }
}
