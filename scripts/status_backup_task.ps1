# ==============================================================================
# Script de Consulta de Estado de la Tarea Programada de Respaldo
# Sistema de Registro de Vacunación Arce
# ==============================================================================

param (
    [string]$TaskName = "RegistroVacunacion_RespaldoDiario"
)

Write-Host "=================================================================" -ForegroundColor Cyan
Write-Host " ESTADO DE TAREA PROGRAMADA DE RESPALDO DIARIO " -ForegroundColor Cyan
Write-Host "=================================================================" -ForegroundColor Cyan

$Task = Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue

if (-not $Task) {
    Write-Host "[INFO] La tarea '$TaskName' NO esta instalada en el sistema." -ForegroundColor Yellow
    Exit 1
}

$TaskInfo = Get-ScheduledTaskInfo -TaskName $TaskName -ErrorAction SilentlyContinue

Write-Host "[OK] Tarea encontrada:" -ForegroundColor Green
Write-Host "     - Nombre        : $($Task.TaskName)" -ForegroundColor Gray
Write-Host "     - Estado        : $($Task.State)" -ForegroundColor Gray
if ($TaskInfo) {
    Write-Host "     - Ultima corrida: $($TaskInfo.LastRunTime)" -ForegroundColor Gray
    Write-Host "     - Codigo salida : $($TaskInfo.LastTaskResult)" -ForegroundColor Gray
    Write-Host "     - Prox. corrida : $($TaskInfo.NextRunTime)" -ForegroundColor Gray
}

Write-Host "-----------------------------------------------------------------" -ForegroundColor Gray
Exit 0
