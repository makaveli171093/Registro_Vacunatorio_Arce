# ==============================================================================
# Script de Detención Segura del Servidor en Red Local (Windows LAN / Waitress)
# Sistema de Registro de Vacunación Arce
# ==============================================================================

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$ProjectDir = Split-Path -Parent $ScriptDir
Set-Location $ProjectDir

$RunDir = Join-Path $ProjectDir "run"
$LogsDir = Join-Path $ProjectDir "logs"
$PidFile = Join-Path $RunDir "waitress.pid"
$StopReqFile = Join-Path $RunDir "stop.requested"
$WaitressLog = Join-Path $LogsDir "waitress.log"

if (-not (Test-Path $LogsDir)) { New-Item -ItemType Directory -Path $LogsDir -Force | Out-Null }
if (-not (Test-Path $RunDir)) { New-Item -ItemType Directory -Path $RunDir -Force | Out-Null }

function Log-WaitressMessage($msg, $level = "INFO") {
    $ts = (Get-Date).ToString("yyyy-MM-dd HH:mm:ss")
    $logLine = "[$ts] [STOP-$level] $msg"
    Add-Content -Path $WaitressLog -Value $logLine -Encoding utf8 -ErrorAction SilentlyContinue
    if ($level -eq "ERROR") {
        Write-Host $msg -ForegroundColor Red
    } elseif ($level -eq "WARN") {
        Write-Host $msg -ForegroundColor Yellow
    } else {
        Write-Host $msg
    }
}

Write-Host "=================================================================" -ForegroundColor Cyan
Write-Host " DETENIENDO SERVIDOR INSTITUCIONAL DE VACUNACION " -ForegroundColor Cyan
Write-Host "=================================================================" -ForegroundColor Cyan

# Función estricta de validación del proceso
function Test-IsLegitimateWaitressProcess([int]$PidToVerify, [string]$ProjDir) {
    $proc = Get-Process -Id $PidToVerify -ErrorAction SilentlyContinue
    if (-not $proc) {
        return @{ IsValid = $false; Reason = "El proceso con PID $PidToVerify no existe en el sistema." }
    }

    $cimProc = Get-CimInstance Win32_Process -Filter "ProcessId = $PidToVerify" -ErrorAction SilentlyContinue
    if (-not $cimProc) {
        return @{ IsValid = $false; Reason = "No se pudieron obtener los detalles WMI/CIM del proceso PID $PidToVerify." }
    }

    $cmdLine = "$($cimProc.CommandLine)"
    $execPath = "$($cimProc.ExecutablePath)"
    $normProjDir = [System.IO.Path]::GetFullPath($ProjDir).ToLower()

    # 1. Comprobar módulo Waitress y config.wsgi
    $hasWaitress = ($cmdLine -match "waitress") -or ($execPath -match "waitress")
    $hasWsgi = ($cmdLine -match "config\.wsgi")
    
    # 2. Comprobar ruta del proyecto
    $hasProjPath = ($cmdLine.ToLower().Contains($normProjDir)) -or ($execPath.ToLower().Contains($normProjDir))

    # 3. Comprobar posesión del puerto 8000
    $portConn = Get-NetTCPConnection -LocalPort 8000 -ErrorAction SilentlyContinue | Where-Object { $_.OwningProcess -eq $PidToVerify }
    $ownsPort = ($portConn -ne $null)

    if (-not $hasWaitress) {
        return @{ IsValid = $false; Reason = "La linea de comandos no corresponde al servidor Waitress ($cmdLine)." }
    }
    if (-not $hasWsgi) {
        return @{ IsValid = $false; Reason = "La linea de comandos no incluye el modulo 'config.wsgi' ($cmdLine)." }
    }
    if (-not $hasProjPath -and -not $ownsPort) {
        return @{ IsValid = $false; Reason = "El proceso no coincide con la ruta del proyecto ni ocupa el puerto 8000." }
    }

    return @{ IsValid = $true; Reason = "Verificacion conjunta exitosa (Waitress + config.wsgi + ruta/puerto)." }
}

# 1. Señalizar detención administrativa intencional para el supervisor
"STOP_REQUESTED" | Out-File -FilePath $StopReqFile -Encoding ascii -Force

$StoppedAny = $false

# 2. Validar y detener proceso registrado en archivo PID
if (Test-Path $PidFile) {
    $RawPid = Get-Content $PidFile -ErrorAction SilentlyContinue
    $SavedPid = if ($RawPid) { "$RawPid".Trim() } else { $null }
    
    if ($SavedPid) {
        $pidInt = 0
        if ([int]::TryParse($SavedPid, [ref]$pidInt)) {
            $check = Test-IsLegitimateWaitressProcess -PidToVerify $pidInt -ProjDir $ProjectDir
            if ($check.IsValid) {
                Log-WaitressMessage "Deteniendo proceso Waitress legitimo (PID: $pidInt)..." "INFO"
                Stop-Process -Id $pidInt -Force -ErrorAction SilentlyContinue
                Start-Sleep -Seconds 1
                $StoppedAny = $true
            } else {
                Log-WaitressMessage "[SEGURIDAD] Rechazada detencion de PID $($pidInt): $($check.Reason)" "ERROR"
            }
        }
    }
    Remove-Item -Path $PidFile -Force -ErrorAction SilentlyContinue
}

# 3. Verificar procesos residuales en el puerto 8000 aplicando la misma validación estricta
$PortConnections = Get-NetTCPConnection -LocalPort 8000 -ErrorAction SilentlyContinue
if ($PortConnections) {
    foreach ($conn in $PortConnections) {
        $pId = $conn.OwningProcess
        if ($pId -and $pId -gt 0) {
            $checkPortProc = Test-IsLegitimateWaitressProcess -PidToVerify $pId -ProjDir $ProjectDir
            if ($checkPortProc.IsValid) {
                Log-WaitressMessage "Deteniendo proceso legitimo remanente en puerto 8000 (PID: $pId)..." "INFO"
                Stop-Process -Id $pId -Force -ErrorAction SilentlyContinue
                Start-Sleep -Seconds 1
                $StoppedAny = $true
            } else {
                Log-WaitressMessage "[SEGURIDAD] Proceso en puerto 8000 (PID: $pId) NO pertenece a Waitress de este proyecto. No se detendra: $($checkPortProc.Reason)" "WARN"
            }
        }
    }
}

# 4. Comprobar estado final del puerto 8000
Start-Sleep -Seconds 1
$RemainingConn = Get-NetTCPConnection -LocalPort 8000 -ErrorAction SilentlyContinue
if ($RemainingConn) {
    Log-WaitressMessage "[ADVERTENCIA] El puerto 8000 continua ocupado por PID: $($RemainingConn.OwningProcess)" "WARN"
    Exit 1
} else {
    if ($StoppedAny) {
        Log-WaitressMessage "[OK] Servidor Waitress detenido exitosamente de forma controlada." "INFO"
    } else {
        Log-WaitressMessage "[INFO] No se encontro ninguna instancia activa del servidor." "INFO"
    }
    Exit 0
}
