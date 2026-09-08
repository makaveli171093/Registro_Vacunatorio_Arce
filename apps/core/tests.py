import time
from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth import get_user_model
from django.db import models
from apps.core.models import TimeStampedModel

User = get_user_model()


class SampleModel(TimeStampedModel):
    name = models.CharField(max_length=50)

    class Meta:
        app_label = 'core'


class CoreDashboardTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            username='operador',
            password='Password123!',
            first_name='Juan',
            last_name='Pérez'
        )
        self.dashboard_url = reverse('core:dashboard')

    def test_unauthenticated_user_redirected_to_login(self):
        """Un usuario no autenticado debe ser redirigido a la página de login."""
        response = self.client.get(self.dashboard_url)
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('accounts:login'), response.url)

    def test_authenticated_user_can_access_dashboard(self):
        """Un usuario autenticado puede acceder exitosamente al dashboard."""
        self.client.login(username='operador', password='Password123!')
        response = self.client.get(self.dashboard_url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'core/dashboard.html')
        self.assertTemplateUsed(response, 'base.html')
        self.assertContains(response, 'Panel Principal')
        self.assertContains(response, 'Juan Pérez')

    def test_dashboard_renders_modules_and_offline_assets(self):
        """El dashboard debe renderizar las referencias a módulos y los assets locales."""
        self.client.login(username='operador', password='Password123!')
        response = self.client.get(self.dashboard_url)
        self.assertContains(response, 'Registro Diario')
        self.assertContains(response, 'Pacientes')
        self.assertContains(response, 'Reportes')
        self.assertContains(response, 'Administración')
        self.assertContains(response, 'vendor/bootstrap/css/bootstrap.min.css')
        self.assertContains(response, 'vendor/htmx/htmx.min.js')

    def test_healthcheck_endpoint_returns_200_and_json(self):
        """El endpoint /health/ debe retornar HTTP 200 con status ok y formato JSON sin información sensible."""
        response = self.client.get(reverse('healthcheck'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok"})

    def test_healthcheck_returns_503_on_db_failure(self):
        """El endpoint /health/ debe retornar HTTP 503 {'status': 'error'} ante error de base de datos sin filtrar excepciones."""
        from unittest.mock import patch
        with patch('apps.core.views.connection.cursor', side_effect=Exception("Database connection timeout")):
            response = self.client.get(reverse('healthcheck'))
            self.assertEqual(response.status_code, 503)
            self.assertEqual(response.json(), {"status": "error"})
            # No debe filtrar nombres de excepciones o mensajes internos en el payload
            self.assertNotIn("Database connection timeout", response.content.decode())

    def test_production_logging_configuration(self):
        """Verifica que la configuración de logging de producción incluya manejadores con rotación y UTF-8."""
        import importlib
        import os
        old_env = os.environ.copy()
        try:
            os.environ['DJANGO_SECRET_KEY'] = 'test-secret-key-valid-for-testing-only-12345'
            os.environ['DJANGO_ALLOWED_HOSTS'] = 'localhost,127.0.0.1'
            os.environ['DATABASE_URL'] = 'postgresql://test_user:test_pass@localhost:5432/test_db'
            os.environ['ALLOW_SQLITE_IN_PRODUCTION'] = 'True'
            from config.settings import production as prod_settings

            logging_config = prod_settings.LOGGING
            self.assertEqual(logging_config['version'], 1)
            self.assertIn('django_file', logging_config['handlers'])
            self.assertIn('error_file', logging_config['handlers'])

            django_handler = logging_config['handlers']['django_file']
            error_handler = logging_config['handlers']['error_file']

            self.assertEqual(django_handler['class'], 'logging.handlers.RotatingFileHandler')
            self.assertEqual(django_handler['encoding'], 'utf-8')
            self.assertEqual(django_handler['backupCount'], 5)

            self.assertEqual(error_handler['class'], 'logging.handlers.RotatingFileHandler')
            self.assertEqual(error_handler['encoding'], 'utf-8')
            self.assertEqual(error_handler['level'], 'WARNING')
        finally:
            os.environ.clear()
            os.environ.update(old_env)


class VisualThemeAndOfflineAssetsTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            username='operador_tema',
            password='Password123!',
            first_name='Clara',
            last_name='Sosa'
        )

    def test_base_template_links_theme_and_main_css(self):
        """Verifica que las plantillas base carguen theme.css y main.css."""
        self.client.login(username='operador_tema', password='Password123!')
        response = self.client.get(reverse('core:dashboard'))
        self.assertEqual(response.status_code, 200)
        content = response.content.decode('utf-8')
        self.assertIn('css/theme.css', content)
        self.assertIn('css/main.css', content)

    def test_zero_external_cdn_dependencies(self):
        """Garantiza que no existan llamadas a CDNs externos en el HTML renderizado (100% Offline)."""
        self.client.login(username='operador_tema', password='Password123!')
        response = self.client.get(reverse('core:dashboard'))
        content = response.content.decode('utf-8')
        external_cdns = [
            'cdn.jsdelivr.net',
            'fonts.googleapis.com',
            'fonts.gstatic.com',
            'cdnjs.cloudflare.com',
            'unpkg.com',
            'stackpath.bootstrapcdn.com',
            'http://',
            'https://'
        ]
        for cdn in external_cdns:
            self.assertNotIn(cdn, content, f"Se detectó referencia externa no permitida: {cdn}")

    def test_local_plus_jakarta_sans_fonts_and_license_exist(self):
        """Verifica la existencia física de las fuentes .woff2 y el archivo de licencia OFL.txt."""
        import os
        from django.conf import settings
        static_dir = os.path.join(settings.BASE_DIR, 'static')
        fonts_dir = os.path.join(static_dir, 'fonts', 'plus-jakarta-sans')
        
        self.assertTrue(os.path.isdir(fonts_dir), f"El directorio {fonts_dir} no existe.")
        license_path = os.path.join(fonts_dir, 'OFL.txt')
        self.assertTrue(os.path.isfile(license_path), "Falta el archivo OFL.txt de licencia de la fuente.")

        expected_fonts = [
            'plus-jakarta-sans-400.woff2',
            'plus-jakarta-sans-500.woff2',
            'plus-jakarta-sans-600.woff2',
            'plus-jakarta-sans-700.woff2',
        ]
        for font in expected_fonts:
            fpath = os.path.join(fonts_dir, font)
            self.assertTrue(os.path.isfile(fpath), f"Falta el archivo de fuente {font}")
            self.assertGreater(os.path.getsize(fpath), 1000, f"El archivo {font} está vacío o corrupto.")

    def test_theme_css_contains_font_face_and_color_tokens(self):
        """Verifica que theme.css defina @font-face para Plus Jakarta Sans y los tokens institucionales."""
        import os
        from django.conf import settings
        theme_path = os.path.join(settings.BASE_DIR, 'static', 'css', 'theme.css')
        self.assertTrue(os.path.isfile(theme_path))
        with open(theme_path, 'r', encoding='utf-8') as f:
            css = f.read()
        self.assertIn('@font-face', css)
        self.assertIn('Plus Jakarta Sans', css)
        self.assertIn('.woff2', css)
        self.assertIn('--color-primary: #0f9488;', css)
        self.assertIn('--color-background: #effbf8;', css)
        self.assertIn('--font-family-base:', css)



