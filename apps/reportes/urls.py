from django.urls import path
from . import views

app_name = 'reportes'

urlpatterns = [
    path('', views.ReporteVacunacionView.as_view(), name='index'),
    path('vacunacion/', views.ReporteVacunacionView.as_view(), name='reporte_vacunacion'),
    path('vacunacion/dosis-opciones/', views.DosisOpcionesHTMXView.as_view(), name='dosis_opciones'),
    path('vacunacion/buscar-pacientes/', views.BuscarPacientesReporteHTMXView.as_view(), name='buscar_pacientes'),
    path('vacunacion/exportar/csv/', views.ExportarReporteCSVView.as_view(), name='exportar_csv'),
    path('vacunacion/exportar/excel/', views.ExportarReporteExcelView.as_view(), name='exportar_excel'),
]
