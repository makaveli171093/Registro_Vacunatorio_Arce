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
├── vacunacion/   # Dominio principal: registro diario, biológicos, esquemas, servicios y panel de configuración
├── reportes/     # Informes diarios, mensuales, consolidados y exportaciones
└── auditoria/    # Registro de eventos, trazabilidad inmutable y control de cambios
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

## 4. Diseño del Dominio y Evolución del Catálogo

### 4.1 Pacientes
* **Identificación Opcional y Normalizada (`ci`):** El C.I. es opcional para permitir el registro de recién nacidos y menores de edad. Cuando está ausente se normaliza a `NULL` (`None`), lo que permite que múltiples pacientes sin C.I. coexistan sin colisiones de unicidad en bases de datos relacionales (SQLite / PostgreSQL). Cuando existe un valor real, su unicidad está garantizada por constraint de base de datos.
* **Celular No Único (`celular`):** Se diseñó explícitamente sin restricción `UNIQUE` para reflejar la realidad del centro de salud, donde padres o tutores comparten su número de contacto para múltiples hijos.
* **No Persistencia de la Edad (`fecha_nacimiento` vs. `edad_en`):** La edad cambia diariamente. Almacenarla en una columna provocaría inconsistencias graves con registros históricos. El sistema mantiene `fecha_nacimiento` como fuente de verdad y provee el método `paciente.edad_en(fecha)` y el objeto de valor `EdadPaciente` para calcular con exactitud cronológica los años, meses y días cumplidos al momento de cualquier consulta o aplicación de vacuna.
* **Tolerancia a Nombres y Duplicados:** No se crean restricciones artificiales como `(nombres, fecha_nacimiento) = UNIQUE` para no impedir registrar pacientes homónimos legítimos.

### 4.2 Generalización del Catálogo: `Intervencion` y `DosisIntervencion` (Fase 03A)
* **Motivación Clínica:** El registro institucional diario no contiene exclusivamente vacunas biológicas; también abarca suplementos nutricionales (ej. Vitamina A de 100.000 UI y 200.000 UI) y otras intervenciones sanitarias programáticas.
* **`Intervencion`:** Admite vacunas, suplementos y otros biológicos (`TipoIntervencion`: `VACUNA`, `SUPLEMENTO`, `OTRO`). Conserva un código técnico estable (`codigo`), nombre oficial, nombre corto y control de disponibilidad activa.
* **`DosisIntervencion`:** Admite tanto dosis secuenciales (`1RA`, `2DA`, `3RA`, `UNICA`, `REFUERZO_1`) como dosificaciones especiales de suplementos (`100000_UI`, `200000_UI`). Posee restricción de unicidad compuesta `(intervencion, codigo)`.
* **Integridad Referencial (`PROTECT`):** La relación entre `DosisIntervencion` e `Intervencion` utiliza `on_delete=models.PROTECT` para impedir el borrado accidental en cascada de intervenciones con dosis configuradas.

### 4.3 Versionado Temporal de Grupos y Esquemas Programáticos (Fase 03A.2 / Fase 03A.2.1)
* **Separación de Identidad y Versión:** `GrupoPoblacional` mantiene la identidad pública estable (`codigo = MENOR_1`), mientras que `GrupoPoblacionalVersion` versiona los criterios normativos y rangos etarios (`edad_minima_meses`, `edad_maxima_meses`, `vigente_desde`, `vigente_hasta`).
* **Vigencia Obligatoria y Explícita:** `EsquemaProgramatico` vincula `GrupoPoblacionalVersion` y `DosisIntervencion`, incorporando `vigente_desde` (obligatorio, definido explícitamente) y `vigente_hasta` (opcional, `NULL` = vigente indefinidamente).
* **Integridad y Restricción de Base de Datos:**
  - `UniqueConstraint(fields=['grupo_poblacional', 'vigente_desde'], name='unique_grupo_version_inicio')`.
  - `UniqueConstraint(fields=['grupo_version', 'dosis', 'vigente_desde'], name='unique_esquema_version_dosis_inicio')`.
* **Validadores Puros (`apps/vacunacion/validators.py`):**
  - Módulo independiente sin efectos secundarios en base de datos para desacoplar modelos y servicios.
  - `validar_contencion_temporal_esquema`: Garantiza que todo esquema esté estrictamente contenido dentro de su versión de grupo (`esquema.vigente_desde >= grupo_version.vigente_desde` y `esquema.vigente_hasta <= grupo_version.vigente_hasta`). Si la versión está cerrada, el esquema no puede tener vigencia abierta.
  - `validar_solapamiento_versiones_grupo` y `validar_solapamiento_esquemas`: Valida límites inclusivos temporales.
* **Cierre en Cascada Atómico con Auditoría:**
  - Al cerrar una versión de grupo en fecha `F`, todos los esquemas asociados con vigencia abierta o posterior a `F` se cierran en `F` dentro de la misma transacción atómica, registrando auditoría individual para cada entidad ajustada. Si existe un esquema que inicia después de `F`, la operación se rechaza por inconsistencia.
* **Semántica de `activo` y Diferenciación de Consultas:**
  1. **Configuración Operativa Actual (`operativos_en` / `obtener_esquemas_disponibles_para_registro`):** Utilizada para la captura normal de registros actuales. Exige vigencia temporal en fecha y que toda la cadena esté habilitada (`Grupo.activo`, `Version.activo`, `Esquema.activo`, `Dosis.activa`, `Intervencion.activa`).
  2. **Configuración Normativa Histórica (`historicos_en` / `obtener_esquemas_historicos_en`):** Responde a "¿Qué esquema correspondía normativamente a esta fecha de atención?". Evalúa únicamente la vigencia temporal normativa en la fecha de atención sin descartar registros por haber sido desactivados administrativamente en el presente.
  3. **Futura Captura Atrasada Controlada:** La arquitectura permite que atenciones pasadas se registren asociándolas a la configuración normativa que correspondía a la fecha real de atención.
* **Optimización Contra N+1:** Todas las consultas de esquemas incluyen `select_related('grupo_version__grupo_poblacional', 'dosis__intervencion')`.

### 4.5 Cargador Inicial Idempotente del Catálogo Programático (Fase 03B.2)
* **Management Command:** `python manage.py cargar_catalogo_programatico` (`apps/vacunacion/management/commands/cargar_catalogo_programatico.py`).
* **Parámetros Obligatorios:**
  - `--vigente-desde YYYY-MM-DD`: Fecha de inicio de vigencia definida explícitamente (sin valor por defecto).
  - `--usuario USERNAME`: Identificador del usuario auditor responsable (requiere permiso `vacunacion.manage_programmatic_configuration` o superusuario).
* **Parámetros Opcionales:**
  - `--nombre-version`: Nombre descriptivo de la versión normativa (default: "Configuración programática inicial").
  - `--dry-run`: Validación y simulación completa del catálogo en memoria con rollback total dentro de `@transaction.atomic`.
* **Idempotencia Estricta y Detección de Conflictos:**
  - Si una entidad ya existe con datos idénticos, se contabiliza como existente sin duplicar registros ni auditorías falsas.
  - Si una entidad existe con datos incompatibles (ej. tipo diferente o rango etario discordante), aborta inmediatamente con `ValidationError` y ejecuta rollback completo.
* **Trazabilidad y Manejo de Casos Especiales:**
  - `CD`: Marcada como `NO_CARGAR_DUPLICADO` (error humano del Excel), preservando la correspondencia única de `CC` hacia `VIT_A / 200000_UI`.
  - `COVID` y `VACUNACION_EXTRAORDINARIA`: Marcadas como `GRUPO_SIN_ESQUEMA_ESTATICO`. Se crean sus grupos poblacionales y versiones iniciales (con rangos etarios `NULL`), reservando la definición de esquemas a la administración dinámica posterior.
* **Auditoría Inmutable:** Cada entidad creada registra su snapshot correspondiente en `RegistroAuditoriaConfiguracion` vinculada al usuario operador.

### 4.6 Auditoría Inmutable de Configuración (`apps.auditoria`)
* **Modelo `RegistroAuditoriaConfiguracion`:** Almacena de forma inmutable usuario responsable, timestamp, acción (`CREAR`, `MODIFICAR`, `ACTIVAR`, `DESACTIVAR`, `CERRAR_VIGENCIA`, `CREAR_VERSION`), entidad, ID y snapshots JSON de valores anteriores y nuevos.
* **Atomicidad con la Transacción:** La auditoría participa en la misma transacción de base de datos; si una operación falla, no se genera ningún registro de auditoría engañoso.

### 4.7 Modelo Transaccional del Registro Diario de Vacunación (Fase 04A)
* **`AtencionVacunacion` (Cabecera de Visita Diaria):**
  - Representa la atención de un paciente en una fecha determinada.
  - `UniqueConstraint(fields=['paciente', 'fecha_atencion'], name='unique_atencion_paciente_fecha')`: Garantiza exactamente una atención por paciente y día.
  - `creada_por`: Usuario que abrió originalmente el registro de atención. Permanece inmutable si otro operador agrega aplicaciones más tarde.
  - `edad_paciente`: Cálculo dinámico de edad cronológica al vuelo mediante `paciente.edad_en(fecha_atencion)` sin persistir columnas fijas.
* **`AplicacionIntervencion` (Detalle de Dosis Administrada):**
  - `UniqueConstraint(fields=['atencion', 'dosis'], name='unique_aplicacion_atencion_dosis')`: Impide registrar accidentalmente dos veces la misma dosis para el mismo paciente y fecha.
  - Redundancia controlada de `esquema_programatico` (trazabilidad normativa) y `dosis` (clave de unicidad), exigiendo `aplicacion.dosis_id == aplicacion.esquema_programatico.dosis_id`.
  - `registrado_por`: Trazabilidad individual del usuario operador que administró y registró cada dosis.
* **Capa de Servicios (`registrar_atencion_vacunacion`):**
  - Encapsulación atómica (`@transaction.atomic`).
  - Validación de fecha contra futuro y fecha de nacimiento.
  - Validación de límites etarios normativos (`edad_minima_meses <= edad <= edad_maxima_meses`).
  - Detección previa de duplicados intra-solicitud y contra atenciones previas con mensajes de dominio amigables.
  - Defensa ante concurrencia con `select_for_update()` y captura de `IntegrityError` con savepoints anidados.
  - Soporte de modo histórico (`usar_configuracion_historica=True`) para futura captura atrasada.

#### 4.7.1 Protección de Integridad del Historial Transaccional (Fase 04A.1)
* **Inmutabilidad Estructural de Esquemas Utilizados:** Si un `EsquemaProgramatico` ya cuenta con aplicaciones registradas, se bloquea la modificación directa de sus campos estructurales (`grupo_version`, `dosis`, `vigente_desde`).
* **Inmutabilidad Estructural de Versiones de Grupo Utilizadas:** Si una `GrupoPoblacionalVersion` posee esquemas con aplicaciones registradas, se bloquea la modificación directa de sus límites etarios (`edad_minima_meses`, `edad_maxima_meses`), `grupo_poblacional` y `vigente_desde`.
* **Inmutabilidad de Dosis Utilizadas:** Una `DosisIntervencion` utilizada en registros de vacunación no puede cambiar su `intervencion` vinculada.
* **Cierre Temporal Inclusivo vs. Aplicaciones Existentes:** Tanto al cerrar un `EsquemaProgramatico` como una `GrupoPoblacionalVersion`, la fecha de cierre `vigente_hasta` no puede ser cronológicamente anterior a la fecha de atención de ninguna aplicación registrada bajo su jerarquía (`vigente_hasta >= max(fecha_atencion)`).
* **Campos No Estructurales Editables:** Campos administrativos como `activo`/`activa`, `orden` o descripciones pueden modificarse sin alterar el significado de las vacunaciones históricas.
* **Atomicidad y Cero Auditorías Espurias:** Las validaciones abortan antes de modificar la base de datos o emitir registros de auditoría engañosos.

#### 4.7.2 Inmutabilidad de Identidad del Catálogo Utilizado (Fase 04A.2)
* **Inmutabilidad de Identidad de Intervención:** Una `Intervencion` utilizada en registros de vacunación a través de sus dosis no puede modificar `codigo`, `nombre`, `tipo` ni `nombre_corto`. Se permiten cambios en `descripcion`, `orden` y `activa`.
* **Inmutabilidad de Identidad de Dosis:** Una `DosisIntervencion` utilizada en aplicaciones no puede modificar `intervencion`, `codigo` ni `nombre`. Se permiten cambios en `orden` y `activa`.
* **Inmutabilidad de Identidad de Grupo Poblacional:** Un `GrupoPoblacional` utilizado en aplicaciones a través de sus versiones no puede modificar `codigo` ni `nombre`. Se permiten cambios en `descripcion`, `orden` y `activo`.
* **Preservación Histórica:** La desactivación (`activa=False` / `activo=False`) oculta los elementos para la operación futura pero preserva intacta la lectura y relaciones de las aplicaciones históricas.

#### 4.7.3 Interfaz del Registro Diario de Vacunación (Fase 04B / 04C.1)
* **Ruta Principal:** `/vacunacion/registro/` estructurada en un diseño desktop-first 100% offline basado en Django Templates, Bootstrap 5 y HTMX local.
* **Flujo de Captura:** Búsqueda dinámica con debounce de pacientes por CI, nombres o celular, alta rápida en modal accesible con selección automática, cálculo dinámico de edad cronológica, resolución de esquemas compatibles por edad y grupos especiales colapsables.
* **Separación de Lógica en Capa de Dominio:** El selector `obtener_catalogo_disponible_para_paciente(paciente, fecha_atencion)` encapsula la evaluación etaria, vigencia temporal, grupos especiales y aplicaciones previas sin duplicar reglas en vistas o JavaScript.
* **Control Visual y Backend de Dosis:** Prevención de selección duplicada por `DosisIntervencion` en la UI y deshabilitación de dosis ya aplicadas en la atención del día.
* **Registro del Día y Trazabilidad:** Tabla reactiva con una fila por atención diaria (ordenada por `created_at DESC`), con columna `Hora registro` y modal de auditoría por aplicación.

#### 4.7.4 Edición Simple de Aplicaciones del Mismo Día (Fase 04D)
* **Regla de Inmutabilidad por Fecha:** Solo las aplicaciones de atenciones del día actual (`atencion.fecha_atencion == timezone.localdate()`) pueden modificarse. Los registros de fechas anteriores son estrictamente de solo lectura y cualquier intento de modificación es rechazado con `HTTP 403` / `ValidationError` (*"Este registro pertenece a una fecha anterior y ya no puede modificarse."*).
* **Capa de Servicios (`editar_aplicacion_intervencion`):**
  - Encapsulación atómica (`@transaction.atomic`).
  - Bloqueo concurrente de la fila con `select_for_update()`.
  - Re-validación estricta de fecha `fecha_atencion == hoy`.
  - Validación de compatibilidad etaria del nuevo esquema para el paciente y vigencia operativa activa en la fecha.
  - Prevención de duplicados en la misma atención (`.exclude(pk=aplicacion.pk)`).
  - Preservación de identidad de la fila: `pk`, `atencion`, `registrado_por` y `created_at` permanecen invariables; se actualizan directamente `esquema_programatico`, `dosis` y `observaciones`, actualizándose automáticamente `updated_at`.
  - Cero entidades o tablas redundantes de historial/auditoría para mantener el modelo limpio y eficiente.
* **Permisos y Seguridad:** Protegido por el permiso nativo `vacunacion.change_aplicacionintervencion`.
* **Sincronización HTMX:** Al completar la edición, se emite el evento `aplicacionEditada` que actualiza en tiempo real el modal de detalle, la tabla diaria y el panel de trabajo del paciente (liberando o marcando las dosis en la interfaz sin recargar la página).

#### 4.7.5 Quitar Aplicaciones Registradas por Error el Mismo Día (Fase 04D.1)
* **Regla de Inmutabilidad por Fecha:** Solo las aplicaciones registradas en la jornada del día actual (`atencion.fecha_atencion == timezone.localdate()`) pueden quitarse. Registros anteriores son inmutables (`HTTP 403`).
* **Capa de Servicios (`quitar_aplicacion_intervencion`):**
  - Encapsulación atómica (`@transaction.atomic`).
  - Bloqueo concurrente de la fila con `select_for_update()`.
  - Re-validación de fecha tras el bloqueo (`fecha_atencion == hoy`).
  - Eliminación física directa (`app.delete()`) sin soft-delete, estados intermedios ni entidades de auditoría/historial.
  - **Limpieza Automática de Atenciones Vacías:** Si la aplicación eliminada era la última de la `AtencionVacunacion`, la atención queda vacía y se elimina automáticamente dentro de la misma transacción atómica.
* **Permisos y Seguridad:** Protegido por el permiso nativo `vacunacion.delete_aplicacionintervencion`.
* **Sincronización HTMX:** Emite el evento `aplicacionQuitada` que cierra el modal de confirmación, actualiza la tabla del Registro del Día, actualiza o cierra el modal de detalle y refresca el panel de vacunación del paciente activo para liberar inmediatamente la dosis administrada.

### 4.8 Panel Institucional de Configuración PAI
* **Ubicación:** `/vacunacion/configuracion/` con subpaneles para Grupos, Versiones, Intervenciones, Dosis y Esquemas.
* **Seguridad y Permisos:** Protegido backend con el permiso nativo `vacunacion.manage_programmatic_configuration`. Usuarios autenticados sin permiso reciben `HTTP 403 Forbidden` y usuarios no autenticados son redirigidos a login.

### 4.9 Historial de Vacunación del Paciente (Fase 05)
* **Ubicación y Acceso:** `/vacunacion/historial/` (`vacunacion:historial_vacunacion`), accesible desde la barra lateral.
* **Permisos:** Protegido backend con el permiso nativo `vacunacion.view_atencionvacunacion`.
* **Búsqueda y Privacidad:** Búsqueda reactiva por C.I., nombres, apellidos o celular sin listados masivos iniciales (requiere mínimo 2 caracteres).
* **Selector de Dominio (`obtener_historial_vacunacion_paciente`):**
  - Agrupación por `AtencionVacunacion` en orden cronológico descendente (`fecha_atencion DESC`).
  - Cálculo de edad histórica exacta a la fecha de cada atención (`paciente.edad_en(atencion.fecha_atencion)`).
  - Optimización anti-N+1 con `select_related` y `prefetch_related(Prefetch(...))`.
  - Filtros opcionales por rango de fechas (`fecha_desde`, `fecha_hasta`) e intervención catalogada (`intervencion_id`).
  - Validación de coherencia temporal (`fecha_desde <= fecha_hasta`).
  - Paginación nativa por atenciones (10 por página) manteniendo los filtros aplicados.
### 4.10 Reportes y Estadísticas Operativas (Fase 06)
* **Ubicación y Acceso:** `/reportes/vacunacion/` (`reportes:reporte_vacunacion`), accesible desde la barra lateral institucional.
* **Permisos:** Protegido backend con el permiso nativo `vacunacion.view_atencionvacunacion` tanto en la interfaz interactiva como en las descargas.
* **Semántica de los Indicadores Globales:**
  - **Atenciones:** Cantidad de `AtencionVacunacion` distintas con al menos una aplicación que cumple los filtros aplicados.
  - **Pacientes Únicos:** Cantidad de `Paciente` distintos presentes en los registros filtrados.
  - **Dosis Registradas:** Cantidad total de `AplicacionIntervencion` que cumplen los criterios de filtrado.
* **Selector Central (`obtener_reporte_vacunacion`):**
  - Ejecuta agregaciones directas en base de datos (`Count('id')`, `.distinct()`, `.values()`) para calcular resúmenes por Intervención, por Dosis y por Grupo Poblacional (conservando la clasificación normativa registrada mediante `EsquemaProgramatico` sin recalcularla por edad actual).
  - Detalle paginado (50 aplicaciones por página) con optimización anti-N+1 mediante `select_related`.
  - Validación de rango de fechas (`fecha_desde <= fecha_hasta <= hoy`).
* **Exportaciones Seguras:**
  - **CSV:** Codificación UTF-8 con BOM (`\ufeff`) para compatibilidad directa con Microsoft Excel en Windows.
  - **Excel XLSX:** Archivo multipágina generado con `openpyxl` que incluye hoja `Resumen` (parámetros, métricas y agregaciones) y hoja `Detalle` (autofiltro y fila superior congelada).
  - **Protección contra Formula Injection:** Sanitización automática de cadenas que inicien con `=`, `+`, `-`, `@`.

### 4.11 Usuarios, Perfiles y Operación en Red Local (Fase 07)
* **Perfiles Operativos Nativos:** Tres perfiles implementados mediante Django Groups y Permissions:
  - **`Administrador`:** Control total (Registro, Historial, Reportes, Configuración PAI y Gestión de Usuarios).
  - **`Registrador`:** Operación diaria (Registro Diario, creación rápida de pacientes, edición/eliminación del día actual, Historial de consulta).
  - **`Consulta y Reportes`:** Solo lectura (Historial, Reportes y Exportaciones CSV/Excel).
* **Gestión Institucional de Usuarios (`/usuarios/`):** Interfaz dedicada para crear, editar, asignar perfiles y activar/desactivar usuarios (sin eliminación física para preservar trazabilidad de `creada_por` y `registrado_por`).
  - **Autoprotección:** Bloqueo de auto-desactivación para el administrador en sesión.
  - **Protección del Último Administrador:** Bloqueo de desactivación o remoción de rol para el último administrador activo.
* **Infraestructura y Preparación para Producción LAN:**
  - **Servidor WSGI Windows:** `Waitress` para ejecución en entorno local Windows.
  - **Archivos Estáticos:** `WhiteNoise` con compresión y almacenamiento manifest.
  - **Base de Datos Multiusuario:** Preparado para `PostgreSQL` (driver `psycopg 3`) vía `DATABASE_URL`, manteniendo `SQLite` para desarrollo.
  - **Healthcheck:** Endpoint `/health/` con verificación de conexión a base de datos.
  - **Arranque Automatizado:** Script PowerShell `scripts/start_lan_server.ps1` y guía completa en `docs/DEPLOYMENT_LAN.md`.

---

## 5. Preparación para Integraciones y APIs

La arquitectura del sistema está consolidada en su versión 1.0 y prevé para etapas posteriores:
1. **Incorporación de Django REST Framework:** Las URLs, selectores y servicios desacoplados permitirán exponer rutas `/api/v1/` sin duplicar reglas de vigencia o negocio.
2. **Interoperabilidad en Salud:** Estructura de modelos preparada para exportaciones normativas hacia plataformas del Ministerio de Salud o sistemas hospitalarios.

