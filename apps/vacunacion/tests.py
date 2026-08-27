from django.test import TestCase
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.db.models import ProtectedError
from apps.vacunacion.models import Vacuna, DosisVacuna, GrupoPoblacional


class VacunacionCatalogoTests(TestCase):
    def test_creacion_vacuna_y_normalizacion_codigo(self):
        """Una vacuna se crea correctamente y su código se normaliza a mayúsculas sin espacios."""
        vacuna = Vacuna.objects.create(
            codigo="  penta  ",
            nombre="  Vacuna Pentavalente  ",
            nombre_corto="Pentavalente",
            orden=1
        )
        self.assertEqual(vacuna.codigo, "PENTA")
        self.assertEqual(vacuna.nombre, "Vacuna Pentavalente")
        self.assertTrue(vacuna.activa)
        self.assertEqual(str(vacuna), "Vacuna Pentavalente (PENTA)")

    def test_codigo_vacuna_unico(self):
        """El código de la vacuna debe ser único a nivel de base de datos."""
        Vacuna.objects.create(codigo="BCG", nombre="Bacilo de Calmette-Guérin")
        with self.assertRaises((IntegrityError, ValidationError)):
            Vacuna.objects.create(codigo="BCG", nombre="Otra BCG Duplicada")

    def test_desactivacion_vacuna(self):
        """Una vacuna puede desactivarse para impedir su uso sin borrar registros."""
        vacuna = Vacuna.objects.create(codigo="ANTIGUA", nombre="Vacuna Antigua", activa=False)
        self.assertFalse(vacuna.activa)

    def test_creacion_dosis_para_vacuna(self):
        """Se pueden crear múltiples dosis asociadas a una vacuna con esquemas variados (1, 2, 3 o más dosis)."""
        vacuna = Vacuna.objects.create(codigo="PENTA", nombre="Vacuna Pentavalente")
        d1 = DosisVacuna.objects.create(vacuna=vacuna, codigo="1ra", nombre="1ra Dosis", orden=1)
        d2 = DosisVacuna.objects.create(vacuna=vacuna, codigo="2da", nombre="2da Dosis", orden=2)
        d3 = DosisVacuna.objects.create(vacuna=vacuna, codigo="3ra", nombre="3ra Dosis", orden=3)

        self.assertEqual(d1.codigo, "1RA")
        self.assertEqual(d2.codigo, "2DA")
        self.assertEqual(d3.codigo, "3RA")
        self.assertEqual(vacuna.dosis.count(), 3)
        self.assertEqual(str(d1), "Vacuna Pentavalente — 1ra Dosis")

    def test_misma_dosis_permitida_en_vacunas_distintas(self):
        """El mismo código de dosis (ej. 1RA) debe ser completamente válido en diferentes vacunas."""
        v_penta = Vacuna.objects.create(codigo="PENTA", nombre="Pentavalente")
        v_polio = Vacuna.objects.create(codigo="IPV", nombre="Polio Inactivada")

        d_penta_1 = DosisVacuna.objects.create(vacuna=v_penta, codigo="1RA", nombre="1ra Dosis")
        d_polio_1 = DosisVacuna.objects.create(vacuna=v_polio, codigo="1RA", nombre="1ra Dosis")

        self.assertIsNotNone(d_penta_1.id)
        self.assertIsNotNone(d_polio_1.id)

    def test_dosis_duplicada_en_misma_vacuna_rechazada(self):
        """No se puede registrar dos veces el mismo código de dosis para la misma vacuna."""
        vacuna = Vacuna.objects.create(codigo="SARAMPION", nombre="Vacuna Sarampión")
        DosisVacuna.objects.create(vacuna=vacuna, codigo="UNICA", nombre="Dosis Única")

        with self.assertRaises((IntegrityError, ValidationError)):
            DosisVacuna.objects.create(vacuna=vacuna, codigo="UNICA", nombre="Otra Dosis Única")

    def test_proteccion_borrado_vacuna_con_dosis(self):
        """Una vacuna con dosis asociadas no puede ser eliminada físicamente (PROTECT)."""
        vacuna = Vacuna.objects.create(codigo="FIEBRE_AMARILLA", nombre="Fiebre Amarilla")
        DosisVacuna.objects.create(vacuna=vacuna, codigo="UNICA", nombre="Dosis Única")

        with self.assertRaises(ProtectedError):
            vacuna.delete()


class GrupoPoblacionalTests(TestCase):
    def test_creacion_grupo_poblacional_valido(self):
        """Un grupo poblacional se crea y normaliza correctamente."""
        grupo = GrupoPoblacional.objects.create(
            codigo="  menor_1  ",
            nombre="Menores de 1 año",
            edad_minima_meses=0,
            edad_maxima_meses=11,
            orden=1
        )
        self.assertEqual(grupo.codigo, "MENOR_1")
        self.assertEqual(grupo.nombre, "Menores de 1 año")
        self.assertTrue(grupo.activo)
        self.assertEqual(str(grupo), "Menores de 1 año (MENOR_1)")

    def test_grupo_poblacional_sin_criterio_de_edad(self):
        """Un grupo poblacional puede no tener límites de edad (ej. condición laboral o especial)."""
        grupo = GrupoPoblacional.objects.create(
            codigo="PERSONAL_SALUD",
            nombre="Trabajadores del sector salud",
            edad_minima_meses=None,
            edad_maxima_meses=None
        )
        self.assertIsNone(grupo.edad_minima_meses)
        self.assertIsNone(grupo.edad_maxima_meses)

    def test_codigo_grupo_poblacional_unico(self):
        """El código del grupo poblacional debe ser único."""
        GrupoPoblacional.objects.create(codigo="MAYOR_60", nombre="Mayores de 60 años")
        with self.assertRaises((IntegrityError, ValidationError)):
            GrupoPoblacional.objects.create(codigo="MAYOR_60", nombre="Otro Adultos Mayores")

    def test_validacion_rango_edad_grupo_poblacional(self):
        """La edad máxima no puede ser menor a la edad mínima."""
        with self.assertRaises(ValidationError):
            GrupoPoblacional.objects.create(
                codigo="INVALIDO",
                nombre="Grupo Inválido",
                edad_minima_meses=24,
                edad_maxima_meses=12
            )
