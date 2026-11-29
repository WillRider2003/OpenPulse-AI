# =============================================================================
# OpenPulse AI - Script Maestro de Validacion y Evidencias REALES para la TA3
# Ejecuta en secuencia las pruebas tecnicas verificables (sin valores simulados):
#   1. Auditoria de Licencias OSI/FSF y generacion del SBOM (Syft SPDX)
#   2. Experimento Controlado A/B de Colas de Prioridad QoS (tc HTB + DSCP EF)
#   3. Pruebas de Ciberseguridad y Hacking Etico (SIP-TLS, fail2ban, nftables)
#   4. Copia de seguridad y restauracion real (RPO/RTO + SHA-256)
#   5. Medicion real de latencia de Chat (Talk) y Presencia (User Status)
#   6. Pipeline de Edge AI Local (Whisper MIT + Ollama Apache-2.0)
# =============================================================================
$ErrorActionPreference = "Continue"
$repoRoot = Split-Path -Parent $PSScriptRoot
Set-Location $repoRoot

Write-Host "##############################################################################" -ForegroundColor Cyan
Write-Host "#  OPENPULSE AI - BATERIA INTEGRAL DE EVIDENCIAS REALES PARA LA TA3         #" -ForegroundColor Cyan
Write-Host "#  Fecha y hora del sistema: $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')                              #" -ForegroundColor Cyan
Write-Host "##############################################################################" -ForegroundColor Cyan

# 1. Auditoria de licencias y SBOM
powershell -ExecutionPolicy Bypass -File "$PSScriptRoot\1_auditoria_licencias_sbom.ps1"

# 2. Experimento A/B de QoS real
powershell -ExecutionPolicy Bypass -File "$PSScriptRoot\4_qos_experimento_real.ps1"

# 3. Pruebas reales de Ciberseguridad y Hacking Etico
powershell -ExecutionPolicy Bypass -File "$PSScriptRoot\5_seguridad_hacking_etico_real.ps1"

# 4. Copia de seguridad y restauracion real (RPO/RTO)
powershell -ExecutionPolicy Bypass -File "$PSScriptRoot\6_respaldo_restauracion_real.ps1"

# 5. Medicion real de Chat y Presencia (20 mensajes + 20 cambios de estado)
powershell -ExecutionPolicy Bypass -File "$PSScriptRoot\7_medir_chat_presencia_real.ps1"

# 6. Pipeline de Edge AI Local (Whisper + Ollama Apache-2.0)
Write-Host ""
python "$PSScriptRoot\3_ia_whisper_ollama_acta.py"
