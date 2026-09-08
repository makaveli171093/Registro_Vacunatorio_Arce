# Guía de Solución de Problemas y Conectividad en Red Local (LAN)

Esta guía orienta al responsable técnico sobre las incidencias operativas más frecuentes y cómo resolverlas de forma segura sin pérdida de datos.

---

## 1. Puerto 8000 Ocupado

### Síntoma
Al ejecutar `start_lan_server.ps1`, el script informa que el puerto 8000 está ocupado por otro proceso.

### Diagnóstico y Solución
1. Consultar el estado del servidor:
   ```powershell
   .\scripts\status_lan_server.ps1
   ```
2. Si existe un proceso residual, detenerlo de forma segura:
   ```powershell
   .\scripts\stop_lan_server.ps1
   ```
3. Si el puerto sigue ocupado por otra aplicación ajena, identificar su PID:
   ```powershell
   Get-NetTCPConnection -LocalPort 8000 | Select-Object LocalAddress, LocalPort, State, OwningProcess
   ```
4. Finalizar el proceso específico o reconfigurar la aplicación en conflicto.

---

## 2. La Segunda Computadora No Puede Conectar

### Síntoma
Desde otra PC en la red local se ingresa a `http://192.168.207.107:8000/` y el navegador muestra "No se puede conectar" o tiempo de espera agotado.

### Diagnóstico Paso a Paso
1. **Comprobar que el servidor esté activo en la PC principal:**
   ```powershell
   .\scripts\status_lan_server.ps1
   ```
2. **Probar el endpoint localmente:**
   Abrir en la PC principal: `http://127.0.0.1:8000/health/` (debe devolver `{"status": "ok"}`).
3. **Verificar el Firewall de Windows en la PC principal:**
   Asegurarse de que el puerto TCP 8000 esté permitido para redes privadas. Para configurar la regla recomendada, abrir PowerShell como Administrador y ejecutar:
   ```powershell
   .\scripts\configure_firewall_lan.ps1
   ```
4. **Verificar el perfil de red de Windows:**
   En Windows (Configuración -> Red e Internet), la conexión Ethernet o Wi-Fi debe estar establecida como **Red Privada** (no Pública).
5. **Verificar que ambas computadoras estén en la misma subred:**
   Por ejemplo, `192.168.207.X` con máscara `255.255.255.0`.
6. **Probar conectividad con ping:**
   Desde la segunda computadora, ejecutar:
   ```cmd
   ping 192.168.207.107
   ```

---

## 3. Cambio de Dirección IP Local (DHCP)

### Síntoma
El router reinició y la dirección IP de la PC principal cambió (ejemplo: de `192.168.207.107` a `192.168.207.115`).

### Solución
1. Obtener la nueva IP ejecutando:
   ```powershell
   .\scripts\status_lan_server.ps1
   ```
2. Si la nueva IP no está incluida en `DJANGO_ALLOWED_HOSTS`, editar el archivo `.env` en la PC principal y agregarla:
   ```text
   DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1,192.168.207.107,192.168.207.115
   ```
3. Reiniciar el servidor:
   ```powershell
   .\scripts\restart_lan_server.ps1 -Background
   ```
4. *Recomendación Institucional:* Solicitar al administrador del router o de red asignar una **reserva DHCP (IP estática)** a la dirección MAC de la computadora principal para que la IP nunca cambie.

---

## 4. PostgreSQL No Responde

### Síntoma
El inicio del servidor o `/health/` devuelve error 503 o falla la conexión.

### Diagnóstico y Solución
1. Verificar el estado del servicio de PostgreSQL en Windows:
   ```powershell
   Get-Service | Where-Object { $_.Name -like "*postgres*" }
   ```
2. Si el servicio está detenido, iniciarlo:
   ```powershell
   Start-Service postgresql-x64-18
   ```
3. Comprobar los registros de error en:
   ```text
   logs/django_error.log
   ```

---

## 5. Actualización del Sistema sin Pérdida de Datos

Para desplegar futuras mejoras o actualizaciones de código de forma segura:
1. **Generar un respaldo previo:**
   ```powershell
   .\scripts\backup_postgresql.ps1
   ```
2. **Detener el servidor:**
   ```powershell
   .\scripts\stop_lan_server.ps1
   ```
3. **Actualizar el código o aplicar migraciones:**
   ```powershell
   .\.venv\Scripts\python.exe manage.py migrate --settings=config.settings.production
   .\.venv\Scripts\python.exe manage.py collectstatic --noinput --settings=config.settings.production
   ```
4. **Reiniciar el servidor:**
   ```powershell
   .\scripts\start_lan_server.ps1 -Background
   ```
5. **Verificar estado:**
   ```powershell
   .\scripts\status_lan_server.ps1
   ```
