from django.views.generic import TemplateView, ListView, CreateView, UpdateView, FormView
from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from django.urls import reverse_lazy
from django.shortcuts import get_object_or_404, redirect
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.utils import timezone

from .models import (
    GrupoPoblacional,
    GrupoPoblacionalVersion,
    Intervencion,
    DosisIntervencion,
    EsquemaProgramatico
)
from .forms import (
    GrupoPoblacionalForm,
    GrupoPoblacionalVersionForm,
    CerrarVigenciaVersionForm,
    IntervencionForm,
    DosisIntervencionForm,
    EsquemaProgramaticoForm,
    CerrarVigenciaEsquemaForm
)
from .services import (
    crear_grupo_poblacional,
    crear_version_grupo_poblacional,
    cerrar_vigencia_version_grupo,
    crear_intervencion,
    crear_dosis_intervencion,
    crear_esquema_programatico,
    cerrar_vigencia_esquema
)
from django.contrib.auth.views import redirect_to_login
from apps.auditoria.models import RegistroAuditoriaConfiguracion


class ConfiguracionPermissionRequiredMixin(LoginRequiredMixin, PermissionRequiredMixin):
    """
    Mixin de seguridad para el Panel de Configuración.
    - Usuarios no autenticados: redirigidos al login (302).
    - Usuarios autenticados sin el permiso: HTTP 403 Forbidden.
    """
    permission_required = 'vacunacion.manage_programmatic_configuration'
    raise_exception = True

    def handle_no_permission(self):
        if not self.request.user.is_authenticated:
            return redirect_to_login(
                self.request.get_full_path(),
                self.get_login_url(),
                self.get_redirect_field_name(),
            )
        return super().handle_no_permission()


class ConfiguracionDashboardView(ConfiguracionPermissionRequiredMixin, TemplateView):
    template_name = 'vacunacion/configuracion/index.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        hoy = timezone.localdate() if hasattr(timezone, 'localdate') else timezone.now().date()
        context['total_grupos'] = GrupoPoblacional.objects.count()
        context['total_versiones_activas'] = GrupoPoblacionalVersion.objects.filter(activo=True).count()
        context['total_intervenciones'] = Intervencion.objects.count()
        context['total_dosis'] = DosisIntervencion.objects.count()
        context['total_esquemas_vigentes'] = EsquemaProgramatico.objects.operativos_en(hoy).count()
        context['total_esquemas'] = EsquemaProgramatico.objects.count()
        context['ultimas_auditorias'] = RegistroAuditoriaConfiguracion.objects.select_related('usuario')[:8]
        return context


# ==============================================================================
# GRUPOS POBLACIONALES Y VERSIONES
# ==============================================================================

class GrupoListView(ConfiguracionPermissionRequiredMixin, ListView):
    model = GrupoPoblacional
    template_name = 'vacunacion/configuracion/grupos_list.html'
    context_object_name = 'grupos'

    def get_queryset(self):
        return GrupoPoblacional.objects.prefetch_related('versiones').order_by('orden', 'nombre')


class GrupoCreateView(ConfiguracionPermissionRequiredMixin, CreateView):
    model = GrupoPoblacional
    form_class = GrupoPoblacionalForm
    template_name = 'vacunacion/configuracion/grupo_form.html'
    success_url = reverse_lazy('vacunacion:configuracion_grupos')

    def form_valid(self, form):
        try:
            crear_grupo_poblacional(
                codigo=form.cleaned_data['codigo'],
                nombre=form.cleaned_data['nombre'],
                descripcion=form.cleaned_data.get('descripcion', ''),
                orden=form.cleaned_data.get('orden', 1),
                activo=form.cleaned_data.get('activo', True),
                usuario=self.request.user,
                ip_address=self.request.META.get('REMOTE_ADDR')
            )
            messages.success(self.request, f"Grupo '{form.cleaned_data['nombre']}' creado exitosamente.")
            return redirect(self.success_url)
        except ValidationError as e:
            form.add_error(None, e)
            return self.form_invalid(form)


class GrupoUpdateView(ConfiguracionPermissionRequiredMixin, UpdateView):
    model = GrupoPoblacional
    form_class = GrupoPoblacionalForm
    template_name = 'vacunacion/configuracion/grupo_form.html'
    success_url = reverse_lazy('vacunacion:configuracion_grupos')

    def form_valid(self, form):
        messages.success(self.request, f"Grupo '{form.instance.nombre}' actualizado.")
        return super().form_valid(form)


class GrupoVersionCreateView(ConfiguracionPermissionRequiredMixin, CreateView):
    model = GrupoPoblacionalVersion
    form_class = GrupoPoblacionalVersionForm
    template_name = 'vacunacion/configuracion/grupo_version_form.html'

    def dispatch(self, request, *args, **kwargs):
        self.grupo = get_object_or_404(GrupoPoblacional, pk=kwargs['grupo_id'])
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['grupo'] = self.grupo
        return context

    def form_valid(self, form):
        try:
            crear_version_grupo_poblacional(
                grupo=self.grupo,
                vigente_desde=form.cleaned_data['vigente_desde'],
                vigente_hasta=form.cleaned_data.get('vigente_hasta'),
                edad_minima_meses=form.cleaned_data.get('edad_minima_meses'),
                edad_maxima_meses=form.cleaned_data.get('edad_maxima_meses'),
                nombre_version=form.cleaned_data.get('nombre_version', ''),
                descripcion=form.cleaned_data.get('descripcion', ''),
                activo=form.cleaned_data.get('activo', True),
                usuario=self.request.user,
                ip_address=self.request.META.get('REMOTE_ADDR')
            )
            messages.success(self.request, f"Nueva versión normativa registrada para el grupo '{self.grupo.nombre}'.")
            return redirect('vacunacion:configuracion_grupos')
        except ValidationError as e:
            form.add_error(None, e)
            return self.form_invalid(form)


class GrupoVersionCerrarView(ConfiguracionPermissionRequiredMixin, FormView):
    form_class = CerrarVigenciaVersionForm
    template_name = 'vacunacion/configuracion/grupo_version_cerrar.html'

    def dispatch(self, request, *args, **kwargs):
        self.version = get_object_or_404(GrupoPoblacionalVersion, pk=kwargs['pk'])
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['version'] = self.version
        return context

    def form_valid(self, form):
        try:
            cerrar_vigencia_version_grupo(
                version=self.version,
                fecha_cierre=form.cleaned_data['fecha_cierre'],
                usuario=self.request.user,
                ip_address=self.request.META.get('REMOTE_ADDR')
            )
            messages.success(self.request, f"Vigencia de versión cerrada al {form.cleaned_data['fecha_cierre'].strftime('%d/%m/%Y')}.")
            return redirect('vacunacion:configuracion_grupos')
        except ValidationError as e:
            form.add_error(None, e)
            return self.form_invalid(form)


# ==============================================================================
# INTERVENCIONES Y DOSIS
# ==============================================================================

class IntervencionListView(ConfiguracionPermissionRequiredMixin, ListView):
    model = Intervencion
    template_name = 'vacunacion/configuracion/intervenciones_list.html'
    context_object_name = 'intervenciones'

    def get_queryset(self):
        return Intervencion.objects.prefetch_related('dosis').order_by('orden', 'nombre')


class IntervencionCreateView(ConfiguracionPermissionRequiredMixin, CreateView):
    model = Intervencion
    form_class = IntervencionForm
    template_name = 'vacunacion/configuracion/intervencion_form.html'
    success_url = reverse_lazy('vacunacion:configuracion_intervenciones')

    def form_valid(self, form):
        try:
            crear_intervencion(
                codigo=form.cleaned_data['codigo'],
                nombre=form.cleaned_data['nombre'],
                nombre_corto=form.cleaned_data.get('nombre_corto', ''),
                descripcion=form.cleaned_data.get('descripcion', ''),
                tipo=form.cleaned_data.get('tipo', 'VACUNA'),
                orden=form.cleaned_data.get('orden', 1),
                activa=form.cleaned_data.get('activa', True),
                usuario=self.request.user,
                ip_address=self.request.META.get('REMOTE_ADDR')
            )
            messages.success(self.request, f"Intervención '{form.cleaned_data['nombre']}' creada exitosamente.")
            return redirect(self.success_url)
        except ValidationError as e:
            form.add_error(None, e)
            return self.form_invalid(form)


class IntervencionUpdateView(ConfiguracionPermissionRequiredMixin, UpdateView):
    model = Intervencion
    form_class = IntervencionForm
    template_name = 'vacunacion/configuracion/intervencion_form.html'
    success_url = reverse_lazy('vacunacion:configuracion_intervenciones')

    def form_valid(self, form):
        messages.success(self.request, f"Intervención '{form.instance.nombre}' actualizada.")
        return super().form_valid(form)


class DosisCreateView(ConfiguracionPermissionRequiredMixin, CreateView):
    model = DosisIntervencion
    form_class = DosisIntervencionForm
    template_name = 'vacunacion/configuracion/dosis_form.html'
    success_url = reverse_lazy('vacunacion:configuracion_intervenciones')

    def form_valid(self, form):
        try:
            crear_dosis_intervencion(
                intervencion=form.cleaned_data['intervencion'],
                codigo=form.cleaned_data['codigo'],
                nombre=form.cleaned_data['nombre'],
                orden=form.cleaned_data.get('orden', 1),
                activa=form.cleaned_data.get('activa', True),
                usuario=self.request.user,
                ip_address=self.request.META.get('REMOTE_ADDR')
            )
            messages.success(self.request, f"Dosis '{form.cleaned_data['nombre']}' agregada exitosamente.")
            return redirect(self.success_url)
        except ValidationError as e:
            form.add_error(None, e)
            return self.form_invalid(form)


class DosisUpdateView(ConfiguracionPermissionRequiredMixin, UpdateView):
    model = DosisIntervencion
    form_class = DosisIntervencionForm
    template_name = 'vacunacion/configuracion/dosis_form.html'
    success_url = reverse_lazy('vacunacion:configuracion_intervenciones')

    def form_valid(self, form):
        messages.success(self.request, f"Dosis '{form.instance.nombre}' actualizada.")
        return super().form_valid(form)


# ==============================================================================
# ESQUEMAS PROGRAMÁTICOS
# ==============================================================================

class EsquemaListView(ConfiguracionPermissionRequiredMixin, ListView):
    model = EsquemaProgramatico
    template_name = 'vacunacion/configuracion/esquemas_list.html'
    context_object_name = 'esquemas'

    def get_queryset(self):
        return EsquemaProgramatico.objects.select_related(
            'grupo_version',
            'grupo_version__grupo_poblacional',
            'dosis',
            'dosis__intervencion'
        ).order_by(
            'grupo_version__grupo_poblacional__orden',
            'orden',
            'dosis__intervencion__orden'
        )


class EsquemaCreateView(ConfiguracionPermissionRequiredMixin, CreateView):
    model = EsquemaProgramatico
    form_class = EsquemaProgramaticoForm
    template_name = 'vacunacion/configuracion/esquema_form.html'
    success_url = reverse_lazy('vacunacion:configuracion_esquemas')

    def form_valid(self, form):
        try:
            crear_esquema_programatico(
                grupo_version=form.cleaned_data['grupo_version'],
                dosis=form.cleaned_data['dosis'],
                vigente_desde=form.cleaned_data['vigente_desde'],
                vigente_hasta=form.cleaned_data.get('vigente_hasta'),
                orden=form.cleaned_data.get('orden', 1),
                activo=form.cleaned_data.get('activo', True),
                usuario=self.request.user,
                ip_address=self.request.META.get('REMOTE_ADDR')
            )
            messages.success(self.request, "Esquema programático registrado exitosamente.")
            return redirect(self.success_url)
        except ValidationError as e:
            form.add_error(None, e)
            return self.form_invalid(form)


class EsquemaUpdateView(ConfiguracionPermissionRequiredMixin, UpdateView):
    model = EsquemaProgramatico
    form_class = EsquemaProgramaticoForm
    template_name = 'vacunacion/configuracion/esquema_form.html'
    success_url = reverse_lazy('vacunacion:configuracion_esquemas')

    def form_valid(self, form):
        messages.success(self.request, "Esquema programático actualizado.")
        return super().form_valid(form)


class EsquemaCerrarView(ConfiguracionPermissionRequiredMixin, FormView):
    form_class = CerrarVigenciaEsquemaForm
    template_name = 'vacunacion/configuracion/esquema_cerrar.html'

    def dispatch(self, request, *args, **kwargs):
        self.esquema = get_object_or_404(EsquemaProgramatico, pk=kwargs['pk'])
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['esquema'] = self.esquema
        return context

    def form_valid(self, form):
        try:
            cerrar_vigencia_esquema(
                esquema=self.esquema,
                fecha_cierre=form.cleaned_data['fecha_cierre'],
                usuario=self.request.user,
                ip_address=self.request.META.get('REMOTE_ADDR')
            )
            messages.success(self.request, f"Vigencia del esquema cerrada al {form.cleaned_data['fecha_cierre'].strftime('%d/%m/%Y')}.")
            return redirect('vacunacion:configuracion_esquemas')
        except ValidationError as e:
            form.add_error(None, e)
            return self.form_invalid(form)
