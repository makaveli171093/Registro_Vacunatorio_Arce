# ==============================================================================
# Script de Instalación de Tarea de Inicio Automático del Servidor en Windows
# Sistema de Registro de Vacunación Arce
# ==============================================================================

param (
    [string]$TaskName = "RegistroVacunacion_ServidorLAN"
)

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$ProjectDir = Split-Path -Parent $ScriptDir
Set-Location $ProjectDir

$StartScript = Join-Path $ScriptDir "start_lan_server.ps1"

Write-Host "=================================================================" -ForegroundColor Cyan
Write-Host " CONFIGURANDO SUPERVISION E INICIO AUTOMATICO EN WINDOWS " -ForegroundColor Cyan
Write-Host "=================================================================" -ForegroundColor Cyan

# 1. Verificar si ya existe la tarea
$ExistingTask = Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue
if ($ExistingTask) {
    Write-Host "[INFO] La tarea '$TaskName' ya existe. Actualizando configuracion..." -ForegroundColor Yellow
    Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false -ErrorAction SilentlyContinue
}

$IsAdmin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
$RunLevel = if ($IsAdmin) { "Highest" } else { "Limited" }

# 2. Definir acción en modo Supervisor (mantiene la tarea activa mientras Waitress esté activo)
$Action = New-ScheduledTaskAction -Execute "powershell.exe" -Argument "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File `"$StartScript`" -Supervisor" -WorkingDirectory $ProjectDir

# Disparador: Al iniciar sesión el usuario operador (Angel Linares)
$Trigger = New-ScheduledTaskTrigger -AtLogOn -User $env:USERNAME
$Principal = New-ScheduledTaskPrincipal -UserId $env:USERNAME -LogonType Interactive -RunLevel $RunLevel
$Settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 1) -MultipleInstances IgnoreNew

# 3. Registrar tarea
try {
    Register-ScheduledTask -TaskName $TaskName -Action $Action -Trigger $Trigger -Principal $Principal -Settings $Settings -Description "Supervision e inicio automatico de Waitress WSGI para el Registro de Vacunacion Arce." -ErrorAction Stop | Out-Null
    Write-Host "[OK] Tarea de supervision y autoarranque registrada exitosamente:" -ForegroundColor Green
    Write-Host "     - Nombre de la tarea : $TaskName" -ForegroundColor Gray
    Write-Host "     - Disparador         : Al iniciar sesion ($env:USERNAME)" -ForegroundColor Gray
    Write-Host "     - Nivel de ejecucion : $RunLevel" -ForegroundColor Gray
    Write-Host "     - Modo de ejecucion  : Supervisor activo continuo (-Supervisor)" -ForegroundColor Gray
    Write-Host "     - Politica caida     : Reintento automatico (hasta 3 veces, intervalo 1 min)" -ForegroundColor Gray
    Write-Host "     - Directorio raiz    : $ProjectDir" -ForegroundColor Gray
    Write-Host "     - Registro de logs   : $ProjectDir\logs\waitress.log" -ForegroundColor Gray
    Exit 0
} catch {
    Write-Host "[ADVERTENCIA] No se pudo registrar la tarea programada con la cuenta actual: $($_.Exception.Message)" -ForegroundColor Yellow
    Write-Host "`n[INSTRUCCION] Para registrar la tarea con privilegios de Administrador, ejecute PowerShell como Administrador:" -ForegroundColor Cyan
    Write-Host "   powershell -ExecutionPolicy Bypass -File `"$PSCommandPath`"" -ForegroundColor White
    Exit 1
}
