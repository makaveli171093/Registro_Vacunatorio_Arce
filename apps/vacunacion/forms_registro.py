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
