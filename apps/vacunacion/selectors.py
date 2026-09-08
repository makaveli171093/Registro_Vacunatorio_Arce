from datetime import date
from django.utils import timezone
from django.db.models import QuerySet
from .models import (
    GrupoPoblacional,
    GrupoPoblacionalVersion,
    Intervencion,
    EsquemaProgramatico,
    AtencionVacunacion,
    AplicacionIntervencion
)


def calcular_estado_vigencia(
    activo: bool,
    vigente_desde: date,
    vigente_hasta: date | None = None,
    fecha_referencia: date | None = None
) -> str:
    """
    Retorna el estado de vigencia calculado: 'INACTIVO', 'PROGRAMADO', 'VENCIDO' o 'VIGENTE'.
    Los intervalos temporales son inclusivos: [vigente_desde, vigente_hasta].
    """
    if not activo:
        return "INACTIVO"
    if fecha_referencia is None:
        fecha_referencia = timezone.localdate() if hasattr(timezone, 'localdate') else timezone.now().date()
    if vigente_desde > fecha_referencia:
        return "PROGRAMADO"
    if vigente_hasta and vigente_hasta < fecha_referencia:
        return "VENCIDO"
    return "VIGENTE"


# ==============================================================================
# SELECTORES DE GRUPOS POBLACIONALES Y VERSIONES
# ==============================================================================

def obtener_versiones_grupo_disponibles_para_registro(fecha: date | None = None) -> QuerySet[GrupoPoblacionalVersion]:
    """
    [CONSULTA OPERATIVA]
    Retorna todas las versiones de grupos poblacionales habilitadas y temporalmente vigentes en la fecha.
    Exige vigencia temporal en fecha y que tanto el grupo como la versión estén activos.
    """
    if fecha is None:
        fecha = timezone.localdate() if hasattr(timezone, 'localdate') else timezone.now().date()
    return GrupoPoblacionalVersion.objects.operativos_en(fecha).select_related('grupo_poblacional')


def obtener_versiones_grupo_historicas_en(fecha: date | None = None) -> QuerySet[GrupoPoblacionalVersion]:
    """
    [CONSULTA HISTÓRICA / RECONSTRUCCIÓN NORMATIVA]
    Retorna todas las versiones de grupos poblacionales normativamente vigentes en la fecha indicada.
    NO filtra por el flag 'activo', preservando la fidelidad histórica de la norma técnica.
    """
    if fecha is None:
        fecha = timezone.localdate() if hasattr(timezone, 'localdate') else timezone.now().date()
    return GrupoPoblacionalVersion.objects.historicos_en(fecha).select_related('grupo_poblacional')


def obtener_version_grupo_disponible_para_registro(grupo: GrupoPoblacional, fecha: date | None = None) -> GrupoPoblacionalVersion | None:
    """
    [CONSULTA OPERATIVA]
    Retorna la versión activa y vigente de un grupo específico para captura en la fecha indicada.
    """
    if fecha is None:
        fecha = timezone.localdate() if hasattr(timezone, 'localdate') else timezone.now().date()
    return grupo.version_vigente_en(fecha)


def obtener_version_grupo_historica(grupo: GrupoPoblacional, fecha: date | None = None) -> GrupoPoblacionalVersion | None:
    """
    [CONSULTA HISTÓRICA / RECONSTRUCCIÓN NORMATIVA]
    Retorna la versión normativa de un grupo para una fecha histórica sin importar su estado administrativo actual.
    """
    if fecha is None:
        fecha = timezone.localdate() if hasattr(timezone, 'localdate') else timezone.now().date()
    return grupo.version_historica_en(fecha)


# ==============================================================================
# SELECTORES DE ESQUEMAS PROGRAMÁTICOS
# ==============================================================================

def obtener_esquemas_disponibles_para_registro(
    fecha: date | None = None,
    grupo: GrupoPoblacional | None = None
) -> QuerySet[EsquemaProgramatico]:
    """
    [CONSULTA OPERATIVA / CAPTURA ACTUAL]
    Retorna los esquemas programáticos disponibles para el registro diario en una fecha.
    Considera la vigencia temporal y exige que TODA la cadena esté administrativamente habilitada:
    - GrupoPoblacional.activo = True
    - GrupoPoblacionalVersion.activo = True
    - EsquemaProgramatico.activo = True
    - DosisIntervencion.activa = True
    - Intervencion.activa = True
    Incluye select_related optimizado para evitar consultas N+1.
    """
    if fecha is None:
        fecha = timezone.localdate() if hasattr(timezone, 'localdate') else timezone.now().date()
    qs = EsquemaProgramatico.objects.operativos_en(fecha).select_related(
        'grupo_version',
        'grupo_version__grupo_poblacional',
        'dosis',
        'dosis__intervencion'
    )
    if grupo is not None:
        qs = qs.filter(grupo_version__grupo_poblacional=grupo)
    return qs


def obtener_esquemas_historicos_en(
    fecha: date | None = None,
    grupo: GrupoPoblacional | None = None
) -> QuerySet[EsquemaProgramatico]:
    """
    [CONSULTA HISTÓRICA / RECONSTRUCCIÓN NORMATIVA]
    Responde a la pregunta: ¿Qué esquema correspondía normativamente a esta fecha de atención?
    Evalúa únicamente la vigencia temporal normativa en la fecha de atención.
    NO descarta registros porque hayan sido desactivados administrativamente con posterioridad.
    Base para reportes históricos, auditoría, trazabilidad y futura captura atrasada controlada.
    Incluye select_related optimizado para evitar consultas N+1.
    """
    if fecha is None:
        fecha = timezone.localdate() if hasattr(timezone, 'localdate') else timezone.now().date()
    qs = EsquemaProgramatico.objects.historicos_en(fecha).select_related(
        'grupo_version',
        'grupo_version__grupo_poblacional',
        'dosis',
        'dosis__intervencion'
    )
    if grupo is not None:
        qs = qs.filter(grupo_version__grupo_poblacional=grupo)
    return qs


# ==============================================================================
# ALIAS DE COMPATIBILIDAD HACIA ATRÁS (DEPRECADOS)
# ==============================================================================

def obtener_esquemas_vigentes_en(
    fecha: date | None = None,
    grupo: GrupoPoblacional | None = None
) -> QuerySet[EsquemaProgramatico]:
    """
    [DEPRECADO] Usar 'obtener_esquemas_disponibles_para_registro()' para captura operativa
    o 'obtener_esquemas_historicos_en()' para reconstrucción histórica normativa.
    """
    return obtener_esquemas_disponibles_para_registro(fecha=fecha, grupo=grupo)


def obtener_versiones_grupo_vigentes_en(fecha: date | None = None) -> QuerySet[GrupoPoblacionalVersion]:
    """
    [DEPRECADO] Usar 'obtener_versiones_grupo_disponibles_para_registro()' o 'obtener_versiones_grupo_historicas_en()'.
    """
    return obtener_versiones_grupo_disponibles_para_registro(fecha=fecha)


def obtener_version_grupo_vigente(grupo: GrupoPoblacional, fecha: date | None = None) -> GrupoPoblacionalVersion | None:
    """
    [DEPRECADO] Usar 'obtener_version_grupo_disponible_para_registro()' o 'obtener_version_grupo_historica()'.
    """
    return obtener_version_grupo_disponible_para_registro(grupo=grupo, fecha=fecha)


# ==============================================================================
# SELECTORES DE ATENCIONES Y REGISTRO DIARIO (FASE 04A)
# ==============================================================================

def obtener_atencion_paciente_fecha(paciente, fecha: date) -> AtencionVacunacion | None:
    """
    Retorna la atención diaria de un paciente en una fecha determinada,
    con precarga optimizada de relaciones para evitar problemas de N+1.
    """
    if paciente is None or fecha is None:
        return None

    return AtencionVacunacion.objects.select_related(
        'paciente',
        'creada_por'
    ).prefetch_related(
        'aplicaciones__esquema_programatico__grupo_version__grupo_poblacional',
        'aplicaciones__dosis__intervencion',
        'aplicaciones__registrado_por'
    ).filter(
        paciente=paciente,
        fecha_atencion=fecha
    ).first()


def obtener_atenciones_del_dia(fecha: date | None = None) -> QuerySet[AtencionVacunacion]:
    """
    Retorna todas las atenciones registradas en una fecha dada (default: hoy),
    ordenadas cronológicamente con relaciones optimizadas contra N+1.
    """
    if fecha is None:
        fecha = timezone.localdate() if hasattr(timezone, 'localdate') else timezone.now().date()

    return AtencionVacunacion.objects.filter(
        fecha_atencion=fecha
    ).select_related(
        'paciente',
        'creada_por'
    ).prefetch_related(
        'aplicaciones__esquema_programatico',
        'aplicaciones__dosis__intervencion',
        'aplicaciones__registrado_por'
    ).order_by('-created_at')


def obtener_aplicaciones_atencion(atencion: AtencionVacunacion) -> QuerySet[AplicacionIntervencion]:
    """
    Retorna el QuerySet de aplicaciones de una atención ordenado determinísticamente por catálogo.
    """
    if atencion is None:
        return AplicacionIntervencion.objects.none()

    return atencion.aplicaciones.select_related(
        'esquema_programatico__grupo_version__grupo_poblacional',
        'dosis__intervencion',
        'registrado_por'
    ).all()


# ==============================================================================
# SELECTOR INTEGRAL PARA INTERFAZ DE REGISTRO DIARIO (FASE 04B)
# ==============================================================================

def obtener_proxima_fecha_vigencia(fecha_referencia: date) -> date | None:
    """
    Retorna la fecha más cercana en el futuro en que entrará en vigencia una nueva configuración programática,
    o None si no existe ninguna programada.
    """
    prox_version = GrupoPoblacionalVersion.objects.filter(
        activo=True,
        grupo_poblacional__activo=True,
        vigente_desde__gt=fecha_referencia
    ).order_by('vigente_desde').first()
    return prox_version.vigente_desde if prox_version else None


def obtener_catalogo_disponible_para_paciente(
    paciente,
    fecha_atencion: date | None = None
) -> dict:
    """
    Selector integral para la interfaz de Registro Diario.
    Resuelve en capa de dominio:
    - Edad cronológica del paciente en la fecha de atención.
    - Detección de configuración operativa en la fecha (o próxima fecha de vigencia).
    - Atención y aplicaciones previas ya registradas para el paciente en esa fecha.
    - Clasificación de esquemas en grupos etarios normativos (filtrados por edad) y grupos especiales (sin rango de edad).
    - Trazabilidad y marcado de dosis ya registradas hoy o disponibles para selección.
    """
    if fecha_atencion is None:
        fecha_atencion = timezone.localdate() if hasattr(timezone, 'localdate') else timezone.now().date()

    edad_paciente = paciente.edad_en(fecha_atencion) if paciente else None
    edad_meses = edad_paciente.total_meses if edad_paciente else 0

    # 1. Verificar si existen versiones y esquemas operativos en la fecha
    esquemas_qs = obtener_esquemas_disponibles_para_registro(fecha_atencion)
    tiene_configuracion = esquemas_qs.exists()
    proxima_vigencia = obtener_proxima_fecha_vigencia(fecha_atencion) if not tiene_configuracion else None

    # 2. Obtener atención y aplicaciones del paciente en esa fecha
    atencion_existente = obtener_atencion_paciente_fecha(paciente, fecha_atencion) if paciente else None
    dosis_aplicadas_ids = set()
    dosis_aplicadas_info = {}

    if atencion_existente:
        for app in atencion_existente.aplicaciones.all():
            dosis_aplicadas_ids.add(app.dosis_id)
            grupo_nom = ''
            if app.esquema_programatico and app.esquema_programatico.grupo_version:
                grupo_nom = app.esquema_programatico.grupo_version.grupo_poblacional.nombre

            dosis_aplicadas_info[app.dosis_id] = {
                'grupo_nombre': grupo_nom,
                'registrado_por': app.registrado_por.username if app.registrado_por else '',
                'created_at': app.created_at,
            }

    # 3. Clasificar esquemas por grupo etario y grupo especial
    versiones_dict = {}
    for esq in esquemas_qs:
        v = esq.grupo_version
        if v.pk not in versiones_dict:
            versiones_dict[v.pk] = {
                'version': v,
                'grupo': v.grupo_poblacional,
                'esquemas': []
            }

        ya_reg = esq.dosis_id in dosis_aplicadas_ids
        info_reg = dosis_aplicadas_info.get(esq.dosis_id)

        versiones_dict[v.pk]['esquemas'].append({
            'esquema': esq,
            'dosis': esq.dosis,
            'intervencion': esq.dosis.intervencion,
            'ya_registrada': ya_reg,
            'info_registro': info_reg,
        })

    grupos_etarios = []
    grupos_especiales = []

    for v_pk, data in versiones_dict.items():
        v = data['version']
        # Si tiene límites etarios definidos
        if v.edad_minima_meses is not None or v.edad_maxima_meses is not None:
            min_m = v.edad_minima_meses
            max_m = v.edad_maxima_meses
            cumple_min = min_m is None or edad_meses >= min_m
            cumple_max = max_m is None or edad_meses <= max_m
            if cumple_min and cumple_max:
                grupos_etarios.append(data)
        else:
            # Grupo especial (sin rango etario)
            grupos_especiales.append(data)

    # Incluir grupos especiales activos en la fecha con 0 esquemas (ej. COVID, EXTRAORDINARIA)
    versiones_activas_en_fecha = obtener_versiones_grupo_disponibles_para_registro(fecha_atencion)
    grupos_especiales_pks_con_esquemas = {d['grupo'].pk for d in grupos_especiales}
    for v in versiones_activas_en_fecha:
        if v.edad_minima_meses is None and v.edad_maxima_meses is None:
            if v.grupo_poblacional.pk not in grupos_especiales_pks_con_esquemas:
                grupos_especiales.append({
                    'version': v,
                    'grupo': v.grupo_poblacional,
                    'esquemas': []
                })

    # Ordenar grupos por orden de visualización
    grupos_etarios.sort(key=lambda x: (x['grupo'].orden, x['grupo'].nombre))
    grupos_especiales.sort(key=lambda x: (x['grupo'].orden, x['grupo'].nombre))

    return {
        'paciente': paciente,
        'fecha_atencion': fecha_atencion,
        'edad_paciente': edad_paciente,
        'tiene_configuracion': tiene_configuracion,
        'proxima_vigencia_desde': proxima_vigencia,
        'atencion_existente': atencion_existente,
        'dosis_aplicadas_ids': dosis_aplicadas_ids,
        'dosis_aplicadas_info': dosis_aplicadas_info,
        'grupos_etarios': grupos_etarios,
        'grupos_especiales': grupos_especiales,
    }


# ==============================================================================
# SELECTOR DE HISTORIAL DE VACUNACIÓN DEL PACIENTE (FASE 05)
# ==============================================================================

def obtener_historial_vacunacion_paciente(
    paciente,
    fecha_desde: date | None = None,
    fecha_hasta: date | None = None,
    intervencion_id: int | str | None = None,
    page: int = 1,
    page_size: int = 10
) -> dict:
    """
    Selector de dominio para el módulo de Historial de Vacunación del Paciente (Fase 05).
    Recupera de forma eficiente y paginada el historial cronológico de atenciones y aplicaciones
    de un paciente, aplicando filtros opcionales por rango de fechas e intervención.
    Evita consultas N+1 mediante select_related y Prefetch.
    """
    from django.db.models import Prefetch
    from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger

    intervenciones_disponibles = Intervencion.objects.all().order_by('orden', 'nombre')

    if not paciente:
        return {
            'paciente': None,
            'atenciones_page': None,
            'total_atenciones': 0,
            'total_dosis': 0,
            'intervenciones_disponibles': intervenciones_disponibles,
            'filtros': {
                'fecha_desde': fecha_desde,
                'fecha_hasta': fecha_hasta,
                'intervencion_id': intervencion_id,
            },
            'error_rango_fechas': None,
            'tiene_filtros_activos': False,
        }

    # Normalizar intervencion_id si viene como string vacía o 'None'
    int_id_normalizado = None
    if intervencion_id not in (None, '', 'None'):
        try:
            int_id_normalizado = int(intervencion_id)
        except (ValueError, TypeError):
            int_id_normalizado = None

    # Validar coherencia de fechas
    error_rango_fechas = None
    if fecha_desde and fecha_hasta and fecha_desde > fecha_hasta:
        error_rango_fechas = "La fecha 'Desde' no puede ser posterior a la fecha 'Hasta'."

    tiene_filtros_activos = bool(fecha_desde or fecha_hasta or int_id_normalizado)

    if error_rango_fechas:
        return {
            'paciente': paciente,
            'atenciones_page': [],
            'total_atenciones': 0,
            'total_dosis': 0,
            'intervenciones_disponibles': intervenciones_disponibles,
            'filtros': {
                'fecha_desde': fecha_desde,
                'fecha_hasta': fecha_hasta,
                'intervencion_id': int_id_normalizado,
            },
            'error_rango_fechas': error_rango_fechas,
            'tiene_filtros_activos': tiene_filtros_activos,
        }

    # Construir queryset base de aplicaciones filtradas
    app_qs = AplicacionIntervencion.objects.select_related(
        'dosis',
        'dosis__intervencion',
        'esquema_programatico',
        'esquema_programatico__grupo_version',
        'esquema_programatico__grupo_version__grupo_poblacional',
        'registrado_por'
    ).order_by('esquema_programatico__orden', 'dosis__intervencion__orden', 'dosis__orden')

    if int_id_normalizado:
        app_qs = app_qs.filter(dosis__intervencion_id=int_id_normalizado)

    # Construir queryset de atenciones del paciente
    atenciones_qs = AtencionVacunacion.objects.filter(
        paciente=paciente
    ).select_related(
        'paciente',
        'creada_por'
    ).prefetch_related(
        Prefetch('aplicaciones', queryset=app_qs, to_attr='aplicaciones_filtradas')
    ).order_by('-fecha_atencion', '-created_at')

    if fecha_desde:
        atenciones_qs = atenciones_qs.filter(fecha_atencion__gte=fecha_desde)
    if fecha_hasta:
        atenciones_qs = atenciones_qs.filter(fecha_atencion__lte=fecha_hasta)
    if int_id_normalizado:
        atenciones_qs = atenciones_qs.filter(aplicaciones__dosis__intervencion_id=int_id_normalizado).distinct()

    total_atenciones = atenciones_qs.count()

    # Total de dosis filtradas
    if int_id_normalizado:
        total_dosis = AplicacionIntervencion.objects.filter(
            atencion__in=atenciones_qs,
            dosis__intervencion_id=int_id_normalizado
        ).count()
    else:
        total_dosis = AplicacionIntervencion.objects.filter(
            atencion__in=atenciones_qs
        ).count()

    paginator = Paginator(atenciones_qs, page_size)
    try:
        atenciones_page = paginator.page(page)
    except PageNotAnInteger:
        atenciones_page = paginator.page(1)
    except EmptyPage:
        atenciones_page = paginator.page(paginator.num_pages if paginator.num_pages > 0 else 1)

    return {
        'paciente': paciente,
        'atenciones_page': atenciones_page,
        'total_atenciones': total_atenciones,
        'total_dosis': total_dosis,
        'intervenciones_disponibles': intervenciones_disponibles,
        'filtros': {
            'fecha_desde': fecha_desde,
            'fecha_hasta': fecha_hasta,
            'intervencion_id': int_id_normalizado,
        },
        'error_rango_fechas': None,
        'tiene_filtros_activos': tiene_filtros_activos,
    }



