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


# ==============================================================================
# PRUEBAS DE SERVICIOS, CICLO DE VIDA Y VISTAS DE PACIENTES (FASE 09.2)
# ==============================================================================

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission, Group
from django.urls import reverse
from apps.pacientes.services import (
    crear_paciente,
    editar_paciente,
    eliminar_paciente,
    desactivar_paciente,
    reactivar_paciente,
)
from apps.accounts.services_perfiles import configurar_perfiles_operativos
from apps.vacunacion.models import (
    GrupoPoblacional,
    GrupoPoblacionalVersion,
    Intervencion,
    DosisIntervencion,
    EsquemaProgramatico,
    AtencionVacunacion,
)
from apps.vacunacion.services import registrar_atencion_vacunacion

User = get_user_model()


class GestionPacientesYTarjetasTests(TestCase):
    def setUp(self):
        # Configurar perfiles operativos
        configurar_perfiles_operativos()

        # Crear usuarios para pruebas
        self.admin_user = User.objects.create_user(
            username='admin_test',
            password='password123',
            first_name='Admin',
            last_name='Sistema'
        )
        grupo_admin = Group.objects.get(name='Administrador')
        self.admin_user.groups.add(grupo_admin)

        self.registrador_user = User.objects.create_user(
            username='registrador_test',
            password='password123',
            first_name='Registrador',
            last_name='Clinico'
        )
        grupo_reg = Group.objects.get(name='Registrador')
        self.registrador_user.groups.add(grupo_reg)

        self.consulta_user = User.objects.create_user(
            username='consulta_test',
            password='password123',
            first_name='Auditor',
            last_name='Consulta'
        )
        grupo_con = Group.objects.get(name='Consulta y Reportes')
        self.consulta_user.groups.add(grupo_con)

        self.sin_permisos_user = User.objects.create_user(
            username='sin_permisos_test',
            password='password123'
        )

        # Crear catálogo base para atención
        self.grupo = GrupoPoblacional.objects.create(
            codigo="MENOR_1A",
            nombre="Menores de 1 año",
            orden=1
        )
        self.version = GrupoPoblacionalVersion.objects.create(
            grupo_poblacional=self.grupo,
            nombre_version="Norma 2026",
            edad_minima_meses=0,
            edad_maxima_meses=11,
            vigente_desde=date(2026, 1, 1)
        )
        self.intervencion = Intervencion.objects.create(
            codigo="BCG",
            nombre="Vacuna BCG",
            nombre_corto="BCG",
            tipo="VACUNA",
            orden=1
        )
        self.dosis = DosisIntervencion.objects.create(
            intervencion=self.intervencion,
            codigo="UNICA",
            nombre="Única",
            orden=1
        )
        self.esquema = EsquemaProgramatico.objects.create(
            grupo_version=self.version,
            dosis=self.dosis,
            vigente_desde=date(2026, 1, 1)
        )

    # --------------------------------------------------------------------------
    # OBJETIVO 1: TARJETAS DE MÓDULOS EN PANEL PRINCIPAL
    # --------------------------------------------------------------------------
    def test_tarjetas_dashboard_navegan_a_destinos_correctos(self):
        """Las cuatro tarjetas del panel contienen enlaces nombrados válidos y responden 200 OK."""
        self.client.force_login(self.admin_user)
        response = self.client.get(reverse('core:dashboard'))
        self.assertEqual(response.status_code, 200)

        # 1. Registro Diario
        url_reg = reverse('vacunacion:registro_diario')
        self.assertContains(response, f'href="{url_reg}"')
        resp_reg = self.client.get(url_reg)
        self.assertEqual(resp_reg.status_code, 200)

        # 2. Pacientes
        url_pac = reverse('pacientes:lista')
        self.assertContains(response, f'href="{url_pac}"')
        resp_pac = self.client.get(url_pac)
        self.assertEqual(resp_pac.status_code, 200)

        # 3. Reportes
        url_rep = reverse('reportes:reporte_vacunacion')
        self.assertContains(response, f'href="{url_rep}"')
        resp_rep = self.client.get(url_rep)
        self.assertEqual(resp_rep.status_code, 200)

        # 4. Administración
        url_adm = reverse('usuarios:lista')
        self.assertContains(response, f'href="{url_adm}"')
        resp_adm = self.client.get(url_adm)
        self.assertEqual(resp_adm.status_code, 200)

    def test_tarjetas_dashboard_respetan_permisos(self):
        """Un usuario sin permisos administrativos no ve la tarjeta de Administración."""
        self.client.force_login(self.consulta_user)
        response = self.client.get(reverse('core:dashboard'))
        self.assertEqual(response.status_code, 200)

        url_pac = reverse('pacientes:lista')
        url_rep = reverse('reportes:reporte_vacunacion')
        url_adm = reverse('usuarios:lista')

        self.assertContains(response, f'href="{url_pac}"')
        self.assertContains(response, f'href="{url_rep}"')
        self.assertNotContains(response, f'href="{url_adm}"')

    # --------------------------------------------------------------------------
    # OBJETIVO 2: GESTIÓN DE PACIENTES - SERVICIOS Y REGLAS DE NEGOCIO
    # --------------------------------------------------------------------------
    def test_creacion_paciente_servicio(self):
        """Crear paciente mediante servicio asigna autoría y normaliza campos."""
        paciente = crear_paciente(
            nombres="  Mario  ",
            primer_apellido="  Gutierrez  ",
            segundo_apellido="  Paz  ",
            ci=" 987654 ",
            fecha_nacimiento=date(2025, 6, 1),
            sexo=SexoChoices.MASCULINO,
            celular=" 71234567 ",
            usuario=self.admin_user
        )
        self.assertEqual(paciente.nombres, "Mario")
        self.assertEqual(paciente.primer_apellido, "Gutierrez")
        self.assertEqual(paciente.segundo_apellido, "Paz")
        self.assertEqual(paciente.ci, "987654")
        self.assertEqual(paciente.celular, "71234567")
        self.assertTrue(paciente.activo)
        self.assertEqual(paciente.creado_por, self.admin_user)
        self.assertEqual(paciente.modificado_por, self.admin_user)

    def test_edicion_paciente_servicio_y_unicidad_ci(self):
        """La edición permite modificar datos, valida unicidad de CI y actualiza modificado_por."""
        p1 = crear_paciente(
            nombres="Pedro",
            primer_apellido="Alvarez",
            fecha_nacimiento=date(2024, 1, 1),
            sexo=SexoChoices.MASCULINO,
            ci="112233",
            usuario=self.admin_user
        )
        p2 = crear_paciente(
            nombres="Sofia",
            primer_apellido="Castro",
            fecha_nacimiento=date(2024, 2, 1),
            sexo=SexoChoices.FEMENINO,
            ci="445566",
            usuario=self.admin_user
        )

        # Editar p1 con su mismo CI es válido
        p1_mod = editar_paciente(
            paciente=p1,
            nombres="Pedro Pablo",
            primer_apellido="Alvarez",
            segundo_apellido="Ramos",
            ci="112233",
            fecha_nacimiento=date(2024, 1, 1),
            sexo=SexoChoices.MASCULINO,
            usuario=self.registrador_user
        )
        self.assertEqual(p1_mod.nombre_completo, "Pedro Pablo Alvarez Ramos")
        self.assertEqual(p1_mod.modificado_por, self.registrador_user)
        self.assertEqual(p1_mod.creado_por, self.admin_user)

        # Intentar asignar a p1 el CI de p2 es rechazado
        with self.assertRaises(ValidationError):
            editar_paciente(
                paciente=p1,
                nombres="Pedro Pablo",
                primer_apellido="Alvarez",
                ci="445566",
                fecha_nacimiento=date(2024, 1, 1),
                sexo=SexoChoices.MASCULINO,
                usuario=self.registrador_user
            )

    def test_eliminacion_paciente_sin_historial_es_fisica(self):
        """Un paciente sin atenciones ni aplicaciones se elimina físicamente de la base de datos."""
        paciente = crear_paciente(
            nombres="Sin",
            primer_apellido="Historial",
            fecha_nacimiento=date(2026, 1, 1),
            sexo=SexoChoices.FEMENINO,
            usuario=self.admin_user
        )
        paciente_id = paciente.id
        exito, msg = eliminar_paciente(paciente, usuario=self.admin_user)
        self.assertTrue(exito)
        self.assertFalse(Paciente.objects.filter(id=paciente_id).exists())

    def test_eliminacion_paciente_con_historial_es_rechazada(self):
        """Un paciente con atención registrada no puede eliminarse físicamente."""
        paciente = crear_paciente(
            nombres="Con",
            primer_apellido="Historial",
            fecha_nacimiento=date(2026, 1, 1),
            sexo=SexoChoices.MASCULINO,
            usuario=self.admin_user
        )
        # Registrar atención clínica
        registrar_atencion_vacunacion(
            paciente=paciente,
            fecha_atencion=date(2026, 1, 15),
            esquemas=[self.esquema],
            usuario=self.admin_user
        )

        with self.assertRaises(ValidationError):
            eliminar_paciente(paciente, usuario=self.admin_user)

        # El paciente y sus atenciones siguen intactos
        self.assertTrue(Paciente.objects.filter(id=paciente.id).exists())
        self.assertEqual(paciente.atenciones.count(), 1)

    def test_desactivacion_y_reactivacion_paciente(self):
        """Desactivar y reactivar preserva el ID, historial y registra auditoría."""
        paciente = crear_paciente(
            nombres="Lucia",
            primer_apellido="Mendez",
            fecha_nacimiento=date(2026, 1, 1),
            sexo=SexoChoices.FEMENINO,
            usuario=self.admin_user
        )
        p_id = paciente.id

        # 1. Desactivar
        p_inactivo = desactivar_paciente(paciente, usuario=self.admin_user)
        self.assertFalse(p_inactivo.activo)
        self.assertEqual(p_inactivo.desactivado_por, self.admin_user)
        self.assertIsNotNone(p_inactivo.desactivado_el)

        # 2. Reactivar
        p_activo = reactivar_paciente(p_inactivo, usuario=self.admin_user)
        self.assertTrue(p_activo.activo)
        self.assertEqual(p_activo.id, p_id)
        self.assertEqual(p_activo.reactivado_por, self.admin_user)
        self.assertIsNotNone(p_activo.reactivado_el)

    def test_paciente_inactivo_no_aparece_en_busqueda_registro_diario(self):
        """Un paciente inactivo es excluido de la búsqueda operativa del Registro Diario."""
        p_activo = crear_paciente(
            nombres="Activo",
            primer_apellido="Operativo",
            fecha_nacimiento=date(2026, 1, 1),
            sexo=SexoChoices.MASCULINO,
            ci="777111",
            usuario=self.admin_user
        )
        p_inactivo = crear_paciente(
            nombres="Inactivo",
            primer_apellido="Suspendido",
            fecha_nacimiento=date(2026, 1, 1),
            sexo=SexoChoices.FEMENINO,
            ci="777222",
            usuario=self.admin_user
        )
        desactivar_paciente(p_inactivo, usuario=self.admin_user)

        self.client.force_login(self.registrador_user)
        resp = self.client.get(reverse('vacunacion:registro_buscar_pacientes') + '?q=777')
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Activo Operativo")
        self.assertNotContains(resp, "Inactivo Suspendido")

    def test_paciente_inactivo_rechaza_nuevas_atenciones(self):
        """No se pueden registrar nuevas atenciones para un paciente inactivo."""
        paciente = crear_paciente(
            nombres="Rechazo",
            primer_apellido="Atencion",
            fecha_nacimiento=date(2026, 1, 1),
            sexo=SexoChoices.MASCULINO,
            usuario=self.admin_user
        )
        desactivar_paciente(paciente, usuario=self.admin_user)

        with self.assertRaises(ValidationError):
            registrar_atencion_vacunacion(
                paciente=paciente,
                fecha_atencion=date(2026, 2, 1),
                esquemas=[self.esquema],
                usuario=self.admin_user
            )

    # --------------------------------------------------------------------------
    # OBJETIVO 2: PRUEBAS DE VISTAS Y PERMISOS DEL MÓDULO PACIENTES
    # --------------------------------------------------------------------------
    def test_listado_y_busqueda_pacientes_view(self):
        """El listado de pacientes responde y filtra por búsqueda textual y estado."""
        crear_paciente(
            nombres="Juan",
            primer_apellido="Perez",
            fecha_nacimiento=date(2024, 1, 1),
            sexo=SexoChoices.MASCULINO,
            ci="889900",
            usuario=self.admin_user
        )
        p_inactivo = crear_paciente(
            nombres="Maria",
            primer_apellido="Perez",
            fecha_nacimiento=date(2024, 1, 1),
            sexo=SexoChoices.FEMENINO,
            ci="889911",
            usuario=self.admin_user
        )
        desactivar_paciente(p_inactivo, usuario=self.admin_user)

        self.client.force_login(self.admin_user)

        # 1. Listado por defecto (Solo activos)
        resp = self.client.get(reverse('pacientes:lista'))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Juan Perez")
        self.assertNotContains(resp, "Maria Perez")

        # 2. Listado con filtro de inactivos
        resp_inact = self.client.get(reverse('pacientes:lista') + '?estado=inactivos')
        self.assertEqual(resp_inact.status_code, 200)
        self.assertContains(resp_inact, "Maria Perez")
        self.assertNotContains(resp_inact, "Juan Perez")

        # 3. Búsqueda por CI
        resp_q = self.client.get(reverse('pacientes:lista') + '?q=889900')
        self.assertEqual(resp_q.status_code, 200)
        self.assertContains(resp_q, "Juan Perez")

    def test_creacion_paciente_view(self):
        """La vista de creación guarda el paciente y redirige a su detalle."""
        self.client.force_login(self.admin_user)
        data = {
            'nombres': 'Raquel',
            'primer_apellido': 'Suarez',
            'segundo_apellido': '',
            'ci': '543210',
            'fecha_nacimiento': '2025-05-15',
            'sexo': 'F',
            'celular': '78901234'
        }
        resp = self.client.post(reverse('pacientes:crear'), data=data)
        self.assertEqual(resp.status_code, 302)
        nuevo_p = Paciente.objects.get(ci='543210')
        self.assertEqual(nuevo_p.nombre_completo, "Raquel Suarez")
        self.assertEqual(nuevo_p.creado_por, self.admin_user)

    def test_edicion_paciente_view(self):
        """La vista de edición modifica los datos del paciente."""
        paciente = crear_paciente(
            nombres="Original",
            primer_apellido="Apellido",
            fecha_nacimiento=date(2025, 1, 1),
            sexo=SexoChoices.MASCULINO,
            ci="654321",
            usuario=self.admin_user
        )
        self.client.force_login(self.admin_user)
        data = {
            'nombres': 'Modificado',
            'primer_apellido': 'Apellido',
            'segundo_apellido': 'Nuevo',
            'ci': '654321',
            'fecha_nacimiento': '2025-01-01',
            'sexo': 'M',
            'celular': '70001122'
        }
        resp = self.client.post(reverse('pacientes:editar', args=[paciente.pk]), data=data)
        self.assertEqual(resp.status_code, 302)
        paciente.refresh_from_db()
        self.assertEqual(paciente.nombres, "Modificado")
        self.assertEqual(paciente.segundo_apellido, "Nuevo")
        self.assertEqual(paciente.modificado_por, self.admin_user)

    def test_desactivar_y_reactivar_views(self):
        """Las vistas de desactivar y reactivar alternan el estado activo del paciente."""
        paciente = crear_paciente(
            nombres="Ciclo",
            primer_apellido="Vida",
            fecha_nacimiento=date(2025, 1, 1),
            sexo=SexoChoices.FEMENINO,
            usuario=self.admin_user
        )
        self.client.force_login(self.admin_user)

        # Desactivar
        resp_desact = self.client.post(reverse('pacientes:desactivar', args=[paciente.pk]))
        self.assertEqual(resp_desact.status_code, 302)
        paciente.refresh_from_db()
        self.assertFalse(paciente.activo)
        self.assertEqual(paciente.desactivado_por, self.admin_user)

        # Reactivar
        resp_react = self.client.post(reverse('pacientes:reactivar', args=[paciente.pk]))
        self.assertEqual(resp_react.status_code, 302)
        paciente.refresh_from_db()
        self.assertTrue(paciente.activo)
        self.assertEqual(paciente.reactivado_por, self.admin_user)

    def test_eliminar_paciente_view(self):
        """La vista de eliminación permanente rechaza al perfil Administrador (sin delete_paciente) y permite a superusuario."""
        p_sin = crear_paciente(
            nombres="Borrable",
            primer_apellido="Temporal",
            fecha_nacimiento=date(2025, 1, 1),
            sexo=SexoChoices.MASCULINO,
            usuario=self.admin_user
        )
        # El rol Administrador no cuenta con delete_paciente -> 403 Forbidden
        self.client.force_login(self.admin_user)
        resp_admin = self.client.post(reverse('pacientes:eliminar', args=[p_sin.pk]))
        self.assertEqual(resp_admin.status_code, 403)
        self.assertTrue(Paciente.objects.filter(pk=p_sin.pk).exists())

        # Un superusuario sí puede ejecutar la eliminación de un paciente sin historial
        superuser = User.objects.create_superuser(
            username='superuser_test',
            password='Password123!',
            email='super@test.com'
        )
        self.client.force_login(superuser)
        resp_del = self.client.post(reverse('pacientes:eliminar', args=[p_sin.pk]))
        self.assertEqual(resp_del.status_code, 302)
        self.assertFalse(Paciente.objects.filter(pk=p_sin.pk).exists())

    def test_permisos_usuario_no_autorizado_es_rechazado(self):
        """Un usuario sin permisos en pacientes recibe 403 Forbidden al intentar acceder."""
        self.client.force_login(self.sin_permisos_user)

        resp_list = self.client.get(reverse('pacientes:lista'))
        self.assertEqual(resp_list.status_code, 403)

        resp_crear = self.client.get(reverse('pacientes:crear'))
        self.assertEqual(resp_crear.status_code, 403)

