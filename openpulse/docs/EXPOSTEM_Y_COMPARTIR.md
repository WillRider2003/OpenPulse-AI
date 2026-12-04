# OpenPulse AI en ExpoSTEM

## Preparar la demostración

Usa una cuenta administradora, dos miembros de ensayo y una cuenta que quede fuera del proyecto. El punto de partida puede ser una reunión corta con un acuerdo fácil de reconocer, por ejemplo «Ana comprueba el audio antes del viernes».

1. En **Administración → Usuarios → Invitaciones**, descarga la plantilla CSV o pega las filas en el formato `Nombre | Apellido | Correo`. Introduce una fila con un correo incorrecto, corrígela en la vista previa y verifica el usuario propuesto antes de confirmar. Abre el historial de la invitación. **Aceptada por SMTP** significa que el servicio de correo aceptó el envío. Comprueba la llegada con el buzón de ensayo.
2. Abre el enlace de activación desde el segundo dispositivo. Verifica el correo, elige la contraseña y configura el autenticador. En el portal, comprueba que la cuenta pasa a **Activada**. Para probar la renovación, usa una invitación de ensayo que haya vencido.
3. En **Equipos → Proyectos**, crea un espacio con una sala de Nextcloud Talk, programa una reunión y elige un responsable. Añade a los dos miembros. Comparte la sala y la carpeta con esas cuentas también en Nextcloud. El portal controla el acceso al espacio y Nextcloud controla el acceso a sus recursos.
4. Desde los dos dispositivos, abre la sala y comprueba que ambos reciben audio. Para telefonía IP, asigna las extensiones que correspondan, prueba el eco 600 y haz una llamada entre miembros. Al colgar, revisa el resumen del navegador. En **Operación y SLA**, consulta el periodo y la cobertura de cada indicador antes de interpretar el resultado.
5. En **Actas de reunión**, adjunta audio de ensayo, revisa el texto y apruébalo en el proyecto. Asigna el acuerdo a otro miembro y fija una fecha. Pregunta al asistente «¿Qué quedó pendiente y de dónde salió este acuerdo?». Abre el enlace, revisa el acuerdo y escucha el tramo cuando haya audio.
6. Completa la tarea desde el segundo dispositivo. Desde el primero, vuelve a abrir **Proyectos** y revisa el estado y su historial. Prueba el mismo enlace con la cuenta ajena y verifica que no puede abrir el acuerdo ni descargar el audio.
7. Prueba el cambio de integrantes. El portal muestra las tareas pendientes de quien va a salir y pide un responsable para continuar. Comprueba por separado las participaciones visibles en Talk y las comparticiones directas visibles en Archivos. Revisa con el propietario los permisos heredados, los grupos y los enlaces públicos antes de dar por retirado el acceso externo.

La prueba automatizada usa un almacenamiento temporal y proveedores de ensayo. Se puede ejecutar desde la carpeta de OpenPulse:

```sh
docker compose -p openpulse-lab run --rm --no-deps -T portal python - < portal/tests/flujo_expostem.py
```

La prueba con servidores reales usa contenedores temporales de PostgreSQL, Keycloak y Mailpit en una red de Docker sin salida a Internet. Comprueba que las invitaciones llegan a la bandeja de prueba, que los enlaces abren y que la cola entrega comunicados con STARTTLS. En macOS o Linux, después de construir la imagen del portal, ejecuta:

```sh
docker pull axllent/mailpit:v1.24.2
sh scripts/verificar-correo-expostem.sh
```

## La cola de comunicados

La vista previa fija el contenido y el conjunto de destinatarios. Si alguno cambia antes de confirmar, el portal pide que se revise de nuevo. Al publicar, el aviso queda visible en el portal y los correos permanecen en cola aunque se cierre la pantalla. En el historial puedes consultar el estado de cada destinatario y reintentar los envíos fallidos. Un envío **incierto** puede haber sido aceptado antes de que se perdiera la conexión. Comprueba ese caso antes de reenviarlo para evitar duplicados.

## Instalación privada para compartir

La configuración [compose.compartir.yml](../compose.compartir.yml) crea una instalación separada. Usa Keycloak en modo de producción con PostgreSQL, presenta un certificado válido para el DNS de Tailscale y publica los servicios web y de medios únicamente en la IPv4 de Tailscale. La consola de Keycloak no se sirve por el proxy compartido. Grafana, Uptime Kuma y Prometheus se consultan desde el equipo anfitrión. El perfil compartido usa telefonía web. Para Linphone se necesita una política y una publicación SIP independientes.

1. Habilita los certificados HTTPS en el tailnet y genera el certificado del **nombre del servidor que se va a compartir**. Guarda `cert.pem` y `key.pem` en un directorio privado de esa máquina. Renueva el certificado antes de que venza y recarga Caddy después de sustituirlo. [Certificados HTTPS de Tailscale](https://tailscale.com/docs/how-to/set-up-https-certificates)
2. Adapta el [ejemplo de política](tailscale.openpulse.example.json) en el panel de Tailscale. Usa integrantes reales, etiqueta el servidor y ejecuta las comprobaciones de acceso permitido y denegado. Si el tailnet tiene reglas amplias, ajústalas para ese destino. Las reglas de acceso se acumulan. [Referencia de permisos de Tailscale](https://tailscale.com/docs/reference/syntax/grants)
3. Prepara y levanta un proyecto nuevo. Usa otro equipo si el laboratorio ya ocupa los mismos puertos. Los nombres, IP y rutas de abajo son de ejemplo.

```sh
python3 setup.py init-config --compartir --host 100.100.100.100 \
  --dominio openpulse.example.ts.net --tls-dir /ruta/privada/tls --project openpulse-compartido
python3 setup.py bootstrap --compartir --project openpulse-compartido
python3 scripts/provisionar-admin.py --compartir --project openpulse-compartido
python3 setup.py update-portal --compartir --project openpulse-compartido
```

4. Configura el correo de la instalación compartida en su realm de Keycloak y en `.env.correo.compartir` para los comunicados. Si habilitas un proveedor externo de IA, usa `.env.chat.compartir`. Sirve estas credenciales desde los archivos privados correspondientes. El proyecto compartido tiene volúmenes separados del laboratorio.
5. Desde un dispositivo admitido en Tailscale, comprueba la confianza del certificado, la redirección de inicio de sesión, la apertura de documentos y una llamada con audio. Desde otra identidad del tailnet, comprueba la denegación de acceso. Valida también la recepción de un mensaje de ensayo y la apertura del enlace de activación desde el dispositivo de destino.

Para trasladar cuentas existentes, realiza antes un respaldo de Keycloak, Nextcloud y del volumen del portal. La migración de datos entre ambos perfiles requiere un ensayo y una ventana propia.
