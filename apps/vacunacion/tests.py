import json
from datetime import date
from django.test import TestCase, Client
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models import ProtectedError
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.urls import reverse

from apps.vacunacion.models import (
    Intervencion,
    TipoIntervencion,
    DosisIntervencion,
    GrupoPoblacional,
    GrupoPoblacionalVersion,
    EsquemaProgramatico
)
from apps.vacunacion.validators import (
    validar_intervalo_vigencia,
    validar_rango_edades,
    validar_contencion_temporal_esquema,
    validar_solapamiento_versiones_grupo,
    validar_solapamiento_esquemas,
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
    validar_archivo_catalogo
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
    obtener_versiones_grupo_vigentes_en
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

