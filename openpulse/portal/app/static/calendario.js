"use strict";

const ENLACE_AGENDA = /^calendario\/(proyecto\/)?([a-f0-9-]{36})$/;
const AGENDA = {mes:"", dia:"", eventos:[], lista:false, consulta:0, ficha:0, chatConsulta:0, edicion:null};
const FECHA_LIMA = new Intl.DateTimeFormat("sv-SE",{timeZone:"America/Lima", dateStyle:"short"});
const MOMENTO_LIMA = new Intl.DateTimeFormat("es-PE",{timeZone:"America/Lima", dateStyle:"medium",timeStyle:"short"});
const HORA_LIMA = new Intl.DateTimeFormat("es-PE",{timeZone:"America/Lima",hour:"2-digit",minute:"2-digit",hourCycle:"h23"});
const MES_CALENDARIO = new Intl.DateTimeFormat("es-PE",{timeZone:"UTC",month:"long",year:"numeric"});
const DIA_CALENDARIO = new Intl.DateTimeFormat("es-PE",{timeZone:"UTC",weekday:"long",day:"numeric",month:"long"});

function fechaAgenda(segundos = Date.now()/1000) { return FECHA_LIMA.format(new Date(segundos*1000)); }
function fechaCivil(iso) { return new Date(iso + "T12:00:00Z"); }
function diaCivil(fecha) { return fecha.toISOString().slice(0,10); }
function moverDia(iso, cantidad) {
  const fecha = fechaCivil(iso);
  fecha.setUTCDate(fecha.getUTCDate()+cantidad);
  return diaCivil(fecha);
}
function horaAgenda(segundos) { return HORA_LIMA.format(new Date(segundos*1000)); }
function valorFechaAgenda(segundos) { return fechaAgenda(segundos) + "T" + horaAgenda(segundos); }
function momentoAgenda(segundos) { return MOMENTO_LIMA.format(new Date(segundos*1000)); }
function terminaEn(evento) { return fechaAgenda(evento.fin ? evento.fin-1 : evento.inicio); }

function iniciarCalendario() {
  if (!S.yo?.usuario?.sub || S.yo.administrador) return;
  $('[data-p="calendario"]').classList.remove("hidden");
  $("#calendarioNueva").onclick = () => abrirFormularioAgenda({dia:AGENDA.dia});
  $("#calendarioAnterior").onclick = () => cambiarMesAgenda(-1);
  $("#calendarioSiguiente").onclick = () => cambiarMesAgenda(1);
  $("#calendarioHoy").onclick = () => seleccionarDiaAgenda(fechaAgenda());
  $("#calendarioVista").onclick = () => {
    AGENDA.lista = !AGENDA.lista;
    pintarEventosAgenda();
  };
  $("#calendarioDias").onclick = e => {
    const boton = e.target.closest("[data-dia]");
    if (boton) seleccionarDiaAgenda(boton.dataset.dia, true);
  };
  $("#calendarioDias").onkeydown = e => {
    const boton = e.target.closest("[data-dia]");
    const mover = {ArrowLeft:-1, ArrowRight:1, ArrowUp:-7, ArrowDown:7}[e.key];
    if (boton && mover) {
      e.preventDefault();
      seleccionarDiaAgenda(moverDia(boton.dataset.dia,mover), true);
    }
  };
  $("#calendarioEventos").onclick = e => {
    const boton = e.target.closest("[data-evento-agenda]");
    if (boton) verFichaAgenda(boton.dataset.eventoAgenda, boton.dataset.tipoAgenda);
  };
  $("#chatAgenda").onclick = e => {
    const boton = e.target.closest("[data-evento-agenda]");
    if (boton) verFichaAgenda(boton.dataset.eventoAgenda);
  };
  $("#calendarioForm").onsubmit = guardarAgenda;
  $("#calendarioBuscar").oninput = pintarInvitadosAgenda;
  $("#calendarioPersonas").onchange = e => {
    const input = e.target.closest("[data-invitado-agenda]");
    if (!input || !AGENDA.edicion) return;
    if (input.checked) AGENDA.edicion.invitados.add(input.value);
    else AGENDA.edicion.invitados.delete(input.value);
    pintarCantidadInvitados();
  };
  $("#calendarioForm").elements.inicio.onchange = () => {
    const f = $("#calendarioForm").elements;
    if (!f.fin.value || f.fin.value <= f.inicio.value) {
      const inicio = new Date(f.inicio.value + "-05:00").getTime();
      if (Number.isFinite(inicio)) f.fin.value = valorFechaAgenda(inicio/1000+1800);
    }
  };
  setInterval(() => {
    if (document.hidden) return;
    if (location.hash === "#chat-video" && CH.activa) cargarAgendaChat(CH.activa);
  }, 30000);
}

async function abrirCalendario(id, tipo = "reunion") {
  if (!AGENDA.dia) {
    AGENDA.dia = fechaAgenda();
    AGENDA.mes = AGENDA.dia.slice(0,7);
  }
  await cargarMesAgenda();
  const ruta = tipo === "proyecto" ? "#calendario/proyecto/" : "#calendario/";
  if (id && location.hash === ruta + id) await verFichaAgenda(id, tipo, true);
}

function cambiarMesAgenda(cantidad) {
  const fecha = fechaCivil(AGENDA.mes+"-01");
  fecha.setUTCMonth(fecha.getUTCMonth()+cantidad);
  seleccionarDiaAgenda(diaCivil(fecha));
}

async function seleccionarDiaAgenda(dia, enfocar = false) {
  const anterior = AGENDA.mes;
  AGENDA.dia = dia;
  AGENDA.mes = dia.slice(0,7);
  if (anterior !== AGENDA.mes) await cargarMesAgenda();
  else pintarCalendario();
  if (enfocar) $(`[data-dia="${dia}"]`, $("#calendarioDias"))?.focus({preventScroll:true});
}

async function cargarMesAgenda() {
  const consulta = ++AGENDA.consulta;
  const primerDia = AGENDA.mes + "-01";
  const lunes = moverDia(primerDia,-((fechaCivil(primerDia).getUTCDay()+6)%7));
  const estado = $("#calendarioEstado");
  AGENDA.eventos = [];
  pintarCalendario();
  estado.textContent = "Cargando reuniones…";
  $("#calendarioDias").setAttribute("aria-busy","true");
  try {
    const datos = await api(`/api/calendario?desde=${lunes}&hasta=${moverDia(lunes,42)}`);
    if (consulta !== AGENDA.consulta) return;
    AGENDA.eventos = datos.eventos;
    estado.textContent = "";
    pintarCalendario();
  } catch (error) {
    if (consulta === AGENDA.consulta) estado.textContent = error.message;
  } finally {
    if (consulta === AGENDA.consulta) $("#calendarioDias").setAttribute("aria-busy","false");
  }
}

function reunionesDia(dia) {
  return AGENDA.eventos.filter(e => fechaAgenda(e.inicio) <= dia && terminaEn(e) >= dia);
}

function claseEvento(e) {
  if (e.estado === "cancelada" || e.respuesta === "rechazada") return "cal-evento-inactivo";
  if (e.tipo === "proyecto") return "cal-evento-proyecto";
  return e.respuesta === "pendiente" ? "cal-evento-pendiente" : "cal-evento-confirmado";
}

function pintarCalendario() {
  const primero = fechaCivil(AGENDA.mes+"-01"), hoy = fechaAgenda();
  const lunes = moverDia(diaCivil(primero),-((primero.getUTCDay()+6)%7));
  $("#calendarioMes").textContent = MES_CALENDARIO.format(primero);
  $("#calendarioDias").innerHTML = Array.from({length:42}, (_,i) => {
    const dia = moverDia(lunes,i), eventos = reunionesDia(dia);
    return `<button type="button" class="calendario-dia${dia===hoy?" es-hoy":""}${dia.slice(0,7)!==AGENDA.mes?" otro-mes":""}" data-dia="${dia}" tabindex="${dia===AGENDA.dia?0:-1}"
      aria-pressed="${dia===AGENDA.dia}" ${dia===hoy?'aria-current="date"':""} aria-label="${esc(DIA_CALENDARIO.format(fechaCivil(dia)))}${eventos.length ? `, ${eventos.length} reuniones` : ""}">
      <span class="calendario-numero">${Number(dia.slice(-2))}</span>
      <span class="calendario-puntos" aria-hidden="true">${eventos.slice(0,3).map(e=>`<i class="${claseEvento(e)}"></i>`).join("")}${eventos.length>3?'<span>+</span>':""}</span>
    </button>`;
  }).join("");
  pintarEventosAgenda();
}

function etiquetaEvento(e) {
  if (e.estado === "cancelada") return "Cancelada";
  if (e.tipo === "proyecto") return "Proyecto";
  if (e.organiza) return "Organizas";
  return {pendiente:"Por responder", aceptada:"Confirmada", rechazada:"Rechazada"}[e.respuesta] || "";
}

function tarjetaAgenda(e, enChat = false) {
  const hora = enChat || AGENDA.lista ? momentoAgenda(e.inicio) : horaAgenda(e.inicio);
  return `<article class="calendario-evento ${claseEvento(e)}">
    <span class="calendario-evento-linea" aria-hidden="true"></span>
    <button class="calendario-abrir" type="button" data-evento-agenda="${esc(e.id)}" data-tipo-agenda="${e.tipo || "reunion"}">
      <b>${esc(e.titulo)}</b><span>${esc(hora)}${e.fin ? " – " + esc(horaAgenda(e.fin)) : ""}</span>
      <small>${etiquetaEvento(e)}</small></button>
    ${enChat && e.estado !== "cancelada" ? `<a class="btn sm" href="/api/calendario/reuniones/${esc(e.id)}/evento.ics" download="openpulse-reunion.ics">Agregar al calendario</a>` : ""}
  </article>`;
}

function pintarEventosAgenda() {
  const eventos = AGENDA.lista ? AGENDA.eventos.filter(e => fechaAgenda(e.inicio).slice(0,7) <= AGENDA.mes &&
        terminaEn(e).slice(0,7) >= AGENDA.mes) : reunionesDia(AGENDA.dia);
  $("#calendarioDiaTitulo").textContent = AGENDA.lista ? "Agenda del mes" : DIA_CALENDARIO.format(fechaCivil(AGENDA.dia));
  $("#calendarioTotal").textContent = eventos.length ? `${eventos.length} ${eventos.length === 1 ? "reunión" : "reuniones"}` : "";
  $("#calendarioVista").textContent = AGENDA.lista ? "Ver día" : "Ver mes completo";
  $("#calendarioVista").setAttribute("aria-pressed", String(AGENDA.lista));
  $("#calendarioEventos").innerHTML = eventos.map(e=>tarjetaAgenda(e)).join("") ||
    `<div class="calendario-vacio"><span class="ico b">${icon("calendar")}</span><p>${AGENDA.lista?"Sin reuniones este mes.":"Sin reuniones para este día."}</p></div>`;
}

async function cargarAgendaChat(token) {
  const consulta = ++AGENDA.chatConsulta, panel = $("#chatAgenda");
  panel.classList.add("hidden");
  const hoy = fechaAgenda();
  try {
    const datos = await api(`/api/calendario?chat=${encodeURIComponent(token)}&desde=${hoy}&hasta=${moverDia(hoy,60)}`);
    if (CH.activa !== token || consulta !== AGENDA.chatConsulta) return;
    const visibles = datos.eventos.filter(e=>e.fin > Date.now()/1000 && e.estado !== "cancelada").slice(0,4);
    panel.innerHTML = visibles.length ? "<h3>Reuniones programadas</h3>" + visibles.map(e=>tarjetaAgenda(e,true)).join("") : "";
    panel.classList.toggle("hidden", !visibles.length);
  } catch {
    if (consulta === AGENDA.chatConsulta) panel.classList.add("hidden");
  }
}

function pintarCantidadInvitados() {
  const total = AGENDA.edicion?.invitados.size || 0;
  $("#calendarioSeleccionados").textContent = `${total} ${total===1?"invitado seleccionado":"invitados seleccionados"}`;
}

function pintarInvitadosAgenda() {
  const edicion = AGENDA.edicion;
  if (!edicion) return;
  const filtro = norm($("#calendarioBuscar").value);
  $("#calendarioPersonas").innerHTML = edicion.personas.filter(p=>norm(p.nombre).includes(filtro)).map(p=>`
    <label><input type="checkbox" data-invitado-agenda value="${esc(p.sub)}" ${edicion.invitados.has(p.sub)?"checked":""}> <span>${esc(p.nombre)}</span></label>`).join("") ||
    '<p class="sub">No hay integrantes disponibles para esta búsqueda.</p>';
  pintarCantidadInvitados();
}

async function abrirFormularioAgenda({chat=null, dia=null, evento=null}={}) {
  if (evento && $("#calendarioFicha").open) $("#calendarioFicha").close();
  const edicion = {id:evento?.id || idChat(), evento, chat, personas:[], invitados:new Set()};
  AGENDA.edicion = edicion;
  const form = $("#calendarioForm"), f = form.elements;
  form.reset();
  const ahora = Math.ceil((Date.now()/1000+900)/1800)*1800;
  const inicio = evento?.inicio || (dia && dia>fechaAgenda() ? new Date(dia+"T09:00:00-05:00").getTime()/1000 : ahora);
  f.inicio.value = valorFechaAgenda(inicio);
  f.fin.value = valorFechaAgenda(evento?.fin || inicio+1800);
  f.titulo.value = evento?.titulo || "";
  f.notas.value = evento?.notas || "";
  if (!evento) f.inicio.min = valorFechaAgenda(Date.now()/1000);
  else f.inicio.removeAttribute("min");
  $("#calendarioEdicionTitulo").textContent = evento ? "Editar reunión" : "Programar reunión";
  $("#calendarioContexto").textContent = chat ? "Invita a los integrantes de esta conversación · Hora de Lima." : "Hora de Lima";
  $("#calendarioInvitacion").hidden = Boolean(evento);
  $("#calendarioFormEstado").textContent = "";
  $("#calendarioGuardar").textContent = evento ? "Guardar cambios" : "Crear reunión";
  $("#calendarioGuardar").disabled = !evento;
  $("#calendarioPersonas").textContent = "Cargando integrantes…";
  $("#calendarioSeleccionados").textContent = "";
  $("#calendarioEdicion").showModal();
  if (evento) return;
  try {
    const r = await api("/api/calendario/invitables" + (chat ? "?chat="+encodeURIComponent(chat) : ""));
    if (AGENDA.edicion !== edicion) return;
    edicion.personas = r.personas;
    if (chat && r.personas.length === 1) edicion.invitados.add(r.personas[0].sub);
    pintarInvitadosAgenda();
    $("#calendarioGuardar").disabled = !r.personas.length;
  } catch (error) {
    if (AGENDA.edicion === edicion) {
      $("#calendarioPersonas").textContent = "No se pudo cargar el directorio.";
      $("#calendarioFormEstado").textContent = error.message;
    }
  }
}

async function guardarAgenda(e) {
  e.preventDefault();
  const edicion = AGENDA.edicion, f = e.currentTarget.elements, boton = e.submitter;
  const estado = $("#calendarioFormEstado");
  if (!edicion.evento && !edicion.invitados.size) { estado.textContent = "Selecciona al menos un invitado."; return; }
  if (f.fin.value <= f.inicio.value) { estado.textContent = "Selecciona una hora de fin posterior al inicio."; f.fin.focus(); return; }
  const datos = {titulo:f.titulo.value.trim(), notas:f.notas.value, inicio:f.inicio.value+"-05:00", fin:f.fin.value+"-05:00"};
  if (!datos.titulo) { estado.textContent = "Escribe el título de la reunión."; f.titulo.focus(); return; }
  boton.disabled = true;
  estado.textContent = edicion.evento ? "Guardando cambios…" : "Preparando la sala privada de Talk…";
  try {
    const resultado = edicion.evento
      ? await mutarCuenta("/api/calendario/reuniones/"+edicion.id,"PUT",{...datos,version:edicion.evento.version})
      : await mutarCuenta("/api/calendario/reuniones","POST",{...datos,id:edicion.id,chat:edicion.chat,invitados:[...edicion.invitados]});
    if (AGENDA.edicion !== edicion) return;
    $("#calendarioEdicion").close();
    if (edicion.chat || resultado.chat && location.hash === "#chat-video") cargarAgendaChat(edicion.chat || resultado.chat);
    if (location.hash.startsWith("#calendario")) {
      AGENDA.dia = fechaAgenda(resultado.inicio);
      AGENDA.mes = AGENDA.dia.slice(0,7);
      cargarMesAgenda();
    }
    mostrarFichaAgenda(resultado);
  } catch (error) {
    if (AGENDA.edicion === edicion) estado.textContent = error.message;
  } finally {
    boton.disabled = false;
  }
}

async function verFichaAgenda(id, tipo = "reunion", navegar = false) {
  const consulta = ++AGENDA.ficha;
  const dialog = $("#calendarioFicha");
  $("#calendarioFichaTitulo").textContent = "Reunión";
  $("#calendarioDetalle").textContent = "Cargando reunión…";
  if (!dialog.open) dialog.showModal();
  try {
    const recurso = tipo === "proyecto" ? "proyectos/" : "reuniones/";
    const dato = await api("/api/calendario/"+recurso+encodeURIComponent(id));
    if (consulta !== AGENDA.ficha || !dialog.open) return;
    if (!dato) throw Error("No se encontró la reunión.");
    if (navegar) seleccionarDiaAgenda(fechaAgenda(dato.inicio));
    mostrarFichaAgenda(dato);
  } catch (error) {
    if (consulta === AGENDA.ficha) $("#calendarioDetalle").textContent = error.message;
  }
}

function mostrarFichaAgenda(e) {
  const dialog = $("#calendarioFicha"), ficha = $("#calendarioDetalle");
  const vigente = e.estado !== "cancelada", puedeResponder = vigente && e.fin > Date.now()/1000 && !e.organiza;
  const ruta = "/api/calendario/"+(e.tipo === "proyecto" ? "proyectos/" : "reuniones/")+encodeURIComponent(e.id);
  $("#calendarioFichaTitulo").textContent = e.titulo;
  ficha.innerHTML = `<div class="calendario-horario"><div><span>Inicio</span><strong>${esc(momentoAgenda(e.inicio))}</strong></div>
    ${e.fin ? `<div><span>Fin</span><strong>${esc(momentoAgenda(e.fin))}</strong></div>` : ""}</div>
    ${e.notas ? `<p class="calendario-notas">${esc(e.notas)}</p>` : ""}
    ${!vigente ? '<p class="calendario-cancelada">El organizador canceló esta reunión.</p>' : ""}
    ${e.asistentes?.length ? `<details class="calendario-asistentes"><summary>Invitados (${e.asistentes.length})</summary><ul>
      ${e.asistentes.map(a=>`<li><span>${esc(a.nombre)}</span><small>${a.organiza?"Organiza":({pendiente:"Por responder",aceptada:"Aceptó",rechazada:"Rechazó"})[a.respuesta]}</small></li>`).join("")}
    </ul></details>` : ""}
    ${puedeResponder ? `<div class="calendario-acciones" aria-label="Tu respuesta">${[["aceptada","Aceptar"],["rechazada","Rechazar"]].map(([valor,nombre])=>`
    <button type="button" class="btn sm" data-agenda-respuesta="${valor}" aria-pressed="${e.respuesta===valor}">${nombre}</button>`).join("")}</div>` : ""}
    <p id="calendarioFichaEstado" class="calendario-estado" role="status"></p>
    <div class="calendario-acciones">
      ${vigente && e.enlace ? `<a class="btn mint" href="${esc(e.enlace)}" target="_blank" rel="noopener">Entrar a Talk</a>
        <a class="btn" href="${ruta}/evento.ics" download="openpulse-reunion.ics">Agregar al calendario</a>` : ""}
      ${e.organiza && vigente && e.fin>Date.now()/1000 ? '<button type="button" class="btn" data-agenda-editar>Editar</button><button type="button" class="btn danger" data-agenda-cancelar>Cancelar reunión</button>' : ""}
    </div>`;
  ficha.onclick = async evento => {
    const b = evento.target.closest("button");
    if (!b) return;
    if (b.hasAttribute("data-agenda-editar")) return abrirFormularioAgenda({evento:e});
    const cancelar = b.hasAttribute("data-agenda-cancelar");
    if (cancelar && !(await dialogo({titulo:"Cancelar reunión",texto:"Los invitados recibirán un aviso de cancelación.",aceptar:"Cancelar reunión"}))) return;
    try {
      b.disabled = true;
      const nuevo = cancelar ? await mutarCuenta(ruta+"/cancelar","POST",{version:e.version})
        : await mutarCuenta(ruta+"/respuesta","PUT",{version:e.version,respuesta:b.dataset.agendaRespuesta});
      mostrarFichaAgenda(nuevo);
      $("#calendarioFichaEstado").textContent = cancelar ? "Cancelación guardada." : "Respuesta guardada.";
      if (location.hash.startsWith("#calendario")) cargarMesAgenda();
      if (location.hash==="#chat-video" && e.chat) cargarAgendaChat(e.chat);
    } catch (error) {
      $("#calendarioFichaEstado").textContent = error.message;
    } finally {
      b.disabled = false;
    }
  };
  if (!dialog.open) dialog.showModal();
}
