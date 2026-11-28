# =====================================================================
#  OpenPulse AI - Experimento A/B de QoS con MEDICION REAL
#  Uso (desde la carpeta openpulse):
#    powershell -ExecutionPolicy Bypass -File .\scripts\4_qos_experimento_real.ps1
#    (opcional) -Duracion 20 -CuelloMbps 10 -CargaMbps 25 -Constante
#
#  Que hace:
#   1. Limita la salida (eth0) del contenedor de Asterisk a CuelloMbps para crear un cuello de botella.
#   2. Escenario A (sin QoS): una sola cola FIFO.
#      Escenario B (con QoS): HTB con prioridad estricta para la voz marcada DSCP EF (46).
#   3. En cada escenario envia al mismo tiempo un flujo de voz G.711 (50 pps, EF) y trafico de
#      carga de mejor esfuerzo (por defecto en rafagas, como una descarga real), y un receptor
#      en un contenedor temporal MIDE perdida, retardo, jitter (RFC 3550), Factor R y MOS (G.107).
#   4. Restaura la configuracion de colas de produccion y guarda un reporte en resultados\.
#  Ningun valor esta predefinido: todo sale de los paquetes recibidos.
# =====================================================================
param(
    [int]$Duracion = 20,
    [int]$CuelloMbps = 10,
    [int]$CargaMbps = 25,
    [switch]$Constante
)
$ErrorActionPreference = "Continue"   # en PS 5.1, "Stop" corta el script ante cualquier aviso de docker en stderr
Set-Location (Split-Path -Parent $PSScriptRoot)

function Titulo($t) { Write-Host ""; Write-Host "==> $t" -ForegroundColor Cyan }

$idAst = (docker compose ps -q asterisk)
if (-not $idAst) { Write-Host "El contenedor de Asterisk no esta corriendo." -ForegroundColor Red; exit 1 }
$red = (docker inspect -f '{{range $k, $v := .NetworkSettings.Networks}}{{$k}} {{end}}' $idAst).Trim().Split(" ")[0]
$scripts = (Resolve-Path ".\asterisk\scripts").Path
$extra = @(); if (-not $Constante) { $extra += "--rafagas" }   # (un argumento vacio romperia el comando en PowerShell 5.1)
$resultados = @{}

foreach ($modo in @("fifo", "qos")) {
    $nombre = if ($modo -eq "fifo") { "A - SIN QoS (cola FIFO unica)" } else { "B - CON QoS (HTB + prioridad EF 46)" }
    Titulo "Escenario $nombre | enlace $CuelloMbps Mbit/s | carga $CargaMbps Mbit/s"
    docker compose exec -T asterisk sh /opt/openpulse/scripts/qos_tc.sh $modo eth0 $CuelloMbps
    docker rm -f qos-rx 2>$null | Out-Null
    docker run -d --name qos-rx --network $red --mount "type=bind,source=$scripts,target=/s,readonly" python:3.12.7-slim python /s/qos_lab.py recv --dur ($Duracion + 4) | Out-Null
    Start-Sleep -Seconds 2
    docker compose exec -T asterisk python3 /opt/openpulse/scripts/qos_lab.py send --dst qos-rx --dur $Duracion --carga $CargaMbps @extra | Out-Null
    docker wait qos-rx | Out-Null
    $json = (docker logs qos-rx | Select-Object -Last 1)
    docker rm qos-rx | Out-Null
    $r = $json | ConvertFrom-Json
    if ($r.error) { Write-Host "  [!] $($r.error)" -ForegroundColor Yellow; continue }
    $resultados[$modo] = $r
    Write-Host ("  Voz recibida      : {0} de {1} paquetes" -f $r.voz_recibidos, $r.voz_esperados)
    Write-Host ("  Perdida           : {0} %" -f $r.perdida_pct)
    Write-Host ("  Retardo prom / p95 / max : {0} / {1} / {2} ms" -f $r.retardo_prom_ms, $r.retardo_p95_ms, $r.retardo_max_ms)
    Write-Host ("  Jitter (RFC 3550) : {0} ms" -f $r.jitter_ms)
    Write-Host ("  Factor R / MOS    : {0} / {1}" -f $r.factor_r, $r.mos)
    Write-Host "  Contadores de las colas (tc -s class):" -ForegroundColor DarkGray
    docker compose exec -T asterisk tc -s class show dev eth0 | Select-String -Pattern "class htb|Sent" | ForEach-Object { "    " + $_.Line.Trim() }
}

Titulo "Restaurando las colas de produccion"
docker compose exec -T asterisk sh /opt/openpulse/scripts/qos_tc.sh produccion eth0

if ($resultados.ContainsKey("fifo") -and $resultados.ContainsKey("qos")) {
    $a = $resultados["fifo"]; $b = $resultados["qos"]
    function Sla($valor, $limite, [switch]$Mayor) { if ($Mayor) { if ($valor -ge $limite) { "cumple" } else { "NO cumple" } } else { if ($valor -le $limite) { "cumple" } else { "NO cumple" } } }
    $fecha = Get-Date -Format "yyyy-MM-dd_HH-mm"
    New-Item -ItemType Directory -Force -Path "resultados" | Out-Null
    $md = @"
# Experimento A/B de QoS - medicion real ($fecha)

Enlace limitado a $CuelloMbps Mbit/s en la salida de Asterisk. Carga de mejor esfuerzo: $CargaMbps Mbit/s ($(if ($Constante) { "constante" } else { "en rafagas 300/200 ms" })).
Flujo de voz G.711 sintetico: 50 paquetes/s de 172 bytes marcados DSCP EF (46), durante $Duracion s.

| Indicador | Meta SLA | A - Sin QoS (FIFO) | B - Con QoS (HTB + EF) |
|---|---|---|---|
| Paquetes de voz recibidos | - | $($a.voz_recibidos) / $($a.voz_esperados) | $($b.voz_recibidos) / $($b.voz_esperados) |
| Perdida | <= 1 % | $($a.perdida_pct) % ($(Sla $a.perdida_pct 1)) | $($b.perdida_pct) % ($(Sla $b.perdida_pct 1)) |
| Retardo promedio | - | $($a.retardo_prom_ms) ms | $($b.retardo_prom_ms) ms |
| Retardo p95 / max | - | $($a.retardo_p95_ms) / $($a.retardo_max_ms) ms | $($b.retardo_p95_ms) / $($b.retardo_max_ms) ms |
| Jitter (RFC 3550) | <= 30 ms | $($a.jitter_ms) ms ($(Sla $a.jitter_ms 30)) | $($b.jitter_ms) ms ($(Sla $b.jitter_ms 30)) |
| Factor R | - | $($a.factor_r) | $($b.factor_r) |
| MOS (ITU-T G.107) | >= 4.0 | $($a.mos) ($(Sla $a.mos 4.0 -Mayor)) | $($b.mos) ($(Sla $b.mos 4.0 -Mayor)) |
| Carga recibida | - | $($a.carga_recibida_mbps) Mbit/s | $($b.carga_recibida_mbps) Mbit/s |

Metodo: el receptor calcula los indicadores a partir de los paquetes que realmente recibio
(numero de secuencia y marca de tiempo de envio de cada paquete). El MOS se estima con el
Modelo E simplificado para G.711 con PLC (Ie = 0, Bpl = 25,1), usando el retardo p95 mas
20 ms de paquetizacion y un bufer de jitter de 2 x J.
"@
    $archivo = "resultados\qos_ab_$fecha.md"
    $md | Set-Content $archivo -Encoding UTF8
    Titulo "Resumen"
    Write-Host ("  Perdida : {0} % -> {1} %" -f $a.perdida_pct, $b.perdida_pct)
    Write-Host ("  Retardo : {0} ms -> {1} ms" -f $a.retardo_prom_ms, $b.retardo_prom_ms)
    Write-Host ("  Jitter  : {0} ms -> {1} ms" -f $a.jitter_ms, $b.jitter_ms)
    Write-Host ("  MOS     : {0} -> {1}" -f $a.mos, $b.mos)
    Write-Host "  Reporte guardado en $archivo" -ForegroundColor Green
}
