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
from .models import AtencionVacunacion, AplicacionIntervencion, EsquemaProgramatico
from .forms_registro import RapidoPacienteForm, GuardarAtencionForm, EditarAplicacionForm
from .selectors import (
    obtener_atenciones_del_dia,
    obtener_aplicaciones_atencion,
    obtener_catalogo_disponible_para_paciente,
    obtener_proxima_fecha_vigencia,
)
from .services import registrar_atencion_vacunacion, editar_aplicacion_intervencion, quitar_aplicacion_intervencion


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
        form_nuevo_paciente = RapidoPacienteForm()

        context = {
            'title': 'Registro Diario de Vacunación',
            'fecha_atencion': fecha_atencion,
            'hoy': hoy,
            'atenciones_dia': atenciones_dia,
            'proxima_vigencia': proxima_vigencia,
            'can_add_paciente': request.user.has_perm('pacientes.add_paciente'),
            'form': form_nuevo_paciente,
            'form_nuevo_paciente': form_nuevo_paciente,
        }
        return render(request, self.template_name, context)


class BuscarPacientesView(LoginRequiredMixin, View):
    """
    Endpoint HTMX para búsqueda dinámica de pacientes con coincidencia parcial.
    Muestra únicamente pacientes activos para la captura operativa del día.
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
                Q(celular__icontains=q),
                activo=True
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
        if not paciente.activo:
            return render(request, self.template_name, {
                'paciente': paciente,
                'fecha_atencion': fecha_atencion,
                'error_mensaje': f"El paciente {paciente.nombre_completo} se encuentra inactivo y no puede recibir nuevas aplicaciones.",
                'can_add_atencion': False,
            })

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
            })

        paciente = form.save(commit=False)
        paciente.creado_por = request.user
        paciente.modificado_por = request.user
        paciente.activo = True
        paciente.save()
        catalogo_data = obtener_catalogo_disponible_para_paciente(paciente, fecha_atencion)

        context = {
            **catalogo_data,
            'exito_mensaje': f"Paciente {paciente.nombre_completo} registrado y seleccionado exitosamente.",
            'paciente_recien_creado': True,
            'can_add_atencion': request.user.has_perm('vacunacion.add_atencionvacunacion'),
        }
        response = render(request, self.template_panel, context)
        response['HX-Trigger'] = json.dumps({'pacienteCreado': {'paciente_id': paciente.id}})
        response['HX-Retarget'] = '#panel-trabajo'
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
    Modal para consultar y auditar el detalle de aplicaciones de una atención,
    permitiendo la edición de aplicaciones del día actual a usuarios autorizados.
    """
    template_name = 'vacunacion/registro/_modal_detalle_atencion.html'

    def get(self, request, pk):
        atencion = get_object_or_404(
            AtencionVacunacion.objects.select_related('paciente', 'creada_por'),
            pk=pk
        )
        aplicaciones = obtener_aplicaciones_atencion(atencion)
        hoy = timezone.localdate() if hasattr(timezone, 'localdate') else timezone.now().date()
        context = {
            'atencion': atencion,
            'aplicaciones': aplicaciones,
            'hoy': hoy,
            'es_hoy': (atencion.fecha_atencion == hoy),
            'can_change_aplicacion': request.user.has_perm('vacunacion.change_aplicacionintervencion'),
            'can_delete_aplicacion': request.user.has_perm('vacunacion.delete_aplicacionintervencion'),
        }
        return render(request, self.template_name, context)


class EditarAplicacionModalView(LoginRequiredMixin, View):
    """
    Endpoint modal HTMX para la edición o corrección simple de una aplicación de vacunación
    registrada durante la jornada del día actual.
    """
    template_modal = 'vacunacion/registro/_modal_editar_aplicacion.html'
    template_detalle = 'vacunacion/registro/_modal_detalle_atencion.html'

    def get(self, request, pk):
        if not request.user.has_perm('vacunacion.change_aplicacionintervencion'):
            raise PermissionDenied("No tiene permisos para modificar aplicaciones de vacunación.")

        aplicacion = get_object_or_404(
            AplicacionIntervencion.objects.select_related(
                'atencion',
                'atencion__paciente',
                'esquema_programatico',
                'dosis',
                'dosis__intervencion',
                'esquema_programatico__grupo_version__grupo_poblacional'
            ),
            pk=pk
        )

        hoy = timezone.localdate() if hasattr(timezone, 'localdate') else timezone.now().date()
        if aplicacion.atencion.fecha_atencion != hoy:
            raise PermissionDenied("Este registro pertenece a una fecha anterior y ya no puede modificarse.")

        form = EditarAplicacionForm(
            aplicacion_actual=aplicacion,
            initial={
                'esquema_programatico': aplicacion.esquema_programatico_id,
                'observaciones': aplicacion.observaciones
            }
        )

        context = {
            'aplicacion': aplicacion,
            'form': form,
            'hoy': hoy,
        }
        return render(request, self.template_modal, context)

    def post(self, request, pk):
        if not request.user.has_perm('vacunacion.change_aplicacionintervencion'):
            raise PermissionDenied("No tiene permisos para modificar aplicaciones de vacunación.")

        aplicacion = get_object_or_404(
            AplicacionIntervencion.objects.select_related(
                'atencion',
                'atencion__paciente',
                'esquema_programatico',
                'dosis',
                'dosis__intervencion',
                'esquema_programatico__grupo_version__grupo_poblacional'
            ),
            pk=pk
        )

        hoy = timezone.localdate() if hasattr(timezone, 'localdate') else timezone.now().date()
        if aplicacion.atencion.fecha_atencion != hoy:
            raise PermissionDenied("Este registro pertenece a una fecha anterior y ya no puede modificarse.")

        form = EditarAplicacionForm(request.POST, aplicacion_actual=aplicacion)

        if not form.is_valid():
            context = {
                'aplicacion': aplicacion,
                'form': form,
                'hoy': hoy,
            }
            return render(request, self.template_modal, context, status=422)

        nuevo_esquema = form.cleaned_data['esquema_programatico']
        observaciones = form.cleaned_data['observaciones']

        try:
            editar_aplicacion_intervencion(
                aplicacion=aplicacion,
                nuevo_esquema=nuevo_esquema,
                observaciones=observaciones
            )
        except ValidationError as e:
            msg = e.message if hasattr(e, 'message') else str(e)
            if hasattr(e, 'messages') and e.messages:
                msg = " ".join(e.messages)
            form.add_error(None, msg)
            context = {
                'aplicacion': aplicacion,
                'form': form,
                'error_mensaje': msg,
                'hoy': hoy,
            }
            return render(request, self.template_modal, context, status=422)

        # Al completar con éxito, refrescar el modal de detalle con el estado actualizado
        atencion = aplicacion.atencion
        aplicaciones = obtener_aplicaciones_atencion(atencion)
        context = {
            'atencion': atencion,
            'aplicaciones': aplicaciones,
            'hoy': hoy,
            'es_hoy': True,
            'can_change_aplicacion': True,
            'can_delete_aplicacion': request.user.has_perm('vacunacion.delete_aplicacionintervencion'),
            'exito_mensaje': "Registro actualizado correctamente.",
        }
        response = render(request, self.template_detalle, context)
        # Emitir triggers HTMX para refrescar la tabla del día y el panel del paciente si está seleccionado
        trigger_payload = {
            'atencionGuardada': True,
            'aplicacionEditada': {
                'paciente_id': atencion.paciente_id,
                'mensaje': "Registro actualizado correctamente."
            }
        }
        response['HX-Trigger'] = json.dumps(trigger_payload)
        return response


class QuitarAplicacionModalView(LoginRequiredMixin, View):
    """
    Endpoint modal HTMX para quitar (eliminar físicamente) una aplicación de vacunación
    registrada por error durante la jornada del día actual.
    """
    template_modal = 'vacunacion/registro/_modal_quitar_aplicacion.html'
    template_detalle = 'vacunacion/registro/_modal_detalle_atencion.html'

    def get(self, request, pk):
        if not request.user.has_perm('vacunacion.delete_aplicacionintervencion'):
            raise PermissionDenied("No tiene permisos para quitar aplicaciones de vacunación.")

        aplicacion = get_object_or_404(
            AplicacionIntervencion.objects.select_related(
                'atencion',
                'atencion__paciente',
                'esquema_programatico',
                'dosis',
                'dosis__intervencion',
                'esquema_programatico__grupo_version__grupo_poblacional'
            ),
            pk=pk
        )

        hoy = timezone.localdate() if hasattr(timezone, 'localdate') else timezone.now().date()
        if aplicacion.atencion.fecha_atencion != hoy:
            raise PermissionDenied("Este registro pertenece a una fecha anterior y ya no puede modificarse.")

        context = {
            'aplicacion': aplicacion,
            'hoy': hoy,
        }
        return render(request, self.template_modal, context)

    def post(self, request, pk):
        if not request.user.has_perm('vacunacion.delete_aplicacionintervencion'):
            raise PermissionDenied("No tiene permisos para quitar aplicaciones de vacunación.")

        aplicacion = get_object_or_404(
            AplicacionIntervencion.objects.select_related(
                'atencion',
                'atencion__paciente',
                'dosis',
                'dosis__intervencion'
            ),
            pk=pk
        )

        hoy = timezone.localdate() if hasattr(timezone, 'localdate') else timezone.now().date()
        if aplicacion.atencion.fecha_atencion != hoy:
            raise PermissionDenied("Este registro pertenece a una fecha anterior y ya no puede modificarse.")

        paciente_id = aplicacion.atencion.paciente_id
        atencion_id = aplicacion.atencion_id

        try:
            atencion_restante, atencion_eliminada = quitar_aplicacion_intervencion(aplicacion)
        except ValidationError as e:
            msg = e.message if hasattr(e, 'message') else str(e)
            if hasattr(e, 'messages') and e.messages:
                msg = " ".join(e.messages)
            context = {
                'aplicacion': aplicacion,
                'error_mensaje': msg,
                'hoy': hoy,
            }
            return render(request, self.template_modal, context, status=422)

        # Triggers HTMX para refrescar la interfaz reactiva
        triggers = {
            'atencionGuardada': True,
            'aplicacionQuitada': {
                'paciente_id': paciente_id,
                'atencion_id': atencion_id,
                'atencion_eliminada': atencion_eliminada,
                'mensaje': "Aplicación quitada correctamente."
            }
        }

        if atencion_eliminada or not atencion_restante:
            # La atención no tiene más aplicaciones y fue eliminada: respuesta con mensaje de cierre
            response = HttpResponse("<div class='p-4 text-center text-muted'><i class='bi bi-info-circle me-1'></i>Atención eliminada por no contener aplicaciones registradas.</div>")
            response['HX-Trigger'] = json.dumps(triggers)
            return response

        # Si aún quedan aplicaciones, renderizar el modal de detalle actualizado
        aplicaciones = obtener_aplicaciones_atencion(atencion_restante)
        context = {
            'atencion': atencion_restante,
            'aplicaciones': aplicaciones,
            'hoy': hoy,
            'es_hoy': True,
            'can_change_aplicacion': request.user.has_perm('vacunacion.change_aplicacionintervencion'),
            'can_delete_aplicacion': True,
            'exito_mensaje': "Aplicación quitada correctamente."
        }
        response = render(request, self.template_detalle, context)
        response['HX-Trigger'] = json.dumps(triggers)
        return response


