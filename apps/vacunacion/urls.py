from django.urls import path
from . import views
from . import views_registro
from . import views_historial

app_name = 'vacunacion'

urlpatterns = [
    # ==========================================================================
    # REGISTRO DIARIO DE VACUNACIÓN (FASE 04B)
    # ==========================================================================
    path('registro/', views_registro.RegistroDiarioView.as_view(), name='registro_diario'),
    path('registro/buscar-pacientes/', views_registro.BuscarPacientesView.as_view(), name='registro_buscar_pacientes'),
    path('registro/paciente-panel/', views_registro.PacientePanelHTMXView.as_view(), name='registro_paciente_panel'),
    path('registro/crear-paciente/', views_registro.CrearPacienteModalView.as_view(), name='registro_crear_paciente'),
    path('registro/guardar-atencion/', views_registro.GuardarAtencionHTMXView.as_view(), name='registro_guardar_atencion'),
    path('registro/atenciones-dia/', views_registro.AtencionesDiaHTMXView.as_view(), name='registro_atenciones_dia'),
    path('registro/atencion/<int:pk>/detalle/', views_registro.DetalleAtencionModalView.as_view(), name='registro_detalle_atencion'),
    path('registro/aplicacion/<int:pk>/editar/', views_registro.EditarAplicacionModalView.as_view(), name='registro_editar_aplicacion'),
    path('registro/aplicacion/<int:pk>/quitar/', views_registro.QuitarAplicacionModalView.as_view(), name='registro_quitar_aplicacion'),

    # ==========================================================================
    # HISTORIAL DE VACUNACIÓN DEL PACIENTE (FASE 05)
    # ==========================================================================
    path('historial/', views_historial.HistorialVacunacionView.as_view(), name='historial_vacunacion'),
    path('historial/buscar-pacientes/', views_historial.BuscarPacientesHistorialView.as_view(), name='historial_buscar_pacientes'),
    path('historial/paciente/<int:paciente_id>/', views_historial.PacienteHistorialHTMXView.as_view(), name='historial_paciente_detalle'),

    # ==========================================================================
    # PANEL DE CONFIGURACIÓN PROGRAMÁTICA
    # ==========================================================================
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
