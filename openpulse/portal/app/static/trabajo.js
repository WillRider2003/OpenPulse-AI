"use strict";

function mutarCuenta(ruta, method, body) {
  const headers = {"X-CSRF-Token": S.yo.csrf};
  if (body instanceof Blob) headers["Content-Type"] = body.type || "application/octet-stream";
  else if (body) {
    headers["Content-Type"] = "application/json";
    body = JSON.stringify(body);
  }
  return api(ruta, {method, headers, body});
}

function estadoPerfil(texto, error = false) {
  $("#perfilEstado").textContent = texto;
  $("#perfilEstado").classList.toggle("is-error", error);
}

async function tareaPerfil(boton, tarea) {
  boton.disabled = true;
  estadoPerfil("");
  try { await tarea(); }
  catch (error) { estadoPerfil(error.message, true); }
  finally { boton.disabled = false; }
}

function pintarPerfil(tieneFoto, nombre) {
  const url = "/api/perfil/foto?v=" + Date.now();
  for (const avatar of [$("#perfilAvatar"), $("#userMenuBtn .av")]) {
    avatar.textContent = iniciales(nombre);
    if (tieneFoto) {
      const imagen = document.createElement("img");
      imagen.className = "profile-portrait";
      imagen.alt = "";
      imagen.src = url;
      imagen.onerror = () => { avatar.textContent = iniciales(nombre); };
      avatar.replaceChildren(imagen);
    }
  }
  $("#perfilTitulo").textContent = nombre;
  $("#inicioSaludo").textContent = `Hola, ${nombre.split(/\s+/)[0]}`;
  $("#perfilUsuario").textContent = S.yo.usuario.usuario;
  $("#userMenuBtn .user-info b").textContent = nombre;
  $("#perfilQuitarFoto").hidden = !tieneFoto;
}

async function iniciarPerfil() {
  const form = $("#perfilForm"), fotoForm = $("#perfilFotoForm"), quitar = $("#perfilQuitarFoto");
  const archivo = $("#perfilArchivo");
  const subir = $("button[type=submit]", fotoForm);
  const editarFoto = $('[data-profile-target="perfilArchivo"]');
  const extension = miExtension();
  $("#perfilRol").textContent = S.yo.administrador ? "Administración" : "Miembro del espacio";
  $("#perfilExtensionBox").hidden = !extension;
  if (extension) $("#perfilExtension").textContent = `Extensión ${extension}`;
  $$("[data-profile-target]").forEach((boton) => {
    boton.onclick = () => {
      const destino = document.getElementById(boton.dataset.profileTarget);
      const referencia = destino === archivo ? archivo.closest("label") : destino;
      referencia.scrollIntoView({block:"start", behavior:matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth"});
      destino.focus({preventScroll:true});
      if (destino === archivo) archivo.click();
    };
  });
  let tieneFoto = false;
  const nombreActual = () => S.yo.usuario.nombre || S.yo.usuario.usuario;
  pintarPerfil(false, nombreActual());
  if (!S.yo.usuario.sub) {
    $("#perfilContrasena").hidden = true;
    $("#perfilAbrirAvisos").hidden = true;
    editarFoto.hidden = true;
    archivo.disabled = true;
    estadoPerfil("Inicia sesión con Keycloak para editar el perfil.");
    return;
  }

  try {
    const perfil = await api("/api/perfil");
    form.elements.nombres.value = perfil.nombres;
    form.elements.apellidos.value = perfil.apellidos;
    tieneFoto = perfil.tiene_foto;
    pintarPerfil(tieneFoto, nombreActual());
    $("button[type=submit]", form).disabled = false;
  } catch (error) {
    estadoPerfil(error.message, true);
  }

  function actualizarArchivo() {
    const imagen = archivo.files[0];
    const valida = imagen && imagen.size > 0 && imagen.size <= 5242880 &&
      (/^image\/(jpeg|png|webp)$/.test(imagen.type) || !imagen.type && /\.(jpe?g|png|webp)$/i.test(imagen.name));
    $("#perfilNombreFoto").textContent = imagen?.name || "Elegir imagen";
    subir.disabled = !valida;
    archivo.setCustomValidity(imagen && !valida ? "Selecciona una imagen JPEG, PNG o WebP válida de hasta 5 MB." : "");
    return valida;
  }

  archivo.onchange = () => {
    actualizarArchivo();
    if (!archivo.validity.valid) archivo.reportValidity();
  };

  form.onsubmit = (evento) => {
    evento.preventDefault();
    const campos = Object.fromEntries(new FormData(form));
    tareaPerfil(evento.submitter, async () => {
      const datos = await mutarCuenta("/api/perfil", "PUT", campos);
      Object.assign(S.yo.usuario, datos);
      for (const persona of [...S.cfg.equipo, ...(S.cfg.contactos_chat || [])]) {
        if (persona.kc === S.yo.usuario.usuario) persona.nombre = datos.nombre;
      }
      pintarPerfil(tieneFoto, datos.nombre);
      pintarDirectorio();
      estadoPerfil("Perfil actualizado.");
    });
  };
  fotoForm.onsubmit = async (evento) => {
    evento.preventDefault();
    if (!actualizarArchivo()) return;
    await tareaPerfil(evento.submitter, async () => {
      await mutarCuenta("/api/perfil/foto", "PUT", archivo.files[0]);
      tieneFoto = true;
      pintarPerfil(true, nombreActual());
      fotoForm.reset();
      estadoPerfil("Foto actualizada.");
    });
    actualizarArchivo();
  };
  quitar.onclick = () => tareaPerfil(quitar, async () => {
    await mutarCuenta("/api/perfil/foto", "DELETE");
    tieneFoto = false;
    pintarPerfil(false, nombreActual());
    estadoPerfil("Foto retirada.");
  });
}

const contactosDisponibles = (modo) =>
  (modo === "telefono" ? S.cfg.equipo : (S.cfg.contactos_chat || S.cfg.equipo))
    .filter((p) => p.nc !== miUid() && p.kc !== miUid() && (modo !== "telefono" || p.ext));

function coincidenciasContactos(busqueda, contactos) {
  const consulta = norm(busqueda);
  if (!consulta) return contactos;
  const tokens = consulta.split(" ");
  return contactos.filter((p) => {
    const palabras = norm(p.nombre).split(" ");
    return tokens.every((token) => palabras.some((palabra) => palabra.startsWith(token)));
  });
}

function iniciarSelectorContacto() {
  $("#chatNuevo").onclick = () => elegirContacto("chat").then((persona) => {
    if (persona) return abrirChatContacto(persona);
  });
  $("[data-nuevo-contacto]").onclick = () => $("#chatNuevo").click();
}

function elegirContacto(modo, opciones = contactosDisponibles(modo), busqueda = "") {
  const ventana = $("#contactoDialog");
  if (ventana.open) return Promise.resolve(null);
  const campo = $("#contactoBuscar"), lista = $("#contactoLista");
  $("#contactoTitulo").textContent = modo === "telefono" ? "Elige a quién llamar" : "Nuevo chat";
  campo.value = busqueda;
  return new Promise((resolver) => {
    let persona = null;
    function mostrar() {
      const resultados = coincidenciasContactos(campo.value, opciones);
      lista.innerHTML = resultados.map((p, indice) => `<li><button class="btn" type="button" data-contacto="${indice}">
        <span class="av pastel ${PALETA[indice % PALETA.length]}">${esc(iniciales(p.nombre))}</span><span class="who"><b>${esc(p.nombre)}</b>
        ${p.ext ? `<span>Extensión ${esc(p.ext)}</span>` : ""}</span></button></li>`).join("")
        || '<li class="sub">No encontramos ese contacto.</li>';
      lista.querySelectorAll("[data-contacto]").forEach((boton) => {
        boton.onclick = () => { persona = resultados[Number(boton.dataset.contacto)]; ventana.close(); };
      });
    }
    campo.oninput = mostrar;
    ventana.addEventListener("close", () => resolver(persona), {once:true});
    mostrar();
    ventana.showModal();
    campo.focus();
  });
}

async function abrirChatContacto(persona) {
  if (await chatCon(persona.nc)) $("#chatTexto").focus();
}

function leerOrdenContacto(texto, contactos) {
  const coincidencia = texto.trim().match(/^(?:por favor[,]? +)?(llama(?:r)?|escribe|escribir|abre el chat con|abrir el chat con) +(?:a +)?([\p{L}\p{M}][\p{L}\p{M} .'-]{0,100}?)(?:[,]? +por favor)?[.!]?$/iu);
  if (!coincidencia) return null;
  const modo = coincidencia[1].toLowerCase().startsWith("llama") ? "telefono" : "chat";
  const nombre = norm(coincidencia[2]);
  const equipos = contactos(modo);
  const exactos = equipos.filter((p) => norm(p.nombre) === nombre);
  const partes = nombre.split(" ");
  const personas = exactos.length ? exactos : equipos.filter(
    (p) => partes.every((parte) => norm(p.nombre).split(" ").includes(parte)));
  return {modo, personas};
}

async function ejecutarOrdenContacto({modo, personas}) {
  if (!personas.length) {
    estadoChat("No encontré a esa persona. Escribe su nombre o apellido tal como aparece en el directorio.");
    return;
  }
  const persona = personas.length === 1 ? personas[0] : await elegirContacto(modo, personas);
  if (!persona) return;
  if (modo === "chat") { await abrirChatContacto(persona); return; }
  const confirmado = await dialogo({titulo: "Confirmar llamada",
    texto: `¿Llamar a ${persona.nombre} en la extensión ${persona.ext}?`, aceptar: "Llamar"});
  if (confirmado) {
    if (T.sesion) { estadoChat("Termina la llamada actual antes de iniciar otra."); return; }
    location.hash = "#telefonia";
    marcar(persona.ext);
  }
}

const TIPOS_BANDEJA = {
  reuniones: ["Reunión", "calendar", "p"],
  mensajes: ["Mensajes de Talk", "msg", "b"],
  videollamadas: ["Videollamadas", "video", "p"],
  llamadas: ["Llamadas perdidas", "phone", "o"],
  otros: ["OpenPulse", "bell", "g"],
};
const bandejaEstado = {pagina:1, consulta:0, consultaRapida:0, preferenciasCargadas:false};
const fechaAviso = (aviso) => new Date(aviso.fecha * 1000).toLocaleString("es-PE", {dateStyle:"short",timeStyle:"short"});

function pintarContadoresAvisos(cantidad) {
  const etiqueta = cantidad > 99 ? "99+" : String(cantidad);
  for (const selector of ["#inboxCount", "#notiNavCount"]) {
    const contador = $(selector);
    contador.hidden = cantidad === 0;
    contador.textContent = etiqueta;
  }
  $("#inicioAvisosTotal").textContent = etiqueta;
  $("#inboxOpen").setAttribute("aria-label", cantidad ? `Notificaciones, ${cantidad} sin leer` : "Notificaciones");
  $("#inboxResumen").textContent = cantidad ? `${cantidad} sin leer` : "Estás al día.";
  $("#perfilAvisosResumen").textContent = cantidad ? `${cantidad} avisos sin leer.` : "Estás al día con la actividad del equipo.";
  $("#inboxLeer").disabled = cantidad === 0;
  $("#notiMarcarTodas").disabled = cantidad === 0;
  $("#notiTotal").textContent = cantidad ? `${cantidad} sin leer` : "Estás al día";
}

async function irAlAviso(n) {
  if (["calendario","calendario-proyecto"].includes(n.seccion)) {
    const proyecto = n.seccion === "calendario-proyecto";
    const destino = "#calendario/" + (proyecto ? "proyecto/" : "") + encodeURIComponent(n.sala);
    if (location.hash === destino) abrirCalendario(n.sala, proyecto ? "proyecto" : "reunion");
    else location.hash = destino;
  }
  else if (n.seccion === "proyectos") location.hash = "#proyectos";
  else if (n.seccion === "telefonia") location.hash = "#telefonia";
  else if (n.seccion === "chat-video") {
    location.hash = "#chat-video";
    if (n.sala) {
      await cargarSalas();
      if (CH.salas.some((s) => s.token === n.sala)) abrirSala(n.sala);
    }
  }
}

async function cambiarLecturaAviso(aviso, leida) {
  if (Boolean(aviso.leida) !== leida) {
    await mutarCuenta(`/api/notificaciones/${encodeURIComponent(aviso.id)}/lectura`, "PUT", {leida});
  }
}

async function cargarNotificaciones() {
  if (!S.yo?.usuario?.sub) return;
  const consulta = ++bandejaEstado.consultaRapida;
  try {
    const datos = await api("/api/notificaciones?limite=7");
    if (consulta !== bandejaEstado.consultaRapida) return;
    pintarContadoresAvisos(datos.no_leidas);
    const lista = $("#inboxLista");
    lista.innerHTML = datos.notificaciones.map((n, i) => `<li><button class="btn inbox-event ${n.leida ? "" : "is-unread"}" type="button" data-inbox-item="${i}"><span class="who"><b>${esc(n.titulo)}</b>
      <span>${esc(n.detalle)} · ${esc(fechaAviso(n))}</span></span></button></li>`).join("")
      || '<li class="sub">Todavía no hay notificaciones.</li>';
    lista.querySelectorAll("[data-inbox-item]").forEach((b) => {
      const n = datos.notificaciones[Number(b.dataset.inboxItem)];
      b.onclick = async () => {
        b.disabled = true;
        try {
          await cambiarLecturaAviso(n, true);
          $("#inboxDialog").close();
          await irAlAviso(n);
          cargarNotificaciones();
        } catch (error) { $("#inboxResumen").textContent = error.message; }
        finally { b.disabled = false; }
      };
    });
  } catch (error) {
    if (consulta === bandejaEstado.consultaRapida) $("#inboxResumen").textContent = error.message;
  }
}

async function cargarBandeja(pagina = 1) {
  if (!S.yo?.usuario?.sub) return;
  const consulta = ++bandejaEstado.consulta;
  const estado = $("#notiEstadoLista");
  estado.textContent = "Consultando la bandeja…";
  const parametros = new URLSearchParams({estado: $("#notiEstado").value, tipo: $("#notiTipo").value, pagina, limite: 12});
  try {
    const datos = await api("/api/notificaciones?" + parametros);
    if (consulta !== bandejaEstado.consulta) return;
    bandejaEstado.pagina = datos.pagina;
    estado.textContent = datos.total ? `${datos.total} ${datos.total === 1 ? "aviso" : "avisos"}` : "";
    $("#notiPrev").disabled = datos.pagina <= 1;
    $("#notiNext").disabled = datos.pagina >= datos.paginas;
    $("#notiPagina").textContent = `Página ${datos.pagina} de ${datos.paginas}`;
    pintarContadoresAvisos(datos.no_leidas);
    const lista = $("#notiListado");
    lista.innerHTML = datos.notificaciones.map((n, indice) => {
      const [tipo, dibujo, tono] = TIPOS_BANDEJA[n.tipo] || TIPOS_BANDEJA.otros;
      const destino = ["chat-video", "telefonia", "calendario", "calendario-proyecto", "proyectos"].includes(n.seccion);
      return `<li class="workspace-notice ${n.leida ? "" : "is-unread"}">
        <span class="ico ${tono}" aria-hidden="true">${icon(dibujo)}</span>
        <div><div class="workspace-notice-meta"><span>${tipo}</span><time>${esc(fechaAviso(n))}</time>${n.leida ? "" : '<span class="pill wait">Sin leer</span>'}</div>
          <b>${esc(n.titulo)}</b><p>${esc(n.detalle)}</p></div>
        <div class="workspace-notice-actions">${destino ? `<button type="button" class="btn sm" data-noti-abrir="${indice}">Abrir</button>` : ""}
          <button type="button" class="btn sm" data-noti-lectura="${indice}">${n.leida ? "Marcar sin leer" : "Marcar leída"}</button></div>
      </li>`;
    }).join("") || `<li class="workspace-empty"><span class="ico p" aria-hidden="true">${icon("bell")}</span><b>No hay avisos con estos filtros.</b></li>`;
    lista.onclick = async (evento) => {
      const boton = evento.target.closest("[data-noti-abrir], [data-noti-lectura]");
      if (!boton) return;
      const abrir = Object.hasOwn(boton.dataset, "notiAbrir");
      const aviso = datos.notificaciones[Number(abrir ? boton.dataset.notiAbrir : boton.dataset.notiLectura)];
      boton.disabled = true;
      try {
        await cambiarLecturaAviso(aviso, abrir || !aviso.leida);
        if (abrir) await irAlAviso(aviso);
        else await cargarBandeja(bandejaEstado.pagina);
        cargarNotificaciones();
      } catch (error) { estado.textContent = error.message; }
      finally { boton.disabled = false; }
    };
  } catch (error) {
    if (consulta === bandejaEstado.consulta) estado.textContent = error.message;
  }
}

async function abrirBandeja() {
  cargarBandeja(bandejaEstado.pagina);
  if (bandejaEstado.preferenciasCargadas) return;
  const formulario = $("#notiPreferencias");
  const estado = $("#notiPrefsStatus");
  try {
    const preferencias = await api("/api/notificaciones/preferencias");
    for (const clave of Object.keys(preferencias)) formulario.elements[clave].checked = preferencias[clave];
    bandejaEstado.preferenciasCargadas = true;
    formulario.querySelector("button").disabled = false;
    estado.textContent = "";
  } catch (error) { estado.textContent = error.message; }
}

async function marcarBandeja(boton, completa) {
  boton.disabled = true;
  try {
    await mutarCuenta("/api/notificaciones/leer", "PUT");
    await cargarNotificaciones();
    if (completa) await cargarBandeja(bandejaEstado.pagina);
  } catch (error) {
    $(completa ? "#notiEstadoLista" : "#inboxResumen").textContent = error.message;
    boton.disabled = false;
  }
}

function iniciarNotificaciones() {
  if (!S.yo.usuario.sub) return;
  for (const s of ["#inboxOpen", "#inicioAvisos", '[data-p="notificaciones"]']) $(s).classList.remove("hidden");
  $("#inboxOpen").onclick = () => { $("#inboxDialog").showModal(); cargarNotificaciones(); };
  $("#inboxTodas").onclick = () => $("#inboxDialog").close();
  $("#inboxLeer").onclick = (evento) => marcarBandeja(evento.currentTarget, false);
  $("#notiMarcarTodas").onclick = (evento) => marcarBandeja(evento.currentTarget, true);
  $("#notiFiltro").onsubmit = (evento) => { evento.preventDefault(); cargarBandeja(1); };
  $("#notiEstado").onchange = $("#notiTipo").onchange = () => cargarBandeja(1);
  $("#notiPrev").onclick = () => cargarBandeja(bandejaEstado.pagina - 1);
  $("#notiNext").onclick = () => cargarBandeja(bandejaEstado.pagina + 1);
  $("#notiPreferencias").onsubmit = async (evento) => {
    evento.preventDefault();
    const boton = evento.submitter;
    const estado = $("#notiPrefsStatus");
    const preferencias = Object.fromEntries(["mensajes", "videollamadas", "llamadas"]
      .map(clave => [clave, evento.currentTarget.elements[clave].checked]));
    boton.disabled = true;
    try {
      await mutarCuenta("/api/notificaciones/preferencias", "PUT", preferencias);
      estado.textContent = "Preferencias guardadas.";
    } catch (error) { estado.textContent = error.message; }
    finally { boton.disabled = false; }
  };
  cargarNotificaciones();
  setInterval(() => { if (!document.hidden) cargarNotificaciones(); }, 15000);
}
