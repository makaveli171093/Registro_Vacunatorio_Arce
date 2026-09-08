# ==============================================================================
# Script de Prueba de Ejecución de la Tarea de Respaldo Programada
# Sistema de Registro de Vacunación Arce
# ==============================================================================

param (
    [string]$TaskName = "RegistroVacunacion_RespaldoDiario"
)

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$ProjectDir = Split-Path -Parent $ScriptDir

Write-Host "=================================================================" -ForegroundColor Cyan
Write-Host " PRUEBA DE EJECUCION DE TAREA DE RESPALDO " -ForegroundColor Cyan
Write-Host "=================================================================" -ForegroundColor Cyan

$Task = Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue

if (-not $Task) {
    Write-Host "[ADVERTENCIA] La tarea '$TaskName' no esta instalada. Ejecutando el script de respaldo directamente..." -ForegroundColor Yellow
    $BackupScript = Join-Path $ScriptDir "backup_postgresql.ps1"
    & $BackupScript
    Exit $LASTEXITCODE
}

Write-Host "[INFO] Iniciando tarea programada '$TaskName'..." -ForegroundColor Gray
Start-ScheduledTask -TaskName $TaskName

Write-Host "[INFO] Esperando ejecucion de respaldo..." -ForegroundColor Gray
Start-Sleep -Seconds 7

$TaskInfo = Get-ScheduledTaskInfo -TaskName $TaskName -ErrorAction SilentlyContinue
if ($TaskInfo) {
    Write-Host "[OK] Estado post-ejecucion:" -ForegroundColor Green
    Write-Host "     - Ultima corrida: $($TaskInfo.LastRunTime)" -ForegroundColor Gray
    Write-Host "     - Codigo salida : $($TaskInfo.LastTaskResult)" -ForegroundColor Gray
}

# Mostrar últimas líneas de log
$BackupLog = Join-Path $ProjectDir "logs\backup.log"
if (Test-Path $BackupLog) {
    Write-Host "`n[INFO] Ultimas lineas de logs/backup.log:" -ForegroundColor Cyan
    Get-Content $BackupLog -Tail 3 | ForEach-Object { Write-Host "   $_" -ForegroundColor Gray }
}

Write-Host "-----------------------------------------------------------------" -ForegroundColor Gray
Exit 0
