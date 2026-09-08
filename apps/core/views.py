import logging
from django.views.generic import TemplateView
from django.views import View
from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import JsonResponse
from django.db import connection

logger = logging.getLogger('apps.core')


class DashboardView(LoginRequiredMixin, TemplateView):
    """
    Vista principal del panel de control / Dashboard.
    Requiere autenticación obligatoria y redirige al login si no está autenticado.
    """
    template_name = 'core/dashboard.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = 'Panel Principal — Sistema de Registro de Vacunación'
        return context


class HealthCheckView(View):
    """
    Endpoint de verificación de salud del sistema (/health/).
    Valida conectividad con la base de datos sin exponer información sensible ni dependencias internas.
    """
    def get(self, request):
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1;")
                cursor.fetchone()
            return JsonResponse({"status": "ok"}, status=200)
        except Exception as e:
            logger.error(f"Error de conectividad en /health/: {e}", exc_info=True)
            return JsonResponse({"status": "error"}, status=503)
