from django.urls import path
from . import views_usuarios

app_name = 'usuarios'

urlpatterns = [
    path('', views_usuarios.UsuarioListView.as_view(), name='lista'),
    path('crear/', views_usuarios.UsuarioCrearView.as_view(), name='crear'),
    path('<int:pk>/editar/', views_usuarios.UsuarioEditarView.as_view(), name='editar'),
    path('<int:pk>/cambiar-password/', views_usuarios.UsuarioCambiarPasswordView.as_view(), name='cambiar_password'),
    path('<int:pk>/toggle-activo/', views_usuarios.UsuarioToggleActivoView.as_view(), name='toggle_activo'),
]
