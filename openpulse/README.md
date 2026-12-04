# OpenPulse AI

OpenPulse AI reúne llamadas, videoreuniones, chat, presencia y documentos compartidos en un espacio de trabajo para pequeñas empresas. El equipo puede pasar de una reunión a la edición conjunta y publicar un acta revisada en la misma conversación. El caso del proyecto es un estudio contable de 25 personas con trabajo de oficina y remoto.

## Recorrido del usuario

- **Landing** — Explica el problema y las funciones principales. El acceso lleva a una pantalla de entrada con la marca OpenPulse.
- **Identidad** — El portal delega usuario, contraseña y TOTP a Keycloak mediante OIDC y PKCE. El portal y Nextcloud comparten el proveedor de identidad.
- **Telefonía** — Marca una extensión desde el navegador por WSS y WebRTC, o usa un cliente SIP con TLS y SRTP. El directorio identifica la extensión de la cuenta.
- **Chat y video** — Nextcloud Talk gestiona conversaciones, reuniones y presencia. Desde el portal se puede crear una sala y abrirla en Talk.
- **Documentos** — Nextcloud gestiona archivos y permisos. Collabora Online permite coeditar documentos compatibles.
- **Asistente** — Ollama es la primera opción. El historial se guarda por cuenta, con búsqueda, fijado, cambio de título y eliminación. Si se configuran proveedores externos, cada envío que los permita requiere autorización explícita en la interfaz.
- **Actas** — Whisper transcribe y Ollama redacta un borrador. El portal verifica si las citas aparecen en el texto y resalta las que requieren revisión. Una persona aprueba la publicación en Talk.
- **Operación** — El portal muestra comprobaciones de salud y enlaza Grafana, Prometheus y Uptime Kuma. Las comprobaciones instantáneas y las metas del SLA se muestran como datos distintos.

## Qué se usa del ZIP de GitHub

Extrae el ZIP de `main` y trabaja dentro de `OpenPulse-AI-main/openpulse/`. Aplica el ZIP de cambios sobre la carpeta que **contiene** `openpulse/`, conservando las rutas. Los ZIP que ya vienen dentro del repositorio son entregas históricas.

| Ruta | Función |
|---|---|
| `docker-compose.yml` | Orquestación, puertos, red, volúmenes y perfil de IA. |
| `setup.py`, `setup.sh`, `setup.ps1` | Configuración inicial o actualización exclusiva del portal. |
| `.env.example` y `.env` | Referencia de variables y configuración privada del equipo. `.env` se genera en instalaciones nuevas y se conserva al actualizar. |
| `portal/` | FastAPI, interfaz, autenticación, conversaciones, IA, telefonía web y conexión a Talk. |
| `keycloak/themes/openpulse/` | Apariencia de las pantallas donde Keycloak recibe las credenciales. |
| `asterisk/` y `caddy/` | Telefonía SIP, WebRTC y publicación HTTPS. |
| `whisper/` | Servicio de transcripción. |
| `prometheus/` y `grafana/` | Recolección de métricas y tableros. |
| `scripts/`, `docs/`, `monitoring/` | Pruebas, guías y una configuración auxiliar de monitoreo. |

La ejecución usa los volúmenes existentes de PostgreSQL, Nextcloud, Keycloak, LDAP y Caddy. El historial del asistente usa un volumen adicional llamado `portal_data` con SQLite.

## Instalación nueva

Requiere Docker Desktop con Docker Compose 2.24 o posterior, Python 3.10 o posterior, conexión para descargas iniciales e IP LAN fija durante la sesión. Usa PowerShell en Windows o Terminal en macOS. Los ejemplos usan una IPv4 de muestra y un nombre de proyecto nuevo.

```bash
# macOS
cd OpenPulse-AI-main/openpulse
python3 setup.py init-config --host 192.168.1.20 --project openpulse-congreso
python3 setup.py bootstrap
```

```powershell
# Windows
Set-Location .\OpenPulse-AI-main\openpulse
py -3 .\setup.py init-config --host 192.168.1.20 --project openpulse-congreso
py -3 .\setup.py bootstrap
```

Importa la CA pública generada en `caddy/caddy_root_ca.crt` solo en los equipos que administras y tras verificar su huella. Abre `https://IP:8445/` y entra con un usuario del realm `openpulse`. En una instalación nueva las cuentas de muestra referencian la clave inicial en `.env` y piden configurar TOTP al entrar. Las credenciales SIP de Linphone se generan en `asterisk/conf/generado/credenciales-sip.txt`. Trata ambos archivos como secretos.

## Modo ligero para equipos con 8 GB

Antes de ejecutar el arranque, añade o actualiza estas dos líneas del archivo `.env`:

```dotenv
COMPOSE_PROFILES=transcripcion
OPENPULSE_OLLAMA_ENABLED=false
```

En una instalación existente, desde la carpeta del proyecto, ejecuta:

```sh
docker compose --profile ia stop ollama
docker compose up -d --build portal whisper
```

Desde **Actas de reunión**, adjunta o graba un audio y elige **Transcribir en el idioma original** o **Traducir el audio a inglés**. Whisper procesa el archivo localmente y permite descargar el texto. Puedes completar el acta en la plantilla editable, revisarla contra el audio original y publicarla en Talk. Las preguntas frecuentes del asistente se siguen respondiendo desde la guía.

Whisper usa el modelo multilingüe `base` en CPU con cuantización INT8, dos hilos, un límite de 1 GiB y una grabación a la vez. El límite predeterminado por archivo es de 20 minutos y 40 MB. El perfil ligero conserva el modelo de Ollama que ya se descargó. Si necesitas redacción automática local en un equipo con más memoria, cambia las variables a `COMPOSE_PROFILES=ia` y `OPENPULSE_OLLAMA_ENABLED=true`, ejecuta `docker compose up -d --build` y descarga el modelo configurado si aún no está en Ollama.

## Actualizar con las cuentas existentes

1. Conserva una copia privada de `.env`, configuraciones generadas y volúmenes. Identifica el nombre original con `docker compose ls -a` y su carpeta de configuración.
2. Si existen los volúmenes y faltan los contenedores, recupéralos primero desde la carpeta anterior con sus archivos Compose y `.env` originales mediante `docker compose -p NOMBRE_ORIGINAL up -d --no-build`. Comprueba que el nombre de proyecto coincide con el de los volúmenes. Si falta alguna imagen construida localmente, usa el Compose original y el procedimiento de compilación de esa versión.
3. Integra los archivos del ZIP en esa carpeta. Conserva el Caddyfile y los parámetros OIDC de esa instalación. La plantilla Caddyfile.openpulse se selecciona automáticamente en un despliegue nuevo.
4. Desde `openpulse/`, ejecuta `python3 setup.py update-portal --project NOMBRE_ORIGINAL` en macOS o `py -3 .\setup.py update-portal --project NOMBRE_ORIGINAL` en Windows. El comando comprueba el directorio original y reconstruye únicamente el portal.
5. Accede con una cuenta que ya existía. Verifica TOTP, permisos, archivos y salas antes de usar la nueva versión en la presentación.

`bootstrap` aprovisiona instalaciones nuevas. Las credenciales iniciales se adjuntan únicamente al crear una cuenta. Las cuentas existentes se consultan por identificador exacto. La actualización del portal omite el aprovisionamiento y reutiliza el proyecto seleccionado. Con una instalación previa, la pantalla pública de acceso se actualiza al reconstruir el portal. Para aplicar también el tema de Keycloak, monta el tema en el contenedor del proyecto, recrea solo ese servicio con su mismo volumen y selecciona `openpulse` desde **Realm settings → Themes**. Mantén el contrato OIDC de la instalación previa al cambiar el proxy.

## Telefonía IP y evidencias

Para instalar o actualizar Asterisk desde macOS o Windows, sigue la [guía de Telefonía IP](docs/TELEFONIA_IP.md). Incluye el registro de Linphone con PJSIP, el grupo de llamada, el buzón, el procedimiento para medir llamadas al 600 y la captura de señalización en Wireshark.

## Pool del asistente

`OLLAMA_MODEL` selecciona el modelo local para chat y actas. Una instalación nueva usa `qwen2.5:1.5b` para adaptarse a equipos con memoria limitada. Si puedes asignar más memoria a Docker, evalúa `qwen2.5:7b` con tu audio de prueba. Los proveedores adicionales se definen en `CHAT_API_POOL` como JSON en el archivo privado `.env`. Usa comillas simples alrededor de todo el valor. Cada URL OpenAI compatible debe terminar en su ruta base —habitualmente `/v1`— sin `/chat/completions`.

```dotenv
CHAT_API_POOL='[{"nombre":"Ollama de respaldo","tipo":"ollama","url":"http://ollama-respaldo:11434","modelo":"qwen2.5:7b","externo":false},{"nombre":"Proveedor externo","tipo":"openai","url":"https://api.ejemplo.invalid/v1","modelo":"modelo-configurado","externo":true,"clave_env":"OPENPULSE_CHAT_KEY"}]'
```

Configura las credenciales de chat en `.env.chat` con el nombre indicado en `clave_env` y recrea el portal. El asistente busca primero en la [guía rápida de OpenPulse](portal/app/GUIA_OPENPULSE.md). A la cuenta administradora también le muestra la ayuda de la [guía de administración](portal/app/GUIA_ADMINISTRACION.md). Las preguntas que coinciden con una guía se resuelven sin consultar un modelo.

**IA local** usa Ollama y puede recibir una parte del historial como contexto. **IA externa** requiere sesión de Keycloak y una selección explícita por envío. Al proveedor externo se le envían el mensaje actual y, si corresponde, fragmentos de la guía general. El servidor bloquea patrones reconocibles de credenciales o intentos de sustituir las instrucciones. Los modelos trabajan con texto y las acciones administrativas requieren los permisos del portal. El audio, la transcripción y la publicación de actas usan los servicios locales.

## Administración del portal

En una instalación existente, ejecuta `python3 scripts/provisionar-admin.py --project NOMBRE_DEL_PROYECTO` y reconstruye el servicio `portal`. El script solicita una contraseña temporal si crea la cuenta `admin` en el realm `openpulse`. En el primer acceso, Keycloak solicita cambiarla y vincular un autenticador. La credencial de servicio queda en `.env.admin` con permisos privados.

El panel permite suspender o reactivar cuentas de Keycloak, definir la duración absoluta de las sesiones del portal y controlar el acceso a Ollama y a los proveedores externos. El cambio de duración puede acortar sesiones activas. La guía de preguntas frecuentes sigue disponible sin modelos. El portal admite una sola cuenta activa por perfil del navegador.

La auditoría conserva hasta seis meses calendario de eventos del portal, accesos, cambios administrativos, uso de IA y cambios detectados en los servicios. El CSV respeta los filtros y los límites de retención. El panel trabaja con eventos estructurados y comprobaciones de salud. Los registros técnicos sin procesar se consultan en los servicios de Docker correspondientes.

La presencia del directorio se actualiza cada 15 segundos en una vista activa. Combina actividad autenticada del portal y estados de Nextcloud. Cerrar sesión retira inmediatamente la actividad de esa sesión. Si se cierra la pestaña, la señal del portal caduca después de 60 segundos.

## Alcance operativo

El certificado de laboratorio, el modo de arranque de Keycloak y los puertos auxiliares corresponden a una LAN administrada. Para un despliegue público define dominio, certificados, reglas de acceso, almacenamiento y respaldos antes de exponer la plataforma. Para una sede remota, verifica TURN y medios entre las redes finales. La batería histórica de SLA incluye resultados de ejemplo. Usa mediciones trazables y fecha de captura para presentar el cumplimiento de cada indicador.

## Fuentes

- [Repositorio OpenPulse AI](https://github.com/WillRider2003/OpenPulse-AI/tree/main)
- [Docker Desktop](https://docs.docker.com/desktop/)
- [Keycloak y proxy inverso](https://www.keycloak.org/server/reverseproxy)
- [Nextcloud OpenID Connect](https://github.com/nextcloud/user_oidc)

### Prueba de ExpoSTEM

- **Administración → Usuarios → Invitar en lote.** Pega hasta 25 líneas con el formato
  `Nombre | Apellido | Correo`. Revisa los usuarios propuestos y confirma. Keycloak genera
  una clave provisional y envía un enlace de activación de 24 horas para verificar el correo,
  elegir la contraseña y configurar el segundo factor. Las claves provisionales no se envían
  por correo. Si falla algún envío, se puede reintentar desde Invitaciones.
- **Administración → Equipos.** Asigna equipo, función y, si corresponde, una extensión web
  del 1100 al 1119. Selecciona los miembros de un proyecto y añade sus enlaces de Nextcloud.
  El proyecto controla quién ve el espacio en el portal. La sala y la carpeta mantienen
  sus permisos de Nextcloud.
- **Actas → Destino del acta.** Selecciona un proyecto, confirma la revisión y aprueba.
  En Proyectos, el autor del acta puede asignar los acuerdos a un integrante y fijar
  el vencimiento. El integrante puede completar sus tareas, ver los próximos vencimientos y
  preguntar al asistente «¿Qué tareas tengo pendientes?». Si se adjuntó el audio, el acuerdo
  permite reproducir la fuente disponible para los integrantes del proyecto.
- **Administración → Equipos → Comunicados.** Publica en el portal para todo el equipo
  activo o solo para integrantes de un proyecto. El envío por correo es opcional y usa una
  conexión SMTP con STARTTLS. Configura `.env.correo` en la raíz del proyecto con
  `OPENPULSE_CORREO_HOST`, `OPENPULSE_CORREO_REMITENTE`, `OPENPULSE_CORREO_PUERTO` (587
  por defecto) y, si el servidor lo exige, `OPENPULSE_CORREO_USUARIO` y `OPENPULSE_CORREO_CLAVE`.
  Recrea el servicio portal para aplicar la configuración. Las invitaciones usan el SMTP
  de Keycloak. «Aceptado por SMTP» indica que el servidor aceptó el mensaje para procesarlo.
- **Prueba de conexión y Emergencias.** El miembro puede comprobar micrófono, cámara,
  registro SIP y eco 600. Administración puede consultar mediciones de las llamadas WebRTC
  y gestionar el estado y la primera respuesta de los incidentes.

## Continuidad y acceso privado

La [guía de ExpoSTEM](docs/EXPOSTEM_Y_COMPARTIR.md) reúne el recorrido de invitación a acuerdo completado, la comprobación de la cola de comunicados y el perfil privado para Tailscale.

## Calendario del equipo

Desde **Calendario** o **Chat y video → Programar reunión**, un miembro elige el horario y los invitados. OpenPulse crea una sala privada de Talk y publica las invitaciones en la bandeja de cada cuenta. El calendario reúne esas citas y las fechas de los proyectos asignados. La hora que muestra el portal es la de Lima. Cada invitado puede responder, entrar a Talk y descargar la cita como archivo `.ics`.

La bandeja muestra nuevas invitaciones, cambios, cancelaciones y el recordatorio de diez minutos cuando la reunión se programó con suficiente antelación. Las citas que descargues a un calendario externo se guardan como copias. Consulta OpenPulse para ver cambios posteriores. Para añadir a alguien a Talk, su cuenta debe estar disponible en Nextcloud.

La prueba automatizada usa datos y almacenamiento temporales:

```sh
docker compose -p openpulse-lab run --rm --no-deps -T portal python - < portal/tests/calendario.py
```
