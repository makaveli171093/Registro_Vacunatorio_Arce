import calendar
from dataclasses import dataclass
from datetime import date
from django.core.exceptions import ValidationError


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
        fecha_referencia = date.today()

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
