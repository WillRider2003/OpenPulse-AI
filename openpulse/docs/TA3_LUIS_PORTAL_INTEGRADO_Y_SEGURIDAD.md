# OpenPulse AI — Integración del portal, llamadas y seguridad (30/11/2026)

**Responsable:** Luis Abdul Paredes Díaz (20227191) · QoS, monitoreo y ciberseguridad
**Curso:** TEL139 — Ingeniería de Redes Unificadas (PUCP) · Tarea Académica 3
**Rama:** `tester` · instalación de prueba `openpulse-ta3` (laptop por Tailscale, `100.113.58.29`)

> Este documento resume todo lo que se cambió y probó en la madrugada del 30/11. Las secciones 2 a 7 describen
> qué hace cada mejora y cómo se verificó; la sección 8 explica cómo aplicarlo en una instalación que ya existe.
> No contiene contraseñas ni secretos: esos siguen en `.env` y en `asterisk/conf/generado/` (fuera de Git).

---

## 1. Resumen

| # | Mejora | Problema que resuelve | Estado |
|---|---|---|---|
| 1 | `hostname: openpulse-pbx` en Asterisk | Las llamadas **entrantes** al teléfono del portal no timbraban | ✅ Probado con Abdon |
| 2 | Chat propio del portal sobre la API de Talk | Para chatear había que salir a Nextcloud | ✅ Probado |
| 3 | Avisos globales de mensajes y videollamadas | Solo te enterabas si estabas en «Chat y video» | ✅ Probado |
| 4 | Videollamada de Talk dentro del portal | Talk se abría en otra pestaña | ✅ Probado |
| 5 | «Resumir con IA» un chat → acta | La IA solo trabajaba con audios subidos | ✅ Probado |
| 6 | «Grabar reunión» (videollamada) → acta | No se podían grabar las reuniones | ✅ Probado |
| 7 | Grabación de llamadas telefónicas (`*3`) → acta | No se podían grabar las llamadas | ✅ Probado |
| 8 | Documentos (Nextcloud + Collabora) dentro del portal con la apariencia de OpenPulse | Documentos abría Nextcloud aparte | ✅ Probado |
| 9 | Hora de Lima en el portal | Las reuniones salían con hora UTC | ✅ |

---

## 2. Llamadas entrantes al portal (hostname SIP)

**Síntoma.** Los dos teléfonos del portal (w1003 y w1005) estaban registrados y Asterisk enviaba el INVITE
(`Called PJSIP/w1005`), pero el navegador no respondía nada (ni `100 Trying` ni `180 Ringing`); a los 30 s entraba el buzón.
Las llamadas **salientes** sí funcionaban.

**Causa (vista con `pjsip set logger on`).** Asterisk pone el hostname del contenedor en `From` y `Contact`:
`sip:1003@018fb27e186b`. Ese ID empieza con un dígito y no es un hostname SIP válido (RFC 3261: la etiqueta final debe
empezar con letra), así que el parser de JsSIP descarta el mensaje sin avisar. Es **intermitente**: depende de si el ID
aleatorio del contenedor empieza con letra o con dígito; por eso antes funcionaba.

**Arreglo.** `hostname: openpulse-pbx` en el servicio `asterisk` de `docker-compose.yml`.

**Medición con la llamada entre dos redes** (Abdon por Tailscale ↔ Luis, `pjsip show channelstats`, 33 s):
0 % de pérdida, jitter 3–9 ms, RTT 16 ms y 2 ms. Portal: MOS 4,36; Grafana: MOS 4,31, jitter 3 ms, 100 % de llamadas dentro del SLA.

---

## 3. Chat propio del portal y avisos globales

### 3.1 Cómo funciona
- El portal guarda el **token de Keycloak** de la sesión (SQLite con permisos `0600` en el volumen del portal) y lo
  renueva con el `refresh_token`. Lo presenta a Nextcloud como `Authorization: Bearer`.
- Nextcloud (`user_oidc`, opción `--check-bearer=1`) valida el token contra Keycloak. **Cada persona solo ve sus propias
  conversaciones** y el portal no conoce ninguna contraseña de Nextcloud.
- Los mensajes siguen guardados en Nextcloud Talk: también se ven en la app de Talk del celular.
- Los mensajes nuevos llegan al instante con *long polling* de Talk (espera de 20 s sin recargar).

Archivos: `portal/app/talk_usuario.py` (nuevo), `portal/app/sesiones.py`, `portal/app/main.py`
(`/api/talk/diagnostico`, `/api/talk/salas`, `/api/talk/salas/{token}/mensajes`, `/api/talk/directo`,
`/api/talk/salas/{token}/transcripcion`), `portal/app/static/*`.

### 3.2 Hallazgo de seguridad: audiencia del token
Al principio Nextcloud rechazaba el token. El log (nivel debug) decía:
*«This token is not for us, the audience does not match the client ID»*. Keycloak emitía el token para el cliente `portal`
y Nextcloud solo acepta tokens dirigidos a `nextcloud`. Es una protección correcta (evita que un token robado de otra
aplicación sirva en Nextcloud). Solución estándar: un **mapper de audiencia** (`audiencia-nextcloud`) en el cliente
`portal` de Keycloak, para que sus tokens incluyan `aud: nextcloud`. Ya está en `setup.py`.

### 3.3 Avisos globales (en cualquier sección)
- Contador de no leídos junto a «Chat y video» en el menú y en el título de la pestaña.
- Aviso abajo a la izquierda por cada mensaje nuevo (botón **Abrir**).
- **Videollamada entrante:** aviso fijo con timbre (**Unirme / Ignorar**) y notificación del sistema si la pestaña está en
  segundo plano.
- Quien inicia la llamada no recibe el aviso: el portal revisa los participantes de la sala en Talk (`inCall`), porque
  `participantFlags` solo describe la sesión de la API del portal.

### 3.4 Videollamada y documentos dentro del portal
- Talk (videollamada) y Nextcloud Files + Collabora se muestran en recuadros dentro del portal.
- `caddy/Caddyfile.openpulse`: se quita `X-Frame-Options` y `frame-ancestors` permite **solo** el origen del portal
  (`https://IP:8445`) en Nextcloud (8443), Keycloak (8444) y Collabora (9443). Ningún otro sitio puede incrustarlos
  (protección contra *clickjacking*).
- Apariencia: `nextcloud/tema-portal.css` + `nextcloud/aplicar-tema.sh` (logo, color, fuente y sin menús duplicados;
  la navegación la hace el portal). `setup.py` lo aplica en instalaciones nuevas.

---

## 4. Inteligencia artificial: chats, reuniones y llamadas → acta

Las tres funciones reutilizan el flujo de actas que ya existía (Whisper → Ollama → **revisión humana obligatoria** →
publicación en la sala «Actas Andes»). Todo se procesa en el servidor de la oficina.

| Origen | Cómo se usa | Detalle |
|---|---|---|
| Chat | Botón **Resumir con IA** en la cabecera del chat | Toma los últimos 200 mensajes (sin mensajes de sistema ni borrados) |
| Videollamada (Talk) | Botón rojo **Grabar reunión** en el recuadro | Graba el audio de la pestaña + el micrófono; avisa en el chat 🔴/⏹; el acta se genera en segundo plano y aparece «Acta lista para revisar» sin sacarte de la reunión |
| Llamada telefónica | Botón **Grabar** en la barra de llamada (envía `*3`) o `*3` desde Linphone | Asterisk `automixmon` (`features.conf`, `Dial(...,Xx)`); pitido cada 15 s mientras graba; al colgar aparece «Llamada con … grabada · Generar acta» |

**Grabaciones de llamadas** (Telefonía → «Grabaciones de llamadas»): volumen `asterisk_grabaciones` compartido entre
Asterisk y el portal. El nombre del archivo lleva las dos extensiones y el portal **solo muestra las grabaciones a quienes
participaron**; se borran solas a los 7 días (`GRABACIONES_DIAS`).

**Ejemplo real de por qué hace falta la revisión humana:** en el resumen de un chat, `qwen2.5:1.5b` puso en la «acción»
el nombre de una persona y como fecha la hora del mensaje en vez de «martes». El resumen general estaba bien. El portal
no deja publicar sin marcar «Revisé el borrador contra la fuente».

---

## 5. Hora de Lima
`TZ: PET5` en el servicio `portal` (UTC-5, sin horario de verano; no necesita archivos de zona horaria).
Asterisk sigue en UTC: el portal convierte la hora del nombre de las grabaciones.

---

## 6. Errores encontrados y corregidos en el camino
- Si faltaba el token del chat, el backend respondía **401** y el portal lo interpretaba como «sesión vencida» y
  sacaba a la persona cada 6 s. Ahora responde **409** con el botón **Reconectar chat** (`/auth/login`).
- `docker compose up -d --build portal` a veces no tomó los cambios. Se forzó con `docker compose build --no-cache portal`
  y se verificó con `grep` dentro del contenedor.
- `automixmon` antepone `auto-<epoch>-` al nombre y añade `.wav`; el portal ya acepta ese formato.
- Nextcloud 29 usa la clave `color` en `occ theming:config` (las versiones nuevas, `primary_color`).

---

## 7. Pendientes
- `setup.py` en Windows: `mkdir(mode=0o700)` de la carpeta `keys` deja un ACL que Docker no puede montar
  (CVE-2024-4030 en Python ≥ 3.12.4). Arreglo temporal: `icacls asterisk\conf\generado\keys /reset /T`.
- SLA: medir entrega de chat (≤ 2 s), cambio de presencia (≤ 5 s), apertura en Collabora (≤ 5 s) y RTO (≤ 4 h); hoy
  figuran «Sin medición». La presencia se refresca cada 30 s.
- Actualizar `GUIA_DESPLIEGUE_Y_DEMO_V305.md` con `init-config` y `bootstrap`.

---

## 8. Cómo aplicarlo en una instalación que ya existe
En una instalación **nueva** basta con `setup.py bootstrap`. En una que ya estaba funcionando (desde `openpulse/`):

```powershell
git pull origin tester
# 1) Nextcloud acepta el token de Keycloak del portal
docker compose exec -u www-data nextcloud php occ user_oidc:provider Keycloak --check-bearer=1
# 2) Keycloak: audiencia "nextcloud" en los tokens del cliente "portal"
docker compose exec keycloak sh -c '/opt/keycloak/bin/kcadm.sh config credentials --server http://localhost:8080 --realm master --user $KC_BOOTSTRAP_ADMIN_USERNAME --password $KC_BOOTSTRAP_ADMIN_PASSWORD'
$id = (docker compose exec -T keycloak /opt/keycloak/bin/kcadm.sh get clients -r openpulse -q clientId=portal --fields id --format csv --noquotes).Trim()
'{"name":"audiencia-nextcloud","protocol":"openid-connect","protocolMapper":"oidc-audience-mapper","config":{"included.client.audience":"nextcloud","access.token.claim":"true","id.token.claim":"false","introspection.token.claim":"true"}}' | docker compose exec -T keycloak /opt/keycloak/bin/kcadm.sh create "clients/$id/protocol-mappers/models" -r openpulse -f -
# 3) Apariencia de OpenPulse en Nextcloud
docker compose cp nextcloud/. nextcloud:/tmp/openpulse-tema/
docker compose exec -u www-data nextcloud sh /tmp/openpulse-tema/aplicar-tema.sh
# 4) Caddy, Asterisk y portal
docker compose exec caddy caddy reload --config /etc/caddy/Caddyfile --adapter caddyfile
docker compose build --no-cache portal
docker compose up -d asterisk portal
```

Después, **cada persona entra una vez por `https://IP:8445/auth/login`** para que su sesión guarde el token del chat.

**Verificación rápida**
- `https://IP:8445/api/talk/diagnostico` → `"ok": true` con tu usuario de Nextcloud.
- `docker compose exec asterisk hostname` → `openpulse-pbx`.
- `docker compose exec asterisk asterisk -rx "features show"` → `One Touch MixMonitor *3`.
