import json
from datetime import date, timedelta
from unittest.mock import patch
from django.utils import timezone
from django.test import TestCase, Client
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models import ProtectedError
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.urls import reverse

from apps.pacientes.models import Paciente, SexoChoices
from apps.vacunacion.models import (
    Intervencion,
    TipoIntervencion,
    DosisIntervencion,
    GrupoPoblacional,
    GrupoPoblacionalVersion,
    EsquemaProgramatico,
    AtencionVacunacion,
    AplicacionIntervencion
)
from apps.vacunacion.validators import (
    validar_intervalo_vigencia,
    validar_rango_edades,
    validar_contencion_temporal_esquema,
    validar_solapamiento_versiones_grupo,
    validar_solapamiento_esquemas,
    validar_fecha_atencion,
    validar_rango_etario_paciente,
    validar_consistencia_esquema_dosis,
    validar_vigencia_esquema_para_fecha,
    _intervalos_se_solapan
)
from apps.vacunacion.services import (
    crear_grupo_poblacional,
    crear_version_grupo_poblacional,
    cerrar_vigencia_version_grupo,
    crear_nueva_version_grupo_y_cerrar_anterior,
    crear_intervencion,
    crear_dosis_intervencion,
    crear_esquema_programatico,
    cerrar_vigencia_esquema,
    crear_nuevo_esquema_y_cerrar_anterior,
    cargar_catalogo_programatico_inicial,
    validar_archivo_catalogo,
    registrar_atencion_vacunacion
)
from apps.vacunacion.selectors import (
    obtener_versiones_grupo_disponibles_para_registro,
    obtener_versiones_grupo_historicas_en,
    obtener_version_grupo_disponible_para_registro,
    obtener_version_grupo_historica,
    obtener_esquemas_disponibles_para_registro,
    obtener_esquemas_historicos_en,
    calcular_estado_vigencia,
    obtener_esquemas_vigentes_en,
    obtener_versiones_grupo_vigentes_en,
    obtener_atencion_paciente_fecha,
    obtener_atenciones_del_dia,
    obtener_aplicaciones_atencion,
    obtener_catalogo_disponible_para_paciente,
    obtener_proxima_fecha_vigencia
)
from apps.auditoria.models import RegistroAuditoriaConfiguracion, AccionAuditoria

User = get_user_model()


# ==============================================================================
# 1. PRUEBAS DE CATÁLOGO: INTERVENCIONES Y DOSIS
# ==============================================================================

class IntervencionCatalogoTests(TestCase):
    def test_creacion_intervencion_vacuna(self):
        """Una intervención tipo VACUNA se crea y normaliza correctamente."""
        intervencion = Intervencion.objects.create(
            codigo="  penta  ",
            nombre="  Vacuna Pentavalente  ",
            nombre_corto="Pentavalente",
            tipo=TipoIntervencion.VACUNA,
            orden=1
        )
        self.assertEqual(intervencion.codigo, "PENTA")
        self.assertEqual(intervencion.nombre, "Vacuna Pentavalente")
        self.assertEqual(intervencion.tipo, TipoIntervencion.VACUNA)
        self.assertTrue(intervencion.activa)
        self.assertEqual(str(intervencion), "Vacuna Pentavalente (PENTA)")

    def test_creacion_intervencion_suplemento(self):
        """Una intervención tipo SUPLEMENTO se crea correctamente (ej. Vitamina A)."""
        suplemento = Intervencion.objects.create(
            codigo="VIT_A",
            nombre="Vitamina A",
            nombre_corto="Vit A",
            tipo=TipoIntervencion.SUPLEMENTO,
            orden=10
        )
        self.assertEqual(suplemento.codigo, "VIT_A")
        self.assertEqual(suplemento.tipo, TipoIntervencion.SUPLEMENTO)
        self.assertEqual(str(suplemento), "Vitamina A (VIT_A)")

    def test_codigo_intervencion_unico(self):
        """El código de la intervención debe ser único en la base de datos."""
        Intervencion.objects.create(codigo="BCG", nombre="Bacilo de Calmette-Guérin")
        with self.assertRaises((IntegrityError, ValidationError)):
            Intervencion.objects.create(codigo="BCG", nombre="Otra BCG Duplicada")

    def test_desactivacion_intervencion(self):
        """Una intervención puede desactivarse para impedir nuevos registros sin borrar historial."""
        intervencion = Intervencion.objects.create(codigo="ANTIGUA", nombre="Intervención Antigua", activa=False)
        self.assertFalse(intervencion.activa)


class DosisIntervencionTests(TestCase):
    def test_creacion_dosis_multiples_para_intervencion(self):
        """Se pueden asociar múltiples dosis con codificación flexible a una intervención."""
        penta = Intervencion.objects.create(codigo="PENTA", nombre="Pentavalente", tipo=TipoIntervencion.VACUNA)
        d1 = DosisIntervencion.objects.create(intervencion=penta, codigo="1ra", nombre="1ra Dosis", orden=1)
        d2 = DosisIntervencion.objects.create(intervencion=penta, codigo="2da", nombre="2da Dosis", orden=2)
        d3 = DosisIntervencion.objects.create(intervencion=penta, codigo="3ra", nombre="3ra Dosis", orden=3)

        self.assertEqual(d1.codigo, "1RA")
        self.assertEqual(d2.codigo, "2DA")
        self.assertEqual(d3.codigo, "3RA")
        self.assertEqual(penta.dosis.count(), 3)
        self.assertEqual(str(d1), "Pentavalente — 1ra Dosis")

    def test_creacion_dosis_para_suplemento(self):
        """Un suplemento puede tener dosis en unidades internacionales (UI)."""
        vit_a = Intervencion.objects.create(codigo="VIT_A", nombre="Vitamina A", tipo=TipoIntervencion.SUPLEMENTO)
        d100k = DosisIntervencion.objects.create(intervencion=vit_a, codigo="100000_UI", nombre="100.000 UI", orden=1)
        d200k = DosisIntervencion.objects.create(intervencion=vit_a, codigo="200000_UI", nombre="200.000 UI", orden=2)

        self.assertEqual(d100k.codigo, "100000_UI")
        self.assertEqual(d200k.codigo, "200000_UI")
        self.assertEqual(vit_a.dosis.count(), 2)

    def test_misma_dosis_permitida_en_intervenciones_distintas(self):
        """El mismo código de dosis (ej. 1RA) puede ser usado en diferentes intervenciones."""
        v_penta = Intervencion.objects.create(codigo="PENTA", nombre="Pentavalente")
        v_polio = Intervencion.objects.create(codigo="IPV", nombre="Polio Inactivada")

        d_penta_1 = DosisIntervencion.objects.create(intervencion=v_penta, codigo="1RA", nombre="1ra Dosis")
        d_polio_1 = DosisIntervencion.objects.create(intervencion=v_polio, codigo="1RA", nombre="1ra Dosis")

        self.assertIsNotNone(d_penta_1.id)
        self.assertIsNotNone(d_polio_1.id)

    def test_dosis_duplicada_en_misma_intervencion_rechazada(self):
        """No se puede registrar dos veces el mismo código de dosis en la misma intervención."""
        intervencion = Intervencion.objects.create(codigo="SARAMPION", nombre="Sarampión")
        DosisIntervencion.objects.create(intervencion=intervencion, codigo="UNICA", nombre="Dosis Única")

        with self.assertRaises((IntegrityError, ValidationError)):
            DosisIntervencion.objects.create(intervencion=intervencion, codigo="UNICA", nombre="Otra Dosis Única")

    def test_proteccion_borrado_intervencion_con_dosis(self):
        """Una intervención con dosis asociadas no puede ser eliminada físicamente (PROTECT)."""
        intervencion = Intervencion.objects.create(codigo="FIEBRE_AMARILLA", nombre="Fiebre Amarilla")
        DosisIntervencion.objects.create(intervencion=intervencion, codigo="UNICA", nombre="Dosis Única")

        with self.assertRaises(ProtectedError):
            intervencion.delete()


# ==============================================================================
# 2. PRUEBAS DE GRUPOS POBLACIONALES Y VERSIONES
# ==============================================================================

class GrupoPoblacionalYVersionTests(TestCase):
    def setUp(self):
        self.grupo_menor_1 = GrupoPoblacional.objects.create(
            codigo="MENOR_1",
            nombre="Menores de 1 año",
            orden=1
        )

    def test_creacion_grupo_poblacional_valido(self):
        """Un grupo poblacional mantiene su código público estable."""
        self.assertEqual(self.grupo_menor_1.codigo, "MENOR_1")
        self.assertEqual(self.grupo_menor_1.nombre, "Menores de 1 año")
        self.assertTrue(self.grupo_menor_1.activo)

    def test_creacion_version_normativa_valida(self):
        """Una versión normativa define rango etario y vigencia explícita."""
        version = GrupoPoblacionalVersion.objects.create(
            grupo_poblacional=self.grupo_menor_1,
            nombre_version="Norma PAI 2026",
            edad_minima_meses=0,
            edad_maxima_meses=11,
            vigente_desde=date(2026, 1, 1),
            vigente_hasta=None
        )
        self.assertEqual(version.rango_edad_str, "0 a 11 meses")
        self.assertEqual(version.estado_vigencia, "VIGENTE")
        self.assertEqual(self.grupo_menor_1.version_vigente_en(date(2026, 6, 1)), version)

    def test_validacion_edad_maxima_menor_que_minima_rechazada(self):
        """La edad máxima no puede ser menor a la edad mínima en la versión."""
        with self.assertRaises(ValidationError):
            GrupoPoblacionalVersion.objects.create(
                grupo_poblacional=self.grupo_menor_1,
                edad_minima_meses=24,
                edad_maxima_meses=12,
                vigente_desde=date(2026, 1, 1)
            )

    def test_validacion_vigencia_hasta_menor_que_desde_rechazada(self):
        """La fecha vigente_hasta no puede ser anterior a vigente_desde."""
        with self.assertRaises(ValidationError):
            GrupoPoblacionalVersion.objects.create(
                grupo_poblacional=self.grupo_menor_1,
                edad_minima_meses=0,
                edad_maxima_meses=11,
                vigente_desde=date(2026, 6, 1),
                vigente_hasta=date(2026, 1, 1)
            )

    def test_solapamiento_versiones_mismo_grupo_rechazado(self):
        """Dos versiones del mismo grupo no pueden solaparse en el tiempo."""
        crear_version_grupo_poblacional(
            grupo=self.grupo_menor_1,
            vigente_desde=date(2026, 1, 1),
            vigente_hasta=date(2026, 12, 31),
            nombre_version="Versión 2026"
        )
        # Intento de crear versión con solapamiento (junio 2026 a junio 2027)
        with self.assertRaises(ValidationError):
            crear_version_grupo_poblacional(
                grupo=self.grupo_menor_1,
                vigente_desde=date(2026, 6, 1),
                vigente_hasta=date(2027, 6, 30),
                nombre_version="Versión Solapada"
            )

    def test_versiones_consecutivas_disjuntas_permitidas(self):
        """Versiones consecutivas sin solapamiento son permitidas y versionadas limpiamente."""
        v1 = crear_version_grupo_poblacional(
            grupo=self.grupo_menor_1,
            vigente_desde=date(2026, 1, 1),
            vigente_hasta=date(2026, 12, 31),
            edad_minima_meses=0,
            edad_maxima_meses=11,
            nombre_version="Versión 2026"
        )
        v2 = crear_version_grupo_poblacional(
            grupo=self.grupo_menor_1,
            vigente_desde=date(2027, 1, 1),
            vigente_hasta=None,
            edad_minima_meses=0,
            edad_maxima_meses=10,
            nombre_version="Versión 2027"
        )
        self.assertEqual(self.grupo_menor_1.version_vigente_en(date(2026, 6, 15)), v1)
        self.assertEqual(self.grupo_menor_1.version_vigente_en(date(2027, 3, 1)), v2)
        self.assertIsNone(self.grupo_menor_1.version_vigente_en(date(2025, 12, 31)))

    def test_servicio_crear_nueva_version_y_cerrar_anterior_atomico(self):
        """El servicio cierra la versión previa un día antes y abre la nueva atómicamente."""
        v_anterior = crear_version_grupo_poblacional(
            grupo=self.grupo_menor_1,
            vigente_desde=date(2026, 1, 1),
            vigente_hasta=None,
            edad_minima_meses=0,
            edad_maxima_meses=11,
            nombre_version="Versión Inicial"
        )

        v_nueva = crear_nueva_version_grupo_y_cerrar_anterior(
            version_anterior=v_anterior,
            nueva_fecha_inicio=date(2027, 1, 1),
            edad_minima_meses=0,
            edad_maxima_meses=10,
            nombre_version="Versión Ajustada 2027"
        )

        v_anterior.refresh_from_db()
        self.assertEqual(v_anterior.vigente_hasta, date(2026, 12, 31))
        self.assertEqual(v_nueva.vigente_desde, date(2027, 1, 1))
        self.assertIsNone(v_nueva.vigente_hasta)
        self.assertEqual(v_nueva.edad_maxima_meses, 10)
        self.assertEqual(v_anterior.edad_maxima_meses, 11)


# ==============================================================================
# 3. PRUEBAS DE ESQUEMA PROGRAMÁTICO
# ==============================================================================

class EsquemaProgramaticoTests(TestCase):
    def setUp(self):
        self.grupo = GrupoPoblacional.objects.create(codigo="MENOR_1", nombre="Menores de 1 año", orden=1)
        self.version_2026 = GrupoPoblacionalVersion.objects.create(
            grupo_poblacional=self.grupo,
            nombre_version="Norma 2026",
            vigente_desde=date(2026, 1, 1),
            vigente_hasta=date(2026, 12, 31),
            edad_minima_meses=0,
            edad_maxima_meses=11
        )
        self.version_2027 = GrupoPoblacionalVersion.objects.create(
            grupo_poblacional=self.grupo,
            nombre_version="Norma 2027",
            vigente_desde=date(2027, 1, 1),
            vigente_hasta=None,
            edad_minima_meses=0,
            edad_maxima_meses=10
        )
        self.penta = Intervencion.objects.create(codigo="PENTA", nombre="Pentavalente", tipo=TipoIntervencion.VACUNA)
        self.penta_1ra = DosisIntervencion.objects.create(intervencion=self.penta, codigo="1RA", nombre="1ra Dosis", orden=1)
        self.penta_2da = DosisIntervencion.objects.create(intervencion=self.penta, codigo="2DA", nombre="2da Dosis", orden=2)

    def test_creacion_esquema_programatico_valido(self):
        """Un esquema vincula Versión de Grupo y Dosis con vigencia temporal contenida."""
        esquema = EsquemaProgramatico.objects.create(
            grupo_version=self.version_2026,
            dosis=self.penta_1ra,
            orden=1,
            vigente_desde=date(2026, 1, 1),
            vigente_hasta=date(2026, 12, 31)
        )
        self.assertEqual(esquema.grupo_poblacional, self.grupo)
        self.assertEqual(esquema.intervencion, self.penta)
        self.assertEqual(esquema.dosis, self.penta_1ra)
        self.assertEqual(str(esquema), "Menores de 1 año ➔ Pentavalente (1ra Dosis) [Desde 2026-01-01]")

    def test_consulta_esquemas_operativos_en_fecha(self):
        """EsquemaProgramaticoQuerySet.operativos_en(fecha) resuelve la vigencia histórica exacta."""
        e2026 = EsquemaProgramatico.objects.create(
            grupo_version=self.version_2026,
            dosis=self.penta_1ra,
            orden=1,
            vigente_desde=date(2026, 1, 1),
            vigente_hasta=date(2026, 12, 31)
        )
        e2027 = EsquemaProgramatico.objects.create(
            grupo_version=self.version_2027,
            dosis=self.penta_1ra,
            orden=1,
            vigente_desde=date(2027, 1, 1),
            vigente_hasta=None
        )

        vigentes_2026 = list(EsquemaProgramatico.objects.operativos_en(date(2026, 6, 15)))
        self.assertIn(e2026, vigentes_2026)
        self.assertNotIn(e2027, vigentes_2026)

        vigentes_2027 = list(EsquemaProgramatico.objects.operativos_en(date(2027, 5, 20)))
        self.assertIn(e2027, vigentes_2027)
        self.assertNotIn(e2026, vigentes_2027)

        # Fecha anterior al inicio de todo esquema
        vigentes_2025 = list(EsquemaProgramatico.objects.operativos_en(date(2025, 12, 31)))
        self.assertEqual(len(vigentes_2025), 0)

    def test_solapamiento_de_esquemas_rechazado(self):
        """No se permite crear esquemas solapados para la misma combinación grupo + dosis."""
        crear_esquema_programatico(
            grupo_version=self.version_2026,
            dosis=self.penta_1ra,
            vigente_desde=date(2026, 1, 1),
            vigente_hasta=date(2026, 12, 31)
        )

        with self.assertRaises(ValidationError):
            crear_esquema_programatico(
                grupo_version=self.version_2026,
                dosis=self.penta_1ra,
                vigente_desde=date(2026, 6, 1),
                vigente_hasta=date(2026, 12, 31)
            )

    def test_servicio_crear_nuevo_esquema_y_cerrar_anterior(self):
        """El servicio cierra el esquema previo un día antes y abre el nuevo atómicamente."""
        grupo_trans = GrupoPoblacional.objects.create(codigo="GRUPO_TRANSICION", nombre="Grupo Transición")
        version_inicial = GrupoPoblacionalVersion.objects.create(
            grupo_poblacional=grupo_trans,
            nombre_version="Versión Inicial Abierta",
            vigente_desde=date(2026, 1, 1),
            vigente_hasta=None
        )
        version_segunda = GrupoPoblacionalVersion.objects.create(
            grupo_poblacional=grupo_trans,
            nombre_version="Versión Siguiente Abierta",
            vigente_desde=date(2027, 1, 1),
            vigente_hasta=None
        )

        e1 = crear_esquema_programatico(
            grupo_version=version_inicial,
            dosis=self.penta_1ra,
            vigente_desde=date(2026, 1, 1),
            vigente_hasta=None
        )

        e2 = crear_nuevo_esquema_y_cerrar_anterior(
            esquema_anterior=e1,
            nueva_fecha_inicio=date(2027, 1, 1),
            nuevo_grupo_version=version_segunda
        )

        e1.refresh_from_db()
        self.assertEqual(e1.vigente_hasta, date(2026, 12, 31))
        self.assertEqual(e2.vigente_desde, date(2027, 1, 1))
        self.assertIsNone(e2.vigente_hasta)

    def test_proteccion_borrado_version_grupo_con_esquema(self):
        """Una versión de grupo con esquemas asignados no puede eliminarse físicamente (PROTECT)."""
        EsquemaProgramatico.objects.create(
            grupo_version=self.version_2026,
            dosis=self.penta_1ra,
            vigente_desde=date(2026, 1, 1),
            vigente_hasta=date(2026, 12, 31)
        )
        with self.assertRaises(ProtectedError):
            self.version_2026.delete()


# ==============================================================================
# 4. PRUEBAS DE CONTENCIÓN TEMPORAL ESQUEMA <-> GRUPO VERSION
# ==============================================================================

class ContencionTemporalEsquemaTests(TestCase):
    def setUp(self):
        self.grupo = GrupoPoblacional.objects.create(codigo="GRUPO_CONTENCION", nombre="Grupo Contención")
        self.intervencion = Intervencion.objects.create(codigo="VAC_CONTENCION", nombre="Vacuna Contención")
        self.dosis = DosisIntervencion.objects.create(intervencion=self.intervencion, codigo="1RA", nombre="1ra Dosis")

        # Versión acotada: 01/01/2026 a 31/12/2026
        self.version_cerrada = GrupoPoblacionalVersion.objects.create(
            grupo_poblacional=self.grupo,
            vigente_desde=date(2026, 1, 1),
            vigente_hasta=date(2026, 12, 31)
        )

        # Versión abierta: 01/01/2027 a NULL
        self.grupo_abierto = GrupoPoblacional.objects.create(codigo="GRUPO_ABIERTO", nombre="Grupo Abierto")
        self.version_abierta = GrupoPoblacionalVersion.objects.create(
            grupo_poblacional=self.grupo_abierto,
            vigente_desde=date(2027, 1, 1),
            vigente_hasta=None
        )

    def test_esquema_comienza_antes_que_grupo_rechazado(self):
        """Un esquema con fecha de inicio anterior a la versión del grupo debe ser rechazado."""
        with self.assertRaises(ValidationError):
            crear_esquema_programatico(
                grupo_version=self.version_cerrada,
                dosis=self.dosis,
                vigente_desde=date(2025, 12, 1),
                vigente_hasta=date(2026, 12, 31)
            )

    def test_esquema_termina_despues_de_grupo_rechazado(self):
        """Un esquema con fecha de fin posterior al fin de la versión de grupo debe ser rechazado."""
        with self.assertRaises(ValidationError):
            crear_esquema_programatico(
                grupo_version=self.version_cerrada,
                dosis=self.dosis,
                vigente_desde=date(2026, 1, 1),
                vigente_hasta=date(2027, 1, 31)
            )

    def test_esquema_abierto_dentro_de_grupo_cerrado_rechazado(self):
        """Un esquema con vigencia abierta (NULL) no puede pertenecer a un grupo con fecha fin definida."""
        with self.assertRaises(ValidationError):
            crear_esquema_programatico(
                grupo_version=self.version_cerrada,
                dosis=self.dosis,
                vigente_desde=date(2026, 1, 1),
                vigente_hasta=None
            )

    def test_esquema_completamente_contenido_permitido(self):
        """Un esquema con fechas estrictamente contenidas dentro del grupo es permitido."""
        esquema = crear_esquema_programatico(
            grupo_version=self.version_cerrada,
            dosis=self.dosis,
            vigente_desde=date(2026, 3, 1),
            vigente_hasta=date(2026, 10, 31)
        )
        self.assertIsNotNone(esquema.id)
        self.assertEqual(esquema.vigente_desde, date(2026, 3, 1))
        self.assertEqual(esquema.vigente_hasta, date(2026, 10, 31))

    def test_esquema_y_grupo_ambos_abiertos_permitido(self):
        """Un esquema abierto dentro de una versión de grupo abierta es permitido."""
        esquema = crear_esquema_programatico(
            grupo_version=self.version_abierta,
            dosis=self.dosis,
            vigente_desde=date(2027, 1, 1),
            vigente_hasta=None
        )
        self.assertIsNotNone(esquema.id)
        self.assertIsNone(esquema.vigente_hasta)

    def test_esquema_cerrado_dentro_de_grupo_abierto_permitido(self):
        """Un esquema con fecha fin acotada dentro de un grupo con vigencia abierta es permitido."""
        esquema = crear_esquema_programatico(
            grupo_version=self.version_abierta,
            dosis=self.dosis,
            vigente_desde=date(2027, 1, 1),
            vigente_hasta=date(2027, 12, 31)
        )
        self.assertIsNotNone(esquema.id)
        self.assertEqual(esquema.vigente_hasta, date(2027, 12, 31))

    def test_validacion_contencion_en_model_clean_directo(self):
        """El método clean() de EsquemaProgramatico rechaza inconsistencias incluso fuera del servicio."""
        esquema_invalido = EsquemaProgramatico(
            grupo_version=self.version_cerrada,
            dosis=self.dosis,
            vigente_desde=date(2026, 1, 1),
            vigente_hasta=None  # Inválido en versión acotada
        )
        with self.assertRaises(ValidationError):
            esquema_invalido.full_clean()


# ==============================================================================
# 5. PRUEBAS DE LÍMITES INCLUSIVOS Y CASOS BORDE
# ==============================================================================

class LimitesInclusivosTests(TestCase):
    def setUp(self):
        self.grupo = GrupoPoblacional.objects.create(codigo="GRUPO_LIMITES", nombre="Grupo Límites")
        self.intervencion = Intervencion.objects.create(codigo="VAC_LIMITES", nombre="Vacuna Límites")
        self.d1 = DosisIntervencion.objects.create(intervencion=self.intervencion, codigo="1RA", nombre="1ra Dosis")
        self.d2 = DosisIntervencion.objects.create(intervencion=self.intervencion, codigo="2DA", nombre="2da Dosis")

        self.version_2026 = GrupoPoblacionalVersion.objects.create(
            grupo_poblacional=self.grupo,
            vigente_desde=date(2026, 1, 1),
            vigente_hasta=date(2026, 12, 31)
        )

    def test_esquema_empieza_mismo_dia_que_grupo_valido(self):
        """El esquema puede comenzar exactamente el mismo día que su versión de grupo."""
        esquema = crear_esquema_programatico(
            grupo_version=self.version_2026,
            dosis=self.d1,
            vigente_desde=date(2026, 1, 1),
            vigente_hasta=date(2026, 6, 30)
        )
        self.assertEqual(esquema.vigente_desde, self.version_2026.vigente_desde)

    def test_esquema_termina_mismo_dia_que_grupo_valido(self):
        """El esquema puede terminar exactamente el mismo día que su versión de grupo."""
        esquema = crear_esquema_programatico(
            grupo_version=self.version_2026,
            dosis=self.d1,
            vigente_desde=date(2026, 7, 1),
            vigente_hasta=date(2026, 12, 31)
        )
        self.assertEqual(esquema.vigente_hasta, self.version_2026.vigente_hasta)

    def test_nueva_version_empieza_al_dia_siguiente_sin_solapamiento(self):
        """Una versión siguiente puede iniciar al día siguiente del fin de la anterior sin conflicto."""
        v2027 = crear_version_grupo_poblacional(
            grupo=self.grupo,
            vigente_desde=date(2027, 1, 1),
            vigente_hasta=None
        )
        self.assertIsNotNone(v2027.id)

    def test_consulta_en_fechas_limite_inclusivas(self):
        """Las consultas operativas e históricas incluyen el primer y el último día del intervalo."""
        esquema = crear_esquema_programatico(
            grupo_version=self.version_2026,
            dosis=self.d1,
            vigente_desde=date(2026, 1, 1),
            vigente_hasta=date(2026, 12, 31)
        )

        # Límite inferior exacto (01/01/2026)
        qs_inicio = obtener_esquemas_disponibles_para_registro(fecha=date(2026, 1, 1), grupo=self.grupo)
        self.assertIn(esquema, qs_inicio)

        # Límite superior exacto (31/12/2026)
        qs_fin = obtener_esquemas_disponibles_para_registro(fecha=date(2026, 12, 31), grupo=self.grupo)
        self.assertIn(esquema, qs_fin)

        # Un día antes (31/12/2025) -> Fuera
        qs_antes = obtener_esquemas_disponibles_para_registro(fecha=date(2025, 12, 31), grupo=self.grupo)
        self.assertNotIn(esquema, qs_antes)

        # Un día después (01/01/2027) -> Fuera
        qs_despues = obtener_esquemas_disponibles_para_registro(fecha=date(2027, 1, 1), grupo=self.grupo)
        self.assertNotIn(esquema, qs_despues)


# ==============================================================================
# 6. PRUEBAS DE CIERRE EN CASCADA Y AUDITORÍA
# ==============================================================================

class CierreVersionGrupoIntegridadTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='admin_cierre', email='admin@salud.bo', password='password123')
        self.grupo = GrupoPoblacional.objects.create(codigo="GRUPO_CIERRE", nombre="Grupo Cierre")
        self.version = GrupoPoblacionalVersion.objects.create(
            grupo_poblacional=self.grupo,
            vigente_desde=date(2026, 1, 1),
            vigente_hasta=None
        )
        self.vacuna = Intervencion.objects.create(codigo="VAC_CIERRE", nombre="Vacuna Cierre")
        self.dosis_1 = DosisIntervencion.objects.create(intervencion=self.vacuna, codigo="1RA", nombre="1ra Dosis")
        self.dosis_2 = DosisIntervencion.objects.create(intervencion=self.vacuna, codigo="2DA", nombre="2da Dosis")

    def test_cerrar_version_grupo_cierra_esquemas_asociados_en_cascada(self):
        """Al cerrar una versión de grupo en fecha F, todos los esquemas abiertos se cierran en F."""
        e1 = crear_esquema_programatico(
            grupo_version=self.version,
            dosis=self.dosis_1,
            vigente_desde=date(2026, 1, 1),
            vigente_hasta=None,
            usuario=self.user
        )
        e2 = crear_esquema_programatico(
            grupo_version=self.version,
            dosis=self.dosis_2,
            vigente_desde=date(2026, 3, 1),
            vigente_hasta=None,
            usuario=self.user
        )

        fecha_cierre = date(2026, 12, 31)
        cerrar_vigencia_version_grupo(self.version, fecha_cierre, usuario=self.user)

        self.version.refresh_from_db()
        e1.refresh_from_db()
        e2.refresh_from_db()

        self.assertEqual(self.version.vigente_hasta, fecha_cierre)
        self.assertEqual(e1.vigente_hasta, fecha_cierre)
        self.assertEqual(e2.vigente_hasta, fecha_cierre)

    def test_cerrar_version_grupo_no_deja_esquemas_abiertos_fuera_de_vigencia(self):
        """Ningún esquema queda abierto o con fecha fin posterior al cierre de la versión."""
        e_acotado_posterior = crear_esquema_programatico(
            grupo_version=self.version,
            dosis=self.dosis_1,
            vigente_desde=date(2026, 1, 1),
            vigente_hasta=date(2028, 12, 31),
            usuario=self.user
        )

        fecha_cierre = date(2026, 6, 30)
        cerrar_vigencia_version_grupo(self.version, fecha_cierre, usuario=self.user)

        e_acotado_posterior.refresh_from_db()
        self.assertEqual(e_acotado_posterior.vigente_hasta, fecha_cierre)

    def test_cerrar_version_grupo_operacion_atomica_y_auditoria_completa(self):
        """La operación de cierre registra auditoría para la versión y cada esquema ajustado."""
        e1 = crear_esquema_programatico(
            grupo_version=self.version,
            dosis=self.dosis_1,
            vigente_desde=date(2026, 1, 1),
            vigente_hasta=None,
            usuario=self.user
        )

        fecha_cierre = date(2026, 12, 31)
        cerrar_vigencia_version_grupo(self.version, fecha_cierre, usuario=self.user)

        # Auditoría de la versión
        audit_version = RegistroAuditoriaConfiguracion.objects.filter(
            entidad="GrupoPoblacionalVersion",
            accion=AccionAuditoria.CERRAR_VIGENCIA
        ).first()
        self.assertIsNotNone(audit_version)
        self.assertEqual(audit_version.datos_nuevos["vigente_hasta"], str(fecha_cierre))

        # Auditoría del esquema cerrado en cascada
        audit_esquema = RegistroAuditoriaConfiguracion.objects.filter(
            entidad="EsquemaProgramatico",
            accion=AccionAuditoria.CERRAR_VIGENCIA
        ).first()
        self.assertIsNotNone(audit_esquema)
        self.assertEqual(audit_esquema.datos_nuevos["vigente_hasta"], str(fecha_cierre))

    def test_cerrar_version_grupo_con_esquema_futuro_rechaza_y_revierte(self):
        """Si un esquema inicia después de la fecha de cierre, se rechaza y no se modifica nada."""
        # Creamos versión temporal con fecha inicio 2026-01-01
        # y un esquema que inicia el 2027-01-01
        e_futuro = crear_esquema_programatico(
            grupo_version=self.version,
            dosis=self.dosis_1,
            vigente_desde=date(2027, 1, 1),
            vigente_hasta=None,
            usuario=self.user
        )

        # Intento de cerrar la versión en 2026-12-31 (antes del inicio del esquema e_futuro)
        with self.assertRaises(ValidationError):
            cerrar_vigencia_version_grupo(self.version, date(2026, 12, 31), usuario=self.user)

        self.version.refresh_from_db()
        e_futuro.refresh_from_db()
        # Ambos permanecen intactos
        self.assertIsNone(self.version.vigente_hasta)
        self.assertIsNone(e_futuro.vigente_hasta)


# ==============================================================================
# 7. PRUEBAS DE ACTIVO VS HISTÓRICO (CAPTURA ACTUAL VS RECONSTRUCCIÓN)
# ==============================================================================

class ActivoVsHistoricoTests(TestCase):
    def setUp(self):
        self.grupo = GrupoPoblacional.objects.create(codigo="GRUPO_HIST", nombre="Grupo Histórico", activo=True)
        self.version = GrupoPoblacionalVersion.objects.create(
            grupo_poblacional=self.grupo,
            vigente_desde=date(2026, 1, 1),
            vigente_hasta=date(2026, 12, 31),
            activo=True
        )
        self.intervencion = Intervencion.objects.create(codigo="VAC_HIST", nombre="Vacuna Histórica", activa=True)
        self.dosis = DosisIntervencion.objects.create(intervencion=self.intervencion, codigo="1RA", nombre="1ra Dosis", activa=True)
        self.esquema = EsquemaProgramatico.objects.create(
            grupo_version=self.version,
            dosis=self.dosis,
            vigente_desde=date(2026, 1, 1),
            vigente_hasta=date(2026, 12, 31),
            activo=True
        )
        self.fecha_atencion_pasada = date(2026, 6, 15)

    def test_esquema_activo_aparece_en_consulta_operativa_e_historica(self):
        """En estado normal activo, el esquema aparece en ambas consultas para su fecha de vigencia."""
        op = list(obtener_esquemas_disponibles_para_registro(self.fecha_atencion_pasada, self.grupo))
        hist = list(obtener_esquemas_historicos_en(self.fecha_atencion_pasada, self.grupo))
        self.assertIn(self.esquema, op)
        self.assertIn(self.esquema, hist)

    def test_esquema_desactivado_no_aparece_para_nuevo_registro_pero_si_en_historico(self):
        """EsquemaProgramatico.activo=False oculta para nuevos registros pero lo preserva en históricos."""
        self.esquema.activo = False
        self.esquema.save()

        op = list(obtener_esquemas_disponibles_para_registro(self.fecha_atencion_pasada, self.grupo))
        hist = list(obtener_esquemas_historicos_en(self.fecha_atencion_pasada, self.grupo))

        self.assertNotIn(self.esquema, op)
        self.assertIn(self.esquema, hist)

    def test_intervencion_desactivada_no_aparece_para_nuevo_registro_pero_si_en_historico(self):
        """Intervencion.activa=False oculta para nuevos registros pero preserva reconstrucción histórica."""
        self.intervencion.activa = False
        self.intervencion.save()

        op = list(obtener_esquemas_disponibles_para_registro(self.fecha_atencion_pasada, self.grupo))
        hist = list(obtener_esquemas_historicos_en(self.fecha_atencion_pasada, self.grupo))

        self.assertNotIn(self.esquema, op)
        self.assertIn(self.esquema, hist)

    def test_dosis_desactivada_no_aparece_para_nuevo_registro_pero_si_en_historico(self):
        """DosisIntervencion.activa=False oculta para nuevos registros pero preserva reconstrucción histórica."""
        self.dosis.activa = False
        self.dosis.save()

        op = list(obtener_esquemas_disponibles_para_registro(self.fecha_atencion_pasada, self.grupo))
        hist = list(obtener_esquemas_historicos_en(self.fecha_atencion_pasada, self.grupo))

        self.assertNotIn(self.esquema, op)
        self.assertIn(self.esquema, hist)

    def test_grupo_desactivado_no_aparece_para_nuevo_registro_pero_si_en_historico(self):
        """GrupoPoblacional.activo=False oculta para nuevos registros pero preserva reconstrucción histórica."""
        self.grupo.activo = False
        self.grupo.save()

        op = list(obtener_esquemas_disponibles_para_registro(self.fecha_atencion_pasada, self.grupo))
        hist = list(obtener_esquemas_historicos_en(self.fecha_atencion_pasada, self.grupo))

        self.assertNotIn(self.esquema, op)
        self.assertIn(self.esquema, hist)

    def test_version_grupo_desactivada_no_aparece_para_nuevo_registro_pero_si_en_historico(self):
        """GrupoPoblacionalVersion.activo=False oculta para nuevos registros pero preserva reconstrucción."""
        self.version.activo = False
        self.version.save()

        op = list(obtener_esquemas_disponibles_para_registro(self.fecha_atencion_pasada, self.grupo))
        hist = list(obtener_esquemas_historicos_en(self.fecha_atencion_pasada, self.grupo))

        self.assertNotIn(self.esquema, op)
        self.assertIn(self.esquema, hist)

    def test_desactivacion_total_de_cadena_permite_reconstruccion_normativa_en_fecha_de_atencion(self):
        """
        Escenario de futuro Registro Atrasado / Auditoría Retrospectiva:
        Aunque todas las entidades hayan sido desactivadas en el presente, la consulta
        histórica basada en la fecha de atención reconstruye fielmente la norma vigente en 2026.
        """
        self.grupo.activo = False
        self.grupo.save()
        self.version.activo = False
        self.version.save()
        self.intervencion.activa = False
        self.intervencion.save()
        self.dosis.activa = False
        self.dosis.save()
        self.esquema.activo = False
        self.esquema.save()

        # Para captura operativa actual -> CERO resultados
        op = list(obtener_esquemas_disponibles_para_registro(self.fecha_atencion_pasada, self.grupo))
        self.assertEqual(len(op), 0)

        # Para reconstrucción normativa histórica del 15/06/2026 -> Recupera el esquema normativo
        hist = list(obtener_esquemas_historicos_en(self.fecha_atencion_pasada, self.grupo))
        self.assertEqual(len(hist), 1)
        self.assertEqual(hist[0], self.esquema)
        self.assertEqual(hist[0].intervencion.codigo, "VAC_HIST")

    def test_selectores_versiones_grupo_operativas_vs_historicas(self):
        """Los selectores de versiones diferencian entre versiones operativas y reconstrucción histórica."""
        # Estado activo inicial
        v_op = list(obtener_versiones_grupo_disponibles_para_registro(self.fecha_atencion_pasada))
        v_hist = list(obtener_versiones_grupo_historicas_en(self.fecha_atencion_pasada))
        self.assertIn(self.version, v_op)
        self.assertIn(self.version, v_hist)

        # Desactivar grupo
        self.grupo.activo = False
        self.grupo.save()

        v_op_inactivo = list(obtener_versiones_grupo_disponibles_para_registro(self.fecha_atencion_pasada))
        v_hist_inactivo = list(obtener_versiones_grupo_historicas_en(self.fecha_atencion_pasada))

        self.assertNotIn(self.version, v_op_inactivo)
        self.assertIn(self.version, v_hist_inactivo)

        self.assertIsNone(obtener_version_grupo_disponible_para_registro(self.grupo, self.fecha_atencion_pasada))
        self.assertEqual(obtener_version_grupo_historica(self.grupo, self.fecha_atencion_pasada), self.version)

    def test_aliases_deprecados_compatibilidad(self):
        """Los aliases deprecados funcionan y retornan resultados operativos."""
        esquemas_vig = list(obtener_esquemas_vigentes_en(self.fecha_atencion_pasada, self.grupo))
        versiones_vig = list(obtener_versiones_grupo_vigentes_en(self.fecha_atencion_pasada))
        self.assertIn(self.esquema, esquemas_vig)
        self.assertIn(self.version, versiones_vig)


# ==============================================================================
# 8. PRUEBAS DE VALIDACIONES PURAS (VALIDATORS.PY)
# ==============================================================================

class ValidatorsPurosTests(TestCase):
    def test_validar_intervalo_vigencia(self):
        """validar_intervalo_vigencia valida correctamente límites cronológicos."""
        # Válidos
        validar_intervalo_vigencia(date(2026, 1, 1), date(2026, 12, 31))
        validar_intervalo_vigencia(date(2026, 1, 1), date(2026, 1, 1))  # Mismo día
        validar_intervalo_vigencia(date(2026, 1, 1), None)

        # Inválido
        with self.assertRaises(ValidationError):
            validar_intervalo_vigencia(date(2026, 12, 31), date(2026, 1, 1))

    def test_validar_rango_edades(self):
        """validar_rango_edades valida límites etarios."""
        # Válidos
        validar_rango_edades(0, 11)
        validar_rango_edades(12, 12)
        validar_rango_edades(None, 24)
        validar_rango_edades(60, None)

        # Inválido
        with self.assertRaises(ValidationError):
            validar_rango_edades(24, 12)

    def test_intervalos_se_solapan_inclusivos(self):
        """_intervalos_se_solapan respeta la inclusión de los extremos."""
        # [01/01/2026, 31/12/2026] y [01/01/2027, NULL] -> NO solapan
        self.assertFalse(_intervalos_se_solapan(date(2026, 1, 1), date(2026, 12, 31), date(2027, 1, 1), None))

        # [01/01/2026, 31/12/2026] y [31/12/2026, NULL] -> SÍ solapan (comparten 31/12/2026)
        self.assertTrue(_intervalos_se_solapan(date(2026, 1, 1), date(2026, 12, 31), date(2026, 12, 31), None))

        # Ambos abiertos solapan
        self.assertTrue(_intervalos_se_solapan(date(2026, 1, 1), None, date(2027, 1, 1), None))


# ==============================================================================
# 9. PRUEBAS DE SEGURIDAD Y PERMISOS
# ==============================================================================

class ConfiguracionSeguridadYPermisosTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.permiso_config = Permission.objects.get(codename='manage_programmatic_configuration')

        self.user_admin = User.objects.create_user(
            username='admin_pai',
            email='admin@salud.bo',
            password='password123'
        )
        self.user_admin.user_permissions.add(self.permiso_config)

        self.user_normal = User.objects.create_user(
            username='registrador',
            email='registrador@salud.bo',
            password='password123'
        )

        self.superuser = User.objects.create_superuser(
            username='root',
            email='root@salud.bo',
            password='password123'
        )

    def test_usuario_no_autenticado_redirigido_a_login(self):
        """Usuarios no autenticados son redirigidos a la pantalla de login."""
        response = self.client.get(reverse('vacunacion:configuracion_dashboard'))
        self.assertEqual(response.status_code, 302)
        self.assertIn('/accounts/login/', response.url)

    def test_usuario_sin_permiso_recibe_403(self):
        """Usuarios autenticados sin el permiso reciben HTTP 403 Forbidden."""
        self.client.login(username='registrador', password='password123')
        response = self.client.get(reverse('vacunacion:configuracion_dashboard'))
        self.assertEqual(response.status_code, 403)

    def test_usuario_con_permiso_accede_exitosamente(self):
        """Usuarios con el permiso manage_programmatic_configuration tienen acceso 200 OK."""
        self.client.login(username='admin_pai', password='password123')
        response = self.client.get(reverse('vacunacion:configuracion_dashboard'))
        self.assertEqual(response.status_code, 200)

    def test_superuser_accede_exitosamente(self):
        """Superusuarios acceden directamente por el mecanismo de permisos nativo de Django."""
        self.client.login(username='root', password='password123')
        response = self.client.get(reverse('vacunacion:configuracion_dashboard'))
        self.assertEqual(response.status_code, 200)


# ==============================================================================
# 10. PRUEBAS DE AUDITORÍA
# ==============================================================================

class AuditoriaConfiguracionTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='auditor_user',
            email='auditor@salud.bo',
            password='password123'
        )

    def test_creacion_entidad_registra_auditoria(self):
        """Crear un grupo poblacional genera una entrada inmutable en RegistroAuditoriaConfiguracion."""
        grupo = crear_grupo_poblacional(
            codigo="GRUPO_TEST",
            nombre="Grupo Test",
            usuario=self.user
        )
        audit = RegistroAuditoriaConfiguracion.objects.filter(entidad="GrupoPoblacional", identificador_objeto="GRUPO_TEST").first()
        self.assertIsNotNone(audit)
        self.assertEqual(audit.usuario, self.user)
        self.assertEqual(audit.accion, AccionAuditoria.CREAR)
        self.assertIn("codigo", audit.datos_nuevos)

    def test_operacion_fallida_no_registra_auditoria_por_rollback(self):
        """Si la transacción falla por error de negocio, no queda registro de auditoría falso."""
        grupo = GrupoPoblacional.objects.create(codigo="GRUPO_ROLLBACK", nombre="Grupo Rollback")
        crear_version_grupo_poblacional(
            grupo=grupo,
            vigente_desde=date(2026, 1, 1),
            vigente_hasta=date(2026, 12, 31),
            usuario=self.user
        )
        conteo_auditorias_inicial = RegistroAuditoriaConfiguracion.objects.count()

        # Intento de operación que falla (solapamiento)
        try:
            crear_version_grupo_poblacional(
                grupo=grupo,
                vigente_desde=date(2026, 6, 1),
                vigente_hasta=date(2027, 6, 1),
                usuario=self.user
            )
        except ValidationError:
            pass

        conteo_auditorias_final = RegistroAuditoriaConfiguracion.objects.count()
        self.assertEqual(conteo_auditorias_inicial, conteo_auditorias_final)


# ==============================================================================
# PRUEBAS DEL CARGADOR INICIAL IDEMPOTENTE DEL CATÁLOGO (FASE 03B.2)
# ==============================================================================

class CargadorCatalogoProgramaticoTests(TestCase):
    """
    Pruebas exhaustivas para la carga inicial, validación, idempotencia,
    detección de conflictos, simulación (--dry-run) y gestión de casos especiales.
    """

    def setUp(self):
        self.User = get_user_model()
        self.user = self.User.objects.create_superuser(
            username='admin_catalogo',
            email='admin@salud.bo',
            password='password123'
        )
        self.fecha_vigencia = date(2026, 1, 1)

    def test_validacion_archivo_catalogo_json_valido(self):
        """Valida que el archivo canónico cumple las 79 entradas con la distribución exacta de estados."""
        with open('apps/vacunacion/data/catalogo_mapeo.json', 'r', encoding='utf-8') as f:
            datos = json.load(f)

        conteo = validar_archivo_catalogo(datos)
        self.assertEqual(conteo['CLARO'], 76)
        self.assertEqual(conteo['NO_CARGAR_DUPLICADO'], 1)
        self.assertEqual(conteo['GRUPO_SIN_ESQUEMA_ESTATICO'], 2)
        self.assertNotIn('PENDIENTE_VALIDACION', conteo)

    def test_validacion_archivo_catalogo_rechaza_pendientes(self):
        """Si existe alguna casilla en PENDIENTE_VALIDACION, la validación aborta con ValidationError."""
        datos_invalidos = [
            {
                "columna_excel": "L",
                "estado_normalizacion": "PENDIENTE_VALIDACION"
            }
        ]
        with self.assertRaises(ValidationError) as ctx:
            validar_archivo_catalogo(datos_invalidos)
        self.assertIn("79 entradas", str(ctx.exception))

    def test_dry_run_simula_sin_persistir_cambios(self):
        """El modo --dry-run simula el catálogo completo sin persistir ninguna entidad en base de datos."""
        resumen = cargar_catalogo_programatico_inicial(
            vigente_desde=self.fecha_vigencia,
            usuario=self.user,
            dry_run=True
        )
        self.assertTrue(resumen["dry_run"])
        self.assertEqual(resumen["grupos_creados"], 14)
        self.assertEqual(resumen["versiones_creadas"], 14)
        self.assertEqual(resumen["intervenciones_creadas"], 15)
        self.assertEqual(resumen["dosis_creadas"], 39)
        self.assertEqual(resumen["esquemas_creados"], 76)

        # Confirmación de que la base de datos permanece 100% vacía
        self.assertEqual(GrupoPoblacional.objects.count(), 0)
        self.assertEqual(GrupoPoblacionalVersion.objects.count(), 0)
        self.assertEqual(Intervencion.objects.count(), 0)
        self.assertEqual(DosisIntervencion.objects.count(), 0)
        self.assertEqual(EsquemaProgramatico.objects.count(), 0)
        self.assertEqual(RegistroAuditoriaConfiguracion.objects.count(), 0)

    def test_primera_carga_real_exitosa(self):
        """Una carga real persiste exactamente 14 grupos, 14 versiones, 15 intervenciones, 39 dosis y 76 esquemas."""
        resumen = cargar_catalogo_programatico_inicial(
            vigente_desde=self.fecha_vigencia,
            usuario=self.user,
            dry_run=False
        )
        self.assertFalse(resumen["dry_run"])
        self.assertEqual(resumen["grupos_creados"], 14)
        self.assertEqual(resumen["versiones_creadas"], 14)
        self.assertEqual(resumen["intervenciones_creadas"], 15)
        self.assertEqual(resumen["dosis_creadas"], 39)
        self.assertEqual(resumen["esquemas_creados"], 76)

        self.assertEqual(GrupoPoblacional.objects.count(), 14)
        self.assertEqual(GrupoPoblacionalVersion.objects.count(), 14)
        self.assertEqual(Intervencion.objects.count(), 15)
        self.assertEqual(DosisIntervencion.objects.count(), 39)
        self.assertEqual(EsquemaProgramatico.objects.count(), 76)
        self.assertGreater(RegistroAuditoriaConfiguracion.objects.count(), 0)

    def test_segunda_carga_es_estrictamente_idempotente(self):
        """Ejecutar la carga por segunda vez con los mismos parámetros no crea duplicados ni auditorías falsas."""
        # 1ra carga
        cargar_catalogo_programatico_inicial(
            vigente_desde=self.fecha_vigencia,
            usuario=self.user,
            dry_run=False
        )
        auditorias_iniciales = RegistroAuditoriaConfiguracion.objects.count()

        # 2da carga idéntica
        resumen2 = cargar_catalogo_programatico_inicial(
            vigente_desde=self.fecha_vigencia,
            usuario=self.user,
            dry_run=False
        )
        self.assertEqual(resumen2["grupos_creados"], 0)
        self.assertEqual(resumen2["grupos_existentes"], 14)
        self.assertEqual(resumen2["versiones_creadas"], 0)
        self.assertEqual(resumen2["versiones_existentes"], 14)
        self.assertEqual(resumen2["intervenciones_creadas"], 0)
        self.assertEqual(resumen2["intervenciones_existentes"], 15)
        self.assertEqual(resumen2["dosis_creadas"], 0)
        self.assertEqual(resumen2["dosis_existentes"], 39)
        self.assertEqual(resumen2["esquemas_creados"], 0)
        self.assertEqual(resumen2["esquemas_existentes"], 76)

        # Los conteos en BD deben ser exactamente los mismos
        self.assertEqual(GrupoPoblacional.objects.count(), 14)
        self.assertEqual(GrupoPoblacionalVersion.objects.count(), 14)
        self.assertEqual(Intervencion.objects.count(), 15)
        self.assertEqual(DosisIntervencion.objects.count(), 39)
        self.assertEqual(EsquemaProgramatico.objects.count(), 76)
        self.assertEqual(RegistroAuditoriaConfiguracion.objects.count(), auditorias_iniciales)

    def test_conflicto_intervencion_incompatible_aborta_y_rollback(self):
        """Si existe una intervención con datos incompatibles (ej. tipo diferente), aborta y realiza rollback total."""
        # Creamos previamente una intervención con tipo incompatible
        Intervencion.objects.create(
            codigo="BCG",
            nombre="BCG Incompatible",
            tipo="SUPLEMENTO"  # Incompatible con 'VACUNA'
        )

        with self.assertRaises(ValidationError) as ctx:
            cargar_catalogo_programatico_inicial(
                vigente_desde=self.fecha_vigencia,
                usuario=self.user,
                dry_run=False
            )
        self.assertIn("Conflicto en Intervencion 'BCG'", str(ctx.exception))
        # Verifica que no quedó medio catálogo creado
        self.assertEqual(EsquemaProgramatico.objects.count(), 0)

    def test_columna_cd_no_genera_segundo_esquema(self):
        """La columna duplicada CD no crea un segundo esquema; solo existe 1 esquema para Vit A 200.000 UI en PNO."""
        cargar_catalogo_programatico_inicial(
            vigente_desde=self.fecha_vigencia,
            usuario=self.user,
            dry_run=False
        )
        grupo_pno = GrupoPoblacional.objects.get(codigo="POBLACION_NO_OBJETO")
        version_pno = grupo_pno.versiones.get(vigente_desde=self.fecha_vigencia)
        dosis_200 = DosisIntervencion.objects.get(intervencion__codigo="VIT_A", codigo="200000_UI")

        esquemas_vit_a_200 = EsquemaProgramatico.objects.filter(
            grupo_version=version_pno,
            dosis=dosis_200
        )
        self.assertEqual(esquemas_vit_a_200.count(), 1)

    def test_covid_crea_grupo_pero_cero_esquemas(self):
        """El grupo poblacional COVID se crea en catálogo pero sin esquema 1:1 precargado."""
        cargar_catalogo_programatico_inicial(
            vigente_desde=self.fecha_vigencia,
            usuario=self.user,
            dry_run=False
        )
        grupo_covid = GrupoPoblacional.objects.get(codigo="COVID")
        version_covid = grupo_covid.versiones.get(vigente_desde=self.fecha_vigencia)
        self.assertEqual(version_covid.esquemas.count(), 0)

    def test_vacunacion_extraordinaria_crea_grupo_sin_edades_y_cero_esquemas(self):
        """VACUNACION_EXTRAORDINARIA se crea sin límites etarios (NULL) y sin esquema 1:1 precargado."""
        cargar_catalogo_programatico_inicial(
            vigente_desde=self.fecha_vigencia,
            usuario=self.user,
            dry_run=False
        )
        grupo_extra = GrupoPoblacional.objects.get(codigo="VACUNACION_EXTRAORDINARIA")
        version_extra = grupo_extra.versiones.get(vigente_desde=self.fecha_vigencia)
        self.assertIsNone(version_extra.edad_minima_meses)
        self.assertIsNone(version_extra.edad_maxima_meses)
        self.assertEqual(version_extra.esquemas.count(), 0)

    def test_management_command_validacion_argumentos(self):
        """El comando de gestión rechaza fechas inválidas y usuarios inexistentes o sin permisos."""
        from django.core.management import call_command
        from django.core.management.base import CommandError

        # Usuario inexistente
        with self.assertRaises(CommandError) as ctx:
            call_command(
                'cargar_catalogo_programatico',
                '--vigente-desde=2026-01-01',
                '--usuario=usuario_fantasma',
                '--dry-run'
            )
        self.assertIn("no existe", str(ctx.exception))

        # Formato de fecha inválido
        with self.assertRaises(CommandError) as ctx:
            call_command(
                'cargar_catalogo_programatico',
                '--vigente-desde=01-01-2026',
                f'--usuario={self.user.username}',
                '--dry-run'
            )
        self.assertIn("Formato de fecha inválido", str(ctx.exception))

    def test_management_command_ejecuta_dry_run_exitosamente(self):
        """El comando de gestión ejecuta satisfactoriamente --dry-run con salida formateada."""
        from io import StringIO
        from django.core.management import call_command

        out = StringIO()
        call_command(
            'cargar_catalogo_programatico',
            '--vigente-desde=2026-01-01',
            f'--usuario={self.user.username}',
            '--dry-run',
            stdout=out
        )
        salida = out.getvalue()
        self.assertIn("DRY RUN", salida)
        self.assertIn("Grupos Poblacionales : creados=14", salida)
        self.assertIn("Esquemas Oficiales   : creados=76", salida)
        self.assertEqual(GrupoPoblacional.objects.count(), 0)


# ==============================================================================
# PRUEBAS DEL MODELO TRANSACCIONAL DEL REGISTRO DIARIO (FASE 04A)
# ==============================================================================

class RegistroDiarioVacunacionTests(TestCase):
    """
    Suite de pruebas para el modelo transaccional de atención diaria, aplicaciones individuales,
    unicidad, validaciones cronológicas, etarias y de vigencia, trazabilidad multiusuario,
    defensa ante concurrencia y atomicidad.
    """

    def setUp(self):
        self.patcher = patch('django.utils.timezone.localdate', return_value=date(2026, 9, 15))
        self.patcher.start()
        self.addCleanup(self.patcher.stop)

        self.User = get_user_model()
        self.user_ana = self.User.objects.create_user(
            username='ana_enfermera',
            email='ana@salud.bo',
            password='password123'
        )
        self.user_carlos = self.User.objects.create_user(
            username='carlos_vacunador',
            email='carlos@salud.bo',
            password='password123'
        )

        # Cargar catálogo canónico oficial al 07/09/2026
        self.fecha_vigencia = date(2026, 9, 7)
        cargar_catalogo_programatico_inicial(
            vigente_desde=self.fecha_vigencia,
            usuario=self.user_ana,
            dry_run=False
        )

        # Pacientes de prueba
        self.paciente_lactante = Paciente.objects.create(
            nombres="Juan",
            primer_apellido="Pérez",
            fecha_nacimiento=date(2026, 1, 7), # 8 meses al 07/09/2026
            sexo=SexoChoices.MASCULINO
        )
        self.paciente_nino = Paciente.objects.create(
            nombres="María",
            primer_apellido="López",
            fecha_nacimiento=date(2022, 5, 1), # 4 años / 52 meses al 07/09/2026
            sexo=SexoChoices.FEMENINO
        )
        self.paciente_adulto = Paciente.objects.create(
            nombres="Pedro",
            primer_apellido="Gómez",
            fecha_nacimiento=date(1990, 1, 1),
            sexo=SexoChoices.MASCULINO
        )

        # Esquemas comunes
        self.esq_ipv_1 = EsquemaProgramatico.objects.get(
            grupo_version__grupo_poblacional__codigo="MENOR_1",
            dosis__intervencion__codigo="IPV",
            dosis__codigo="1RA"
        )
        self.esq_penta_1 = EsquemaProgramatico.objects.get(
            grupo_version__grupo_poblacional__codigo="MENOR_1",
            dosis__intervencion__codigo="PENTA",
            dosis__codigo="1RA"
        )
        self.esq_neumo_1 = EsquemaProgramatico.objects.get(
            grupo_version__grupo_poblacional__codigo="MENOR_1",
            dosis__intervencion__codigo="NEUMOCOCICA",
            dosis__codigo="1RA"
        )
        self.esq_4_anios = EsquemaProgramatico.objects.filter(
            grupo_version__grupo_poblacional__codigo="4_ANIOS"
        ).first()
        self.esq_pno = EsquemaProgramatico.objects.filter(
            grupo_version__grupo_poblacional__codigo="POBLACION_NO_OBJETO"
        ).first()

    def test_creacion_valida_atencion_y_calculo_edad(self):
        """Una atención calcula dinámicamente la edad exacta del paciente en la fecha de consulta."""
        atencion = AtencionVacunacion.objects.create(
            paciente=self.paciente_lactante,
            fecha_atencion=date(2026, 9, 7),
            creada_por=self.user_ana
        )
        self.assertEqual(atencion.edad_paciente.total_meses, 8)
        self.assertEqual(atencion.edad_paciente.anios, 0)
        self.assertEqual(atencion.edad_paciente.meses, 8)
        self.assertIn("Juan Pérez", str(atencion))

    def test_constraint_atencion_paciente_fecha_duplicada(self):
        """La base de datos y modelo impiden dos atenciones para el mismo paciente en la misma fecha."""
        AtencionVacunacion.objects.create(
            paciente=self.paciente_lactante,
            fecha_atencion=date(2026, 9, 7),
            creada_por=self.user_ana
        )
        # Validación de modelo
        with self.assertRaises(ValidationError):
            AtencionVacunacion.objects.create(
                paciente=self.paciente_lactante,
                fecha_atencion=date(2026, 9, 7),
                creada_por=self.user_carlos
            )
        # Constraint directa de BD
        with self.assertRaises(IntegrityError):
            AtencionVacunacion.objects.bulk_create([
                AtencionVacunacion(
                    paciente=self.paciente_lactante,
                    fecha_atencion=date(2026, 9, 7),
                    creada_por=self.user_carlos
                )
            ])

    def test_atenciones_mismo_paciente_distintas_fechas_y_distintos_pacientes(self):
        """Un paciente puede tener atenciones en fechas distintas y varios pacientes pueden atenderse el mismo día."""
        atencion_dia1 = AtencionVacunacion.objects.create(
            paciente=self.paciente_lactante,
            fecha_atencion=date(2026, 9, 7),
            creada_por=self.user_ana
        )
        atencion_dia2 = AtencionVacunacion.objects.create(
            paciente=self.paciente_lactante,
            fecha_atencion=date(2026, 9, 8),
            creada_por=self.user_ana
        )
        atencion_otro_paciente = AtencionVacunacion.objects.create(
            paciente=self.paciente_nino,
            fecha_atencion=date(2026, 9, 7),
            creada_por=self.user_ana
        )
        self.assertEqual(AtencionVacunacion.objects.count(), 3)

    def test_multiples_aplicaciones_en_misma_atencion(self):
        """El servicio registra una atención con múltiples dosis simultáneas (ej. IPV, PENTA, NEUMO)."""
        atencion, aplicaciones = registrar_atencion_vacunacion(
            paciente=self.paciente_lactante,
            fecha_atencion=date(2026, 9, 7),
            esquemas=[self.esq_ipv_1, self.esq_penta_1, self.esq_neumo_1],
            usuario=self.user_ana,
            observaciones="Atención regular PAI"
        )
        self.assertEqual(AtencionVacunacion.objects.count(), 1)
        self.assertEqual(AplicacionIntervencion.objects.count(), 3)
        self.assertEqual(len(aplicaciones), 3)
        self.assertEqual(atencion.aplicaciones.count(), 3)
        self.assertEqual(atencion.creada_por, self.user_ana)

    def test_duplicado_intra_solicitud_rechazado(self):
        """Si la lista de solicitud contiene la misma dosis dos veces, aborta con mensaje amigable."""
        with self.assertRaises(ValidationError) as ctx:
            registrar_atencion_vacunacion(
                paciente=self.paciente_lactante,
                fecha_atencion=date(2026, 9, 7),
                esquemas=[self.esq_ipv_1, self.esq_penta_1, self.esq_ipv_1],
                usuario=self.user_ana
            )
        self.assertIn("duplicada en la solicitud de registro", str(ctx.exception))
        self.assertEqual(AtencionVacunacion.objects.count(), 0)
        self.assertEqual(AplicacionIntervencion.objects.count(), 0)

    def test_duplicado_en_segunda_operacion_rechazado_y_rollback_total(self):
        """Si se intenta agregar una dosis ya aplicada en el día, la operación completa es revertida."""
        # 1ra aplicación
        registrar_atencion_vacunacion(
            paciente=self.paciente_lactante,
            fecha_atencion=date(2026, 9, 7),
            esquemas=[self.esq_ipv_1],
            usuario=self.user_ana
        )
        self.assertEqual(AplicacionIntervencion.objects.count(), 1)

        # 2da operación con PENTA (nueva) e IPV (duplicada)
        with self.assertRaises(ValidationError) as ctx:
            registrar_atencion_vacunacion(
                paciente=self.paciente_lactante,
                fecha_atencion=date(2026, 9, 7),
                esquemas=[self.esq_penta_1, self.esq_ipv_1],
                usuario=self.user_carlos
            )
        self.assertIn("ya fue registrada para este paciente en la fecha", str(ctx.exception))

        # PENTA NO debe haberse guardado; solo queda la IPV original
        self.assertEqual(AplicacionIntervencion.objects.count(), 1)
        self.assertEqual(AplicacionIntervencion.objects.first().dosis, self.esq_ipv_1.dosis)

    def test_diferentes_dosis_con_mismo_codigo_permitidas(self):
        """Dosis con el mismo código '1RA' pero pertenecientes a distintas intervenciones son permitidas."""
        atencion, apps = registrar_atencion_vacunacion(
            paciente=self.paciente_lactante,
            fecha_atencion=date(2026, 9, 7),
            esquemas=[self.esq_ipv_1, self.esq_penta_1],
            usuario=self.user_ana
        )
        self.assertEqual(len(apps), 2)
        self.assertEqual(apps[0].dosis.codigo, "1RA")
        self.assertEqual(apps[1].dosis.codigo, "1RA")
        self.assertNotEqual(apps[0].dosis.intervencion, apps[1].dosis.intervencion)

    def test_inconsistencia_esquema_y_dosis_rechazada(self):
        """AplicacionIntervencion rechaza inconsistencias donde dosis != esquema.dosis."""
        atencion = AtencionVacunacion.objects.create(
            paciente=self.paciente_lactante,
            fecha_atencion=date(2026, 9, 7),
            creada_por=self.user_ana
        )
        app = AplicacionIntervencion(
            atencion=atencion,
            esquema_programatico=self.esq_ipv_1,
            dosis=self.esq_penta_1.dosis, # Dosis inconsistente
            registrado_por=self.user_ana
        )
        with self.assertRaises(ValidationError) as ctx:
            app.clean()
        self.assertIn("Inconsistencia de configuración", str(ctx.exception))

    def test_vigencia_temporal_esquema(self):
        """Un esquema no puede utilizarse antes de su fecha de vigencia."""
        with self.assertRaises(ValidationError) as ctx:
            registrar_atencion_vacunacion(
                paciente=self.paciente_lactante,
                fecha_atencion=date(2026, 9, 6), # 1 día antes del inicio de vigencia
                esquemas=[self.esq_ipv_1],
                usuario=self.user_ana
            )
        self.assertIn("aún no estaba vigente", str(ctx.exception))

    def test_activo_vs_historico(self):
        """Un esquema desactivado administrativamente se rechaza en captura regular pero se permite en modo histórico."""
        self.esq_ipv_1.activo = False
        self.esq_ipv_1.save()

        # Captura regular -> rechazada
        with self.assertRaises(ValidationError) as ctx:
            registrar_atencion_vacunacion(
                paciente=self.paciente_lactante,
                fecha_atencion=date(2026, 9, 7),
                esquemas=[self.esq_ipv_1],
                usuario=self.user_ana,
                usar_configuracion_historica=False
            )
        self.assertIn("se encuentra inactivo", str(ctx.exception))

        # Captura histórica -> permitida
        atencion, apps = registrar_atencion_vacunacion(
            paciente=self.paciente_lactante,
            fecha_atencion=date(2026, 9, 7),
            esquemas=[self.esq_ipv_1],
            usuario=self.user_ana,
            usar_configuracion_historica=True
        )
        self.assertEqual(len(apps), 1)

    def test_fecha_atencion_futura_rechazada(self):
        """No se admiten atenciones con fecha posterior a la fecha actual."""
        fecha_futura = timezone.localdate() + timedelta(days=2)
        with self.assertRaises(ValidationError) as ctx:
            registrar_atencion_vacunacion(
                paciente=self.paciente_lactante,
                fecha_atencion=fecha_futura,
                esquemas=[self.esq_ipv_1],
                usuario=self.user_ana
            )
        self.assertIn("no puede estar en el futuro", str(ctx.exception))

    def test_fecha_atencion_anterior_a_nacimiento_rechazada(self):
        """No se admiten atenciones con fecha anterior a la fecha de nacimiento del paciente."""
        with self.assertRaises(ValidationError) as ctx:
            registrar_atencion_vacunacion(
                paciente=self.paciente_lactante, # Nació el 07/01/2026
                fecha_atencion=date(2025, 12, 1),
                esquemas=[self.esq_ipv_1],
                usuario=self.user_ana
            )
        self.assertIn("no puede ser anterior a la fecha de nacimiento", str(ctx.exception))

    def test_rango_etario_valido_e_invalido(self):
        """Se valida automáticamente el rango etario normativo del grupo poblacional."""
        # Lactante (8 meses) con esquema de 4 años -> rechazado
        with self.assertRaises(ValidationError) as ctx:
            registrar_atencion_vacunacion(
                paciente=self.paciente_lactante,
                fecha_atencion=date(2026, 9, 7),
                esquemas=[self.esq_4_anios],
                usuario=self.user_ana
            )
        self.assertIn("Incompatibilidad etaria", str(ctx.exception))

        # Niño de 4 años (52 meses) con esquema de 4 años -> permitido
        atencion, apps = registrar_atencion_vacunacion(
            paciente=self.paciente_nino,
            fecha_atencion=date(2026, 9, 7),
            esquemas=[self.esq_4_anios],
            usuario=self.user_ana
        )
        self.assertEqual(len(apps), 1)

    def test_limites_etarios_inclusivos(self):
        """Los límites etarios son inclusivos: mínimo exacto y máximo exacto son válidos."""
        # Paciente con 0 meses exactos (nacido el 01/09/2026, atención 07/09/2026 -> 0 meses)
        paciente_rn = Paciente.objects.create(
            nombres="Recién",
            primer_apellido="Nacido",
            fecha_nacimiento=date(2026, 9, 1),
            sexo=SexoChoices.MASCULINO
        )
        atencion_rn, _ = registrar_atencion_vacunacion(
            paciente=paciente_rn,
            fecha_atencion=date(2026, 9, 7),
            esquemas=[self.esq_ipv_1], # MENOR_1: 0 a 11 meses
            usuario=self.user_ana
        )
        self.assertEqual(atencion_rn.edad_paciente.total_meses, 0)

        # Paciente con 11 meses exactos (nacido el 07/10/2025, atención 07/09/2026 -> 11 meses)
        paciente_11m = Paciente.objects.create(
            nombres="Once",
            primer_apellido="Meses",
            fecha_nacimiento=date(2025, 10, 7),
            sexo=SexoChoices.MASCULINO
        )
        atencion_11m, _ = registrar_atencion_vacunacion(
            paciente=paciente_11m,
            fecha_atencion=date(2026, 9, 7),
            esquemas=[self.esq_ipv_1],
            usuario=self.user_ana
        )
        self.assertEqual(atencion_11m.edad_paciente.total_meses, 11)

        # Paciente con 12 meses exactos (nacido el 07/09/2025, atención 07/09/2026 -> 12 meses -> fuera de MENOR_1)
        paciente_12m = Paciente.objects.create(
            nombres="Doce",
            primer_apellido="Meses",
            fecha_nacimiento=date(2025, 9, 7),
            sexo=SexoChoices.MASCULINO
        )
        with self.assertRaises(ValidationError) as ctx:
            registrar_atencion_vacunacion(
                paciente=paciente_12m,
                fecha_atencion=date(2026, 9, 7),
                esquemas=[self.esq_ipv_1],
                usuario=self.user_ana
            )
        self.assertIn("Incompatibilidad etaria", str(ctx.exception))

    def test_grupos_sin_edad_permitidos(self):
        """Grupos poblacionales sin límites etarios (NULL, NULL) se permiten para cualquier edad."""
        atencion, apps = registrar_atencion_vacunacion(
            paciente=self.paciente_adulto,
            fecha_atencion=date(2026, 9, 7),
            esquemas=[self.esq_pno],
            usuario=self.user_ana
        )
        self.assertEqual(len(apps), 1)

    def test_trazabilidad_usuario_por_aplicacion_y_preservacion_atencion(self):
        """
        Una atención abierta por Ana preserva creada_por y observaciones,
        mientras que una aplicación posterior registrada por Carlos tiene su propio registrado_por.
        """
        # Turno mañana: Ana registra IPV
        atencion, apps_ana = registrar_atencion_vacunacion(
            paciente=self.paciente_lactante,
            fecha_atencion=date(2026, 9, 7),
            esquemas=[self.esq_ipv_1],
            usuario=self.user_ana,
            observaciones="Atención matutina"
        )
        created_at_original = atencion.created_at

        # Turno tarde: Carlos registra PENTA en la misma atención
        atencion_tarde, apps_carlos = registrar_atencion_vacunacion(
            paciente=self.paciente_lactante,
            fecha_atencion=date(2026, 9, 7),
            esquemas=[self.esq_penta_1],
            usuario=self.user_carlos,
            observaciones="Intento de cambio ignorado"
        )

        # La atención es la misma y preservó sus metadatos
        self.assertEqual(atencion.id, atencion_tarde.id)
        self.assertEqual(atencion_tarde.creada_por, self.user_ana)
        self.assertEqual(atencion_tarde.observaciones, "Atención matutina")
        self.assertEqual(atencion_tarde.created_at, created_at_original)

        # Trazabilidad individual de cada aplicación
        app_ipv = AplicacionIntervencion.objects.get(dosis=self.esq_ipv_1.dosis)
        app_penta = AplicacionIntervencion.objects.get(dosis=self.esq_penta_1.dosis)
        self.assertEqual(app_ipv.registrado_por, self.user_ana)
        self.assertEqual(app_penta.registrado_por, self.user_carlos)

    def test_atomicidad_rollback_total_en_fallo(self):
        """Si alguna aplicación falla, la operación completa es revertida."""
        with self.assertRaises(ValidationError):
            registrar_atencion_vacunacion(
                paciente=self.paciente_lactante,
                fecha_atencion=date(2026, 9, 7),
                esquemas=[self.esq_ipv_1, self.esq_penta_1, self.esq_4_anios], # 3ra incompatible
                usuario=self.user_ana
            )
        self.assertEqual(AtencionVacunacion.objects.count(), 0)
        self.assertEqual(AplicacionIntervencion.objects.count(), 0)

    def test_selectores_atencion_y_aplicaciones(self):
        """Verifica que los selectores retornan la información completa y optimizada."""
        atencion, apps = registrar_atencion_vacunacion(
            paciente=self.paciente_lactante,
            fecha_atencion=date(2026, 9, 7),
            esquemas=[self.esq_ipv_1, self.esq_penta_1],
            usuario=self.user_ana
        )

        # Selector por paciente y fecha
        atencion_sel = obtener_atencion_paciente_fecha(self.paciente_lactante, date(2026, 9, 7))
        self.assertIsNotNone(atencion_sel)
        self.assertEqual(atencion_sel.id, atencion.id)

        # Selector de atenciones del día
        atenciones_dia = obtener_atenciones_del_dia(date(2026, 9, 7))
        self.assertEqual(atenciones_dia.count(), 1)

        # Selector de aplicaciones
        apps_sel = obtener_aplicaciones_atencion(atencion)
        self.assertEqual(apps_sel.count(), 2)


# ==============================================================================
# PRUEBAS DE PROTECCIÓN DEL HISTORIAL TRANSACCIONAL (FASE 04A.1)
# ==============================================================================

class ProteccionHistorialTransaccionalTests(TestCase):
    """
    Suite de pruebas para verificar la inmutabilidad histórica de configuraciones
    utilizadas por aplicaciones registradas.
    """

    def setUp(self):
        self.patcher = patch('django.utils.timezone.localdate', return_value=date(2026, 12, 31))
        self.patcher.start()
        self.addCleanup(self.patcher.stop)

        self.User = get_user_model()
        self.user_ana = self.User.objects.create_user(
            username='ana_auditora',
            email='ana@salud.bo',
            password='password123'
        )
        perm = Permission.objects.get(codename='manage_programmatic_configuration')
        self.user_ana.user_permissions.add(perm)

        # Cargar catálogo canónico al 07/09/2026
        cargar_catalogo_programatico_inicial(
            vigente_desde=date(2026, 9, 7),
            usuario=self.user_ana,
            dry_run=False
        )

        # Paciente y aplicación histórica de prueba
        self.paciente = Paciente.objects.create(
            nombres="Pedro",
            primer_apellido="Mamani",
            fecha_nacimiento=date(2026, 1, 1),
            sexo=SexoChoices.MASCULINO
        )
        self.esq_ipv_1 = EsquemaProgramatico.objects.get(
            grupo_version__grupo_poblacional__codigo="MENOR_1",
            dosis__intervencion__codigo="IPV",
            dosis__codigo="1RA"
        )
        self.esq_penta_1 = EsquemaProgramatico.objects.get(
            grupo_version__grupo_poblacional__codigo="MENOR_1",
            dosis__intervencion__codigo="PENTA",
            dosis__codigo="1RA"
        )

        # Crear aplicación real en fecha 15/10/2026
        self.fecha_aplicacion = date(2026, 10, 15)
        self.atencion, self.apps = registrar_atencion_vacunacion(
            paciente=self.paciente,
            fecha_atencion=self.fecha_aplicacion,
            esquemas=[self.esq_ipv_1],
            usuario=self.user_ana
        )

    def test_esquema_utilizado_rechaza_cambio_de_dosis(self):
        """Un esquema utilizado en una aplicación no puede cambiar su dosis vinculada."""
        self.esq_ipv_1.dosis = self.esq_penta_1.dosis
        with self.assertRaises(ValidationError) as ctx:
            self.esq_ipv_1.save()
        self.assertIn("no puede modificarse estructuralmente", str(ctx.exception))

    def test_esquema_utilizado_rechaza_cambio_de_grupo_version(self):
        """Un esquema utilizado en una aplicación no puede cambiar su grupo version."""
        otra_version = GrupoPoblacionalVersion.objects.exclude(pk=self.esq_ipv_1.grupo_version_id).first()
        self.esq_ipv_1.grupo_version = otra_version
        with self.assertRaises(ValidationError) as ctx:
            self.esq_ipv_1.save()
        self.assertIn("no puede modificarse estructuralmente", str(ctx.exception))

    def test_esquema_utilizado_rechaza_cambio_de_vigente_desde(self):
        """Un esquema utilizado en una aplicación no puede cambiar su fecha vigente_desde."""
        self.esq_ipv_1.vigente_desde = date(2026, 9, 10)
        with self.assertRaises(ValidationError) as ctx:
            self.esq_ipv_1.save()
        self.assertIn("no puede modificarse estructuralmente", str(ctx.exception))

    def test_cierre_esquema_valido_e_invalido_respecto_a_aplicaciones(self):
        """
        El cierre de un esquema con aplicaciones existentes:
        - Rechaza fechas anteriores a la última aplicación.
        - Permite fechas iguales o posteriores a la última aplicación.
        """
        # Cierre al 14/10/2026 (anterior a la aplicación del 15/10/2026) -> rechazado
        with self.assertRaises(ValidationError) as ctx:
            cerrar_vigencia_esquema(
                esquema=self.esq_ipv_1,
                fecha_cierre=date(2026, 10, 14),
                usuario=self.user_ana
            )
        self.assertIn("existen registros de vacunación aplicados el 15/10/2026", str(ctx.exception))

        # Cierre al 15/10/2026 (mismo día de la aplicación) -> permitido (límites inclusivos)
        cerrar_vigencia_esquema(
            esquema=self.esq_ipv_1,
            fecha_cierre=date(2026, 10, 15),
            usuario=self.user_ana
        )
        self.esq_ipv_1.refresh_from_db()
        self.assertEqual(self.esq_ipv_1.vigente_hasta, date(2026, 10, 15))

    def test_grupo_version_utilizada_rechaza_cambio_estructural(self):
        """Una versión de grupo con aplicaciones no puede alterar edad_minima, edad_maxima ni vigente_desde."""
        version = self.esq_ipv_1.grupo_version

        # 1. Modificar edad mínima
        version.edad_minima_meses = 2
        with self.assertRaises(ValidationError) as ctx:
            version.save()
        self.assertIn("no puede modificarse estructuralmente", str(ctx.exception))
        version.refresh_from_db()

        # 2. Modificar edad máxima
        version.edad_maxima_meses = 24
        with self.assertRaises(ValidationError) as ctx:
            version.save()
        self.assertIn("no puede modificarse estructuralmente", str(ctx.exception))
        version.refresh_from_db()

        # 3. Modificar vigente_desde
        version.vigente_desde = date(2026, 9, 1)
        with self.assertRaises(ValidationError) as ctx:
            version.save()
        self.assertIn("no puede modificarse estructuralmente", str(ctx.exception))

    def test_cierre_grupo_version_valido_e_invalido_respecto_a_aplicaciones(self):
        """
        El cierre de una versión de grupo con aplicaciones:
        - Rechaza fechas anteriores a cualquier aplicación de sus esquemas.
        - Permite fechas iguales o posteriores.
        """
        version = self.esq_ipv_1.grupo_version

        # Cierre al 14/10/2026 -> rechazado por la aplicación del 15/10/2026
        with self.assertRaises(ValidationError) as ctx:
            cerrar_vigencia_version_grupo(
                version=version,
                fecha_cierre=date(2026, 10, 14),
                usuario=self.user_ana
            )
        self.assertIn("contiene esquemas con registros de vacunación aplicados el 15/10/2026", str(ctx.exception))

        # Cierre al 20/10/2026 -> permitido
        cerrar_vigencia_version_grupo(
            version=version,
            fecha_cierre=date(2026, 10, 20),
            usuario=self.user_ana
        )
        version.refresh_from_db()
        self.assertEqual(version.vigente_hasta, date(2026, 10, 20))

    def test_dosis_utilizada_rechaza_cambio_de_intervencion(self):
        """Una dosis utilizada en una aplicación no puede cambiar su intervención padre."""
        dosis = self.esq_ipv_1.dosis
        otra_intervencion = Intervencion.objects.exclude(pk=dosis.intervencion_id).first()
        dosis.intervencion = otra_intervencion
        with self.assertRaises(ValidationError) as ctx:
            dosis.save()
        self.assertIn("datos de identidad no pueden modificarse", str(ctx.exception))

    def test_modificacion_campos_no_estructurales_permitida(self):
        """Campos no estructurales como 'activo' u 'orden' pueden modificarse sin afectar históricos."""
        self.esq_ipv_1.activo = False
        self.esq_ipv_1.orden = 99
        self.esq_ipv_1.save()

        self.esq_ipv_1.refresh_from_db()
        self.assertFalse(self.esq_ipv_1.activo)
        self.assertEqual(self.esq_ipv_1.orden, 99)

        # La reconstrucción histórica de la aplicación sigue intacta
        self.apps[0].refresh_from_db()
        self.assertEqual(self.apps[0].esquema_programatico, self.esq_ipv_1)

    def test_atomicidad_y_cero_auditorias_en_cierre_invalido(self):
        """Si el cierre de una versión falla por conflicto con aplicaciones, nada cambia y no se generan auditorías."""
        version = self.esq_ipv_1.grupo_version
        auditorias_antes = RegistroAuditoriaConfiguracion.objects.count()

        with self.assertRaises(ValidationError):
            cerrar_vigencia_version_grupo(
                version=version,
                fecha_cierre=date(2026, 10, 14),
                usuario=self.user_ana
            )

        version.refresh_from_db()
        self.assertIsNone(version.vigente_hasta)
        self.esq_ipv_1.refresh_from_db()
        self.assertIsNone(self.esq_ipv_1.vigente_hasta)

        auditorias_despues = RegistroAuditoriaConfiguracion.objects.count()
        self.assertEqual(auditorias_antes, auditorias_despues)


# ==============================================================================
# PRUEBAS DE INMUTABILIDAD DEL CATÁLOGO UTILIZADO (FASE 04A.2)
# ==============================================================================

class InmutabilidadCatalogoUtilizadoTests(TestCase):
    """
    Suite de pruebas para verificar la inmutabilidad de la identidad de Intervencion,
    DosisIntervencion y GrupoPoblacional cuando ya fueron utilizados en aplicaciones reales.
    """

    def setUp(self):
        self.patcher = patch('django.utils.timezone.localdate', return_value=date(2026, 12, 31))
        self.patcher.start()
        self.addCleanup(self.patcher.stop)

        self.User = get_user_model()
        self.user_ana = self.User.objects.create_user(
            username='ana_auditora_cat',
            email='ana@salud.bo',
            password='password123'
        )

        # Cargar catálogo canónico al 07/09/2026
        cargar_catalogo_programatico_inicial(
            vigente_desde=date(2026, 9, 7),
            usuario=self.user_ana,
            dry_run=False
        )

        # Paciente y aplicación histórica de prueba
        self.paciente = Paciente.objects.create(
            nombres="Carlos",
            primer_apellido="Condori",
            fecha_nacimiento=date(2026, 1, 1),
            sexo=SexoChoices.MASCULINO
        )
        self.esq_ipv_1 = EsquemaProgramatico.objects.get(
            grupo_version__grupo_poblacional__codigo="MENOR_1",
            dosis__intervencion__codigo="IPV",
            dosis__codigo="1RA"
        )
        self.intervencion_ipv = self.esq_ipv_1.dosis.intervencion
        self.dosis_ipv_1 = self.esq_ipv_1.dosis
        self.grupo_menor_1 = self.esq_ipv_1.grupo_version.grupo_poblacional

        # Registrar una aplicación histórica real
        self.atencion, self.apps = registrar_atencion_vacunacion(
            paciente=self.paciente,
            fecha_atencion=date(2026, 10, 15),
            esquemas=[self.esq_ipv_1],
            usuario=self.user_ana
        )

    def test_intervencion_utilizada_inmutabilidad_identidad(self):
        """Una intervención con aplicaciones no puede alterar codigo, nombre, tipo ni nombre_corto."""
        # 1. Intento de cambio de código
        self.intervencion_ipv.codigo = "OPV"
        with self.assertRaises(ValidationError) as ctx:
            self.intervencion_ipv.save()
        self.assertIn("datos de identidad no pueden modificarse", str(ctx.exception))
        self.intervencion_ipv.refresh_from_db()

        # 2. Intento de cambio de nombre
        self.intervencion_ipv.nombre = "Vacuna Polio Oral"
        with self.assertRaises(ValidationError) as ctx:
            self.intervencion_ipv.save()
        self.assertIn("datos de identidad no pueden modificarse", str(ctx.exception))
        self.intervencion_ipv.refresh_from_db()

        # 3. Intento de cambio de tipo
        self.intervencion_ipv.tipo = TipoIntervencion.SUPLEMENTO
        with self.assertRaises(ValidationError) as ctx:
            self.intervencion_ipv.save()
        self.assertIn("datos de identidad no pueden modificarse", str(ctx.exception))
        self.intervencion_ipv.refresh_from_db()

        # 4. Cambios en campos administrativos permitidos
        self.intervencion_ipv.descripcion = "Nueva descripción clínica autorizada"
        self.intervencion_ipv.orden = 99
        self.intervencion_ipv.activa = False
        self.intervencion_ipv.save()

        self.intervencion_ipv.refresh_from_db()
        self.assertEqual(self.intervencion_ipv.descripcion, "Nueva descripción clínica autorizada")
        self.assertEqual(self.intervencion_ipv.orden, 99)
        self.assertFalse(self.intervencion_ipv.activa)

    def test_dosis_utilizada_inmutabilidad_identidad(self):
        """Una dosis con aplicaciones no puede alterar codigo, nombre ni intervencion."""
        # 1. Intento de cambio de código
        self.dosis_ipv_1.codigo = "REFUERZO"
        with self.assertRaises(ValidationError) as ctx:
            self.dosis_ipv_1.save()
        self.assertIn("datos de identidad no pueden modificarse", str(ctx.exception))
        self.dosis_ipv_1.refresh_from_db()

        # 2. Intento de cambio de nombre
        self.dosis_ipv_1.nombre = "Dosis de Refuerzo"
        with self.assertRaises(ValidationError) as ctx:
            self.dosis_ipv_1.save()
        self.assertIn("datos de identidad no pueden modificarse", str(ctx.exception))
        self.dosis_ipv_1.refresh_from_db()

        # 3. Intento de cambio de intervención
        otra_intervencion = Intervencion.objects.exclude(pk=self.intervencion_ipv.pk).first()
        self.dosis_ipv_1.intervencion = otra_intervencion
        with self.assertRaises(ValidationError) as ctx:
            self.dosis_ipv_1.save()
        self.assertIn("datos de identidad no pueden modificarse", str(ctx.exception))
        self.dosis_ipv_1.refresh_from_db()

        # 4. Cambios en campos administrativos permitidos
        self.dosis_ipv_1.orden = 88
        self.dosis_ipv_1.activa = False
        self.dosis_ipv_1.save()

        self.dosis_ipv_1.refresh_from_db()
        self.assertEqual(self.dosis_ipv_1.orden, 88)
        self.assertFalse(self.dosis_ipv_1.activa)

    def test_grupo_poblacional_utilizado_inmutabilidad_identidad(self):
        """Un grupo poblacional con aplicaciones no puede alterar codigo ni nombre."""
        # 1. Intento de cambio de código
        self.grupo_menor_1.codigo = "MAYOR_60"
        with self.assertRaises(ValidationError) as ctx:
            self.grupo_menor_1.save()
        self.assertIn("datos de identidad no pueden modificarse", str(ctx.exception))
        self.grupo_menor_1.refresh_from_db()

        # 2. Intento de cambio de nombre
        self.grupo_menor_1.nombre = "Adultos Mayores de 60 años"
        with self.assertRaises(ValidationError) as ctx:
            self.grupo_menor_1.save()
        self.assertIn("datos de identidad no pueden modificarse", str(ctx.exception))
        self.grupo_menor_1.refresh_from_db()

        # 3. Cambios en campos administrativos permitidos
        self.grupo_menor_1.descripcion = "Población infantil prioritaria"
        self.grupo_menor_1.orden = 77
        self.grupo_menor_1.activo = False
        self.grupo_menor_1.save()

        self.grupo_menor_1.refresh_from_db()
        self.assertEqual(self.grupo_menor_1.descripcion, "Población infantil prioritaria")
        self.assertEqual(self.grupo_menor_1.orden, 77)
        self.assertFalse(self.grupo_menor_1.activo)

    def test_desactivacion_total_preserva_reconstruccion_historica(self):
        """
        La desactivación completa (Intervencion, Dosis, Grupo, Esquema) oculta operativamente
        los elementos pero preserva intacta la lectura y relaciones de aplicaciones históricas.
        """
        self.intervencion_ipv.activa = False
        self.intervencion_ipv.save()

        self.dosis_ipv_1.activa = False
        self.dosis_ipv_1.save()

        self.grupo_menor_1.activo = False
        self.grupo_menor_1.save()

        self.esq_ipv_1.activo = False
        self.esq_ipv_1.save()

        # 1. Consulta histórica de la atención
        atencion_recuperada = obtener_atencion_paciente_fecha(self.paciente, date(2026, 10, 15))
        self.assertIsNotNone(atencion_recuperada)

        # 2. Lectura fiel de las aplicaciones
        apps = obtener_aplicaciones_atencion(atencion_recuperada)
        self.assertEqual(apps.count(), 1)
        app = apps.first()
        self.assertEqual(app.dosis.intervencion.codigo, "IPV")
        self.assertEqual(app.dosis.codigo, "1RA")
        self.assertEqual(app.esquema_programatico.grupo_poblacional.codigo, "MENOR_1")


# ==============================================================================
# PRUEBAS DE LA INTERFAZ DEL REGISTRO DIARIO (FASE 04B)
# ==============================================================================

class RegistroDiarioInterfaceTests(TestCase):
    """
    Suite de pruebas para la interfaz y endpoints del Registro Diario de Vacunación.
    Cubre: acceso y permisos, búsqueda, alta rápida de paciente, selector de catálogo,
    grupos etarios y especiales, prevención de duplicados, guardado múltiple y trazabilidad.
    """

    def setUp(self):
        self.patcher = patch('django.utils.timezone.localdate', return_value=date(2026, 9, 7))
        self.patcher.start()
        self.addCleanup(self.patcher.stop)

        self.User = get_user_model()
        from django.contrib.auth.models import Permission

        # 1. Usuario con permisos completos de registro
        self.user_registrador = self.User.objects.create_user(
            username='registrador_full',
            email='registrador@salud.bo',
            password='password123'
        )
        for codename in ['add_atencionvacunacion', 'view_atencionvacunacion']:
            perm = Permission.objects.get(codename=codename, content_type__app_label='vacunacion')
            self.user_registrador.user_permissions.add(perm)
        for codename in ['add_paciente', 'view_paciente']:
            perm = Permission.objects.get(codename=codename, content_type__app_label='pacientes')
            self.user_registrador.user_permissions.add(perm)

        # 2. Usuario sin permiso para crear pacientes
        self.user_solo_vacunador = self.User.objects.create_user(
            username='vacunador_sin_pacientes',
            email='vacunador@salud.bo',
            password='password123'
        )
        perm = Permission.objects.get(codename='add_atencionvacunacion', content_type__app_label='vacunacion')
        self.user_solo_vacunador.user_permissions.add(perm)

        # 3. Usuario sin ningún permiso
        self.user_sin_permiso = self.User.objects.create_user(
            username='usuario_invitado',
            email='invitado@salud.bo',
            password='password123'
        )

        # Cargar catálogo inicial oficial al 07/09/2026
        cargar_catalogo_programatico_inicial(
            vigente_desde=date(2026, 9, 7),
            usuario=self.user_registrador,
            dry_run=False
        )

        # Crear pacientes de prueba
        self.paciente_bebe = Paciente.objects.create(
            nombres="Lucas",
            primer_apellido="Aramayo",
            segundo_apellido="Flores",
            ci="8899001",
            celular="71122334",
            fecha_nacimiento=date(2026, 1, 7),  # 8 meses al 07/09/2026
            sexo=SexoChoices.MASCULINO
        )
        self.paciente_sin_ci = Paciente.objects.create(
            nombres="Elena",
            primer_apellido="Quispe",
            ci=None,
            celular="71122334",  # Mismo celular compartido
            fecha_nacimiento=date(2022, 9, 7),  # 4 años al 07/09/2026
            sexo=SexoChoices.FEMENINO
        )

    def test_acceso_y_permisos_pantalla_principal(self):
        """Verifica control de acceso para la vista principal del registro diario."""
        url = reverse('vacunacion:registro_diario')

        # 1. Anónimo -> Redirigido a login
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, 302)
        self.assertIn('/accounts/login/', resp.url)

        # 2. Sin permiso -> 403 Forbidden
        self.client.force_login(self.user_sin_permiso)
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, 403)

        # 3. Con permiso -> 200 OK
        self.client.force_login(self.user_registrador)
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Registro Diario de Vacunación")

    def test_busqueda_pacientes_htmx(self):
        """Prueba la búsqueda flexible por CI, nombres, apellidos y celular."""
        self.client.force_login(self.user_registrador)
        url = reverse('vacunacion:registro_buscar_pacientes')

        # 1. Menos de 2 caracteres -> No devuelve lista
        resp = self.client.get(f"{url}?q=L")
        self.assertEqual(resp.status_code, 200)
        self.assertNotContains(resp, "Lucas Aramayo")

        # 2. Por CI
        resp = self.client.get(f"{url}?q=8899")
        self.assertContains(resp, "Lucas Aramayo")
        self.assertContains(resp, "CI: 8899001")

        # 3. Por Apellido
        resp = self.client.get(f"{url}?q=Aramayo")
        self.assertContains(resp, "Lucas Aramayo")

        # 4. Por Celular compartido
        resp = self.client.get(f"{url}?q=71122334")
        self.assertContains(resp, "Lucas Aramayo")
        self.assertContains(resp, "Elena Quispe")

        # 5. Paciente sin CI
        resp = self.client.get(f"{url}?q=Elena")
        self.assertContains(resp, "Elena Quispe")
        self.assertContains(resp, "Sin CI")

        # 6. Sin coincidencias
        resp = self.client.get(f"{url}?q=NombreInexistente")
        self.assertContains(resp, "No se encontraron pacientes")
        self.assertContains(resp, "Registrar nuevo paciente")

    def test_creacion_rapida_paciente_modal(self):
        """Verifica la creación rápida y selección automática de un paciente."""
        self.client.force_login(self.user_registrador)
        url = reverse('vacunacion:registro_crear_paciente')

        # 1. GET abre el modal con el formulario
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "form-nuevo-paciente")

        # 2. POST inválido (fecha de nacimiento en el futuro)
        post_data = {
            'nombres': 'Bebé',
            'primer_apellido': 'Futuro',
            'fecha_nacimiento': '2027-01-01',
            'sexo': 'M',
            'fecha_atencion': '2026-09-07'
        }
        resp = self.client.post(url, data=post_data)
        self.assertEqual(resp.status_code, 422)
        self.assertContains(resp, "no puede estar en el futuro", status_code=422)

        # 3. POST válido -> Paciente creado y retornado en el panel de trabajo
        post_data['fecha_nacimiento'] = '2026-03-01'
        post_data['ci'] = '99001122'
        resp = self.client.post(url, data=post_data)
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Bebé Futuro")
        self.assertIn('HX-Trigger', resp.headers)
        self.assertTrue(Paciente.objects.filter(ci='99001122').exists())

        # 4. Usuario sin permiso 'pacientes.add_paciente' es rechazado con 403
        self.client.force_login(self.user_solo_vacunador)
        resp = self.client.post(url, data=post_data)
        self.assertEqual(resp.status_code, 403)

    def test_selector_catalogo_para_fecha_sin_configuracion_y_proxima_fecha(self):
        """Selector detecta cuando no hay configuración para una fecha y obtiene la próxima desde BD."""
        # Al 01/09/2026 (antes del 07/09/2026) no hay configuración
        data = obtener_catalogo_disponible_para_paciente(self.paciente_bebe, date(2026, 9, 1))
        self.assertFalse(data['tiene_configuracion'])
        self.assertEqual(data['proxima_vigencia_desde'], date(2026, 9, 7))

        # Al 07/09/2026 ya hay configuración
        data_vigente = obtener_catalogo_disponible_para_paciente(self.paciente_bebe, date(2026, 9, 7))
        self.assertTrue(data_vigente['tiene_configuracion'])
        self.assertIsNone(data_vigente['proxima_vigencia_desde'])

    def test_selector_catalogo_filtra_esquemas_por_edad(self):
        """El selector separa grupos etarios compatibles y grupos especiales."""
        # Bebé de 8 meses al 07/09/2026
        data_bebe = obtener_catalogo_disponible_para_paciente(self.paciente_bebe, date(2026, 9, 7))
        grupos_codigos_bebe = [g['grupo'].codigo for g in data_bebe['grupos_etarios']]
        self.assertIn("MENOR_1", grupos_codigos_bebe)
        self.assertNotIn("4_ANIOS", grupos_codigos_bebe)
        self.assertNotIn("MAYOR_60", grupos_codigos_bebe)

        # Niña de 4 años al 07/09/2026
        data_nina = obtener_catalogo_disponible_para_paciente(self.paciente_sin_ci, date(2026, 9, 7))
        grupos_codigos_nina = [g['grupo'].codigo for g in data_nina['grupos_etarios']]
        self.assertIn("4_ANIOS", grupos_codigos_nina)
        self.assertNotIn("MENOR_1", grupos_codigos_nina)

        # Grupos especiales separados (sin rango etario)
        grupos_esp_codigos = [g['grupo'].codigo for g in data_bebe['grupos_especiales']]
        self.assertIn("POBLACION_NO_OBJETO", grupos_esp_codigos)
        self.assertIn("COVID", grupos_esp_codigos)

    def test_guardado_multiple_atencion_y_reutilizacion(self):
        """
        Prueba el flujo de guardado de múltiples intervenciones vía POST HTMX
        y la posterior adición de una nueva dosis sobre la misma atención.
        """
        self.client.force_login(self.user_registrador)
        url = reverse('vacunacion:registro_guardar_atencion')

        esq_ipv = EsquemaProgramatico.objects.get(
            grupo_version__grupo_poblacional__codigo="MENOR_1",
            dosis__intervencion__codigo="IPV",
            dosis__codigo="1RA"
        )
        esq_penta = EsquemaProgramatico.objects.get(
            grupo_version__grupo_poblacional__codigo="MENOR_1",
            dosis__intervencion__codigo="PENTA",
            dosis__codigo="1RA"
        )
        esq_neumo = EsquemaProgramatico.objects.get(
            grupo_version__grupo_poblacional__codigo="MENOR_1",
            dosis__intervencion__codigo="NEUMOCOCICA",
            dosis__codigo="1RA"
        )

        # 1. Guardar 3 dosis simultáneamente
        post_data = {
            'paciente_id': self.paciente_bebe.id,
            'fecha_atencion': '2026-09-07',
            'esquemas': [esq_ipv.id, esq_penta.id, esq_neumo.id],
            'observaciones': 'Primera dosis del lactante'
        }
        resp = self.client.post(url, data=post_data)
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Atención registrada exitosamente")
        self.assertEqual(resp.headers.get('HX-Trigger'), 'atencionGuardada')

        # Verificar en base de datos: 1 atención y 3 aplicaciones
        self.assertEqual(AtencionVacunacion.objects.filter(paciente=self.paciente_bebe).count(), 1)
        atencion = AtencionVacunacion.objects.get(paciente=self.paciente_bebe)
        self.assertEqual(atencion.aplicaciones.count(), 3)

        # 2. Agregar una cuarta dosis (ROTAVIRUS 1RA) en una segunda operación sobre el mismo día
        esq_rota = EsquemaProgramatico.objects.get(
            grupo_version__grupo_poblacional__codigo="MENOR_1",
            dosis__intervencion__codigo="ROTAVIRUS",
            dosis__codigo="1RA"
        )
        post_data_2 = {
            'paciente_id': self.paciente_bebe.id,
            'fecha_atencion': '2026-09-07',
            'esquemas': [esq_rota.id],
        }
        resp2 = self.client.post(url, data=post_data_2)
        self.assertEqual(resp2.status_code, 200)

        # Sigue existiendo exactamente 1 atención y ahora 4 aplicaciones
        self.assertEqual(AtencionVacunacion.objects.filter(paciente=self.paciente_bebe).count(), 1)
        atencion.refresh_from_db()
        self.assertEqual(atencion.aplicaciones.count(), 4)

    def test_dosis_ya_registrada_aparece_deshabilitada(self):
        """Una dosis ya aplicada en el día aparece como ya registrada en el panel."""
        self.client.force_login(self.user_registrador)
        esq_ipv = EsquemaProgramatico.objects.get(
            grupo_version__grupo_poblacional__codigo="MENOR_1",
            dosis__intervencion__codigo="IPV",
            dosis__codigo="1RA"
        )

        registrar_atencion_vacunacion(
            paciente=self.paciente_bebe,
            fecha_atencion=date(2026, 9, 7),
            esquemas=[esq_ipv],
            usuario=self.user_registrador
        )

        # Consultar el panel HTMX del paciente
        url = reverse('vacunacion:registro_paciente_panel')
        resp = self.client.get(f"{url}?paciente_id={self.paciente_bebe.id}&fecha_atencion=2026-09-07")
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "disabled")
        self.assertContains(resp, "Registrada")

    def test_tabla_registro_dia_y_detalle_modal(self):
        """Verifica la tabla de atenciones del día y el modal de detalle de aplicaciones."""
        self.client.force_login(self.user_registrador)
        esq_ipv = EsquemaProgramatico.objects.get(
            grupo_version__grupo_poblacional__codigo="MENOR_1",
            dosis__intervencion__codigo="IPV",
            dosis__codigo="1RA"
        )

        atencion, _ = registrar_atencion_vacunacion(
            paciente=self.paciente_bebe,
            fecha_atencion=date(2026, 9, 7),
            esquemas=[esq_ipv],
            usuario=self.user_registrador
        )

        # 1. Tabla del Registro del Día
        url_tabla = reverse('vacunacion:registro_atenciones_dia')
        resp_tabla = self.client.get(f"{url_tabla}?fecha_atencion=2026-09-07")
        self.assertEqual(resp_tabla.status_code, 200)
        self.assertContains(resp_tabla, "Hora registro")
        self.assertContains(resp_tabla, "Creada por")
        self.assertContains(resp_tabla, "Lucas Aramayo")
        self.assertContains(resp_tabla, "IPV")

        # 2. Modal de Detalle
        url_detalle = reverse('vacunacion:registro_detalle_atencion', kwargs={'pk': atencion.pk})
        resp_detalle = self.client.get(url_detalle)
        self.assertEqual(resp_detalle.status_code, 200)
        self.assertContains(resp_detalle, "Detalle de Atención")
        self.assertContains(resp_detalle, "registrador_full")
        self.assertContains(resp_detalle, "Menores de 1 año")

    def test_post_manipulado_esquema_incompatible_etariamente(self):
        """Si un usuario manipula el POST enviando un esquema de otra edad, el servicio y vista lo rechazan."""
        self.client.force_login(self.user_registrador)
        url = reverse('vacunacion:registro_guardar_atencion')

        # Paciente bebé de 8 meses intentando recibir dosis exclusiva de 4 años (SRP 2DA)
        esq_srp_4a = EsquemaProgramatico.objects.get(
            grupo_version__grupo_poblacional__codigo="4_ANIOS",
            dosis__intervencion__codigo="SRP",
            dosis__codigo="2DA"
        )

        post_data = {
            'paciente_id': self.paciente_bebe.id,
            'fecha_atencion': '2026-09-07',
            'esquemas': [esq_srp_4a.id]
        }
        resp = self.client.post(url, data=post_data)
        self.assertEqual(resp.status_code, 422)
        self.assertContains(resp, "Incompatibilidad etaria", status_code=422)
        self.assertEqual(AtencionVacunacion.objects.filter(paciente=self.paciente_bebe).count(), 0)

    def test_post_sin_esquemas_lista_vacia(self):
        """Un intento de guardar sin seleccionar intervenciones es rechazado con mensaje amigable."""
        self.client.force_login(self.user_registrador)
        url = reverse('vacunacion:registro_guardar_atencion')

        post_data = {
            'paciente_id': self.paciente_bebe.id,
            'fecha_atencion': '2026-09-07',
            'esquemas': []
        }
        resp = self.client.post(url, data=post_data)
        self.assertEqual(resp.status_code, 422)
        self.assertContains(resp, "Seleccione al menos una intervención", status_code=422)
        self.assertEqual(AtencionVacunacion.objects.filter(paciente=self.paciente_bebe).count(), 0)

    def test_post_manipulado_misma_dosis_bajo_dos_esquemas(self):
        """Si se envían dos esquemas que referencian a la misma DosisIntervencion, se rechaza atómicamente."""
        self.client.force_login(self.user_registrador)
        url = reverse('vacunacion:registro_guardar_atencion')

        # Esquema A: IPV 1RA en Menores de 1 año
        esq_a = EsquemaProgramatico.objects.get(
            grupo_version__grupo_poblacional__codigo="MENOR_1",
            dosis__intervencion__codigo="IPV",
            dosis__codigo="1RA"
        )
        # Esquema B: Crear temporalmente esquema para la misma dosis en Población No Objeto
        version_pno = GrupoPoblacionalVersion.objects.get(
            grupo_poblacional__codigo="POBLACION_NO_OBJETO"
        )
        esq_b = EsquemaProgramatico.objects.create(
            grupo_version=version_pno,
            dosis=esq_a.dosis,
            vigente_desde=date(2026, 9, 7)
        )

        post_data = {
            'paciente_id': self.paciente_bebe.id,
            'fecha_atencion': '2026-09-07',
            'esquemas': [esq_a.id, esq_b.id]
        }
        resp = self.client.post(url, data=post_data)
        self.assertEqual(resp.status_code, 422)
        self.assertContains(resp, "está duplicada", status_code=422)
        self.assertEqual(AtencionVacunacion.objects.filter(paciente=self.paciente_bebe).count(), 0)

    def test_permisos_post_manipulados_directos(self):
        """Verifica que usuarios sin permisos específicos reciban 403 Forbidden al hacer POST directo."""
        # 1. Sin add_atencionvacunacion -> 403 en guardar atención
        self.client.force_login(self.user_sin_permiso)
        url_guardar = reverse('vacunacion:registro_guardar_atencion')
        resp = self.client.post(url_guardar, data={'paciente_id': self.paciente_bebe.id})
        self.assertEqual(resp.status_code, 403)

        # 2. Sin add_paciente -> 403 en crear paciente
        self.client.force_login(self.user_solo_vacunador)
        url_crear_paciente = reverse('vacunacion:registro_crear_paciente')
        resp = self.client.post(url_crear_paciente, data={'nombres': 'Test'})
        self.assertEqual(resp.status_code, 403)






