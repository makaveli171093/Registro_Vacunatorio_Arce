# Sistema de Registro de Vacunación

Sistema web modular para el control, registro diario y seguimiento de vacunaciones en establecimientos de salud, diseñado para operar en red de área local (LAN) institucional sobre Windows Server / PC con PostgreSQL y servidor WSGI Waitress.

---

## ESTADO DEL PROYECTO — v1.0

El sistema se encuentra formalmente cerrado y validado en su **Versión 1.0**, con las siguientes funcionalidades operativas implementadas y verificadas:

1. **Registro Diario:** Panel de captura diaria ágil y ergonómico para personal de enfermería y registro en puesto de vacunación.
2. **Búsqueda y creación de pacientes:** Búsqueda reactiva por C.I., nombres, apellidos o celular, y alta rápida de nuevos pacientes en modal integrado sin salir del flujo de atención.
3. **Registro de múltiples aplicaciones en una atención:** Vinculación de una atención diaria por paciente con una o más aplicaciones de dosis administradas en la misma jornada.
4. **Prevención de duplicados:** Validación de unicidad que impide registrar la misma dosis más de una vez en la misma atención de un paciente.
5. **Edición del mismo día:** Corrección directa de esquema o notas de una dosis aplicada durante la jornada del día actual.
6. **Quitar aplicación del mismo día:** Eliminación física directa de aplicaciones registradas por error durante la jornada de hoy, con eliminación automática de atenciones que queden sin dosis.
7. **Cierre automático de registros anteriores:** Los registros de fechas previas quedan protegidos en modo estricto de solo lectura (no modificables ni eliminables).
8. **Historial de Vacunación:** Módulo de consulta cronológica de todas las dosis y atenciones históricas aplicadas a un paciente con filtros por rango de fechas y biológicos.
9. **Reportes operativos:** Estadísticas y resúmenes institucionales por intervención, por dosis y por grupo poblacional en rangos de fecha seleccionables.
10. **Exportación CSV/XLSX:** Generación y descarga de datos en formato CSV (con BOM UTF-8 para Excel) y libros Microsoft Excel XLSX nativos multipágina con openpyxl.
11. **Configuración programática versionada:** Módulo de administración del catálogo PAI (grupos poblacionales, versiones normativas con rangos de edad, biológicos, dosis y esquemas con vigencia temporal y cierre en cascada).
12. **Usuarios y perfiles:** Control de acceso institucional con 3 perfiles operativos (`Administrador`, `Registrador`, `Consulta y Reportes`) y módulo institucional de gestión de cuentas.
13. **PostgreSQL:** Base de datos relacional de producción (`vacunatorio_db`), con transacciones ACID y bloqueos de fila (`SELECT FOR UPDATE`).
14. **Waitress:** Servidor de aplicaciones WSGI para entornos Windows institucionales en red local.
15. **WhiteNoise:** Servidor optimizado de archivos estáticos locales con compresión y versionado manifest.
16. **Despliegue LAN:** Scripts de automatización en PowerShell y soporte para múltiples terminales en red de área local.
17. **Healthcheck:** Endpoint de diagnóstico `/health/` para monitoreo continuo del estado del servicio y conectividad de base de datos.

---

## Tecnologías y Stack

* **Lenguaje:** Python 3.12+
* **Framework Web:** Django 5.1+
* **Gestión de Configuración:** `django-environ`
* **Base de Datos:** PostgreSQL en producción (SQLite únicamente para desarrollo local y testing)
* **Servidor WSGI:** Waitress
* **Archivos Estáticos:** WhiteNoise
* **Frontend:** Django Templates + Bootstrap 5 + Bootstrap Icons + HTMX (100% alojados localmente, sin conexión externa requerida)
* **Planillas Excel:** `openpyxl`

---

## Arquitectura

El proyecto está diseñado bajo un enfoque de **Monolito Modular**, separando las responsabilidades por áreas de negocio dentro del paquete `apps/`:

| Aplicación | Responsabilidad |
| :--- | :--- |
| **`apps.core`** | Modelos base (`TimeStampedModel`), dashboard institucional y endpoint de monitoreo `/health/`. |
| **`apps.accounts`** | Modelo `User` personalizado, autenticación, perfiles operativos institucionales y gestión de usuarios. |
| **`apps.pacientes`** | Identificación, alta, edición, estado activo/inactivo y cálculo cronológico exacto de edad. |
| **`apps.vacunacion`** | Catálogo programático PAI versionado, panel de configuración, Registro Diario e Historial de Vacunación. |
| **`apps.reportes`** | Agregaciones, resúmenes estadísticos y exportaciones seguras en formatos CSV y Excel XLSX. |
| **`apps.auditoria`** | Registro inmutable de eventos y cambios sobre la configuración programática. |

---

## Documentación del Sistema

Toda la documentación técnica y operativa se encuentra disponible en la carpeta `docs/`:

* [`docs/RELEASE_V1.md`](docs/RELEASE_V1.md): Documento de cierre formal y alcance de la Versión 1.0.
* [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md): Principios arquitectónicos, modelo de dominio y diseño detallado.
* [`docs/DEPLOYMENT_LAN.md`](docs/DEPLOYMENT_LAN.md): Guía de despliegue paso a paso en red de área local (LAN).
* [`docs/INICIO_AUTOMATICO_WINDOWS.md`](docs/INICIO_AUTOMATICO_WINDOWS.md): Configuración de arranque automático del servidor como servicio o tarea programada en Windows.
* [`docs/RESPALDO_Y_RESTAURACION.md`](docs/RESPALDO_Y_RESTAURACION.md): Procedimientos de copia de seguridad periódica y restauración de PostgreSQL.
* [`docs/SOLUCION_PROBLEMAS_LAN.md`](docs/SOLUCION_PROBLEMAS_LAN.md): Diagnóstico y resolución de incidencias de conectividad y operación en red.

---

## Ejecución de Pruebas

Para ejecutar la suite completa de pruebas unitarias:

```powershell
.\.venv\Scripts\python.exe manage.py test
```

Verificación del estado del sistema:

```powershell
.\.venv\Scripts\python.exe manage.py check --settings=config.settings.production
```
