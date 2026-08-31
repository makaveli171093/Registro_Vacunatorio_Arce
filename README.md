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

## Aplicaciones y Modelos del Dominio

| Aplicación | Modelos | Responsabilidad |
| :--- | :--- | :--- |
| **`apps.core`** | `TimeStampedModel` | Modelos abstractos base con auditoría temporal (`created_at`, `updated_at`), dashboard y utilidades compartidas. |
| **`apps.accounts`** | `User` | Modelo de usuario personalizado que hereda de `AbstractUser`, autenticación y control de accesos. |
| **`apps.pacientes`** | `Paciente` | Registro e identificación de pacientes, C.I. opcional normalizado (`NULL`), números de celular compartidos y cálculo cronológico dinámico de edad (`paciente.edad_en(fecha)`). |
| **`apps.vacunacion`** | `Intervencion`, `DosisIntervencion`, `GrupoPoblacional`, `EsquemaProgramatico` | Catálogo unificado de intervenciones sanitarias (vacunas biológicas, suplementos como Vitamina A), esquemas de dosis flexibles (`PROTECT` en borrado), grupos poblacionales y esquemas programáticos multidimensionales. |
| **`apps.reportes`** | *(Estructura preparada)* | Generación de reportes diarios, mensuales, consolidados y exportaciones. |
| **`apps.auditoria`** | *(Estructura preparada)* | Trazabilidad y seguimiento de operaciones críticas en el sistema. |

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

Para inicializar o actualizar la base de datos con las migraciones del proyecto:

```bash
python manage.py makemigrations accounts pacientes vacunacion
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

## Pruebas Automatizadas

Para ejecutar la suite completa de pruebas unitarias:

```bash
python manage.py test
```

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
│   │   ├── models.py                          # TimeStampedModel
│   │   ├── views.py                           # DashboardView
│   │   ├── urls.py
│   │   └── tests.py
│   ├── accounts/
│   │   ├── models.py                          # User(AbstractUser)
│   │   ├── admin.py                           # CustomUserAdmin
│   │   ├── views.py                           # UserLoginView, UserLogoutView
│   │   ├── urls.py
│   │   └── tests.py
│   ├── pacientes/
│   │   ├── models.py                          # Paciente (CI opcional, Celular compartido)
│   │   ├── admin.py                           # PacienteAdmin
│   │   ├── services.py                        # EdadPaciente y cálculo cronológico exacto
│   │   ├── views.py
│   │   ├── urls.py
│   │   └── tests.py
│   ├── vacunacion/
│   │   ├── models.py                          # Intervencion, DosisIntervencion, GrupoPoblacional, EsquemaProgramatico
│   │   ├── admin.py                           # IntervencionAdmin (Inline Dosis), DosisIntervencionAdmin, EsquemaProgramaticoAdmin
│   │   ├── views.py
│   │   ├── urls.py
│   │   └── tests.py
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


