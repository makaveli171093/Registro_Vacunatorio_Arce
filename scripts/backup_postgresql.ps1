# ==============================================================================
# Script de Respaldo Automatizado de Base de Datos PostgreSQL
# Sistema de Registro de Vacunación Arce
# ==============================================================================

param (
    [string]$DestinationDir = "",
    [int]$RetentionCount = 30
)

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$ProjectDir = Split-Path -Parent $ScriptDir
Set-Location $ProjectDir

$RunDir = Join-Path $ProjectDir "run"
$LogsDir = Join-Path $ProjectDir "logs"
$LockFile = Join-Path $RunDir "backup.lock"
$BackupLog = Join-Path $LogsDir "backup.log"

if (-not (Test-Path $RunDir)) { New-Item -ItemType Directory -Path $RunDir -Force | Out-Null }
if (-not (Test-Path $LogsDir)) { New-Item -ItemType Directory -Path $LogsDir -Force | Out-Null }

if ([string]::IsNullOrWhiteSpace($DestinationDir)) {
    $DestinationDir = Join-Path $ProjectDir "backups"
}
if (-not (Test-Path $DestinationDir)) { New-Item -ItemType Directory -Path $DestinationDir -Force | Out-Null }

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

function Log-BackupMessage($msg, $level = "INFO") {
    $ts = (Get-Date).ToString("yyyy-MM-dd HH:mm:ss")
    $line = "[$ts] [$level] $msg"
    Add-Content -Path $BackupLog -Value $line -Encoding utf8 -ErrorAction SilentlyContinue
    if ($level -eq "ERROR") {
        Write-Host $line -ForegroundColor Red
    } elseif ($level -eq "WARN") {
        Write-Host $line -ForegroundColor Yellow
    } else {
        Write-Host $line -ForegroundColor Green
    }
}

# Rotar log de respaldo si supera 5MB
Rotate-LogFile $BackupLog

# Bloqueo seguro para impedir ejecuciones simultáneas
if (Test-Path $LockFile) {
    $lockPid = Get-Content $LockFile -ErrorAction SilentlyContinue
    if ($lockPid) {
        $runningLockProc = Get-Process -Id $lockPid -ErrorAction SilentlyContinue
        if ($runningLockProc) {
            Log-BackupMessage "[ADVERTENCIA] Ya existe un proceso de respaldo en ejecucion (PID $lockPid). Abortando ejecucion duplicada." "WARN"
            Exit 0
        }
    }
    Remove-Item -Path $LockFile -Force -ErrorAction SilentlyContinue
}

$PID | Out-File -FilePath $LockFile -Encoding ascii -Force

try {
    Write-Host "=================================================================" -ForegroundColor Cyan
    Write-Host " INICIANDO RESPALDO DE BASE DE DATOS (POSTGRESQL) " -ForegroundColor Cyan
    Write-Host "=================================================================" -ForegroundColor Cyan

    $StartTime = Get-Date

    # 1. Localizar ejecutables de PostgreSQL (pg_dump y pg_restore)
    $PgDumpPath = $null
    $PgRestorePath = $null

    $PossiblePgDirs = @(
        "C:\Program Files\PostgreSQL\18\bin",
        "C:\Program Files\PostgreSQL\17\bin",
        "C:\Program Files\PostgreSQL\16\bin",
        "C:\Program Files\PostgreSQL\15\bin"
    )

    foreach ($dir in $PossiblePgDirs) {
        $d = Join-Path $dir "pg_dump.exe"
        $r = Join-Path $dir "pg_restore.exe"
        if ((Test-Path $d) -and (Test-Path $r)) {
            $PgDumpPath = $d
            $PgRestorePath = $r
            break
        }
    }

    if (-not $PgDumpPath) {
        $dCmd = Get-Command "pg_dump.exe" -ErrorAction SilentlyContinue
        $rCmd = Get-Command "pg_restore.exe" -ErrorAction SilentlyContinue
        if ($dCmd -and $rCmd) {
            $PgDumpPath = $dCmd.Source
            $PgRestorePath = $rCmd.Source
        }
    }

    if (-not $PgDumpPath -or -not $PgRestorePath) {
        Log-BackupMessage "No se encontraron pg_dump.exe o pg_restore.exe de PostgreSQL." "ERROR"
        Exit 1
    }

    # 2. Leer credenciales desde .env de forma segura sin exponerlas
    $EnvFile = Join-Path $ProjectDir ".env"
    if (-not (Test-Path $EnvFile)) {
        Log-BackupMessage "No se encontro el archivo .env en la raiz del proyecto." "ERROR"
        Exit 1
    }

    $VenvPython = Join-Path $ProjectDir ".venv\Scripts\python.exe"
    if (-not (Test-Path $VenvPython)) {
        Log-BackupMessage "No se encontro el interprete Python en .venv." "ERROR"
        Exit 1
    }

    # Extraer parámetros de conexión de forma programática y segura con Python
    $DbParamsJson = & $VenvPython -c "import environ, json, urllib.parse; from pathlib import Path; env = environ.Env(); environ.Env.read_env(Path(r'$ProjectDir') / '.env'); url = env('DATABASE_URL', default=''); p = urllib.parse.urlparse(url); print(json.dumps({'user': p.username or '', 'password': p.password or '', 'host': p.hostname or '127.0.0.1', 'port': str(p.port or 5432), 'dbname': p.path.lstrip('/')}))"
    if ($LASTEXITCODE -ne 0 -or -not $DbParamsJson) {
        Log-BackupMessage "Error al analizar DATABASE_URL desde .env." "ERROR"
        Exit 1
    }

    $DbConfig = $DbParamsJson | ConvertFrom-Json
    $DbUser = $DbConfig.user
    $DbPass = $DbConfig.password
    $DbHost = $DbConfig.host
    $DbPort = $DbConfig.port
    $DbName = $DbConfig.dbname

    if (-not $DbName) {
        Log-BackupMessage "El nombre de la base de datos es invalido en DATABASE_URL." "ERROR"
        Exit 1
    }

    # 3. Preparar nombres de archivo temporal y definitivo
    $Timestamp = (Get-Date).ToString("yyyyMMdd_HHmmss")
    $BackupFileName = "${DbName}_backup_${Timestamp}.sql"
    $BackupFilePath = Join-Path $DestinationDir $BackupFileName
    $TempFilePath = Join-Path $DestinationDir "${DbName}_backup_${Timestamp}.sql.tmp"

    Log-BackupMessage "Generando respaldo de base de datos '$DbName' en '$DestinationDir'..." "INFO"

    # 4. Ejecutar pg_dump con formato custom (-F c)
    $env:PGPASSWORD = $DbPass
    try {
        $DumpProcess = Start-Process -FilePath $PgDumpPath -ArgumentList "-h", $DbHost, "-p", $DbPort, "-U", $DbUser, "-d", $DbName, "-F", "c", "-b", "-f", "`"$TempFilePath`"" -NoNewWindow -Wait -PassThru
        $DumpExitCode = $DumpProcess.ExitCode
    } finally {
        $env:PGPASSWORD = $null
    }

    if ($DumpExitCode -ne 0 -or -not (Test-Path $TempFilePath)) {
        if (Test-Path $TempFilePath) { Remove-Item -Path $TempFilePath -Force -ErrorAction SilentlyContinue }
        Log-BackupMessage "Fallo la ejecucion de pg_dump (Codigo de salida: $DumpExitCode)." "ERROR"
        Exit 1
    }

    # 5. Comprobar que el archivo no esté vacío
    $TempItem = Get-Item $TempFilePath
    if ($TempItem.Length -le 0) {
        Remove-Item -Path $TempFilePath -Force -ErrorAction SilentlyContinue
        Log-BackupMessage "El archivo de respaldo temporal generado esta vacio (0 bytes)." "ERROR"
        Exit 1
    }

    # 6. Validar integridad de la estructura con pg_restore --list
    $RestoreTest = Start-Process -FilePath $PgRestorePath -ArgumentList "--list", "`"$TempFilePath`"" -NoNewWindow -Wait -PassThru
    if ($RestoreTest.ExitCode -ne 0) {
        Remove-Item -Path $TempFilePath -Force -ErrorAction SilentlyContinue
        Log-BackupMessage "Fallo la validacion de estructura con pg_restore --list." "ERROR"
        Exit 1
    }

    # 7. Renombrar archivo temporal a definitivo
    Rename-Item -Path $TempFilePath -NewName $BackupFileName -Force
    $FinalItem = Get-Item $BackupFilePath
    $DurationSec = [math]::Round(((Get-Date) - $StartTime).TotalSeconds, 2)
    $SizeBytes = $FinalItem.Length
    $SizeFormatted = "$([math]::Round($SizeBytes / 1KB, 2)) KB"

    Log-BackupMessage "[OK] Respaldo generado y verificado exitosamente: $BackupFileName | Tamano: $SizeFormatted ($SizeBytes bytes) | Duracion: ${DurationSec}s" "INFO"

    # 8. Aplicar política de retención única: conservar los últimos N respaldos válidos (por defecto 30)
    if ($RetentionCount -gt 0) {
        $Pattern = "${DbName}_backup_*.sql"
        $ExistingBackups = Get-ChildItem -Path $DestinationDir -Filter $Pattern | Sort-Object CreationTime -Descending
        if ($ExistingBackups.Count -gt $RetentionCount) {
            $BackupsToRemove = $ExistingBackups | Select-Object -Skip $RetentionCount
            foreach ($oldBackup in $BackupsToRemove) {
                if ($oldBackup.Name -like "${DbName}_backup_*.sql") {
                    Log-BackupMessage "Eliminando respaldo antiguo por politica de retencion ($RetentionCount respaldos validos): $($oldBackup.Name)" "INFO"
                    Remove-Item -Path $oldBackup.FullName -Force -ErrorAction SilentlyContinue
                }
            }
        }
    }

    Write-Host "-----------------------------------------------------------------" -ForegroundColor Gray
    Exit 0
} finally {
    Remove-Item -Path $LockFile -Force -ErrorAction SilentlyContinue
}
