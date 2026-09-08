# ==============================================================================
# Script de Reinicio del Servidor en Red Local (Windows LAN / Waitress)
# Sistema de Registro de Vacunación Arce
# ==============================================================================

param (
    [switch]$Background = $false
)

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$ProjectDir = Split-Path -Parent $ScriptDir
Set-Location $ProjectDir

Write-Host "=================================================================" -ForegroundColor Cyan
Write-Host " REINICIANDO SERVIDOR INSTITUCIONAL DE VACUNACION " -ForegroundColor Cyan
Write-Host "=================================================================" -ForegroundColor Cyan

# 1. Detener servidor
$StopScript = Join-Path $ScriptDir "stop_lan_server.ps1"
& $StopScript

# 2. Pequeña pausa de seguridad
Start-Sleep -Seconds 2

# 3. Iniciar servidor
$StartScript = Join-Path $ScriptDir "start_lan_server.ps1"
if ($Background) {
    & $StartScript -Background
} else {
    & $StartScript
}
