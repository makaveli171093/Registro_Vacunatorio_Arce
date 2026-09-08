import calendar
from dataclasses import dataclass
from datetime import date
from django.core.exceptions import ValidationError
from django.utils import timezone


@dataclass(frozen=True)
class EdadPaciente:
    """
    Objeto de valor que representa la edad exacta calculada de un paciente
    en una fecha determinada, desglosada en años, meses y días.
    """
    anios: int
    meses: int
    dias: int
    total_dias: int

    @property
    def total_meses(self) -> int:
        """Retorna la edad total expresada en meses cumplidos."""
        return (self.anios * 12) + self.meses

    def __str__(self) -> str:
        partes = []
        if self.anios > 0:
            partes.append(f"{self.anios} {'año' if self.anios == 1 else 'años'}")
        if self.meses > 0:
            partes.append(f"{self.meses} {'mes' if self.meses == 1 else 'meses'}")
        if self.dias > 0 or not partes:
            partes.append(f"{self.dias} {'día' if self.dias == 1 else 'días'}")
        return ", ".join(partes)


def _dias_en_mes(anio: int, mes: int) -> int:
    """Retorna la cantidad de días que tiene un mes determinado en un año específico."""
    return calendar.monthrange(anio, mes)[1]


def calcular_edad_en(fecha_nacimiento: date, fecha_referencia: date = None) -> EdadPaciente:
    """
    Calcula la edad exacta (años, meses y días) de un paciente en una fecha de referencia.

    Si no se especifica fecha_referencia, se utiliza la fecha actual del sistema.
    Lanza ValidationError si la fecha de referencia es anterior al nacimiento.
    """
    if fecha_referencia is None:
        fecha_referencia = timezone.localdate() if hasattr(timezone, 'localdate') else timezone.now().date()

    if fecha_referencia < fecha_nacimiento:
        raise ValidationError(
            f"La fecha de consulta ({fecha_referencia.strftime('%d/%m/%Y')}) "
            f"no puede ser anterior a la fecha de nacimiento ({fecha_nacimiento.strftime('%d/%m/%Y')})."
        )

    total_dias = (fecha_referencia - fecha_nacimiento).days

    # Cálculo exacto de años, meses y días
    anios = fecha_referencia.year - fecha_nacimiento.year
    meses = fecha_referencia.month - fecha_nacimiento.month
    dias = fecha_referencia.day - fecha_nacimiento.day

    # Si los días de referencia son menores a los de nacimiento, pedir prestado del mes anterior
    if dias < 0:
        meses -= 1
        # Determinar el mes anterior a la fecha de referencia
        if fecha_referencia.month == 1:
            mes_anterior = 12
            anio_anterior = fecha_referencia.year - 1
        else:
            mes_anterior = fecha_referencia.month - 1
            anio_anterior = fecha_referencia.year

        dias_mes_anterior = _dias_en_mes(anio_anterior, mes_anterior)
        dias += dias_mes_anterior

    # Si los meses quedaron negativos, pedir prestado del año anterior
    if meses < 0:
        anios -= 1
        meses += 12

    return EdadPaciente(
        anios=anios,
        meses=meses,
        dias=dias,
        total_dias=total_dias
    )


# ==============================================================================
# SERVICIOS DE GESTIÓN Y CICLO DE VIDA DE PACIENTES
# ==============================================================================

from django.db import transaction
from django.utils import timezone
from django.db.models import ProtectedError


@transaction.atomic
def crear_paciente(
    nombres: str,
    primer_apellido: str,
    fecha_nacimiento: date,
    sexo: str,
    segundo_apellido: str = None,
    ci: str = None,
    celular: str = None,
    usuario=None
):
    """
    Crea y valida un nuevo paciente con trazabilidad de autoría.
    """
    from .models import Paciente

    ci_limpio = ci.strip() if ci and ci.strip() else None
    seg_limpio = segundo_apellido.strip() if segundo_apellido and segundo_apellido.strip() else None
    cel_limpio = celular.strip() if celular and celular.strip() else None

    if ci_limpio and Paciente.objects.filter(ci=ci_limpio).exists():
        raise ValidationError({'ci': f"Ya existe un paciente registrado con la C.I. '{ci_limpio}'."})

    paciente = Paciente(
        nombres=nombres.strip() if nombres else '',
        primer_apellido=primer_apellido.strip() if primer_apellido else '',
        segundo_apellido=seg_limpio,
        ci=ci_limpio,
        fecha_nacimiento=fecha_nacimiento,
        sexo=sexo,
        celular=cel_limpio,
        activo=True,
        creado_por=usuario,
        modificado_por=usuario
    )
    paciente.full_clean()
    paciente.save()
    return paciente


@transaction.atomic
def editar_paciente(
    paciente,
    nombres: str,
    primer_apellido: str,
    fecha_nacimiento: date,
    sexo: str,
    segundo_apellido: str = None,
    ci: str = None,
    celular: str = None,
    usuario=None
):
    """
    Modifica los datos de un paciente existente de forma atómica y segura,
    sin alterar sus identificadores ni su historial clínico previo.
    """
    from .models import Paciente

    paciente_bloqueado = Paciente.objects.select_for_update().get(pk=paciente.pk)

    ci_limpio = ci.strip() if ci and ci.strip() else None
    seg_limpio = segundo_apellido.strip() if segundo_apellido and segundo_apellido.strip() else None
    cel_limpio = celular.strip() if celular and celular.strip() else None

    if ci_limpio and Paciente.objects.filter(ci=ci_limpio).exclude(pk=paciente_bloqueado.pk).exists():
        raise ValidationError({'ci': f"Ya existe otro paciente registrado con la C.I. '{ci_limpio}'."})

    paciente_bloqueado.nombres = nombres.strip() if nombres else ''
    paciente_bloqueado.primer_apellido = primer_apellido.strip() if primer_apellido else ''
    paciente_bloqueado.segundo_apellido = seg_limpio
    paciente_bloqueado.ci = ci_limpio
    paciente_bloqueado.fecha_nacimiento = fecha_nacimiento
    paciente_bloqueado.sexo = sexo
    paciente_bloqueado.celular = cel_limpio
    paciente_bloqueado.modificado_por = usuario

    paciente_bloqueado.full_clean()
    paciente_bloqueado.save()
    return paciente_bloqueado


@transaction.atomic
def eliminar_paciente(paciente, usuario=None) -> tuple[bool, str]:
    """
    Elimina físicamente un paciente ÚNICAMENTE si no tiene ninguna información clínica o transaccional.
    Si posee atenciones o registros históricos, cancela la eliminación y lanza ValidationError.
    """
    from .models import Paciente

    paciente_bloqueado = Paciente.objects.select_for_update().get(pk=paciente.pk)

    if paciente_bloqueado.atenciones.exists():
        raise ValidationError(
            f"El paciente '{paciente_bloqueado.nombre_completo}' tiene {paciente_bloqueado.total_atenciones} "
            f"atención(es) de vacunación registrada(s) y no puede ser eliminado permanentemente. "
            f"En su lugar, debe ser desactivado conservando su historial."
        )

    nombre = paciente_bloqueado.nombre_completo
    try:
        paciente_bloqueado.delete()
        return True, f"Paciente {nombre} eliminado permanentemente del sistema."
    except ProtectedError:
        raise ValidationError(
            f"No es posible eliminar al paciente '{nombre}' debido a registros protegidos asociados."
        )


@transaction.atomic
def desactivar_paciente(paciente, usuario=None):
    """
    Desactiva a un paciente (soft delete), excluyéndolo de nuevas atenciones y búsquedas operativas,
    pero conservando intacto todo su historial clínico previo.
    """
    from .models import Paciente

    paciente_bloqueado = Paciente.objects.select_for_update().get(pk=paciente.pk)
    paciente_bloqueado.activo = False
    paciente_bloqueado.desactivado_por = usuario
    paciente_bloqueado.desactivado_el = timezone.now()
    paciente_bloqueado.save(update_fields=['activo', 'desactivado_por', 'desactivado_el', 'updated_at'])
    if hasattr(paciente, 'activo'):
        paciente.activo = False
        paciente.desactivado_por = usuario
        paciente.desactivado_el = paciente_bloqueado.desactivado_el
    return paciente_bloqueado


@transaction.atomic
def reactivar_paciente(paciente, usuario=None):
    """
    Reactiva a un paciente inactivo, volviendo a permitir su búsqueda y atención operativa
    conservando su mismo identificador y registros históricos.
    """
    from .models import Paciente

    paciente_bloqueado = Paciente.objects.select_for_update().get(pk=paciente.pk)
    paciente_bloqueado.activo = True
    paciente_bloqueado.reactivado_por = usuario
    paciente_bloqueado.reactivado_el = timezone.now()
    paciente_bloqueado.save(update_fields=['activo', 'reactivado_por', 'reactivado_el', 'updated_at'])
    if hasattr(paciente, 'activo'):
        paciente.activo = True
        paciente.reactivado_por = usuario
        paciente.reactivado_el = paciente_bloqueado.reactivado_el
    return paciente_bloqueado
