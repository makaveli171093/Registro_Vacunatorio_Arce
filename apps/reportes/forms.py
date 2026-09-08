from datetime import date
from django import forms
from django.utils import timezone

from apps.vacunacion.models import GrupoPoblacional, Intervencion, DosisIntervencion
from apps.pacientes.models import SexoChoices


class ReporteVacunacionFiltroForm(forms.Form):
    """
    Formulario de filtrado para el Reporte Operativo de Vacunación.
    """
    fecha_desde = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={
            'type': 'date',
            'class': 'form-control form-control-sm',
            'id': 'filtro-fecha-desde'
        }),
        label="Desde"
    )
    fecha_hasta = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={
            'type': 'date',
            'class': 'form-control form-control-sm',
            'id': 'filtro-fecha-hasta'
        }),
        label="Hasta"
    )
    grupo = forms.ModelChoiceField(
        queryset=GrupoPoblacional.objects.filter(activo=True).order_by('orden', 'nombre'),
        required=False,
        empty_label="Todos los grupos",
        widget=forms.Select(attrs={
            'class': 'form-select form-select-sm',
            'id': 'filtro-grupo'
        }),
        label="Grupo Poblacional"
    )
    intervencion = forms.ModelChoiceField(
        queryset=Intervencion.objects.filter(activa=True).order_by('orden', 'nombre'),
        required=False,
        empty_label="Todas las intervenciones",
        widget=forms.Select(attrs={
            'class': 'form-select form-select-sm',
            'id': 'filtro-intervencion',
            'hx-get': '/reportes/vacunacion/dosis-opciones/',
            'hx-target': '#filtro-dosis',
            'hx-trigger': 'change'
        }),
        label="Intervención"
    )
    dosis = forms.ModelChoiceField(
        queryset=DosisIntervencion.objects.all().order_by('intervencion__orden', 'orden'),
        required=False,
        empty_label="Todas las dosis",
        widget=forms.Select(attrs={
            'class': 'form-select form-select-sm',
            'id': 'filtro-dosis'
        }),
        label="Dosis"
    )
    sexo = forms.ChoiceField(
        choices=[('', 'Todos los sexos')] + list(SexoChoices.choices),
        required=False,
        widget=forms.Select(attrs={
            'class': 'form-select form-select-sm',
            'id': 'filtro-sexo'
        }),
        label="Sexo"
    )
    paciente_id = forms.IntegerField(
        required=False,
        widget=forms.HiddenInput(attrs={
            'id': 'filtro-paciente-id'
        })
    )
    paciente_nombre = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control form-control-sm',
            'id': 'filtro-paciente-nombre',
            'placeholder': 'Buscar paciente por C.I. o nombre...',
            'autocomplete': 'off',
            'hx-get': '/reportes/vacunacion/buscar-pacientes/',
            'hx-trigger': 'keyup changed delay:250ms, search',
            'hx-target': '#resultados-busqueda-paciente-reporte',
            'hx-indicator': '#paciente-spinner-reporte'
        }),
        label="Paciente"
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Si se envió una intervención específica, ajustar el queryset de dosis
        intervencion_val = self.data.get('intervencion') or self.initial.get('intervencion')
        if intervencion_val:
            try:
                self.fields['dosis'].queryset = DosisIntervencion.objects.filter(
                    intervencion_id=intervencion_val
                ).order_by('orden')
            except (ValueError, TypeError):
                pass
        else:
            self.fields['dosis'].queryset = DosisIntervencion.objects.all().order_by('intervencion__orden', 'orden')
