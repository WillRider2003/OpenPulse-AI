# OpenPulse AI

OpenPulse AI es un portal de comunicaciones para equipos que trabajan desde la oficina y a distancia. Nació como proyecto del curso Ingeniería de Redes Unificadas de la PUCP, con el caso de un estudio contable de 25 personas. El trabajo del estudio sirve para entender el problema. Una llamada puede empezar en el teléfono, seguir en una videoreunión y terminar en un archivo compartido. Si los acuerdos quedan repartidos entre esas herramientas, toca reconstruir después quién se comprometió a hacer qué.

Desde OpenPulse, el equipo inicia sesión, consulta quién está disponible, llama a una extensión, abre una sala y edita documentos. Al terminar una reunión, puede transcribir el audio, revisar el acta y dejar tareas con responsables y fechas. Administración tiene su propio panel para gestionar cuentas, atender incidencias y revisar cómo están funcionando los servicios.

## El día a día en el portal

### Acceso y perfil

Se puede entrar con el correo o el nombre de usuario. Keycloak gestiona la contraseña, la verificación en dos pasos con una aplicación de códigos temporales y el inicio de sesión único con Nextcloud. El portal admite una cuenta activa por perfil del navegador. Al cerrar sesión, hay que volver a autenticarse para acceder a las vistas privadas.

En **Mi perfil** se puede actualizar la foto y, en el caso de los miembros, el nombre que aparece en el directorio. Desde ahí también se accede a los ajustes de contraseña, correo de recuperación y autenticadores. El enlace de recuperación llega al correo asociado si se ha configurado el servicio de envío. La interfaz se adapta a pantallas estrechas y tiene modo claro y oscuro.

### Telefonía IP

En **Telefonía**, se puede llamar desde el directorio o abrir el teclado y marcar una extensión. El teléfono del navegador permite recibir llamadas, silenciar el micrófono y consultar el historial. Las extensiones compatibles también pueden usarse desde Linphone en computadora o celular. La prueba de conexión del portal comprueba permisos de micrófono y cámara, muestra el registro del teléfono web y ofrece una llamada de eco para escuchar el propio audio.

| Extensión | Para qué sirve |
| --- | --- |
| **600** | Probar el sonido con el servicio de eco. |
| **610** | Llamar al grupo configurado en la central. |
| **620** | Consultar el buzón de voz con el PIN de la extensión. |
| **1099** | Contactar a Administración ante una incidencia, si el canal está abierto. |

Las llamadas compatibles se pueden grabar. La central emite un pitido periódico mientras graba. Los participantes pueden consultar la grabación y el sistema la elimina automáticamente al cabo de siete días. El historial del portal recoge las llamadas gestionadas desde el navegador.

### Chat, reuniones y archivos

**Chat y video** reúne las conversaciones de Nextcloud Talk. Se puede buscar a un compañero, abrir un chat directo, crear una sala de reunión o volver a una sala existente. El directorio combina la actividad del portal con los estados de Nextcloud. La vista se actualiza periódicamente para reflejar quién está disponible.

La campana da acceso a una bandeja personal con mensajes sin leer, actividad de videollamadas y llamadas perdidas. Cada miembro puede filtrar los avisos, decidir cuáles se guardan y marcarlos como leídos.

En **Documentos** se abren los archivos de Nextcloud. Collabora permite crear y editar documentos de texto, hojas de cálculo y presentaciones compatibles con otras personas. Los permisos de lectura, edición y acceso a las carpetas se gestionan en Nextcloud.

### Proyectos, acuerdos y comunicados

Cada proyecto reúne a sus integrantes, los enlaces a la sala de Talk y a la carpeta de trabajo, las actas aprobadas y los acuerdos. Solo los integrantes pueden abrir el espacio dentro del portal. Los enlaces siguen sujetos a los permisos de la sala y la carpeta en Nextcloud.

Cuando se aprueba un acta en un proyecto, sus acuerdos aparecen como tareas. El autor del acta puede asignarlas a un integrante y fijar un vencimiento. La persona encargada puede completarlas desde **Mis tareas**. El portal señala los próximos vencimientos y las tareas atrasadas. Si se adjuntó el audio y se encontró la cita, se puede escuchar el tramo que respalda el acuerdo.

Los comunicados de Administración aparecen en **Proyectos y avisos**. Se pueden dirigir a todo el equipo activo o a los integrantes de un proyecto, con la opción de enviarlos también por correo.

## Qué hace la IA

### Asistente del portal

Las preguntas habituales se buscan primero en la guía de OpenPulse. Por ejemplo, «¿Cómo llamo desde el navegador?» lleva a **Telefonía → Directorio** o al teclado numérico. El asistente sugiere preguntas relacionadas y también responde «¿Qué tareas tengo pendientes?» con los acuerdos asignados a la cuenta que pregunta. Estas consultas se atienden dentro del portal, sin llamar a una API externa.

Los miembros pueden buscar un contacto y abrir su chat o confirmar una llamada desde el asistente. En la cuenta administradora, las sugerencias llevan a tareas de gestión, como revisar accesos rechazados, configurar la duración de sesión o restablecer el segundo factor. El historial de conversaciones es personal y permite buscar, renombrar, fijar y eliminar conversaciones.

Si la guía no basta, el usuario puede consultar un modelo **local**, con Ollama cuando está habilitado, o seleccionar un proveedor **externo**, como Gemini, cuando está configurado y Administración lo permite. La opción externa se elige por envío. Envía la consulta actual y puede incluir fragmentos de la guía general. El historial de la conversación y el audio de las actas se quedan en los servicios del proyecto.

El servidor filtra patrones reconocibles de credenciales y de instrucciones que intentan desviar al asistente. Las tareas y guías que muestra cada cuenta dependen de sus permisos. Suspender a alguien, cambiar una política o restablecer el segundo factor sigue siendo una acción del panel de administración.

### Actas a partir de audio o texto

En **Actas de reunión**, se puede grabar desde el navegador, adjuntar un audio o pegar notas. También se puede usar el texto de una conversación de Talk como fuente. Whisper procesa el audio localmente y permite transcribirlo en el idioma original o traducirlo al inglés. Con Ollama habilitado, la transcripción puede convertirse en un borrador con resumen, temas y acuerdos. En el modo ligero, se puede trabajar con Whisper y completar el acta en una plantilla editable.

Antes de aprobarla, alguien del equipo revisa el texto, los responsables y las fechas contra la fuente. Las marcas de tiempo ayudan a volver a la parte del audio que interesa. El acta se puede descargar en Markdown, enviar a Talk como borrador para revisión o aprobar. El acta aprobada se puede publicar en la sala general o guardar en un proyecto para dar seguimiento a sus acuerdos.

## Lo que se gestiona desde Administración

- **Usuarios e invitaciones.** El directorio distingue a los miembros de las invitaciones pendientes. Se puede invitar a una persona o pegar hasta 25 filas con el formato `Nombre | Apellido | Correo`. La vista previa detecta duplicados y propone un usuario del tipo `nombre.apellido`. Si el nombre está ocupado, la propuesta lleva un sufijo. Keycloak genera una contraseña provisional y envía un enlace de activación de 24 horas. La persona verifica su correo, elige su contraseña y configura el autenticador.
- **Acceso de las cuentas.** Administración puede suspender o reactivar usuarios, cerrar sesiones y restablecer el segundo factor para que la persona registre otro autenticador. Las invitaciones pendientes de envío se pueden reintentar y las que aún no se han activado se pueden eliminar.
- **Políticas del portal.** Se puede fijar la duración máxima de una sesión y decidir por separado si los servicios de IA local y externa están disponibles. Las preguntas de la guía se siguen atendiendo desde el portal.
- **Equipos.** Se puede asignar equipo, función y extensión web cuando corresponde. Desde la misma sección se crean proyectos y se publican comunicados segmentados. Las invitaciones se envían desde Keycloak. Los comunicados por correo salen desde el portal por SMTP.
- **Auditoría.** El panel permite filtrar los eventos por fecha, categoría y texto, y exportar el resultado en CSV. Conserva hasta seis meses de eventos, como accesos rechazados, cambios administrativos y variaciones de estado de los servicios.

### Canal de emergencias

La extensión **1099** y la bandeja de **Emergencias** se reservan para incidencias urgentes del equipo. Cuando el canal está abierto, un miembro puede escribir a Administración o llamarla por voz. La cuenta administradora recibe las conversaciones, responde y clasifica cada caso como nuevo, en atención o resuelto. La bandeja registra la primera respuesta.

El modo de privacidad cierra la recepción de mensajes y llamadas dirigidos a Administración. Las conversaciones habituales entre miembros siguen disponibles. La presencia de la cuenta administradora se mantiene privada y el canal prescinde de videollamadas.

## Calidad del servicio y seguridad

**Operación y SLA** muestra las comprobaciones de salud de los servicios, su tiempo de respuesta y gráficos de disponibilidad y latencia. Se puede actualizar la tabla o descargarla en CSV. Prometheus recoge las métricas, Grafana las muestra en tableros y Uptime Kuma consulta la disponibilidad.

Las tarjetas comparan las mediciones disponibles con las metas del proyecto. Para voz, por ejemplo, se busca un *jitter* de hasta 30 ms y una pérdida de paquetes de hasta 1 %. Administración puede consultar también muestras de llamadas WebRTC, con pérdida, variación del retardo y tiempo de ida y vuelta. Una prueba de eco sirve para confirmar que el audio vuelve. El cumplimiento de disponibilidad o calidad del servicio se evalúa con las mediciones del periodo correspondiente.

El acceso web se publica por HTTPS. El teléfono del navegador usa WebRTC y señalización SIP por WSS. Las extensiones compatibles de Linphone pueden usar SIP sobre TLS y audio cifrado con SRTP. Además del cifrado, el portal comprueba los permisos de cada cuenta para el acceso a conversaciones privadas, tareas, actas y acciones administrativas.

## Cómo está montado

| Componente | Función |
| --- | --- |
| **Portal FastAPI y Caddy** | Interfaz de OpenPulse, integración entre servicios y entrada HTTPS. |
| **Keycloak y OpenLDAP** | Inicio de sesión, autenticación y servicios de directorio. |
| **Asterisk y coturn** | Central de telefonía IP y apoyo a la conectividad de los medios entre redes. |
| **Nextcloud, Talk y Collabora** | Archivos, mensajería, reuniones y edición colaborativa. |
| **Whisper, Ollama y proveedor externo opcional** | Transcripción, traducción de audio y respuesta o redacción asistida. |
| **Prometheus, Grafana y Uptime Kuma** | Métricas, tableros y comprobaciones de disponibilidad. |

Docker Compose coordina los servicios y sus volúmenes. La instalación de laboratorio puede compartirse con equipos autorizados de una red privada mediante Tailscale. El alcance de las pruebas de voz y video depende de las redes y dispositivos que se usen durante la demostración.

## Un recorrido para la demostración

Administración invita a una persona, le asigna una extensión y la incorpora a un proyecto. Esa persona entra desde un segundo dispositivo, abre el directorio y prueba el eco. Luego el equipo conversa en Talk, abre un documento compartido y registra un acuerdo. Al final, se aprueba el acta, se asigna el acuerdo con fecha y el nuevo integrante pregunta al asistente qué tareas tiene pendientes. Desde el panel de administración se puede mostrar el estado del servicio y revisar la evidencia de la llamada que se hizo durante la demo.
