from datetime import date
from django.shortcuts import render
from django.views import View
from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from django.utils import timezone
from django.db.models import Q
from django.http import HttpResponse

from apps.pacientes.models import Paciente
from apps.vacunacion.models import DosisIntervencion
from .forms import ReporteVacunacionFiltroForm
from .selectors import obtener_reporte_vacunacion
from .services_export import exportar_reporte_csv, exportar_reporte_excel


def _extraer_filtros_request(request):
    """Extrae y normaliza los parámetros de filtrado desde el request GET."""
    hoy = timezone.localdate() if hasattr(timezone, 'localdate') else timezone.now().date()
    
    fecha_desde_str = request.GET.get('fecha_desde')
    fecha_hasta_str = request.GET.get('fecha_hasta')

    # Si es carga inicial sin query params, usar hoy
    if 'fecha_desde' not in request.GET and 'fecha_hasta' not in request.GET:
        fecha_desde = hoy
        fecha_hasta = hoy
    else:
        try:
            fecha_desde = date.fromisoformat(fecha_desde_str) if fecha_desde_str else None
        except (ValueError, TypeError):
            fecha_desde = None

        try:
            fecha_hasta = date.fromisoformat(fecha_hasta_str) if fecha_hasta_str else None
        except (ValueError, TypeError):
            fecha_hasta = None

    return {
        'fecha_desde': fecha_desde,
        'fecha_hasta': fecha_hasta,
        'grupo_id': request.GET.get('grupo'),
        'intervencion_id': request.GET.get('intervencion'),
        'dosis_id': request.GET.get('dosis'),
        'sexo': request.GET.get('sexo'),
        'paciente_id': request.GET.get('paciente_id'),
        'page': request.GET.get('page', 1),
    }


class ReporteVacunacionView(LoginRequiredMixin, PermissionRequiredMixin, View):
    """
    Vista principal del módulo de Reportes y Estadísticas Operativas de Vacunación.
    """
    permission_required = 'vacunacion.view_atencionvacunacion'
    template_name = 'reportes/vacunacion.html'
    template_resultados = 'reportes/_resultados_reporte.html'
    template_detalle = 'reportes/_tabla_detalle.html'

    def get(self, request):
        params = _extraer_filtros_request(request)
        
        data_reporte = obtener_reporte_vacunacion(
            fecha_desde=params['fecha_desde'],
            fecha_hasta=params['fecha_hasta'],
            grupo_id=params['grupo_id'],
            intervencion_id=params['intervencion_id'],
            dosis_id=params['dosis_id'],
            sexo=params['sexo'],
            paciente_id=params['paciente_id'],
            page=params['page'],
            page_size=50
        )

        paciente_nombre = ""
        if params['paciente_id']:
            try:
                p = Paciente.objects.get(pk=params['paciente_id'])
                paciente_nombre = p.nombre_completo
            except Paciente.DoesNotExist:
                pass

        form_filtro = ReporteVacunacionFiltroForm(initial={
            'fecha_desde': data_reporte['filtros']['fecha_desde'],
            'fecha_hasta': data_reporte['filtros']['fecha_hasta'],
            'grupo': params['grupo_id'],
            'intervencion': params['intervencion_id'],
            'dosis': params['dosis_id'],
            'sexo': params['sexo'],
            'paciente_id': params['paciente_id'],
            'paciente_nombre': paciente_nombre,
        })

        context = {
            'title': 'Reportes de Vacunación',
            'data_reporte': data_reporte,
            'form_filtro': form_filtro,
        }

        # Respuestas HTMX parciales
        target = request.headers.get('HX-Target')
        if target == 'contenedor-tabla-detalle' or request.GET.get('only_table') == '1':
            return render(request, self.template_detalle, context)
        if target == 'contenedor-resultados-reporte' or request.GET.get('only_results') == '1':
            return render(request, self.template_resultados, context)

        return render(request, self.template_name, context)


class DosisOpcionesHTMXView(LoginRequiredMixin, PermissionRequiredMixin, View):
    """
    Endpoint HTMX para actualizar las opciones de dosis disponibles según la intervención elegida.
    """
    permission_required = 'vacunacion.view_atencionvacunacion'
    template_name = 'reportes/_dosis_opciones.html'

    def get(self, request):
        intervencion_id = request.GET.get('intervencion')
        dosis_qs = DosisIntervencion.objects.all().order_by('intervencion__orden', 'orden')

        if intervencion_id:
            try:
                dosis_qs = dosis_qs.filter(intervencion_id=int(intervencion_id)).order_by('orden')
            except (ValueError, TypeError):
                pass

        return render(request, self.template_name, {'dosis_list': dosis_qs})


class BuscarPacientesReporteHTMXView(LoginRequiredMixin, PermissionRequiredMixin, View):
    """
    Endpoint HTMX para búsqueda de pacientes en el filtro del reporte.
    """
    permission_required = 'vacunacion.view_atencionvacunacion'
    template_name = 'reportes/_resultados_busqueda_paciente.html'

    def get(self, request):
        q = request.GET.get('q', '').strip()
        pacientes = []

        if len(q) >= 2:
            pacientes = Paciente.objects.filter(
                Q(ci__icontains=q) |
                Q(nombres__icontains=q) |
                Q(primer_apellido__icontains=q) |
                Q(segundo_apellido__icontains=q) |
                Q(celular__icontains=q)
            ).order_by('primer_apellido', 'segundo_apellido', 'nombres')[:8]

        context = {
            'query': q,
            'pacientes': pacientes,
        }
        return render(request, self.template_name, context)


class ExportarReporteCSVView(LoginRequiredMixin, PermissionRequiredMixin, View):
    """
    Endpoint para la exportación de reportes a formato CSV compatible con Microsoft Excel.
    """
    permission_required = 'vacunacion.view_atencionvacunacion'

    def get(self, request):
        params = _extraer_filtros_request(request)
        data_reporte = obtener_reporte_vacunacion(
            fecha_desde=params['fecha_desde'],
            fecha_hasta=params['fecha_hasta'],
            grupo_id=params['grupo_id'],
            intervencion_id=params['intervencion_id'],
            dosis_id=params['dosis_id'],
            sexo=params['sexo'],
            paciente_id=params['paciente_id'],
            page=1,
            page_size=1000000
        )
        return exportar_reporte_csv(data_reporte)


class ExportarReporteExcelView(LoginRequiredMixin, PermissionRequiredMixin, View):
    """
    Endpoint para la exportación de reportes a formato Microsoft Excel (.xlsx) estructurado.
    """
    permission_required = 'vacunacion.view_atencionvacunacion'

    def get(self, request):
        params = _extraer_filtros_request(request)
        data_reporte = obtener_reporte_vacunacion(
            fecha_desde=params['fecha_desde'],
            fecha_hasta=params['fecha_hasta'],
            grupo_id=params['grupo_id'],
            intervencion_id=params['intervencion_id'],
            dosis_id=params['dosis_id'],
            sexo=params['sexo'],
            paciente_id=params['paciente_id'],
            page=1,
            page_size=1000000
        )
        return exportar_reporte_excel(data_reporte, request.user)
