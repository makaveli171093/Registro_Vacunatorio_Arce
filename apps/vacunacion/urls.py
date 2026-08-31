from django.urls import path
from . import views

app_name = 'vacunacion'

urlpatterns = [
    # Panel de Configuración Programática
    path('configuracion/', views.ConfiguracionDashboardView.as_view(), name='configuracion_dashboard'),

    # Grupos Poblacionales y Versiones Normativas
    path('configuracion/grupos/', views.GrupoListView.as_view(), name='configuracion_grupos'),
    path('configuracion/grupos/crear/', views.GrupoCreateView.as_view(), name='configuracion_grupo_crear'),
    path('configuracion/grupos/<int:pk>/editar/', views.GrupoUpdateView.as_view(), name='configuracion_grupo_editar'),
    path('configuracion/grupos/<int:grupo_id>/versiones/crear/', views.GrupoVersionCreateView.as_view(), name='configuracion_grupo_version_crear'),
    path('configuracion/versiones/<int:pk>/cerrar/', views.GrupoVersionCerrarView.as_view(), name='configuracion_grupo_version_cerrar'),

    # Intervenciones y Dosis
    path('configuracion/intervenciones/', views.IntervencionListView.as_view(), name='configuracion_intervenciones'),
    path('configuracion/intervenciones/crear/', views.IntervencionCreateView.as_view(), name='configuracion_intervencion_crear'),
    path('configuracion/intervenciones/<int:pk>/editar/', views.IntervencionUpdateView.as_view(), name='configuracion_intervencion_editar'),
    path('configuracion/dosis/crear/', views.DosisCreateView.as_view(), name='configuracion_dosis_crear'),
    path('configuracion/dosis/<int:pk>/editar/', views.DosisUpdateView.as_view(), name='configuracion_dosis_editar'),

    # Esquemas Programáticos
    path('configuracion/esquemas/', views.EsquemaListView.as_view(), name='configuracion_esquemas'),
    path('configuracion/esquemas/crear/', views.EsquemaCreateView.as_view(), name='configuracion_esquema_crear'),
    path('configuracion/esquemas/<int:pk>/editar/', views.EsquemaUpdateView.as_view(), name='configuracion_esquema_editar'),
    path('configuracion/esquemas/<int:pk>/cerrar/', views.EsquemaCerrarView.as_view(), name='configuracion_esquema_cerrar'),
]
