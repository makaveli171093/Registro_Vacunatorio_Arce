from django import forms
from django.utils import timezone
from .models import (
    GrupoPoblacional,
    GrupoPoblacionalVersion,
    Intervencion,
    DosisIntervencion,
    EsquemaProgramatico
)


class GrupoPoblacionalForm(forms.ModelForm):
    class Meta:
        model = GrupoPoblacional
        fields = ['codigo', 'nombre', 'descripcion', 'orden', 'activo']
        widgets = {
            'codigo': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ej. MENOR_1, MAYOR_60'}),
            'nombre': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ej. Menores de 1 año'}),
            'descripcion': forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'Descripción del grupo'}),
            'orden': forms.NumberInput(attrs={'class': 'form-control'}),
            'activo': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }


class GrupoPoblacionalVersionForm(forms.ModelForm):
    class Meta:
        model = GrupoPoblacionalVersion
        fields = ['nombre_version', 'descripcion', 'edad_minima_meses', 'edad_maxima_meses', 'vigente_desde', 'vigente_hasta', 'activo']
        widgets = {
            'nombre_version': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ej. Norma PAI 2026'}),
            'descripcion': forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'Detalles de la norma técnica'}),
            'edad_minima_meses': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'Opcional (ej. 0)'}),
            'edad_maxima_meses': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'Opcional (ej. 11)'}),
            'vigente_desde': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'vigente_hasta': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'activo': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }


class CerrarVigenciaVersionForm(forms.Form):
    fecha_cierre = forms.DateField(
        label="Fecha de Cierre de Vigencia",
        widget=forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
        help_text="Fecha final hasta la cual fue aplicable esta versión normativa."
    )


class IntervencionForm(forms.ModelForm):
    class Meta:
        model = Intervencion
        fields = ['codigo', 'nombre', 'nombre_corto', 'descripcion', 'tipo', 'orden', 'activa']
        widgets = {
            'codigo': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ej. PENTA, BCG, VIT_A'}),
            'nombre': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ej. Vacuna Pentavalente'}),
            'nombre_corto': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ej. Pentavalente'}),
            'descripcion': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
            'tipo': forms.Select(attrs={'class': 'form-select'}),
            'orden': forms.NumberInput(attrs={'class': 'form-control'}),
            'activa': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }


class DosisIntervencionForm(forms.ModelForm):
    class Meta:
        model = DosisIntervencion
        fields = ['intervencion', 'codigo', 'nombre', 'orden', 'activa']
        widgets = {
            'intervencion': forms.Select(attrs={'class': 'form-select'}),
            'codigo': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ej. 1RA, 2DA, UNICA, 100000_UI'}),
            'nombre': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ej. 1ra Dosis, 100.000 UI'}),
            'orden': forms.NumberInput(attrs={'class': 'form-control'}),
            'activa': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }


class EsquemaProgramaticoForm(forms.ModelForm):
    class Meta:
        model = EsquemaProgramatico
        fields = ['grupo_version', 'dosis', 'orden', 'vigente_desde', 'vigente_hasta', 'activo']
        widgets = {
            'grupo_version': forms.Select(attrs={'class': 'form-select'}),
            'dosis': forms.Select(attrs={'class': 'form-select'}),
            'orden': forms.NumberInput(attrs={'class': 'form-control'}),
            'vigente_desde': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'vigente_hasta': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'activo': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }


class CerrarVigenciaEsquemaForm(forms.Form):
    fecha_cierre = forms.DateField(
        label="Fecha de Cierre de Vigencia",
        widget=forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
        help_text="Fecha final hasta la cual fue aplicable este esquema programático."
    )
