from datetime import date
from django.core.exceptions import ValidationError
from django.db import models


def validar_intervalo_vigencia(
    vigente_desde: date,
    vigente_hasta: date | None,
    nombre_campo_hasta: str = 'vigente_hasta'
) -> None:
    """
    Valida que vigente_hasta no sea cronológicamente anterior a vigente_desde.
    Los intervalos son inclusivos: [vigente_desde, vigente_hasta].
    """
    if vigente_desde and vigente_hasta:
        if vigente_hasta < vigente_desde:
            raise ValidationError({
                nombre_campo_hasta: "La fecha de fin de vigencia no puede ser anterior a la fecha de inicio."
            })


def validar_rango_edades(
    edad_minima_meses: int | None,
    edad_maxima_meses: int | None,
    nombre_campo_maxima: str = 'edad_maxima_meses'
) -> None:
    """
    Valida que edad_maxima_meses sea mayor o igual a edad_minima_meses.
    """
    if edad_minima_meses is not None and edad_maxima_meses is not None:
        if edad_minima_meses > edad_maxima_meses:
            raise ValidationError({
                nombre_campo_maxima: "La edad máxima no puede ser menor a la edad mínima."
            })


def _intervalos_se_solapan(
    desde_1: date,
    hasta_1: date | None,
    desde_2: date,
    hasta_2: date | None
) -> bool:
    """
    Retorna True si dos intervalos temporales inclusivos se solapan.
    None representa fecha abierta hacia el infinito futuro.
    Dado que los límites son inclusivos:
    - [01/01/2026, 31/12/2026] y [01/01/2027, ...] NO se solapan.
    - [01/01/2026, 31/12/2026] y [31/12/2026, ...] SÍ se solapan (comparten el 31/12/2026).
    """
    # Si intervalo 1 termina estrictamente antes de que empiece intervalo 2 -> No se solapan
    if hasta_1 is not None and hasta_1 < desde_2:
        return False
    # Si intervalo 2 termina estrictamente antes de que empiece intervalo 1 -> No se solapan
    if hasta_2 is not None and hasta_2 < desde_1:
        return False
    return True


def validar_contencion_temporal_esquema(
    grupo_version,
    vigente_desde: date,
    vigente_hasta: date | None = None
) -> None:
    """
    Garantiza que la vigencia del esquema esté estrictamente contenida dentro
    de la vigencia normativa de su GrupoPoblacionalVersion.

    Reglas:
    1. esquema.vigente_desde >= grupo_version.vigente_desde
       (Un esquema no puede iniciar antes que la versión del grupo a la que pertenece).
    2. Si grupo_version.vigente_hasta is not None:
       - esquema.vigente_hasta NO puede ser None (no puede tener vigencia abierta).
       - esquema.vigente_hasta <= grupo_version.vigente_hasta
       (Un esquema no puede sobrevivir temporalmente a la versión que lo contiene).
    3. Si grupo_version.vigente_hasta is None:
       - esquema.vigente_hasta puede ser None o cualquier fecha >= vigente_desde.
    """
    if grupo_version is None or vigente_desde is None:
        return

    # Regla 1: Inicio del esquema dentro del inicio del grupo
    if vigente_desde < grupo_version.vigente_desde:
        raise ValidationError(
            f"Inconsistencia temporal: La fecha de inicio del esquema ({vigente_desde.strftime('%d/%m/%Y')}) "
            f"no puede ser anterior al inicio de vigencia de su versión de grupo ({grupo_version.vigente_desde.strftime('%d/%m/%Y')})."
        )

    # Regla 2: Fin del esquema dentro del fin del grupo cuando este está acotado
    if grupo_version.vigente_hasta is not None:
        if vigente_hasta is None:
            raise ValidationError(
                f"Inconsistencia temporal: El esquema no puede tener vigencia abierta (vigente_hasta=NULL) "
                f"porque la versión de grupo '{grupo_version}' tiene fecha de término definida ({grupo_version.vigente_hasta.strftime('%d/%m/%Y')})."
            )
        if vigente_hasta > grupo_version.vigente_hasta:
            raise ValidationError(
                f"Inconsistencia temporal: La fecha de término del esquema ({vigente_hasta.strftime('%d/%m/%Y')}) "
                f"no puede exceder el fin de vigencia de su versión de grupo ({grupo_version.vigente_hasta.strftime('%d/%m/%Y')})."
            )


def validar_solapamiento_versiones_grupo(
    grupo,
    vigente_desde: date,
    vigente_hasta: date | None = None,
    excluir_version_id: int | None = None
) -> None:
    """
    Verifica que no existan otras versiones activas del mismo grupo poblacional
    cuyos intervalos de vigencia se solapen con [vigente_desde, vigente_hasta].
    """
    validar_intervalo_vigencia(vigente_desde, vigente_hasta)

    qs = grupo.versiones.filter(activo=True)
    if excluir_version_id:
        qs = qs.exclude(id=excluir_version_id)

    for version in qs:
        if _intervalos_se_solapan(vigente_desde, vigente_hasta, version.vigente_desde, version.vigente_hasta):
            hasta_str = version.vigente_hasta.strftime('%d/%m/%Y') if version.vigente_hasta else 'Indefinido'
            raise ValidationError(
                f"Conflicto de vigencia: El grupo '{grupo.codigo}' ya posee la versión '{version.nombre_version or version.id}' "
                f"vigente del {version.vigente_desde.strftime('%d/%m/%Y')} al {hasta_str}, "
                f"la cual se solapa con el intervalo solicitado ({vigente_desde.strftime('%d/%m/%Y')} a {vigente_hasta.strftime('%d/%m/%Y') if vigente_hasta else 'Indefinido'})."
            )


def validar_solapamiento_esquemas(
    grupo_poblacional,
    dosis,
    vigente_desde: date,
    vigente_hasta: date | None = None,
    excluir_esquema_id: int | None = None
) -> None:
    """
    Verifica que para un mismo grupo poblacional y dosis no existan esquemas activos
    cuyos intervalos de vigencia se solapen.
    """
    validar_intervalo_vigencia(vigente_desde, vigente_hasta)

    # Importación local para evitar dependencia circular
    from .models import EsquemaProgramatico

    qs = EsquemaProgramatico.objects.filter(
        activo=True,
        grupo_version__grupo_poblacional=grupo_poblacional,
        dosis=dosis
    )
    if excluir_esquema_id:
        qs = qs.exclude(id=excluir_esquema_id)

    for esquema in qs:
        if _intervalos_se_solapan(vigente_desde, vigente_hasta, esquema.vigente_desde, esquema.vigente_hasta):
            hasta_str = esquema.vigente_hasta.strftime('%d/%m/%Y') if esquema.vigente_hasta else 'Indefinido'
            raise ValidationError(
                f"Conflicto de esquema: La combinación '{grupo_poblacional.codigo} + {dosis}' ya posee un esquema activo "
                f"vigente del {esquema.vigente_desde.strftime('%d/%m/%Y')} al {hasta_str}, "
                f"el cual se solapa con el intervalo solicitado ({vigente_desde.strftime('%d/%m/%Y')} a {vigente_hasta.strftime('%d/%m/%Y') if vigente_hasta else 'Indefinido'})."
            )
