# ==============================================================================
# Script de Prueba Real y Segura de Restauración de Respaldo
# Sistema de Registro de Vacunación Arce
# ==============================================================================

param (
    [string]$BackupFile = "",
    [string]$AdminUser = "postgres",
    [switch]$AskPassword = $false
)

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$ProjectDir = Split-Path -Parent $ScriptDir
Set-Location $ProjectDir

$VenvPython = Join-Path $ProjectDir ".venv\Scripts\python.exe"

Write-Host "=================================================================" -ForegroundColor Cyan
Write-Host " PRUEBA REAL DE RESTAURACION EN BASE TEMPORAL " -ForegroundColor Cyan
Write-Host "=================================================================" -ForegroundColor Cyan

# 1. Localizar archivo de respaldo
$BackupsDir = Join-Path $ProjectDir "backups"
if ([string]::IsNullOrWhiteSpace($BackupFile)) {
    $LatestBackup = Get-ChildItem -Path $BackupsDir -Filter "vacunatorio_db_backup_*.sql" | Sort-Object CreationTime -Descending | Select-Object -First 1
    if (-not $LatestBackup) {
        Write-Host "[ERROR] No se encontraron archivos de respaldo en '$BackupsDir'." -ForegroundColor Red
        Exit 1
    }
    $BackupFile = $LatestBackup.FullName
}

Write-Host "[INFO] Archivo de respaldo a validar: $BackupFile" -ForegroundColor Cyan

# 2. Solicitar contraseña administrativa de forma segura si fue solicitado
$AdminPass = $null
if ($AskPassword) {
    $SecurePass = Read-Host -Prompt "Ingrese la contrasena del usuario administrativo de PostgreSQL ('$AdminUser')" -AsSecureString
    $BSTR = [System.Runtime.InteropServices.Marshal]::SecureStringToBSTR($SecurePass)
    $AdminPass = [System.Runtime.InteropServices.Marshal]::PtrToStringAuto($BSTR)
}

# 3. Ejecutar script de verificación y restauración aislada
$TestScript = Join-Path $ProjectDir "scripts\internal_test_restore.py"
$ArgList = @($TestScript, $BackupFile, "--admin-user", $AdminUser)
if ($AdminPass) {
    $ArgList += @("--admin-password", $AdminPass)
}

& $VenvPython $ArgList
$ExitCode = $LASTEXITCODE

if ($ExitCode -eq 0) {
    Write-Host "`n[OK] Prueba de restauracion finalizada exitosamente." -ForegroundColor Green
    Exit 0
} elseif ($ExitCode -eq 2) {
    Write-Host "`n[INFO] La prueba requiere credenciales administrativas para crear y eliminar la base temporal." -ForegroundColor Yellow
    Exit 2
} else {
    Write-Host "`n[ERROR] La prueba de restauracion fallo o detecto discrepancias." -ForegroundColor Red
    Exit 1
}
