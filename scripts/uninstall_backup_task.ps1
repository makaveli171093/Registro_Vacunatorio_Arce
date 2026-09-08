# ==============================================================================
# Script de Desinstalación de la Tarea Programada de Respaldo
# Sistema de Registro de Vacunación Arce
# ==============================================================================

param (
    [string]$TaskName = "RegistroVacunacion_RespaldoDiario"
)

Write-Host "=================================================================" -ForegroundColor Cyan
Write-Host " DESINSTALANDO TAREA PROGRAMADA DE RESPALDO " -ForegroundColor Cyan
Write-Host "=================================================================" -ForegroundColor Cyan

$Task = Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue

if (-not $Task) {
    Write-Host "[INFO] La tarea '$TaskName' no esta registrada en el sistema." -ForegroundColor Yellow
    Exit 0
}

try {
    Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false -ErrorAction Stop
    Write-Host "[OK] Tarea programada '$TaskName' desinstalada exitosamente." -ForegroundColor Green
    Exit 0
} catch {
    Write-Host "[ERROR] No se pudo desinstalar la tarea: $_" -ForegroundColor Red
    Exit 1
}
