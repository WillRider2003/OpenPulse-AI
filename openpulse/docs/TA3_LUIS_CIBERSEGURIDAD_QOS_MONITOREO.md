# OpenPulse AI — Memoria del frente de Ciberseguridad, Calidad de Servicio y Monitoreo

**Responsable:** Luis Abdul Paredes Díaz (20227191)
**Curso:** TEL139 — Ingeniería de Redes Unificadas (PUCP) · Tarea Académica 3
**Fechas de implementación y pruebas:** 28 de noviembre de 2026 (laboratorio V305) y 29–30 de noviembre de 2026 (servidor del grupo en la laptop de Luis, accesible por Tailscale)
**Rama en GitHub:** `tester`, integrada en `main` (último commit de este frente: `1979908`)

> **Cómo usar este documento:** cada recuadro `📷 FIGURA` indica la captura que va en ese lugar. Todas están en
> la carpeta del Drive «TA 3 / 4. Abdul» con el nombre `TA3_LP_xx_...png`. Ninguna captura muestra contraseñas,
> archivos `.env`, códigos QR de doble factor ni credenciales SIP.

---

## 1. Alcance de mi frente

Mi responsabilidad en el grupo fue que el servicio de comunicaciones unificadas que ofrecemos al Estudio Contable
Andes sea seguro, que la voz tenga prioridad sobre el resto del tráfico y que el cumplimiento del SLA se pueda
medir en todo momento, sin valores escritos a mano. En concreto me encargué de

| Área | Qué hice |
|---|---|
| Ciberseguridad | Auditoría de puertos antes y después, hacking ético contra la central propia, endurecimiento de la exposición de servicios, fail2ban y nftables para SIP, claves aleatorias, revisión de cabeceras de seguridad del portal y privacidad de las grabaciones |
| Calidad de servicio | Diseño de las clases DiffServ con HTB, experimento A/B medido y verificación con llamadas reales entre dos redes |
| Monitoreo y SLA | Exportador de métricas de seguridad y de voz para Prometheus, tablero de Grafana, 16 monitores en Uptime Kuma y la sección «Operación y SLA» del portal con el cumplimiento de cada meta |
| Despliegue del servidor del grupo | Instalación de la versión final en mi laptop, publicada por Tailscale para que los cinco integrantes la usen desde sus casas y celulares |
| Portal integrado | Teléfono entrante, chat y avisos nativos, documentos dentro del portal, grabación de llamadas con acta y diseño responsive (detalle en `TA3_LUIS_PORTAL_INTEGRADO_Y_SEGURIDAD.md`) |

---

## 2. Punto de partida

En la TA2 propusimos las medidas de seguridad y de QoS, pero varias se quedaron en el papel. Al revisar el
repositorio con Lucía encontramos que los scripts de QoS y de hacking ético imprimían resultados escritos en el
propio código, que Grafana mostraba un MOS fijo de 4,39 aunque no hubiera llamadas y que fail2ban estaba
instalado pero nunca se iniciaba. Además la figura de QoS del informe anterior (60,8 % de pérdida con HTB) se
había medido con una llamada cuyo retorno no llevaba la marca EF, así que no probaba nada.

La decisión del grupo fue reemplazar todo eso por pruebas que **midan de verdad**, aunque algunos números
salieran menos vistosos, y dejar declarado lo que no se pudo resolver.

---

## 3. Seguridad por capas

La plataforma se protege en cinco capas. Cada fila indica la evidencia que la respalda.

| Capa | Medida implementada | Evidencia |
|---|---|---|
| Identidad | Inicio de sesión único con Keycloak (OIDC) y doble factor TOTP para todos los usuarios. El portal habla con Nextcloud Talk usando el token de Keycloak de la propia persona, validado por `user_oidc` con un *audience* exclusivo, sin contraseñas compartidas entre servicios | LP_25 |
| Administración y auditoría | Cuenta de administración separada, sesiones de 480 min como máximo y registro de auditoría con usuario y hora de cada ingreso, ingreso rechazado, llamada y uso del asistente | LP_28, LP_29 |
| Transporte | Todo lo web pasa por Caddy con HTTPS (8443 Nextcloud, 8444 Keycloak, 9443 Collabora, 8445 portal). Señalización SIP por TLS 1.2 en 5061 (ECDHE-RSA-AES256-GCM-SHA384). El teléfono web usa WSS y la voz va cifrada con DTLS-SRTP | LP_04, LP_30 |
| Exposición de servicios | LDAP (389), HTTP y WSS de Asterisk (8088, 8089), Prometheus (9090), el backend del portal (8090), Ollama (11434) y Whisper (9000) escuchan solo en `127.0.0.1`. Los navegadores solo pueden embeber Nextcloud, Keycloak y Collabora desde el portal (`frame-ancestors`) | LP_02, LP_10, LP_23 |
| Perímetro SIP | fail2ban bloquea una IP tras 3 fallos de autenticación durante 1 hora y nftables la descarta. Límite de 30 mensajes SIP por segundo por IP contra inundaciones | LP_07, LP_08, LP_09 |
| Credenciales | Claves SIP, de buzón y de usuarios generadas al azar en cada instalación (`setup.py`), guardadas fuera de Git. La extensión señuelo 9999 vive en un contexto sin salida | LP_24 |
| Privacidad | Cada persona solo ve y descarga las grabaciones de llamadas en las que participó, que se borran a los 7 días. Mientras se graba, ambas partes oyen un pitido cada 15 s y el portal muestra «Grabando la llamada». La IA (Whisper y Ollama) corre dentro del servidor, así que el audio y las actas no salen a internet | LP_30, LP_31 |

> 📷 **FIGURA 1.** `TA3_LP_21_docker-compose-ps-final.png`. Los 15 contenedores de la versión final en ejecución.
> 📷 **FIGURA 2.** `TA3_LP_04_sip-tls-5061.png`. Negociación TLS 1.2 en el puerto SIP 5061.

---

## 4. Hacking ético

### 4.1 Reglas que nos pusimos

Atacamos solo nuestra propia central. Los atacantes fueron contenedores temporales dentro de la red Docker del
proyecto, nunca equipos o redes de la PUCP. La fuerza bruta se hizo contra la **extensión señuelo 9999**, que tiene
una clave débil a propósito y está en un contexto bloqueado, para no tocar los teléfonos reales del equipo. Los
escaneos se hicieron con nmap desde el propio equipo.

### 4.2 Resultados

| Prueba | Antes | Después |
|---|---|---|
| Escaneo TCP de puertos (nmap) | Expuestos 389 (LDAP), 8088 y 8089 (Asterisk sin cifrar), 8090 (backend del portal) y 9090 (Prometheus sin autenticación) | Esos cinco dejan de responder desde la red. La versión de Asterisk solo se ve en 5061 |
| Fuerza bruta SIP con autenticación Digest real | La clave cayó en el **intento 8** con un diccionario corto. Cuenta comprometida | Tras 3 fallos fail2ban bloquea la IP en nftables y desde el intento 4 el servidor ya no responde. El ataque termina sin encontrar la clave |
| Inundación de 300 mensajes OPTIONS | El servidor respondió los 300 | Respondió 10 (la ráfaga permitida) y nftables descartó 290 |

Repetimos el script de seguridad tres veces, en el V305 y dos veces en el servidor del grupo, y el resultado fue
idéntico en las tres (3 intentos fallidos, 1 IP bloqueada, 293 paquetes descartados entre la lista negra y el
límite de tasa). Esos contadores también aparecen en vivo en el portal.

> 📷 **FIGURA 3.** `TA3_LP_02_nmap-tcp-inicial.png` y `TA3_LP_10_nmap-tcp-final.png`, una al lado de la otra.
> 📷 **FIGURA 4.** `TA3_LP_05_fuerza-bruta-sin-defensa.png`. La clave encontrada en el intento 8.
> 📷 **FIGURA 5.** `TA3_LP_09_fail2ban-bloquea.png` y `TA3_LP_07_fail2ban-estado.png`. El bloqueo tras 3 fallos.
> 📷 **FIGURA 6.** `TA3_LP_06_inundacion-options.png` y `TA3_LP_08_nftables-reglas.png`. Los 290 descartes.
> 📷 **FIGURA 6b.** `TA3_LP_33_ollama-expuesto.png` y `TA3_LP_33b_ollama-cerrado.png`. La API de Ollama respondía desde la red con la lista de modelos; después del cambio la conexión se rechaza (código 7).

### 4.3 Hallazgos y su estado

| # | Hallazgo | Riesgo | Estado |
|---|---|---|---|
| 1 | Claves SIP con el patrón `Clave<extensión>!` | Fuerza bruta trivial | **Corregido.** Claves aleatorias por instalación. Solo la señuelo 9999 conserva el patrón |
| 2 | LDAP, Asterisk HTTP/WSS, Prometheus y backend del portal publicados a toda la red | Lectura del directorio y de métricas, acceso sin cifrar | **Corregido.** Solo `127.0.0.1` |
| 3 | El inicio de sesión redirigía a Keycloak por `http://IP:8081` | Usuario y contraseña sin cifrar en ese tramo | **Corregido.** El realm se publica por `https://IP:8444` |
| 4 | fail2ban instalado pero apagado | Ninguna defensa ante fuerza bruta | **Corregido** |
| 5 | Uptime Kuma sin configurar tras instalar | El primero que entra crea la cuenta de administrador | **Corregido** en nuestro servidor. Pendiente automatizarlo en el instalador |
| 6 | Llamadas entrantes al teléfono web que no timbraban | Disponibilidad. Asterisk usaba el ID del contenedor como nombre de host y, si empezaba con un dígito, el navegador descartaba el INVITE en silencio (RFC 3261) | **Corregido** con `hostname: openpulse-pbx` |
| 7 | API de Ollama (11434) y de Whisper (9000) publicadas a toda la red sin autenticación | Cualquiera en la red podía usar el modelo, descargar modelos nuevos o borrarlos | **Corregido** el 30/11 al escribir esta memoria. Solo `127.0.0.1` |
| 8 | Nextcloud (8080), Keycloak (8081) y Collabora (9980) siguen respondiendo por HTTP directo | Saltarse el proxy HTTPS | Riesgo residual. Nextcloud todavía usa esos puertos para hablar con los demás servicios |
| 9 | Grafana (3000) permite ver el tablero sin iniciar sesión | Fuga de información operativa | Residual. Recomendado desactivar el acceso anónimo |
| 10 | nftables con `policy accept` en la cadena de entrada | Solo bloquea lo que está en la lista negra | Residual. Recomendado política de denegar por defecto |
| 11 | En Docker Desktop el tráfico externo llega con la IP de la puerta de enlace de Docker | fail2ban no puede bloquear atacantes externos sin bloquear a todos | Limitación declarada. En Linux con Docker Engine se ve la IP real |
| 12 | SIP por UDP (5070) en texto plano | Un softphone mal configurado expone las claves SRTP en el SDP | Residual. El teléfono web usa WSS; recomendado dejar solo TLS |

---

## 5. Calidad de servicio

### 5.1 Diseño

Usamos DiffServ con una cola HTB de 100 Mbit/s en la salida de Asterisk. Cada clase tiene un caudal garantizado,
un techo y una prioridad, siguiendo el esquema visto en clase.

| Clase | Marca DSCP | Prioridad | Garantizado / techo |
|---|---|---|---|
| Voz | EF (46) | 1 | 10 / 20 Mbit/s |
| Video | AF41 (34) | 2 | 35 / 60 Mbit/s |
| Señalización | CS5 (40) | 2 | 5 / 10 Mbit/s |
| Datos de colaboración | AF21 (18) | 3 | 30 / 80 Mbit/s |
| Mejor esfuerzo | 0 | 4 | 20 / 100 Mbit/s |

> 📷 **FIGURA 7.** `TA3_LP_15_tc-colas-produccion.png`. Las cinco clases HTB activas en producción.

### 5.2 Experimento A/B

Limitamos el enlace a 10 Mbit/s y lo congestionamos con 25 Mbit/s de tráfico de mejor esfuerzo en ráfagas. Al mismo
tiempo enviamos un flujo de voz G.711 de 1000 paquetes (50 por segundo, marca EF) y un receptor independiente
calculó los indicadores con los paquetes que realmente llegaron. El MOS se calcula con el modelo E (ITU-T G.107).
La prueba se corrió dos veces, en hardware distinto.

| Indicador | Meta SLA | V305, 28/11 · sin QoS | V305 · con QoS | Servidor del grupo, 29/11 · sin QoS | Servidor del grupo · con QoS |
|---|---|---|---|---|---|
| Voz recibida | | 998 / 1000 | 1000 / 1000 | 828 / 1000 | 1000 / 1000 |
| Pérdida | ≤ 1 % | 0,2 % | **0,0 %** | 17,2 % | **0,0 %** |
| Retardo promedio | | 68,86 ms | **0,22 ms** | 44,75 ms | **1,01 ms** |
| Retardo p95 | | 109,84 ms | **0,36 ms** | 113,77 ms | **1,85 ms** |
| Jitter (RFC 3550) | ≤ 30 ms | 8,1 ms | **0,05 ms** | 8,74 ms | **0,25 ms** |
| MOS | ≥ 4,0 | 4,31 | **4,40** | 2,62 | **4,40** |

En las dos corridas la voz con QoS llegó completa y prácticamente sin retardo, porque se salta la cola que forma
el tráfico de mejor esfuerzo. Lo que cambió fue el escenario sin QoS. En el V305 la cola única alcanzó a absorber
las ráfagas y la voz apenas perdió paquetes, mientras que en el servidor del grupo la cola desbordó, descartó 6682
paquetes y se llevó el 17,2 % de la voz, con un MOS de 2,62 que ya es una llamada mala. Sin QoS la calidad depende
de cómo coincidan las ráfagas; con QoS no.

Dos detalles más salen de los contadores. El jitter sin QoS cumplía la meta aunque la llamada fuera mala, así que
el jitter solo no basta para juzgar la calidad. Y el tráfico de mejor esfuerzo recibió casi lo mismo en A y en B
(6,57 frente a 6,61 Mbit/s), es decir, la QoS no le quitó capacidad a nadie, solo ordenó la cola.

> 📷 **FIGURA 8.** `TA3_LP_11_qos-escenario-fifo.png` y `TA3_LP_12_qos-escenario-htb.png`.
> 📷 **FIGURA 9.** `TA3_LP_13_qos-resumen.png` (o `TA3_LP_14_qos-reporte.png`).

**Limitación:** es un flujo de voz sintético en un solo sentido, no una llamada completa. Por eso lo
complementamos con llamadas reales (5.3).

### 5.3 Llamadas reales entre redes distintas

Hicimos llamadas desde el teléfono web del portal entre dos integrantes en casas distintas, conectados por
Tailscale y con la voz cifrada. Los valores salen de `pjsip show channelstats` de Asterisk.

| Llamada | Paquetes por sentido | Pérdida | Jitter | RTT |
|---|---|---|---|---|
| 30/11 00:23, celular de Luis | 947 | 0 % | 10–22 ms | 12–22 ms |
| 30/11 03:11, Abdón ↔ Luis | ≈ 1520 | 0 % (2 paquetes en transmisión) | 3–9 ms | 2–16 ms |
| 30/11 18:32, Abdón ↔ Luis | 690 a los 19 s | 0 % | 4–7 ms | 2–13 ms |

Todas usan G.711 (50 paquetes por segundo) y cumplen con holgura las metas de jitter y pérdida. En la tercera
llamada además grabamos la conversación y generamos su acta (sección 7).

> 📷 **FIGURA 10.** `TA3_LP_32_pjsip-contacts.png`. Los dos teléfonos web registrados y las estadísticas de la llamada.
> 📷 **FIGURA 11.** `TA3_LP_20b_channelstats-dos-redes.png`.

---

## 6. Monitoreo y cumplimiento del SLA

### 6.1 Cómo se mide

| Herramienta | Qué hace |
|---|---|
| Exportador propio (`sla_exporter.py`) | Publica para Prometheus el estado de las llamadas (MOS, jitter, pérdida, % de llamadas dentro del SLA, DSCP) y la seguridad (fallos y bloqueos de fail2ban, descartes por regla de nftables). Si una fuente no responde no publica nada, para no inventar valores |
| Prometheus | Guarda las series y calcula la disponibilidad promediando las muestras tomadas |
| Grafana | Tablero «OpenPulse AI – SLA». Sin llamadas activas muestra «Sin llamadas activas» en gris, no un MOS fijo |
| Uptime Kuma | 16 monitores (12 internos y 4 HTTPS a través de Caddy), cada 60 s con 2 reintentos |
| Portal, «Operación y SLA» | Compara cada indicador con su meta y lo marca como Cumple, Cerca del límite o Fuera de meta |

> 📷 **FIGURA 12.** `TA3_LP_17_monitores.png`. Los 16 monitores de Uptime Kuma en verde.
> 📷 **FIGURA 13.** `TA3_LP_19_grafana-corregido.png`. Grafana durante una llamada real.
> 📷 **FIGURA 14.** `TA3_LP_18_portal-sla-llamada-final.png` y `TA3_LP_26_operacion-sla-final.png`.

### 6.2 Metas del SLA y valores medidos

| Indicador | Meta | Medido | Estado |
|---|---|---|---|
| Disponibilidad de cada servicio | ≥ 99,5 % mensual | 10/10 servicios disponibles; 98,5–98,8 % en una ventana de 0,7–1,2 h que incluye la instalación | Cumple en operación (ver 6.3) |
| Tiempo de respuesta web | ≤ 1000 ms | 21–120 ms | Cumple |
| MOS de las llamadas | ≥ 4,0 | 4,31–4,38 | Cumple |
| Jitter | ≤ 30 ms | 3–24 ms | Cumple |
| Pérdida de paquetes | ≤ 1 % | 0–0,08 % | Cumple |
| Llamadas dentro del SLA | ≥ 95 % | 100 % | Cumple |
| Marca de la voz | DSCP EF (46) | EF 46 | Cumple |
| Apertura de documentos | ≤ 5 s | 0,48 s promedio (medido por Lucía) | Cumple |
| Recuperación de un documento (RTO) | ≤ 4 h | 1,1 s (medido por Lucía) | Cumple |

### 6.3 Dos lecturas que hay que interpretar bien

La disponibilidad sale «Fuera de meta» (98,5 %) justo después de instalar porque Nextcloud y Keycloak tardan unos
30–40 s en responder durante el arranque y la ventana medida era de menos de una hora. Esos 40 s en un mes
equivalen a más de 99,9 %. Lo dejamos así en el portal en vez de esconderlo, porque es lo que realmente ocurrió.

Uptime Kuma llegó a mostrar 31 % para Keycloak sin que hubiera caído. Al apagar la laptop durante horas, Uptime
Kuma 1.23 le asignó todo ese tiempo al primer latido después de encender, que salió «Pendiente» mientras Keycloak
arrancaba. Prometheus, que solo promedia las muestras tomadas, daba 99,89 %. En un servidor encendido las 24 horas
esto no ocurre; además recomendamos usar Keycloak en modo producción, que arranca más rápido.

---

## 7. Portal integrado

Además de lo anterior, durante la TA3 desarrollé varias funciones del portal que también tocan seguridad y SLA. El
detalle técnico está en `TA3_LUIS_PORTAL_INTEGRADO_Y_SEGURIDAD.md`.

| Función | Resultado |
|---|---|
| Teléfono web con llamadas entrantes | Se arregló la causa de que no timbraran (hallazgo 6). La barra de llamada muestra jitter y pérdida en vivo |
| Chat y avisos dentro del portal | Mensajes al instante, contador de no leídos y aviso de llamada o videollamada en cualquier sección, usando el token de Keycloak de cada persona |
| Documentos dentro del portal | Collabora abre dentro del portal con HTTPS de punta a punta (se corrigió `ssl.termination` y la URL WOPI) |
| Grabación de llamadas con acta | Se activa desde el portal; el audio pasa por Whisper y Ollama dentro del servidor y el acta exige revisión humana antes de publicarse |
| Diseño responsive y borrar mensajes | Uso completo desde el celular. Cada persona puede borrar sus propios mensajes de las últimas 6 horas |

> 📷 **FIGURA 15.** `TA3_LP_30_grabacion-consentimiento.png`. Llamada cifrada con jitter 4 ms, pérdida 0 % y el aviso de grabación.
> 📷 **FIGURA 16.** `TA3_LP_31c_acta-validacion-citas.png`. Un acuerdo marcado «Revisar · 57 %» porque su cita no lo respalda bien.
> 📷 **FIGURA 17.** `TA3_LP_27_responsive-movil.png`. El chat desde el celular.

Una observación honesta de la prueba de grabación: el validador del acta marca como dudoso lo que la cita no
respalda, pero también dio 100 % a un «acuerdo» que solo era la frase «Si queda», porque la cita existe aunque no
sea una tarea. El validador comprueba que la cita esté en la fuente, no que tenga sentido, y por eso la revisión
humana es obligatoria antes de publicar.

---

## 8. Proceso de desarrollo e incidencias

| Fecha | Evento |
|---|---|
| 28/11, V305 | Primera corrida real de los scripts de QoS y hacking ético con Lucía, en lugar de los valores escritos en el código |
| 29/11 tarde | Instalación en mi laptop, nmap inicial, hacking ético, cierre de puertos y nmap final. Experimento de QoS en hardware distinto |
| 29/11 noche | Exportador de seguridad, sección de SLA en el portal, Grafana con «Sin llamadas activas» y 4 monitores HTTPS en Uptime Kuma |
| 30/11 madrugada | Combinación con el trabajo de Rosell en el monitoreo y reinstalación con la versión final. Encontramos que `setup.py` crea la carpeta de claves con permisos que Docker Desktop no puede montar en Windows |
| 30/11 03:07 | Diagnóstico de las llamadas entrantes que no timbraban (hallazgo 6) |
| 30/11 03:50–05:16 | Chat nativo, avisos, grabación de reuniones y llamadas con acta |
| 30/11 tarde | Collabora dentro del portal. Un merge revirtió el arreglo por error y se restauró con `git revert` |
| 30/11 18:00–18:40 | Capturas finales, responsive y borrado de mensajes. Un error 500 al borrar mensajes se corrigió en el commit `1979908` |

---

## 9. Limitaciones y trabajo futuro

1. Cerrar el HTTP directo de Nextcloud, Keycloak y Collabora (hallazgo 8) haciendo que Nextcloud use los nombres
   internos o HTTPS.
2. Política de denegar por defecto en nftables y desactivar el acceso anónimo de Grafana.
3. Desplegar en Linux con Docker Engine para que fail2ban vea la IP real del atacante.
4. Corregir en `setup.py` los permisos de la carpeta de claves en Windows y crear la cuenta de Uptime Kuma durante
   la instalación.
5. Actualizar la guía de despliegue del V305 con los comandos `init-config` y `bootstrap`.
6. Repetir el experimento de QoS con llamadas en ambos sentidos y con un enlace más lento (2 Mbit/s).
7. Medir la disponibilidad durante un mes completo con el servidor encendido de forma continua.

---

## 10. Comentarios personales

Lo que más me dejó este proyecto es la diferencia entre decir que algo está protegido y comprobarlo. Al principio
teníamos fail2ban instalado y una figura de QoS en el informe, y ninguna de las dos cosas funcionaba como creíamos.
Cuando atacamos nuestra propia central y la clave cayó en el octavo intento entendí por qué el hacking ético es
parte del diseño y no un añadido al final.

También aprendí que una medición sin contexto puede engañar. El jitter cumplía la meta en una llamada que ya era
mala por pérdida, y Uptime Kuma marcaba 31 % para un servicio que nunca cayó. Por eso preferimos mostrar en el
portal los valores reales con sus limitaciones.

Una lección técnica que no esperaba fue que las llamadas no timbraban por algo tan pequeño como un nombre de host
que empezaba con un número. En WebRTC cada capa puede fallar por separado y hay que leer los mensajes uno por uno.

Como recomendación para el curso, sería útil contar con un servidor Linux del laboratorio con IP pública para
probar la seguridad en condiciones reales, sin las limitaciones de Docker Desktop.

---

## 11. Declaración de uso de herramientas de IA

Me apoyé en un asistente de IA de programación para revisar el código, proponer cambios, escribir parte del código y
redactar esta memoria. Todas las pruebas se ejecutaron en nuestro servidor y en el V305, los números reportados son
los que se midieron, y revisé cada cambio antes de subirlo al repositorio.
