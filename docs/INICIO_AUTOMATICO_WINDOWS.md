# Guía de Inicio Automático y Tareas Programadas en Windows

Este documento detalla la configuración del inicio desatendido del servidor y la ejecución periódica del respaldo mediante el **Programador de tareas de Windows** (*Task Scheduler*).

---

## 1. Tarea de Supervisión e Inicio Automático del Servidor

### A. Naturaleza del Disparador (AtLogOn)
> [!IMPORTANT]
> La tarea programada utiliza el disparador **`AtLogOn`** asociado a la cuenta de usuario del operador (`Angel Linares`).
> - **Comportamiento:** El servidor inicia automáticamente de forma transparente **al iniciar sesión el usuario `Angel Linares` en Windows**, NO durante el arranque ciego (*boot/startup*) del sistema operativo.
> - **Motivo de diseño:** Permite ejecutar la aplicación bajo el contexto de seguridad del usuario sin almacenar contraseñas en texto claro ni requerir privilegios de `SYSTEM`.
> - **Opción futura para arranque desatendido sin login:** En caso de que se requiera arrancar antes de cualquier inicio de sesión (arranque de máquina), se puede migrar a una cuenta de servicio dedicada de mínimos privilegios con opción `Run whether user is logged on or not` previa autorización institucional.

### B. Arquitectura de Supervisión Activa
La tarea ejecuta `start_lan_server.ps1 -Supervisor`:
- La tarea programada **permanece en estado `Running`** mientras Waitress esté activo.
- El supervisor espera al proceso hijo de Waitress.
- Ante una caída inesperada del proceso, el supervisor registra el fallo en `logs/waitress.log` y propaga el código de salida para que el Programador de Tareas ejecute su política de reintentos automáticos (hasta 3 intentos con intervalo de 1 minuto).
- Ante una detención administrativa ejecutada mediante `stop_lan_server.ps1`, se genera una señal limpia (`run/stop.requested`) que finaliza el supervisor con código 0, **evitando reinicios no deseados**.

### C. Instalación de la Tarea de Supervisión
```powershell
.\scripts\install_windows_service_task.ps1
```

### D. Consultar Estado
```powershell
.\scripts\status_lan_server.ps1
```

### E. Probar Ejecución
```powershell
.\scripts\test_windows_service_task.ps1
```

### F. Desinstalación
```powershell
.\scripts\uninstall_windows_service_task.ps1
```

---

## 2. Tarea de Respaldo Diario Automático

Permite generar un respaldo completo de PostgreSQL todos los días a una hora programada (por defecto `16:15`, tras el horario de atención).

### A. Instalación
```powershell
.\scripts\install_backup_task.ps1 -HoraEjecucion "16:15"
```
*Configuración de la tarea:*
- **Nombre:** `RegistroVacunacion_RespaldoDiario`
- **Disparador:** Diario a las `16:15`
- **Recuperación tras suspensión/apagado:** `StartWhenAvailable = True` (si el equipo estaba apagado a las 16:15, el respaldo se ejecuta automáticamente en cuanto el equipo esté disponible).
- **Control de concurrencia:** Mutex con bloqueo de archivo `run/backup.lock` y configuración `MultipleInstances IgnoreNew`.
- **Acción:** `powershell.exe -File "backup_postgresql.ps1"`
- **Destino:** `backups/vacunatorio_db_backup_YYYYMMDD_HHMMSS.sql`
- **Política de Retención:** Conserva los últimos 30 respaldos válidos.
- **Registro de actividad:** `logs/backup.log` (con rotación de 5 MB / 5 respaldos).

### B. Probar Ejecución
```powershell
.\scripts\test_backup_task.ps1
```

### C. Desinstalación
```powershell
.\scripts\uninstall_backup_task.ps1
```
