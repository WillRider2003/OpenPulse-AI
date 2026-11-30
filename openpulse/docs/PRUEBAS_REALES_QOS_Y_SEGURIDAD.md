# Pruebas reales de QoS y ciberseguridad

Las versiones anteriores de `qos_experimento_ab.sh` y `hardening_security.sh` **imprimían resultados
escritos en el propio script** (pérdida, jitter, MOS, una IP "atacante" agregada a mano y una alerta de
Wazuh que no existía). Además, `sla_exporter.py` publicaba en Grafana un **MOS fijo de 4.39** aunque no
hubiera llamadas. Se reemplazaron por pruebas que **miden de verdad**.

| Antes | Ahora |
|---|---|
| Resultados de "Llamada A/B" escritos en el script | `4_qos_experimento_real.ps1`: tráfico real por un enlace congestionado y medición en el receptor |
| IP atacante agregada a mano a la lista negra | `5_seguridad_hacking_etico_real.ps1`: ataques reales desde contenedores; fail2ban bloquea por sí mismo |
| fail2ban instalado pero nunca iniciado | fail2ban arranca con el contenedor y bloquea en nftables |
| Límite de tasa global (un atacante afectaba a todos) | Límite de **30 mensajes SIP/s por IP de origen** |
| MOS 4.39 fijo en Grafana | MOS calculado de las llamadas activas (`pjsip show channelstats`); sin llamadas, no se publica |
| "KPIs de colaboración" sin rótulo | Siguen en el tablero, pero rotulados como **estimación** a partir de la latencia HTTP |

## 1. Experimento A/B de QoS

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\4_qos_experimento_real.ps1
```

1. Limita la salida de Asterisk a 10 Mbit/s y la congestiona con 25 Mbit/s de tráfico de mejor
   esfuerzo, en ráfagas como una descarga real.
2. Envía al mismo tiempo un flujo de voz G.711 (50 paquetes/s de 172 bytes, DSCP EF 46).
3. **Escenario A:** una sola cola FIFO. **Escenario B:** HTB con prioridad estricta para EF.
4. Un receptor en un contenedor temporal calcula, a partir de los paquetes recibidos: pérdida, retardo,
   jitter (RFC 3550), Factor R y MOS (ITU-T G.107).
5. Restaura las colas de operación y guarda un reporte en `resultados\qos_ab_<fecha>.md`.

**Resultado de validación** (entorno de desarrollo Linux con la misma configuración tc; en el V305
los valores exactos variarán):

| Indicador | Meta SLA | Sin QoS (FIFO) | Con QoS (HTB + EF) |
|---|---|---|---|
| Pérdida de voz | ≤ 1 % | 0,8 % | **0 %** |
| Retardo promedio | — | 69,0 ms | **0,17 ms** |
| Retardo máximo | — | 152,2 ms | **1,8 ms** |
| Jitter (RFC 3550) | ≤ 30 ms | 8,13 ms | **0,08 ms** |
| MOS | ≥ 4,0 | 4,25 | **4,40** |

La voz marcada EF **se salta la cola** que forma el tráfico de mejor esfuerzo cuando el enlace se satura.

⚠️ Durante el experimento (≈ 1 minuto) la salida de Asterisk queda limitada a 10 Mbit/s.
No lo ejecutes en medio de una llamada de la demo.

## 2. Hacking ético con ataques reales

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\5_seguridad_hacking_etico_real.ps1
```

Con `-ConCaptura` se agrega una captura real de tráfico mientras llamas con Linphone, primero por UDP y
luego por TLS, para comparar si las claves SRTP (`a=crypto`) son visibles.

Los atacantes son **contenedores temporales dentro de la red Docker del proyecto** y atacan **solo la
central propia**. Se atacó la **extensión señuelo 9999**, creada por `setup.ps1`, que usa el mismo patrón de
clave que las extensiones reales y está en el contexto bloqueado `[default]`: aunque se comprometa, no
puede llamar. Así ningún Linphone del equipo pierde su registro durante la prueba.

**Resultado de validación** (Asterisk 20.6, la misma versión del V305):

| Prueba | Sin defensa | Con defensa |
|---|---|---|
| Fuerza bruta SIP (Digest MD5 real) | Clave encontrada en el intento 8 → **cuenta comprometida** (`200 OK`) | 3 intentos fallidos → **fail2ban bloquea**; el intento 4 ya no recibe respuesta |
| Inundación de 300 OPTIONS | 300 respuestas | **10** respuestas (ráfaga permitida); nftables descartó 290 paquetes |

**Hallazgo:** la clave seguía el patrón `Clave<extensión>!`, el mismo de las extensiones reales, y un
diccionario corto la encontró. **Recomendación:** claves aleatorias largas por extensión, además de
fail2ban y el límite de tasa.

**Hallazgo adicional:** fail2ban también bloquea a quien prueba extensiones inexistentes ("No matching
endpoint"), que es el comportamiento de escáneres como SIPVicious `svmap`.

## 3. Limitación conocida: Docker Desktop

En Docker Desktop (Windows), las conexiones que llegan desde la LAN del laboratorio pueden aparecer
dentro del contenedor con la IP de la puerta de enlace de Docker y no con la IP real del equipo.
Bloquear esa IP dejaría sin servicio a **todos** los teléfonos. Por eso fail2ban **excluye** la puerta
de enlace y la red interna de Docker Desktop (`192.168.65.0/24`).

Consecuencia: en el V305, fail2ban bloquea a atacantes dentro de la red Docker, como en la prueba,
pero no a un atacante de la LAN. En un servidor Linux en producción (red del host) sí se ve y se
bloquea la IP real. Esta limitación debe declararse en el informe.

Para desbloquear todo manualmente:

```powershell
docker compose exec asterisk fail2ban-client unban --all
```

## 4. Archivos

| Archivo | Función |
|---|---|
| `asterisk/scripts/qos_lab.py` | Emisor (voz EF + carga) y receptor que mide pérdida, retardo, jitter y MOS |
| `asterisk/scripts/qos_tc.sh` | Perfiles de colas: `fifo`, `qos` y `produccion` |
| `asterisk/scripts/ataque_sip_lab.py` | Auditor de laboratorio: fuerza bruta Digest e inundación |
| `asterisk/scripts/nft_seguridad.nft`, `nft_antiflood.nft`, `seguridad_nft.sh` | Firewall: lista negra y límite por IP |
| `asterisk/fail2ban/` | Jail `asterisk` y acción que bloquea en nftables |
| `asterisk/conf/logger.conf` | `messages.log` (para fail2ban) y `security.log` (auditoría) |
| `scripts/4_qos_experimento_real.ps1` | Orquestador del experimento A/B |
| `scripts/5_seguridad_hacking_etico_real.ps1` | Orquestador de las pruebas de seguridad |
