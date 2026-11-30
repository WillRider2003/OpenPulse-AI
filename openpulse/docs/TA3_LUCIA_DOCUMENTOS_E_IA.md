# OpenPulse AI — Memoria del frente de Documentos colaborativos e Inteligencia Artificial

**Responsable:** Lucía Leonor Gil Vivanco (20233424)
**Curso:** TEL139 — Ingeniería de Redes Unificadas (PUCP) · Tarea Académica 3
**Fecha de implementación y pruebas:** 28 de noviembre de 2026, laboratorio V305
**Ramas en GitHub:** `mejora/ia-anti-alucinacion` y `mejora/portal-unificado`

> **Cómo usar este documento:** cada recuadro `📷 FIGURA` indica dónde va una captura y qué debe mostrar.
> Los números de las secciones 7 y 8 se midieron en la PC del V305. Antes de entregar, cambia a tu estilo lo que
> haga falta y completa la sección 11 (comentarios personales).

---

## 1. Alcance de mi frente

Me encargué de dos servicios de la solución de comunicaciones unificadas:

1. **Edición compartida de documentos** con Nextcloud y Collabora Online.
2. **Asistente de inteligencia artificial local** (reto optativo del curso). Tiene dos funciones:
   - generar **actas de reunión** a partir del audio, con revisión humana obligatoria, y
   - un **asistente conversacional** para el personal del Estudio.

Además desarrollé el **portal unificado OpenPulse**. Responde a la observación de los JPs en la
pre-presentación: en vez de saltar entre Nextcloud, Linphone y la consola, todos los servicios quedan
en un solo lugar y con el mismo inicio de sesión. Incluye un **teléfono dentro del navegador (WebRTC)**
para llamar sin abrir otra aplicación.

Como aporte transversal al equipo, reemplacé las pruebas de QoS y de hacking ético que imprimían
valores predefinidos por **pruebas con medición real** (sección 8).

---

## 2. Punto de partida y observaciones recibidas

En la pre-presentación (Lab 7) el flujo de IA funcionaba, pero tenía limitaciones que revisamos a fondo
antes de la entrega final:

| Aspecto | Situación inicial | Problema |
|---|---|---|
| Transcripción (Whisper) | Modelo `tiny`, `beam_size=1`, sin filtro de silencios | Errores en nombres y términos ("Coyabora" por *Collabora*, "videoyamada" por *videollamada*) y riesgo de frases inventadas en los silencios |
| Modelo de lenguaje | `qwen2.5:0.5b` con un prompt libre | Un modelo muy pequeño "rellena" datos (responsables, fechas) que nadie dijo |
| Formato de salida | Texto libre | No se podía verificar automáticamente lo que generaba el modelo |
| Publicación | El script copiaba el acta a las carpetas de **todos** los usuarios | Se publicaba sin revisión humana, en contra de nuestro propio diseño |
| Uso | Solo por comandos de PowerShell | Poco práctico para un usuario de la MYPE |
| Integración | Nextcloud para documentos, Linphone para llamar, la consola para la IA | Los JPs pidieron **unificar** |

**Observaciones de los JPs:**
1. Unificar los servicios en un solo lugar.
2. Hacer más directo el envío del acta.
3. Evitar que la IA invente información.

---

## 3. Diagnóstico del hardware del laboratorio

Con 8 GB de RAM (mi laptop) solo cabía un modelo muy pequeño, y uno mayor (`phi3.5`) terminaba con
`signal: killed`. En la PC del V305 medí:

| Recurso | Valor medido |
|---|---|
| RAM física | 16 GB |
| Núcleos lógicos | 28 |
| GPU NVIDIA | No disponible (inferencia en CPU) |
| RAM que Docker podía usar (límite por defecto de WSL 2) | 7,6 GB |
| RAM usada por los 14 contenedores en reposo | ≈ 2 GB |

Docker Desktop limita WSL 2 a la mitad de la RAM. Subí ese límite a **12 GB** con el archivo
`%USERPROFILE%\.wslconfig`:

```ini
[wsl2]
memory=12GB
swap=4GB
```

Después del cambio Docker reportó 11,7 GB disponibles, suficiente para el modelo de 7 000 millones de
parámetros (≈ 5,5 GB), Whisper `small` (≈ 1 GB) y el resto de la plataforma.

> 📷 **FIGURA 1.** Salida de `docker stats` mostrando el consumo de memoria de cada contenedor
> y `docker info` con el nuevo límite (≈ 12 GB).

---

## 4. Valor agregado en inteligencia artificial

### 4.1 Transcripción más fiel (Whisper)

| Parámetro | Antes | Ahora | Por qué |
|---|---|---|---|
| Modelo | `tiny` | `small` | Mucho más preciso en español y aún rápido en CPU |
| `beam_size` | 1 | 5 | Explora varias hipótesis antes de elegir el texto |
| `vad_filter` | No | Sí | Descarta silencios y ruido, donde Whisper suele "inventar" frases |
| `condition_on_previous_text` | Sí (por defecto) | No | Evita repeticiones arrastradas de un segmento al siguiente |
| `temperature` | Variable | 0 | Transcripción determinista y reproducible |
| Vocabulario del dominio (`initial_prompt`) | No | Sí | Nombres del equipo y términos como *Collabora Online*, *videollamada*, *SUNAT*, *Junta de Socios* |
| Segmentos sin voz | Se incluían | Se descartan (`no_speech_prob > 0,6`) | Menos texto basura |

**Resultado verificable:** tras agregar el vocabulario, el mismo audio pasó de "Coyabora" y
"videoyamada" a **"Collabora Online"** y **"videollamada"**.

> 📷 **FIGURA 2.** Comparación de la transcripción del mismo audio antes y después del
> vocabulario del dominio (puede ser el mensaje antiguo de la sala de Talk junto al nuevo).

### 4.2 Un modelo de lenguaje más capaz y con licencia libre verificada

Pasamos de `qwen2.5:0.5b` a **`qwen2.5:7b`**. Antes de elegirlo revisamos la licencia de cada
tamaño, porque en la TA1 el profesor remarcó que la licencia de lo que se instala también importa:

| Modelo | Licencia | ¿Lo usamos? |
|---|---|---|
| `qwen2.5:0.5b`, `1.5b`, **`7b`**, `14b` | Apache-2.0 (libre, aprobada por la OSI) | Sí: `7b` en 16 GB; `1.5b` como plan B en 8 GB |
| `qwen2.5:3b` | *Qwen Research License* (no libre) | **No**: rompería el compromiso de software libre del SLA |
| Llama 3.x, Gemma | Licencias propias con restricciones | No |

Este hallazgo muestra que el control de licencias del SLA (cláusula 3.10) se aplicó también a los
modelos de IA, no solo a las imágenes de Docker.

### 4.3 Salida estructurada: el modelo no puede "salirse" del formato

En vez de pedir texto libre, el modelo responde con un **JSON que debe cumplir un esquema
obligatorio**. Ollama (≥ 0.5) lo impone en el momento de generar:

```json
{
  "resumen": "…",
  "temas": ["…"],
  "acuerdos": [
    { "accion": "…", "responsable": "…", "fecha": "…", "cita": "…" }
  ]
}
```

Reglas del sistema que recibe el modelo:
- Su **única fuente** es la transcripción.
- Si un dato no aparece, escribe exactamente **"No mencionado"**. Nunca lo inventa.
- Solo registra acuerdos dichos explícitamente; los que son de todo el equipo van como **"Todos"**.
- Cada acuerdo incluye la **cita literal** del fragmento que lo respalda.
- Parámetros deterministas: `temperature = 0`, `seed = 42`.

En la prueba real, el modelo escribió **"No mencionado"** en la fecha del acuerdo de Rosell Pretel
en lugar de inventar una, exactamente como se esperaba.

### 4.4 Verificación automática de cada acuerdo (anti-alucinación)

Este es el principal aporte técnico. **No confiamos ciegamente en el modelo: comprobamos lo que dice.**
Para cada acuerdo, el sistema busca su cita dentro de la transcripción:

1. **Normaliza** ambos textos: minúsculas, sin tildes ni signos.
2. Si la cita aparece completa, el respaldo es **100 %**.
3. Si no, la compara con todas las ventanas de palabras del mismo largo dentro de la transcripción
   (`difflib.SequenceMatcher`) y se queda con la **mayor similitud**.
4. Con **80 % o más**, el acuerdo queda **Respaldado**. Por debajo, se marca **REVISAR** para el
   revisor humano.

| Caso de prueba | Respaldo | Resultado |
|---|---|---|
| Cita idéntica a la transcripción | 100 % | Respaldado |
| Cita con un error menor de transcripción ("Rosel" en vez de "Rosell") | 98 % | Respaldado |
| Acuerdo inventado ("Abdon comprará servidores nuevos") | 40–44 % | **REVISAR** |

Así, aunque el modelo alucine un acuerdo, este **no pasa desapercibido**: queda resaltado en amarillo
y la persona revisora lo corrige o lo elimina.

> 📷 **FIGURA 3.** Borrador en el portal con los acuerdos y sus marcas "Respaldado · 100 %".
> Si puedes, agrega un acuerdo inventado con "Agregar acuerdo" para mostrar la marca **REVISAR**.

### 4.5 La persona tiene la última palabra (*human-in-the-loop*)

El diseño **"la IA genera → una persona revisa → se publica"** pasó de ser una recomendación a
**cumplirse en el código**:

- El botón **Aprobar y publicar en Talk** solo se habilita si la persona marca *"Revisé el borrador
  contra el audio"*.
- **El servidor también lo exige.** Si alguien intenta aprobar sin esa confirmación (por ejemplo,
  llamando a la API directamente), responde con un error. No basta con desactivar el botón.
- El acta publicada lleva **el nombre de quien la aprobó**, obtenido del inicio de sesión con Keycloak.
  Queda trazabilidad de la responsabilidad.
- Hay una segunda opción, **"Enviar como borrador"**, que publica el texto marcado como
  *BORRADOR (pendiente de revisión)* y con las marcas de verificación. Responde a la observación de
  hacer el envío "más directo" sin sacrificar la revisión.
- Las marcas de respaldo **se recalculan al publicar**, por si el revisor editó una cita.

### 4.6 Herramientas para revisar rápido

Revisar un acta contra un audio de una hora sería lento. El portal lo facilita:
- La transcripción aparece **con marcas de tiempo** al lado del borrador.
- Al pulsar la marca de un acuerdo, el portal **resalta el fragmento** de la transcripción y
  **reproduce el audio desde ese segundo**.
- Todos los campos son **editables**, y se pueden **agregar o eliminar** acuerdos.
- El acta se puede **descargar en Markdown** con la transcripción completa como anexo.

> 📷 **FIGURA 4.** Vista de revisión: borrador editable a la izquierda, transcripción y reproductor
> de audio a la derecha, con un fragmento resaltado.

### 4.7 Asistente conversacional

Además de las actas, la IA funciona como **asistente del personal**: un chat con respuestas que
aparecen mientras se generan (*streaming*), dentro del portal y con el mismo inicio de sesión.

- Conoce el **contexto de la plataforma**: directorio de extensiones, cómo configurar Linphone,
  dónde se publican las actas.
- Ayuda a **redactar** correos, documentos y resúmenes.
- Tiene instrucciones explícitas para **no inventar** datos de clientes, montos ni normas, y para
  decir con honestidad cuando no sabe algo. En temas tributarios orienta y recomienda verificar con
  la normativa vigente de SUNAT.
- Mantiene el historial de la conversación (últimos 16 mensajes) para responder en contexto.

> 📷 **FIGURA 5.** Pestaña *Asistente IA → Chat* respondiendo "¿Cuál es la extensión de Rosell?"
> y un pedido de redacción de correo.

### 4.8 Privacidad por diseño

Todo el procesamiento de IA ocurre **en el servidor del Estudio**: el audio, la transcripción y el
acta **nunca salen a internet**. Para un estudio contable que maneja información tributaria de unas
120 empresas, este es el argumento central frente a servicios en la nube (Ley N.° 29733 de
Protección de Datos Personales).

---

## 5. Portal unificado OpenPulse

### 5.1 Qué integra

| Sección | Qué ofrece |
|---|---|
| **Resumen** | Directorio del equipo con botón **Llamar** (llama desde el propio portal), accesos a cada herramienta y estado de los servicios en vivo |
| **Telefonía** | **Teléfono en el navegador** (llamar y contestar desde el portal), directorio 1001–1005, prueba de eco 600 y datos de Linphone |
| **Chat y video** | Accesos a Nextcloud Talk (mensajería, videollamadas, presencia) y a la sala de actas |
| **Nube privada** | Archivos y edición compartida con Collabora Online |
| **Asistente IA** | Chat con la IA local y flujo de actas de reunión |
| **Operación y SLA** | Comprobación en vivo de 10 servicios con su tiempo de respuesta, metas del SLA y accesos a Grafana, Uptime Kuma y Prometheus |

La unificación funciona en los dos sentidos. Nextcloud ahora lleva **el nombre, el color y el logo
de OpenPulse AI** (app *Theming*) y tiene un botón **Portal OpenPulse** en su barra superior
(app *External sites*). Las actas aprobadas aparecen en la pantalla de inicio de Nextcloud, en
*Menciones en Talk*.

> 📷 **FIGURA 6.** Pantalla *Resumen* del portal con el directorio y el estado de los servicios.
> 📷 **FIGURA 7.** Nextcloud con la identidad visual de OpenPulse AI (logo, color y botón del portal).

### 5.2 Inicio de sesión único

El portal usa **el mismo Keycloak que Nextcloud** (OpenID Connect con doble factor TOTP). Se
registró como **cliente público con PKCE**, el mecanismo recomendado para este tipo de aplicaciones:
no necesita guardar un secreto y protege el intercambio del código de autorización.

> 📷 **FIGURA 8.** Pantalla de acceso del portal ("Conecta tu cuenta") y el usuario ya
> identificado (Lucía Gil) en la esquina superior.

### 5.3 Arquitectura

```
Navegador ──► Caddy :8445 (HTTPS, CA interna) ─┬─► portal :8000 (FastAPI)
                                                │      ├── Keycloak   (OIDC + PKCE + TOTP)
                                                │      ├── Whisper    :9000  voz → texto
                                                │      ├── Ollama     :11434 actas y chat (qwen2.5:7b)
                                                │      └── Nextcloud  API OCS → sala de Talk "Actas Andes"
                                                └─► /ws ─► Asterisk :8088 (SIP sobre WebSocket)
Navegador ◄══ audio DTLS-SRTP ══► coturn :3478 (TURN) ◄══► Asterisk (RTP 10000-10100)
```

- El portal es un contenedor más dentro de `docker-compose.yml` y se despliega con el mismo `setup.ps1`.
- El acceso **HTTPS (:8445)** es necesario para grabar audio desde el navegador: los navegadores solo
  permiten usar el micrófono en conexiones seguras.
- Las actas se publican con una **cuenta de servicio** de Nextcloud (`asistente`), creada por el
  setup. Así nadie tiene que entregar su contraseña personal al portal.
- La lógica de actas (`portal/app/acta_core.py`) **se comparte** entre el portal web y el script
  de consola. Los dos aplican exactamente las mismas reglas de verificación.

> 📷 **FIGURA 9.** (Opcional) Diagrama de arquitectura del portal, redibujado a partir del esquema anterior.

### 5.4 Recorrido completo del acta

1. **La IA genera:** se sube o graba el audio y se pulsa *Generar borrador*.
2. **Una persona revisa:** se comparan los acuerdos con la transcripción y el audio, se corrigen y se
   marca la casilla de revisión.
3. **Se publica:** *Aprobar y publicar en Talk*. El acta aparece en la sala **Actas Andes**, visible
   para todo el grupo `openpulse`, firmada por el *Asistente OpenPulse* e indicando quién la aprobó.

> 📷 **FIGURA 10.** Sala *Actas Andes* en Talk con el acta aprobada: "Revisada y aprobada por
> Lucia Gil (lucia.gil)…", el resumen, los temas y los acuerdos con sus citas.

### 5.5 Teléfono dentro del portal (WebRTC)

Antes, el botón *Llamar* solo abría Linphone. Ahora **cada persona tiene un teléfono en el navegador**:
llama y contesta desde el portal, con el mismo inicio de sesión.

| Aspecto | Cómo se resolvió |
|---|---|
| Señalización | SIP sobre WebSocket seguro (WSS) con JsSIP 3.10.1 (MIT). Caddy enruta `https://IP:8445/ws` hacia Asterisk, así se reutiliza el mismo certificado del portal |
| Audio | **DTLS-SRTP** (cifrado obligatorio en WebRTC), a través de **coturn**, el mismo servidor TURN que usa Talk. No hubo que abrir puertos nuevos |
| Extensiones | Cada persona tiene una extensión web (`w1004` para Lucía). **Al llamar al 1004 suenan a la vez Linphone y el portal**, y se contesta donde se prefiera |
| Claves | Las claves de las extensiones web no se escriben en el repositorio: `setup.ps1` las deriva de un secreto del `.env` (HMAC-SHA256) y el portal calcula la misma solo para el usuario que inició sesión |
| TURN | Credenciales temporales (8 h) generadas por el portal, el mecanismo estándar de coturn |
| QoS | La voz del portal también sale marcada **DSCP EF (46)** desde Asterisk |
| Interfaz | Panel flotante con Contestar, Rechazar, Silenciar, Colgar, contador de duración y timbre |

Requisito: entrar por **HTTPS** (`:8445`). Los navegadores solo permiten usar el micrófono en
conexiones seguras; si se entra por HTTP, el portal lo explica y muestra el enlace correcto.

**Prueba en el entorno de desarrollo** (Asterisk 20.6, la misma versión del V305): llamada al eco 600
con 252 paquetes de audio en cada sentido, 0 % de pérdida, DTLS conectado y audio retransmitido por
TURN. También se probó una llamada entrante contestada desde el portal.

> 📷 **FIGURA 14.** Página *Telefonía* con el indicador **"En línea · ext. 1004"** y el panel
> *"En llamada · cifrada"* durante una llamada al 600.
> 📷 **FIGURA 15.** Salida de `pjsip show channelstats` durante esa llamada (paquetes, pérdida y
> jitter medidos por Asterisk).

---

## 6. Edición compartida de documentos (Collabora Online)

- Nextcloud se conecta con Collabora Online (WOPI) en `http://IP:9980`, con la URL de retorno
  (*callback*) fijada en `http://IP:8080`.
- La conexión se verifica con
  `occ richdocuments:activate-config`: debe mostrar *"Detected WOPI server: Collabora Online
  Development Edition 24.04.8.2"*.
- Para que Collabora abra los documentos, siempre se entra con la IP del servidor, nunca con `localhost`.

### 6.1 Tiempo de apertura de documentos (medido)

Se midió desde el clic en el nombre del archivo hasta que Collabora avisa a la página que el documento
terminó de cargar (mensaje `App_LoadingStatus: Document_Loaded`), con un medidor en la consola del
navegador. Documento `Prueba.odt`, 14 aperturas seguidas en la PC del V305 (28/11/2026):

| Indicador | Meta SLA | Medido |
|---|---|---|
| Apertura promedio | ≤ 5 s | **0,48 s** |
| Mediana | — | 0,46 s |
| Peor apertura (máximo) | ≤ 5 s | **0,62 s** (la primera, con Collabora recién usado) |
| Mejor apertura | — | 0,44 s |

Salvo la primera, son aperturas con Collabora ya en uso; una apertura "en frío" tras reiniciar
Collabora sería más lenta y puede medirse aparte.

> 📷 **FIGURA 11b (LG_04).** Consola con las 14 mediciones (`console.table(window.__tiempos)`).

### 6.2 Edición simultánea

Dos usuarios (`lgil` y `wantaurco`) editaron a la vez el mismo documento compartido con el
grupo `openpulse`: cada uno ve el cursor del otro con su nombre y los cambios aparecen al instante.

### 6.3 Copia de seguridad y restauración (RPO y RTO medidos)

El script `scripts/6_respaldo_restauracion_real.ps1` reproduce un incidente real sobre un documento:
crea la versión 1, hace la copia de seguridad (archivos con `tar` + base de datos con `pg_dump`),
guarda una versión 2, borra el documento y lo restaura desde la copia, comprobando por WebDAV y con
huella SHA-256 que vuelve exactamente la versión respaldada.

| Indicador | Meta SLA | Medido (28/11/2026) |
|---|---|---|
| Duración de la copia (archivos + base de datos) | — | 0,75 s |
| **RTO**: hasta que el documento vuelve a estar disponible | ≤ 4 h | **1,1 s** |
| Integridad (SHA-256 restaurado = versión de la copia) | — | **Correcta** |
| Trabajo perdido | RPO ≤ 24 h | Se perdió la versión 2, hecha 9 s después de la copia |

**Lectura:** el RTO medido es el de **un documento**; restaurar el servidor completo toma más tiempo
y debe medirse aparte. El RPO real lo fija la frecuencia de las copias: con copias diarias, lo
máximo que se pierde es lo trabajado en las últimas 24 h, tal como se perdió la versión 2 en la prueba.

> 📷 **FIGURA 11c (LG_06 / LG_07).** Resumen del script 6: copia, incidente (HTTP 404), restauración
> (HTTP 200), integridad y RTO.

> 📷 **FIGURA 11.** Un documento abierto a la vez desde dos o tres PCs del laboratorio, con los
> cursores de cada persona editando en tiempo real.
> 📷 **FIGURA 12.** Salida de `occ richdocuments:activate-config` con todas las verificaciones en ✓.

---

## 7. Resultados medidos en el V305

Audio de prueba: `scripts/audio_prueba_reunion.wav`, una reunión simulada de 27 s con tres acuerdos.

| Indicador | Resultado |
|---|---|
| Duración del audio | 27,09 s |
| Tiempo de transcripción (Whisper `small`, CPU) | 4,63 – 5,01 s (≈ 5,5 veces más rápido que tiempo real) |
| Idioma detectado | Español, 100 % de confianza |
| Redacción del acta (`qwen2.5:7b`, primera ejecución, modelo cargándose) | 95,9 – 101,7 s |
| Redacción del acta (modelo ya cargado en memoria) | 58,3 s |
| Acuerdos con respaldo verificado | **3 de 3 (100 %)** |
| Datos inventados por el modelo | 0 (escribió "No mencionado" donde no había fecha) |
| Términos corregidos por el vocabulario del dominio | "Collabora Online" y "videollamada" bien escritos |
| Publicación en Talk | Correcta, con nombre del revisor y fecha |
| Apertura de documentos en Collabora (14 mediciones) | promedio 0,48 s, máximo 0,62 s (meta ≤ 5 s) |
| RTO de un documento (copia + restauración real) | 1,1 s (meta ≤ 4 h), integridad verificada con SHA-256 |

> 📷 **FIGURA 13.** Salida del script `3_ia_whisper_ollama_acta.py` con los tiempos y la línea
> *"Verificacion de citas: 3/3 acuerdos respaldados por la transcripcion"*.

**Lectura de los resultados:** la transcripción es casi instantánea. El cuello de botella es la
redacción con el modelo de 7B en CPU, porque la PC no tiene GPU. Elegimos priorizar la **calidad**
sobre la velocidad: un acta en un minuto es aceptable para una reunión, y un acta con datos
inventados no lo es. Para la demostración conviene "calentar" el modelo generando un acta unos
minutos antes, para que quede cargado en memoria (se mantiene 30 minutos, `OLLAMA_KEEP_ALIVE`).

---

## 8. Pruebas de QoS y ciberseguridad con medición real (aporte transversal)

Al revisar el repositorio encontré que los scripts de QoS y de hacking ético **imprimían resultados
escritos en el propio script**: pérdida, jitter, MOS, una IP "atacante" agregada a mano y una alerta de
Wazuh que no existía. Además, Grafana mostraba un **MOS fijo de 4,39** aunque no hubiera llamadas, y
fail2ban estaba instalado pero **nunca se iniciaba**. Con el equipo los reemplazamos por pruebas que
**miden de verdad**. Ambas se ejecutaron en la PC del V305 el 28/11/2026.

### 8.1 Experimento A/B de QoS

Se limitó la salida de Asterisk a 10 Mbit/s y se congestionó con 25 Mbit/s de tráfico de mejor
esfuerzo en ráfagas. Al mismo tiempo se envió un flujo de voz G.711 (50 paquetes/s, DSCP EF 46) durante
20 s. Un receptor independiente calculó los indicadores a partir de los paquetes que realmente recibió.

| Indicador | Meta SLA | A - Sin QoS (FIFO) | B - Con QoS (HTB + EF) |
|---|---|---|---|
| Paquetes de voz recibidos | — | 998 / 1000 | 1000 / 1000 |
| Pérdida | ≤ 1 % | 0,2 % | **0,0 %** |
| Retardo promedio | — | 68,86 ms | **0,22 ms** |
| Retardo p95 / máximo | — | 109,84 / 112,27 ms | **0,36 / 1,33 ms** |
| Jitter (RFC 3550) | ≤ 30 ms | 8,1 ms | **0,05 ms** |
| Factor R | — | 88,9 | **92,7** |
| MOS (ITU-T G.107) | ≥ 4,0 | 4,31 | **4,40** |

**Lectura:** con la QoS, la voz **se salta la cola** que forma el tráfico de mejor esfuerzo: el retardo
y el jitter bajan unas 300 veces y la pérdida llega a cero. En este escenario (enlace de 10 Mbit/s)
ambos casos cumplen el SLA; la QoS da margen frente a enlaces más lentos o más cargados.
*(Si se ejecutó también con `-CuelloMbps 2`, agregar aquí esa tabla.)*

> 📷 **FIGURA 16.** Resumen final del script `4_qos_experimento_real.ps1` (o el reporte
> `resultados\qos_ab_*.md`) y los contadores de `tc -s class`.

### 8.2 Hacking ético con ataques reales

Los atacantes fueron **contenedores temporales dentro de la red Docker del proyecto**, contra la
**central propia** y nunca contra la red de la PUCP. Se atacó una **extensión señuelo (9999)** con el
mismo patrón de clave que las reales, ubicada en un contexto bloqueado, para no afectar los teléfonos
del equipo.

| Prueba | Antes (sin defensa) | Después (con defensa) |
|---|---|---|
| Fuerza bruta SIP (autenticación Digest real) | Clave encontrada en el intento 8 → **cuenta comprometida** | 3 fallos → **fail2ban bloquea la IP** en nftables; el ataque se detiene sin encontrar la clave |
| Inundación de 300 mensajes OPTIONS | 300 respuestas del servidor | **10** respuestas; nftables descartó el resto (límite de 30 mensajes/s **por IP**) |

**Hallazgo:** las claves SIP del proyecto siguen el patrón `Clave<extensión>!` y un diccionario corto
las encuentra. **Recomendación:** claves aleatorias largas por extensión, además de fail2ban y el
límite de tasa.

**Limitación declarada:** en Docker Desktop, las conexiones desde la LAN pueden llegar a Asterisk con
la IP de la puerta de enlace de Docker. fail2ban la excluye para no bloquear a todos los teléfonos.
Bloquea a atacantes dentro de la red Docker, como en la prueba; en un servidor Linux de producción
vería la IP real.

> 📷 **FIGURA 17.** Resumen final de `5_seguridad_hacking_etico_real.ps1`: el ataque "antes" con
> `200 OK` (cuenta comprometida) y el "después" con *"el ataque fue BLOQUEADO"*.
> 📷 **FIGURA 18.** Evidencia de la defensa: `fail2ban-client status asterisk` con la IP bloqueada
> y el contador de la regla anti-inundación de nftables.

---

## 9. Proceso de desarrollo e incidencias resueltas

| Incidencia | Causa | Solución |
|---|---|---|
| `Copy-Item` no se reconoce | Se estaba usando `cmd`, no PowerShell | Abrir PowerShell (`powershell`) antes de los comandos |
| El modelo 7B no cabía en memoria | Límite por defecto de WSL 2 (mitad de la RAM) | `.wslconfig` con `memory=12GB` y `wsl --shutdown` |
| `RemoteDisconnected` al transcribir | Whisper aún descargaba el modelo `small` | Esperar a `GET /health` → `"model": "small"` |
| La descarga de `qwen2.5:7b` se cortó al 21 % | Interrupción de la descarga | Repetir `ollama pull`, que retoma donde quedó |
| `git push` rechazado (403) | La PC del laboratorio tenía guardadas las credenciales de GitHub de **otra persona** | Borrarlas con `git credential reject` e iniciar sesión con la cuenta propia (y borrarlas al terminar) |
| Keycloak, Nextcloud y Collabora no abrían desde el navegador (`ERR_EMPTY_RESPONSE`), aunque funcionaban dentro de Docker | Tras reiniciar WSL, las redirecciones de puertos de los contenedores antiguos quedaron rotas | `docker compose --profile ia up -d --force-recreate` y volver a aplicar QoS |
| Collabora quedó con callback "autodetectado" | Se ejecutó `activate-config` sin parámetros | Fijar `--wopi-url` y `--callback-url` explícitamente |
| `Invalid config key` en el theming | Nextcloud 29 no reconoce `primary_color` | El setup usa `color` como alternativa automática |
| Texto cortado en la tabla de acuerdos | Columnas demasiado estrechas | Rediseño: cada acuerdo es una tarjeta editable |
| Al pulsar *Llamar* se abría Microsoft Teams | El portal estaba en HTTP y usaba el enlace `sip:`, que Windows asignaba a Teams | Entrar por HTTPS (`:8445`); el portal ahora explica el motivo en vez de abrir otra aplicación |
| El teléfono web decía "Registro rechazado" con la clave correcta | El paquete de Asterisk cargaba también el canal antiguo `chan_sip`, que interceptaba los WebSocket | Desactivar `chan_sip` (obsoleto) con `modules.conf`; todo usa `chan_pjsip` |
| "Permiso de micrófono denegado" | Permisos del navegador o del sistema sobre el micrófono | Revisar *Configuración del sitio → Micrófono* y la privacidad de Windows |
| El script de respaldo decía "HTTP 0" y "no disponible" aunque la restauración había funcionado | En PowerShell, un parámetro `[string]` que recibe `$null` llega como cadena vacía, y las lecturas enviaban un cuerpo | Comparar con `IsNullOrEmpty` y usar `curl.exe`, que da el código HTTP exacto |
| Una captura de coedición mostraba la contraseña de los usuarios escrita en el documento | Texto de prueba escrito al azar | Se repitió la captura sin datos sensibles (regla 4 del grupo) |
| `https://IP:8443` mostraba "Client sent an HTTP request to an HTTPS server" | Nextcloud no confiaba en Caddy y redirigía a `http://` | `trusted_proxies` = red interna de Docker (ahora en `setup.ps1`) |
| fail2ban no protegía nada | Estaba instalado pero nunca se iniciaba, y su configuración de Ubuntu dependía de systemd | Arranque en el contenedor con configuración propia que bloquea en nftables |

Los cambios se trabajaron en **ramas separadas** (`mejora/…`), nunca directamente sobre `main`, y se
integran mediante Pull Request para que el coordinador los revise.

---

## 10. Licencias de lo agregado

| Componente | Licencia |
|---|---|
| faster-whisper (Whisper `small`) | MIT |
| Ollama | MIT |
| Qwen2.5 7B | Apache-2.0 |
| FastAPI | MIT |
| Uvicorn | BSD-3-Clause |
| HTTPX | BSD-3-Clause |
| python-multipart | Apache-2.0 |
| itsdangerous | BSD-3-Clause |
| JsSIP 3.10.1 (y sus dependencias debug, ms, events, sdp-transform) | MIT |
| Nextcloud *External sites* y *Theming* | AGPL-3.0 |
| Frontend del portal | Código propio sin dependencias externas (iconos dibujados en SVG) |

---

## 11. Limitaciones y trabajo futuro

**Limitaciones reconocidas:**
- La verificación de citas comprueba que **lo citado se dijo**, no que el modelo lo haya
  **interpretado bien** (por ejemplo, quién es el responsable). Por eso la revisión humana sigue
  siendo obligatoria.
- Whisper aún comete errores gramaticales menores (por ejemplo, "atender a" por "atenderá").
- Sin GPU, la redacción tarda alrededor de un minuto.
- El teléfono del portal requiere HTTPS y un navegador con micrófono; en las PCs sin micrófono hay que
  usar audífonos o Linphone.
- fail2ban no ve la IP real de los atacantes de la LAN en Docker Desktop (sección 8.2).

**Trabajo futuro:**
- **Asistente con acceso a los documentos (RAG):** que responda usando el SLA, las actas y los
  manuales guardados en Nextcloud, citando la fuente.
- **Claves SIP aleatorias** generadas por `setup.ps1` para todas las extensiones (hoy siguen un patrón predecible).
- **Videollamadas desde el teléfono del portal** (hoy solo audio; el video se hace en Talk).
- **GPU o un servidor dedicado de IA:** reduciría la redacción a pocos segundos.
- **Despliegue híbrido:** la arquitectura es portable (todo en Docker), pero mantener la IA en local
  es parte del argumento de confidencialidad.

---

## 12. Comentarios personales

*(Escríbelos con tus palabras. Algunas ideas para desarrollar:)*

- Qué aprendiste al pasar de "la IA funciona" a "la IA es confiable": verificar, no solo generar.
- La importancia de revisar licencias también en los modelos de IA (el caso de `qwen2.5:3b`).
- Cómo el hardware condiciona las decisiones de diseño (8 GB frente a 16 GB, CPU frente a GPU).
- Lo aprendido de las incidencias reales del laboratorio (credenciales ajenas en una PC compartida,
  puertos de Docker tras reiniciar WSL).
- Recomendaciones para el curso: por ejemplo, contar con PCs con más RAM o con GPU para el reto de IA.
- La diferencia entre "mostrar un resultado" y "medirlo": por qué reemplazamos los valores predefinidos
  por pruebas reales, aunque algunos números salieran menos espectaculares.
- Lo aprendido al depurar WebRTC: cada capa (HTTPS, WebSocket, autenticación SIP, TURN, DTLS) puede fallar por separado.

---

## 13. Declaración de uso de herramientas de IA

*(Igual que en la TA2, conviene declararlo.)* Para el desarrollo de estas mejoras me apoyé en un
asistente de IA de programación para revisar el código existente, proponer el diseño y escribir parte
del código y de esta documentación. Todo se probó en el laboratorio V305, donde se midieron los
resultados reportados, y fue revisado antes de integrarse al repositorio.
