# OpenPulse AI — Memoria del frente de Documentos colaborativos e Inteligencia Artificial

**Responsable:** Lucía Leonor Gil Vivanco (20233424)
**Curso:** TEL139 — Ingeniería de Redes Unificadas (PUCP) · Tarea Académica 3
**Fecha de implementación y pruebas:** 28 de noviembre de 2026, laboratorio V305
**Ramas en GitHub:** `mejora/ia-anti-alucinacion` y `mejora/portal-unificado`

> **Cómo usar este documento:** cada recuadro `📷 FIGURA` indica dónde va una captura y qué debe mostrar.
> Los números de la sección 7 se midieron en la PC del V305. Antes de entregar, cambia a tu estilo lo que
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
en un solo lugar y con el mismo inicio de sesión.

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
| **Resumen** | Directorio del equipo con botón **Llamar** (abre Linphone con la extensión), accesos a cada herramienta y estado de los servicios en vivo |
| **Telefonía** | Extensiones 1001–1005, prueba de eco 600 y datos para configurar Linphone (SIP-TLS + SRTP) |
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
Navegador ──► Caddy :8445 (HTTPS, CA interna) ──► portal :8000 (FastAPI)
                                                    ├── Keycloak   (OIDC + PKCE + TOTP)
                                                    ├── Whisper    :9000  voz → texto
                                                    ├── Ollama     :11434 actas y chat (qwen2.5:7b)
                                                    └── Nextcloud  API OCS → sala de Talk "Actas Andes"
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

---

## 6. Edición compartida de documentos (Collabora Online)

- Nextcloud se conecta con Collabora Online (WOPI) en `http://IP:9980`, con la URL de retorno
  (*callback*) fijada en `http://IP:8080`.
- La conexión se verifica con
  `occ richdocuments:activate-config`: debe mostrar *"Detected WOPI server: Collabora Online
  Development Edition 24.04.8.2"*.
- Para que Collabora abra los documentos, siempre se entra con la IP del servidor, nunca con `localhost`.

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

> 📷 **FIGURA 13.** Salida del script `3_ia_whisper_ollama_acta.py` con los tiempos y la línea
> *"Verificacion de citas: 3/3 acuerdos respaldados por la transcripcion"*.

**Lectura de los resultados:** la transcripción es casi instantánea. El cuello de botella es la
redacción con el modelo de 7B en CPU, porque la PC no tiene GPU. Elegimos priorizar la **calidad**
sobre la velocidad: un acta en un minuto es aceptable para una reunión, y un acta con datos
inventados no lo es. Para la demostración conviene "calentar" el modelo generando un acta unos
minutos antes, para que quede cargado en memoria (se mantiene 30 minutos, `OLLAMA_KEEP_ALIVE`).

---

## 8. Proceso de desarrollo e incidencias resueltas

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

Los cambios se trabajaron en **ramas separadas** (`mejora/…`), nunca directamente sobre `main`, y se
integran mediante Pull Request para que el coordinador los revise.

---

## 9. Licencias de lo agregado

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
| Nextcloud *External sites* y *Theming* | AGPL-3.0 |
| Frontend del portal | Código propio sin dependencias externas (iconos dibujados en SVG) |

---

## 10. Limitaciones y trabajo futuro

**Limitaciones reconocidas:**
- La verificación de citas comprueba que **lo citado se dijo**, no que el modelo lo haya
  **interpretado bien** (por ejemplo, quién es el responsable). Por eso la revisión humana sigue
  siendo obligatoria.
- Whisper aún comete errores gramaticales menores (por ejemplo, "atender a" por "atenderá").
- Sin GPU, la redacción tarda alrededor de un minuto.

**Trabajo futuro:**
- **Asistente con acceso a los documentos (RAG):** que responda usando el SLA, las actas y los
  manuales guardados en Nextcloud, citando la fuente.
- **Teléfono dentro del navegador (WebRTC con SIP.js):** Asterisk ya tiene el transporte WSS
  configurado. Llamar sin abrir Linphone completaría la unificación.
- **GPU o un servidor dedicado de IA:** reduciría la redacción a pocos segundos.
- **Despliegue híbrido:** la arquitectura es portable (todo en Docker), pero mantener la IA en local
  es parte del argumento de confidencialidad.

---

## 11. Comentarios personales

*(Escríbelos con tus palabras. Algunas ideas para desarrollar:)*

- Qué aprendiste al pasar de "la IA funciona" a "la IA es confiable": verificar, no solo generar.
- La importancia de revisar licencias también en los modelos de IA (el caso de `qwen2.5:3b`).
- Cómo el hardware condiciona las decisiones de diseño (8 GB frente a 16 GB, CPU frente a GPU).
- Lo aprendido de las incidencias reales del laboratorio (credenciales ajenas en una PC compartida,
  puertos de Docker tras reiniciar WSL).
- Recomendaciones para el curso: por ejemplo, contar con PCs con más RAM o con GPU para el reto de IA.

---

## 12. Declaración de uso de herramientas de IA

*(Igual que en la TA2, conviene declararlo.)* Para el desarrollo de estas mejoras me apoyé en un
asistente de IA de programación para revisar el código existente, proponer el diseño y escribir parte
del código y de esta documentación. Todo se probó en el laboratorio V305, donde se midieron los
resultados reportados, y fue revisado antes de integrarse al repositorio.
