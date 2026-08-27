from django.contrib.auth.views import LoginView, LogoutView
from django.urls import reverse_lazy
from django.contrib import messages


class UserLoginView(LoginView):
    """
    Vista de autenticación / inicio de sesión.
    """
    template_name = 'accounts/login.html'
    redirect_authenticated_user = True

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = 'Inicio de Sesión — Sistema de Registro de Vacunación'
        return context

    def form_invalid(self, form):
        messages.error(self.request, "Credenciales incorrectas. Verifique su usuario y contraseña.")
        return super().form_invalid(form)


class UserLogoutView(LogoutView):
    """
    Vista de cierre de sesión con redirección a login.
    """
    next_page = reverse_lazy('accounts:login')

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            messages.info(request, "Ha cerrado sesión correctamente.")
        return super().dispatch(request, *args, **kwargs)
