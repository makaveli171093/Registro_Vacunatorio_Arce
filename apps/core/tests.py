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

