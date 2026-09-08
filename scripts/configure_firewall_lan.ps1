# ==============================================================================
# Script de Configuración Segura de Firewall de Windows para Red Local
# Sistema de Registro de Vacunación Arce
# ==============================================================================

param (
    [string]$RuleName = "Registro Vacunacion Arce (LAN 8000)",
    [int]$Port = 8000
)

Write-Host "=================================================================" -ForegroundColor Cyan
Write-Host " CONFIGURACION DE REGLA DE FIREWALL PARA RED LOCAL (LAN) " -ForegroundColor Cyan
Write-Host "=================================================================" -ForegroundColor Cyan

# 1. Verificar si se ejecuta con privilegios de Administrador
$IsAdmin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)

if (-not $IsAdmin) {
    Write-Host "[ADVERTENCIA] Este script requiere permisos de Administrador de Windows para configurar el Firewall." -ForegroundColor Yellow
    Write-Host "[INFO] Ejecute PowerShell como Administrador con el comando:" -ForegroundColor Gray
    Write-Host "       powershell -ExecutionPolicy Bypass -File `"$PSCommandPath`"" -ForegroundColor Cyan
    Exit 1
}

# 2. Verificar si la regla ya existe
$ExistingRule = Get-NetFirewallRule -DisplayName $RuleName -ErrorAction SilentlyContinue

if ($ExistingRule) {
    Write-Host "[INFO] La regla '$RuleName' ya existe. Actualizando..." -ForegroundColor Yellow
    Remove-NetFirewallRule -DisplayName $RuleName -ErrorAction SilentlyContinue
}

# 3. Crear regla restringida a redes Privadas/Dominio y subred local (LocalSubnet)
try {
    New-NetFirewallRule -DisplayName $RuleName `
                        -Direction Inbound `
                        -LocalPort $Port `
                        -Protocol TCP `
                        -Action Allow `
                        -Profile Private, Domain `
                        -RemoteAddress LocalSubnet `
                        -Description "Permite acceso web seguro al servidor institucional de vacunas en el puerto TCP $Port exclusivamente a equipos de la subred local privada." | Out-Null

    Write-Host "[OK] Regla de Firewall configurada exitosamente:" -ForegroundColor Green
    Write-Host "     - Nombre         : $RuleName" -ForegroundColor Gray
    Write-Host "     - Puerto         : TCP $Port" -ForegroundColor Gray
    Write-Host "     - Direccion      : Entrada (Inbound)" -ForegroundColor Gray
    Write-Host "     - Perfiles       : Privado y Dominio (Red Local)" -ForegroundColor Gray
    Write-Host "     - RemoteAddress  : LocalSubnet (Subred Local unicamente)" -ForegroundColor Gray
    Write-Host "     - Accion         : Permitir (Allow)" -ForegroundColor Gray
    Exit 0
} catch {
    Write-Host "[ERROR] No se pudo crear la regla de Firewall: $_" -ForegroundColor Red
    Exit 1
}
