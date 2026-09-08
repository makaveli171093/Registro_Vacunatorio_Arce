# Guía de Despliegue y Operación en Red Local (LAN)

Esta guía detalla el procedimiento estándar para poner en funcionamiento el **Sistema de Registro de Vacunación** en un servidor institucional o computadora centralizada con sistema operativo Windows, permitiendo que múltiples terminales (recepción, consultorio, vacunatorio, administración) accedan de manera simultánea a través de la Red de Área Local (LAN).

---

## 1. Arquitectura de Despliegue en Red Local

```
                        ┌──────────────────────────────────────────────┐
                        │   SERVIDOR PRINCIPAL (Windows PC / Server)   │
                        │   IP LAN: 192.168.1.50 (ejemplo)             │
                        │                                              │
                        │   • Waitress WSGI Server (0.0.0.0:8000)      │
                        │   • Django 5.1 (WhiteNoise para estáticos)   │
                        │   • PostgreSQL (o SQLite para pruebas)       │
                        └──────────────────────┬───────────────────────┘
                                               │
               ┌───────────────────────────────┼───────────────────────────────┐
               │                               │                               │
               ▼                               ▼                               ▼
    ┌─────────────────────┐         ┌─────────────────────┐         ┌─────────────────────┐
    │  PC 1: RECEPCIÓN    │         │  PC 2: VACUNATORIO  │         │  PC 3: SUPERVISIÓN  │
    │  Perfil: Registrador│         │  Perfil: Registrador│         │  Perfil: Consulta   │
    │  http://192.168.1.50│         │  http://192.168.1.50│         │  http://192.168.1.50│
    │  :8000              │         │  :8000              │         │  :8000              │
    └─────────────────────┘         └─────────────────────┘         └─────────────────────┘
```

---

## 2. Requisitos Previos en el Servidor
1. **Sistema Operativo:** Windows 10 / 11 Pro o Windows Server 2019 / 2022.
2. **Python:** Versión 3.12 o superior (marcar *"Add Python to PATH"* durante la instalación).
3. **Conexión de Red:** Conexión cableada (Ethernet) preferida con IP estática asignada por el router o administrador de red.

---

## 3. Checklist de Despliegue Paso a Paso

### Paso 1: Clonar u Obtener el Código Fuente
Copiar el directorio del proyecto en la ruta de trabajo definitiva (ej. `D:\SISTEMAS\REGISTRO_VACUNAS`).

### Paso 2: Crear el Entorno Virtual
Abrir PowerShell como Administrador en la raíz del proyecto y ejecutar:
```powershell
python -m venv .venv
```

### Paso 3: Instalar Dependencias de Producción
```powershell
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\pip.exe install -r requirements\production.txt
```
*Esto instalará Django, Waitress (servidor WSGI para Windows), Psycopg 3 (driver PostgreSQL), WhiteNoise (servidor de archivos estáticos) y OpenPyXL.*

### Paso 4: Configurar Variables de Entorno (`.env`)
Copiar la plantilla de ejemplo y editar el archivo `.env`:
```powershell
Copy-Item .env.example .env
```
Ajustar los siguientes parámetros clave:
```env
DJANGO_DEBUG=False
DJANGO_SECRET_KEY=genere-una-clave-secreta-larga-y-aleatoria-aqui
DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1,192.168.1.50
DATABASE_URL=sqlite:///db.sqlite3
```
*(Reemplace `192.168.1.50` por la IP real de su servidor).*

### Paso 5: Selección de Base de Datos
* **SQLite (`sqlite:///db.sqlite3`):** Conveniente para pruebas piloto, desarrollo local y un solo operador.
* **PostgreSQL (`postgresql://user:password@localhost:5432/vacunatorio_db`):** **Altamente recomendado** para operación concurrente multiusuario en red local, garantizando alta disponibilidad, bloqueos de fila optimizados (`SELECT FOR UPDATE`) y cero bloqueos de base de datos completa.

### Paso 6: Ejecutar Migraciones
```powershell
.\.venv\Scripts\python.exe manage.py migrate --settings=config.settings.production
```

### Paso 7: Configurar Grupos y Perfiles Operativos
Ejecutar el comando de inicialización de roles y permisos institucionales:
```powershell
.\.venv\Scripts\python.exe manage.py configurar_perfiles --settings=config.settings.production
```
*Este comando crea o actualiza de forma idempotente los perfiles: `Administrador`, `Registrador` y `Consulta y Reportes`.*

### Paso 8: Recopilar Archivos Estáticos (CSS, JS, Iconos)
```powershell
.\.venv\Scripts\python.exe manage.py collectstatic --noinput --settings=config.settings.production
```

### Paso 9: Crear el Superusuario Inicial
```powershell
.\.venv\Scripts\python.exe manage.py createsuperuser --settings=config.settings.production
```

---

## 4. Configuración del Firewall de Windows

Para que las demás computadoras de la red local puedan conectarse al puerto `8000`:

1. Abrir **Firewall de Windows Defender con seguridad avanzada**.
2. Seleccionar **Reglas de entrada** $\rightarrow$ **Nueva regla...**
3. Seleccionar **Puerto** $\rightarrow$ **TCP** $\rightarrow$ Puertos locales específicos: `8000`.
4. Seleccionar **Permitir la conexión**.
5. Aplicar para el perfil de red **Privada** (o Dominio).
6. Nombre: `Sistema de Registro de Vacunación (HTTP 8000)`.

*Alternativamente vía PowerShell (como Administrador):*
```powershell
New-NetFirewallRule -DisplayName "Sistema de Vacunacion HTTP 8000" -Direction Inbound -LocalPort 8000 -Protocol TCP -Action Allow -Profile Private
```

---

## 5. Puesta en Marcha del Servidor

### Opción A (Recomendada): Mediante el Script de Arranque
Ejecutar desde PowerShell:
```powershell
.\scripts\start_lan_server.ps1
```

### Opción B: Ejecución Manual con Waitress
```powershell
$env:DJANGO_SETTINGS_MODULE="config.settings.production"
.\.venv\Scripts\waitress-serve.exe --listen=0.0.0.0:8000 config.wsgi:application
```

---

## 6. Verificación de Acceso y Salud del Sistema

### Desde el Servidor:
* Panel de Control: [http://localhost:8000/](http://localhost:8000/)
* Healthcheck: [http://localhost:8000/health/](http://localhost:8000/health/) (debe retornar `{"status": "ok"}`)

### Desde Otras PCs de la Red Local:
Abrir Google Chrome, Microsoft Edge o Mozilla Firefox e ingresar a:
```text
http://192.168.1.50:8000
```
*(Sustituyendo `192.168.1.50` por la IP asignada al servidor).*

---

## 7. Políticas de Respaldo y Mantenimiento

### Respaldo de Base de Datos SQLite:
Detener el servidor Waitress (`Ctrl+C`) y copiar el archivo:
```powershell
Copy-Item db.sqlite3 "backups\db_backup_$(Get-Date -Format 'yyyyMMdd_HHmmss').sqlite3"
```

### Respaldo de Base de Datos PostgreSQL:
Con el servicio activo, ejecutar una copia consistente mediante `pg_dump`:
```powershell
pg_dump -U usuario_vacunas -h localhost -F c -b -v -f "backups\vacunacion_$(Get-Date -Format 'yyyyMMdd_HHmmss').backup" vacunatorio_db
```

---

## 8. Procedimiento de Actualización del Sistema
1. Detener el servidor Waitress.
2. Actualizar el código fuente (`git pull` o copia de nueva versión).
3. Instalar posibles nuevas dependencias: `pip install -r requirements\production.txt`.
4. Ejecutar migraciones: `python manage.py migrate --settings=config.settings.production`.
5. Re-ejecutar perfiles: `python manage.py configurar_perfiles --settings=config.settings.production`.
6. Recopilar estáticos: `python manage.py collectstatic --noinput --settings=config.settings.production`.
7. Reiniciar el servidor con `.\scripts\start_lan_server.ps1`.
