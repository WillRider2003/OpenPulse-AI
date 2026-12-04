"use strict";

const TRABAJO = { datos: null, vista: "", envio: null, consulta: 0 };
const GESTION_EQUIPOS = { datos: null, comunicado: null };
const FECHA_TAREA = new Intl.DateTimeFormat("sv-SE", {timeZone:"America/Lima", dateStyle:"short"});

function iniciarEspacios() {
  if (!S.yo.usuario.sub) return;
  if (S.yo.administrador) {
    prepararLote();
    prepararGestionEquipos();
    return;
  }
  $('[data-p="proyectos"]').classList.remove("hidden");
  $("#primerAccesoCard").classList.remove("hidden");
  $$("[data-iniciar-prueba]").forEach(boton => { boton.onclick = abrirPruebaConexion; });
  $("#trabajoMisTareas").onclick = () => seleccionarTrabajo("");
  $("#proyectosLista").onclick = async evento => {
    const boton = evento.target.closest("[data-proyecto]");
    if (!boton) return;
    await seleccionarTrabajo(boton.dataset.proyecto);
    if (matchMedia("(max-width:735px)").matches) $("#trabajoTareasPanel").scrollIntoView({block:"start"});
  };
  $("#trabajoTareas").onsubmit = guardarTarea;
  $("#trabajoTareas").onclick = async evento => {
    const boton = evento.target.closest("[data-tarea-estado]");
    if (!boton) return;
    await tareaEspacios(boton, async () => {
      await mutarCuenta("/api/tareas/" + boton.dataset.id, "PATCH", {estado:boton.dataset.tareaEstado});
      await abrirEspacios();
    });
  };
  $("#trabajoAvisos").onclick = async evento => {
    const boton = evento.target.closest("[data-aviso-leido]");
    if (!boton) return;
    await tareaEspacios(boton, async () => {
      await mutarCuenta("/api/espacios/avisos/" + boton.dataset.avisoLeido, "PUT");
      await abrirEspacios();
    });
  };
  $$("[data-probar-dispositivo]").forEach(boton => { boton.onclick = () => probarDispositivo(boton); });
  $("#conexionListo").onclick = async () => {
    await tareaEspacios($("#conexionListo"), async () => {
      await mutarCuenta("/api/espacios/inicio", "PUT");
      $("#primerAccesoNota").textContent = "Revisión completada. Puedes repetir la prueba cuando cambies de dispositivo.";
      $("#conexionDialog").close();
    }, "#conexionEstado");
  };
  $("#conexionEco").onclick = () => { $("#conexionDialog").close(); marcar("600"); };
  if (!["#proyectos", "#actas"].includes(location.hash) && typeof S.cfg.extension_administracion !== "undefined") {
    api("/api/espacios").then(pintarInicio).catch(() => {});
  }
}

function pintarInicio(datos) {
  if (datos.inicio_completado) $("#primerAccesoNota").textContent = "Revisión completada. Repite la prueba al cambiar de dispositivo.";
}

async function tareaEspacios(boton, ejecutar, selector = "#trabajoEstado") {
  boton.disabled = true;
  $(selector).textContent = "";
  try { await ejecutar(); }
  catch (error) { $(selector).textContent = error.message; }
  finally { boton.disabled = false; }
}

async function abrirEspacios() {
  try {
    TRABAJO.datos = await api("/api/espacios");
    const d = TRABAJO.datos;
    pintarInicio(d);
    const pendientes = d.tareas.filter(t => t.estado !== "completada");
    const hoy = FECHA_TAREA.format(new Date());
    const tresDias = FECHA_TAREA.format(new Date(Date.now() + 3 * 86400000));
    const proximas = pendientes.filter(t => t.vencimiento && t.vencimiento >= hoy && t.vencimiento <= tresDias).length;
    $("#trabajoRecordatorio").textContent = proximas ? `${proximas} ${proximas === 1 ? "tarea vence" : "tareas vencen"} en los próximos 3 días.` : "";
    pintarIndicadores("#trabajoIndicadores", [
      ["Proyectos", d.proyectos.length, "grid", "b"],
      ["Tareas pendientes", pendientes.length, "check", "g"],
      ["Tareas vencidas", pendientes.filter(t => t.vencimiento && t.vencimiento < hoy).length, "alert", "o"],
      ["Avisos sin leer", d.avisos.filter(a => !a.leido).length, "mail", "p"],
    ]);
    $("#trabajoAvisos").innerHTML = d.avisos.map(aviso => `
      <article class="trabajo-aviso"><div><h3>${esc(aviso.titulo)}</h3><small>${esc(aviso.creado)}</small></div>
        <p>${esc(aviso.mensaje)}</p>
        ${aviso.leido ? "" : `<button class="btn sm" type="button" data-aviso-leido="${esc(aviso.id)}">Marcar leído</button>`}
      </article>`).join("") || '<p class="sub trabajo-vacio">Aún no hay comunicados.</p>';
    await seleccionarTrabajo(TRABAJO.vista);
  } catch (error) { $("#trabajoEstado").textContent = error.message; }
}

function pintarIndicadores(selector, items) {
  $(selector).innerHTML = items.map(([titulo, valor, dibujo, tono]) => `<article class="card">
    <span class="ico ${tono}">${icon(dibujo)}</span><div><span>${esc(titulo)}</span><strong>${esc(valor)}</strong></div></article>`).join("");
}

async function seleccionarTrabajo(id) {
  const datos = TRABAJO.datos;
  if (!datos) return;
  const consulta = ++TRABAJO.consulta;
  const proyecto = datos.proyectos.find(p => p.id === id);
  TRABAJO.vista = proyecto?.id || "";
  $("#trabajoMisTareas").classList.toggle("hidden", !proyecto);
  $("#proyectosLista").innerHTML = datos.proyectos.map(p => `
    <article class="trabajo-proyecto">
      <button class="btn" type="button" data-proyecto="${esc(p.id)}" aria-pressed="${p.id === TRABAJO.vista}">${icon("grid")}${esc(p.nombre)}</button>
      ${p.descripcion ? `<p>${esc(p.descripcion)}</p>` : ""}
      <div class="trabajo-enlaces">
        ${p.sala ? `<a class="link" href="${esc(p.sala)}" target="_blank" rel="noopener">Chat y reunión</a>` : ""}
        ${p.documentos ? `<a class="link" href="${esc(p.documentos)}" target="_blank" rel="noopener">Documentos</a>` : ""}
      </div>
    </article>`).join("") || '<p class="sub trabajo-vacio">Tus proyectos aparecerán cuando Administración te incorpore a uno.</p>';
  $("#trabajoTareasTitulo").textContent = proyecto ? proyecto.nombre : "Mis tareas";
  $("#trabajoContexto").textContent = proyecto ? "Acuerdos de las actas aprobadas del proyecto" : "Acuerdos que te asignaron";
  try {
    const vista = proyecto ? await api("/api/espacios/" + encodeURIComponent(proyecto.id)) : {tareas:datos.tareas, miembros:[]};
    if (consulta === TRABAJO.consulta) pintarTareas(vista);
  } catch (error) {
    if (consulta === TRABAJO.consulta) $("#trabajoTareas").textContent = error.message;
  }
}

function pintarTareas(vista) {
  const fecha = FECHA_TAREA.format(new Date());
  const yo = S.yo.usuario.sub;
  $("#trabajoTareas").innerHTML = vista.tareas.map(t => {
    const editar = vista.miembros.length && t.autor === yo;
    const completar = [t.responsable,t.autor].includes(yo) && t.responsable;
    const vencida = t.vencimiento && t.vencimiento < fecha && t.estado !== "completada";
    const siguiente = t.estado === "completada" ? "pendiente" : "completada";
    return `<article class="trabajo-tarea">
      <header><h3>${esc(t.accion)}</h3><span class="pill ${vencida ? "caido" : t.estado === "completada" ? "ok" : "wait"}">${vencida ? "Vencida" : t.estado === "completada" ? "Completada" : t.responsable ? "Pendiente" : "Sin asignar"}</span></header>
      <p class="sub">${esc(t.proyecto_nombre)} · ${esc(t.asignada_a || "Sin responsable")}${t.vencimiento ? " · " + esc(t.vencimiento) : ""}</p>
      <details class="trabajo-fuente"><summary>Fuente · ${esc(t.titulo)}</summary>
        ${t.cita ? `<blockquote>${esc(t.cita)}</blockquote>` : '<p class="sub">El acta no incluye una cita para este acuerdo.</p>'}
        <button class="btn sm" type="button" data-audio-acta="${esc(t.acta)}" data-marca="${esc(t.marca_s ?? "")}">${icon("mic")}Escuchar tramo</button>
      </details>
      ${editar ? `<form data-tarea-form="${t.id}" class="trabajo-form-doble trabajo-asignacion">
        <label>Responsable<select class="in" name="responsable"><option value="">Sin asignar</option>${vista.miembros.map(m => `<option value="${esc(m.sub)}" ${m.sub === t.responsable ? "selected" : ""}>${esc(m.nombre || m.usuario)}</option>`).join("")}</select></label>
        <label>Vencimiento<input class="in" type="date" name="vencimiento" value="${esc(t.vencimiento || "")}"></label>
        <button class="btn sm" type="submit">Guardar</button>
        ${!t.responsable && t.sugerido && t.sugerido !== "No mencionado" ? `<small class="sub">Mencionado en el acta · ${esc(t.sugerido)} ${esc(t.fecha_sugerida)}</small>` : ""}
      </form>` : ""}
      ${completar ? `<button class="btn sm" type="button" data-id="${t.id}" data-tarea-estado="${siguiente}">${siguiente === "completada" ? "Completar tarea" : "Reabrir tarea"}</button>` : ""}
    </article>`;
  }).join("") || '<p class="trabajo-vacio sub">No hay tareas en esta vista. Las actas aprobadas de un proyecto incorporan sus acuerdos.</p>';
  if (vista.actas?.length) {
    $("#trabajoTareas").insertAdjacentHTML("beforeend", `<section class="trabajo-actas"><h3>Actas aprobadas</h3>
      ${vista.actas.map(a => `<details class="trabajo-fuente"><summary>${esc(a.titulo)}</summary>
        <p>${esc(a.resumen || "")}</p>
        ${a.temas?.length ? `<ul>${a.temas.map(tema => `<li>${esc(tema)}</li>`).join("")}</ul>` : ""}
      </details>`).join("")}</section>`);
  }
  $$("[data-audio-acta]", $("#trabajoTareas")).forEach(boton => { boton.onclick = () => abrirAudioTarea(boton); });
}

async function guardarTarea(evento) {
  const form = evento.target.closest("[data-tarea-form]");
  if (!form) return;
  evento.preventDefault();
  const datos = new FormData(form);
  await tareaEspacios(evento.submitter, async () => {
    await mutarCuenta("/api/tareas/" + form.dataset.tareaForm, "PATCH",
                     {responsable:datos.get("responsable") || null, vencimiento:datos.get("vencimiento") || null});
    await abrirEspacios();
  });
}

async function abrirAudioTarea(boton) {
  const ruta = "/api/actas/" + encodeURIComponent(boton.dataset.audioActa) + "/audio";
  const existe = await fetch(ruta, {headers:{Range:"bytes=0-0"},cache:"no-store"}).catch(() => null);
  if (!existe?.ok) {
    boton.textContent = existe?.status === 404 ? "Audio no adjuntado" : "Audio no disponible. Reintentar";
    return;
  }
  await existe.body?.cancel();
  const audio = document.createElement("audio");
  audio.controls = true;
  audio.preload = "metadata";
  audio.src = ruta + (boton.dataset.marca ? "#t=" + Number(boton.dataset.marca) : "");
  boton.replaceWith(audio);
}

async function abrirPruebaConexion() {
  $("#conexionDialog").showModal();
  try {
    const datos = await api("/api/diagnostico");
    $("#conexionTelefono").textContent = T.registrado ? "Registrado · " + datos.extension
      : datos.web ? "Sin registro" : datos.extension ? "Telefonía web no disponible" : "Sin extensión asignada";
    $("#conexionEco").disabled = !T.registrado;
  } catch (error) { $("#conexionEstado").textContent = error.message; }
}

async function probarDispositivo(boton) {
  const tipo = boton.dataset.probarDispositivo;
  const salida = $(tipo === "audio" ? "#conexionMicro" : "#conexionCamara");
  boton.disabled = true;
  let flujo;
  try {
    if (!navigator.mediaDevices?.getUserMedia) {
      salida.textContent = "Requiere HTTPS y un navegador compatible";
      return;
    }
    flujo = await navigator.mediaDevices.getUserMedia({ [tipo]:true });
    salida.textContent = "Acceso confirmado";
  } catch (error) {
    salida.textContent = error.name === "NotAllowedError" ? "Permiso denegado" :
      error.name === "NotFoundError" ? "Dispositivo no encontrado" : "No disponible";
  } finally {
    flujo?.getTracks().forEach(pista => pista.stop());
    boton.disabled = false;
  }
}

function prepararLote() {
  const modal = $("#loteDialog"), entrada = $("#loteTexto");
  let vista = null;
  $("#adminAbrirLote").onclick = () => modal.showModal();
  entrada.oninput = () => { vista = null; $("#loteConfirmar").disabled = true; };
  $("#loteArchivo").onchange = async evento => {
    const archivo = evento.currentTarget.files[0];
    if (!archivo) return;
    if (archivo.size > 40000) { $("#loteEstado").textContent = "El archivo supera el tamaño permitido."; return; }
    entrada.value = (await archivo.text()).slice(0,10000);
    entrada.oninput();
  };
  const estados = {lista:"Lista", invalida:"Inválida", duplicada:"Duplicada", revisar:"Revisar", enviada:"Envío aceptado", pendiente:"Envío pendiente"};
  function mostrar(filas) {
    $("#loteFilas").innerHTML = filas.map(f => `<article class="lote-fila">
      <b>${f.fila}. ${esc(f.usuario || f.nombre || "Fila por corregir")}</b><span class="pill ${["lista","enviada"].includes(f.estado) ? "ok" : "wait"}">${estados[f.estado]}</span>
      ${f.correo ? `<small>${esc(f.correo)}</small>` : ""}
      ${f.detalle ? `<p>${esc(f.detalle)}</p>` : ""}
    </article>`).join("");
  }
  $("#loteRevisar").onclick = evento => tareaEspacios(evento.currentTarget, async () => {
    const texto = entrada.value;
    const r = await mutarCuenta("/api/admin/usuarios/invitaciones/lote", "POST", {texto});
    if (texto !== entrada.value) return;
    vista = {texto, usuarios:Object.fromEntries(r.filas.filter(f => f.estado === "lista").map(f => [f.fila,f.usuario]))};
    const listas = Object.keys(vista.usuarios).length;
    $("#loteConfirmar").disabled = listas === 0;
    $("#loteEstado").textContent = `${listas} de ${r.filas.length} filas listas para confirmar.`;
    mostrar(r.filas);
  }, "#loteEstado");
  $("#loteConfirmar").onclick = async evento => {
    const boton = evento.currentTarget;
    if (!vista || !(await dialogo({titulo:"Confirmar lote", texto:`Se crearán hasta ${Object.keys(vista.usuarios).length} cuentas y se enviará una invitación individual por correo.`, aceptar:"Enviar invitaciones"}))) return;
    const datos = vista;
    vista = null;
    await tareaEspacios(boton, async () => {
      const r = await mutarCuenta("/api/admin/usuarios/invitaciones/lote", "POST", {...datos, confirmar:true});
      mostrar(r.filas);
      $("#loteEstado").textContent = `${r.filas.filter(f => ["enviada","pendiente"].includes(f.estado)).length} cuentas creadas. Revisa los estados por fila en el resultado.`;
      cargarUsuariosAdmin(1).catch(() => {});
    }, "#loteEstado");
    boton.disabled = true;
  };
}

async function cargarEquiposAdmin() {
  const [datos, diagnostico] = await Promise.all([api("/api/admin/equipos"), api("/api/admin/equipos/diagnosticos")]);
  GESTION_EQUIPOS.datos = datos;
  const selector = $("#equipoPersona").elements.sub;
  const seleccion = selector.value;
  selector.innerHTML = '<option value="">Selecciona un integrante</option>' + datos.personas.map(p => `<option value="${esc(p.id)}">${esc(p.nombre || p.usuario)}</option>`).join("");
  selector.value = seleccion;
  const marcados = new Set($$("#proyectoIntegrantes input:checked").map(c => c.value));
  $("#proyectoIntegrantes").innerHTML = datos.personas.map(p => `<label class="trabajo-check"><input type="checkbox" name="miembros" value="${esc(p.id)}" ${marcados.has(p.id) ? "checked" : ""}> ${esc(p.nombre || p.usuario)}</label>`).join("")
    || '<p class="sub">Aún no hay integrantes activos.</p>';
  const segmento = $("#equipoAviso").elements.proyecto, anterior = segmento.value;
  segmento.innerHTML = '<option value="">Todos los miembros activos</option>' + datos.proyectos.map(p => `<option value="${esc(p.id)}">${esc(p.nombre)}</option>`).join("");
  segmento.value = anterior;
  $("#equipoAviso").elements.email.disabled = !datos.smtp;
  $("#equipoSMTP").textContent = datos.smtp ? "SMTP de comunicados disponible." : "Publicación en el portal. SMTP de comunicados sin configurar.";
  pintarFichaEquipo();
  $("#equipoAvisosHistorial").innerHTML = datos.avisos.map(a => `<article class="trabajo-aviso"><h3>${esc(a.titulo)}</h3>
    <small>${a.total} destinatarios · ${a.email ? a.aceptados + " aceptados por SMTP · " + a.pendientes + " pendientes" : "Publicado en el portal"}</small></article>`).join("");
  const ultima = diagnostico.filas[0];
  pintarIndicadores("#gestionIndicadores", [
    ["Integrantes activos", datos.personas.length, "users", "b"],
    ["Proyectos", datos.proyectos.length, "grid", "p"],
    ["Comunicados recientes", datos.avisos.length, "mail", "o"],
    ["Llamadas con muestra", diagnostico.filas.length, "pulse", "g"],
  ]);
  const fichaCalidad = f => `<div class="trabajo-muestra"><b>${esc(f.referencia)}</b>
    <time>${esc(new Date(f.fecha).toLocaleString("es-PE"))}</time>
    <span>Jitter ${f.jitter_ms ?? "—"} ms</span><span>Pérdida ${f.perdida_pct} %</span>
    <span>RTT ${f.rtt_ms ?? "—"} ms</span><small>${f.muestras} muestras</small></div>`;
  $("#equipoCalidad").innerHTML = ultima ? `<p class="sub">${esc(diagnostico.fuente)}</p>${fichaCalidad(ultima)}
    ${diagnostico.filas.length > 1 ? `<details class="trabajo-fuente"><summary>Mediciones anteriores (${diagnostico.filas.length - 1})</summary>
    <div class="trabajo-mediciones">${diagnostico.filas.slice(1).map(fichaCalidad).join("")}</div></details>` : ""}`
    : '<p class="sub trabajo-vacio">Las mediciones aparecerán al completar una llamada WebRTC que tenga muestras RTP.</p>';
}

function pintarFichaEquipo() {
  const form = $("#equipoPersona");
  const ficha = GESTION_EQUIPOS.datos?.personas.find(p => p.id === form.elements.sub.value)?.ficha;
  form.elements.equipo.value = ficha?.equipo || "";
  form.elements.funcion.value = ficha?.funcion || "";
  form.elements.telefono.checked = Boolean(ficha?.telefono);
  $("#equipoExtension").textContent = ficha?.extension ? `Extensión ${ficha.extension}${ficha.telefono ? " · habilitada" : " · deshabilitada"}` : "Sin extensión web nueva.";
}

function prepararGestionEquipos() {
  const persona = $("#equipoPersona");
  persona.elements.sub.onchange = pintarFichaEquipo;
  persona.onsubmit = evento => {
    evento.preventDefault();
    const f = persona.elements;
    tareaAdmin(evento.submitter, async () => {
      const r = await mutarCuenta("/api/admin/equipos/personas/" + f.sub.value, "PUT",
                                 {equipo:f.equipo.value,funcion:f.funcion.value,telefono:f.telefono.checked});
      await cargarEquiposAdmin();
      avisoAdmin(r.telefono ? `Ficha guardada. Extensión ${r.extension}.` : "Ficha guardada.");
    });
  };
  $("#equipoProyecto").onsubmit = evento => {
    evento.preventDefault();
    const form = evento.currentTarget, datos = new FormData(form);
    tareaAdmin(evento.submitter, async () => {
      await mutarCuenta("/api/admin/equipos/proyectos", "POST",
                       {...Object.fromEntries(datos), miembros:datos.getAll("miembros")});
      form.reset();
      await cargarEquiposAdmin();
      avisoAdmin("Proyecto creado.");
    });
  };
  $("#equipoAviso").onsubmit = evento => {
    evento.preventDefault();
    const form = evento.currentTarget, f = form.elements;
    tareaAdmin(evento.submitter, async () => {
      const campos = {proyecto:f.proyecto.value || null,titulo:f.titulo.value,mensaje:f.mensaje.value,email:f.email.checked};
      const firma = JSON.stringify(campos);
      const id = GESTION_EQUIPOS.comunicado?.firma === firma ? GESTION_EQUIPOS.comunicado.id : idChat();
      GESTION_EQUIPOS.comunicado = {firma, id};
      const previa = await mutarCuenta("/api/admin/equipos/avisos", "POST", {id,...campos});
      const primeras = previa.destinos.slice(0,5).join(", ") + (previa.destinos.length > 5 ? ", entre otros" : "");
      if (!(await dialogo({titulo:"Publicar comunicado", aceptar:"Publicar", texto:
        `${previa.destinos.length} integrantes recibirán el aviso en el portal: ${primeras}.${campos.email ? " También se intentará el envío por correo." : ""}`}))) return;
      const r = await mutarCuenta("/api/admin/equipos/avisos", "POST", {id,...campos,confirmar:true});
      if (!r.pendientes) form.reset();
      await cargarEquiposAdmin();
      avisoAdmin(r.pendientes ? "Publicado en el portal. Quedaron envíos por reintentar con el mismo formulario." : "Comunicado publicado.");
    });
  };
}
