from datetime import date, timedelta
import io
import openpyxl
from django.test import TestCase
from django.urls import reverse
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.utils import timezone

from apps.pacientes.models import Paciente, SexoChoices
from apps.vacunacion.models import (
    GrupoPoblacional,
    Intervencion,
    DosisIntervencion,
    EsquemaProgramatico
)
from apps.vacunacion.services import (
    cargar_catalogo_programatico_inicial,
    registrar_atencion_vacunacion
)
from apps.reportes.selectors import obtener_reporte_vacunacion


class ReportesVacunacionTests(TestCase):
    """
    Suite completa de pruebas unitarias e integrales para el módulo de Reportes y Estadísticas Operativas (Fase 06).
    """
    def setUp(self):
        self.User = get_user_model()
        self.hoy = timezone.localdate() if hasattr(timezone, 'localdate') else timezone.now().date()
        self.ayer = self.hoy - timedelta(days=1)
        self.hace_10_dias = self.hoy - timedelta(days=10)

        # Usuarios
        self.user_reportes = self.User.objects.create_user(
            username='user_reportes',
            password='password123'
        )
        perm_view = Permission.objects.get(codename='view_atencionvacunacion')
        perm_add = Permission.objects.get(codename='add_atencionvacunacion')
        self.user_reportes.user_permissions.add(perm_view, perm_add)

        self.user_sin_permiso = self.User.objects.create_user(
            username='user_sin_permiso_reportes',
            password='password123'
        )

        # Cargar catálogo con vigencia de hace 1 año
        cargar_catalogo_programatico_inicial(
            vigente_desde=self.hoy - timedelta(days=365),
            usuario=self.user_reportes,
            nombre_version="Catálogo Test Reportes 2026",
            dry_run=False
        )

        # Paciente A (Masculino, 6 meses de edad)
        self.paciente_a = Paciente.objects.create(
            ci="1001001",
            nombres="Lucas",
            primer_apellido="Aramayo",
            fecha_nacimiento=self.hoy - timedelta(days=180),
            sexo=SexoChoices.MASCULINO
        )

        # Paciente B (Femenino, 4 meses de edad)
        self.paciente_b = Paciente.objects.create(
            ci="2002002",
            nombres="Elena",
            primer_apellido="Quispe",
            fecha_nacimiento=self.hoy - timedelta(days=120),
            sexo=SexoChoices.FEMENINO
        )

        # Paciente Peligroso con intento de formula injection en nombre y CI
        self.paciente_inyeccion = Paciente.objects.create(
            ci="+591778899",
            nombres="=SUM(A1:A10)",
            primer_apellido="@Hacker",
            fecha_nacimiento=self.hoy - timedelta(days=90),
            sexo=SexoChoices.MASCULINO
        )

    def test_permisos_y_control_de_acceso(self):
        """Verifica control de acceso en vista principal y endpoints de exportación."""
        url_reporte = reverse('reportes:reporte_vacunacion')
        url_csv = reverse('reportes:exportar_csv')
        url_excel = reverse('reportes:exportar_excel')

        # 1. Anónimo -> Redirige a login (302)
        for url in [url_reporte, url_csv, url_excel]:
            resp = self.client.get(url)
            self.assertEqual(resp.status_code, 302, f"Fallo en {url}")

        # 2. Sin permiso -> 403 Forbidden
        self.client.force_login(self.user_sin_permiso)
        for url in [url_reporte, url_csv, url_excel]:
            resp = self.client.get(url)
            self.assertEqual(resp.status_code, 403, f"Fallo en {url}")

        # 3. Con permiso -> 200 OK
        self.client.force_login(self.user_reportes)
        resp_rep = self.client.get(url_reporte)
        self.assertEqual(resp_rep.status_code, 200)
        self.assertContains(resp_rep, "Reportes de Vacunación")

    def test_contadores_semanticos_globales(self):
        """
        Verifica la semántica de Atenciones, Dosis y Pacientes Únicos:
        Paciente A: Atención 1 con PENTA 1RA, IPV 1RA, NEUMO 1RA (3 dosis).
        Paciente B: Atención 2 con PENTA 1RA (1 dosis).
        Total sin filtro: 2 atenciones, 4 dosis, 2 pacientes.
        Total con filtro PENTA: 2 atenciones, 2 dosis, 2 pacientes.
        """
        esq_penta = EsquemaProgramatico.objects.get(grupo_version__grupo_poblacional__codigo="MENOR_1", dosis__intervencion__codigo="PENTA", dosis__codigo="1RA")
        esq_ipv = EsquemaProgramatico.objects.get(grupo_version__grupo_poblacional__codigo="MENOR_1", dosis__intervencion__codigo="IPV", dosis__codigo="1RA")
        esq_neumo = EsquemaProgramatico.objects.get(grupo_version__grupo_poblacional__codigo="MENOR_1", dosis__intervencion__codigo="NEUMOCOCICA", dosis__codigo="1RA")

        # Atención 1 (Paciente A)
        registrar_atencion_vacunacion(
            paciente=self.paciente_a,
            fecha_atencion=self.hoy,
            esquemas=[esq_penta, esq_ipv, esq_neumo],
            usuario=self.user_reportes
        )

        # Atención 2 (Paciente B)
        registrar_atencion_vacunacion(
            paciente=self.paciente_b,
            fecha_atencion=self.hoy,
            esquemas=[esq_penta],
            usuario=self.user_reportes
        )

        # Consulta sin filtro específico (todo hoy)
        data_total = obtener_reporte_vacunacion(fecha_desde=self.hoy, fecha_hasta=self.hoy)
        self.assertEqual(data_total['total_atenciones'], 2)
        self.assertEqual(data_total['total_dosis'], 4)
        self.assertEqual(data_total['total_pacientes'], 2)

        # Consulta filtrando por Pentavalente
        data_penta = obtener_reporte_vacunacion(
            fecha_desde=self.hoy,
            fecha_hasta=self.hoy,
            intervencion_id=esq_penta.dosis.intervencion.id
        )
        self.assertEqual(data_penta['total_atenciones'], 2)
        self.assertEqual(data_penta['total_dosis'], 2)
        self.assertEqual(data_penta['total_pacientes'], 2)

    def test_filtro_por_dosis_y_grupo(self):
        """Verifica que los filtros por dosis específica y grupo poblacional funcionen estrictamente."""
        esq_penta_1 = EsquemaProgramatico.objects.get(grupo_version__grupo_poblacional__codigo="MENOR_1", dosis__intervencion__codigo="PENTA", dosis__codigo="1RA")
        esq_penta_2 = EsquemaProgramatico.objects.get(grupo_version__grupo_poblacional__codigo="MENOR_1", dosis__intervencion__codigo="PENTA", dosis__codigo="2DA")
        grupo_menor_1 = GrupoPoblacional.objects.get(codigo="MENOR_1")

        registrar_atencion_vacunacion(
            paciente=self.paciente_a,
            fecha_atencion=self.ayer,
            esquemas=[esq_penta_1],
            usuario=self.user_reportes
        )
        registrar_atencion_vacunacion(
            paciente=self.paciente_a,
            fecha_atencion=self.hoy,
            esquemas=[esq_penta_2],
            usuario=self.user_reportes
        )

        # Filtrar solo 1RA dosis
        data_dosis1 = obtener_reporte_vacunacion(
            fecha_desde=self.ayer,
            fecha_hasta=self.hoy,
            dosis_id=esq_penta_1.dosis.id
        )
        self.assertEqual(data_dosis1['total_dosis'], 1)
        self.assertEqual(data_dosis1['detalle_qs'][0].dosis.codigo, "1RA")

        # Filtrar por Grupo Menores de 1 año
        data_grupo = obtener_reporte_vacunacion(
            fecha_desde=self.ayer,
            fecha_hasta=self.hoy,
            grupo_id=grupo_menor_1.id
        )
        self.assertEqual(data_grupo['total_dosis'], 2)

    def test_filtro_por_sexo_y_paciente(self):
        """Verifica filtros demográficos por sexo y por paciente seleccionado."""
        esq_bcg = EsquemaProgramatico.objects.get(grupo_version__grupo_poblacional__codigo="MENOR_1", dosis__intervencion__codigo="BCG", dosis__codigo="UNICA")

        registrar_atencion_vacunacion(paciente=self.paciente_a, fecha_atencion=self.hoy, esquemas=[esq_bcg], usuario=self.user_reportes) # Masculino
        registrar_atencion_vacunacion(paciente=self.paciente_b, fecha_atencion=self.hoy, esquemas=[esq_bcg], usuario=self.user_reportes) # Femenino

        # Filtrar Sexo Femenino
        data_f = obtener_reporte_vacunacion(fecha_desde=self.hoy, fecha_hasta=self.hoy, sexo='F')
        self.assertEqual(data_f['total_dosis'], 1)
        self.assertEqual(data_f['total_pacientes'], 1)
        self.assertEqual(data_f['detalle_qs'][0].atencion.paciente.pk, self.paciente_b.pk)

        # Filtrar por Paciente A
        data_p_a = obtener_reporte_vacunacion(fecha_desde=self.hoy, fecha_hasta=self.hoy, paciente_id=self.paciente_a.id)
        self.assertEqual(data_p_a['total_dosis'], 1)
        self.assertEqual(data_p_a['detalle_qs'][0].atencion.paciente.pk, self.paciente_a.pk)

    def test_validaciones_de_rango_temporal(self):
        """Verifica rechazo controlado de rango inválido y fechas futuras."""
        # 1. Desde > Hasta
        data_invalido = obtener_reporte_vacunacion(fecha_desde=self.hoy, fecha_hasta=self.ayer)
        self.assertEqual(data_invalido['error_rango_fechas'], "La fecha Desde no puede ser posterior a la fecha Hasta.")
        self.assertEqual(data_invalido['total_dosis'], 0)

        # 2. Fecha futura
        manana = self.hoy + timedelta(days=1)
        data_futuro = obtener_reporte_vacunacion(fecha_desde=self.hoy, fecha_hasta=manana)
        self.assertEqual(data_futuro['error_rango_fechas'], "El rango de fechas no puede contener fechas futuras.")

        # 3. En la vista HTTP
        self.client.force_login(self.user_reportes)
        resp = self.client.get(f"{reverse('reportes:reporte_vacunacion')}?fecha_desde={self.hoy}&fecha_hasta={self.ayer}")
        self.assertContains(resp, "La fecha Desde no puede ser posterior a la fecha Hasta.")

    def test_resumenes_por_intervencion_dosis_y_grupo(self):
        """Verifica la correcta agregación en los resúmenes por intervención, dosis y grupo poblacional."""
        esq_penta = EsquemaProgramatico.objects.get(grupo_version__grupo_poblacional__codigo="MENOR_1", dosis__intervencion__codigo="PENTA", dosis__codigo="1RA")
        esq_ipv = EsquemaProgramatico.objects.get(grupo_version__grupo_poblacional__codigo="MENOR_1", dosis__intervencion__codigo="IPV", dosis__codigo="1RA")

        registrar_atencion_vacunacion(
            paciente=self.paciente_a,
            fecha_atencion=self.hoy,
            esquemas=[esq_penta, esq_ipv],
            usuario=self.user_reportes
        )

        data = obtener_reporte_vacunacion(fecha_desde=self.hoy, fecha_hasta=self.hoy)
        self.assertEqual(len(data['resumen_intervenciones']), 2)
        self.assertEqual(len(data['resumen_dosis']), 2)
        self.assertEqual(len(data['resumen_grupos']), 1)
        self.assertEqual(data['resumen_grupos'][0]['cantidad'], 2)

    def test_exportacion_csv_exito_y_bom(self):
        """Verifica generación de CSV con headers correctos, UTF-8 BOM y datos filtrados."""
        esq_bcg = EsquemaProgramatico.objects.get(grupo_version__grupo_poblacional__codigo="MENOR_1", dosis__intervencion__codigo="BCG", dosis__codigo="UNICA")
        registrar_atencion_vacunacion(paciente=self.paciente_a, fecha_atencion=self.hoy, esquemas=[esq_bcg], usuario=self.user_reportes)

        self.client.force_login(self.user_reportes)
        url_csv = reverse('reportes:exportar_csv')
        resp = self.client.get(f"{url_csv}?fecha_desde={self.hoy}&fecha_hasta={self.hoy}")

        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp['Content-Type'], 'text/csv; charset=utf-8')
        self.assertIn('attachment; filename="reporte_vacunacion_', resp['Content-Disposition'])

        # Verificar presencia de BOM UTF-8 (\xef\xbb\xbf)
        content_bytes = resp.content
        self.assertTrue(content_bytes.startswith(b'\xef\xbb\xbf'))

        # Decodificar y comprobar datos
        csv_text = content_bytes.decode('utf-8')
        self.assertIn("Lucas Aramayo", csv_text)
        self.assertIn("Vacuna BCG", csv_text)
        self.assertIn("1001001", csv_text)

    def test_exportacion_excel_xlsx_exito_y_estructura(self):
        """Verifica generación de archivo Microsoft Excel (.xlsx) con hojas Resumen y Detalle."""
        esq_bcg = EsquemaProgramatico.objects.get(grupo_version__grupo_poblacional__codigo="MENOR_1", dosis__intervencion__codigo="BCG", dosis__codigo="UNICA")
        registrar_atencion_vacunacion(paciente=self.paciente_a, fecha_atencion=self.hoy, esquemas=[esq_bcg], usuario=self.user_reportes)

        self.client.force_login(self.user_reportes)
        url_excel = reverse('reportes:exportar_excel')
        resp = self.client.get(f"{url_excel}?fecha_desde={self.hoy}&fecha_hasta={self.hoy}")

        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp['Content-Type'], 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
        self.assertIn('attachment; filename="reporte_vacunacion_', resp['Content-Disposition'])

        # Cargar libro con openpyxl desde el contenido binario
        wb = openpyxl.load_workbook(io.BytesIO(resp.content))
        self.assertIn("Resumen", wb.sheetnames)
        self.assertIn("Detalle", wb.sheetnames)

        ws_resumen = wb["Resumen"]
        self.assertIn("SISTEMA DE REGISTRO DE VACUNACIÓN", ws_resumen['A1'].value)

        ws_detalle = wb["Detalle"]
        self.assertEqual(ws_detalle['A1'].value, "Fecha")
        self.assertEqual(ws_detalle['D1'].value, "Paciente")
        self.assertEqual(ws_detalle['D2'].value, "Lucas Aramayo")

    def test_seguridad_contra_formula_injection_csv_y_excel(self):
        """Verifica que textos con caracteres '=', '+', '-', '@' sean neutralizados en CSV y Excel."""
        esq_bcg = EsquemaProgramatico.objects.get(grupo_version__grupo_poblacional__codigo="MENOR_1", dosis__intervencion__codigo="BCG", dosis__codigo="UNICA")
        registrar_atencion_vacunacion(
            paciente=self.paciente_inyeccion,
            fecha_atencion=self.hoy,
            esquemas=[esq_bcg],
            usuario=self.user_reportes
        )

        self.client.force_login(self.user_reportes)

        # 1. Comprobar CSV
        resp_csv = self.client.get(f"{reverse('reportes:exportar_csv')}?fecha_desde={self.hoy}&fecha_hasta={self.hoy}")
        csv_text = resp_csv.content.decode('utf-8')
        # '=SUM(A1:A10)' debe estar neutralizado como ''=SUM(A1:A10)'
        self.assertIn("'=SUM(A1:A10)", csv_text)
        self.assertIn("'+591778899", csv_text)

        # 2. Comprobar Excel
        resp_excel = self.client.get(f"{reverse('reportes:exportar_excel')}?fecha_desde={self.hoy}&fecha_hasta={self.hoy}")
        wb = openpyxl.load_workbook(io.BytesIO(resp_excel.content))
        ws_detalle = wb["Detalle"]
        val_paciente = ws_detalle.cell(row=2, column=4).value
        val_ci = ws_detalle.cell(row=2, column=3).value
        self.assertTrue(val_paciente.startswith("'=SUM") or val_paciente.startswith("'"))
        self.assertTrue(val_ci.startswith("'+591"))

    def test_endpoints_htmx_dosis_y_busqueda(self):
        """Verifica los endpoints auxiliares HTMX para actualización de dosis y búsqueda de pacientes."""
        self.client.force_login(self.user_reportes)

        # 1. Dosis dependientes de PENTA
        penta = Intervencion.objects.get(codigo="PENTA")
        url_dosis = f"{reverse('reportes:dosis_opciones')}?intervencion={penta.id}"
        resp_dosis = self.client.get(url_dosis)
        self.assertEqual(resp_dosis.status_code, 200)
        self.assertContains(resp_dosis, "1ra Dosis")
        self.assertContains(resp_dosis, "PENTA - 1RA")

        # 2. Búsqueda de pacientes en reporte
        url_busqueda = f"{reverse('reportes:buscar_pacientes')}?q=Lucas"
        resp_busqueda = self.client.get(url_busqueda)
        self.assertEqual(resp_busqueda.status_code, 200)
        self.assertContains(resp_busqueda, "Lucas Aramayo")
