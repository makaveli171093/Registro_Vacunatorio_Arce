# Arquitectura del Sistema de Registro de Vacunación

Este documento describe los principios de diseño, decisiones arquitectónicas y la estructura organizativa del **Sistema de Registro de Vacunación**.

---

## 1. Visión y Principios de Diseño

El sistema reemplaza las planillas de cálculo (Excel) actualmente empleadas para el registro diario de vacunaciones en centros de salud. Nace para operar inicialmente dentro de una **Red de Área Local (LAN)** con alta velocidad y confiabilidad en entornos sin internet constante, pero está arquitectónicamente proyectado para migrar sin fricciones a un servidor institucional en la nube y exponer APIs seguras a otros sistemas de salud.

### Principios Fundamentales:
* **Monolito Modular:** Separación rigurosa por dominios de negocio dentro de Django (`apps/`), facilitando el mantenimiento y posterior extracción a microservicios o APIs si la escala lo requiere.
* **Separación de Responsabilidades:** Las vistas/controladores coordinan la interacción; la lógica de negocio reside en servicios/modelos; los templates no contienen lógica sensible.
* **Operatividad 100% Offline / Red Local:** Cero dependencias externas en tiempo de ejecución (assets de Bootstrap 5, Bootstrap Icons y HTMX almacenados localmente).
* **Extensibilidad sin Deuda Técnica:** Configuración temprana del modelo de usuario personalizado (`AUTH_USER_MODEL = 'accounts.User'`) antes de la primera migración de base de datos.
* **Compatibilidad de Base de Datos:** Desarrollo local con SQLite y soporte nativo vía `django-environ` para PostgreSQL en producción mediante variables de entorno (`DATABASE_URL`).

---

## 2. Estructura de Aplicaciones (`apps/`)

El proyecto organiza sus componentes en módulos independientes según su responsabilidad:

```
apps/
├── core/         # Modelos abstractos (TimeStampedModel), vistas comunes y dashboard
├── accounts/     # Autenticación, modelo User personalizado, permisos y administración
├── pacientes/    # Dominio de pacientes, identificación y antecedentes
├── vacunacion/   # Dominio principal: registro diario, biológicos, esquemas y aplicaciones
├── reportes/     # Informes diarios, mensuales, consolidados y exportaciones
└── auditoria/    # Registro de eventos, trazabilidad y control de cambios
```

---

## 3. Decisiones Técnicas Clave

### 3.1 Modelo de Usuario Personalizado (`accounts.User`)
* **Decisión:** Heredar de `AbstractUser` e instaurar `AUTH_USER_MODEL = 'accounts.User'` en los cimientos del proyecto.
* **Justificación:** Django desaconseja iniciar proyectos con el modelo `auth.User` estándar porque sustituirlo a posteriori requiere refactorizaciones complejas y migraciones de base de datos riesgosas.

### 3.2 Modelos Base Reutilizables (`core.models.TimeStampedModel`)
* **Decisión:** Modelo abstracto con marcas de tiempo (`created_at`, `updated_at`).
* **Justificación:** Centraliza la auditoría temporal estándar para todas las tablas del dominio sin duplicar código.

### 3.3 Configuración Multi-Entorno (`config/settings/`)
* **`base.py`:** Configuración compartida (apps instaladas, middlewares, templates, i18n, regionalización para Bolivia `America/La_Paz`).
* **`local.py`:** Modo `DEBUG = True`, hosts permisivos para LAN, SQLite local.
* **`production.py`:** Modo `DEBUG = False`, cabeceras de seguridad configurables (HSTS, SSL condicional), base de datos de producción (`DATABASE_URL`).
* **Gestión de Entorno:** Se utiliza exclusivamente `django-environ` para leer archivos `.env` sin dependencias redundantes.

### 3.4 Interfaz de Usuario Desktop-First y LAN-Ready
* **Decisión:** Django Templates + Bootstrap 5 + Bootstrap Icons + HTMX descargados localmente en `static/vendor/`.
* **Justificación:** Ofrece una transición ergonómica desde Excel para usuarios administrativos y de enfermería (alta densidad de datos, carga instantánea sin latencia externa, interactividad reactiva vía HTMX sin la complejidad de frameworks SPA).

---

## 4. Evolución Futura y Preparación para APIs

La arquitectura prevé:
1. **Incorporación de Django REST Framework:** Las URLs están estructuradas bajo namespaces (`app_name`), permitiendo incorporar fácilmente rutas `/api/v1/` que consuman la misma capa de servicios y modelos.
2. **PostgreSQL en Servidor Institucional:** La configuración de base de datos no utiliza dialectos exclusivos de SQLite. Al desplegar en servidor institucional, solo se requiere definir `DATABASE_URL=postgres://...` en `.env`.
3. **Auditoría Avanzada y Soft Delete:** Diseñado para integrarse en la siguiente fase de desarrollo cuando se especifiquen los flujos del registro de vacunación y pacientes.
