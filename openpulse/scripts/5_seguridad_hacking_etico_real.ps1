# =====================================================================
#  OpenPulse AI - Hacking etico con ataques REALES (antes vs despues)
#  Uso (desde la carpeta openpulse):
#    powershell -ExecutionPolicy Bypass -File .\scripts\5_seguridad_hacking_etico_real.ps1
#    (opcional) -ConCaptura   captura real del trafico SIP mientras llamas con Linphone
#
#  ETICA: todos los ataques se lanzan desde contenedores temporales dentro de la red Docker del
#  proyecto y SOLO contra la central propia (asterisk). Nunca contra la red de la PUCP.
#
#  Pruebas:
#   1. Senalizacion: handshake TLS real en :5061 (y, con -ConCaptura, captura real de SIP en UDP vs TLS)
#   2. Fuerza bruta SIP (Digest real) contra la extension senuelo 9999:
#        ANTES  : fail2ban no protege a ese atacante -> se mide si encuentra la clave
#        DESPUES: fail2ban activo con otro atacante  -> se mide en que intento queda bloqueado
#   3. Inundacion SIP (300 OPTIONS): sin y con el limite de 30 mensajes/s por IP de nftables
#  Todo lo que se reporta es la respuesta real del servidor (o su silencio).
# =====================================================================
param([switch]$ConCaptura)
$ErrorActionPreference = "Continue"   # en PS 5.1, "Stop" corta el script ante cualquier aviso de docker en stderr
Set-Location (Split-Path -Parent $PSScriptRoot)

function Titulo($t) { Write-Host ""; Write-Host "==> $t" -ForegroundColor Cyan }
function Ast { docker compose exec -T asterisk @args }
function IpDe($c) { (docker inspect -f '{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}' $c).Trim() }
function Atacar($contenedor, [string[]]$argumentos) {
    $salida = docker exec $contenedor python /s/ataque_sip_lab.py @argumentos 2>&1
    $salida | Where-Object { $_ -notmatch '^RESULTADO ' } | ForEach-Object { Write-Host "    $_" }
    $linea = $salida | Where-Object { $_ -match '^RESULTADO ' } | Select-Object -Last 1
    return ($linea -replace '^RESULTADO ', '') | ConvertFrom-Json
}

$idAst = (docker compose ps -q asterisk)
if (-not $idAst) { Write-Host "El contenedor de Asterisk no esta corriendo." -ForegroundColor Red; exit 1 }
$red = (docker inspect -f '{{range $k, $v := .NetworkSettings.Networks}}{{$k}} {{end}}' $idAst).Trim().Split(" ")[0]
$scripts = (Resolve-Path ".\asterisk\scripts").Path
$pong = (Ast fail2ban-client ping 2>&1) -join " "
if ($pong -notmatch "pong") {
    Write-Host "fail2ban no esta activo en Asterisk. Recrea el contenedor y vuelve a intentar:" -ForegroundColor Red
    Write-Host "  docker compose up -d --force-recreate asterisk"
    exit 1
}
$sinSenuelo = ((Ast asterisk -rx "pjsip show endpoint 9999") -join " ") -match "Unable to find"
if ($sinSenuelo) {
    Write-Host "Falta la extension senuelo 9999. Ejecuta de nuevo setup.ps1 para generarla." -ForegroundColor Red
    exit 1
}

# ----------------------------------------------------------------- 1. senalizacion
Titulo "PRUEBA 1 - Senalizacion cifrada (SIP-TLS :5061)"
Ast sh -c "openssl s_client -connect 127.0.0.1:5061 </dev/null 2>/dev/null | grep -E 'subject=|Protocol|Cipher'" | ForEach-Object { "    $_" }
$crypto = 0; $sipTls = -1
if ($ConCaptura) {
    Write-Host "  Tienes 25 s: llama desde Linphone usando transporte UDP (ej. al 600)..." -ForegroundColor Yellow
    $udp = Ast sh -c "timeout 25 tcpdump -i any -A -s0 -l udp port 5060 2>/dev/null"
    $lineas = $udp | Select-String -Pattern "a=crypto"
    $crypto = @($lineas).Count
    Write-Host "  SIP sobre UDP: lineas 'a=crypto' (claves SRTP) visibles en claro: $crypto"
    $lineas | Select-Object -First 2 | ForEach-Object { "    " + ($_.Line.Trim() -replace 'inline:(.{6}).*', 'inline:$1... (recortada)') }
    Write-Host "  Ahora tienes 25 s: llama desde Linphone usando transporte TLS (:5061)..." -ForegroundColor Yellow
    $tls = Ast sh -c "timeout 25 tcpdump -i any -A -s0 -l tcp port 5061 2>/dev/null"
    $sipTls = @($tls | Select-String -Pattern "SIP/2.0|a=crypto").Count
    Write-Host "  SIP sobre TLS: lineas SIP o 'a=crypto' legibles en la captura: $sipTls (deberia ser 0)"
}

# ----------------------------------------------------------------- 2. fuerza bruta
Titulo "PRUEBA 2 - Fuerza bruta SIP contra la extension senuelo 9999"
docker rm -f sip-auditor-a sip-auditor-b 2>$null | Out-Null
docker run -d --name sip-auditor-a --network $red --mount "type=bind,source=$scripts,target=/s,readonly" python:3.12.7-slim sleep 900 | Out-Null
$ipA = IpDe "sip-auditor-a"
Ast fail2ban-client set asterisk addignoreip $ipA | Out-Null
Write-Host "  ANTES - atacante $ipA sin proteccion de fail2ban:" -ForegroundColor Yellow
$antes = Atacar "sip-auditor-a" @("fuerza-bruta", "--objetivo", "asterisk", "--ext", "9999")
Ast fail2ban-client set asterisk delignoreip $ipA | Out-Null

docker run -d --name sip-auditor-b --network $red --mount "type=bind,source=$scripts,target=/s,readonly" python:3.12.7-slim sleep 900 | Out-Null
$ipB = IpDe "sip-auditor-b"
Write-Host "  DESPUES - atacante nuevo $ipB con fail2ban activo (3 fallos = bloqueo 1 h):" -ForegroundColor Yellow
$despues = Atacar "sip-auditor-b" @("fuerza-bruta", "--objetivo", "asterisk", "--ext", "9999", "--pausa", "1.2")
Write-Host "  Evidencia real:" -ForegroundColor DarkGray
Ast fail2ban-client status asterisk | Select-String "banned|Banned" | ForEach-Object { "    " + $_.Line.Trim() }
Ast nft list set inet openpulse_security sip_blacklist | Select-String "elements" | ForEach-Object { "    " + $_.Line.Trim() }
Ast nft list chain inet openpulse_security input | Select-String "fail2ban" | ForEach-Object { "    " + $_.Line.Trim() }

# ----------------------------------------------------------------- 3. inundacion
Titulo "PRUEBA 3 - Inundacion SIP: 300 mensajes OPTIONS"
Ast fail2ban-client set asterisk unbanip $ipB | Out-Null
Ast sh /opt/openpulse/scripts/seguridad_nft.sh sin_antiflood | Out-Null
Write-Host "  SIN limite de tasa:" -ForegroundColor Yellow
$floodSin = Atacar "sip-auditor-b" @("inundacion", "--objetivo", "asterisk", "--ext", "9999", "--n", "300")
Ast sh /opt/openpulse/scripts/seguridad_nft.sh con_antiflood | Out-Null
Start-Sleep -Seconds 2
Write-Host "  CON limite de 30 mensajes/s por IP (nftables):" -ForegroundColor Yellow
$floodCon = Atacar "sip-auditor-b" @("inundacion", "--objetivo", "asterisk", "--ext", "9999", "--n", "300")
Ast nft list chain inet openpulse_security antiflood | Select-String "SIP UDP" | ForEach-Object { "    " + $_.Line.Trim() }

# ----------------------------------------------------------------- limpieza y reporte
Titulo "Limpieza"
Ast fail2ban-client set asterisk unbanip $ipA 2>$null | Out-Null
docker rm -f sip-auditor-a sip-auditor-b | Out-Null
Write-Host "  Contenedores atacantes eliminados y bloqueos de laboratorio retirados."

$fecha = Get-Date -Format "yyyy-MM-dd_HH-mm"
New-Item -ItemType Directory -Force -Path "resultados" | Out-Null
$archivo = "resultados\seguridad_$fecha.md"
$capturaTxt = if ($ConCaptura) { "| Claves SRTP (a=crypto) visibles en SIP-UDP | $crypto lineas | - |`n| Lineas SIP legibles en SIP-TLS | - | $sipTls |" } else { "| Captura de trafico | no ejecutada (usar -ConCaptura) | |" }
@"
# Hacking etico con ataques reales ($fecha)

Atacantes: contenedores temporales en la red Docker del proyecto, contra la central propia. Extension auditada: 9999 (senuelo, contexto bloqueado).

| Prueba | Antes (sin defensa) | Despues (con defensa) |
|---|---|---|
| Fuerza bruta SIP (Digest) | $($antes.intentos) intentos; clave encontrada: $(if ($antes.comprometida) { "SI (cuenta comprometida)" } else { "no" }) | $($despues.intentos) intentos; bloqueado por fail2ban: $(if ($despues.bloqueado) { "SI" } else { "no" }); clave encontrada: $(if ($despues.comprometida) { "SI" } else { "no" }) |
| Inundacion de 300 OPTIONS | $($floodSin.respuestas) respuestas del servidor | $($floodCon.respuestas) respuestas (el resto descartado por nftables) |
$capturaTxt

Hallazgo: la clave de la extension seguia el patron "Clave<extension>!", el mismo de las extensiones reales.
Un diccionario corto la encuentra si no hay bloqueo. Recomendacion: claves aleatorias largas por extension
y mantener fail2ban + limite de tasa.
"@ | Set-Content $archivo -Encoding UTF8
Titulo "Resumen"
Write-Host ("  Fuerza bruta : antes comprometida={0} | despues bloqueado={1} en {2} intentos" -f $antes.comprometida, $despues.bloqueado, $despues.intentos)
Write-Host ("  Inundacion   : {0} respuestas sin limite -> {1} con limite" -f $floodSin.respuestas, $floodCon.respuestas)
Write-Host "  Reporte guardado en $archivo" -ForegroundColor Green
