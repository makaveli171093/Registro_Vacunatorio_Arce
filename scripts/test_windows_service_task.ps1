# ==============================================================================
# Script de Prueba de la Tarea de Inicio Automático del Servidor
# Sistema de Registro de Vacunación Arce
# ==============================================================================

param (
    [string]$TaskName = "RegistroVacunacion_ServidorLAN"
)

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$ProjectDir = Split-Path -Parent $ScriptDir

Write-Host "=================================================================" -ForegroundColor Cyan
Write-Host " PRUEBA DE EJECUCION DE INICIO AUTOMATICO " -ForegroundColor Cyan
Write-Host "=================================================================" -ForegroundColor Cyan

$Task = Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue

if (-not $Task) {
    Write-Host "[ADVERTENCIA] La tarea '$TaskName' no esta instalada. Ejecutando el inicio directo en segundo plano..." -ForegroundColor Yellow
    $StartScript = Join-Path $ScriptDir "start_lan_server.ps1"
    & $StartScript -Background
    Exit $LASTEXITCODE
}

Write-Host "[INFO] Iniciando tarea programada '$TaskName'..." -ForegroundColor Gray
Start-ScheduledTask -TaskName $TaskName

Write-Host "[INFO] Esperando arranque del servidor..." -ForegroundColor Gray
Start-Sleep -Seconds 4

$StatusScript = Join-Path $ScriptDir "status_lan_server.ps1"
& $StatusScript
Exit $LASTEXITCODE
