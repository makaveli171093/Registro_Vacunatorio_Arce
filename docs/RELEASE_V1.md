# Registro de Vacunación — Versión 1.0

Fecha de cierre: 2026-09-08

Stack:
- Python
- Django
- PostgreSQL
- Waitress
- Bootstrap 5
- HTMX
- WhiteNoise
- openpyxl

Módulos:
- Registro Diario
- Historial
- Reportes
- Configuración
- Usuarios

Reglas principales:
- una atención por paciente/fecha;
- varias aplicaciones por atención;
- misma dosis no duplicable en la misma atención;
- edición/quitar solo el mismo día;
- registros anteriores read-only;
- configuración normativa versionada.

Infraestructura:
- PostgreSQL para producción;
- SQLite solamente desarrollo/QA;
- Waitress en Windows;
- LAN;
- healthcheck.
