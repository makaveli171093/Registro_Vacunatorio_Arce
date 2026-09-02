from datetime import date
from django.utils import timezone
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


# ==============================================================================
# VALIDACIONES DEL REGISTRO DIARIO Y APLICACIONES (FASE 04A)
# ==============================================================================

def validar_fecha_atencion(fecha_atencion: date, fecha_nacimiento: date | None = None) -> None:
    """
    Valida que la fecha de atención no sea futura y no sea anterior a la fecha de nacimiento del paciente.
    """
    if not fecha_atencion:
        raise ValidationError({"fecha_atencion": "La fecha de atención es obligatoria."})

    hoy = timezone.localdate() if hasattr(timezone, 'localdate') else timezone.now().date()
    if fecha_atencion > hoy:
        raise ValidationError({
            "fecha_atencion": f"La fecha de atención ({fecha_atencion.strftime('%d/%m/%Y')}) no puede estar en el futuro."
        })

    if fecha_nacimiento and fecha_atencion < fecha_nacimiento:
        raise ValidationError({
            "fecha_atencion": (
                f"La fecha de atención ({fecha_atencion.strftime('%d/%m/%Y')}) no puede ser anterior "
                f"a la fecha de nacimiento del paciente ({fecha_nacimiento.strftime('%d/%m/%Y')})."
            )
        })


def validar_rango_etario_paciente(grupo_version, edad_meses: int) -> None:
    """
    Valida que la edad del paciente en meses esté dentro del rango normativo de la versión de grupo.
    Si la versión no define límites etarios (None), no restringe.
    """
    if grupo_version is None:
        return

    nombre_grupo = grupo_version.grupo_poblacional.nombre if hasattr(grupo_version, 'grupo_poblacional') else "Grupo"
    min_edad = grupo_version.edad_minima_meses
    max_edad = grupo_version.edad_maxima_meses

    if min_edad is not None and edad_meses < min_edad:
        raise ValidationError(
            f"Incompatibilidad etaria: El paciente tiene {edad_meses} meses de edad, "
            f"lo cual es inferior al mínimo requerido ({min_edad} meses) para el grupo '{nombre_grupo}'."
        )

    if max_edad is not None and edad_meses > max_edad:
        raise ValidationError(
            f"Incompatibilidad etaria: El paciente tiene {edad_meses} meses de edad, "
            f"lo cual supera el máximo admitido ({max_edad} meses) para el grupo '{nombre_grupo}'."
        )


def validar_consistencia_esquema_dosis(esquema_programatico, dosis) -> None:
    """
    Valida que la dosis asociada a la aplicación sea idéntica a la dosis definida en el esquema programático.
    """
    if esquema_programatico is None or dosis is None:
        return

    esquema_dosis_id = getattr(esquema_programatico, 'dosis_id', None) or getattr(esquema_programatico.dosis, 'id', None)
    dosis_id = getattr(dosis, 'id', None) or dosis

    if esquema_dosis_id != dosis_id:
        raise ValidationError(
            f"Inconsistencia de configuración: La dosis seleccionada ({dosis}) no coincide con la dosis "
            f"establecida por el esquema programático ({esquema_programatico.dosis})."
        )


def validar_vigencia_esquema_para_fecha(
    esquema_programatico,
    fecha: date,
    usar_configuracion_historica: bool = False
) -> None:
    """
    Valida que un esquema programático y su versión de grupo sean normativamente vigentes en la fecha de atención.
    Si usar_configuracion_historica=False (captura regular), exige además que toda la jerarquía esté activa.
    """
    if esquema_programatico is None or fecha is None:
        return

    # 1. Vigencia temporal del EsquemaProgramatico
    if esquema_programatico.vigente_desde > fecha:
        raise ValidationError(
            f"El esquema programático '{esquema_programatico}' aún no estaba vigente al {fecha.strftime('%d/%m/%Y')} "
            f"(inició el {esquema_programatico.vigente_desde.strftime('%d/%m/%Y')})."
        )
    if esquema_programatico.vigente_hasta is not None and esquema_programatico.vigente_hasta < fecha:
        raise ValidationError(
            f"El esquema programático '{esquema_programatico}' ya había caducado al {fecha.strftime('%d/%m/%Y')} "
            f"(finalizó el {esquema_programatico.vigente_hasta.strftime('%d/%m/%Y')})."
        )

    # 2. Vigencia temporal de GrupoPoblacionalVersion
    grupo_version = esquema_programatico.grupo_version
    if grupo_version.vigente_desde > fecha:
        raise ValidationError(
            f"La versión normativa '{grupo_version}' aún no estaba vigente al {fecha.strftime('%d/%m/%Y')} "
            f"(inició el {grupo_version.vigente_desde.strftime('%d/%m/%Y')})."
        )
    if grupo_version.vigente_hasta is not None and grupo_version.vigente_hasta < fecha:
        raise ValidationError(
            f"La versión normativa '{grupo_version}' ya había caducado al {fecha.strftime('%d/%m/%Y')} "
            f"(finalizó el {grupo_version.vigente_hasta.strftime('%d/%m/%Y')})."
        )

    # 3. Estado de activación operativa (si no es histórico)
    if not usar_configuracion_historica:
        if not esquema_programatico.activo:
            raise ValidationError(f"El esquema programático '{esquema_programatico}' se encuentra inactivo para la operación.")
        if not grupo_version.activo or not grupo_version.grupo_poblacional.activo:
            raise ValidationError(f"El grupo poblacional o su versión normativa para '{esquema_programatico}' se encuentra inactivo.")
        if not esquema_programatico.dosis.activa or not esquema_programatico.dosis.intervencion.activa:
            raise ValidationError(f"La intervención o dosis correspondiente a '{esquema_programatico}' se encuentra inactiva.")


# ==============================================================================
# VALIDACIONES DE PROTECCIÓN DE HISTORIAL TRANSACCIONAL (FASE 04A.1 / 04A.2)
# ==============================================================================

def validar_inmutabilidad_intervencion_utilizada(
    intervencion,
    nuevo_codigo,
    nuevo_nombre,
    nuevo_tipo,
    nuevo_nombre_corto
) -> None:
    """
    Si una Intervencion ya cuenta con aplicaciones registradas a través de sus dosis,
    impide modificar sus campos de identidad (codigo, nombre, tipo, nombre_corto).
    """
    if not intervencion.pk:
        return

    from .models import AplicacionIntervencion, Intervencion
    if AplicacionIntervencion.objects.filter(dosis__intervencion_id=intervencion.pk).exists():
        orig = Intervencion.objects.filter(pk=intervencion.pk).values(
            'codigo', 'nombre', 'tipo', 'nombre_corto'
        ).first()
        if orig:
            if (
                orig['codigo'] != nuevo_codigo
                or orig['nombre'] != nuevo_nombre
                or orig['tipo'] != nuevo_tipo
                or (orig['nombre_corto'] or "") != (nuevo_nombre_corto or "")
            ):
                raise ValidationError(
                    "Esta intervención ya fue utilizada en registros de vacunación y sus datos de identidad no pueden modificarse. "
                    "Cree una nueva intervención si corresponde a una definición diferente."
                )


def validar_inmutabilidad_dosis_utilizada(
    dosis,
    nueva_intervencion_id,
    nuevo_codigo=None,
    nuevo_nombre=None
) -> None:
    """
    Si una DosisIntervencion ya fue utilizada en aplicaciones, impide modificar sus campos de identidad
    (intervencion, codigo, nombre).
    """
    if dosis.pk and hasattr(dosis, 'aplicaciones') and dosis.aplicaciones.exists():
        from .models import DosisIntervencion
        orig = DosisIntervencion.objects.filter(pk=dosis.pk).values(
            'intervencion_id', 'codigo', 'nombre'
        ).first()
        if orig:
            if (
                orig['intervencion_id'] != nueva_intervencion_id
                or (nuevo_codigo is not None and orig['codigo'] != nuevo_codigo)
                or (nuevo_nombre is not None and orig['nombre'] != nuevo_nombre)
            ):
                raise ValidationError(
                    "Esta dosis ya fue utilizada en registros de vacunación y sus datos de identidad no pueden modificarse. "
                    "Cree una nueva dosis si corresponde a una definición diferente."
                )


def validar_inmutabilidad_grupo_poblacional_utilizado(
    grupo,
    nuevo_codigo,
    nuevo_nombre
) -> None:
    """
    Si un GrupoPoblacional ya cuenta con aplicaciones registradas a través de sus versiones y esquemas,
    impide modificar sus campos de identidad (codigo, nombre).
    """
    if not grupo.pk:
        return

    from .models import AplicacionIntervencion, GrupoPoblacional
    if AplicacionIntervencion.objects.filter(
        esquema_programatico__grupo_version__grupo_poblacional_id=grupo.pk
    ).exists():
        orig = GrupoPoblacional.objects.filter(pk=grupo.pk).values('codigo', 'nombre').first()
        if orig:
            if orig['codigo'] != nuevo_codigo or orig['nombre'] != nuevo_nombre:
                raise ValidationError(
                    "Este grupo poblacional ya fue utilizado en registros de vacunación y sus datos de identidad no pueden modificarse. "
                    "Cree un nuevo grupo si corresponde a una definición diferente."
                )


def validar_inmutabilidad_esquema_utilizado(
    esquema,
    nuevo_grupo_version_id,
    nueva_dosis_id,
    nuevo_vigente_desde
) -> None:
    """
    Si un EsquemaProgramatico ya fue utilizado en aplicaciones, impide modificar sus campos estructurales
    (grupo_version, dosis, vigente_desde).
    """
    if esquema.pk and hasattr(esquema, 'aplicaciones') and esquema.aplicaciones.exists():
        from .models import EsquemaProgramatico
        orig = EsquemaProgramatico.objects.filter(pk=esquema.pk).values(
            'grupo_version_id', 'dosis_id', 'vigente_desde'
        ).first()
        if orig:
            if (
                orig['grupo_version_id'] != nuevo_grupo_version_id
                or orig['dosis_id'] != nueva_dosis_id
                or orig['vigente_desde'] != nuevo_vigente_desde
            ):
                raise ValidationError(
                    "Este esquema ya fue utilizado en registros de vacunación y no puede modificarse estructuralmente. "
                    "Cierre su vigencia y cree una nueva configuración."
                )


def validar_cierre_vigencia_esquema_aplicaciones(esquema, fecha_cierre: date | None) -> None:
    """
    Valida que la fecha de cierre de un esquema no sea anterior a ninguna de sus aplicaciones registradas.
    """
    if not esquema.pk or not hasattr(esquema, 'aplicaciones') or not fecha_cierre:
        return

    max_fecha = esquema.aplicaciones.aggregate(m=models.Max('atencion__fecha_atencion'))['m']
    if max_fecha and fecha_cierre < max_fecha:
        raise ValidationError(
            f"No se puede cerrar la vigencia del esquema al {fecha_cierre.strftime('%d/%m/%Y')} "
            f"porque existen registros de vacunación aplicados el {max_fecha.strftime('%d/%m/%Y')}."
        )


def validar_inmutabilidad_version_grupo_utilizada(
    version,
    nuevo_grupo_id,
    nuevo_min_meses,
    nuevo_max_meses,
    nuevo_vigente_desde
) -> None:
    """
    Si una versión de grupo contiene esquemas utilizados en aplicaciones, impide modificar sus campos estructurales
    (grupo_poblacional, edad_minima_meses, edad_maxima_meses, vigente_desde).
    """
    if not version.pk:
        return

    from .models import AplicacionIntervencion, GrupoPoblacionalVersion
    if AplicacionIntervencion.objects.filter(esquema_programatico__grupo_version_id=version.pk).exists():
        orig = GrupoPoblacionalVersion.objects.filter(pk=version.pk).values(
            'grupo_poblacional_id',
            'edad_minima_meses',
            'edad_maxima_meses',
            'vigente_desde'
        ).first()
        if orig:
            if (
                orig['grupo_poblacional_id'] != nuevo_grupo_id
                or orig['edad_minima_meses'] != nuevo_min_meses
                or orig['edad_maxima_meses'] != nuevo_max_meses
                or orig['vigente_desde'] != nuevo_vigente_desde
            ):
                raise ValidationError(
                    "Esta versión normativa ya cuenta con registros de vacunación aplicados y no puede modificarse estructuralmente. "
                    "Cierre su vigencia y cree una nueva versión."
                )


def validar_cierre_vigencia_version_aplicaciones(version, fecha_cierre: date | None) -> None:
    """
    Valida que la fecha de cierre de una versión de grupo no sea anterior a ninguna aplicación de sus esquemas.
    """
    if not version.pk or not fecha_cierre:
        return

    from .models import AplicacionIntervencion
    max_fecha = AplicacionIntervencion.objects.filter(
        esquema_programatico__grupo_version_id=version.pk
    ).aggregate(m=models.Max('atencion__fecha_atencion'))['m']

    if max_fecha and fecha_cierre < max_fecha:
        raise ValidationError(
            f"No se puede cerrar la vigencia de la versión normativa al {fecha_cierre.strftime('%d/%m/%Y')} "
            f"porque contiene esquemas con registros de vacunación aplicados el {max_fecha.strftime('%d/%m/%Y')}."
        )


