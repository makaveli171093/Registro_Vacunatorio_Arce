from .models import RegistroAuditoriaConfiguracion, AccionAuditoria


def registrar_auditoria_configuracion(
    usuario,
    accion: str,
    entidad: str,
    identificador_objeto: str,
    datos_anteriores: dict = None,
    datos_nuevos: dict = None,
    ip_address: str = None
) -> RegistroAuditoriaConfiguracion:
    """
    Crea un registro inmutable de auditoría para operaciones de configuración programática.
    Garantiza que sólo se guarden estructuras serializables y no objetos de modelo complejos.
    """
    return RegistroAuditoriaConfiguracion.objects.create(
        usuario=usuario if (usuario and getattr(usuario, 'is_authenticated', False)) else None,
        accion=accion,
        entidad=entidad,
        identificador_objeto=str(identificador_objeto),
        datos_anteriores=datos_anteriores,
        datos_nuevos=datos_nuevos,
        ip_address=ip_address
    )
