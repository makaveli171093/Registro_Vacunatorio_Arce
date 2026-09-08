from django import forms
from .models import Intervencion


class FiltroHistorialForm(forms.Form):
    """
    Formulario para filtrar el historial de vacunación por rango de fechas e intervención.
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
    intervencion = forms.ModelChoiceField(
        queryset=Intervencion.objects.all().order_by('orden', 'nombre'),
        required=False,
        empty_label="Todas las intervenciones",
        widget=forms.Select(attrs={
            'class': 'form-select form-select-sm',
            'id': 'filtro-intervencion'
        }),
        label="Intervención"
    )

    def clean(self):
        cleaned_data = super().clean()
        fecha_desde = cleaned_data.get('fecha_desde')
        fecha_hasta = cleaned_data.get('fecha_hasta')

        if fecha_desde and fecha_hasta and fecha_desde > fecha_hasta:
            raise forms.ValidationError("La fecha 'Desde' no puede ser posterior a la fecha 'Hasta'.")

        return cleaned_data
