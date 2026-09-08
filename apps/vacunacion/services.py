from datetime import date, timedelta
from django.db import transaction, models, IntegrityError
from django.core.exceptions import ValidationError
from django.utils import timezone
from apps.auditoria.services import registrar_auditoria_configuracion
from apps.auditoria.models import AccionAuditoria
from .models import (
    GrupoPoblacional,
    GrupoPoblacionalVersion,
    Intervencion,
    DosisIntervencion,
    EsquemaProgramatico,
    AtencionVacunacion,
    AplicacionIntervencion
)
from .validators import (
    validar_contencion_temporal_esquema,
    validar_solapamiento_versiones_grupo,
    validar_solapamiento_esquemas,
    validar_fecha_atencion,
    validar_rango_etario_paciente,
    validar_consistencia_esquema_dosis,
    validar_vigencia_esquema_para_fecha,
    validar_cierre_vigencia_esquema_aplicaciones,
    validar_cierre_vigencia_version_aplicaciones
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

    # Validar que la fecha de cierre no sea anterior a aplicaciones ya existentes
    validar_cierre_vigencia_version_aplicaciones(version, fecha_cierre)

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

    # Validar que la fecha de cierre no sea anterior a aplicaciones ya existentes
    validar_cierre_vigencia_esquema_aplicaciones(esquema, fecha_cierre)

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


# ==============================================================================
# CARGADOR INICIAL IDEMPOTENTE DEL CATÁLOGO PROGRAMÁTICO (FASE 03B.2)
# ==============================================================================

DEFINICION_GRUPOS_POBLACIONALES = {
    "MENOR_1": {
        "nombre": "Menores de 1 año",
        "descripcion": "Población menor de 1 año (0 a 11 meses)",
        "orden": 10,
        "edad_minima_meses": 0,
        "edad_maxima_meses": 11,
    },
    "1_ANIO": {
        "nombre": "De 1 año (12 a 23 m)",
        "descripcion": "Niños y niñas de 1 año (12 a 23 meses)",
        "orden": 20,
        "edad_minima_meses": 12,
        "edad_maxima_meses": 23,
    },
    "2_ANIOS": {
        "nombre": "2 años (24 a 35 m)",
        "descripcion": "Niños y niñas de 2 años (24 a 35 meses)",
        "orden": 30,
        "edad_minima_meses": 24,
        "edad_maxima_meses": 35,
    },
    "3_ANIOS": {
        "nombre": "3 años (36 a 47 m)",
        "descripcion": "Niños y niñas de 3 años (36 a 47 meses)",
        "orden": 40,
        "edad_minima_meses": 36,
        "edad_maxima_meses": 47,
    },
    "4_ANIOS": {
        "nombre": "4 años (48 a 59 m)",
        "descripcion": "Niños y niñas de 4 años (48 a 59 meses)",
        "orden": 50,
        "edad_minima_meses": 48,
        "edad_maxima_meses": 59,
    },
    "5_A_49_ANIOS": {
        "nombre": "5 a 49 años",
        "descripcion": "Población de 5 a 49 años (60 a 599 meses)",
        "orden": 60,
        "edad_minima_meses": 60,
        "edad_maxima_meses": 599,
    },
    "7_A_49_ANIOS": {
        "nombre": "7 a 49 años",
        "descripcion": "Población de 7 a 49 años (84 a 599 meses)",
        "orden": 70,
        "edad_minima_meses": 84,
        "edad_maxima_meses": 599,
    },
    "10_ANIOS": {
        "nombre": "10 años",
        "descripcion": "Cohorte escolar de 10 años (120 a 131 meses)",
        "orden": 80,
        "edad_minima_meses": 120,
        "edad_maxima_meses": 131,
    },
    "TRAB_SALUD_OTROS": {
        "nombre": "Trabajadores de Salud y Otros",
        "descripcion": "Personal de salud y trabajadores esenciales",
        "orden": 90,
        "edad_minima_meses": None,
        "edad_maxima_meses": None,
    },
    "MAYOR_60": {
        "nombre": "Mayores de 60 años",
        "descripcion": "Adultos mayores de 60 años (720 o más meses)",
        "orden": 100,
        "edad_minima_meses": 720,
        "edad_maxima_meses": None,
    },
    "POBLACION_NO_OBJETO": {
        "nombre": "Población No Objeto",
        "descripcion": "Población no comprendida en los grupos regulares",
        "orden": 110,
        "edad_minima_meses": None,
        "edad_maxima_meses": None,
    },
    "COVID": {
        "nombre": "COVID-19",
        "descripcion": "Población objetivo para vacunación contra COVID-19",
        "orden": 120,
        "edad_minima_meses": None,
        "edad_maxima_meses": None,
    },
    "OTROS": {
        "nombre": "Otros Grupos",
        "descripcion": "Otros grupos poblacionales o especiales",
        "orden": 130,
        "edad_minima_meses": None,
        "edad_maxima_meses": None,
    },
    "VACUNACION_EXTRAORDINARIA": {
        "nombre": "Vacunación Extraordinaria",
        "descripcion": "Vacunación a grupos no tipificados en rangos etarios ordinarios",
        "orden": 140,
        "edad_minima_meses": None,
        "edad_maxima_meses": None,
    },
}

DEFINICION_INTERVENCIONES = {
    "BCG": {
        "nombre": "Vacuna BCG",
        "nombre_corto": "BCG",
        "tipo": "VACUNA",
        "orden": 10,
        "descripcion": "Vacuna contra tuberculosis para recién nacidos",
    },
    "PENTA": {
        "nombre": "Vacuna Pentavalente",
        "nombre_corto": "Penta",
        "tipo": "VACUNA",
        "orden": 20,
        "descripcion": "Difteria, Tétanos, Tos Ferina, Hepatitis B, Hib",
    },
    "IPV": {
        "nombre": "Vacuna Polio Inactivada",
        "nombre_corto": "IPV",
        "tipo": "VACUNA",
        "orden": 30,
        "descripcion": "Vacuna inactivada inyectable contra poliomielitis",
    },
    "OPV": {
        "nombre": "Vacuna Polio Oral",
        "nombre_corto": "OPV",
        "tipo": "VACUNA",
        "orden": 40,
        "descripcion": "Vacuna oral bivalente contra poliomielitis",
    },
    "ROTAVIRUS": {
        "nombre": "Vacuna Antirotavirus",
        "nombre_corto": "Rotavirus",
        "tipo": "VACUNA",
        "orden": 50,
        "descripcion": "Vacuna contra rotavirus",
    },
    "INFLUENZA": {
        "nombre": "Vacuna contra la Influenza",
        "nombre_corto": "Influenza",
        "tipo": "VACUNA",
        "orden": 60,
        "descripcion": "Vacuna estacional contra influenza",
    },
    "NEUMOCOCICA": {
        "nombre": "Vacuna Neumocócica Conjugada",
        "nombre_corto": "Neumocócica",
        "tipo": "VACUNA",
        "orden": 70,
        "descripcion": "Vacuna contra neumococo",
    },
    "SRP": {
        "nombre": "Vacuna Triple Viral (SRP)",
        "nombre_corto": "SRP",
        "tipo": "VACUNA",
        "orden": 80,
        "descripcion": "Sarampión, Rubeola, Paperas",
    },
    "FA": {
        "nombre": "Vacuna Fiebre Amarilla",
        "nombre_corto": "FA",
        "tipo": "VACUNA",
        "orden": 90,
        "descripcion": "Vacuna contra la fiebre amarilla",
    },
    "ANTI_TETANICA": {
        "nombre": "Vacuna Antitetánica",
        "nombre_corto": "Antitetánica",
        "tipo": "VACUNA",
        "orden": 100,
        "descripcion": "Toxoide tetánico",
    },
    "SR": {
        "nombre": "Vacuna Doble Viral (SR)",
        "nombre_corto": "SR",
        "tipo": "VACUNA",
        "orden": 110,
        "descripcion": "Sarampión y Rubeola",
    },
    "VPH": {
        "nombre": "Vacuna contra Virus del Papiloma Humano",
        "nombre_corto": "VPH",
        "tipo": "VACUNA",
        "orden": 120,
        "descripcion": "Vacuna contra VPH",
    },
    "HEP_B": {
        "nombre": "Vacuna contra Hepatitis B",
        "nombre_corto": "Hep B",
        "tipo": "VACUNA",
        "orden": 130,
        "descripcion": "Vacuna recombinante contra Hepatitis B",
    },
    "VIT_A": {
        "nombre": "Suplemento de Vitamina A",
        "nombre_corto": "Vit A",
        "tipo": "SUPLEMENTO",
        "orden": 140,
        "descripcion": "Suplementación con Vitamina A",
    },
    "DT": {
        "nombre": "Vacuna dT / DT Adulto",
        "nombre_corto": "dT/DT",
        "tipo": "VACUNA",
        "orden": 150,
        "descripcion": "Difteria y Tétanos en adultos / población no objeto",
    },
}

DEFINICION_DOSIS = {
    "ANTI_TETANICA": [
        ("1RA", "1ra Dosis", 1),
        ("2DA", "2da Dosis", 2),
        ("3RA", "3ra Dosis", 3),
        ("4TA", "4ta Dosis", 4),
        ("5TA", "5ta Dosis", 5),
    ],
    "BCG": [
        ("UNICA", "Dosis Única", 1),
    ],
    "DT": [
        ("1RA", "1ra Dosis", 1),
        ("2DA", "2da Dosis", 2),
        ("3RA", "3ra Dosis", 3),
        ("4TA", "4ta Dosis", 4),
        ("5TA", "5ta Dosis", 5),
    ],
    "FA": [
        ("UNICA", "Dosis Única", 1),
    ],
    "HEP_B": [
        ("1RA", "1ra Dosis", 1),
        ("2DA", "2da Dosis", 2),
        ("3RA", "3ra Dosis", 3),
    ],
    "INFLUENZA": [
        ("1RA", "1ra Dosis", 1),
        ("2DA", "2da Dosis", 2),
        ("DOSIS_ANUAL", "Dosis Anual", 3),
    ],
    "IPV": [
        ("1RA", "1ra Dosis (IPV)", 1),
        ("3RA", "3ra Dosis (IPV)", 2),
    ],
    "NEUMOCOCICA": [
        ("1RA", "1ra Dosis", 1),
        ("2DA", "2da Dosis", 2),
        ("3RA", "3ra Dosis", 3),
    ],
    "OPV": [
        ("2DA", "2da Dosis (OPV)", 1),
        ("4TA", "4ta Dosis (1er Refuerzo OPV)", 2),
        ("5TA", "5ta Dosis (2do Refuerzo OPV)", 3),
    ],
    "PENTA": [
        ("1RA", "1ra Dosis", 1),
        ("2DA", "2da Dosis", 2),
        ("3RA", "3ra Dosis", 3),
        ("4TA", "4ta Dosis (1er Refuerzo)", 4),
        ("5TA", "5ta Dosis (2do Refuerzo)", 5),
    ],
    "ROTAVIRUS": [
        ("1RA", "1ra Dosis", 1),
        ("2DA", "2da Dosis", 2),
    ],
    "SR": [
        ("UNICA", "Dosis Única", 1),
    ],
    "SRP": [
        ("1RA", "1ra Dosis", 1),
        ("2DA", "2da Dosis", 2),
    ],
    "VIT_A": [
        ("100000_UI", "100.000 UI", 1),
        ("200000_UI", "200.000 UI", 2),
    ],
    "VPH": [
        ("UNICA", "Dosis Única", 1),
    ],
}


def validar_archivo_catalogo(datos_catalogo: list[dict]) -> dict:
    """
    Valida exhaustivamente la estructura y estados del catálogo JSON antes de cualquier escritura.
    """
    if len(datos_catalogo) != 79:
        raise ValidationError(f"El catálogo debe tener exactamente 79 entradas. Se encontraron {len(datos_catalogo)}.")

    conteo_estados = {}
    combinaciones_claras = []

    for idx, item in enumerate(datos_catalogo, 1):
        columna = item.get("columna_excel", f"#{idx}")
        estado = item.get("estado_normalizacion")
        conteo_estados[estado] = conteo_estados.get(estado, 0) + 1

        if estado == "PENDIENTE_VALIDACION":
            raise ValidationError(
                f"La columna {columna} se encuentra en estado 'PENDIENTE_VALIDACION'. No se admiten cargas con decisiones abiertas."
            )

        if estado == "CLARO":
            grupo = item.get("grupo_codigo_propuesto")
            intervencion = item.get("intervencion_codigo_propuesto")
            dosis = item.get("dosis_codigo_propuesto")
            tipo = item.get("tipo_propuesto")

            if not grupo or not intervencion or not dosis:
                raise ValidationError(f"La columna {columna} (CLARO) tiene campos requeridos incompletos.")

            if grupo not in DEFINICION_GRUPOS_POBLACIONALES:
                raise ValidationError(f"La columna {columna} referencia un grupo desconocido '{grupo}'.")

            if intervencion not in DEFINICION_INTERVENCIONES:
                raise ValidationError(f"La columna {columna} referencia una intervención desconocida '{intervencion}'.")

            if tipo not in ["VACUNA", "SUPLEMENTO", "OTRO"]:
                raise ValidationError(f"La columna {columna} tiene un tipo inválido '{tipo}'.")

            combinacion = (grupo, intervencion, dosis)
            if combinacion in combinaciones_claras:
                raise ValidationError(
                    f"Combinación duplicada en entradas cargables: {combinacion} (en columna {columna})."
                )
            combinaciones_claras.append(combinacion)

    if conteo_estados.get("CLARO", 0) != 76:
        raise ValidationError(f"Se esperaban 76 entradas 'CLARO'. Se encontraron {conteo_estados.get('CLARO', 0)}.")

    if conteo_estados.get("NO_CARGAR_DUPLICADO", 0) != 1:
        raise ValidationError(f"Se esperaba 1 entrada 'NO_CARGAR_DUPLICADO'. Se encontraron {conteo_estados.get('NO_CARGAR_DUPLICADO', 0)}.")

    if conteo_estados.get("GRUPO_SIN_ESQUEMA_ESTATICO", 0) != 2:
        raise ValidationError(f"Se esperaban 2 entradas 'GRUPO_SIN_ESQUEMA_ESTATICO'. Se encontraron {conteo_estados.get('GRUPO_SIN_ESQUEMA_ESTATICO', 0)}.")

    return conteo_estados


@transaction.atomic
def cargar_catalogo_programatico_inicial(
    vigente_desde: date,
    usuario,
    nombre_version: str = "Configuración programática institucional 2026",
    dry_run: bool = False,
    catalogo_path: str = None,
    ip_address: str = None
) -> dict:
    """
    Carga de forma idempotente, estructurada y atómica el catálogo programático oficial (79 casillas).
    Valida la integridad previa, aplica las decisiones institucionales autorizadas, audita cada creación
    y soporta ejecución en modo simulación (--dry-run).
    """
    import os
    import json

    if not vigente_desde:
        raise ValidationError("La fecha de vigencia inicial (--vigente-desde) es obligatoria y no puede ser nula.")

    if not usuario:
        raise ValidationError("El usuario responsable de la carga inicial es obligatorio para auditoría.")

    if not catalogo_path:
        base_dir = os.path.dirname(os.path.abspath(__file__))
        catalogo_path = os.path.join(base_dir, "data", "catalogo_mapeo.json")

    if not os.path.exists(catalogo_path):
        raise ValidationError(f"No se encontró el archivo de catálogo en: {catalogo_path}")

    with open(catalogo_path, "r", encoding="utf-8") as f:
        datos_catalogo = json.load(f)

    # 1. Validación previa exhaustiva del archivo
    validar_archivo_catalogo(datos_catalogo)

    resumen = {
        "dry_run": dry_run,
        "vigente_desde": vigente_desde,
        "nombre_version": nombre_version,
        "grupos_creados": 0,
        "grupos_existentes": 0,
        "versiones_creadas": 0,
        "versiones_existentes": 0,
        "intervenciones_creadas": 0,
        "intervenciones_existentes": 0,
        "dosis_creadas": 0,
        "dosis_existentes": 0,
        "esquemas_creados": 0,
        "esquemas_existentes": 0,
        "ignoradas_duplicadas": ["CD"],
        "grupos_sin_esquema_estatico": ["COVID", "VACUNACION_EXTRAORDINARIA"],
    }

    # Mapa en memoria para enlazar entidades
    instancias_grupos = {}
    instancias_versiones = {}
    instancias_intervenciones = {}
    instancias_dosis = {}

    # 2. Carga / Verificación de Grupos Poblacionales y sus Versiones Iniciales
    for codigo_grupo, def_grupo in DEFINICION_GRUPOS_POBLACIONALES.items():
        grupo_existente = GrupoPoblacional.objects.filter(codigo=codigo_grupo).first()
        if grupo_existente:
            if grupo_existente.nombre != def_grupo["nombre"]:
                raise ValidationError(
                    f"Conflicto en GrupoPoblacional '{codigo_grupo}': el nombre existente '{grupo_existente.nombre}' "
                    f"difiere del catálogo '{def_grupo['nombre']}'."
                )
            grupo = grupo_existente
            resumen["grupos_existentes"] += 1
        else:
            grupo = crear_grupo_poblacional(
                codigo=codigo_grupo,
                nombre=def_grupo["nombre"],
                descripcion=def_grupo["descripcion"],
                orden=def_grupo["orden"],
                activo=True,
                usuario=usuario,
                ip_address=ip_address
            )
            resumen["grupos_creados"] += 1
        instancias_grupos[codigo_grupo] = grupo

        # Versión inicial para el grupo en vigente_desde
        version_existente = GrupoPoblacionalVersion.objects.filter(
            grupo_poblacional=grupo,
            vigente_desde=vigente_desde
        ).first()

        if version_existente:
            if (
                version_existente.edad_minima_meses != def_grupo["edad_minima_meses"]
                or version_existente.edad_maxima_meses != def_grupo["edad_maxima_meses"]
            ):
                raise ValidationError(
                    f"Conflicto en GrupoPoblacionalVersion para '{codigo_grupo}' en fecha {vigente_desde}: "
                    f"los rangos etarios existentes ({version_existente.edad_minima_meses}-{version_existente.edad_maxima_meses}) "
                    f"difieren de la definición del catálogo ({def_grupo['edad_minima_meses']}-{def_grupo['edad_maxima_meses']})."
                )
            version = version_existente
            resumen["versiones_existentes"] += 1
        else:
            version = crear_version_grupo_poblacional(
                grupo=grupo,
                vigente_desde=vigente_desde,
                vigente_hasta=None,
                edad_minima_meses=def_grupo["edad_minima_meses"],
                edad_maxima_meses=def_grupo["edad_maxima_meses"],
                nombre_version=nombre_version,
                descripcion=def_grupo["descripcion"],
                activo=True,
                usuario=usuario,
                ip_address=ip_address
            )
            resumen["versiones_creadas"] += 1
        instancias_versiones[codigo_grupo] = version

    # 3. Carga / Verificación de Intervenciones
    for codigo_int, def_int in DEFINICION_INTERVENCIONES.items():
        interv_existente = Intervencion.objects.filter(codigo=codigo_int).first()
        if interv_existente:
            if interv_existente.tipo != def_int["tipo"]:
                raise ValidationError(
                    f"Conflicto en Intervencion '{codigo_int}': el tipo existente '{interv_existente.tipo}' "
                    f"difiere del tipo en el catálogo '{def_int['tipo']}'."
                )
            intervencion = interv_existente
            resumen["intervenciones_existentes"] += 1
        else:
            intervencion = crear_intervencion(
                codigo=codigo_int,
                nombre=def_int["nombre"],
                nombre_corto=def_int["nombre_corto"],
                descripcion=def_int["descripcion"],
                tipo=def_int["tipo"],
                activa=True,
                orden=def_int["orden"],
                usuario=usuario,
                ip_address=ip_address
            )
            resumen["intervenciones_creadas"] += 1
        instancias_intervenciones[codigo_int] = intervencion

    # 4. Carga / Verificación de Dosis por Intervención
    for codigo_int, lista_dosis in DEFINICION_DOSIS.items():
        intervencion = instancias_intervenciones[codigo_int]
        for codigo_dosis, nombre_dosis, orden_dosis in lista_dosis:
            dosis_existente = DosisIntervencion.objects.filter(
                intervencion=intervencion,
                codigo=codigo_dosis
            ).first()

            if dosis_existente:
                dosis = dosis_existente
                resumen["dosis_existentes"] += 1
            else:
                dosis = crear_dosis_intervencion(
                    intervencion=intervencion,
                    codigo=codigo_dosis,
                    nombre=nombre_dosis,
                    orden=orden_dosis,
                    activa=True,
                    usuario=usuario,
                    ip_address=ip_address
                )
                resumen["dosis_creadas"] += 1
            instancias_dosis[(codigo_int, codigo_dosis)] = dosis

    # 5. Carga / Verificación de Esquemas Programáticos (76 casillas CLARO en orden exacto de Excel)
    esquema_orden = 1
    for item in datos_catalogo:
        if item.get("estado_normalizacion") != "CLARO":
            continue

        codigo_grupo = item["grupo_codigo_propuesto"]
        codigo_int = item["intervencion_codigo_propuesto"]
        codigo_dosis = item["dosis_codigo_propuesto"]

        version = instancias_versiones[codigo_grupo]
        dosis = instancias_dosis[(codigo_int, codigo_dosis)]

        esquema_existente = EsquemaProgramatico.objects.filter(
            grupo_version=version,
            dosis=dosis,
            vigente_desde=vigente_desde
        ).first()

        if esquema_existente:
            if esquema_existente.vigente_hasta is not None:
                raise ValidationError(
                    f"Conflicto en EsquemaProgramatico existente ({codigo_grupo} ➔ {dosis}): "
                    f"tiene vigencia cerrada al {esquema_existente.vigente_hasta}."
                )
            resumen["esquemas_existentes"] += 1
        else:
            crear_esquema_programatico(
                grupo_version=version,
                dosis=dosis,
                vigente_desde=vigente_desde,
                vigente_hasta=None,
                orden=esquema_orden,
                activo=True,
                usuario=usuario,
                ip_address=ip_address
            )
            resumen["esquemas_creados"] += 1

        esquema_orden += 1

    # 6. Manejo de simulación (--dry-run)
    if dry_run:
        transaction.set_rollback(True)

    return resumen


# ==============================================================================
# SERVICIOS TRANSACCIONALES DE REGISTRO DIARIO (FASE 04A)
# ==============================================================================

@transaction.atomic
def registrar_atencion_vacunacion(
    paciente,
    fecha_atencion: date,
    esquemas: list[EsquemaProgramatico | int],
    usuario,
    observaciones: str = "",
    usar_configuracion_historica: bool = False,
    observaciones_por_esquema: dict[int, str] | None = None
) -> tuple[AtencionVacunacion, list[AplicacionIntervencion]]:
    """
    Registra atómicamente la atención de vacunación de un paciente con una o más aplicaciones.
    - Si ya existe una atención para el paciente en la fecha, se reutiliza sin sobreescribir su creador ni notas generales.
    - Valida fecha de atención contra futuro y fecha de nacimiento.
    - Valida vigencia temporal y rangos etarios normativos de cada esquema.
    - Impide duplicados intra-solicitud y duplicados contra aplicaciones previas del mismo día con mensajes de dominio.
    - Maneja carreras de concurrencia mediante UniqueConstraints y savepoints atómicos anidados.
    - Asigna automáticamente cada aplicación a su 'registrado_por' (el usuario operador actual).
    """
    # 1. Validación de parámetros requeridos
    if paciente is None:
        raise ValidationError("El paciente es obligatorio para registrar la atención.")

    from apps.pacientes.models import Paciente
    if isinstance(paciente, int):
        paciente = Paciente.objects.get(pk=paciente)

    if not getattr(paciente, 'activo', True) or not Paciente.objects.filter(pk=paciente.pk, activo=True).exists():
        raise ValidationError(f"El paciente '{paciente.nombre_completo}' se encuentra inactivo y no puede recibir nuevas aplicaciones.")

    if fecha_atencion is None:
        raise ValidationError("La fecha de atención es obligatoria.")

    if usuario is None:
        raise ValidationError("El usuario responsable del registro es obligatorio.")

    if not esquemas or len(esquemas) == 0:
        raise ValidationError("Debe seleccionar al menos una intervención/dosis para registrar la atención.")

    # 2. Validación de fecha contra futuro y fecha de nacimiento del paciente
    fecha_nac = getattr(paciente, 'fecha_nacimiento', None)
    validar_fecha_atencion(fecha_atencion, fecha_nac)

    # Cálculo de edad del paciente en la fecha de atención
    edad_paciente = paciente.edad_en(fecha_atencion)
    edad_meses = edad_paciente.total_meses

    # 3. Resolución y validación previa de todos los esquemas solicitados
    dosis_vistas = set()
    esquemas_resueltos = []

    for esq in esquemas:
        if isinstance(esq, int):
            try:
                esquema_obj = EsquemaProgramatico.objects.select_related(
                    'grupo_version',
                    'grupo_version__grupo_poblacional',
                    'dosis',
                    'dosis__intervencion'
                ).get(id=esq)
            except EsquemaProgramatico.DoesNotExist:
                raise ValidationError(f"El esquema programático con ID {esq} no existe.")
        else:
            esquema_obj = esq

        # A. Detección de duplicados dentro de la misma solicitud
        dosis_id = esquema_obj.dosis_id
        if dosis_id in dosis_vistas:
            dosis_obj = esquema_obj.dosis
            raise ValidationError(
                f"La dosis '{dosis_obj.intervencion.nombre} — {dosis_obj.nombre}' está duplicada en la solicitud de registro."
            )
        dosis_vistas.add(dosis_id)

        # B. Validación de vigencia temporal y estado activo
        validar_vigencia_esquema_para_fecha(
            esquema_obj,
            fecha_atencion,
            usar_configuracion_historica=usar_configuracion_historica
        )

        # C. Validación de rango etario normativo (si la versión del grupo define límites)
        validar_rango_etario_paciente(esquema_obj.grupo_version, edad_meses)

        esquemas_resueltos.append(esquema_obj)

    # 4. Obtención o creación de AtencionVacunacion con defensa de concurrencia
    atencion = AtencionVacunacion.objects.select_for_update().filter(
        paciente=paciente,
        fecha_atencion=fecha_atencion
    ).first()

    if atencion is None:
        try:
            with transaction.atomic():
                atencion = AtencionVacunacion.objects.create(
                    paciente=paciente,
                    fecha_atencion=fecha_atencion,
                    creada_por=usuario,
                    observaciones=observaciones
                )
        except IntegrityError:
            # Carrera de creación concurrente ganada por otro proceso: recuperar la atención bloqueada
            atencion = AtencionVacunacion.objects.select_for_update().get(
                paciente=paciente,
                fecha_atencion=fecha_atencion
            )

    # 5. Validación contra aplicaciones ya existentes en esta atención del día
    aplicaciones_existentes = atencion.aplicaciones.filter(
        dosis_id__in=dosis_vistas
    ).select_related('dosis__intervencion')

    if aplicaciones_existentes.exists():
        app_duplicada = aplicaciones_existentes.first()
        dosis_dup = app_duplicada.dosis
        raise ValidationError(
            f"La dosis '{dosis_dup.intervencion.nombre} — {dosis_dup.nombre}' ya fue registrada "
            f"para este paciente en la fecha {fecha_atencion.strftime('%d/%m/%Y')}."
        )

    # 6. Inserción de las aplicaciones con protección de integridad concurrente
    aplicaciones_creadas = []
    obs_map = observaciones_por_esquema or {}

    for esquema_obj in esquemas_resueltos:
        obs_aplicacion = obs_map.get(esquema_obj.id, "")
        try:
            with transaction.atomic():
                app = AplicacionIntervencion.objects.create(
                    atencion=atencion,
                    esquema_programatico=esquema_obj,
                    dosis=esquema_obj.dosis,
                    registrado_por=usuario,
                    observaciones=obs_aplicacion
                )
                aplicaciones_creadas.append(app)
        except IntegrityError:
            dosis_dup = esquema_obj.dosis
            raise ValidationError(
                f"La dosis '{dosis_dup.intervencion.nombre} — {dosis_dup.nombre}' ya fue registrada "
                f"para este paciente en la fecha {fecha_atencion.strftime('%d/%m/%Y')}."
            )

    return atencion, aplicaciones_creadas


@transaction.atomic
def editar_aplicacion_intervencion(
    aplicacion: AplicacionIntervencion | int,
    nuevo_esquema: EsquemaProgramatico | int,
    observaciones: str | None = None
) -> AplicacionIntervencion:
    """
    Edita directamente una aplicación de vacunación registrada durante la jornada del día actual.
    Garantiza consistencia, atomicidad, prevención de duplicados y bloqueo concurrente con select_for_update().
    Preserva estrictamente el PK original, atencion, registrado_por y created_at.
    """
    # 1. Recuperar y bloquear la fila directamente dentro de la transacción
    app_pk = aplicacion.pk if isinstance(aplicacion, AplicacionIntervencion) else aplicacion
    if not app_pk:
        raise ValidationError("La aplicación a editar es obligatoria.")

    try:
        app_bloqueada = AplicacionIntervencion.objects.select_for_update().select_related(
            'atencion',
            'atencion__paciente',
            'dosis',
            'dosis__intervencion',
            'esquema_programatico'
        ).get(pk=app_pk)
    except AplicacionIntervencion.DoesNotExist:
        raise ValidationError("La aplicación de vacunación no existe.")

    # 2. Validación estricta de fecha: solo se permite editar atenciones del día de hoy
    hoy = timezone.localdate() if hasattr(timezone, 'localdate') else timezone.now().date()
    fecha_atencion = app_bloqueada.atencion.fecha_atencion

    if fecha_atencion != hoy:
        if fecha_atencion < hoy:
            raise ValidationError("Este registro pertenece a una fecha anterior y ya no puede modificarse.")
        else:
            raise ValidationError("La fecha de atención no puede estar en el futuro.")

    # 3. Resolución y validación del nuevo esquema programático
    if nuevo_esquema is None:
        raise ValidationError("Debe seleccionar un esquema programático para la aplicación.")

    if isinstance(nuevo_esquema, int):
        try:
            esquema_obj = EsquemaProgramatico.objects.select_related(
                'grupo_version',
                'grupo_version__grupo_poblacional',
                'dosis',
                'dosis__intervencion'
            ).get(pk=nuevo_esquema)
        except EsquemaProgramatico.DoesNotExist:
            raise ValidationError("El esquema programático seleccionado no existe.")
    else:
        esquema_obj = nuevo_esquema

    # Validación de vigencia operativa (no histórica) en la fecha de atención
    validar_vigencia_esquema_para_fecha(
        esquema_obj,
        fecha_atencion,
        usar_configuracion_historica=False
    )

    # Validación de rango etario normativo para el paciente
    paciente = app_bloqueada.atencion.paciente
    edad_paciente = paciente.edad_en(fecha_atencion)
    validar_rango_etario_paciente(esquema_obj.grupo_version, edad_paciente.total_meses)

    # 4. Validación de duplicados en la misma atención (excluyendo la propia fila actual)
    duplicadas = AplicacionIntervencion.objects.filter(
        atencion=app_bloqueada.atencion,
        dosis=esquema_obj.dosis
    ).exclude(pk=app_bloqueada.pk).select_related('dosis__intervencion')

    if duplicadas.exists():
        dosis_dup = esquema_obj.dosis
        raise ValidationError(
            f"La dosis '{dosis_dup.intervencion.nombre} — {dosis_dup.nombre}' ya está registrada "
            f"para este paciente en la fecha de hoy."
        )

    # 5. Modificación atómica de campos
    app_bloqueada.esquema_programatico = esquema_obj
    app_bloqueada.dosis = esquema_obj.dosis
    if observaciones is not None:
        app_bloqueada.observaciones = observaciones

    try:
        with transaction.atomic():
            app_bloqueada.save()
    except IntegrityError:
        dosis_dup = esquema_obj.dosis
        raise ValidationError(
            f"La dosis '{dosis_dup.intervencion.nombre} — {dosis_dup.nombre}' ya está registrada "
            f"para este paciente en la fecha de hoy."
        )

    return app_bloqueada


@transaction.atomic
def quitar_aplicacion_intervencion(
    aplicacion: AplicacionIntervencion | int
) -> tuple[AtencionVacunacion | None, bool]:
    """
    Elimina físicamente una aplicación de vacunación registrada por error durante el día actual.
    Si la aplicación eliminada era la única de la atención, elimina también la AtencionVacunacion vacía.
    Garantiza atomicidad y bloqueo concurrente con select_for_update().
    Retorna una tupla (atencion_restante, fue_eliminada_la_atencion).
    """
    app_pk = aplicacion.pk if isinstance(aplicacion, AplicacionIntervencion) else aplicacion
    if not app_pk:
        raise ValidationError("La aplicación a quitar es obligatoria.")

    try:
        app_bloqueada = AplicacionIntervencion.objects.select_for_update().select_related(
            'atencion',
            'atencion__paciente',
            'dosis',
            'dosis__intervencion',
            'esquema_programatico'
        ).get(pk=app_pk)
    except AplicacionIntervencion.DoesNotExist:
        raise ValidationError("El registro ya no existe o ya fue quitado.")

    # Validación estricta de fecha: solo se permite modificar atenciones del día de hoy
    hoy = timezone.localdate() if hasattr(timezone, 'localdate') else timezone.now().date()
    fecha_atencion = app_bloqueada.atencion.fecha_atencion

    if fecha_atencion != hoy:
        if fecha_atencion < hoy:
            raise ValidationError("Este registro pertenece a una fecha anterior y ya no puede modificarse.")
        else:
            raise ValidationError("La fecha de atención no puede estar en el futuro.")

    atencion = app_bloqueada.atencion
    atencion_id = atencion.id

    # Eliminar físicamente la aplicación
    app_bloqueada.delete()

    # Comprobar si la atención quedó sin aplicaciones restantes
    atencion_eliminada = False
    atencion_bloqueada = AtencionVacunacion.objects.select_for_update().filter(pk=atencion_id).first()

    if atencion_bloqueada:
        if not atencion_bloqueada.aplicaciones.exists():
            atencion_bloqueada.delete()
            atencion_eliminada = True
            atencion_bloqueada = None

    return atencion_bloqueada, atencion_eliminada




