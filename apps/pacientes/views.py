from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from django.core.exceptions import ValidationError
from django.db.models import Q, Count
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy, reverse
from django.views import View
from django.views.generic import ListView, DetailView, CreateView, UpdateView

from .models import Paciente
from .forms import PacienteForm, PacienteFiltroForm
from .services import (
    crear_paciente,
    editar_paciente,
    eliminar_paciente,
    desactivar_paciente,
    reactivar_paciente,
)


class PacienteListView(LoginRequiredMixin, PermissionRequiredMixin, ListView):
    """
    Listado institucional de pacientes con paginación, filtros por estado (activo/inactivo),
    sexo y búsqueda textual por nombre, apellidos, C.I. y teléfono.
    """
    model = Paciente
    template_name = 'pacientes/paciente_list.html'
    context_object_name = 'pacientes'
    paginate_by = 15
    permission_required = 'pacientes.view_paciente'

    def get_queryset(self):
        qs = Paciente.objects.select_related('creado_por', 'modificado_por').annotate(
            num_atenciones=Count('atenciones', distinct=True)
        )

        form = PacienteFiltroForm(self.request.GET)
        if form.is_valid():
            q = form.cleaned_data.get('q')
            estado = form.cleaned_data.get('estado') or 'activos'
            sexo = form.cleaned_data.get('sexo')

            # Filtro por estado activo/inactivo (por defecto 'activos')
            if estado == 'activos':
                qs = qs.filter(activo=True)
            elif estado == 'inactivos':
                qs = qs.filter(activo=False)
            # Si estado == 'todos', no se restringe por activo

            # Filtro por sexo
            if sexo:
                qs = qs.filter(sexo=sexo)

            # Búsqueda textual amplia
            if q:
                q = q.strip()
                qs = qs.filter(
                    Q(nombres__icontains=q) |
                    Q(primer_apellido__icontains=q) |
                    Q(segundo_apellido__icontains=q) |
                    Q(ci__icontains=q) |
                    Q(celular__icontains=q)
                )
        else:
            qs = qs.filter(activo=True)

        return qs.order_by('primer_apellido', 'segundo_apellido', 'nombres')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['form_filtro'] = PacienteFiltroForm(self.request.GET or {'estado': 'activos'})
        context['total_pacientes_activos'] = Paciente.objects.filter(activo=True).count()
        context['total_pacientes_inactivos'] = Paciente.objects.filter(activo=False).count()
        context['estado_actual'] = self.request.GET.get('estado', 'activos')
        context['query_actual'] = self.request.GET.get('q', '')
        return context


class PacienteDetailView(LoginRequiredMixin, PermissionRequiredMixin, DetailView):
    """
    Ficha clínica e informativa del paciente.
    Muestra datos de identificación, edad calculada a la fecha, trazabilidad de autoría
    y resumen de actividad histórica.
    """
    model = Paciente
    template_name = 'pacientes/paciente_detail.html'
    context_object_name = 'paciente'
    permission_required = 'pacientes.view_paciente'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        paciente = self.object
        context['edad_actual'] = paciente.edad_en()
        context['atenciones_recientes'] = paciente.atenciones.select_related(
            'creada_por'
        ).prefetch_related(
            'aplicaciones__dosis__intervencion'
        ).order_by('-fecha_atencion')[:10]
        context['tiene_historial'] = paciente.tiene_historial
        return context


class PacienteCreateView(LoginRequiredMixin, PermissionRequiredMixin, CreateView):
    """
    Vista institucional para registrar un nuevo paciente desde el módulo de Pacientes.
    """
    model = Paciente
    form_class = PacienteForm
    template_name = 'pacientes/paciente_form.html'
    permission_required = 'pacientes.add_paciente'

    def form_valid(self, form):
        try:
            paciente = crear_paciente(
                nombres=form.cleaned_data['nombres'],
                primer_apellido=form.cleaned_data['primer_apellido'],
                segundo_apellido=form.cleaned_data.get('segundo_apellido'),
                ci=form.cleaned_data.get('ci'),
                fecha_nacimiento=form.cleaned_data['fecha_nacimiento'],
                sexo=form.cleaned_data['sexo'],
                celular=form.cleaned_data.get('celular'),
                usuario=self.request.user
            )
            messages.success(self.request, f"Paciente {paciente.nombre_completo} registrado exitosamente.")
            return redirect('pacientes:detalle', pk=paciente.pk)
        except ValidationError as e:
            for field, errs in e.message_dict.items() if hasattr(e, 'message_dict') else [(None, [str(e)])]:
                for err in errs:
                    form.add_error(field, err)
            return self.form_invalid(form)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = "Registrar Nuevo Paciente"
        context['boton_texto'] = "Guardar Paciente"
        context['es_creacion'] = True
        return context


class PacienteUpdateView(LoginRequiredMixin, PermissionRequiredMixin, UpdateView):
    """
    Vista institucional para editar datos personales de un paciente existente.
    """
    model = Paciente
    form_class = PacienteForm
    template_name = 'pacientes/paciente_form.html'
    permission_required = 'pacientes.change_paciente'

    def form_valid(self, form):
        try:
            paciente = editar_paciente(
                paciente=self.object,
                nombres=form.cleaned_data['nombres'],
                primer_apellido=form.cleaned_data['primer_apellido'],
                segundo_apellido=form.cleaned_data.get('segundo_apellido'),
                ci=form.cleaned_data.get('ci'),
                fecha_nacimiento=form.cleaned_data['fecha_nacimiento'],
                sexo=form.cleaned_data['sexo'],
                celular=form.cleaned_data.get('celular'),
                usuario=self.request.user
            )
            messages.success(self.request, f"Datos del paciente {paciente.nombre_completo} actualizados exitosamente.")
            return redirect('pacientes:detalle', pk=paciente.pk)
        except ValidationError as e:
            for field, errs in e.message_dict.items() if hasattr(e, 'message_dict') else [(None, [str(e)])]:
                for err in errs:
                    form.add_error(field, err)
            return self.form_invalid(form)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = f"Editar Paciente: {self.object.nombre_completo}"
        context['boton_texto'] = "Guardar Cambios"
        context['es_creacion'] = False
        return context


class PacienteDeleteView(LoginRequiredMixin, PermissionRequiredMixin, View):
    """
    Vista para eliminar físicamente un paciente que NO tiene atenciones ni historial registrado.
    Si el paciente tiene historial, rechaza la eliminación y sugiere desactivación.
    """
    permission_required = 'pacientes.delete_paciente'
    template_name = 'pacientes/paciente_confirm_delete.html'

    def get(self, request, pk):
        paciente = get_object_or_404(Paciente, pk=pk)
        return render(request, self.template_name, {
            'paciente': paciente,
            'tiene_historial': paciente.tiene_historial,
            'total_atenciones': paciente.total_atenciones,
            'total_aplicaciones': paciente.total_aplicaciones,
        })

    def post(self, request, pk):
        paciente = get_object_or_404(Paciente, pk=pk)
        try:
            exito, msg = eliminar_paciente(paciente, usuario=request.user)
            messages.success(request, msg)
            return redirect('pacientes:lista')
        except ValidationError as e:
            msg = e.message if hasattr(e, 'message') else str(e)
            if hasattr(e, 'messages') and e.messages:
                msg = " ".join(e.messages)
            messages.warning(request, msg)
            return redirect('pacientes:detalle', pk=pk)


class PacienteDesactivarView(LoginRequiredMixin, PermissionRequiredMixin, View):
    """
    Vista para desactivar a un paciente conservando todo su historial clínico.
    """
    permission_required = 'pacientes.change_paciente'
    template_name = 'pacientes/paciente_confirm_desactivar.html'

    def get(self, request, pk):
        paciente = get_object_or_404(Paciente, pk=pk)
        return render(request, self.template_name, {
            'paciente': paciente,
            'total_atenciones': paciente.total_atenciones,
            'total_aplicaciones': paciente.total_aplicaciones,
        })

    def post(self, request, pk):
        paciente = get_object_or_404(Paciente, pk=pk)
        desactivar_paciente(paciente, usuario=request.user)
        messages.success(
            request,
            f"El paciente {paciente.nombre_completo} ha sido desactivado. "
            f"Todo su historial ({paciente.total_atenciones} atenciones) se mantiene íntegro y protegido."
        )
        return redirect('pacientes:detalle', pk=pk)


class PacienteReactivarView(LoginRequiredMixin, PermissionRequiredMixin, View):
    """
    Vista para reactivar a un paciente previamente desactivado.
    """
    permission_required = 'pacientes.change_paciente'
    template_name = 'pacientes/paciente_confirm_reactivar.html'

    def get(self, request, pk):
        paciente = get_object_or_404(Paciente, pk=pk)
        return render(request, self.template_name, {
            'paciente': paciente,
        })

    def post(self, request, pk):
        paciente = get_object_or_404(Paciente, pk=pk)
        reactivar_paciente(paciente, usuario=request.user)
        messages.success(
            request,
            f"El paciente {paciente.nombre_completo} ha sido reactivado exitosamente y vuelve a estar habilitado para atenciones."
        )
        return redirect('pacientes:detalle', pk=pk)
