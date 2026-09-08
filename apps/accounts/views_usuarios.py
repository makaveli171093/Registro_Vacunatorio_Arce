from django.shortcuts import render, redirect, get_object_or_404
from django.views import View
from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from django.contrib.auth import get_user_model
from django.contrib import messages

from .forms_usuarios import UsuarioCrearForm, UsuarioEditarForm, UsuarioCambiarPasswordForm
from .services_usuarios import es_ultimo_administrador_activo

User = get_user_model()


class UsuarioListView(LoginRequiredMixin, PermissionRequiredMixin, View):
    """
    Vista de listado institucional de usuarios del sistema.
    """
    permission_required = 'accounts.change_user'
    template_name = 'usuarios/lista.html'

    def get(self, request):
        usuarios = User.objects.all().prefetch_related('groups').order_by('-is_active', 'username')
        context = {
            'title': 'Gestión Institucional de Usuarios',
            'usuarios': usuarios,
        }
        return render(request, self.template_name, context)


class UsuarioCrearView(LoginRequiredMixin, PermissionRequiredMixin, View):
    """
    Vista para dar de alta a un nuevo operador o usuario del sistema.
    """
    permission_required = 'accounts.add_user'
    template_name = 'usuarios/crear.html'

    def get(self, request):
        form = UsuarioCrearForm()
        return render(request, self.template_name, {'form': form, 'title': 'Nuevo Usuario Institucional'})

    def post(self, request):
        form = UsuarioCrearForm(request.POST)
        if form.is_valid():
            user = form.save()
            messages.success(request, f"Usuario '{user.username}' creado exitosamente con el perfil asignado.")
            return redirect('usuarios:lista')
        return render(request, self.template_name, {'form': form, 'title': 'Nuevo Usuario Institucional'})


class UsuarioEditarView(LoginRequiredMixin, PermissionRequiredMixin, View):
    """
    Vista para modificar datos demográficos, estado y perfil de un usuario existente.
    """
    permission_required = 'accounts.change_user'
    template_name = 'usuarios/editar.html'

    def get(self, request, pk):
        usuario = get_object_or_404(User, pk=pk)
        form = UsuarioEditarForm(instance=usuario, requesting_user=request.user)
        context = {
            'form': form,
            'usuario_target': usuario,
            'title': f'Editar Usuario: {usuario.username}'
        }
        return render(request, self.template_name, context)

    def post(self, request, pk):
        usuario = get_object_or_404(User, pk=pk)
        form = UsuarioEditarForm(request.POST, instance=usuario, requesting_user=request.user)
        if form.is_valid():
            user = form.save()
            messages.success(request, f"Usuario '{user.username}' actualizado correctamente.")
            return redirect('usuarios:lista')
        context = {
            'form': form,
            'usuario_target': usuario,
            'title': f'Editar Usuario: {usuario.username}'
        }
        return render(request, self.template_name, context)


class UsuarioCambiarPasswordView(LoginRequiredMixin, PermissionRequiredMixin, View):
    """
    Vista para que un administrador restablezca la contraseña de un usuario.
    """
    permission_required = 'accounts.change_user'
    template_name = 'usuarios/cambiar_password.html'

    def get(self, request, pk):
        usuario = get_object_or_404(User, pk=pk)
        form = UsuarioCambiarPasswordForm(user_target=usuario)
        context = {
            'form': form,
            'usuario_target': usuario,
            'title': f'Cambiar Contraseña: {usuario.username}'
        }
        return render(request, self.template_name, context)

    def post(self, request, pk):
        usuario = get_object_or_404(User, pk=pk)
        form = UsuarioCambiarPasswordForm(request.POST, user_target=usuario)
        if form.is_valid():
            form.save()
            messages.success(request, f"Contraseña del usuario '{usuario.username}' actualizada exitosamente.")
            return redirect('usuarios:lista')
        context = {
            'form': form,
            'usuario_target': usuario,
            'title': f'Cambiar Contraseña: {usuario.username}'
        }
        return render(request, self.template_name, context)


class UsuarioToggleActivoView(LoginRequiredMixin, PermissionRequiredMixin, View):
    """
    Endpoint para activar o desactivar un usuario sin eliminación física.
    """
    permission_required = 'accounts.change_user'

    def post(self, request, pk):
        usuario = get_object_or_404(User, pk=pk)

        # 1. Autoprotección: no desactivarse a sí mismo
        if usuario.pk == request.user.pk and usuario.is_active:
            messages.error(request, "No puede desactivar su propia cuenta de usuario.")
            return redirect('usuarios:lista')

        # 2. Protección del último administrador activo
        if usuario.is_active and es_ultimo_administrador_activo(usuario):
            messages.error(request, "No se puede desactivar al único administrador activo del sistema.")
            return redirect('usuarios:lista')

        usuario.is_active = not usuario.is_active
        usuario.save(update_fields=['is_active'])

        estado_str = "activado" if usuario.is_active else "desactivado"
        messages.success(request, f"El usuario '{usuario.username}' ha sido {estado_str} correctamente.")
        return redirect('usuarios:lista')
