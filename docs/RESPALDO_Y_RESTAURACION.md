# Guía de Respaldo y Restauración de Base de Datos — PostgreSQL

Este documento describe los procedimientos para generar respaldos seguros de `vacunatorio_db`, validar su integridad y realizar recuperaciones controladas sin comprometer la base de producción.

---

## 1. Política y Formato de Respaldos

- **Motor:** PostgreSQL 18.4 (`pg_dump` y `pg_restore`).
- **Formato:** Archivo binario personalizado de PostgreSQL (`-F c`), comprimido, atómico y con soporte de selección de tablas y restauración paralela.
- **Nomenclatura:** `vacunatorio_db_backup_YYYYMMDD_HHMMSS.sql`.
- **Ubicación Local:** `backups/`.
- **Política de Retención Efectiva:** Se conservan automáticamente los últimos **30 respaldos válidos** (eliminando los más antiguos por encima de esa cuota).
- **Protección de Datos:** Los archivos de respaldo contienen datos clínicos de pacientes. Deben almacenarse en directorios con permisos restringidos exclusivamente a la cuenta del operador/administrador del sistema.

> [!WARNING]
> **Respaldo en Segunda Ubicación (Seguridad ante daño físico de disco):**
> Los respaldos guardados dentro del mismo disco físico protegen frente a errores de base de datos, corrupción de tablas o eliminaciones accidentales, pero **NO protegen frente a pérdida, daño físico o robo del disco duro**.
> Se recomienda configurar periódicamente un destino externo seguro (disco externo USB cifrado o almacenamiento de red institucional) utilizando el parámetro `-DestinationDir`:
> ```powershell
> .\scripts\backup_postgresql.ps1 -DestinationDir "E:\RespaldosVacunatorio" -RetentionCount 30
> ```

---

## 2. Generación Manual y Automatizada de Respaldos

### A. Ejecución Manual
Ejecutar el script oficial de respaldo:
```powershell
.\scripts\backup_postgresql.ps1
```

*Mecanismo de seguridad y control:*
1. Bloqueo mutex con `run/backup.lock` para impedir ejecuciones simultáneas.
2. Extrae credenciales de `.env` sin mostrarlas en pantalla ni pasarlas por línea de comandos abierta.
3. Escribe a un archivo temporal `.sql.tmp`.
4. Valida la integridad estructural mediante `pg_restore --list`.
5. Si la validación es exitosa, renombra a `.sql` definitivo. Si falla, elimina el archivo temporal.
6. Registra el tamaño, fecha y duración en `logs/backup.log` con rotación automática (5 MB, 5 archivos históricos).
7. Aplica la política de retención conservando los últimos 30 respaldos válidos.

---

## 3. Principio de Privilegios Mínimos de PostgreSQL

La cuenta operativa del sistema `vacunatorio_user` opera estrictamente con privilegios mínimos:
- `rolcreatedb = false` (No puede crear ni alterar bases de datos).
- `rolsuper = false` (No es superusuario).
- `rolcreaterole = false` (No puede crear otros roles ni modificar privilegios).

Bajo ninguna circunstancia se debe otorgar `CREATEDB` a `vacunatorio_user`.

---

## 4. Prueba Real de Restauración en Base Temporal

Para validar que un respaldo es 100% funcional y recuperable:
```powershell
.\scripts\test_restore_database.ps1 -AdminUser postgres -AskPassword
```

*Flujo de prueba:*
1. La cuenta administrativa (`postgres`) crea una base de datos temporal con nombre inequívoco (`vacunatorio_restore_test_YYYYMMDD_HHMMSS`).
2. Se restaura el último respaldo con `pg_restore`.
3. Se comparan los conteos de las 11 entidades clave entre producción y la base temporal (migraciones, usuarios, grupos, grupos poblacionales, versiones, intervenciones, dosis, esquemas, pacientes, atenciones, aplicaciones).
4. Se verifica que la base de producción nunca cambió de base.
5. Se elimina exclusivamente la base temporal creada para la prueba.
6. Se confirma que `vacunatorio_user` continúa con `rolcreatedb = false`.

---

## 5. Procedimiento de Restauración en un Servidor Nuevo / Recuperación ante Desastres

Para restaurar el sistema en un nuevo equipo:

### Paso 1: Instalar PostgreSQL 18 y Crear Usuario
En el nuevo servidor, ejecutar desde la consola administrativa de PostgreSQL (`psql -U postgres`):
```sql
CREATE USER "vacunatorio_user" WITH PASSWORD 'CONTRASEÑA_SEGURA' NOCREATEDB NOSUPERUSER NOCREATEROLE;
CREATE DATABASE "vacunatorio_db" OWNER "vacunatorio_user";
GRANT ALL PRIVILEGES ON DATABASE "vacunatorio_db" TO "vacunatorio_user";
```

### Paso 2: Restaurar los Datos
Ejecutar `pg_restore` apuntando al archivo de respaldo:
```powershell
$env:PGPASSWORD = "CONTRASEÑA_SEGURA"
& "C:\Program Files\PostgreSQL\18\bin\pg_restore.exe" -h 127.0.0.1 -p 5432 -U vacunatorio_user -d vacunatorio_db -v ".\backups\vacunatorio_db_backup_YYYYMMDD_HHMMSS.sql"
$env:PGPASSWORD = $null
```

### Paso 3: Configurar el Entorno del Sistema
1. Clonar o copiar el repositorio del proyecto.
2. Crear el archivo `.env` con la `DATABASE_URL` y la `DJANGO_SECRET_KEY`.
3. Instalar dependencias en `.venv`:
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\pip.exe install -r requirements\production.txt
   ```
4. Recopilar estáticos:
   ```powershell
   .\.venv\Scripts\python.exe manage.py collectstatic --noinput --settings=config.settings.production
   ```
5. Iniciar el servidor:
   ```powershell
   .\scripts\start_lan_server.ps1
   ```
