# ==============================================================================
# Script de Estado del Servidor en Red Local (Windows LAN / Waitress)
# Sistema de Registro de Vacunación Arce
# ==============================================================================

param (
    [string]$TaskName = "RegistroVacunacion_ServidorLAN"
)

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$ProjectDir = Split-Path -Parent $ScriptDir
Set-Location $ProjectDir

$RunDir = Join-Path $ProjectDir "run"
$LogsDir = Join-Path $ProjectDir "logs"
$PidFile = Join-Path $RunDir "waitress.pid"
$VenvPython = Join-Path $ProjectDir ".venv\Scripts\python.exe"

Write-Host "=================================================================" -ForegroundColor Cyan
Write-Host " ESTADO DEL SERVIDOR INSTITUCIONAL DE VACUNACION " -ForegroundColor Cyan
Write-Host "=================================================================" -ForegroundColor Cyan

# 1. Verificar archivo PID y proceso
$IsRunning = $false
$ServerPid = $null

if (Test-Path $PidFile) {
    $RawPid = Get-Content $PidFile -ErrorAction SilentlyContinue
    $ServerPid = if ($RawPid) { "$RawPid".Trim() } else { $null }
    if ($ServerPid) {
        $pidInt = 0
        if ([int]::TryParse($ServerPid, [ref]$pidInt)) {
            $Proc = Get-Process -Id $pidInt -ErrorAction SilentlyContinue
            if ($Proc) {
                $cimProc = Get-CimInstance Win32_Process -Filter "ProcessId = $pidInt" -ErrorAction SilentlyContinue
                $cmdLine = if ($cimProc) { "$($cimProc.CommandLine)" } else { "" }
                if ($cmdLine -match "waitress" -or $cmdLine -match "config\.wsgi") {
                    $IsRunning = $true
                    Write-Host "[OK] Proceso Waitress en ejecucion: PID $ServerPid" -ForegroundColor Green
                    Write-Host "     Memoria en uso   : $([math]::Round($Proc.WorkingSet64 / 1MB, 2)) MB" -ForegroundColor Gray
                    Write-Host "     Tiempo de inicio : $($Proc.StartTime)" -ForegroundColor Gray
                } else {
                    Write-Host "[ADVERTENCIA] Proceso PID $ServerPid no coincide con Waitress/config.wsgi." -ForegroundColor Yellow
                }
            } else {
                Write-Host "[INFO] Archivo PID encontrado ($ServerPid) pero el proceso ya no existe." -ForegroundColor Yellow
            }
        }
    }
}

# 2. Verificar puerto 8000
$PortBinding = Get-NetTCPConnection -LocalPort 8000 -ErrorAction SilentlyContinue | Select-Object -First 1
if ($PortBinding) {
    Write-Host "[OK] Puerto 8000 en escucha (Estado: $($PortBinding.State), PID: $($PortBinding.OwningProcess))" -ForegroundColor Green
    if (-not $IsRunning) {
        $ProcPort = Get-Process -Id $PortBinding.OwningProcess -ErrorAction SilentlyContinue
        if ($ProcPort) {
            Write-Host "     Proceso en puerto 8000: $($ProcPort.ProcessName) (PID: $($PortBinding.OwningProcess))" -ForegroundColor Yellow
        }
    }
} else {
    Write-Host "[INFO] Puerto 8000 libre (no hay conexiones activas)." -ForegroundColor Gray
}

# 3. Consultar /health/
try {
    $HealthUrl = "http://127.0.0.1:8000/health/"
    $Response = Invoke-RestMethod -Uri $HealthUrl -Method Get -TimeoutSec 3 -ErrorAction Stop
    if ($Response.status -eq "ok") {
        Write-Host "[OK] Endpoint /health/ respondiendo exitosamente (HTTP 200 - Status: ok)" -ForegroundColor Green
    } else {
        Write-Host "[ADVERTENCIA] Endpoint /health/ respondio con estado: $($Response | ConvertTo-Json -Compress)" -ForegroundColor Yellow
    }
} catch {
    Write-Host "[INFO] Endpoint /health/ no responde (servidor detenido o no accesible)." -ForegroundColor Gray
}

# 4. Verificar estado en Programador de Tareas
$Task = Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue
if ($Task) {
    $TaskInfo = Get-ScheduledTaskInfo -TaskName $TaskName -ErrorAction SilentlyContinue
    Write-Host "`n[INFO] Tarea Programada de Windows ($TaskName):" -ForegroundColor Cyan
    Write-Host "     Estado actual   : $($Task.State)" -ForegroundColor Gray
    if ($TaskInfo) {
        Write-Host "     Ultima ejecucion: $($TaskInfo.LastRunTime)" -ForegroundColor Gray
        Write-Host "     Ultimo resultado: $($TaskInfo.LastTaskResult)" -ForegroundColor Gray
    }
}

# 5. Informacion de red local
$LocalIP = (Get-NetIPAddress -AddressFamily IPv4 | Where-Object { $_.InterfaceAlias -notlike "*Loopback*" -and $_.IPAddress -notlike "169.254.*" } | Select-Object -First 1).IPAddress
if ($LocalIP) {
    Write-Host "`n[INFO] Acceso en Red Local (LAN): http://${LocalIP}:8000/" -ForegroundColor Cyan
}

Write-Host "-----------------------------------------------------------------" -ForegroundColor Gray
if ($IsRunning -or $PortBinding) {
    Exit 0
} else {
    Exit 1
}
