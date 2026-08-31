from datetime import date
from django.utils import timezone
from django.db.models import QuerySet
from .models import GrupoPoblacional, GrupoPoblacionalVersion, EsquemaProgramatico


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
        fecha_referencia = timezone.now().date()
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
        fecha = timezone.now().date()
    return GrupoPoblacionalVersion.objects.operativos_en(fecha).select_related('grupo_poblacional')


def obtener_versiones_grupo_historicas_en(fecha: date | None = None) -> QuerySet[GrupoPoblacionalVersion]:
    """
    [CONSULTA HISTÓRICA / RECONSTRUCCIÓN NORMATIVA]
    Retorna todas las versiones de grupos poblacionales normativamente vigentes en la fecha indicada.
    NO filtra por el flag 'activo', preservando la fidelidad histórica de la norma técnica.
    """
    if fecha is None:
        fecha = timezone.now().date()
    return GrupoPoblacionalVersion.objects.historicos_en(fecha).select_related('grupo_poblacional')


def obtener_version_grupo_disponible_para_registro(grupo: GrupoPoblacional, fecha: date | None = None) -> GrupoPoblacionalVersion | None:
    """
    [CONSULTA OPERATIVA]
    Retorna la versión activa y vigente de un grupo específico para captura en la fecha indicada.
    """
    if fecha is None:
        fecha = timezone.now().date()
    return grupo.version_vigente_en(fecha)


def obtener_version_grupo_historica(grupo: GrupoPoblacional, fecha: date | None = None) -> GrupoPoblacionalVersion | None:
    """
    [CONSULTA HISTÓRICA / RECONSTRUCCIÓN NORMATIVA]
    Retorna la versión normativa de un grupo para una fecha histórica sin importar su estado administrativo actual.
    """
    if fecha is None:
        fecha = timezone.now().date()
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
        fecha = timezone.now().date()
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
        fecha = timezone.now().date()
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
