# ==============================================================================
# Script de Instalación de Tarea Programada de Respaldo Diario
# Sistema de Registro de Vacunación Arce
# ==============================================================================

param (
    [string]$HoraEjecucion = "16:15",
    [string]$TaskName = "RegistroVacunacion_RespaldoDiario"
)

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$ProjectDir = Split-Path -Parent $ScriptDir
Set-Location $ProjectDir

$BackupScript = Join-Path $ScriptDir "backup_postgresql.ps1"

Write-Host "=================================================================" -ForegroundColor Cyan
Write-Host " CONFIGURANDO TAREA PROGRAMADA DE RESPALDO DIARIO " -ForegroundColor Cyan
Write-Host "=================================================================" -ForegroundColor Cyan

# 1. Verificar si la tarea ya existe
$ExistingTask = Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue
if ($ExistingTask) {
    Write-Host "[INFO] La tarea '$TaskName' ya existe. Actualizando configuracion..." -ForegroundColor Yellow
    Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false -ErrorAction SilentlyContinue
}

$IsAdmin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
$RunLevel = if ($IsAdmin) { "Highest" } else { "Limited" }

# 2. Definir accion y disparador
$Action = New-ScheduledTaskAction -Execute "powershell.exe" -Argument "-NoProfile -ExecutionPolicy Bypass -File `"$BackupScript`"" -WorkingDirectory $ProjectDir
$Trigger = New-ScheduledTaskTrigger -Daily -At $HoraEjecucion
$Principal = New-ScheduledTaskPrincipal -UserId $env:USERNAME -LogonType Interactive -RunLevel $RunLevel
$Settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable -MultipleInstances IgnoreNew

# 3. Registrar tarea
try {
    Register-ScheduledTask -TaskName $TaskName -Action $Action -Trigger $Trigger -Principal $Principal -Settings $Settings -Description "Respaldo diario automatico de PostgreSQL para el Sistema Registro de Vacunacion Arce." -ErrorAction Stop | Out-Null
    Write-Host "[OK] Tarea programada registrada exitosamente:" -ForegroundColor Green
    Write-Host "     - Nombre de la tarea : $TaskName" -ForegroundColor Gray
    Write-Host "     - Cuenta ejecutora   : $env:USERNAME" -ForegroundColor Gray
    Write-Host "     - Nivel de ejecucion : $RunLevel" -ForegroundColor Gray
    Write-Host "     - Hora diaria        : $HoraEjecucion" -ForegroundColor Gray
    Write-Host "     - Script ejecutado   : $BackupScript" -ForegroundColor Gray
    Write-Host "     - Destino respaldos  : $ProjectDir\backups" -ForegroundColor Gray
    Write-Host "     - Retencion por def. : 30 respaldos diarios" -ForegroundColor Gray
    Write-Host "     - Registro de logs   : $ProjectDir\logs\backup.log" -ForegroundColor Gray
    Exit 0
} catch {
    Write-Host "[ADVERTENCIA] No se pudo registrar la tarea programada con la cuenta actual: $($_.Exception.Message)" -ForegroundColor Yellow
    Write-Host "`n[INSTRUCCION] Para registrar la tarea de respaldo con privilegios de Administrador, ejecute PowerShell como Administrador:" -ForegroundColor Cyan
    Write-Host "   powershell -ExecutionPolicy Bypass -File `"$PSCommandPath`"" -ForegroundColor White
    Exit 1
}
