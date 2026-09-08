from django import forms
from django.utils import timezone
from apps.pacientes.models import Paciente, SexoChoices
from apps.vacunacion.models import EsquemaProgramatico


class RapidoPacienteForm(forms.ModelForm):
    """
    Formulario modal accesible para el registro rápido de pacientes
    directamente desde la interfaz del Registro Diario de Vacunación.
    """
    class Meta:
        model = Paciente
        fields = [
            'ci',
            'nombres',
            'primer_apellido',
            'segundo_apellido',
            'fecha_nacimiento',
            'sexo',
            'celular',
        ]
        widgets = {
            'ci': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ej. 1234567 (opcional)',
                'autocomplete': 'off'
            }),
            'nombres': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Nombres del paciente',
                'required': True,
                'autocomplete': 'off'
            }),
            'primer_apellido': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Primer apellido',
                'required': True,
                'autocomplete': 'off'
            }),
            'segundo_apellido': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Segundo apellido (opcional)',
                'autocomplete': 'off'
            }),
            'fecha_nacimiento': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date',
                'required': True
            }),
            'sexo': forms.Select(attrs={
                'class': 'form-select',
                'required': True
            }),
            'celular': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ej. 70000000 (opcional)',
                'autocomplete': 'off'
            }),
        }

    def clean_ci(self):
        ci = self.cleaned_data.get('ci')
        if ci:
            ci = ci.strip()
            return ci if ci else None
        return None

    def clean_celular(self):
        celular = self.cleaned_data.get('celular')
        if celular:
            celular = celular.strip()
            return celular if celular else None
        return None

    def clean_segundo_apellido(self):
        segundo_apellido = self.cleaned_data.get('segundo_apellido')
        if segundo_apellido:
            segundo_apellido = segundo_apellido.strip()
            return segundo_apellido if segundo_apellido else None
        return None

    def clean_fecha_nacimiento(self):
        fecha = self.cleaned_data.get('fecha_nacimiento')
        hoy = timezone.localdate() if hasattr(timezone, 'localdate') else timezone.now().date()
        if fecha and fecha > hoy:
            raise forms.ValidationError("La fecha de nacimiento no puede estar en el futuro.")
        return fecha


class GuardarAtencionForm(forms.Form):
    """
    Formulario de validación del POST para registrar o completar una atención de vacunación.
    Garantiza que la entrada HTTP tenga estructura válida y IDs existentes antes de delegar
    las validaciones clínicas de negocio al servicio registrar_atencion_vacunacion().
    """
    paciente_id = forms.IntegerField(widget=forms.HiddenInput())
    fecha_atencion = forms.DateField(widget=forms.HiddenInput())
    esquemas = forms.ModelMultipleChoiceField(
        queryset=EsquemaProgramatico.objects.all(),
        required=True,
        error_messages={
            'required': "Seleccione al menos una intervención para registrar la atención.",
            'invalid_choice': "Uno o más esquemas seleccionados no existen en el catálogo."
        }
    )
    observaciones = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 2,
            'placeholder': 'Observaciones generales de la atención o indicaciones médicas (opcional)...'
        })
    )


class EditarAplicacionForm(forms.Form):
    """
    Formulario modal accesible para la edición o corrección simple de una aplicación
    registrada durante el día actual.
    Filtra contextualmente las opciones para mostrar únicamente esquemas compatibles
    con la edad del paciente y excluir dosis ya administradas en otras aplicaciones de la atención.
    """
    esquema_programatico = forms.ModelChoiceField(
        queryset=EsquemaProgramatico.objects.all(),
        required=True,
        empty_label="-- Seleccione la nueva intervención / dosis --",
        widget=forms.Select(attrs={
            'class': 'form-select',
            'required': True,
        }),
        error_messages={
            'required': "Debe seleccionar un esquema programático para la aplicación.",
            'invalid_choice': "El esquema seleccionado no existe o no es válido."
        }
    )
    observaciones = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={
            'class': 'form-control form-control-sm',
            'rows': 2,
            'placeholder': 'Observaciones específicas de esta aplicación (opcional)...'
        })
    )

    def __init__(self, *args, aplicacion_actual=None, **kwargs):
        super().__init__(*args, **kwargs)
        if aplicacion_actual:
            paciente = aplicacion_actual.atencion.paciente
            fecha_atencion = aplicacion_actual.atencion.fecha_atencion

            # Dosis utilizadas en OTRAS aplicaciones de la misma atención
            dosis_otras = set(
                aplicacion_actual.atencion.aplicaciones.exclude(pk=aplicacion_actual.pk).values_list('dosis_id', flat=True)
            )

            # Obtener esquemas disponibles mediante selector de dominio
            from .selectors import obtener_catalogo_disponible_para_paciente
            catalogo_data = obtener_catalogo_disponible_para_paciente(paciente, fecha_atencion)

            esquemas_ids = []
            for g_data in catalogo_data.get('grupos_etarios', []) + catalogo_data.get('grupos_especiales', []):
                for item in g_data.get('esquemas', []):
                    esq_id = item['esquema'].id
                    dosis_id = item['dosis'].id
                    # Incluir si no está en otras aplicaciones (permitiendo la propia aplicación actual)
                    if dosis_id not in dosis_otras:
                        esquemas_ids.append(esq_id)

            # Asegurar que el esquema actual siempre esté disponible para edición de observaciones
            if aplicacion_actual.esquema_programatico_id not in esquemas_ids:
                esquemas_ids.append(aplicacion_actual.esquema_programatico_id)

            qs = EsquemaProgramatico.objects.filter(
                id__in=esquemas_ids
            ).select_related(
                'dosis__intervencion',
                'dosis',
                'grupo_version__grupo_poblacional'
            ).order_by(
                'dosis__intervencion__nombre',
                'dosis__orden',
                'grupo_version__grupo_poblacional__nombre'
            )
            self.fields['esquema_programatico'].queryset = qs
            self.fields['esquema_programatico'].label_from_instance = (
                lambda obj: f"{obj.dosis.intervencion.nombre} — {obj.dosis.nombre} ({obj.grupo_version.grupo_poblacional.nombre})"
            )

