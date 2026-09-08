import sys
from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.management import call_command

from apps.accounts.services_perfiles import configurar_perfiles_operativos
from apps.accounts.services_usuarios import es_ultimo_administrador_activo

User = get_user_model()


class AccountsAuthTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.username = 'operador_salud'
        self.password = 'Vacunas2026!'
        self.user = User.objects.create_user(
            username=self.username,
            password=self.password,
            first_name='María',
            last_name='Condori'
        )
        self.login_url = reverse('accounts:login')
        self.logout_url = reverse('accounts:logout')
        self.dashboard_url = reverse('core:dashboard')

    def test_custom_user_creation(self):
        """Verificar la correcta creación del modelo de usuario personalizado."""
        self.assertEqual(str(self.user), "María Condori")
        self.assertTrue(self.user.is_active)
        self.assertFalse(self.user.is_staff)

    def test_login_page_renders_successfully(self):
        """La página de login debe responder con HTTP 200 y usar la plantilla correspondiente."""
        response = self.client.get(self.login_url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'accounts/login.html')

    def test_successful_login(self):
        """Un inicio de sesión con credenciales correctas redirige al dashboard."""
        response = self.client.post(self.login_url, {
            'username': self.username,
            'password': self.password
        })
        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, self.dashboard_url)

    def test_failed_login(self):
        """Un inicio de sesión con credenciales incorrectas muestra error y no redirige."""
        response = self.client.post(self.login_url, {
            'username': self.username,
            'password': 'WrongPassword123'
        })
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'accounts/login.html')
        messages = list(response.context['messages'])
        self.assertTrue(any("Credenciales incorrectas" in str(m) for m in messages))

    def test_logout(self):
        """El cierre de sesión invalida la sesión y redirige al login."""
        self.client.login(username=self.username, password=self.password)
        response = self.client.post(self.logout_url)
        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, self.login_url)


class PerfilesOperativosTests(TestCase):
    """Pruebas para los perfiles de usuario, roles y comando configurar_perfiles."""
    def setUp(self):
        self.client = Client()

    def test_configurar_perfiles_crea_grupos_y_es_idempotente(self):
        """El comando configurar_perfiles debe crear los 3 grupos y ejecutarse de forma idempotente."""
        # 1. Primera ejecución
        call_command('configurar_perfiles')
        
        grupo_admin = Group.objects.get(name='Administrador')
        grupo_reg = Group.objects.get(name='Registrador')
        grupo_cons = Group.objects.get(name='Consulta y Reportes')

        self.assertGreater(grupo_admin.permissions.count(), 20)
        self.assertGreater(grupo_reg.permissions.count(), 5)
        self.assertGreater(grupo_cons.permissions.count(), 2)

        # 2. Segunda ejecución (Idempotencia)
        call_command('configurar_perfiles')
        self.assertEqual(Group.objects.filter(name='Administrador').count(), 1)
        self.assertEqual(Group.objects.filter(name='Registrador').count(), 1)
        self.assertEqual(Group.objects.filter(name='Consulta y Reportes').count(), 1)

    def test_permisos_perfil_registrador(self):
        """El usuario Registrador puede acceder a registro diario e historial pero no a usuarios ni config."""
        configurar_perfiles_operativos()
        user_reg = User.objects.create_user(username='registrador_1', password='Password123!')
        user_reg.groups.add(Group.objects.get(name='Registrador'))

        self.client.force_login(user_reg)

        # 1. Puede acceder a Registro Diario e Historial
        resp_reg = self.client.get(reverse('vacunacion:registro_diario'))
        self.assertEqual(resp_reg.status_code, 200)

        resp_hist = self.client.get(reverse('vacunacion:historial_vacunacion'))
        self.assertEqual(resp_hist.status_code, 200)

        # 2. NO puede acceder a Configuración Programática PAI ni a Gestión de Usuarios
        resp_conf = self.client.get(reverse('vacunacion:configuracion_dashboard'))
        self.assertEqual(resp_conf.status_code, 403)

        resp_usr = self.client.get(reverse('usuarios:lista'))
        self.assertEqual(resp_usr.status_code, 403)

    def test_permisos_perfil_consulta_y_reportes(self):
        """El usuario Consulta y Reportes puede acceder a reportes e historial pero no a registro ni config."""
        configurar_perfiles_operativos()
        user_cons = User.objects.create_user(username='consulta_1', password='Password123!')
        user_cons.groups.add(Group.objects.get(name='Consulta y Reportes'))

        self.client.force_login(user_cons)

        # 1. Puede acceder a Historial y Reportes
        resp_hist = self.client.get(reverse('vacunacion:historial_vacunacion'))
        self.assertEqual(resp_hist.status_code, 200)

        resp_rep = self.client.get(reverse('reportes:reporte_vacunacion'))
        self.assertEqual(resp_rep.status_code, 200)

        resp_csv = self.client.get(reverse('reportes:exportar_csv'))
        self.assertEqual(resp_csv.status_code, 200)

        # 2. NO puede acceder a Registro Diario (requiere add_atencionvacunacion)
        resp_reg = self.client.get(reverse('vacunacion:registro_diario'))
        self.assertEqual(resp_reg.status_code, 403)

        # 3. NO puede acceder a Configuración ni a Gestión de Usuarios
        resp_conf = self.client.get(reverse('vacunacion:configuracion_dashboard'))
        self.assertEqual(resp_conf.status_code, 403)

        resp_usr = self.client.get(reverse('usuarios:lista'))
        self.assertEqual(resp_usr.status_code, 403)


class GestionUsuariosInstitucionalTests(TestCase):
    """Pruebas para el módulo institucional de Gestión de Usuarios (/usuarios/)."""
    def setUp(self):
        self.client = Client()
        configurar_perfiles_operativos()

        self.admin_user = User.objects.create_user(
            username='admin_test',
            password='AdminPassword123!',
            first_name='Admin',
            last_name='Principal'
        )
        self.admin_user.groups.add(Group.objects.get(name='Administrador'))

        self.otro_admin = User.objects.create_user(
            username='admin_secundario',
            password='AdminPassword123!',
            first_name='Admin',
            last_name='Secundario'
        )
        self.otro_admin.groups.add(Group.objects.get(name='Administrador'))

    def test_listado_usuarios_requiere_permiso(self):
        """Solo administradores con accounts.change_user pueden listar usuarios."""
        # Anónimo -> redirect login
        resp_anon = self.client.get(reverse('usuarios:lista'))
        self.assertEqual(resp_anon.status_code, 302)

        # Con permiso -> 200 OK
        self.client.force_login(self.admin_user)
        resp_admin = self.client.get(reverse('usuarios:lista'))
        self.assertEqual(resp_admin.status_code, 200)
        self.assertContains(resp_admin, "Gestión Institucional de Usuarios")
        self.assertContains(resp_admin, "admin_test")

    def test_creacion_usuario_con_perfil(self):
        """Un administrador puede crear un nuevo usuario con perfil operativo."""
        self.client.force_login(self.admin_user)
        grupo_reg = Group.objects.get(name='Registrador')

        resp = self.client.post(reverse('usuarios:crear'), {
            'username': 'nuevo_vacunador',
            'first_name': 'Carlos',
            'last_name': 'Mamani',
            'email': 'carlos@salud.gob.bo',
            'perfil': grupo_reg.pk,
            'password': 'NuevoPasswordSeguro2026!',
            'confirmar_password': 'NuevoPasswordSeguro2026!',
            'is_active': True,
        })
        self.assertEqual(resp.status_code, 302)
        self.assertRedirects(resp, reverse('usuarios:lista'))

        # Verificar en base de datos
        nuevo_user = User.objects.get(username='nuevo_vacunador')
        self.assertEqual(nuevo_user.first_name, 'Carlos')
        self.assertTrue(nuevo_user.check_password('NuevoPasswordSeguro2026!'))
        self.assertTrue(nuevo_user.groups.filter(name='Registrador').exists())

    def test_edicion_usuario_y_cambio_perfil(self):
        """Un administrador puede editar nombre, correo y perfil de un usuario."""
        self.client.force_login(self.admin_user)
        user_target = User.objects.create_user(username='edit_target', password='Password123!')
        grupo_cons = Group.objects.get(name='Consulta y Reportes')

        resp = self.client.post(reverse('usuarios:editar', args=[user_target.pk]), {
            'first_name': 'NombreEditado',
            'last_name': 'ApellidoEditado',
            'email': 'editado@salud.gob.bo',
            'perfil': grupo_cons.pk,
            'is_active': True,
        })
        self.assertEqual(resp.status_code, 302)

        user_target.refresh_from_db()
        self.assertEqual(user_target.first_name, 'NombreEditado')
        self.assertTrue(user_target.groups.filter(name='Consulta y Reportes').exists())

    def test_cambiar_password_usuario(self):
        """Un administrador puede restablecer la contraseña de un usuario."""
        self.client.force_login(self.admin_user)
        user_target = User.objects.create_user(username='pass_target', password='OldPassword123!')

        resp = self.client.post(reverse('usuarios:cambiar_password', args=[user_target.pk]), {
            'password': 'BrandNewPassword2026!',
            'confirmar_password': 'BrandNewPassword2026!',
        })
        self.assertEqual(resp.status_code, 302)

        user_target.refresh_from_db()
        self.assertTrue(user_target.check_password('BrandNewPassword2026!'))

    def test_autoproteccion_administrador_no_puede_desactivarse_a_si_mismo(self):
        """Un administrador no puede desactivar su propia cuenta."""
        self.client.force_login(self.admin_user)

        resp = self.client.post(reverse('usuarios:toggle_activo', args=[self.admin_user.pk]))
        self.assertEqual(resp.status_code, 302)

        self.admin_user.refresh_from_db()
        self.assertTrue(self.admin_user.is_active)

    def test_proteccion_ultimo_administrador_activo(self):
        """No se puede desactivar al único administrador activo que queda en el sistema."""
        self.client.force_login(self.admin_user)

        # Desactivar al admin secundario (quedará solo self.admin_user)
        self.client.post(reverse('usuarios:toggle_activo', args=[self.otro_admin.pk]))
        self.otro_admin.refresh_from_db()
        self.assertFalse(self.otro_admin.is_active)

        self.assertTrue(es_ultimo_administrador_activo(self.admin_user))

        # Intentar retirar el perfil de Administrador al único admin activo (asignándole Registrador)
        grupo_reg = Group.objects.get(name='Registrador')
        resp = self.client.post(reverse('usuarios:editar', args=[self.admin_user.pk]), {
            'first_name': 'Admin',
            'last_name': 'Principal',
            'email': '',
            'perfil': grupo_reg.pk,
            'is_active': True,
        })
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "No se puede retirar el perfil de Administrador al único administrador activo")

    def test_usuario_desactivado_no_puede_iniciar_sesion(self):
        """Un usuario con is_active=False no puede iniciar sesión."""
        user_inactivo = User.objects.create_user(
            username='inactivo_test',
            password='Password123!',
            is_active=False
        )
        resp = self.client.post(reverse('accounts:login'), {
            'username': 'inactivo_test',
            'password': 'Password123!'
        })
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Credenciales incorrectas")

    def test_administrador_permisos_sin_delete_paciente_ni_delete_atencion(self):
        """El perfil Administrador cuenta con delete_paciente (eliminación segura sin historial) pero NO delete_atencionvacunacion."""
        configurar_perfiles_operativos()
        grupo_admin = Group.objects.get(name='Administrador')

        codenames = set(grupo_admin.permissions.values_list('codename', flat=True))

        self.assertIn('delete_paciente', codenames)
        self.assertNotIn('delete_atencionvacunacion', codenames)
        self.assertIn('delete_aplicacionintervencion', codenames)
        self.assertIn('change_aplicacionintervencion', codenames)
        self.assertIn('add_atencionvacunacion', codenames)
        self.assertIn('view_atencionvacunacion', codenames)


class ProductionSettingsHardeningTests(TestCase):
    """Pruebas para comprobar que la configuración de producción falle de forma segura ante omisiones."""

    def test_production_fails_without_secret_key(self):
        """Producción debe lanzar ImproperlyConfigured si falta DJANGO_SECRET_KEY."""
        import os
        from django.core.exceptions import ImproperlyConfigured

        # Simular ausencia de clave
        old_env = os.environ.copy()
        try:
            os.environ['DJANGO_SECRET_KEY'] = ''
            os.environ['SECRET_KEY'] = ''
            os.environ['DJANGO_ALLOWED_HOSTS'] = 'localhost'
            os.environ['DATABASE_URL'] = 'postgresql://u:p@localhost:5432/db'

            import importlib
            with self.assertRaises(ImproperlyConfigured):
                if 'config.settings.production' in sys.modules:
                    importlib.reload(sys.modules['config.settings.production'])
                else:
                    importlib.import_module('config.settings.production')
        finally:
            os.environ.clear()
            os.environ.update(old_env)

    def test_production_fails_without_allowed_hosts(self):
        """Producción debe lanzar ImproperlyConfigured si falta DJANGO_ALLOWED_HOSTS."""
        import os
        from django.core.exceptions import ImproperlyConfigured

        old_env = os.environ.copy()
        try:
            os.environ['DJANGO_SECRET_KEY'] = 'clave-super-secreta-produccion-123456789'
            os.environ['DJANGO_ALLOWED_HOSTS'] = ''
            os.environ['ALLOWED_HOSTS'] = ''
            os.environ['DATABASE_URL'] = 'postgresql://u:p@localhost:5432/db'

            import importlib
            with self.assertRaises(ImproperlyConfigured):
                if 'config.settings.production' in sys.modules:
                    importlib.reload(sys.modules['config.settings.production'])
                else:
                    importlib.import_module('config.settings.production')
        finally:
            os.environ.clear()
            os.environ.update(old_env)

    def test_production_fails_without_database_url(self):
        """Producción debe lanzar ImproperlyConfigured si falta DATABASE_URL."""
        import os
        from django.core.exceptions import ImproperlyConfigured

        old_env = os.environ.copy()
        try:
            os.environ['DJANGO_SECRET_KEY'] = 'clave-super-secreta-produccion-123456789'
            os.environ['DJANGO_ALLOWED_HOSTS'] = 'localhost,127.0.0.1'
            os.environ['DATABASE_URL'] = ''

            import importlib
            with self.assertRaises(ImproperlyConfigured):
                if 'config.settings.production' in sys.modules:
                    importlib.reload(sys.modules['config.settings.production'])
                else:
                    importlib.import_module('config.settings.production')
        finally:
            os.environ.clear()
            os.environ.update(old_env)


