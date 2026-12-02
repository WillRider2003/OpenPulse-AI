# Guía rápida de OpenPulse AI

Los nombres en negrita coinciden con los controles del portal. En el celular, toca **Abrir menú** (☰) para ver las secciones. En escritorio están en el menú lateral.

## Llamar desde el navegador
<!-- Vista: telefonia -->

### Preguntas frecuentes

- ¿Cómo llamo desde el navegador?
- ¿Cómo hago una llamada?
- ¿Cómo puedo llamar desde el portal?
- ¿Cómo hago una llamada desde OpenPulse?
- ¿Cómo llamo a un compañero?
- ¿Dónde está el teléfono del portal?
- ¿Cómo llamo a una extensión?
- ¿Cómo hago una llamada en el navegador?
- ¿Cómo llamo desde aquí?
- ¿Cómo llamo por la web?

### Pasos

1. En el menú lateral, abre **Telefonía**. En el celular, toca primero **Abrir menú** (☰).
2. En **Teléfono del portal**, comprueba que aparezca **En línea**.
3. Busca a tu compañero en **Directorio** y pulsa **Llamar** junto a su nombre. Si ya sabes la extensión, escríbela en **Teléfono del portal** y pulsa **Llamar**.
4. Si el navegador pide permiso de micrófono, concédelo. Para comprobar el audio, llama al **600**.

## Abrir el teclado y probar el audio
<!-- Vista: telefonia -->

### Preguntas frecuentes

- ¿Dónde está el teclado telefónico?
- ¿Cómo abro el teclado numérico?
- ¿Cómo uso el teclado para llamar?
- ¿Cómo pruebo el audio de una llamada?
- ¿Cómo pruebo el micrófono?
- ¿Cuál es la extensión para la prueba de eco?
- ¿Para qué sirve el 600?
- ¿Cómo llamo al 600?

### Pasos

1. Ve a **Telefonía → Teléfono del portal → Ver teclado numérico**.
2. Marca una extensión y pulsa **Llamar**. Para la prueba de eco, marca **600** o pulsa **Llamar** en la fila **Prueba de eco**.
3. Habla unos segundos. Si oyes tu propia voz, el audio de ida y vuelta está funcionando.

## Resolver problemas de micrófono o teléfono
<!-- Vista: telefonia -->

### Preguntas frecuentes

- ¿Por qué no puedo llamar?
- ¿Por qué no se escucha mi voz?
- ¿Qué hago si no tengo audio?
- ¿Qué hago si el teléfono no está en línea?
- ¿Cómo doy permiso al micrófono?
- ¿Qué hago si aparece permiso de micrófono denegado?

### Pasos

1. En **Telefonía**, revisa el estado de **Teléfono del portal** y comprueba que estés en una conexión HTTPS.
2. Si se denegó el permiso, habilita el micrófono para el sitio en los permisos del navegador y recarga. Si estás fuera de la red del servidor, confirma la conexión a Tailscale.
3. Intenta la **Prueba de eco** en el **600**. Si el teléfono sigue fuera de línea, el aviso de llamada ofrece **Abrir en Linphone**. Si el problema continúa, informa a soporte del estado que muestra el portal.

## Configurar Linphone
<!-- Vista: telefonia -->

### Preguntas frecuentes

- ¿Cómo configuro Linphone?
- ¿Dónde veo el dominio de Linphone?
- ¿Cómo registro mi extensión en Linphone?
- ¿Qué códec uso en Linphone?

### Pasos

1. Ve a **Telefonía → También con Linphone** y consulta el dominio y tu extensión.
2. Crea la cuenta SIP en Linphone con esa extensión y su contraseña SIP. Usa el dominio y el puerto que muestra el portal para el transporte que elijas.
3. En las preferencias de llamadas, activa **SRTP** y deja **PCMU** habilitado. Comprueba el registro y llama al **600** para probar el audio.

## Llamar al grupo o consultar el buzón
<!-- Vista: telefonia -->

### Preguntas frecuentes

- ¿Cómo llamo al grupo?
- ¿Cuál es el número del grupo de llamada?
- ¿Cómo entro a mi buzón de voz?
- ¿Dónde escucho mis mensajes de voz?
- ¿Qué extensión tiene el buzón?

### Pasos

1. Abre **Telefonía → Directorio**.
2. Para llamar al equipo, pulsa **Llamar** en **Grupo de llamada (610)**.
3. Para escuchar tus mensajes de voz, pulsa **Llamar** en **Consulta de buzón (620)**. Introduce tu extensión y el PIN del buzón cuando se te soliciten.

## Grabar o consultar una llamada
<!-- Vista: telefonia -->

### Preguntas frecuentes

- ¿Cómo grabo una llamada?
- ¿Dónde están las grabaciones de llamadas?
- ¿Cómo veo las llamadas recientes?
- ¿Quién puede escuchar una grabación?

### Pasos

1. Durante una llamada del portal, avisa a los participantes y pulsa **Grabar**. En Linphone, la opción se activa marcando `*3`.
2. En **Telefonía → Grabaciones de llamadas**, busca la grabación. Solo los participantes pueden verla y se elimina automáticamente después de siete días.
3. Consulta **Llamadas recientes** para ver las llamadas gestionadas desde tu navegador.

## Chatear con un compañero
<!-- Vista: chat-video -->

### Preguntas frecuentes

- ¿Cómo envío un mensaje a un compañero?
- ¿Cómo creo un chat?
- ¿Dónde está el chat con mi equipo?
- ¿Cómo escribo a un compañero?
- ¿Cómo abro una conversación de Talk?

### Pasos

1. En el menú lateral, abre **Chat y video**.
2. Elige una conversación en **Conversaciones**. Para empezar una nueva, pulsa **Nuevo chat** y busca a la persona por nombre o apellido.
3. Escribe tu mensaje y pulsa **Enviar** o **Intro**. Para insertar una línea nueva, usa **Mayús + Intro**.

## Crear una videollamada o invitar a alguien
<!-- Vista: chat-video -->

### Preguntas frecuentes

- ¿Cómo creo una videollamada?
- ¿Cómo inicio una reunión?
- ¿Cómo invito a un cliente a una videollamada?
- ¿Cómo comparto el enlace de una reunión?
- ¿Dónde están las salas de reunión de hoy?

### Pasos

1. Abre **Chat y video → Nueva videollamada**.
2. En el recuadro de **Nextcloud Talk**, pulsa **Iniciar llamada** y concede los permisos de cámara y micrófono que necesites.
3. Usa **Copiar enlace** para invitar a otra persona. Puede entrar sin cuenta si tiene acceso de red al servidor.
4. Las salas recientes se muestran en **Salas de reunión creadas hoy**.

## Abrir o editar documentos
<!-- Vista: nube -->

### Preguntas frecuentes

- ¿Dónde están los documentos?
- ¿Cómo abro un archivo?
- ¿Cómo creo un documento?
- ¿Cómo edito un documento con mi equipo?
- ¿Dónde está Collabora?
- ¿Cómo subo un archivo?

### Pasos

1. En el menú lateral, entra en **Documentos**.
2. En **Archivos del Estudio**, abre el archivo. Si su formato admite edición, se abrirá en Collabora.
3. Para crear un documento, hoja de cálculo o presentación, usa **+ Nuevo** en el explorador de archivos. Para subir uno existente, elige la opción de carga del explorador.
4. Si necesitas más espacio, pulsa **Pestaña nueva**.

## Generar, revisar y publicar un acta
<!-- Vista: actas -->

### Preguntas frecuentes

- ¿Cómo genero un acta?
- ¿Cómo reviso y publico un acta?
- ¿Cómo subo el audio de una reunión?
- ¿Dónde publico los acuerdos?
- ¿Cómo genero un acta sin audio?
- ¿Cómo descargo el acta?
- ¿Cómo grabo una reunión para generar un acta?

### Pasos

1. En el menú lateral, abre **Actas de reunión**. Pon un título y adjunta el audio, graba con el micrófono o usa **…o pega el texto de la reunión (sin audio)**. Desde una videollamada también puedes usar **Grabar reunión** en el recuadro de Talk y compartir el audio de esa pestaña si el navegador lo permite.
2. Pulsa **Generar borrador**. Revisa el resumen y los acuerdos contra la fuente. Corrige nombres, fechas y responsables.
3. Marca **Revisé el borrador contra la fuente** y pulsa **Aprobar y publicar en Talk**. También puedes pulsar **Descargar .md** o enviar un borrador pendiente de revisión.

## Revisar servicios, métricas y exportar el CSV
<!-- Vista: operacion -->

### Preguntas frecuentes

- ¿Dónde veo el estado de los servicios?
- ¿Cómo descargo el CSV de servicios?
- ¿Dónde están las metas del SLA?
- ¿Dónde veo el jitter o la pérdida de paquetes?
- ¿Dónde está Grafana?
- ¿Qué significa Sin medición?

### Pasos

1. Abre **Operación y SLA** desde el menú lateral.
2. En **Servicios** pulsa **Actualizar** y, una vez cargada la tabla, **Descargar CSV**.
3. Revisa **Metas del SLA** o abre **Tablero SLA (Grafana)**. **Sin medición** indica que no hay una muestra utilizable para esa meta.

## Interpretar la calidad de voz
<!-- Vista: operacion -->

### Preguntas frecuentes

- ¿Qué significa MOS?
- ¿Qué es el jitter?
- ¿Cuál es la meta de pérdida de paquetes?
- ¿Cómo interpreto los indicadores de calidad de voz?

### Pasos

1. Ve a **Operación y SLA → Metas del SLA**.
2. El **jitter** es la variación del retardo. La meta es **30 ms o menos**. La meta de **pérdida de paquetes** es **1 % o menos**.
3. **MOS estimado** es una puntuación de calidad percibida estimada. La meta es **al menos 4,0**. Consulta la muestra mostrada y distingue el dato observado de la meta.

## Vincular un correo o recuperar el acceso
<!-- Vista: cuenta -->

### Preguntas frecuentes

- ¿Cómo vinculo mi correo?
- ¿Cómo cambio el correo de mi cuenta?
- ¿Cómo recupero mi contraseña?
- ¿Qué hago si olvidé mi contraseña?
- ¿Cómo cambio mi contraseña?

### Pasos

1. Si puedes entrar, abre **Mi perfil**. Pulsa **Vincular o cambiar correo** para revisar tu dirección o **Cambiar contraseña** para abrir la verificación segura en una pestaña.
2. Si olvidaste la contraseña, usa **¿Olvidaste tu contraseña?** cuando aparezca en la pantalla de acceso. El envío del enlace requiere que el servidor de correo esté configurado y que tengas acceso al correo vinculado.
3. Si la opción no aparece o el correo no llega, contacta al administrador de OpenPulse.

## Administrar la verificación en dos pasos
<!-- Vista: cuenta -->

### Preguntas frecuentes

- ¿Cómo activo la verificación en dos pasos?
- ¿Cómo desactivo la verificación en dos pasos?
- ¿Dónde gestiono mi autenticador?
- ¿Cómo configuro el doble factor?
- ¿Dónde administro el 2FA?

### Pasos

1. Ve a **Mi perfil → Administrar autenticadores**. También puedes pulsar **Desactivar verificación en dos pasos** para llegar a la configuración de seguridad.
2. En Keycloak, abre la sección de inicio de sesión. Elige **Configurar aplicación de autenticador** para agregar una o **Eliminar** junto a la aplicación que quieras quitar.
3. Si Keycloak lo pide, vuelve a iniciar sesión y confirma el cambio.

## Elegir IA local o externa
<!-- Vista: asistente -->

### Preguntas frecuentes

- ¿Cómo uso Gemini?
- ¿Cómo activo la IA externa?
- ¿Cómo elijo la IA local?
- ¿Cómo cambio de IA?
- ¿Cuándo se usa la API?
- ¿Cómo responde la guía sin usar la API?

### Pasos

1. En **Asistente IA → Chat**, elige **IA local** o **IA externa** antes de enviar tu mensaje.
2. Si la pregunta coincide con la guía, OpenPulse responde directamente. Para una consulta fuera de la guía, **IA local** usa Ollama cuando el despliegue lo tiene habilitado. **IA externa** usa el proveedor configurado, como Gemini.
3. La selección de IA externa se aplica a un envío. Para pedidos complejos, selecciona esa opción y escribe el contexto necesario. El aviso indica qué mensajes se comparten con el proveedor.

## Contestar o terminar una llamada
<!-- Vista: telefonia -->

### Preguntas frecuentes

- ¿Cómo contesto una llamada?
- ¿Cómo recibo una llamada desde el navegador?
- ¿Cómo cuelgo una llamada?
- ¿Cómo rechazo una llamada entrante?

### Pasos

1. En **Telefonía**, revisa que **Teléfono del portal** muestre **En línea**.
2. Cuando aparezca el aviso de llamada entrante, pulsa **Contestar** o **Rechazar**.
3. Durante la llamada, usa **Colgar** para terminar.

## Usar las funciones durante una llamada
<!-- Vista: telefonia -->

### Preguntas frecuentes

- ¿Cómo silencio mi micrófono durante una llamada?
- ¿Dónde está el teclado DTMF?
- ¿Cómo marco un código durante una llamada?

### Pasos

1. Mientras la llamada esté activa, usa los controles de la barra de llamada.
2. Para silenciarte, usa el control del micrófono. Si necesitas marcar una opción del buzón, abre el teclado de la barra y pulsa el número correspondiente.

## Revisar la presencia del equipo
<!-- Vista: chat-video -->

### Preguntas frecuentes

- ¿Cómo sé quién está conectado?
- ¿Dónde veo la presencia del equipo?
- ¿Cómo pongo No molestar?
- ¿Cómo cambio mi estado de presencia?

### Pasos

1. Abre **Chat y video → Equipo · presencia en vivo** y pulsa **Actualizar** si necesitas una lectura reciente.
2. Para fijar **No molestar** o un mensaje personalizado, abre el menú de tu avatar en Nextcloud.

## Abrir una reunión existente
<!-- Vista: chat-video -->

### Preguntas frecuentes

- ¿Cómo me uno a una videollamada existente?
- ¿Cómo entro a una sala de Talk?
- ¿Cómo abro una reunión en otra pestaña?

### Pasos

1. Abre **Chat y video** y selecciona la conversación o la sala en **Salas de reunión creadas hoy**.
2. En el recuadro de **Nextcloud Talk**, usa el control de llamada disponible. **Pestaña nueva** abre ese mismo recuadro fuera del portal.

## Guardar un acta antes de aprobarla
<!-- Vista: actas -->

### Preguntas frecuentes

- ¿Cómo envío un acta pendiente de revisión?
- ¿Puedo descargar un acta sin publicarla?
- ¿Cómo exporto el acta en Markdown?
- ¿Cómo reviso la transcripción del acta?
- ¿Cómo traduzco un audio al inglés?

### Pasos

1. En **Actas de reunión**, adjunta o graba un audio. En **Procesamiento del audio**, elige **Transcribir en el idioma original** o **Traducir el audio a inglés**. Genera el borrador y revisa el texto en el panel de la fuente. Puedes pulsar **Descargar texto**. Con el modo ligero, completa el resumen y los acuerdos en la plantilla antes de publicar.
2. Pulsa **Descargar .md** para guardar una copia. Para compartirla en Talk como documento por revisar, pulsa **Enviar como borrador (pendiente de revisión)**.

## Encontrar la carpeta principal de documentos
<!-- Vista: nube -->

### Preguntas frecuentes

- ¿Cómo vuelvo a la carpeta principal de documentos?
- ¿Cómo abro el explorador de archivos en otra pestaña?
- ¿Cómo regreso al inicio de Archivos del Estudio?

### Pasos

1. Abre **Documentos** desde el menú lateral.
2. En **Archivos del Estudio**, usa **Inicio** para volver a la carpeta principal o **Pestaña nueva** para ver el explorador en otra pestaña.

## Encontrar conversaciones del asistente
<!-- Vista: asistente -->

### Preguntas frecuentes

- ¿Dónde guardan mis conversaciones del asistente?
- ¿Cómo busco una conversación del asistente?
- ¿Cómo renombro una conversación de IA?
- ¿Cómo fijo una conversación del asistente?
- ¿Cómo empiezo un chat nuevo con la IA?

### Pasos

1. Abre **Asistente IA**. Pulsa **Nueva conversación** para empezar o usa **Buscar conversaciones** para encontrar una anterior. En el celular, abre **Historial**.
2. Selecciona una conversación para ver sus mensajes. Usa los controles de su encabezado para renombrarla, fijarla o eliminarla.

## Resolver problemas de acceso remoto
<!-- Vista: cuenta -->

### Preguntas frecuentes

- ¿Por qué no abre el portal desde el celular?
- ¿Necesito Tailscale para entrar?
- ¿Cómo entro a OpenPulse desde otra red?
- ¿Por qué el enlace del portal se queda cargando?

### Pasos

1. Si usas la dirección privada de Tailscale, abre Tailscale en ese dispositivo y comprueba que esté conectado y autorizado para acceder al servidor.
2. Vuelve a abrir la dirección del portal que te compartieron. Si carga Keycloak, inicia sesión con tu cuenta de OpenPulse.
3. Si sigue cargando, confirma con el administrador que Docker y Tailscale estén activos en el servidor.

## Entender por qué se cerró una sesión
<!-- Vista: cuenta -->

### Preguntas frecuentes

- ¿Por qué se cerró mi sesión de OpenPulse?
- ¿Puedo entrar con dos cuentas en el mismo navegador?
- ¿Cómo cambio de cuenta en OpenPulse?
- ¿Qué hago si mi sesión expiró?

### Pasos

1. Si quieres cambiar de cuenta, abre tu menú de usuario y pulsa **Cerrar sesión** antes de volver a entrar.
2. Cuando se cumple el tiempo máximo configurado por la administración, OpenPulse cierra la sesión. Abre el portal y vuelve a identificarte.
3. Si crees que se suspendió tu cuenta, contacta al administrador.

## Consultar la disponibilidad de los servicios
<!-- Vista: operacion -->

### Preguntas frecuentes

- ¿Cómo veo la disponibilidad histórica?
- ¿Qué diferencia hay entre Grafana y Uptime Kuma?
- ¿Cómo reviso si un servicio está caído?

### Pasos

1. Abre **Operación y SLA** desde el menú lateral.
2. Usa **Tablero SLA (Grafana)** para consultar las métricas del acuerdo de servicio o **Uptime Kuma** para ver el historial de disponibilidad.
3. En **Servicios**, pulsa **Actualizar** para consultar el estado actual.

## Usar el asistente con información segura
<!-- Vista: asistente -->

### Preguntas frecuentes

- ¿Qué es prompt injection?
- ¿Qué es una inyección de instrucciones?
- ¿Qué información puedo enviar a la IA?
- ¿Qué mensajes se envían a Gemini?

### Pasos

1. Una inyección de instrucciones intenta que un modelo trate texto de una consulta, archivo o historial como reglas del sistema. Considera ese contenido como datos para la tarea.
2. Las preguntas frecuentes se resuelven en la guía de OpenPulse. **IA local** puede usar el historial reciente para seguir el hilo. **IA externa** recibe el mensaje actual y, si corresponde, ayuda general del portal.
3. Para pedir un borrador, usa datos de ejemplo o información cuya divulgación esté permitida. Mantén contraseñas, claves y tokens fuera del chat.

## Usar el asistente para llamar o abrir un chat
<!-- Vista: asistente -->

### Preguntas frecuentes

- ¿Cómo llamo a alguien desde el asistente?
- ¿Puedo pedir al asistente que abra el chat de un compañero?

### Pasos

1. En **Asistente IA**, escribe «Llama a Abdón» o «Escribe a Willian». También puedes pulsar los accesos **Llamar a alguien** y **Abrir un chat**.
2. Si hay varias coincidencias, elige a la persona. Confirma para iniciar una llamada. Si elegiste chat, podrás escribir el mensaje en la conversación de Talk.

## Actualizar el perfil o revisar notificaciones
<!-- Vista: cuenta -->

### Preguntas frecuentes

- ¿Cómo cambio mi nombre o mi foto?
- ¿Dónde están mis notificaciones?

### Pasos

1. En **Mi perfil**, edita tus nombres y apellidos y pulsa **Guardar perfil**. Para subir una foto, elige un JPEG, PNG o WebP de hasta 5 MB.
2. Pulsa la campana para revisar avisos de Talk y llamadas perdidas. Puedes abrir un aviso o marcar todos como leídos.


## Filtrar avisos y elegir preferencias
<!-- Vista: notificaciones -->

### Preguntas frecuentes

- ¿Cómo filtro mis notificaciones?
- ¿Cómo dejo de guardar avisos de videollamadas?

### Pasos

1. Abre **Notificaciones** en el menú o pulsa la campana y selecciona **Ver bandeja**.
2. Filtra por tipo o por lectura. Desde un aviso puedes abrir la sección correspondiente, marcarlo leído o devolverlo a **Sin leer**.
3. En **Preferencias de avisos**, elige cuáles se guardan en tu bandeja y pulsa **Guardar preferencias**.


## Contactar a Administración ante una emergencia
<!-- Vista: emergencias -->

### Preguntas frecuentes

- ¿Cómo contacto al administrador en una emergencia?
- ¿Cuál es la extensión del administrador?
- ¿Cómo le escribo al administrador?
- ¿Cómo llamo al admin?

### Pasos

1. Abre **Emergencias** desde el menú lateral.
2. Describe la incidencia en **Mensajes de emergencia** o pulsa **Llamar por una emergencia**. También puedes marcar **1099** desde la telefonía de OpenPulse.
3. Si aparece el aviso de privacidad, la recepción de llamadas y de mensajes está cerrada. Este canal funciona por texto y por voz.
