# =====================================================================
#  OpenPulse AI - Medicion REAL de latencia de Chat y Presencia (SLA)
#  Uso (desde la carpeta openpulse):
#    powershell -ExecutionPolicy Bypass -File .\scripts\7_medir_chat_presencia_real.ps1
#
#  Que mide (con reloj real contra Nextcloud Talk y User Status API):
#   1. Entrega de 20 mensajes reales de chat en Nextcloud Talk:
#      avallejo envia -> wantaurco recibe por OCS API -> se calcula min, prom, p95, max.
#      Umbral SLA: p95 <= 2.0 s.
#   2. Propagacion de 20 cambios reales de presencia (online / dnd / away):
#      avallejo cambia su estado -> wantaurco consulta /statuses -> se calcula min, prom, p95, max.
#      Umbral SLA: <= 5.0 s.
#   3. Guarda un reporte verificable en resultados\chat_presencia_<fecha>.md.
# =====================================================================
param(
    [string]$Emisor = "avallejo",
    [string]$Receptor = "wantaurco",
    [int]$Muestras = 20,
    [string]$BaseUrl = ""
)
$ErrorActionPreference = "Continue"
Set-Location (Split-Path -Parent $PSScriptRoot)

function Titulo($t) { Write-Host ""; Write-Host "==> $t" -ForegroundColor Cyan }
function Hora { (Get-Date).ToString("HH:mm:ss") }

# Leer .env
$cfg = @{}
if (Test-Path ".env") {
    foreach ($l in Get-Content ".env") {
        if ($l -match '^\s*([A-Za-z_]+)\s*=\s*(.*)$') { $cfg[$matches[1]] = $matches[2].Trim() }
    }
}
$ip = $cfg["HOST_IP"]
$clave = $cfg["USERS_PASSWORD"]; if (-not $clave) { $clave = "OpenPulse2026!" }

# Detectar URL alcanzable de Nextcloud (prueba HOST_IP y si Windows bloquea hairpin VPN cae a localhost)
if ([string]::IsNullOrWhiteSpace($BaseUrl)) {
    $candidatas = @()
    if (-not [string]::IsNullOrWhiteSpace($ip)) { $candidatas += "http://${ip}:8080" }
    $candidatas += "http://localhost:8080"
    foreach ($u in $candidatas) {
        $code = & curl.exe -s -o NUL -w "%{http_code}" --max-time 3 "$u/status.php"
        if (("$code").Trim() -eq "200") { $BaseUrl = $u; break }
    }
}
if ([string]::IsNullOrWhiteSpace($BaseUrl)) {
    Write-Host "  [!] No se pudo conectar a Nextcloud en :8080. Verifica que el contenedor este arriba." -ForegroundColor Red
    exit 1
}
Write-Host "OpenPulse AI - Medicion real de Chat y Presencia contra $BaseUrl" -ForegroundColor Green
Write-Host "Emisor: $Emisor | Receptor: $Receptor | Muestras por prueba: $Muestras"

function Ocs {
    param(
        [string]$Usuario,
        [string]$Metodo,
        [string]$Ruta,
        [hashtable]$Campos = $null
    )
    $args = @(
        "-s", "--max-time", "10",
        "-u", "${Usuario}:$clave",
        "-X", $Metodo,
        "-H", "OCS-APIRequest: true",
        "-H", "Accept: application/json"
    )
    if ($Campos) {
        foreach ($k in $Campos.Keys) {
            $args += @("--data-urlencode", "$k=$($Campos[$k])")
        }
    }
    $raw = & curl.exe @args "$BaseUrl$Ruta"
    $txt = ($raw -join "`n").Trim()
    if ([string]::IsNullOrWhiteSpace($txt)) { return $null }
    try { return ($txt | ConvertFrom-Json) } catch { return $null }
}

function Estadisticas([double[]]$valores) {
    $ord = $valores | Sort-Object
    $n = $ord.Count
    $min = [math]::Round($ord[0], 3)
    $max = [math]::Round($ord[$n - 1], 3)
    $prom = [math]::Round(($ord | Measure-Object -Average).Average, 3)
    $idx95 = [math]::Max(0, [math]::Min($n - 1, [int][math]::Ceiling(0.95 * $n) - 1))
    $p95 = [math]::Round($ord[$idx95], 3)
    return [PSCustomObject]@{ Min = $min; Prom = $prom; P95 = $p95; Max = $max }
}

# ----------------------------------------------------------------- 1. Preparar sala Talk
Titulo "1. Preparando sala de prueba en Nextcloud Talk"
$nombreSala = "Medicion SLA Chat"
$token = $null

$salasResp = Ocs -Usuario $Emisor -Metodo "GET" -Ruta "/ocs/v2.php/apps/spreed/api/v4/room"
if ($salasResp -and $salasResp.ocs -and $salasResp.ocs.data) {
    foreach ($s in $salasResp.ocs.data) {
        if ($s.displayName -eq $nombreSala) { $token = $s.token; break }
    }
}
if (-not $token) {
    $creada = Ocs -Usuario $Emisor -Metodo "POST" -Ruta "/ocs/v2.php/apps/spreed/api/v4/room" -Campos @{
        roomType = "2"
        roomName = $nombreSala
    }
    if ($creada -and $creada.ocs -and $creada.ocs.data -and $creada.ocs.data.token) {
        $token = $creada.ocs.data.token
    }
}
if (-not $token) {
    Write-Host "  [!] No se pudo crear ni ubicar la sala '$nombreSala' en Nextcloud Talk." -ForegroundColor Red
    exit 1
}
# Asegurar que el receptor participa en la sala
Ocs -Usuario $Emisor -Metodo "POST" -Ruta "/ocs/v2.php/apps/spreed/api/v4/room/$token/participants" -Campos @{
    newParticipant = $Receptor
    source         = "users"
} | Out-Null

Write-Host "  [$(Hora)] Sala lista: '$nombreSala' (token: $token)"

# ----------------------------------------------------------------- 2. Medicion real de chat
Titulo "2. Midiendo latencia de entrega de $Muestras mensajes reales ($Emisor -> $Receptor)"
$tiemposChat = New-Object System.Collections.Generic.List[double]
$filasChat = New-Object System.Collections.Generic.List[string]

for ($i = 1; $i -le $Muestras; $i++) {
    $marca = "SLA-CHAT-$i-$(Get-Date -Format 'HHmmssfff')"
    $sw = [Diagnostics.Stopwatch]::StartNew()
    $env = Ocs -Usuario $Emisor -Metodo "POST" -Ruta "/ocs/v2.php/apps/spreed/api/v1/chat/$token" -Campos @{
        message = $marca
    }
    $recibido = $false
    while ($sw.Elapsed.TotalSeconds -lt 15) {
        $lec = Ocs -Usuario $Receptor -Metodo "GET" -Ruta "/ocs/v2.php/apps/spreed/api/v1/chat/${token}?lookIntoFuture=0&limit=5"
        if ($lec -and $lec.ocs -and $lec.ocs.data) {
            foreach ($m in $lec.ocs.data) {
                if ($m.message -eq $marca) { $recibido = $true; break }
            }
        }
        if ($recibido) { break }
        Start-Sleep -Milliseconds 30
    }
    $sw.Stop()
    if (-not $recibido) {
        Write-Host "  [!] Mensaje #$i no fue recibido por $Receptor en 15 s." -ForegroundColor Red
        exit 1
    }
    $seg = [math]::Round($sw.Elapsed.TotalSeconds, 3)
    $ms = [math]::Round($sw.Elapsed.TotalMilliseconds, 1)
    $tiemposChat.Add($seg)
    $filasChat.Add("| $i | $Emisor -> $Receptor | ``$marca`` | $ms ms ($seg s) |")
    Write-Host ("  [{0}] Mensaje {1,2}/{2}: {3,6} ms ({4} s)" -f (Hora), $i, $Muestras, $ms, $seg)
    Start-Sleep -Milliseconds 120
}
$estChat = Estadisticas $tiemposChat.ToArray()
$cumpleChat = $estChat.P95 -le 2.0
Write-Host ("  Resultado Chat -> Min: {0} s | Prom: {1} s | p95: {2} s | Max: {3} s | SLA <= 2.0 s: {4}" -f $estChat.Min, $estChat.Prom, $estChat.P95, $estChat.Max, $(if ($cumpleChat) { "CUMPLE" } else { "NO CUMPLE" })) -ForegroundColor $(if ($cumpleChat) { "Green" } else { "Red" })

# ----------------------------------------------------------------- 3. Medicion real de presencia
Titulo "3. Midiendo propagacion de $Muestras cambios reales de presencia ($Emisor -> $Receptor)"
# Estado inicial conocido para garantizar transicion real desde el cambio #1
Ocs -Usuario $Emisor -Metodo "PUT" -Ruta "/ocs/v2.php/apps/user_status/api/v1/user_status/status" -Campos @{ statusType = "online" } | Out-Null
Start-Sleep -Milliseconds 300

$cicloEstados = @("dnd", "away", "online")
$tiemposPres = New-Object System.Collections.Generic.List[double]
$filasPres = New-Object System.Collections.Generic.List[string]

for ($i = 1; $i -le $Muestras; $i++) {
    $estadoObj = $cicloEstados[($i - 1) % $cicloEstados.Count]
    $sw = [Diagnostics.Stopwatch]::StartNew()
    Ocs -Usuario $Emisor -Metodo "PUT" -Ruta "/ocs/v2.php/apps/user_status/api/v1/user_status/status" -Campos @{
        statusType = $estadoObj
    } | Out-Null
    $visto = $false
    while ($sw.Elapsed.TotalSeconds -lt 15) {
        $st = Ocs -Usuario $Receptor -Metodo "GET" -Ruta "/ocs/v2.php/apps/user_status/api/v1/statuses?limit=100"
        if ($st -and $st.ocs -and $st.ocs.data) {
            foreach ($u in $st.ocs.data) {
                if ($u.userId -eq $Emisor -and $u.status -eq $estadoObj) { $visto = $true; break }
            }
        }
        if ($visto) { break }
        Start-Sleep -Milliseconds 30
    }
    $sw.Stop()
    if (-not $visto) {
        Write-Host "  [!] Cambio #$i ('$estadoObj') de $Emisor no se propago a $Receptor en 15 s." -ForegroundColor Red
        exit 1
    }
    $seg = [math]::Round($sw.Elapsed.TotalSeconds, 3)
    $ms = [math]::Round($sw.Elapsed.TotalMilliseconds, 1)
    $tiemposPres.Add($seg)
    $filasPres.Add("| $i | $Emisor -> ``$estadoObj`` | Verificado por $Receptor | $ms ms ($seg s) |")
    Write-Host ("  [{0}] Presencia {1,2}/{2} (-> {3,-6}): {4,6} ms ({5} s)" -f (Hora), $i, $Muestras, $estadoObj, $ms, $seg)
    Start-Sleep -Milliseconds 120
}
# Restaurar estado a online
Ocs -Usuario $Emisor -Metodo "PUT" -Ruta "/ocs/v2.php/apps/user_status/api/v1/user_status/status" -Campos @{ statusType = "online" } | Out-Null

$estPres = Estadisticas $tiemposPres.ToArray()
$cumplePres = $estPres.Max -le 5.0
Write-Host ("  Resultado Presencia -> Min: {0} s | Prom: {1} s | p95: {2} s | Max: {3} s | SLA <= 5.0 s: {4}" -f $estPres.Min, $estPres.Prom, $estPres.P95, $estPres.Max, $(if ($cumplePres) { "CUMPLE" } else { "NO CUMPLE" })) -ForegroundColor $(if ($cumplePres) { "Green" } else { "Red" })

# ----------------------------------------------------------------- 4. Reporte Markdown
$fecha = Get-Date -Format "yyyy-MM-dd_HH-mm"
New-Item -ItemType Directory -Force -Path "resultados" | Out-Null
$rep = "resultados\chat_presencia_$fecha.md"

$txtChat = if ($cumpleChat) { "CUMPLE" } else { "NO CUMPLE" }
$txtPres = if ($cumplePres) { "CUMPLE" } else { "NO CUMPLE" }

$md = @"
# Medicion real de Chat y Presencia - SLA ($fecha)

- **Servidor Nextcloud:** ``$BaseUrl``
- **Emisor:** ``$Emisor`` | **Receptor:** ``$Receptor``
- **Sala Nextcloud Talk:** ``$nombreSala`` (token ``$token``)
- **Muestras por indicador:** $Muestras mediciones reales cronometradas de extremo a extremo via API OCS.

## Resumen de cumplimiento SLA

| Indicador SLA | Umbral objetivo | Minimo | Promedio | Percentil 95 (p95) | Maximo | Resultado |
|---|---:|---:|---:|---:|---:|---|
| Latencia de entrega de chat (Talk) | <= 2.0 s (p95) | $($estChat.Min) s | $($estChat.Prom) s | **$($estChat.P95) s** | $($estChat.Max) s | **$txtChat** |
| Propagacion de estado de presencia | <= 5.0 s | $($estPres.Min) s | $($estPres.Prom) s | $($estPres.P95) s | **$($estPres.Max) s** | **$txtPres** |

## Detalle: $Muestras mensajes de chat (Talk OCS API)

| # | Flujo | Identificador de mensaje | Latencia medida |
|---:|---|---|---:|
$($filasChat -join "`n")

## Detalle: $Muestras cambios de presencia (User Status OCS API)

| # | Cambio ejecutado | Verificacion | Latencia medida |
|---:|---|---|---:|
$($filasPres -join "`n")
"@

[IO.File]::WriteAllText((Join-Path (Get-Location) $rep), $md, [Text.UTF8Encoding]::new($false))
Titulo "Reporte guardado en $rep"
