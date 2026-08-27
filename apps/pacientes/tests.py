from datetime import date
from django.test import TestCase
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from apps.pacientes.models import Paciente, SexoChoices
from apps.pacientes.services import calcular_edad_en, EdadPaciente


class PacienteModelTests(TestCase):
    def test_creacion_paciente_valido(self):
        """Un paciente con todos los campos válidos se crea correctamente."""
        paciente = Paciente.objects.create(
            ci="8765432",
            celular="77712345",
            nombres="Lucas",
            primer_apellido="Mamani",
            segundo_apellido="Quispe",
            fecha_nacimiento=date(2022, 5, 10),
            sexo=SexoChoices.MASCULINO
        )
        self.assertIsNotNone(paciente.id)
        self.assertEqual(paciente.ci, "8765432")
        self.assertEqual(paciente.nombre_completo, "Lucas Mamani Quispe")
        self.assertEqual(str(paciente), "Lucas Mamani Quispe [CI: 8765432]")

    def test_nombre_completo_sin_segundo_apellido(self):
        """El nombre completo omite limpiamente el segundo apellido cuando este no existe."""
        paciente = Paciente.objects.create(
            ci="1234567",
            nombres="Ana",
            primer_apellido="Flores",
            segundo_apellido=None,
            fecha_nacimiento=date(2023, 1, 15),
            sexo=SexoChoices.FEMENINO
        )
        self.assertEqual(paciente.nombre_completo, "Ana Flores")

    def test_pacientes_sin_ci_permitidos_multiples(self):
        """Es completamente válido registrar múltiples pacientes sin C.I. (guardados como None/NULL)."""
        p1 = Paciente.objects.create(
            ci=None,
            nombres="Bebé 1",
            primer_apellido="Gonzales",
            fecha_nacimiento=date(2024, 1, 1),
            sexo=SexoChoices.MASCULINO
        )
        p2 = Paciente.objects.create(
            ci="",
            nombres="Bebé 2",
            primer_apellido="Gonzales",
            fecha_nacimiento=date(2024, 2, 1),
            sexo=SexoChoices.FEMENINO
        )
        p3 = Paciente.objects.create(
            ci="   ",
            nombres="Bebé 3",
            primer_apellido="Rojas",
            fecha_nacimiento=date(2024, 3, 1),
            sexo=SexoChoices.MASCULINO
        )
        self.assertIsNone(p1.ci)
        self.assertIsNone(p2.ci)
        self.assertIsNone(p3.ci)
        self.assertEqual(Paciente.objects.filter(ci__isnull=True).count(), 3)

    def test_ci_duplicado_con_valor_real_es_rechazado(self):
        """Dos pacientes con el mismo C.I. real deben ser rechazados."""
        Paciente.objects.create(
            ci="5554443",
            nombres="Carlos",
            primer_apellido="Paredes",
            fecha_nacimiento=date(2010, 6, 20),
            sexo=SexoChoices.MASCULINO
        )
        with self.assertRaises((IntegrityError, ValidationError)):
            Paciente.objects.create(
                ci="5554443",
                nombres="Carlos Duplicado",
                primer_apellido="Paredes",
                fecha_nacimiento=date(2010, 6, 20),
                sexo=SexoChoices.MASCULINO
            )

    def test_ci_normalizacion_espacios(self):
        """El C.I. se limpia de espacios al guardarse."""
        paciente = Paciente.objects.create(
            ci="  9988776  ",
            nombres="Elena",
            primer_apellido="Vargas",
            fecha_nacimiento=date(2015, 8, 12),
            sexo=SexoChoices.FEMENINO
        )
        self.assertEqual(paciente.ci, "9988776")

    def test_celular_compartido_permitido(self):
        """Múltiples pacientes pueden compartir el mismo número de celular (ej. hermanos con el celular materno)."""
        p1 = Paciente.objects.create(
            ci="111111",
            celular="77777777",
            nombres="Hijo Mayor",
            primer_apellido="Torrez",
            fecha_nacimiento=date(2018, 4, 1),
            sexo=SexoChoices.MASCULINO
        )
        p2 = Paciente.objects.create(
            ci=None,
            celular="77777777",
            nombres="Hijo Menor",
            primer_apellido="Torrez",
            fecha_nacimiento=date(2023, 8, 15),
            sexo=SexoChoices.MASCULINO
        )
        self.assertEqual(p1.celular, "77777777")
        self.assertEqual(p2.celular, "77777777")
        self.assertEqual(Paciente.objects.filter(celular="77777777").count(), 2)

    def test_fecha_nacimiento_en_futuro_rechazada(self):
        """Una fecha de nacimiento en el futuro debe ser rechazada."""
        fecha_futura = date(date.today().year + 1, 1, 1)
        with self.assertRaises(ValidationError):
            Paciente.objects.create(
                nombres="Futuro",
                primer_apellido="Test",
                fecha_nacimiento=fecha_futura,
                sexo=SexoChoices.MASCULINO
            )


class CalculoEdadTests(TestCase):
    def test_edad_mismo_dia_nacimiento(self):
        """En el mismo día de nacimiento la edad es 0 años, 0 meses, 0 días."""
        nacimiento = date(2024, 5, 10)
        edad = calcular_edad_en(nacimiento, date(2024, 5, 10))
        self.assertEqual(edad.anios, 0)
        self.assertEqual(edad.meses, 0)
        self.assertEqual(edad.dias, 0)
        self.assertEqual(edad.total_dias, 0)
        self.assertEqual(edad.total_meses, 0)

    def test_edad_cumpleanos_cumplido_exacto(self):
        """Cumpleaños exacto cumplido."""
        nacimiento = date(2022, 3, 15)
        edad = calcular_edad_en(nacimiento, date(2026, 3, 15))
        self.assertEqual(edad.anios, 4)
        self.assertEqual(edad.meses, 0)
        self.assertEqual(edad.dias, 0)
        self.assertEqual(edad.total_meses, 48)

    def test_edad_dia_antes_del_cumpleanos(self):
        """Un día antes del cumpleaños los años aún no se incrementan."""
        nacimiento = date(2022, 3, 15)
        edad = calcular_edad_en(nacimiento, date(2026, 3, 14))
        self.assertEqual(edad.anios, 3)
        self.assertEqual(edad.meses, 11)
        self.assertEqual(edad.dias, 27)

    def test_edad_cambio_de_mes_y_anio(self):
        """Cálculo a través de cambios de año y meses intermedios."""
        nacimiento = date(2024, 3, 15)
        edad = calcular_edad_en(nacimiento, date(2026, 9, 20))
        self.assertEqual(edad.anios, 2)
        self.assertEqual(edad.meses, 6)
        self.assertEqual(edad.dias, 5)
        self.assertEqual(edad.total_meses, 30)

    def test_edad_nacido_en_ano_bisiesto_29_febrero(self):
        """Nacido el 29 de febrero de 2020 evaluado en año no bisiesto."""
        nacimiento = date(2020, 2, 29)
        # Evaluado el 28 de febrero de 2021 (no bisiesto): 0 años, 11 meses, 30 días
        edad_28_feb = calcular_edad_en(nacimiento, date(2021, 2, 28))
        self.assertEqual(edad_28_feb.anios, 0)
        self.assertEqual(edad_28_feb.meses, 11)

        # Evaluado el 1 de marzo de 2021: 1 año, 0 meses, 0 días cumplidos
        edad_1_mar = calcular_edad_en(nacimiento, date(2021, 3, 1))
        self.assertEqual(edad_1_mar.anios, 1)
        self.assertEqual(edad_1_mar.meses, 0)
        self.assertEqual(edad_1_mar.dias, 0)


    def test_fecha_referencia_anterior_al_nacimiento_lanza_error(self):
        """Consultar una fecha anterior al nacimiento debe lanzar ValidationError con mensaje claro."""
        nacimiento = date(2024, 5, 10)
        fecha_anterior = date(2023, 5, 10)
        with self.assertRaises(ValidationError):
            calcular_edad_en(nacimiento, fecha_anterior)

    def test_metodo_edad_en_del_modelo_paciente(self):
        """El método edad_en del modelo Paciente delega y retorna un objeto EdadPaciente."""
        paciente = Paciente.objects.create(
            nombres="Camila",
            primer_apellido="Soto",
            fecha_nacimiento=date(2023, 6, 1),
            sexo=SexoChoices.FEMENINO
        )
        edad = paciente.edad_en(date(2024, 7, 10))
        self.assertIsInstance(edad, EdadPaciente)
        self.assertEqual(edad.anios, 1)
        self.assertEqual(edad.meses, 1)
        self.assertEqual(edad.dias, 9)
        self.assertIn("1 año, 1 mes, 9 días", str(edad))
