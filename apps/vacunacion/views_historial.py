from datetime import date
from django.shortcuts import render, get_object_or_404
from django.views import View
from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from django.db.models import Q
from django.core.exceptions import ValidationError
from django.utils import timezone

from apps.pacientes.models import Paciente
from .forms_historial import FiltroHistorialForm
from .selectors import obtener_historial_vacunacion_paciente
from .models import Intervencion


def _parse_fecha(fecha_str: str | None) -> date | None:
    """Parsea una cadena YYYY-MM-DD a objeto date, o retorna None si está vacía o es inválida."""
    if not fecha_str:
        return None
    try:
        return date.fromisoformat(fecha_str)
    except (ValueError, TypeError):
        return None


class HistorialVacunacionView(LoginRequiredMixin, PermissionRequiredMixin, View):
    """
    Pantalla principal del Historial de Vacunación del Paciente (Fase 05).
    Permite buscar pacientes y consultar de forma cronológica todas sus atenciones y biológicos administrados.
    """
    permission_required = 'vacunacion.view_atencionvacunacion'
    template_name = 'vacunacion/historial/index.html'

    def get(self, request):
        paciente_id = request.GET.get('paciente_id')
        paciente = None
        historial_data = None
        form_filtro = FiltroHistorialForm()

        if paciente_id:
            try:
                paciente = Paciente.objects.get(pk=paciente_id)
                historial_data = obtener_historial_vacunacion_paciente(paciente)
            except Paciente.DoesNotExist:
                paciente = None

        hoy = timezone.localdate() if hasattr(timezone, 'localdate') else timezone.now().date()

        context = {
            'title': 'Historial de Vacunación del Paciente',
            'paciente': paciente,
            'historial_data': historial_data,
            'form_filtro': form_filtro,
            'hoy': hoy,
        }
        return render(request, self.template_name, context)


class BuscarPacientesHistorialView(LoginRequiredMixin, PermissionRequiredMixin, View):
    """
    Endpoint HTMX para búsqueda dinámica de pacientes para la consulta de historial.
    """
    permission_required = 'vacunacion.view_atencionvacunacion'
    template_name = 'vacunacion/historial/_resultados_pacientes.html'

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


class PacienteHistorialHTMXView(LoginRequiredMixin, PermissionRequiredMixin, View):
    """
    Endpoint HTMX para cargar la ficha del paciente y su historial de vacunación,
    o actualizar la lista paginada y filtrada.
    """
    permission_required = 'vacunacion.view_atencionvacunacion'
    template_ficha = 'vacunacion/historial/_paciente_historial.html'
    template_lista = 'vacunacion/historial/_lista_historial.html'

    def get(self, request, paciente_id):
        paciente = get_object_or_404(Paciente, pk=paciente_id)

        fecha_desde = _parse_fecha(request.GET.get('fecha_desde'))
        fecha_hasta = _parse_fecha(request.GET.get('fecha_hasta'))
        intervencion_id = request.GET.get('intervencion')
        page = request.GET.get('page', 1)

        historial_data = obtener_historial_vacunacion_paciente(
            paciente=paciente,
            fecha_desde=fecha_desde,
            fecha_hasta=fecha_hasta,
            intervencion_id=intervencion_id,
            page=page,
            page_size=10
        )

        form_filtro = FiltroHistorialForm(initial={
            'fecha_desde': fecha_desde,
            'fecha_hasta': fecha_hasta,
            'intervencion': intervencion_id,
        })

        hoy = timezone.localdate() if hasattr(timezone, 'localdate') else timezone.now().date()

        context = {
            'paciente': paciente,
            'historial_data': historial_data,
            'form_filtro': form_filtro,
            'hoy': hoy,
            'can_change_aplicacion': request.user.has_perm('vacunacion.change_aplicacionintervencion'),
            'can_delete_aplicacion': request.user.has_perm('vacunacion.delete_aplicacionintervencion'),
        }

        # Si la petición HTMX apunta únicamente al contenedor de la lista (filtros o paginación)
        target = request.headers.get('HX-Target')
        if target == 'contenedor-lista-historial' or request.GET.get('only_list') == '1':
            return render(request, self.template_lista, context)

        return render(request, self.template_ficha, context)
