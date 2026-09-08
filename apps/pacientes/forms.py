from datetime import date
from django import forms
from django.utils import timezone
from .models import Paciente, SexoChoices


class PacienteForm(forms.ModelForm):
    """
    Formulario institucional para la creación y edición de datos de pacientes.
    Aplica normalizaciones para unicidad condicional de C.I., validación de fecha
    de nacimiento y controles de accesibilidad.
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
            if not ci:
                return None
            # Validar unicidad condicional excluyendo a la instancia actual en edición
            qs = Paciente.objects.filter(ci=ci)
            if self.instance and self.instance.pk:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                raise forms.ValidationError(f"Ya existe otro paciente registrado con la C.I. '{ci}'.")
            return ci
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


class PacienteFiltroForm(forms.Form):
    """
    Formulario de filtros para el listado de pacientes.
    Permite filtrar por búsqueda textual, estado activo/inactivo y sexo.
    """
    ESTADO_CHOICES = [
        ('activos', 'Solo Activos'),
        ('inactivos', 'Solo Inactivos'),
        ('todos', 'Todos los Estados'),
    ]

    SEXO_CHOICES = [
        ('', 'Todos los sexos'),
        (SexoChoices.FEMENINO, 'Femenino'),
        (SexoChoices.MASCULINO, 'Masculino'),
    ]

    q = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control form-control-sm',
            'placeholder': 'Buscar por nombre, apellido, CI o celular...',
            'autocomplete': 'off'
        })
    )
    estado = forms.ChoiceField(
        required=False,
        choices=ESTADO_CHOICES,
        initial='activos',
        widget=forms.Select(attrs={
            'class': 'form-select form-select-sm'
        })
    )
    sexo = forms.ChoiceField(
        required=False,
        choices=SEXO_CHOICES,
        widget=forms.Select(attrs={
            'class': 'form-select form-select-sm'
        })
    )
