from datetime import date, timedelta
from django.db import transaction, models
from django.core.exceptions import ValidationError
from apps.auditoria.services import registrar_auditoria_configuracion
from apps.auditoria.models import AccionAuditoria
from .models import (
    GrupoPoblacional,
    GrupoPoblacionalVersion,
    Intervencion,
    DosisIntervencion,
    EsquemaProgramatico
)
from .validators import (
    validar_contencion_temporal_esquema,
    validar_solapamiento_versiones_grupo,
    validar_solapamiento_esquemas
)


# ==============================================================================
# SERVICIOS DE GRUPO POBLACIONAL Y VERSIONADO
# ==============================================================================

@transaction.atomic
def crear_grupo_poblacional(
    codigo: str,
    nombre: str,
    descripcion: str = "",
    orden: int = 1,
    activo: bool = True,
    usuario=None,
    ip_address: str = None
) -> GrupoPoblacional:
    """Crea una nueva identidad de grupo poblacional con auditoría."""
    grupo = GrupoPoblacional.objects.create(
        codigo=codigo,
        nombre=nombre,
        descripcion=descripcion,
        orden=orden,
        activo=activo
    )
    registrar_auditoria_configuracion(
        usuario=usuario,
        accion=AccionAuditoria.CREAR,
        entidad="GrupoPoblacional",
        identificador_objeto=grupo.codigo,
        datos_nuevos={"codigo": grupo.codigo, "nombre": grupo.nombre, "orden": grupo.orden, "activo": grupo.activo},
        ip_address=ip_address
    )
    return grupo


@transaction.atomic
def crear_version_grupo_poblacional(
    grupo: GrupoPoblacional,
    vigente_desde: date,
    vigente_hasta: date | None = None,
    edad_minima_meses: int | None = None,
    edad_maxima_meses: int | None = None,
    nombre_version: str = "",
    descripcion: str = "",
    activo: bool = True,
    usuario=None,
    ip_address: str = None
) -> GrupoPoblacionalVersion:
    """Crea una nueva versión normativa para un grupo con validación de solapamiento y auditoría."""
    validar_solapamiento_versiones_grupo(grupo, vigente_desde, vigente_hasta)

    version = GrupoPoblacionalVersion.objects.create(
        grupo_poblacional=grupo,
        nombre_version=nombre_version,
        descripcion=descripcion,
        edad_minima_meses=edad_minima_meses,
        edad_maxima_meses=edad_maxima_meses,
        vigente_desde=vigente_desde,
        vigente_hasta=vigente_hasta,
        activo=activo
    )

    registrar_auditoria_configuracion(
        usuario=usuario,
        accion=AccionAuditoria.CREAR_VERSION,
        entidad="GrupoPoblacionalVersion",
        identificador_objeto=f"{grupo.codigo} (v{version.id})",
        datos_nuevos={
            "grupo": grupo.codigo,
            "nombre_version": version.nombre_version,
            "edad_minima_meses": version.edad_minima_meses,
            "edad_maxima_meses": version.edad_maxima_meses,
            "vigente_desde": str(version.vigente_desde),
            "vigente_hasta": str(version.vigente_hasta) if version.vigente_hasta else None
        },
        ip_address=ip_address
    )
    return version


@transaction.atomic
def cerrar_vigencia_version_grupo(
    version: GrupoPoblacionalVersion,
    fecha_cierre: date,
    usuario=None,
    ip_address: str = None
) -> GrupoPoblacionalVersion:
    """
    Cierra la vigencia de una versión normativa histórica.
    Garantiza consistencia cerrando en cascada todos los esquemas asociados cuya
    vigencia sea posterior a fecha_cierre o esté abierta.
    Si algún esquema inicia después de fecha_cierre, la operación se rechaza para evitar incongruencias.
    Todo se ejecuta en una única transacción atómica con auditoría completa.
    """
    if fecha_cierre < version.vigente_desde:
        raise ValidationError(
            f"La fecha de cierre ({fecha_cierre.strftime('%d/%m/%Y')}) no puede ser anterior a la fecha de inicio de la versión ({version.vigente_desde.strftime('%d/%m/%Y')})."
        )

    # Validar que ningún esquema inicie después de la fecha de cierre solicitada
    esquemas_posteriores = version.esquemas.filter(vigente_desde__gt=fecha_cierre)
    if esquemas_posteriores.exists():
        esquema_ejemplo = esquemas_posteriores.first()
        raise ValidationError(
            f"No se puede cerrar la versión al {fecha_cierre.strftime('%d/%m/%Y')} porque contiene el esquema "
            f"'{esquema_ejemplo}' cuya fecha de inicio ({esquema_ejemplo.vigente_desde.strftime('%d/%m/%Y')}) es posterior a la fecha de cierre solicitada."
        )

    # Cerrar en cascada esquemas asociados que queden fuera del intervalo (abiertos o con fin posterior a fecha_cierre)
    esquemas_a_cerrar = version.esquemas.filter(
        models.Q(vigente_hasta__isnull=True) | models.Q(vigente_hasta__gt=fecha_cierre)
    )
    for esquema in esquemas_a_cerrar:
        cerrar_vigencia_esquema(
            esquema=esquema,
            fecha_cierre=fecha_cierre,
            usuario=usuario,
            ip_address=ip_address
        )

    datos_anteriores = {
        "vigente_desde": str(version.vigente_desde),
        "vigente_hasta": str(version.vigente_hasta) if version.vigente_hasta else None
    }

    version.vigente_hasta = fecha_cierre
    version.save()

    registrar_auditoria_configuracion(
        usuario=usuario,
        accion=AccionAuditoria.CERRAR_VIGENCIA,
        entidad="GrupoPoblacionalVersion",
        identificador_objeto=f"{version.grupo_poblacional.codigo} (v{version.id})",
        datos_anteriores=datos_anteriores,
        datos_nuevos={"vigente_hasta": str(fecha_cierre)},
        ip_address=ip_address
    )
    return version


@transaction.atomic
def crear_nueva_version_grupo_y_cerrar_anterior(
    version_anterior: GrupoPoblacionalVersion,
    nueva_fecha_inicio: date,
    edad_minima_meses: int | None = None,
    edad_maxima_meses: int | None = None,
    nombre_version: str = "",
    descripcion: str = "",
    usuario=None,
    ip_address: str = None
) -> GrupoPoblacionalVersion:
    """
    Cierra la versión anterior un día antes de la nueva fecha de inicio
    y crea de forma atómica la nueva versión normativa.
    """
    if nueva_fecha_inicio <= version_anterior.vigente_desde:
        raise ValidationError(
            f"La nueva fecha de inicio ({nueva_fecha_inicio.strftime('%d/%m/%Y')}) debe ser posterior a la fecha de inicio de la versión anterior ({version_anterior.vigente_desde.strftime('%d/%m/%Y')})."
        )

    fecha_cierre_anterior = nueva_fecha_inicio - timedelta(days=1)
    cerrar_vigencia_version_grupo(version_anterior, fecha_cierre_anterior, usuario=usuario, ip_address=ip_address)

    nueva_version = crear_version_grupo_poblacional(
        grupo=version_anterior.grupo_poblacional,
        vigente_desde=nueva_fecha_inicio,
        vigente_hasta=None,
        edad_minima_meses=edad_minima_meses,
        edad_maxima_meses=edad_maxima_meses,
        nombre_version=nombre_version,
        descripcion=descripcion,
        activo=True,
        usuario=usuario,
        ip_address=ip_address
    )
    return nueva_version


# ==============================================================================
# SERVICIOS DE INTERVENCIONES Y DOSIS
# ==============================================================================

@transaction.atomic
def crear_intervencion(
    codigo: str,
    nombre: str,
    nombre_corto: str = "",
    descripcion: str = "",
    tipo: str = "VACUNA",
    activa: bool = True,
    orden: int = 1,
    usuario=None,
    ip_address: str = None
) -> Intervencion:
    intervencion = Intervencion.objects.create(
        codigo=codigo,
        nombre=nombre,
        nombre_corto=nombre_corto,
        descripcion=descripcion,
        tipo=tipo,
        activa=activa,
        orden=orden
    )
    registrar_auditoria_configuracion(
        usuario=usuario,
        accion=AccionAuditoria.CREAR,
        entidad="Intervencion",
        identificador_objeto=intervencion.codigo,
        datos_nuevos={"codigo": intervencion.codigo, "nombre": intervencion.nombre, "tipo": intervencion.tipo},
        ip_address=ip_address
    )
    return intervencion


@transaction.atomic
def crear_dosis_intervencion(
    intervencion: Intervencion,
    codigo: str,
    nombre: str,
    orden: int = 1,
    activa: bool = True,
    usuario=None,
    ip_address: str = None
) -> DosisIntervencion:
    dosis = DosisIntervencion.objects.create(
        intervencion=intervencion,
        codigo=codigo,
        nombre=nombre,
        orden=orden,
        activa=activa
    )
    registrar_auditoria_configuracion(
        usuario=usuario,
        accion=AccionAuditoria.CREAR,
        entidad="DosisIntervencion",
        identificador_objeto=f"{intervencion.codigo} — {dosis.codigo}",
        datos_nuevos={"intervencion": intervencion.codigo, "codigo": dosis.codigo, "nombre": dosis.nombre},
        ip_address=ip_address
    )
    return dosis


# ==============================================================================
# SERVICIOS DE ESQUEMA PROGRAMÁTICO Y VERSIONADO
# ==============================================================================

@transaction.atomic
def crear_esquema_programatico(
    grupo_version: GrupoPoblacionalVersion,
    dosis: DosisIntervencion,
    vigente_desde: date,
    vigente_hasta: date | None = None,
    orden: int = 1,
    activo: bool = True,
    usuario=None,
    ip_address: str = None
) -> EsquemaProgramatico:
    """Crea un nuevo esquema programático con validación de contención, solapamiento y auditoría."""
    validar_contencion_temporal_esquema(
        grupo_version=grupo_version,
        vigente_desde=vigente_desde,
        vigente_hasta=vigente_hasta
    )
    validar_solapamiento_esquemas(
        grupo_poblacional=grupo_version.grupo_poblacional,
        dosis=dosis,
        vigente_desde=vigente_desde,
        vigente_hasta=vigente_hasta
    )

    esquema = EsquemaProgramatico.objects.create(
        grupo_version=grupo_version,
        dosis=dosis,
        orden=orden,
        activo=activo,
        vigente_desde=vigente_desde,
        vigente_hasta=vigente_hasta
    )

    registrar_auditoria_configuracion(
        usuario=usuario,
        accion=AccionAuditoria.CREAR,
        entidad="EsquemaProgramatico",
        identificador_objeto=f"{esquema.grupo_poblacional.codigo} ➔ {esquema.dosis} ({esquema.id})",
        datos_nuevos={
            "grupo": esquema.grupo_poblacional.codigo,
            "version_id": grupo_version.id,
            "dosis": dosis.codigo,
            "intervencion": dosis.intervencion.codigo,
            "vigente_desde": str(vigente_desde),
            "vigente_hasta": str(vigente_hasta) if vigente_hasta else None,
            "orden": orden
        },
        ip_address=ip_address
    )
    return esquema


@transaction.atomic
def cerrar_vigencia_esquema(
    esquema: EsquemaProgramatico,
    fecha_cierre: date,
    usuario=None,
    ip_address: str = None
) -> EsquemaProgramatico:
    """Cierra la vigencia de un esquema programático histórico."""
    if fecha_cierre < esquema.vigente_desde:
        raise ValidationError(
            f"La fecha de cierre ({fecha_cierre.strftime('%d/%m/%Y')}) no puede ser anterior a la fecha de inicio del esquema ({esquema.vigente_desde.strftime('%d/%m/%Y')})."
        )

    datos_anteriores = {
        "vigente_desde": str(esquema.vigente_desde),
        "vigente_hasta": str(esquema.vigente_hasta) if esquema.vigente_hasta else None
    }

    esquema.vigente_hasta = fecha_cierre
    esquema.save()

    registrar_auditoria_configuracion(
        usuario=usuario,
        accion=AccionAuditoria.CERRAR_VIGENCIA,
        entidad="EsquemaProgramatico",
        identificador_objeto=f"{esquema.grupo_poblacional.codigo} ➔ {esquema.dosis} ({esquema.id})",
        datos_anteriores=datos_anteriores,
        datos_nuevos={"vigente_hasta": str(fecha_cierre)},
        ip_address=ip_address
    )
    return esquema


@transaction.atomic
def crear_nuevo_esquema_y_cerrar_anterior(
    esquema_anterior: EsquemaProgramatico,
    nueva_fecha_inicio: date,
    nuevo_grupo_version: GrupoPoblacionalVersion | None = None,
    nueva_dosis: DosisIntervencion | None = None,
    orden: int | None = None,
    usuario=None,
    ip_address: str = None
) -> EsquemaProgramatico:
    """
    Cierra la vigencia del esquema anterior un día antes del nuevo inicio
    y crea atómicamente la nueva regla programática.
    """
    if nueva_fecha_inicio <= esquema_anterior.vigente_desde:
        raise ValidationError(
            f"La nueva fecha de inicio ({nueva_fecha_inicio.strftime('%d/%m/%Y')}) debe ser posterior a la fecha de inicio del esquema anterior ({esquema_anterior.vigente_desde.strftime('%d/%m/%Y')})."
        )

    fecha_cierre_anterior = nueva_fecha_inicio - timedelta(days=1)
    cerrar_vigencia_esquema(esquema_anterior, fecha_cierre_anterior, usuario=usuario, ip_address=ip_address)

    nuevo_esquema = crear_esquema_programatico(
        grupo_version=nuevo_grupo_version or esquema_anterior.grupo_version,
        dosis=nueva_dosis or esquema_anterior.dosis,
        vigente_desde=nueva_fecha_inicio,
        vigente_hasta=None,
        orden=orden if orden is not None else esquema_anterior.orden,
        activo=True,
        usuario=usuario,
        ip_address=ip_address
    )
    return nuevo_esquema
