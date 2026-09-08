from django.urls import path
from . import views

app_name = 'pacientes'

urlpatterns = [
    path('', views.PacienteListView.as_view(), name='lista'),
    path('crear/', views.PacienteCreateView.as_view(), name='crear'),
    path('<int:pk>/', views.PacienteDetailView.as_view(), name='detalle'),
    path('<int:pk>/editar/', views.PacienteUpdateView.as_view(), name='editar'),
    path('<int:pk>/eliminar/', views.PacienteDeleteView.as_view(), name='eliminar'),
    path('<int:pk>/desactivar/', views.PacienteDesactivarView.as_view(), name='desactivar'),
    path('<int:pk>/reactivar/', views.PacienteReactivarView.as_view(), name='reactivar'),
]
