# ==============================================================================
# Script de Arranque del Servidor en Red Local (Windows LAN / Waitress)
# Sistema de Registro de Vacunación Arce
# ==============================================================================

param (
    [switch]$Background = $false,
    [switch]$Supervisor = $false
)

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$ProjectDir = Split-Path -Parent $ScriptDir
Set-Location $ProjectDir

$RunDir = Join-Path $ProjectDir "run"
$LogsDir = Join-Path $ProjectDir "logs"
$PidFile = Join-Path $RunDir "waitress.pid"
$StopReqFile = Join-Path $RunDir "stop.requested"
$WaitressLog = Join-Path $LogsDir "waitress.log"
$WaitressErrLog = Join-Path $LogsDir "waitress_error.log"

if (-not (Test-Path $RunDir)) { New-Item -ItemType Directory -Path $RunDir -Force | Out-Null }
if (-not (Test-Path $LogsDir)) { New-Item -ItemType Directory -Path $LogsDir -Force | Out-Null }

function Rotate-LogFile([string]$FilePath, [long]$MaxBytes = 5242880, [int]$BackupCount = 5) {
    if (Test-Path $FilePath) {
        $fileItem = Get-Item $FilePath -ErrorAction SilentlyContinue
        if ($fileItem -and $fileItem.Length -ge $MaxBytes) {
            $oldest = "$FilePath.$BackupCount"
            if (Test-Path $oldest) { Remove-Item -Path $oldest -Force -ErrorAction SilentlyContinue }
            for ($i = $BackupCount - 1; $i -ge 1; $i--) {
                $curr = "$FilePath.$i"
                $nxt = "$FilePath.$($i + 1)"
                if (Test-Path $curr) {
                    Move-Item -Path $curr -Destination $nxt -Force -ErrorAction SilentlyContinue
                }
            }
            Move-Item -Path $FilePath -Destination "$FilePath.1" -Force -ErrorAction SilentlyContinue
            New-Item -ItemType File -Path $FilePath -Force | Out-Null
        }
    }
}

function Log-WaitressMessage($msg, $level = "INFO") {
    $ts = (Get-Date).ToString("yyyy-MM-dd HH:mm:ss")
    $logLine = "[$ts] [$level] $msg"
    Add-Content -Path $WaitressLog -Value $logLine -Encoding utf8 -ErrorAction SilentlyContinue
    if ($level -eq "ERROR") {
        Write-Host $msg -ForegroundColor Red
    } elseif ($level -eq "WARN") {
        Write-Host $msg -ForegroundColor Yellow
    } else {
        Write-Host $msg
    }
}

# Rotar logs si superan 5MB
Rotate-LogFile $WaitressLog
Rotate-LogFile $WaitressErrLog

Write-Host "=================================================================" -ForegroundColor Cyan
Write-Host " INICIANDO SERVIDOR INSTITUCIONAL DE VACUNACION (RED LOCAL LAN) " -ForegroundColor Cyan
Write-Host "=================================================================" -ForegroundColor Cyan

# 1. Localizar entorno virtual y ejecutables
$VenvPython = Join-Path $ProjectDir ".venv\Scripts\python.exe"
$VenvWaitress = Join-Path $ProjectDir ".venv\Scripts\waitress-serve.exe"

if (-not (Test-Path $VenvPython)) {
    Log-WaitressMessage "[ERROR] No se encontro el entorno virtual en .venv\Scripts\python.exe." "ERROR"
    Exit 1
}

# 2. Verificar archivo de variables de entorno (.env)
$EnvFile = Join-Path $ProjectDir ".env"
if (-not (Test-Path $EnvFile)) {
    Log-WaitressMessage "[ERROR] No se encontro el archivo .env en la raiz del proyecto." "ERROR"
    Exit 1
}

# 3. Verificar si ya existe una instancia activa en ejecución
if (Test-Path $PidFile) {
    $RawPid = Get-Content $PidFile -ErrorAction SilentlyContinue
    $ExistingPid = if ($RawPid) { "$RawPid".Trim() } else { $null }
    if ($ExistingPid) {
        $Proc = Get-Process -Id $ExistingPid -ErrorAction SilentlyContinue
        if ($Proc -and ($Proc.ProcessName -like "*python*" -or $Proc.ProcessName -like "*waitress*")) {
            Log-WaitressMessage "[INFO] El servidor ya se encuentra en ejecucion con PID: $ExistingPid." "INFO"
            Exit 0
        }
    }
    Remove-Item -Path $PidFile -Force -ErrorAction SilentlyContinue
}

# 4. Verificar disponibilidad del puerto 8000
$PortBinding = Get-NetTCPConnection -LocalPort 8000 -ErrorAction SilentlyContinue | Select-Object -First 1
if ($PortBinding) {
    $OwningProc = Get-Process -Id $PortBinding.OwningProcess -ErrorAction SilentlyContinue
    Log-WaitressMessage "[ERROR] El puerto 8000 esta ocupado por el proceso: $($OwningProc.ProcessName) (PID: $($PortBinding.OwningProcess)). Detengalo antes de iniciar." "ERROR"
    Exit 1
}

# 5. Establecer modulo de configuracion
$env:DJANGO_SETTINGS_MODULE = "config.settings.production"

# 6. Comprobar disponibilidad de PostgreSQL con reintentos
Write-Host "[INFO] Comprobando disponibilidad de PostgreSQL..." -ForegroundColor Gray
$PgReady = $false
$MaxRetries = 5
$RetryCount = 0

while (-not $PgReady -and $RetryCount -lt $MaxRetries) {
    $RetryCount++
    & $VenvPython -c "import os, django; os.environ['DJANGO_SETTINGS_MODULE']='config.settings.production'; django.setup(); from django.db import connection; connection.cursor().execute('SELECT 1;')" 2>$null
    if ($LASTEXITCODE -eq 0) {
        $PgReady = $true
        Write-Host "[OK] Base de datos PostgreSQL conectada exitosamente." -ForegroundColor Green
    } else {
        Write-Host "[INFO] Esperando a PostgreSQL (intento $RetryCount de $MaxRetries)..." -ForegroundColor Yellow
        Start-Sleep -Seconds 2
    }
}

if (-not $PgReady) {
    Log-WaitressMessage "[ERROR] No fue posible conectar con PostgreSQL tras $MaxRetries intentos. Verifique que el servicio este activo." "ERROR"
    Exit 1
}

# 7. Validar configuracion Django
Write-Host "[INFO] Verificando configuracion de produccion..." -ForegroundColor Gray
& $VenvPython manage.py check --settings=config.settings.production
if ($LASTEXITCODE -ne 0) {
    Log-WaitressMessage "[ERROR] Fallo la verificacion de Django (manage.py check)." "ERROR"
    Exit 1
}

# 8. Recopilar estaticos
Write-Host "[INFO] Recopilando archivos estaticos (WhiteNoise)..." -ForegroundColor Gray
& $VenvPython manage.py collectstatic --noinput --settings=config.settings.production | Out-Null

# 9. Informacion de red
$LocalIP = (Get-NetIPAddress -AddressFamily IPv4 | Where-Object { $_.InterfaceAlias -notlike "*Loopback*" -and $_.IPAddress -notlike "169.254.*" } | Select-Object -First 1).IPAddress
if ($LocalIP) {
    Write-Host "[INFO] IP detectada en la red local: http://${LocalIP}:8000/" -ForegroundColor Cyan
} else {
    Write-Host "[INFO] Servidor accesible en: http://localhost:8000/" -ForegroundColor Cyan
}

# Limpiar flag de detención previa antes de iniciar
if (Test-Path $StopReqFile) {
    Remove-Item -Path $StopReqFile -Force -ErrorAction SilentlyContinue
}

# 10. Iniciar según el modo seleccionado
if ($Supervisor) {
    # MODO SUPERVISOR: Utilizado por el Programador de Tareas para mantener la tarea en estado 'Running'
    Log-WaitressMessage "Iniciando modo supervisor de Waitress..." "INFO"
    $proc = Start-Process -FilePath $VenvPython -ArgumentList "-m", "waitress", "--listen=0.0.0.0:8000", "config.wsgi:application" -WorkingDirectory $ProjectDir -RedirectStandardOutput $WaitressLog -RedirectStandardError $WaitressErrLog -PassThru -WindowStyle Hidden
    
    $proc.Id | Out-File -FilePath $PidFile -Encoding ascii -Force
    Log-WaitressMessage "Proceso Waitress supervisado iniciado con PID: $($proc.Id)." "INFO"

    # Esperar al proceso hijo de Waitress
    $proc.WaitForExit()
    $exitCode = $proc.ExitCode
    Remove-Item -Path $PidFile -Force -ErrorAction SilentlyContinue

    # Evaluar si la finalización fue intencional (administrativa) o por caída inesperada
    if (Test-Path $StopReqFile) {
        Remove-Item -Path $StopReqFile -Force -ErrorAction SilentlyContinue
        Log-WaitressMessage "Detencion administrativa intencional confirmada. Finalizando supervisor limpiamente con codigo 0." "INFO"
        Exit 0
    } else {
        Log-WaitressMessage "El proceso Waitress (PID $($proc.Id)) finalizo inesperadamente con codigo de salida $exitCode." "ERROR"
        # Propagar salida de error para que el Programador de Tareas active su política de reintento automático
        Exit (if ($exitCode -ne 0) { $exitCode } else { 1 })
    }

} elseif ($Background) {
    # MODO BACKGROUND (CLI): Lanza el supervisor en un proceso PowerShell oculto e independiente
    Log-WaitressMessage "Iniciando Waitress en segundo plano mediante supervisor oculto..." "INFO"
    $startArgs = "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File `"$PSCommandPath`" -Supervisor"
    Start-Process -FilePath "powershell.exe" -ArgumentList $startArgs -WorkingDirectory $ProjectDir -WindowStyle Hidden
    
    Start-Sleep -Seconds 4
    try {
        $health = Invoke-RestMethod -Uri "http://127.0.0.1:8000/health/" -TimeoutSec 3 -ErrorAction Stop
        if ($health.status -eq "ok") {
            Log-WaitressMessage "[OK] Servidor activo y respondiendo exitosamente en /health/." "INFO"
            Exit 0
        }
    } catch {
        Log-WaitressMessage "[INFO] Servidor iniciando en segundo plano. Verifique el estado con status_lan_server.ps1." "INFO"
        Exit 0
    }
} else {
    # MODO PRIMER PLANO INTERACTIVO
    $CurrentPid = $PID
    $CurrentPid | Out-File -FilePath $PidFile -Encoding ascii -Force
    Log-WaitressMessage "Iniciando Waitress en primer plano en 0.0.0.0:8000..." "INFO"
    Write-Host "Presione Ctrl+C para detener el servidor." -ForegroundColor Gray
    Write-Host "-----------------------------------------------------------------" -ForegroundColor Gray
    
    try {
        if (Test-Path $VenvWaitress) {
            & $VenvWaitress --listen=0.0.0.0:8000 config.wsgi:application
        } else {
            & $VenvPython -m waitress --listen=0.0.0.0:8000 config.wsgi:application
        }
    } finally {
        Remove-Item -Path $PidFile -Force -ErrorAction SilentlyContinue
        Log-WaitressMessage "Servidor en primer plano finalizado." "INFO"
    }
}
