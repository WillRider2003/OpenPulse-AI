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
  $("#inicioPendientes").classList.remove("hidden");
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
}

async function cargarInicioTrabajo() {
  if (!S.yo?.usuario?.sub || S.yo.administrador) return;
  try { pintarInicio(await api("/api/espacios")); }
  catch {
    for (const id of ["#inicioReunion","#inicioTareas","#inicioComunicadosTexto"]) $(id).textContent = "No se pudieron actualizar los datos.";
    $("#inicioEntrarReunion").classList.add("hidden");
    $("#inicioPendientes").setAttribute("aria-busy","false");
  }
}

function pintarInicio(datos) {
  if (datos.inicio_completado) $("#primerAccesoNota").textContent = "Revisión completada. Repite la prueba al cambiar de dispositivo.";
  if (!Array.isArray(datos.proyectos)) return;
  const reunion = datos.proxima_reunion;
  const enlace = $("#inicioEntrarReunion");
  enlace.classList.toggle("hidden", !reunion);
  if (reunion) enlace.href = "#calendario/" + (reunion.tipo === "proyecto" ? "proyecto/" : "") + reunion.id;
  else enlace.removeAttribute("href");
  enlace.removeAttribute("target");
  enlace.textContent = "Ver reunión";
  $("#inicioReunion").textContent = reunion ? `${reunion.titulo} · ${new Date(reunion.inicio*1000).toLocaleString("es-PE",{timeZone:"America/Lima"})}` : "Sin reuniones programadas.";
  const limite = FECHA_TAREA.format(new Date(Date.now()+3*86400000));
  const tareas = datos.tareas.filter(t => !t.archivado && t.estado === "pendiente" && t.vencimiento && t.vencimiento <= limite);
  $("#inicioTareas").textContent = tareas.length ? `${tareas.length} vencidas o con vencimiento en los próximos 3 días.` : "Ninguna por vencer en los próximos 3 días.";
  const sinLeer = (datos.avisos_sin_leer ?? datos.avisos.filter(a => !a.leido).length);
  $("#inicioComunicadosTexto").textContent = sinLeer ? `${sinLeer} sin leer.` : "Estás al día.";
  $("#inicioPendientes").setAttribute("aria-busy","false");
}

async function tareaEspacios(boton, ejecutar, selector = "#trabajoEstado") {
  boton.disabled = true;
  $(selector).textContent = "";
  try { await ejecutar(); }
  catch (error) { $(selector).textContent = error.message; }
  finally { boton.disabled = false; }
}

async function abrirEspacios(enlace = null) {
  try {
    TRABAJO.datos = await api("/api/espacios");
    const d = TRABAJO.datos;
    pintarInicio(d);
    const pendientes = d.tareas.filter(t => t.estado !== "completada" && !t.archivado);
    const hoy = FECHA_TAREA.format(new Date());
    const tresDias = FECHA_TAREA.format(new Date(Date.now() + 3 * 86400000));
    const proximas = pendientes.filter(t => t.vencimiento && t.vencimiento >= hoy && t.vencimiento <= tresDias).length;
    $("#trabajoRecordatorio").textContent = proximas ? `${proximas} ${proximas === 1 ? "tarea vence" : "tareas vencen"} en los próximos 3 días.` : "";
    pintarIndicadores("#trabajoIndicadores", [
      ["Proyectos", d.proyectos.length, "grid", "b"],
      ["Tareas pendientes", pendientes.length, "check", "g"],
      ["Tareas vencidas", pendientes.filter(t => t.vencimiento && t.vencimiento < hoy).length, "alert", "o"],
      ["Avisos sin leer", (d.avisos_sin_leer ?? d.avisos.filter(a => !a.leido).length), "mail", "p"],
    ]);
    $("#trabajoAvisos").innerHTML = d.avisos.map(aviso => `
      <article class="trabajo-aviso"><div><h3>${esc(aviso.titulo)}</h3><small>${esc(aviso.creado)}</small></div>
        <p>${esc(aviso.mensaje)}</p>
        ${aviso.leido ? "" : `<button class="btn sm" type="button" data-aviso-leido="${esc(aviso.id)}">Marcar leído</button>`}
      </article>`).join("") || '<p class="sub trabajo-vacio">Aún no hay comunicados.</p>';
    await seleccionarTrabajo(enlace?.[1] || TRABAJO.vista);
    if (enlace?.[2]) {
      const tarea = $(`[data-acuerdo="${enlace[2]}"]`);
      if (!tarea || TRABAJO.vista !== enlace[1]) {
        $("#trabajoEstado").textContent = "Ese acuerdo no está disponible para tu cuenta.";
        return;
      }
      $(".trabajo-fuente",tarea).open = true;
      tarea.scrollIntoView({block:"start"});
      tarea.focus({preventScroll:true});
    }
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
      ${p.archivado ? `<p>Archivado</p>` : p.descripcion ? `<p>${esc(p.descripcion)}</p>` : ""}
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
    const gestionar = t.autor === yo || t.responsable_proyecto === yo;
    const editar = !t.archivado && vista.miembros.length && gestionar;
    const completar = !t.archivado && (gestionar || t.responsable === yo) && t.responsable;
    const cambios = (vista.historial || []).filter(h => h.tarea === t.id);
    const nombreResponsable = sub => vista.miembros.find(m => m.sub === sub)?.nombre || (sub ? "Integrante anterior" : "Sin asignar");
    const cambioTexto = (campo,valores) => {
      if (campo === "responsable") return `Responsable: ${valores.map(nombreResponsable).join(" → ")}`;
      if (campo === "vencimiento") return `Fecha: ${valores.map(v=>v||"Sin fecha").join(" → ")}`;
      return `Estado: ${valores.join(" → ")}`;
    };
    const vencida = t.vencimiento && t.vencimiento < fecha && t.estado !== "completada";
    const siguiente = t.estado === "completada" ? "pendiente" : "completada";
    return `<article class="trabajo-tarea" tabindex="-1" data-acuerdo="${t.id}">
      <header><h3>${esc(t.accion)}</h3><span class="pill ${vencida ? "caido" : t.estado === "completada" ? "ok" : "wait"}">${vencida ? "Vencida" : t.estado === "completada" ? "Completada" : t.responsable ? "Pendiente" : "Sin asignar"}</span></header>
      <p class="sub">${esc(t.proyecto_nombre)} · ${esc(t.asignada_a || "Sin responsable")}${t.vencimiento ? " · " + esc(t.vencimiento) : ""}</p>
      <details class="trabajo-fuente"><summary>Fuente · ${esc(t.titulo)}</summary>
        ${t.cita ? `<blockquote>${esc(t.cita)}</blockquote>` : '<p class="sub">El acta no incluye una cita para este acuerdo.</p>'}
        <button class="btn sm" type="button" data-audio-acta="${esc(t.acta)}" data-marca="${esc(t.marca_s ?? "")}">${icon("mic")}Escuchar ${t.marca_s != null ? `${Math.floor(t.marca_s/60)}:${String(Math.floor(t.marca_s)%60).padStart(2,"0")}` : "audio"}</button>
      </details>
      ${cambios.length ? `<details class="trabajo-fuente"><summary>Historial (${cambios.length})</summary><ul>
        ${cambios.map(h => `<li>${esc(h.fecha)} UTC · ${esc(h.actor)} · ${esc(Object.entries(h.cambio).map(([c,v])=>cambioTexto(c,v)).join(" · "))}</li>`).join("")}</ul></details>` : ""}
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
  const modal = $("#loteDialog"), entrada = $("#loteTexto"), filas = $("#loteFilas"), confirmar = $("#loteConfirmar");
  const nombres = {nombres:"Nombres", apellidos:"Apellidos", correo:"Correo"};
  const estados = {lista:"Lista", invalida:"Inválida", duplicada:"Duplicada", revisar:"Revisar", enviada:"Aceptada por SMTP", pendiente:"Envío pendiente"};
  const archivo = $("#loteArchivo"), nombreArchivo = $("#loteNombreArchivo"), quitar = $("#loteQuitarArchivo");
  const estado = $("#loteEstado"), elegir = $("#loteElegirArchivo"), revisar = $("#loteRevisar");
  const ruta = "/api/admin/usuarios/invitaciones";
  let vista = null, usarFilas = false, ocupado = false;

  function reiniciar() {
    vista = null;
    usarFilas = false;
    confirmar.disabled = true;
    filas.replaceChildren();
    estado.textContent = "";
  }

  function seleccion() {
    const fichero = archivo.files[0];
    entrada.disabled = Boolean(fichero) || ocupado;
    $("#lotePegar").hidden = Boolean(fichero);
    quitar.hidden = !fichero;
    nombreArchivo.textContent = fichero?.name || "Lista de invitaciones";
  }

  function bloquear(activo) {
    ocupado = activo;
    elegir.disabled = quitar.disabled = revisar.disabled = activo;
    confirmar.disabled = activo || !Object.keys(vista?.usuarios || {}).length;
    $$("[data-dato]", filas).forEach(campo => { campo.disabled = activo; });
    seleccion();
  }

  $("#adminAbrirLote").onclick = () => modal.showModal();
  entrada.oninput = reiniciar;
  elegir.onclick = () => archivo.click();
  archivo.onchange = () => {
    reiniciar();
    seleccion();
    if (archivo.files[0]) estado.textContent = "Selecciona Revisar lista para validar el archivo.";
  };
  quitar.onclick = () => {
    archivo.value = "";
    reiniciar();
    seleccion();
    elegir.focus();
  };

  function leerFilas() {
    return $$("[data-fila]", filas).map(fila => ({
      fila: Number(fila.dataset.fila),
      ...Object.fromEntries($$("[data-dato]", fila).map(campo => [campo.dataset.dato, campo.value]))
    }));
  }

  function mostrar(resultado, editable) {
    filas.innerHTML = resultado.map(f => `<article class="lote-fila" data-fila="${f.fila}">
      <b>Fila ${f.fila}${f.usuario ? ` · ${esc(f.usuario)}` : ""}</b>
      <span class="pill ${["lista","enviada"].includes(f.estado) ? "ok" : f.estado === "invalida" ? "caido" : "wait"}">${estados[f.estado]}</span>
      ${f.usuario_base && f.usuario !== f.usuario_base ? `<small>El usuario ${esc(f.usuario_base)} ya está ocupado. Se propone ${esc(f.usuario)}.</small>` : ""}
      ${editable ? `<div class="lote-edicion">${Object.entries(nombres).map(([campo, etiqueta]) => `<label>${etiqueta}
        <input class="in" data-dato="${campo}" value="${esc(f[campo] || "")}" ${f.errores?.[campo] ? 'aria-invalid="true"' : ""} maxlength="${campo === "correo" ? 400 : 300}" autocomplete="off">
        ${f.errores?.[campo] ? `<small class="lote-error">${esc(f.errores[campo])}</small>` : ""}</label>`).join("")}</div>`
        : f.correo ? `<small>${esc(f.correo)}</small>` : ""}
      ${f.detalle ? `<p>${esc(f.detalle)}</p>` : ""}</article>`).join("");
  }
  filas.oninput = () => {
    usarFilas = true;
    vista = null;
    confirmar.disabled = true;
    $("#loteEstado").textContent = "Vuelve a revisar para confirmar los cambios.";
  };
  revisar.onclick = async () => {
    if (ocupado) return;
    vista = null;
    bloquear(true);
    estado.textContent = "Validando filas…";
    try {
      const fichero = archivo.files[0];
      let resultado;
      if (usarFilas) {
        resultado = await mutarCuenta(ruta + "/lote", "POST", {filas:leerFilas()});
      } else if (fichero) {
        if (fichero.size > 2 * 1024 * 1024) throw new Error("El archivo supera el límite de 2 MB.");
        const cuerpo = new FormData();
        cuerpo.append("archivo", fichero);
        resultado = await api(ruta + "/archivo", {
          method:"POST", headers:{"X-CSRF-Token":S.yo.csrf}, body:cuerpo
        });
      } else {
        resultado = await mutarCuenta(ruta + "/lote", "POST", {texto:entrada.value});
      }
      mostrar(resultado.filas, true);
      vista = {
        omitidas:resultado.filas.filter(fila => fila.estado !== "lista"),
        filas:leerFilas().filter(fila => resultado.filas.some(r => r.fila === fila.fila && r.estado === "lista")),
        usuarios:Object.fromEntries(resultado.filas.filter(fila => fila.estado === "lista").map(fila => [fila.fila, fila.usuario]))
      };
      estado.textContent = `${Object.keys(vista.usuarios).length} de ${resultado.filas.length} filas listas. Puedes corregir los campos marcados.`;
    } catch (error) {
      estado.textContent = error.message;
    } finally {
      bloquear(false);
    }
  };
  confirmar.onclick = async () => {
    if (!vista || confirmar.disabled) return;
    const lote = vista;
    const total = Object.keys(lote.usuarios).length;
    if (!(await dialogo({titulo:"Confirmar invitaciones", texto:`Se crearán hasta ${total} cuentas válidas.`, aceptar:"Enviar invitaciones"}))) return;
    if (vista !== lote || ocupado) return;
    bloquear(true);
    estado.textContent = "Enviando invitaciones…";
    try {
      const resultado = await mutarCuenta(ruta + "/lote", "POST", {filas:lote.filas, usuarios:lote.usuarios, confirmar:true});
      mostrar([...resultado.filas, ...lote.omitidas].sort((a,b) => a.fila - b.fila), false);
      vista = null;
      usarFilas = false;
      estado.textContent = `${resultado.filas.filter(fila => ["enviada","pendiente"].includes(fila.estado)).length} cuentas creadas. Consulta el resultado de cada fila.`;
      cargarUsuariosAdmin(1).catch(() => {});
    } catch (error) {
      estado.textContent = error.message;
    } finally {
      bloquear(false);
    }
  };
}

const GESTION_VISTAS = {
  personas:{titulo:"Directorio y telefonía", panel:"#gestionPersonas", filtros:[["todos","Todos"],["con","Con extensión web"],["sin","Sin extensión web"]]},
  proyectos:{titulo:"Proyectos", panel:"#gestionProyectos", accion:"Nuevo proyecto", filtros:[["activos","Activos"],["archivados","Archivados"],["todos","Todos"]]},
  avisos:{titulo:"Comunicados", panel:"#equipoAvisosHistorial", accion:"Nuevo comunicado", filtros:[["todos","Todos"],["pendientes","En cola"],["errores","Requieren revisión"]]},
  calidad:{titulo:"Calidad por llamada", panel:"#equipoCalidad"},
};

async function cargarEquiposAdmin() {
  const [datos, diagnostico] = await Promise.all([api("/api/admin/equipos"), api("/api/admin/equipos/diagnosticos")]);
  GESTION_EQUIPOS.datos = datos;
  const selector = $("#equipoPersona").elements.sub;
  selector.innerHTML = datos.personas.map(p => `<option value="${esc(p.id)}">${esc(p.nombre || p.usuario)}</option>`).join("");
  $("#equipoAviso").elements.proyecto.innerHTML = '<option value="">Todos los miembros activos</option>' + datos.proyectos.filter(p => !p.archivado).map(p => `<option value="${esc(p.id)}">${esc(p.nombre)}</option>`).join("");
  $("#equipoAviso").elements.email.disabled = !datos.smtp;
  $("#equipoSMTP").textContent = datos.smtp ? "SMTP de comunicados disponible." : "Disponible para publicar en el portal.";
  pintarIndicadores("#gestionIndicadores", [
    ["Integrantes activos", datos.personas.length, "users", "b"],
    ["Proyectos activos", datos.proyectos.filter(p => !p.archivado).length, "grid", "p"],
    ["Correos por revisar", datos.avisos.reduce((s,a) => s+(a.errores || 0)+(a.inciertos || 0),0), "mail", "o"],
    ["Llamadas con muestra", diagnostico.filas.length, "pulse", "g"],
  ]);
  $("#equipoCalidad").innerHTML = diagnostico.filas.length ? `<p class="sub">${esc(diagnostico.fuente)}</p><div class="trabajo-mediciones">
    ${diagnostico.filas.map(f => `<div class="trabajo-muestra"><b>${esc(f.referencia)}</b>
      <time>${esc(new Date(f.fecha).toLocaleString("es-PE"))}</time><span>Jitter ${f.jitter_ms ?? "—"} ms</span>
      <span>Pérdida ${f.perdida_pct} %</span><span>RTT ${f.rtt_ms ?? "—"} ms</span><small>${f.muestras} muestras</small></div>`).join("")}</div>`
    : '<p class="sub trabajo-vacio">Las mediciones aparecerán después de una llamada con muestras RTP.</p>';
  vistaGestion(GESTION_EQUIPOS.vista || "personas");
}

function vistaGestion(vista) {
  const previa = GESTION_EQUIPOS.vista;
  GESTION_EQUIPOS.vista = vista;
  const v = GESTION_VISTAS[vista], estado = $("#gestionFiltro");
  $("#gestionListaTitulo").textContent = v.titulo;
  $("#gestionAccion").classList.toggle("hidden", !v.accion);
  $("#gestionAccion").textContent = v.accion || "";
  $("#gestionFiltros").classList.toggle("hidden", !v.filtros);
  $$("[data-gestion-vista]").forEach(b => b.setAttribute("aria-pressed", String(b.dataset.gestionVista === vista)));
  Object.values(GESTION_VISTAS).forEach(x => $(x.panel).classList.toggle("hidden", x !== v));
  if (vista !== previa && v.filtros) {
    $("#gestionBuscar").value = "";
    estado.innerHTML = v.filtros.map(([valor,texto]) => `<option value="${valor}">${texto}</option>`).join("");
  }
  pintarListaGestion();
}

function pintarListaGestion() {
  const datos = GESTION_EQUIPOS.datos, vista = GESTION_EQUIPOS.vista;
  if (!datos || vista === "calidad") return;
  const filtro = $("#gestionFiltro").value, buscar = norm($("#gestionBuscar").value);
  const coincide = (...txt) => !buscar || norm(txt.filter(Boolean).join(" ")).includes(buscar);
  const fila = (nombre, detalle, id, accion) => `<article class="gestion-fila"><div><h3>${esc(nombre)}</h3><p>${esc(detalle)}</p></div><button type="button" class="btn sm" data-gestion-id="${esc(id)}">${accion}</button></article>`;
  const personas = datos.personas.filter(p => coincide(p.nombre,p.usuario,p.ficha?.equipo) &&
    (filtro === "todos" || Boolean(p.ficha?.telefono) === (filtro === "con")));
  const proyectos = datos.proyectos.filter(p => coincide(p.nombre,p.descripcion) &&
    (filtro === "todos" || Boolean(p.archivado) === (filtro === "archivados")));
  const avisos = datos.avisos.filter(a => coincide(a.titulo) &&
    (filtro === "todos" || (filtro === "pendientes" ? a.pendientes : (a.errores || a.inciertos))));
  const html = vista === "personas" ? personas.map(p => fila(p.nombre || p.usuario,[p.usuario,p.ficha?.equipo,p.ficha?.telefono && p.ficha.extension].filter(Boolean).join(" · "),p.id,"Editar"))
    : vista === "proyectos" ? proyectos.map(p => fila(p.nombre,p.archivado ? "Archivado" : p.descripcion || "Activo",p.id,"Gestionar"))
    : avisos.map(a => fila(a.titulo,a.email ? `${a.aceptados} aceptados · ${a.pendientes} en cola · ${(a.errores || 0)+(a.inciertos || 0)} por revisar` : `${a.total} destinatarios · ${a.leidos || 0} leídos`,a.id,"Ver detalle"));
  $(GESTION_VISTAS[vista].panel).innerHTML = html.join("") || '<p class="sub trabajo-vacio">No hay resultados para estos filtros.</p>';
}

function pintarFichaEquipo() {
  const form = $("#equipoPersona");
  const ficha = GESTION_EQUIPOS.datos?.personas.find(p => p.id === form.elements.sub.value)?.ficha;
  form.elements.equipo.value = ficha?.equipo || "";
  form.elements.funcion.value = ficha?.funcion || "";
  form.elements.telefono.checked = Boolean(ficha?.telefono);
  $("#equipoExtension").textContent = ficha?.extension ? `Extensión ${ficha.extension}${ficha.telefono ? " · habilitada" : " · deshabilitada"}` : "Sin extensión web nueva.";
}

function actualizarSelectProyecto() {
  const form = $("#equipoProyecto"), seleccion = new Set(new FormData(form).getAll("miembros"));
  const opcion = '<option value="">Selecciona un integrante</option>' + GESTION_EQUIPOS.datos.personas.filter(p => seleccion.has(p.id)).map(p =>
    `<option value="${esc(p.id)}">${esc(p.nombre || p.usuario)}</option>`).join("");
  for (const campo of [form.elements.responsable,form.elements.reasignar]) {
    const previa = campo.value;
    campo.innerHTML = opcion;
    if (seleccion.has(previa)) campo.value = previa;
  }
}

function reiniciarImpactoProyecto() {
  GESTION_EQUIPOS.previa = null;
  $("#gestionImpacto").replaceChildren();
  $("#gestionImpacto").classList.add("hidden");
  $("#gestionCampoReasignar").classList.add("hidden");
  $("#equipoProyecto").elements.reasignar.required = false;
  $("#gestionGuardarProyecto").textContent = GESTION_EQUIPOS.proyecto ? "Revisar cambios" : "Crear proyecto";
}

async function abrirEdicionProyecto(id) {
  const p = id ? await api("/api/admin/equipos/proyectos/" + encodeURIComponent(id)) : null;
  GESTION_EQUIPOS.proyecto = p;
  const form = $("#equipoProyecto"), f = form.elements;
  form.reset();
  for (const campo of ["nombre","descripcion","sala","documentos"]) f[campo].value = p?.[campo] || "";
  if (p?.reunion) {
    const fecha = new Date(p.reunion);
    f.reunion.value = new Date(fecha.getTime() - fecha.getTimezoneOffset()*60000).toISOString().slice(0,16);
  }
  f.archivado.checked = Boolean(p?.archivado);
  $("#gestionCampoArchivo").classList.toggle("hidden", !p);
  const miembros = new Set(p?.miembros.map(m => m.sub) || []);
  $("#proyectoIntegrantes").innerHTML = GESTION_EQUIPOS.datos.personas.map(persona => `<label class="trabajo-check"><input type="checkbox" name="miembros" value="${esc(persona.id)}" ${miembros.has(persona.id) ? "checked" : ""}> ${esc(persona.nombre || persona.usuario)}</label>`).join("");
  actualizarSelectProyecto();
  f.responsable.value = p?.responsable || "";
  reiniciarImpactoProyecto();
  $("#gestionProyectoTitulo").textContent = p ? "Gestionar proyecto" : "Nuevo proyecto";
  $("#gestionProyectoEstado").textContent = "";
  $("#equipoProyectoDialog").showModal();
}

function mostrarImpactoProyecto(previa) {
  const bloque = $("#gestionImpacto");
  bloque.classList.remove("hidden");
  bloque.innerHTML = `<h3>Revisa los cambios</h3><p>${previa.retirados.length === 1 ? "1 integrante por retirar" : previa.retirados.length + " integrantes por retirar"} · ${previa.tareas.length === 1 ? "1 tarea por reasignar" : previa.tareas.length + " tareas por reasignar"}.</p>
    ${previa.tareas.length ? `<ul>${previa.tareas.map(t => `<li>${esc(t.accion)} · ${esc(t.nombre || "Sin nombre")}</li>`).join("")}</ul>` : ""}
    ${previa.retirados.map(m => `<div class="gestion-verificar"><span>${esc(m.nombre)}</span><button type="button" class="btn sm" data-permisos-sub="${esc(m.sub)}">Comprobar Talk y archivos</button><p class="sub" role="status"></p></div>`).join("")}`;
  $("#gestionCampoReasignar").classList.toggle("hidden", !previa.tareas.length);
  $("#equipoProyecto").elements.reasignar.required = Boolean(previa.tareas.length);
  $("#gestionGuardarProyecto").textContent = "Aplicar cambios";
}

async function abrirDetalleEnvio(id) {
  const r = await api("/api/admin/equipos/avisos/" + encodeURIComponent(id));
  const estados = {solo_portal:"Solo portal",pendiente:"En cola",procesando:"En curso",aceptado:"Aceptado por SMTP",
    error:"Fallido",incierto:"Resultado incierto",sin_correo:"Sin correo verificado"};
  $("#gestionEnvioDetalle").innerHTML = `<h3>${esc(r.titulo)}</h3><p>${r.total} destinatarios · ${r.leidos} leyeron el aviso en el portal.</p>
    <ul class="gestion-envios">${r.destinatarios.map(d => `<li>${esc(d.correo || "Destinatario del portal")} · ${estados[d.estado]} · ${d.intentos} intentos</li>`).join("")}</ul>
    ${r.errores ? `<button type="button" class="btn sm" data-reintentar="${esc(id)}">Reintentar fallidos</button>` : ""}
    ${r.inciertos ? `<button type="button" class="btn sm" data-reintentar="${esc(id)}" data-inciertos="true">Reintentar también los inciertos</button>` : ""}
    <button type="button" class="btn sm" data-refrescar-envio="${esc(id)}">Actualizar estado</button><p class="sub" id="gestionDetalleEstado" role="status"></p>`;
  if (!$("#equipoEnvioDialog").open) $("#equipoEnvioDialog").showModal();
}

function prepararGestionEquipos() {
  $$("[data-gestion-vista]").forEach(b => b.onclick = () => vistaGestion(b.dataset.gestionVista));
  $("#gestionBuscar").oninput = pintarListaGestion;
  $("#gestionFiltro").onchange = pintarListaGestion;
  $("#gestionAccion").onclick = () => {
    if (GESTION_EQUIPOS.vista === "proyectos") abrirEdicionProyecto(null);
    if (GESTION_EQUIPOS.vista === "avisos") $("#equipoAvisoDialog").showModal();
  };
  $("#gestionPersonas").onclick = e => {
    const b = e.target.closest("[data-gestion-id]");
    if (!b) return;
    $("#equipoPersona").elements.sub.value = b.dataset.gestionId;
    pintarFichaEquipo();
    $("#equipoPersonaDialog").showModal();
  };
  $("#gestionProyectos").onclick = e => {
    const b = e.target.closest("[data-gestion-id]");
    if (b) tareaAdmin(b, () => abrirEdicionProyecto(b.dataset.gestionId));
  };
  $("#equipoAvisosHistorial").onclick = e => {
    const b = e.target.closest("[data-gestion-id]");
    if (b) tareaAdmin(b, () => abrirDetalleEnvio(b.dataset.gestionId));
  };
  $("#gestionEnvioDetalle").onclick = async e => {
    const b = e.target.closest("button");
    if (!b) return;
    if (b.dataset.inciertos && !(await dialogo({titulo:"Reintentar envíos inciertos",
      texto:"El servidor pudo aceptar alguno de estos correos. Reenviarlos puede producir duplicados.", aceptar:"Reintentar"}))) return;
    const id = b.dataset.reintentar || b.dataset.refrescarEnvio;
    await tareaEspacios(b, async () => {
      if (b.dataset.reintentar) await mutarCuenta(`/api/admin/equipos/avisos/${id}/reintentar`,"POST",{incluir_inciertos:Boolean(b.dataset.inciertos)});
      await abrirDetalleEnvio(id);
      await cargarEquiposAdmin();
    }, "#gestionDetalleEstado");
  };
  const persona = $("#equipoPersona");
  persona.elements.sub.onchange = pintarFichaEquipo;
  persona.onsubmit = e => {
    e.preventDefault();
    const f = persona.elements;
    tareaAdmin(e.submitter, async () => {
      const r = await mutarCuenta("/api/admin/equipos/personas/" + f.sub.value, "PUT",
                                 {equipo:f.equipo.value,funcion:f.funcion.value,telefono:f.telefono.checked});
      $("#equipoPersonaDialog").close();
      await cargarEquiposAdmin();
      avisoAdmin(r.telefono ? `Ficha guardada. Extensión ${r.extension}.` : "Ficha guardada.");
    });
  };
  const proyecto = $("#equipoProyecto");
  proyecto.oninput = e => {
    if (e.target.name === "reasignar") return;
    if (e.target.name === "miembros") actualizarSelectProyecto();
    if (GESTION_EQUIPOS.previa || !$("#gestionImpacto").classList.contains("hidden")) reiniciarImpactoProyecto();
  };
  $("#gestionImpacto").onclick = async e => {
    const b = e.target.closest("[data-permisos-sub]");
    if (!b) return;
    const estado = $("p",b.parentElement);
    b.disabled = true;
    try {
      const r = await api(`/api/admin/equipos/proyectos/${GESTION_EQUIPOS.proyecto.id}/permisos/${b.dataset.permisosSub}`);
      const etiquetas = {directo_visible:"acceso directo visible",sin_directo_visible:"sin acceso directo visible",
        requiere_revision:"revisar con el propietario",sin_enlace:"sin enlace asignado"};
      estado.textContent = `Talk: ${etiquetas[r.talk]}. Archivos: ${etiquetas[r.archivos]}. Revisa también grupos y enlaces compartidos. Portal: ${r.portal ? "integrante" : "sin acceso al proyecto"}.`;
    } catch (error) { estado.textContent = error.message; }
    finally { b.disabled = false; }
  };
  proyecto.onsubmit = e => {
    e.preventDefault();
    const f = proyecto.elements, miembros = new FormData(proyecto).getAll("miembros");
    const previo = GESTION_EQUIPOS.proyecto;
    const campos = {nombre:f.nombre.value,descripcion:f.descripcion.value,sala:f.sala.value,
      documentos:f.documentos.value, miembros, responsable:f.responsable.value || null,
      reunion:f.reunion.value ? new Date(f.reunion.value).toISOString() : null};
    tareaEspacios(e.submitter, async () => {
      if (!miembros.length) throw Error("Selecciona al menos un integrante.");
      let retirados = [];
      if (previo) {
        const ruta = "/api/admin/equipos/proyectos/" + previo.id;
        const confirmar = Boolean(GESTION_EQUIPOS.previa);
        const resultado = await mutarCuenta(ruta,"PUT",{...campos,archivado:f.archivado.checked,version:previo.version,confirmar,reasignar:f.reasignar.value || null});
        if (!confirmar) {
          GESTION_EQUIPOS.previa = resultado;
          mostrarImpactoProyecto(resultado);
          return;
        }
        retirados = resultado.retirados || [];
        GESTION_EQUIPOS.proyecto = {...previo, version:resultado.version};
      } else await mutarCuenta("/api/admin/equipos/proyectos","POST",campos);
      if (retirados.length) {
        reiniciarImpactoProyecto();
        mostrarImpactoProyecto({retirados,tareas:[]});
        $("#gestionGuardarProyecto").textContent = "Revisar cambios";
        $("#gestionProyectoEstado").textContent = "Proyecto actualizado. Puedes comprobar los accesos externos de las personas retiradas.";
      } else {
        $("#equipoProyectoDialog").close();
      }
      await cargarEquiposAdmin();
      avisoAdmin(previo ? "Proyecto actualizado." : "Proyecto creado.");
    }, "#gestionProyectoEstado");
  };
  $("#equipoAviso").onsubmit = e => {
    e.preventDefault();
    const form = e.currentTarget, f = form.elements;
    tareaEspacios(e.submitter, async () => {
      const campos = {proyecto:f.proyecto.value || null,titulo:f.titulo.value,mensaje:f.mensaje.value,email:f.email.checked};
      const firma = JSON.stringify(campos);
      const id = GESTION_EQUIPOS.comunicado?.firma === firma ? GESTION_EQUIPOS.comunicado.id : idChat();
      GESTION_EQUIPOS.comunicado = {firma,id};
      const previa = await mutarCuenta("/api/admin/equipos/avisos","POST",{id,...campos});
      if (!(await dialogo({titulo:"Confirmar destinatarios", aceptar:"Publicar",
        texto:`${previa.destinos.length} integrantes recibirán el aviso en el portal. ${campos.email ? previa.con_correo + " tienen correo verificado para el envío." : ""}\\n\\n${previa.destinos.join(", ")}`}))) return;
      const r = await mutarCuenta("/api/admin/equipos/avisos","POST",{id,...campos,revision:previa.revision,confirmar:true});
      GESTION_EQUIPOS.comunicado = null;
      form.reset();
      $("#equipoAvisoDialog").close();
      await cargarEquiposAdmin();
      avisoAdmin(r.pendientes ? "Comunicado publicado. Puedes seguir los correos desde el historial." : "Comunicado publicado.");
    }, "#gestionAvisoEstado");
  };
}
