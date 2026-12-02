# Portal unificado OpenPulse AI

Un solo punto de entrada para todos los servicios de comunicaciones unificadas del Estudio
Contable Andes & Asociados, con el **mismo inicio de sesión** (Keycloak OIDC + TOTP) que Nextcloud.

| Acceso | URL |
|---|---|
| Portal (HTTP) | `http://IP:8090` |
| Portal (HTTPS, necesario para grabar audio desde el navegador) | `https://IP:8445` |

## Secciones

| Sección | Qué integra |
|---|---|
| Resumen | Directorio de extensiones con botón **Llamar** (`sip:` → Linphone) y estado de los servicios en vivo |
| Telefonía | Directorio 1001–1005, prueba de eco 600 y datos de configuración de Linphone (SIP-TLS + SRTP) |
| Chat y video | Accesos a Nextcloud Talk (chat, videollamadas WebRTC, presencia) y a la sala de actas |
| Nube privada | Archivos de Nextcloud y edición compartida con Collabora Online |
| Asistente IA | **Chat** con el LLM local y **Actas de reunión** con revisión humana obligatoria |
| Emergencias | Chat de texto privado con Administración y llamadas de voz a la extensión 1099 |
| Operación y SLA | Comprobación en vivo de 10 servicios, metas del SLA y accesos a Grafana, Uptime Kuma y Prometheus |

Desde Nextcloud también se vuelve al portal con el botón **Portal OpenPulse** de la barra superior
(app *External sites*), y Nextcloud lleva el nombre, color y logo de OpenPulse AI (app *Theming*).

## Administración y canal de emergencias

El administrador del portal supervisa el directorio, los servicios, las cuentas y la auditoría. Su asistente incluye guías y accesos de gestión. El nombre visible de la cuenta es **Administración OpenPulse**.

- **Miembros.** Abre **Emergencias** para enviar un mensaje o llamar al **1099** por una incidencia urgente. El canal muestra la política de contacto y mantiene en privado la presencia de Administración.
- **Administración.** Mantén el portal abierto para contestar llamadas. Abre **Emergencias** para responder a una conversación iniciada por un miembro. El canal admite voz y texto.
- **Privacidad.** En **Emergencias**, activa **Modo de privacidad** y pulsa **Guardar privacidad** para suspender nuevos mensajes y llamadas al **1099**. Las conversaciones anteriores siguen disponibles y una llamada ya conectada puede terminar normalmente. Los miembros conservan las llamadas y los chats entre ellos.

La política corresponde al rol de administración del portal. La cuenta técnica de la instalación de Nextcloud se gestiona de forma independiente.

## Flujo de actas: la IA genera → una persona revisa → se publica

1. **La IA genera.** Se sube o graba el audio. Whisper `small` (VAD, beam 5) transcribe y
   `qwen2.5:7b` redacta un borrador en JSON con esquema obligatorio, `temperature 0` y la regla
   "si no se dijo, escribe *No mencionado*".
2. **Una persona revisa.** Cada acuerdo trae la **cita literal** del audio que lo respalda y el
   portal verifica automáticamente que esa cita exista en la transcripción (similitud ≥ 80 %).
   Los acuerdos sin respaldo aparecen como **REVISAR**. Al pulsar la marca, el portal resalta el
   tramo de la transcripción y reproduce el audio desde ese segundo. Todo es editable.
3. **Se publica.** Solo con la casilla *"Revisé el borrador contra el audio"* se habilita
   **Aprobar y publicar en Talk** (el servidor también lo exige). El acta se publica en la sala
   **Actas Andes** con el nombre de quien la aprobó. Alternativamente se puede enviar como
   **BORRADOR (pendiente de revisión)**, claramente marcado.

## Arquitectura

```
Navegador ──► Caddy :8445 (TLS) ──► portal:8000 (FastAPI)
                                       ├── Keycloak  (OIDC código + PKCE, cliente público "portal")
                                       ├── Whisper   :9000  /transcribe (bytes + X-File-Ext)
                                       ├── Ollama    :11434 /api/generate (actas) y /api/chat (asistente)
                                       └── Nextcloud OCS (cuenta de servicio "asistente") → sala Talk
```

Todo corre en el servidor del cliente: **ningún dato sale a internet** (confidencialidad, Ley N.° 29733).

## Licencias del portal

FastAPI (MIT), Uvicorn (BSD-3), HTTPX (BSD-3), python-multipart (Apache-2.0), itsdangerous (BSD-3).
Frontend sin dependencias externas (HTML/CSS/JS propios, iconos dibujados en SVG).

## Plan de contingencia

Si Keycloak falla durante la demo, se puede abrir el portal sin SSO agregando
`PORTAL_REQUIRE_LOGIN=false` al `.env` y ejecutando `docker compose up -d portal`.
