from datetime import date
from django.utils import timezone
from django.db.models import Count, QuerySet
from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger

from apps.vacunacion.models import (
    AplicacionIntervencion,
    GrupoPoblacional,
    Intervencion,
    DosisIntervencion
)


def obtener_reporte_vacunacion(
    fecha_desde: date | str | None = None,
    fecha_hasta: date | str | None = None,
    grupo_id: int | str | None = None,
    intervencion_id: int | str | None = None,
    dosis_id: int | str | None = None,
    sexo: str | None = None,
    paciente_id: int | str | None = None,
    page: int = 1,
    page_size: int = 50
) -> dict:
    """
    Selector central para el módulo de Reportes y Estadísticas Operativas de Vacunación (Fase 06).
    Ejecuta consultas agregadas en base de datos para obtener:
    - Métricas globales: Total de Atenciones, Total de Dosis y Pacientes Únicos.
    - Resumen por Intervención.
    - Resumen por Dosis.
    - Resumen por Grupo Poblacional (según el EsquemaProgramático registrado).
    - Detalle granular paginado de aplicaciones con optimización anti-N+1.
    """
    hoy = timezone.localdate() if hasattr(timezone, 'localdate') else timezone.now().date()

    # Normalizar fechas
    if isinstance(fecha_desde, str):
        try:
            fecha_desde = date.fromisoformat(fecha_desde)
        except (ValueError, TypeError):
            fecha_desde = hoy
    elif fecha_desde is None:
        fecha_desde = hoy

    if isinstance(fecha_hasta, str):
        try:
            fecha_hasta = date.fromisoformat(fecha_hasta)
        except (ValueError, TypeError):
            fecha_hasta = hoy
    elif fecha_hasta is None:
        fecha_hasta = hoy

    # Normalizar IDs
    def _parse_id(val):
        if val not in (None, '', 'None'):
            try:
                return int(val)
            except (ValueError, TypeError):
                return None
        return None

    grupo_id = _parse_id(grupo_id)
    intervencion_id = _parse_id(intervencion_id)
    dosis_id = _parse_id(dosis_id)
    paciente_id = _parse_id(paciente_id)
    sexo = sexo.strip().upper() if sexo and sexo.strip().upper() in ('M', 'F') else None

    # Validaciones de fecha
    error_rango_fechas = None
    if fecha_desde > fecha_hasta:
        error_rango_fechas = "La fecha Desde no puede ser posterior a la fecha Hasta."
    elif fecha_desde > hoy or fecha_hasta > hoy:
        error_rango_fechas = "El rango de fechas no puede contener fechas futuras."

    filtros_activos = bool(
        grupo_id or intervencion_id or dosis_id or sexo or paciente_id or
        fecha_desde != hoy or fecha_hasta != hoy
    )

    if error_rango_fechas:
        return {
            'total_atenciones': 0,
            'total_dosis': 0,
            'total_pacientes': 0,
            'resumen_intervenciones': [],
            'resumen_dosis': [],
            'resumen_grupos': [],
            'detalle_page': None,
            'detalle_qs': AplicacionIntervencion.objects.none(),
            'error_rango_fechas': error_rango_fechas,
            'filtros': {
                'fecha_desde': fecha_desde,
                'fecha_hasta': fecha_hasta,
                'grupo_id': grupo_id,
                'intervencion_id': intervencion_id,
                'dosis_id': dosis_id,
                'sexo': sexo,
                'paciente_id': paciente_id,
            },
            'filtros_activos': filtros_activos,
        }

    # Construir QuerySet base
    qs = AplicacionIntervencion.objects.filter(
        atencion__fecha_atencion__gte=fecha_desde,
        atencion__fecha_atencion__lte=fecha_hasta
    )

    if grupo_id:
        qs = qs.filter(esquema_programatico__grupo_version__grupo_poblacional_id=grupo_id)

    if intervencion_id:
        qs = qs.filter(dosis__intervencion_id=intervencion_id)

    if dosis_id:
        qs = qs.filter(dosis_id=dosis_id)

    if sexo:
        qs = qs.filter(atencion__paciente__sexo=sexo)

    if paciente_id:
        qs = qs.filter(atencion__paciente_id=paciente_id)

    # 1. Indicadores Globales
    total_dosis = qs.count()
    total_atenciones = qs.values('atencion_id').distinct().count()
    total_pacientes = qs.values('atencion__paciente_id').distinct().count()

    # 2. Resumen por Intervención
    resumen_intervenciones = list(
        qs.values('dosis__intervencion__nombre', 'dosis__intervencion__codigo')
        .annotate(cantidad=Count('id'))
        .order_by('-cantidad', 'dosis__intervencion__nombre')
    )

    # 3. Resumen por Dosis
    resumen_dosis = list(
        qs.values(
            'dosis__intervencion__nombre',
            'dosis__intervencion__codigo',
            'dosis__nombre',
            'dosis__codigo'
        )
        .annotate(cantidad=Count('id'))
        .order_by('dosis__intervencion__nombre', '-cantidad', 'dosis__nombre')
    )

    # 4. Resumen por Grupo Poblacional (conservando la clasificación registrada en el Esquema)
    resumen_grupos = list(
        qs.values(
            'esquema_programatico__grupo_version__grupo_poblacional__nombre',
            'esquema_programatico__grupo_version__grupo_poblacional__codigo'
        )
        .annotate(cantidad=Count('id'))
        .order_by('-cantidad', 'esquema_programatico__grupo_version__grupo_poblacional__nombre')
    )

    # 5. Detalle granular paginado
    detalle_qs = qs.select_related(
        'atencion',
        'atencion__paciente',
        'dosis',
        'dosis__intervencion',
        'esquema_programatico',
        'esquema_programatico__grupo_version',
        'esquema_programatico__grupo_version__grupo_poblacional',
        'registrado_por'
    ).order_by('-atencion__fecha_atencion', '-created_at', 'id')

    paginator = Paginator(detalle_qs, page_size)
    try:
        detalle_page = paginator.page(page)
    except PageNotAnInteger:
        detalle_page = paginator.page(1)
    except EmptyPage:
        detalle_page = paginator.page(paginator.num_pages if paginator.num_pages > 0 else 1)

    return {
        'total_atenciones': total_atenciones,
        'total_dosis': total_dosis,
        'total_pacientes': total_pacientes,
        'resumen_intervenciones': resumen_intervenciones,
        'resumen_dosis': resumen_dosis,
        'resumen_grupos': resumen_grupos,
        'detalle_page': detalle_page,
        'detalle_qs': detalle_qs,
        'error_rango_fechas': None,
        'filtros': {
            'fecha_desde': fecha_desde,
            'fecha_hasta': fecha_hasta,
            'grupo_id': grupo_id,
            'intervencion_id': intervencion_id,
            'dosis_id': dosis_id,
            'sexo': sexo,
            'paciente_id': paciente_id,
        },
        'filtros_activos': filtros_activos,
    }
