import json
from datetime import date
from django.shortcuts import render, get_object_or_404
from django.views import View
from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from django.core.exceptions import ValidationError, PermissionDenied
from django.utils import timezone
from django.db.models import Q
from django.http import HttpResponse, JsonResponse

from apps.pacientes.models import Paciente
from .models import AtencionVacunacion, EsquemaProgramatico
from .forms_registro import RapidoPacienteForm, GuardarAtencionForm
from .selectors import (
    obtener_atenciones_del_dia,
    obtener_aplicaciones_atencion,
    obtener_catalogo_disponible_para_paciente,
    obtener_proxima_fecha_vigencia,
)
from .services import registrar_atencion_vacunacion


def _parse_fecha(fecha_str: str | None) -> date:
    """Parsea una cadena YYYY-MM-DD a objeto date, o retorna la fecha local actual."""
    if not fecha_str:
        return timezone.localdate() if hasattr(timezone, 'localdate') else timezone.now().date()
    try:
        return date.fromisoformat(fecha_str)
    except (ValueError, TypeError):
        return timezone.localdate() if hasattr(timezone, 'localdate') else timezone.now().date()


class RegistroDiarioView(LoginRequiredMixin, PermissionRequiredMixin, View):
    """
    Pantalla principal del Registro Diario de Vacunación.
    Carga el contenedor general, selector de fecha y tabla inicial del día.
    """
    permission_required = 'vacunacion.add_atencionvacunacion'
    template_name = 'vacunacion/registro/index.html'

    def get(self, request):
        fecha_atencion = _parse_fecha(request.GET.get('fecha_atencion'))
        hoy = timezone.localdate() if hasattr(timezone, 'localdate') else timezone.now().date()

        atenciones_dia = obtener_atenciones_del_dia(fecha_atencion)
        proxima_vigencia = obtener_proxima_fecha_vigencia(fecha_atencion)

        context = {
            'title': 'Registro Diario de Vacunación',
            'fecha_atencion': fecha_atencion,
            'hoy': hoy,
            'atenciones_dia': atenciones_dia,
            'proxima_vigencia': proxima_vigencia,
            'can_add_paciente': request.user.has_perm('pacientes.add_paciente'),
        }
        return render(request, self.template_name, context)


class BuscarPacientesView(LoginRequiredMixin, View):
    """
    Endpoint HTMX para búsqueda dinámica de pacientes con coincidencia parcial.
    """
    template_name = 'vacunacion/registro/_resultados_busqueda.html'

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
            'can_add_paciente': request.user.has_perm('pacientes.add_paciente'),
        }
        return render(request, self.template_name, context)


class PacientePanelHTMXView(LoginRequiredMixin, View):
    """
    Endpoint HTMX para cargar o refrescar el panel de trabajo con el paciente seleccionado,
    su edad calculada a la fecha y los esquemas disponibles.
    """
    template_name = 'vacunacion/registro/_panel_trabajo.html'

    def get(self, request):
        paciente_id = request.GET.get('paciente_id')
        fecha_atencion = _parse_fecha(request.GET.get('fecha_atencion'))

        if not paciente_id:
            return render(request, self.template_name, {
                'paciente': None,
                'fecha_atencion': fecha_atencion
            })

        paciente = get_object_or_404(Paciente, pk=paciente_id)
        catalogo_data = obtener_catalogo_disponible_para_paciente(paciente, fecha_atencion)

        context = {
            **catalogo_data,
            'can_add_atencion': request.user.has_perm('vacunacion.add_atencionvacunacion'),
        }
        return render(request, self.template_name, context)


class CrearPacienteModalView(LoginRequiredMixin, View):
    """
    Endpoint modal para creación rápida de paciente.
    GET: Devuelve el formulario modal.
    POST: Valida y crea el paciente, devolviendo directamente el panel con el paciente seleccionado.
    """
    template_modal = 'vacunacion/registro/_modal_nuevo_paciente.html'
    template_panel = 'vacunacion/registro/_panel_trabajo.html'

    def get(self, request):
        if not request.user.has_perm('pacientes.add_paciente'):
            raise PermissionDenied("No tiene permisos para registrar pacientes.")

        form = RapidoPacienteForm()
        return render(request, self.template_modal, {'form': form})

    def post(self, request):
        if not request.user.has_perm('pacientes.add_paciente'):
            raise PermissionDenied("No tiene permisos para registrar pacientes.")

        form = RapidoPacienteForm(request.POST)
        fecha_atencion = _parse_fecha(request.POST.get('fecha_atencion'))

        if not form.is_valid():
            return render(request, self.template_modal, {
                'form': form,
                'fecha_atencion': fecha_atencion
            }, status=422)

        paciente = form.save()
        catalogo_data = obtener_catalogo_disponible_para_paciente(paciente, fecha_atencion)

        context = {
            **catalogo_data,
            'exito_mensaje': f"Paciente {paciente.nombre_completo} registrado y seleccionado exitosamente.",
            'paciente_recien_creado': True,
            'can_add_atencion': request.user.has_perm('vacunacion.add_atencionvacunacion'),
        }
        response = render(request, self.template_panel, context)
        response['HX-Trigger'] = json.dumps({'pacienteCreado': {'paciente_id': paciente.id}})
        return response


class GuardarAtencionHTMXView(LoginRequiredMixin, View):
    """
    Endpoint HTMX para registrar atómicamente una atención con una o varias aplicaciones.
    """
    template_name = 'vacunacion/registro/_panel_trabajo.html'

    def post(self, request):
        if not request.user.has_perm('vacunacion.add_atencionvacunacion'):
            raise PermissionDenied("No tiene permisos para registrar atenciones de vacunación.")

        form = GuardarAtencionForm(request.POST)
        paciente_id = request.POST.get('paciente_id')
        fecha_atencion = _parse_fecha(request.POST.get('fecha_atencion'))
        paciente = Paciente.objects.filter(pk=paciente_id).first() if paciente_id else None

        if not form.is_valid():
            # Extraer mensaje amigable de validación de formulario
            error_msg = "Datos de atención inválidos."
            if 'esquemas' in form.errors:
                error_msg = form.errors['esquemas'][0]
            elif form.non_field_errors():
                error_msg = form.non_field_errors()[0]

            catalogo_data = obtener_catalogo_disponible_para_paciente(paciente, fecha_atencion) if paciente else {
                'paciente': None,
                'fecha_atencion': fecha_atencion
            }
            context = {
                **catalogo_data,
                'error_mensaje': error_msg,
                'can_add_atencion': True,
            }
            return render(request, self.template_name, context, status=422)

        paciente = get_object_or_404(Paciente, pk=form.cleaned_data['paciente_id'])
        fecha_atencion = form.cleaned_data['fecha_atencion']
        esquemas_objs = list(form.cleaned_data['esquemas'])
        observaciones = form.cleaned_data['observaciones']

        try:
            atencion, aplicaciones = registrar_atencion_vacunacion(
                paciente=paciente,
                fecha_atencion=fecha_atencion,
                esquemas=esquemas_objs,
                usuario=request.user,
                observaciones=observaciones
            )
            exito_msg = f"Atención registrada exitosamente. Se aplicaron {len(aplicaciones)} dosis."
            error_msg = None
        except ValidationError as e:
            msg = e.message if hasattr(e, 'message') else str(e)
            if hasattr(e, 'messages') and e.messages:
                msg = " ".join(e.messages)
            error_msg = msg
            exito_msg = None

        catalogo_data = obtener_catalogo_disponible_para_paciente(paciente, fecha_atencion)
        context = {
            **catalogo_data,
            'exito_mensaje': exito_msg,
            'error_mensaje': error_msg,
            'can_add_atencion': True,
        }

        response = render(request, self.template_name, context, status=422 if error_msg else 200)
        if exito_msg:
            # Emitir trigger HTMX para refrescar la tabla inferior del Registro del Día
            response['HX-Trigger'] = 'atencionGuardada'
        return response


class AtencionesDiaHTMXView(LoginRequiredMixin, View):
    """
    Endpoint HTMX para refrescar la tabla del Registro del Día para la fecha seleccionada.
    """
    template_name = 'vacunacion/registro/_tabla_registro_dia.html'

    def get(self, request):
        fecha_atencion = _parse_fecha(request.GET.get('fecha_atencion'))
        atenciones_dia = obtener_atenciones_del_dia(fecha_atencion)
        context = {
            'fecha_atencion': fecha_atencion,
            'atenciones_dia': atenciones_dia,
        }
        return render(request, self.template_name, context)


class DetalleAtencionModalView(LoginRequiredMixin, View):
    """
    Modal de solo lectura para auditar y consultar el detalle de aplicaciones de una atención.
    """
    template_name = 'vacunacion/registro/_modal_detalle_atencion.html'

    def get(self, request, pk):
        atencion = get_object_or_404(
            AtencionVacunacion.objects.select_related('paciente', 'creada_por'),
            pk=pk
        )
        aplicaciones = obtener_aplicaciones_atencion(atencion)
        context = {
            'atencion': atencion,
            'aplicaciones': aplicaciones,
        }
        return render(request, self.template_name, context)
