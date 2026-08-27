# Sistema de Registro de Vacunación

Sistema web modular para el control, registro diario y seguimiento de vacunaciones en establecimientos de salud, diseñado inicialmente para operar en red de área local (LAN) y preparado para migración a infraestructura institucional y servicios API REST.

---

## Objetivo

Reemplazar de manera eficiente y segura las hojas de cálculo (Excel) utilizadas actualmente para el registro diario de vacunaciones, garantizando:
* Mayor velocidad y ergonomía en la captura de datos de pacientes y dosis.
* Integridad transaccional y persistencia relacional.
* Funcionamiento ininterrumpido en redes locales sin necesidad de conexión a Internet externa.
* Extensibilidad para integración futura con otros sistemas institucionales de salud.

---

## Tecnologías

* **Lenguaje:** Python 3.10+
* **Framework Web:** Django 5.1+
* **Gestión de Entorno:** `django-environ`
* **Base de Datos:** Relacional (SQLite en desarrollo local, configurable para PostgreSQL en producción)
* **Frontend:** Django Templates + Bootstrap 5 + Bootstrap Icons + HTMX (100% alojados localmente)
* **Arquitectura de Software:** Monolito Modular Django

---

## Arquitectura

El proyecto está diseñado bajo un enfoque de **Monolito Modular**, separando las responsabilidades por áreas de negocio dentro del paquete `apps/`.

* **Configuración desacoplada:** Estructura modular de settings (`base.py`, `local.py`, `production.py`).
* **Seguridad y Usuario Base:** Modelo `accounts.User` personalizado que hereda de `AbstractUser` configurado desde el inicio del proyecto (`AUTH_USER_MODEL`).
* **Modelos Base:** `TimeStampedModel` para trazabilidad automática de creación y modificación de registros.
* **Sin dependencias externas en tiempo de ejecución:** Todos los recursos frontend (CSS, JS, Fonts) están embebidos en el servidor local.

---

## Aplicaciones Django

| Aplicación | Responsabilidad |
| :--- | :--- |
| **`apps.core`** | Modelos abstractos compartidos (`TimeStampedModel`), dashboard principal y utilidades generales. |
| **`apps.accounts`** | Modelo de usuario personalizado, autenticación, control de accesos y permisos. |
| **`apps.pacientes`** | Gestión básica, identificación, antecedentes e historial clínico de vacunación. |
| **`apps.vacunacion`** | Módulo central: registro diario de dosis, biológicos aplicados y esquemas de vacunación. |
| **`apps.reportes`** | Generación de reportes diarios, mensuales, consolidados y exportaciones. |
| **`apps.auditoria`** | Trazabilidad y seguimiento de operaciones críticas en el sistema. |

---

## Instalación

### 1. Clonar o acceder al directorio del proyecto:
```bash
cd "d:\DESARROLLO\PRODUCCION JARED\REGISTRO DE VACUNAS"
```

### 2. Crear y activar el entorno virtual:
* **En Windows (PowerShell):**
  ```powershell
  python -m venv .venv
  .venv\Scripts\Activate.ps1
  ```
* **En Linux / macOS:**
  ```bash
  python3 -m venv .venv
  source .venv/bin/activate
  ```

### 3. Instalar dependencias del proyecto:
* **Para desarrollo local:**
  ```bash
  pip install -r requirements/local.txt
  ```
* **Para producción:**
  ```bash
  pip install -r requirements/production.txt
  ```

---

## Variables de Entorno

Copie el archivo de plantilla `.env.example` para crear su archivo `.env` local:

```bash
cp .env.example .env
```

Parámetros disponibles en `.env`:

```ini
DEBUG=True
SECRET_KEY=django-insecure-clave-secreta-para-desarrollo-local
ALLOWED_HOSTS=localhost,127.0.0.1,192.168.1.100
DATABASE_URL=sqlite:///db.sqlite3
LANGUAGE_CODE=es
TIME_ZONE=America/La_Paz
ENVIRONMENT=development
```

---

## Migraciones

Para inicializar la base de datos con el modelo de usuario personalizado y las tablas base:

```bash
python manage.py makemigrations accounts
python manage.py makemigrations core pacientes vacunacion reportes auditoria
python manage.py migrate
```

---

## Creación de Administrador

Cree el primer superusuario para administrar el sistema e iniciar sesión:

```bash
python manage.py createsuperuser
```

Siga las instrucciones en la consola para ingresar:
* **Usuario**
* **Correo electrónico**
* **Contraseña**

---

## Ejecución en Desarrollo

Para iniciar el servidor de desarrollo local:

```bash
python manage.py runserver 0.0.0.0:8000
```

* **Panel Principal / Dashboard:** [http://127.0.0.1:8000/](http://127.0.0.1:8000/)
* **Inicio de Sesión:** [http://127.0.0.1:8000/accounts/login/](http://127.0.0.1:8000/accounts/login/)
* **Panel de Administración Django:** [http://127.0.0.1:8000/admin/](http://127.0.0.1:8000/admin/)

---

## Estructura del Proyecto

```text
REGISTRO DE VACUNAS/
├── .env.example
├── .gitignore
├── manage.py
├── README.md
├── requirements/
│   ├── base.txt
│   ├── local.txt
│   └── production.txt
├── config/
│   ├── __init__.py
│   ├── asgi.py
│   ├── wsgi.py
│   ├── urls.py
│   └── settings/
│       ├── __init__.py
│       ├── base.py
│       ├── local.py
│       └── production.py
├── apps/
│   ├── __init__.py
│   ├── core/
│   │   ├── models.py
│   │   ├── views.py
│   │   ├── urls.py
│   │   └── tests.py
│   ├── accounts/
│   │   ├── models.py
│   │   ├── admin.py
│   │   ├── views.py
│   │   ├── urls.py
│   │   └── tests.py
│   ├── pacientes/
│   ├── vacunacion/
│   ├── reportes/
│   └── auditoria/
├── templates/
│   ├── base.html
│   ├── includes/
│   ├── accounts/
│   │   └── login.html
│   └── core/
│       └── dashboard.html
├── static/
│   ├── css/main.css
│   ├── js/main.js
│   └── vendor/
│       ├── bootstrap/
│       ├── bootstrap-icons/
│       └── htmx/
└── docs/
    └── ARCHITECTURE.md
```
