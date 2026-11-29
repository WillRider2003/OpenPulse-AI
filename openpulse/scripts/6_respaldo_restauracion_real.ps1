# =====================================================================
#  OpenPulse AI - Copia de seguridad y restauracion REAL de un documento (RPO y RTO del SLA)
#  Uso (desde la carpeta openpulse):
#    powershell -ExecutionPolicy Bypass -File .\scripts\6_respaldo_restauracion_real.ps1
#
#  Que hace (todo medido con reloj, sin valores fijos):
#   1. Crea en Nextcloud (usuario lgil) la carpeta Respaldo_SLA con un documento de trabajo (version 1).
#   2. COPIA DE SEGURIDAD: archivos de la carpeta (tar) + base de datos de Nextcloud (pg_dump).
#   3. Se sigue trabajando: el documento pasa a la version 2 (cambio posterior a la copia).
#   4. INCIDENTE: el documento se borra.
#   5. RESTAURACION desde la copia: se extrae, se reindexa (occ files:scan) y se comprueba por WebDAV,
#      con huella SHA-256, que el documento vuelve a estar disponible.
#   Resultado: RTO = tiempo real de restauracion; perdida de datos (RPO) = lo trabajado despues de la copia.
#  La base de datos copiada queda solo dentro del contenedor (/tmp): no se guarda en esta PC.
# =====================================================================
param([string]$Usuario = "lgil")
$ErrorActionPreference = "Continue"   # en PS 5.1, "Stop" corta el script ante cualquier aviso de docker en stderr
Set-Location (Split-Path -Parent $PSScriptRoot)

function Titulo($t) { Write-Host ""; Write-Host "==> $t" -ForegroundColor Cyan }
function Hora { (Get-Date).ToString("HH:mm:ss") }
function Sha($bytes) { -join ([Security.Cryptography.SHA256]::Create().ComputeHash($bytes) | ForEach-Object { $_.ToString("x2") }) }

$cfg = @{}
foreach ($l in Get-Content ".env") { if ($l -match '^\s*([A-Za-z_]+)\s*=\s*(.*)$') { $cfg[$matches[1]] = $matches[2].Trim() } }
$ip = $cfg["HOST_IP"]
$clave = $cfg["USERS_PASSWORD"]; if (-not $clave) { $clave = "OpenPulse2026!" }
$carpeta = "Respaldo_SLA"
$archivo = "Cierre_mensual_cliente.md"
$dav = "http://${ip}:8080/remote.php/dav/files/$Usuario"
$credencial = "${Usuario}:$clave"
$tmp = Join-Path $env:TEMP "openpulse_respaldo"
New-Item -ItemType Directory -Force -Path $tmp | Out-Null

# WebDAV con curl.exe (incluido en Windows 10/11): devuelve el codigo HTTP exacto, tambien en PowerShell 5.1
function Dav([string]$metodo, [string]$ruta, [string]$texto = $null, [string]$guardarEn = "NUL") {
    $a = @("-s", "-u", $credencial, "-X", $metodo, "-o", $guardarEn, "-w", "%{http_code}")
    if (-not [string]::IsNullOrEmpty($texto)) {   # ojo: un [string] que recibe $null llega como "" en PowerShell
        $f = Join-Path $tmp "subida.md"
        [IO.File]::WriteAllBytes($f, [Text.Encoding]::UTF8.GetBytes($texto))
        $a += @("--data-binary", "@$f", "-H", "Content-Type: text/markdown; charset=utf-8")
    }
    $codigo = & curl.exe @a "$dav/$ruta"
    return [int]("0" + ($codigo -join "").Trim())
}

# ----------------------------------------------------------------- 1. documento de trabajo
Titulo "1. Documento de trabajo en Nextcloud ($Usuario/$carpeta/$archivo)"
# (PowerShell 5.1 no admite el metodo WebDAV MKCOL: la carpeta se crea en el contenedor y se indexa)
docker compose exec -T -u www-data nextcloud mkdir -p "/var/www/html/data/$Usuario/files/$carpeta" | Out-Null
docker compose exec -T -u www-data nextcloud php occ files:scan --path="$Usuario/files/$carpeta" | Out-Null
$v1 = "# Cierre mensual - cliente 042`n`nVersion 1 - $(Get-Date -Format 's')`n`nConciliacion bancaria revisada. Pendiente: declaracion mensual.`n"
$c = Dav "PUT" "$carpeta/$archivo" $v1
if ($c -notin 200, 201, 204) { Write-Host "  [!] No se pudo crear el documento (HTTP $c). Revisa HOST_IP y USERS_PASSWORD en .env" -ForegroundColor Red; exit 1 }
$hashV1 = Sha ([Text.Encoding]::UTF8.GetBytes($v1))
Write-Host "  [$(Hora)] Version 1 guardada. SHA-256: $($hashV1.Substring(0,16))..."

# ----------------------------------------------------------------- 2. copia de seguridad
Titulo "2. Copia de seguridad (archivos + base de datos)"
$tCopia = Get-Date
$sw = [Diagnostics.Stopwatch]::StartNew()
docker compose exec -T nextcloud sh -c "cd /var/www/html/data && tar czf /tmp/respaldo_sla.tgz $Usuario/files/$carpeta" | Out-Null
docker compose exec -T db sh -c "pg_dump -U nextcloud nextcloud | gzip > /tmp/respaldo_nextcloud_db.sql.gz" | Out-Null
$sw.Stop()
$tamTar = (docker compose exec -T nextcloud sh -c "stat -c %s /tmp/respaldo_sla.tgz") -join ""
$tamDb = (docker compose exec -T db sh -c "stat -c %s /tmp/respaldo_nextcloud_db.sql.gz") -join ""
$segCopia = [math]::Round($sw.Elapsed.TotalSeconds, 2)
Write-Host "  [$(Hora)] Copia terminada en $segCopia s | archivos: $tamTar bytes | base de datos: $tamDb bytes (comprimida)"

# ----------------------------------------------------------------- 3. trabajo posterior a la copia
Titulo "3. Se sigue trabajando despues de la copia"
Start-Sleep -Seconds 5
$v2 = $v1 + "`nVersion 2 - $(Get-Date -Format 's'): declaracion mensual enviada.`n"
Dav "PUT" "$carpeta/$archivo" $v2 | Out-Null
$hashV2 = Sha ([Text.Encoding]::UTF8.GetBytes($v2))
Write-Host "  [$(Hora)] Version 2 guardada (cambio NO incluido en la copia)."

# ----------------------------------------------------------------- 4. incidente
Titulo "4. Incidente: el documento se borra"
Start-Sleep -Seconds 3
$tIncidente = Get-Date
$c = Dav "DELETE" "$carpeta/$archivo"
$c = Dav "GET" "$carpeta/$archivo"
Write-Host "  [$(Hora)] Documento borrado. Al pedirlo, Nextcloud responde HTTP $c (no encontrado)."

# ----------------------------------------------------------------- 5. restauracion
Titulo "5. Restauracion desde la copia de seguridad"
$sw = [Diagnostics.Stopwatch]::StartNew()
docker compose exec -T nextcloud sh -c "cd /var/www/html/data && tar xzf /tmp/respaldo_sla.tgz && chown -R www-data:www-data $Usuario/files/$carpeta" | Out-Null
docker compose exec -T -u www-data nextcloud php occ files:scan --path="$Usuario/files/$carpeta" | Out-Null
$ok = $false; $hashRest = ""; $c = 0
$bajada = Join-Path $tmp "restaurado.md"
for ($i = 0; $i -lt 60; $i++) {
    $c = Dav "GET" "$carpeta/$archivo" $null $bajada
    if ($c -eq 200) { $hashRest = Sha ([IO.File]::ReadAllBytes($bajada)); $ok = $true; break }
    Start-Sleep -Milliseconds 500
}
$sw.Stop()
$rto = [math]::Round($sw.Elapsed.TotalSeconds, 2)
$perdidos = [math]::Round(($tIncidente - $tCopia).TotalSeconds, 1)
if (-not $ok) {
    Write-Host "  [!] El documento no volvio a estar disponible en 30 s (ultimo HTTP $c). Diagnostico:" -ForegroundColor Red
    docker compose exec -T nextcloud ls -la "/var/www/html/data/$Usuario/files/$carpeta"
    docker compose exec -T -u www-data nextcloud php occ files:scan --path="$Usuario/files/$carpeta"
    exit 1
}
$igualV1 = $hashRest -eq $hashV1
$igualV2 = $hashRest -eq $hashV2
Write-Host "  [$(Hora)] Documento disponible otra vez por WebDAV (HTTP 200)."
Write-Host "  Huella restaurada = version 1 de la copia: $igualV1 | contiene la version 2 posterior: $igualV2"

# ----------------------------------------------------------------- reporte
$fecha = Get-Date -Format "yyyy-MM-dd_HH-mm"
New-Item -ItemType Directory -Force -Path "resultados" | Out-Null
$rep = "resultados\respaldo_$fecha.md"
@"
# Copia de seguridad y restauracion real ($fecha)

Documento: $Usuario/$carpeta/$archivo (Nextcloud). Copia: tar de la carpeta + pg_dump de la base de datos.

| Indicador | Meta SLA | Resultado medido |
|---|---|---|
| Duracion de la copia de seguridad | - | $segCopia s |
| Tamano de la copia (archivos / base de datos comprimida) | - | $tamTar B / $tamDb B |
| RTO: tiempo de restauracion hasta que el documento vuelve a estar disponible | <= 4 h | $rto s |
| Integridad: SHA-256 restaurado = version de la copia | - | $(if ($igualV1) { "SI" } else { "NO" }) |
| Trabajo perdido (hecho despues de la copia) | RPO <= 24 h | version 2 perdida: $(if (-not $igualV2) { "SI" } else { "NO" }); ventana entre copia e incidente: $perdidos s |

Lectura: el RTO medido es el de un documento; restaurar el servidor completo toma mas tiempo y debe medirse aparte.
El RPO real lo fija la frecuencia de las copias: con copias diarias, lo maximo que se pierde es lo trabajado en las
ultimas 24 h (en esta prueba se perdio la version 2, hecha despues de la copia).
"@ | Set-Content $rep -Encoding UTF8

Titulo "Resumen"
Write-Host "  Copia: $segCopia s | RTO (restauracion): $rto s | Integridad: $(if ($igualV1) { 'OK' } else { 'FALLO' }) | Version posterior perdida: $(-not $igualV2)"
Write-Host "  Reporte guardado en $rep" -ForegroundColor Green
