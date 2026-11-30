# OpenPulse AI · Telefonía IP

Guía de implementación y evidencia para macOS y Windows. Base probada para aplicar el ZIP: rama `tester`, commit `565e36e19e37077a67b17dae4f6786934e89ec0b`. GitHub publica la rama con el nombre **tester**.

## Estado de las ramas

`tester` integra la página de inicio, modo oscuro, historial de IA, coturn y cambios de seguridad de `prueba`, y conserva los avances de chat y presencia. La comparación se hizo sobre los archivos de `tester` (`565e36e`) y `prueba` (`5078929`). GitHub indica que ambos historiales no tienen un ancestro común. Conviene aplicar los cambios sobre `tester` y evitar una fusión de historiales para esta entrega.

| Pendiente | Estado al revisar tester | Resultado del parche |
|---|---|---|
| Linphone con PJSIP | `chan_sip` ya estaba desactivado. Faltaba comprobar los clientes activos. | La comprobación de estado muestra módulos, contactos y rutas. El registro de cada cliente se verifica en la LAN. |
| Llamadas y MOS | El exportador consultaba canales activos. El script 2 desapareció de `tester`; en `prueba` contenía valores fijos. | El script 2 toma muestras reales al llamar al 600 y guarda datos brutos, CSV y cobertura. |
| Buzón y grupo | El plan tenía internos, 600 y 700. | Buzones propios, grupo 610 y consulta 620 por PIN. |
| Configuración SIP | Se generaban claves para altas nuevas, pero la base `pjsip.conf` seguía en Git. | Plantilla sin claves, archivos privados generados y eliminación del archivo anterior mediante `git rm`. |
| Captura de señalización | El informe de seguridad registraba la captura como no ejecutada. | Captura PCAP separada para UDP y TLS, lista para inspeccionar en Wireshark. |
| Informe y video | Ya existía la sección del teléfono WebRTC. | Texto de Telefonía IP y guion de evidencias al final de esta guía. |

## 1 · Aplicar el ZIP sobre tester

Usa Git, Docker Desktop con Compose v2 y Python 3.10 o posterior. Descomprime el ZIP de cambios en una carpeta aparte. Desde el repositorio, verifica el commit base y usa una rama de trabajo. Si el servidor cuenta con una instalación en uso, primero sigue el respaldo del paso 2.

### macOS · Terminal

```bash
git fetch origin tester
git switch -c telefonia-ta3 565e36e
git rev-parse --short HEAD
cp -R "/ruta/al/ZIP-extraido/openpulse/." openpulse/
git rm -- openpulse/asterisk/conf/pjsip.conf
git status --short
```

### Windows · PowerShell

```powershell
git fetch origin tester
git switch -c telefonia-ta3 565e36e
git rev-parse --short HEAD
Copy-Item 'C:\ruta\ZIP-extraido\openpulse\*' .\openpulse -Recurse -Force
Copy-Item 'C:\ruta\ZIP-extraido\openpulse\.gitignore' .\openpulse\.gitignore -Force
git rm -- openpulse/asterisk/conf/pjsip.conf
git status --short
```

`git rm` se ejecuta en la copia de trabajo Git. Si el archivo anterior contiene cambios locales, conserva antes una copia privada. Las claves del archivo histórico siguen accesibles en commits antiguos. Cambia las que se hayan usado en un entorno real y distribuye las nuevas por un canal privado.

## 2 · Preparar o actualizar Asterisk

### Instalación existente · Respaldo

Trabaja dentro de la carpeta `openpulse` desde la que se inició el proyecto y sustituye `openpulse-lab` por su nombre real, consultable con `docker compose ls -a`. Conserva el archivo `.env` y respalda la carpeta `asterisk/conf/generado` fuera del repositorio. Antes de recrear el contenedor, copia sus certificados y claves a la nueva carpeta persistente. Hazlo una sola vez si esa carpeta todavía no contiene el par TLS correcto.

**macOS**

```bash
cd openpulse
P=openpulse-lab
mkdir -p asterisk/conf/generado/keys
chmod 700 asterisk/conf/generado/keys
docker compose -p "$P" cp asterisk:/etc/asterisk/keys/. asterisk/conf/generado/keys/
chmod -R go-rwx asterisk/conf/generado/keys
```

**Windows**

```powershell
Set-Location .\openpulse
$P = 'openpulse-lab'
New-Item -ItemType Directory -Force asterisk\conf\generado\keys | Out-Null
docker compose -p $P cp asterisk:/etc/asterisk/keys/. asterisk/conf/generado/keys/
```

En Windows conserva `generado` en una carpeta con acceso restringido a las cuentas administradoras del proyecto. Si el contenedor anterior ya no existe, restaura el respaldo del par TLS o prepara un certificado nuevo y vuelve a validar su confianza en los clientes.

### Instalación existente · Actualización

En `.env`, deja `ASTERISK_PJSIP_FILE=./asterisk/conf/generado/pjsip.base.conf` u omite esa variable para usar la ruta predeterminada. Si ya tienes un `pjsip.base.conf` generado por la rama, se reutiliza. Si el contenedor usaba el antiguo archivo versionado, se generan nuevas claves para 1001–1005 y deberás registrarlas en Linphone. Un PJSIP personalizado requiere migrar sus ajustes privados a la ruta generada antes de recrear el servicio.

**macOS**

```bash
python3 setup.py prepare-telephony --project "$P"
docker compose -p "$P" config -q
docker compose -p "$P" up -d --build --no-deps asterisk
docker compose -p "$P" ps asterisk
```

**Windows**

```powershell
py -3 setup.py prepare-telephony --project $P
docker compose -p $P config -q
docker compose -p $P up -d --build --no-deps asterisk
docker compose -p $P ps asterisk
```

Los buzones se almacenan en el volumen `asterisk_voicemail` del proyecto. Conserva ese volumen y `generado` en actualizaciones. Evita `docker compose down -v`.

### Instalación nueva

Entra a `openpulse`. Usa la IPv4 LAN del servidor, no la del ejemplo, y un nombre de proyecto nuevo. El comando `bootstrap` genera las configuraciones de telefonía y arranca la plataforma.

**macOS**

```bash
cd openpulse
P=openpulse-lab
python3 setup.py init-config --host 192.168.1.20 --project "$P"
python3 setup.py bootstrap --project "$P"
```

**Windows**

```powershell
Set-Location .\openpulse
$P = 'openpulse-lab'
py -3 setup.py init-config --host 192.168.1.20 --project $P
py -3 setup.py bootstrap --project $P
```

## 3 · Registro, grupo y buzón

1. **Configura Linphone.** Usa una extensión 1001–1005 y su clave de `asterisk/conf/generado/credenciales-sip.txt`. En la prueba ordinaria usa **TLS 5061** y un servidor cuyo nombre o IP coincida con el certificado. Verifica la huella del certificado público y su confianza en el cliente antes de conectar. La CA HTTPS del portal y el certificado SIP pueden ser distintos.
2. **Comprueba registros.** Arranca Linphone y el teléfono web. Ejecuta `estado` en el servidor. Espera ver los contactos de Linphone y, al activar el teléfono web, los `w100x` correspondientes. Si un contacto aparece como `NonQual`, comprueba además que recibe una llamada. La salida del módulo debe mostrar cero coincidencias para `chan_sip.so`.
3. **Prueba el grupo.** Desde 1004 o 1005 marca **610**. Deben timbrar los dispositivos registrados de **1001, 1002 y 1003**. Contesta en uno y confirma que dejan de timbrar los demás. Repite sin contestar para dejar un mensaje en el buzón 610.
4. **Prueba un buzón individual.** Llama a otra extensión y deja que expire el timbrado. Graba un mensaje breve. Desde un equipo autenticado marca **620**, ingresa el número de buzón y el PIN de `asterisk/conf/generado/credenciales-buzon.txt`. Verifica que se reproduce la grabación. Comparte el PIN de 610 únicamente con quienes gestionan ese buzón.
5. **Prueba el portal en Edge.** Abre `https://IP_DEL_SERVIDOR:8445/` con la CA confiable de la instalación, inicia sesión y permite el micrófono para ese sitio. En **Telefonía**, comprueba que la extensión web está en línea, llama al **600** y escucha el retorno. En una segunda prueba llama a un Linphone registrado y verifica audio en ambos sentidos.

**macOS**

```bash
python3 scripts/2_mediciones_completas_sla.py --project "$P" estado
```

**Windows**

```powershell
py -3 scripts/2_mediciones_completas_sla.py --project $P estado
```

| Número | Función |
|---|---|
| 1001–1005 | Llamada interna con buzón individual cuando nadie contesta o la extensión está ocupada o no disponible. |
| 600 | Eco para verificar audio y reunir muestras RTCP. |
| 610 | Grupo de llamada; buzón compartido si nadie responde. |
| 620 | Menú de consulta de buzones, con número y PIN. |
| 700 | Sonda existente de tres segundos. |

## 4 · Llamadas reales y MOS

Desde otro terminal, inicia el script 2 y usa el endpoint del equipo que origina la llamada, por ejemplo `w1004` en el portal o `1004` en Linphone. Cuando el programa lo indique, llama al **600**, habla y mantén el eco activo durante la ventana indicada. Cuelga antes de iniciar la siguiente repetición.

**macOS**

```bash
python3 scripts/2_mediciones_completas_sla.py --project "$P" medir \
  --endpoint w1004 --llamadas 1 --segundos 35
```

**Windows**

```powershell
$S = 'scripts/2_mediciones_completas_sla.py'
py -3 $S --project $P medir --endpoint w1004 --llamadas 1 --segundos 35
```

Usa primero una llamada para validar el flujo. Para la batería cambia a `--llamadas 20` y sigue las indicaciones. El programa guarda las salidas de `pjsip show channelstats` y la última muestra válida de cada canal en `resultados/telefonia-privado/`. Reporta cobertura y porcentaje de muestras medibles que cumplen jitter ≤30 ms, pérdida ≤1 %, RTT ≤300 ms y MOS estimado ≥4,0. El MOS usa una aproximación del modelo E para G.711; con otros códecs se registran los datos disponibles sin calcular MOS. Una muestra sin RTP bidireccional o RTT reportado queda sin puntaje. La voz debe mantenerse activa durante la prueba y conviene verificar que G.711 (PCMU o PCMA) fue negociado. Estas muestras caracterizan el ensayo de voz. El SLA global requiere su propia ventana de observación.

## 5 · Captura UDP y TLS

Haz dos llamadas controladas al 600 desde Linphone en la LAN de laboratorio. En la primera usa SIP-UDP (puerto del servidor **5070**) y en la segunda SIP-TLS (**5061**). Para la captura TLS inicia una conexión nueva para que también se vea el saludo TLS. El script trabaja dentro de Asterisk, donde los puertos de captura son **5060/UDP** y **5061/TCP**.

**macOS**

```bash
python3 scripts/2_mediciones_completas_sla.py --project "$P" capturar --protocolo udp
python3 scripts/2_mediciones_completas_sla.py --project "$P" capturar --protocolo tls
```

**Windows**

```powershell
py -3 scripts/2_mediciones_completas_sla.py --project $P capturar --protocolo udp
py -3 scripts/2_mediciones_completas_sla.py --project $P capturar --protocolo tls
```

Abre los dos PCAP en Wireshark. En el primero aplica `sip` y muestra el método y el código de respuesta de una transacción. En el segundo usa `tls && tcp.port == 5061` y muestra la sesión TLS y los registros cifrados. Si Wireshark solo lista TCP, selecciona **Decode As → TLS** y vuelve a filtrar. Esta comparación acredita el cifrado de señalización. La protección de audio requiere verificar SRTP por separado. Conserva los PCAP en privado. Para el informe y el video oculta direcciones, encabezados de autenticación y cualquier material criptográfico del SDP antes de compartir imágenes.

## 6 · Texto para el informe

La plataforma usa Asterisk con PJSIP para la telefonía de escritorio y el teléfono integrado en el portal. Linphone registra las extensiones internas por SIP-TLS y el portal registra las extensiones web por WSS. Las llamadas a los internos timbran en ambos clientes registrados. Si la llamada queda sin atención, la central deriva al buzón correspondiente. El grupo 610 timbra simultáneamente en tres extensiones y cuenta con un buzón propio. El menú 620 permite consultar los mensajes por número de buzón y PIN. La calidad de voz se evalúa con llamadas al eco 600, muestras RTCP y una estimación de MOS para G.711. Las capturas de UDP y TLS permiten comparar el tratamiento de la señalización.

Completa la sección de resultados con fecha, commit desplegado, clientes registrados, llamadas intentadas y medibles, mediana o media de MOS y número que cumple los umbrales. Inserta una captura de los contactos, una del portal en llamada y el contraste UDP/TLS. Consigna las incidencias de los clientes o del códec junto a los datos.

## 7 · Guion de video

| Tiempo | Imagen y narración |
|---|---|
| 0:00–0:20 | Mostrar contactos PJSIP, el número de extensión web y el registro de Linphone. |
| 0:20–0:45 | Llamar al 600 desde Edge, escuchar el eco y mostrar la muestra en la terminal. |
| 0:45–1:10 | Marcar 610, mostrar el timbrado en más de un cliente y consultar por 620 un mensaje ya dejado. |
| 1:10–1:35 | Comparar UDP y TLS en Wireshark con las capturas tratadas para difusión. |
| 1:35–1:50 | Presentar la cobertura de medición, los umbrales y los resultados realmente observados. |

## Verificación de esta entrega

Se ejecutó Asterisk 20.6 en Docker Desktop sobre macOS, en un proyecto aislado. Dos clientes SIP de laboratorio se registraron por UDP y TLS con `chan_sip` desactivado. Se comprobó la grabación en el buzón de grupo 610 y en el individual 1003. Ambos WAV y el certificado conservaron sus huellas SHA-256 al recrear el servicio. En otra llamada al 610 timbraron 1001 y 1002 en paralelo y 1001 contestó.

| Prueba de eco | Paquetes RX/TX | Pérdida | Jitter / RTT | MOS estimado |
|---|---|---|---|---|
| SIP-UDP al 600 | 1263 / 1263 | 0 % | 2 / 1 ms | 4,40 |
| SIP-TLS al 600 | 1277 / 1277 | 0 % | 2 / 1 ms | 4,40 |

La captura UDP contenía el INVITE legible y la captura TLS mostró registros de aplicación cifrados. Los valores caracterizan dos llamadas controladas en Docker. Queda por repetir la comprobación con los equipos Linphone y el portal en la red final, ejecutar la batería completa y grabar el video de entrega. Las instrucciones de PowerShell se incluyen para esa ejecución en Windows.

## Referencias

- [Documentación de buzón de voz de Asterisk](https://docs.asterisk.org/Configuration/Applications/Voicemail/)
- [Implementación de métricas de voz en Asterisk](https://docs.asterisk.org/Deployment/Media-Experience-Score/Asterisk-MES-Implementation/)
- [Formato del comando de estadísticas en Asterisk 20](https://github.com/asterisk/asterisk/blob/20/channels/pjsip/cli_commands.c)
- [Filtros de captura de Wireshark](https://www.wireshark.org/docs/wsug_html_chunked/ChCapCaptureFilterSection.html)
