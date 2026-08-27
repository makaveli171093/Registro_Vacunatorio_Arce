from django.views.generic import TemplateView
from django.contrib.auth.mixins import LoginRequiredMixin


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
