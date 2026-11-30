# OpenPulse AI — Video, Chat y Presencia en Tiempo Real (TA3)

**Responsable:** Abdón Alejandro Vallejo Macha (`20233429`) · Video, chat y presencia  
**Curso:** TEL139 — Ingeniería de Redes Unificadas (PUCP) · Tarea Académica 3  
**Repositorio:** `WillRider2003/OpenPulse-AI` (rama `main`)  
**Cliente del caso de estudio:** Estudio Contable Andes & Asociados S.A.C.

> Este documento consolida el diseño, las mejoras en el Portal Unificado, las mediciones reales de SLA y las pruebas de validación del frente de **Video, chat y presencia** para su incorporación directa al Informe Final de la TA3. Todas las cifras reportadas provienen de mediciones cronometradas reales sobre la plataforma en ejecución (sin valores simulados).

---

## 1. Resumen de entregables del frente

| # | Componente / Mejora | Descripción técnica | Evidencia / Ubicación | Estado |
|---|---|---|---|---|
| 1 | Mensajería y videollamadas WebRTC | Nextcloud Talk sobre HTTPS (`:8443`), con travesía NAT mediante `coturn` (TURN/STUN `:3478`, puertos `49160-49200/udp`) | `openpulse/docker-compose.yml`, `caddy/Caddyfile.openpulse` | Implementado y verificado |
| 2 | Presencia en vivo en todo el Portal | Indicador visual (punto de color + etiqueta de estado) en los directorios de **Resumen**, **Telefonía** y **Chat y video**, sincronizado con `user_status` de Nextcloud cada 30 s | `portal/app/main.py` (`/api/presencia`), `portal/app/static/app.js` | Implementado y verificado |
| 3 | Salas de reunión creadas hoy | Endpoint `GET /api/talk/reuniones-hoy` y tarjeta en **Chat y video** con acceso directo a las salas públicas activas del día | `portal/app/main.py`, `portal/app/static/index.html` | Implementado y verificado |
| 4 | Invitación a clientes externos | Botones **Copiar invitación**, **WhatsApp** (`wa.me`) y **Correo** (`mailto:`) al crear o listar una sala (el cliente ingresa desde el navegador sin cuenta) | `portal/app/static/app.js`, `portal/app/static/app.css` | Implementado y verificado |
| 5 | Medición real de SLA (Chat y Presencia) | Script reproducible que cronometra 20 mensajes reales en Talk y 20 cambios reales de presencia entre dos usuarios vía API OCS | `scripts/7_medir_chat_presencia_real.ps1`, `resultados/chat_presencia_2026-11-29_17-44.md` | **CUMPLE SLA** (`p95 = 1.325 s`, `máx = 1.093 s`) |
| 6 | Depuración de datos simulados | Retiro de las cifras no medidas (`TA3_RESUMEN_PARA_INFORME_PDF.md`) y actualización del script maestro `ejecutar_todas_las_pruebas_ta3.ps1` | `scripts/ejecutar_todas_las_pruebas_ta3.ps1` | Completado |

---

## 2. Arquitectura del subsistema de Video, Chat y Presencia

El subsistema integra **Nextcloud Talk (Spreed)**, el servicio de presencia **Nextcloud User Status**, el servidor **coturn (TURN/STUN)** y el **Portal Unificado OpenPulse AI** detrás del proxy inverso **Caddy HTTPS**:

1. **Acceso seguro obligatorio por HTTPS (`:8443` y `:8445`):** los navegadores modernos restringen el acceso a cámara y micrófono (`getUserMedia`) exclusivamente a contextos seguros. Caddy termina TLS con la CA interna de OpenPulse AI y restringe la cabecera `Content-Security-Policy: frame-ancestors` exclusivamente a `'self'` y al origen del portal (`:8445`), permitiendo incrustar Talk dentro del portal sin abrir vulnerabilidades de *clickjacking*.
2. **Travesía NAT con `coturn`:** configurado en `docker-compose.yml` con secreto compartido (`TURN_SECRET`, credenciales efímeras HMAC-SHA1 con TTL de 8 horas emitidas por `/api/sip`), puerto `3478` UDP/TCP, rango de medios explícito `49160-49200/udp` y dirección externa (`--external-ip=${TURN_EXTERNAL_IP:-${HOST_IP}}`), lo que habilita videollamadas y llamadas WebRTC entre redes distintas (por ejemplo, laptop del estudio y celular por datos móviles o enlaces VPN Tailscale).
3. **Autenticación delegada por usuario (Zero Shared Passwords):** para la mensajería integrada en el portal (`portal/app/talk_usuario.py`), el backend presenta el token OIDC de Keycloak del usuario autenticado (`Authorization: Bearer`, validado por `user_oidc --check-bearer=1` en Nextcloud) con renovación automática vía `refresh_token`. Así cada integrante visualiza únicamente sus propias salas y conversaciones.
4. **Separación de funciones respecto a Telefonía IP:** las llamadas de voz corporativas usan Asterisk + JsSIP/Linphone (SIP-TLS/WebRTC + SRTP + marcado DSCP EF), mientras que Nextcloud Talk cubre mensajería persistente, presencia corporativa, salas grupales, compartición de pantalla y videollamadas con clientes externos sin necesidad de instalar software.

---

## 3. Mejoras implementadas en el Portal Unificado

Siguiendo las reglas de diseño del proyecto (uso estricto de las variables y componentes de `app.css`, cero dependencias de CDN externos y diseño adaptable a móvil y modo oscuro), se implementaron tres mejoras clave en la experiencia de usuario:

1. **Presencia en vivo en Resumen y Telefonía:** anteriormente el estado de disponibilidad solo aparecía en la pestaña *Chat y video*. Se extendió `pintarDirectorio()` y `cargarPresencia()` en `portal/app/static/app.js` para mostrar el indicador circular de estado sobre el avatar y la etiqueta textual (*En línea*, *Ausente*, *No molestar*, *En una llamada*, *Desconectado*) también en **Resumen** y **Telefonía**, con refresco automático cada 30 segundos.
2. **Listado de salas de reunión creadas hoy:** se añadió el endpoint `GET /api/talk/reuniones-hoy` en `portal/app/main.py`, que consulta las salas públicas (`type == 3`) vía OCS API (`/ocs/v2.php/apps/spreed/api/v4/room`), excluye la sala fija de actas (`Actas Andes`), filtra las creadas o activas en la fecha actual y las ordena de la más reciente a la más antigua. En la interfaz, la tarjeta *Salas de reunión creadas hoy* se actualiza automáticamente al crear una nueva videollamada.
3. **Compartir enlace de invitado con clientes externos:** tanto en el aviso de creación de sala como en cada fila del listado diario se incorporaron botones de acción rápida:
   - **Copiar invitación:** copia al portapapeles un texto listo para enviar con el nombre de la reunión y el enlace directo.
   - **WhatsApp:** abre `https://wa.me/?text=...` con el mensaje prellenado.
   - **Correo:** abre `mailto:?subject=...&body=...` con asunto y cuerpo listos para enviar al cliente.

---

## 4. Medición real de indicadores del SLA (Chat y Presencia)

Para reemplazar las estimaciones teóricas heredadas de la TA2, se desarrolló el script reproducible [`openpulse/scripts/7_medir_chat_presencia_real.ps1`](../scripts/7_medir_chat_presencia_real.ps1), que cronometra operaciones reales de extremo a extremo contra el contenedor de Nextcloud mediante la API OCS entre dos usuarios reales (`avallejo` como emisor y `wantaurco` como receptor):

- **Prueba de latencia de entrega de chat (20 muestras):** `avallejo` envía un mensaje con identificador único (`POST /ocs/v2.php/apps/spreed/api/v1/chat/{token}`) en la sala `Medicion SLA Chat` (token `rajvrar6`) y, desde el mismo instante, `wantaurco` consulta la sala (`GET .../chat/{token}?lookIntoFuture=0&limit=5`) hasta confirmar la recepción exacta del mensaje.
- **Prueba de propagación de presencia (20 muestras):** `avallejo` alterna su estado entre `dnd`, `away` y `online` (`PUT /ocs/v2.php/apps/user_status/api/v1/user_status/status`) y `wantaurco` consulta `/ocs/v2.php/apps/user_status/api/v1/statuses?limit=100` hasta observar la transición confirmada. Al finalizar, el estado de `avallejo` se restaura a `online`.

### 4.1 Resultados medidos (`resultados/chat_presencia_2026-11-29_17-44.md`)

| Indicador SLA | Umbral objetivo | Mínimo | Promedio | Percentil 95 (p95) | Máximo | Cumplimiento |
|---|---:|---:|---:|---:|---:|---|
| Latencia de entrega de chat (Nextcloud Talk) | ≤ 2.0 s (p95) | 0.774 s | 1.192 s | **1.325 s** | 6.500 s* | **CUMPLE** |
| Propagación de estado de presencia (`user_status`) | ≤ 5.0 s | 0.739 s | 0.848 s | 1.004 s | **1.093 s** | **CUMPLE** |

*\*Nota técnica sobre el valor máximo de chat (`6.500 s`):* corresponde exclusivamente al mensaje #1 (arranque en frío de la sesión PHP-FPM / caché de Talk tras crear/abrir la sala). Los 19 mensajes posteriores oscilaron entre `0.774 s` y `1.325 s`, manteniendo el **percentil 95 en `1.325 s`**, cómodamente por debajo del umbral contractual de `2.0 s`.

En el caso de **presencia**, las 20 transiciones de estado (`dnd` ↔ `away` ↔ `online`) se propagaron entre `0.739 s` y `1.093 s` (máximo casi 5 veces inferior al umbral SLA de `5.0 s`).

---

## 5. Validación interred y pruebas conjuntas

Durante las pruebas conjuntas entre dos equipos en redes distintas conectados mediante VPN **Tailscale** (servidor desplegado por Luis Abdul Paredes en `100.113.58.29` y cliente remoto Abdón Vallejo conectado al portal `https://100.113.58.29:8445`):

1. **Verificación de telefonía WebRTC y presencia desde el portal:** el registro SIP WebRTC del navegador (`w1003` ↔ `w1005`) se estableció sobre `wss://.../ws` con cifrado DTLS-SRTP. Tras corregir el hostname SIP del contenedor Asterisk (`hostname: openpulse-pbx` para cumplir RFC 3261 en JsSIP), la llamada bidireccional de 33 segundos registró **0 % de pérdida de paquetes**, **jitter de 3 a 9 ms**, **RTT de 2 a 16 ms** y **MOS de 4.36** en el portal (4.31 en Grafana), cumpliendo todos los umbrales de voz.
2. **Observación operativa sobre presencia:** se verificó que la presencia corporativa depende de la sesión activa en Nextcloud (`user_status`). Cuando un usuario ingresa únicamente al portal sin haber abierto aún Nextcloud/Talk, su estado figura como *Desconectado* aunque su extensión WebRTC ya se encuentre *En línea* y lista para recibir llamadas; al abrir *Chat y video* o *Documentos* (con SSO de Keycloak), el estado se sincroniza de inmediato.

---

## 6. Capturas recomendadas para insertar en el Informe Final (PDF)

1. **Figura A:** Salida de consola del script `7_medir_chat_presencia_real.ps1` mostrando los resultados `p95 = 1.325 s` (Chat) y `máx = 1.093 s` (Presencia) con veredicto `CUMPLE`.
2. **Figura B:** Portal Unificado (`Resumen` y `Telefonía`) mostrando los puntos de presencia en vivo en el directorio del equipo.
3. **Figura C:** Sección `Chat y video` mostrando el chat nativo, la tarjeta *Salas de reunión creadas hoy* y los botones *Copiar invitación / WhatsApp / Correo*.
4. **Figura D:** Videollamada grupal (3 participantes) con compartición de pantalla y panel de estadísticas WebRTC (`about:webrtc` o `chrome://webrtc-internals`).
5. **Figura E:** Invitado externo ingresando desde un celular (datos móviles) mediante el enlace público de *Nueva videollamada* sin requerir cuenta, validando `coturn`.

---

## 7. Comentario personal (para la sección de conclusiones individuales)

> Desarrollar e integrar el frente de video, chat y presencia en **OpenPulse AI** me permitió comprobar la diferencia real entre tener servicios aislados funcionando en contenedores y entregar una plataforma verdaderamente unificada para un usuario final. En las primeras iteraciones, los integrantes debían saltar entre Nextcloud, Linphone y distintas pestañas, y nuestras métricas de chat y presencia provenían de estimaciones. En esta etapa final priorizamos el rigor técnico y la experiencia de uso: construimos un script reproducible que mide de extremo a extremo la entrega real de mensajes en Nextcloud Talk (`p95 = 1.325 s`) y la propagación de presencia (`máx = 1.093 s`), y llevamos esa información directamente a los directorios del portal junto con el listado de salas del día y los accesos para invitar clientes externos por WhatsApp o correo. Las pruebas interred por VPN con el equipo también nos ayudaron a detectar problemas reales de interoperabilidad —como el comportamiento de HTTPS para cámara/micrófono, la configuración de `coturn` y el formato de hostname SIP en JsSIP— que solo aparecen al probar el sistema como lo usaría una empresa real.
