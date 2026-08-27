from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth import get_user_model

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
        # Verificar mensaje de error en el contexto
        messages = list(response.context['messages'])
        self.assertTrue(any("Credenciales incorrectas" in str(m) for m in messages))

    def test_logout(self):
        """El cierre de sesión invalida la sesión y redirige al login."""
        self.client.login(username=self.username, password=self.password)
        response = self.client.post(self.logout_url)
        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, self.login_url)
