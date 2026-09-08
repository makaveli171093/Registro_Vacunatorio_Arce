# Guía de Operación en Producción — Sistema de Registro de Vacunación Arce

Este documento detalla los procedimientos de inicio, supervisión, monitoreo, detención y mantenimiento del servidor institucional en red local (LAN).

---

## 1. Arquitectura de Despliegue

- **Base de Datos:** PostgreSQL 18.4 (`vacunatorio_db`), operando bajo esquema relacional transaccional y catálogo normativo PAI versionado.
  - Rol operativo `vacunatorio_user` con privilegios mínimos (`NOCREATEDB`, `NOSUPERUSER`, `NOCREATEROLE`).
- **Servidor de Aplicación WSGI:** Waitress escuchando en `0.0.0.0:8000`.
- **Archivos Estáticos:** WhiteNoise con compresión gzip y cache inmutable.
- **Configuración Django:** `config.settings.production` (`DEBUG=False`, logging rotativo de 5 MB en `logs/`, base PostgreSQL obligatoria).
- **Zona Horaria Oficial:** `America/La_Paz` (Bolivia, UTC-4) con `USE_TZ = True`. Todas las reglas de edición y retiro del mismo día se calculan estrictamente según la fecha de Bolivia.

---

## 2. Scripts de Control del Servidor

Todos los scripts se encuentran en la carpeta `scripts/` y utilizan rutas relativas basadas en `$PSScriptRoot`.

### A. Iniciar el Servidor
```powershell
# Modo primer plano (consola interactiva para depuración):
.\scripts\start_lan_server.ps1

# Modo segundo plano interactivo:
.\scripts\start_lan_server.ps1 -Background

# Modo supervisor continuo (utilizado por el Programador de Tareas):
.\scripts\start_lan_server.ps1 -Supervisor
```
*Acciones automáticas al iniciar:*
1. Verifica la existencia de `.env` y el entorno `.venv`.
2. Comprueba que el puerto 8000 esté libre.
3. Verifica la conectividad con PostgreSQL con reintentos automáticos.
4. Ejecuta `manage.py check --settings=config.settings.production`.
5. Ejecuta `collectstatic` para optimizar archivos estáticos.
6. Rota logs si superan 5 MB.
7. Registra el PID exacto del servidor en `run/waitress.pid`.
8. Verifica el endpoint de salud `/health/`.

### B. Consultar Estado
```powershell
.\scripts\status_lan_server.ps1
```
*Informa:*
- Estado del proceso Waitress y PID activo.
- Memoria RAM en uso.
- Estado de enlace del puerto 8000.
- Respuesta HTTP del endpoint `/health/`.
- Estado de la Tarea Programada de Windows.
- Dirección IP local para acceso desde otras computadoras.

### C. Detener el Servidor de Forma Segura
```powershell
.\scripts\stop_lan_server.ps1
```
*Validación estricta de detención:*
- Verifica conjuntamente: PID registrado, existencia del proceso, línea de comandos de Waitress, módulo `config.wsgi`, pertenencia a la ruta del proyecto y propiedad del puerto 8000.
- Si no coincide exactamente, **rehúsa detener el proceso** por seguridad para evitar afectar otros procesos Python.
- Genera señal de parada administrativa (`run/stop.requested`) para que el supervisor termine limpiamente sin provocar reintentos no deseados en el Programador de Tareas.
- Libera el puerto 8000 y limpia `run/waitress.pid`.
- Registra el evento en `logs/waitress.log`.

### D. Reiniciar el Servidor
```powershell
.\scripts\restart_lan_server.ps1 -Background
```

---

## 3. Verificación de Salud (/health/)

El sistema expone un endpoint seguro y liviano en `/health/`:
- **Respuesta normal (HTTP 200):** `{"status": "ok"}`
- **Respuesta ante fallo de base de datos (HTTP 503):** `{"status": "error"}`
- **Seguridad:** No expone contraseñas, versiones ni rutas internas. Los detalles del error se registran únicamente en `logs/django_error.log`.

---

## 4. Estructura de Registros (Logs) y Rotación

Todos los registros se almacenan en la carpeta `logs/` con codificación UTF-8 y rotación automática (5 MB por archivo, máximo 5 respaldos históricos):
- `logs/django.log`: Registro general de eventos de la aplicación Django.
- `logs/django_error.log`: Registro de advertencias, errores y excepciones no controladas.
- `logs/waitress.log`: Registro de arranque, paradas y accesos del servidor WSGI.
- `logs/waitress_error.log`: Registro de errores y salida estándar del proceso Waitress.
- `logs/backup.log`: Registro de auditoría de respaldos automáticos de PostgreSQL.

---

## 5. Acciones Prohibidas en Producción

> [!CAUTION]
> - **NUNCA ejecutar `python manage.py flush`**: Eliminaría todos los pacientes y atenciones registradas.
> - **NUNCA activar `DEBUG = True` en `.env` en producción**: Expondría trazas de código y datos sensibles a la red local.
> - **NUNCA modificar directamente la base de datos `vacunatorio_db` con scripts manuales sin respaldo previo**: Utilizar siempre los servicios institucionales del sistema.
> - **NUNCA otorgar `CREATEDB` o `SUPERUSER` a `vacunatorio_user`**: Mantener siempre el principio de privilegios mínimos.
