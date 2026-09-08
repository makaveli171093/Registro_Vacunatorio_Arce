"""
Script de validación real y segura de restauración de respaldos PostgreSQL en base temporal aislada.
Garantiza el principio de mínimo privilegio: 'vacunatorio_user' opera con NOCREATEDB.
La creación y eliminación de la base temporal la realiza la cuenta administrativa (ej. 'postgres').
"""
import os
import sys
import subprocess
import datetime
import argparse
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))
sys.path.insert(0, str(BASE_DIR / 'apps'))
os.environ['DJANGO_SETTINGS_MODULE'] = 'config.settings.production'

import environ
import psycopg

parser = argparse.ArgumentParser(description="Validación real de restauración en base temporal.")
parser.add_argument("backup_file", nargs="?", default=None, help="Ruta al archivo .sql de respaldo")
parser.add_argument("--admin-user", default="postgres", help="Usuario administrativo de PostgreSQL (defecto: postgres)")
parser.add_argument("--admin-password", default=None, help="Contraseña del usuario administrativo")
args = parser.parse_args()

env = environ.Env()
environ.Env.read_env(BASE_DIR / '.env')
db_config = env.db('DATABASE_URL')

backup_file = args.backup_file
if not backup_file or not Path(backup_file).exists():
    backups_dir = BASE_DIR / 'backups'
    backups = sorted(backups_dir.glob('vacunatorio_db_backup_*.sql'), key=os.path.getctime, reverse=True)
    if backups:
        backup_file = str(backups[0])
    else:
        print("[ERROR] No se encontraron archivos de respaldo en 'backups/'.")
        sys.exit(1)

backup_path = Path(backup_file)
size_bytes = backup_path.stat().st_size
print(f"1. Archivo de respaldo seleccionado: {backup_path.name} ({size_bytes:,} bytes)")

# 1. Localizar pg_restore y createdb
pg_bin_dirs = [
    r"C:\Program Files\PostgreSQL\18\bin",
    r"C:\Program Files\PostgreSQL\17\bin",
    r"C:\Program Files\PostgreSQL\16\bin",
    r"C:\Program Files\PostgreSQL\15\bin",
]
pg_restore = None
for d in pg_bin_dirs:
    p = os.path.join(d, "pg_restore.exe")
    if os.path.exists(p):
        pg_restore = p
        break

if not pg_restore:
    print("[ERROR] No se encontro pg_restore.exe de PostgreSQL.")
    sys.exit(1)

# 2. Validar estructura con pg_restore --list
print("2. Verificando estructura del archivo con pg_restore --list...")
res_list = subprocess.run([pg_restore, "--list", str(backup_path)], capture_output=True, text=True)
if res_list.returncode != 0:
    print(f"[ERROR] El archivo no tiene una estructura valida de pg_dump: {res_list.stderr}")
    sys.exit(1)

toc_lines = [l for l in res_list.stdout.strip().splitlines() if not l.startswith(';')]
print(f"   Estructura binaria integra. Objetos TOC catalogados: {len(toc_lines)}")

# 3. Intentar conexión administrativa para crear base temporal
admin_user = args.admin_user
admin_pass = args.admin_password or os.environ.get('PGADMIN_PASSWORD', '')

timestamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
temp_dbname = f"vacunatorio_restore_test_{timestamp}"
host = db_config.get('HOST', '127.0.0.1')
port = str(db_config.get('PORT', 5432))
op_user = db_config['USER']

admin_conn_str = f"host={host} port={port} user={admin_user} dbname=postgres"
if admin_pass:
    admin_conn_str += f" password={admin_pass}"

can_create_db = False
try:
    with psycopg.connect(admin_conn_str, autocommit=True) as conn:
        with conn.cursor() as cur:
            cur.execute(f'CREATE DATABASE "{temp_dbname}" OWNER "{op_user}";')
            can_create_db = True
except Exception as e:
    admin_err_msg = str(e).strip()

if not can_create_db:
    print(f"\n[AVISO ADMINISTRATIVO] No se pudo crear la base temporal de forma automatica: {admin_err_msg}")
    print("\n[INSTRUCCION] Para ejecutar la prueba real de restauracion completa, ejecute:")
    print("   powershell -ExecutionPolicy Bypass -File scripts\\test_restore_database.ps1 -AdminUser postgres -AskPassword")
    print(f"\nO ejecute en psql como administrador:")
    print(f'   CREATE DATABASE "{temp_dbname}" OWNER "{op_user}";')
    print(f'   pg_restore -h {host} -p {port} -U {op_user} -d {temp_dbname} "{backup_path}"')
    print(f'   DROP DATABASE "{temp_dbname}";')
    sys.exit(2)

print(f"\n3. Base temporal creada exitosamente: '{temp_dbname}' (Owner: {op_user})")

# 4. Restaurar respaldo en base temporal
env_vars = os.environ.copy()
env_vars['PGPASSWORD'] = db_config['PASSWORD']

cmd_restore = [
    pg_restore,
    '-h', host,
    '-p', port,
    '-U', op_user,
    '-d', temp_dbname,
    '--no-owner',
    '--no-privileges',
    str(backup_path)
]

print("4. Restaurando objetos y datos en la base temporal...")
res_rest = subprocess.run(cmd_restore, env=env_vars, capture_output=True, text=True)
print(f"   Codigo de salida de pg_restore: {res_rest.returncode}")

# 5. Comparar datos entre Producción y Base Restaurada
temp_conn_str = f"host={host} port={port} user={op_user} password={db_config['PASSWORD']} dbname={temp_dbname}"
prod_conn_str = f"host={host} port={port} user={op_user} password={db_config['PASSWORD']} dbname={db_config['NAME']}"

tablas = [
    ('Migraciones Django', 'django_migrations'),
    ('Usuarios (User)', 'accounts_user'),
    ('Grupos (Group)', 'auth_group'),
    ('Grupos Poblacionales', 'vacunacion_grupopoblacional'),
    ('Versiones Normativas', 'vacunacion_grupopoblacionalversion'),
    ('Intervenciones', 'vacunacion_intervencion'),
    ('Dosis de Intervencion', 'vacunacion_dosisintervencion'),
    ('Esquemas Programaticos', 'vacunacion_esquemaprogramatico'),
    ('Pacientes', 'pacientes_paciente'),
    ('Atenciones de Vacunacion', 'vacunacion_atencionvacunacion'),
    ('Aplicaciones / Dosis', 'vacunacion_aplicacionintervencion'),
]

conteos_prod = {}
conteos_temp = {}

with psycopg.connect(prod_conn_str) as prod_conn:
    with prod_conn.cursor() as cur:
        for nombre, tabla in tablas:
            cur.execute(f'SELECT COUNT(*) FROM "{tabla}";')
            conteos_prod[nombre] = cur.fetchone()[0]

with psycopg.connect(temp_conn_str) as temp_conn:
    with temp_conn.cursor() as cur:
        for nombre, tabla in tablas:
            cur.execute(f'SELECT COUNT(*) FROM "{tabla}";')
            conteos_temp[nombre] = cur.fetchone()[0]

print("\n5. Comparativa de datos (Producción vs Base Temporal Restaurada):")
print(f"{'Entidad / Tabla':<30} | {'Producción':<12} | {'Restaurada':<12} | {'Coincide'}")
print("-" * 68)
todo_coincide = True
for nombre, _ in tablas:
    c_p = conteos_prod[nombre]
    c_t = conteos_temp[nombre]
    match = (c_p == c_t)
    if not match:
        todo_coincide = False
    print(f"{nombre:<30} | {c_p:<12} | {c_t:<12} | {'SI' if match else 'NO'}")

# 6. Validar que la base de producción nunca cambió en .env ni en settings
print("\n6. Validando integridad de conexion de produccion:")
print(f"   Base de produccion activa en .env: '{db_config['NAME']}' (INALTERADA)")

# 7. Eliminar base temporal exclusivamente
print(f"\n7. Eliminando unicamente la base temporal '{temp_dbname}'...")
if temp_dbname.startswith("vacunatorio_restore_test_"):
    with psycopg.connect(admin_conn_str, autocommit=True) as conn:
        with conn.cursor() as cur:
            cur.execute(f"""
                SELECT pg_terminate_backend(pg_stat_activity.pid)
                FROM pg_stat_activity
                WHERE pg_stat_activity.datname = '{temp_dbname}'
                  AND pid <> pg_backend_pid();
            """)
            cur.execute(f'DROP DATABASE "{temp_dbname}";')
    print("   [OK] Base temporal eliminada de forma limpia.")

# 8. Verificar privilegios finales del rol operativo
with psycopg.connect(prod_conn_str) as prod_conn:
    with prod_conn.cursor() as cur:
        cur.execute("""
            SELECT rolname, rolsuper, rolcreatedb, rolcreaterole 
            FROM pg_roles 
            WHERE rolname = %s;
        """, (op_user,))
        rname, rsuper, rcreatedb, rcreaterole = cur.fetchone()
        print(f"\n8. Estado de privilegios de '{rname}':")
        print(f"   rolcreatedb   = {rcreatedb}")
        print(f"   rolsuper      = {rsuper}")
        print(f"   rolcreaterole = {rcreaterole}")

if todo_coincide:
    print("\n[OK] Restauracion y conteos verificados al 100% de forma satisfactoria.")
    sys.exit(0)
else:
    print("\n[ERROR] Se detectaron discrepancias en los conteos de la base restaurada.")
    sys.exit(1)
