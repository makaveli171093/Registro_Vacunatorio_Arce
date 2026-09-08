from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError

from .services_usuarios import es_ultimo_administrador_activo

User = get_user_model()


class UsuarioCrearForm(forms.ModelForm):
    """
    Formulario para la creación de nuevos usuarios institucionales.
    """
    password = forms.CharField(
        label="Contraseña",
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Ingrese una contraseña segura...'
        }),
        help_text="Mínimo 8 caracteres, no enteramente numérica ni común."
    )
    confirmar_password = forms.CharField(
        label="Confirmar Contraseña",
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Repita la contraseña...'
        })
    )
    perfil = forms.ModelChoiceField(
        queryset=Group.objects.all().order_by('name'),
        required=True,
        empty_label="Seleccione un perfil...",
        widget=forms.Select(attrs={'class': 'form-select'}),
        label="Perfil Operativo"
    )

    class Meta:
        model = User
        fields = ['username', 'first_name', 'last_name', 'email', 'perfil', 'is_active']
        widgets = {
            'username': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ej. maria.perez'}),
            'first_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Nombres'}),
            'last_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Apellidos'}),
            'email': forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'correo@institucion.gob.bo (Opcional)'}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }
        labels = {
            'username': 'Nombre de Usuario',
            'first_name': 'Nombres',
            'last_name': 'Apellidos',
            'email': 'Correo Electrónico (Opcional)',
            'is_active': 'Usuario Activo',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['first_name'].required = True
        self.fields['last_name'].required = True
        self.fields['email'].required = False
        self.fields['is_active'].initial = True

    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get('password')
        confirmar_password = cleaned_data.get('confirmar_password')

        if password and confirmar_password:
            if password != confirmar_password:
                self.add_error('confirmar_password', "Las contraseñas no coinciden.")
            else:
                # Validar con las reglas nativas de Django
                try:
                    user_dummy = User(
                        username=cleaned_data.get('username'),
                        first_name=cleaned_data.get('first_name'),
                        last_name=cleaned_data.get('last_name'),
                        email=cleaned_data.get('email')
                    )
                    validate_password(password, user=user_dummy)
                except ValidationError as e:
                    self.add_error('password', e)

        return cleaned_data

    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data['password'])
        if commit:
            user.save()
            perfil = self.cleaned_data.get('perfil')
            if perfil:
                user.groups.set([perfil])
        return user


class UsuarioEditarForm(forms.ModelForm):
    """
    Formulario para editar datos demográficos, estado y perfil de un usuario existente.
    """
    perfil = forms.ModelChoiceField(
        queryset=Group.objects.all().order_by('name'),
        required=True,
        empty_label="Seleccione un perfil...",
        widget=forms.Select(attrs={'class': 'form-select'}),
        label="Perfil Operativo"
    )

    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'email', 'perfil', 'is_active']
        widgets = {
            'first_name': forms.TextInput(attrs={'class': 'form-control'}),
            'last_name': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }
        labels = {
            'first_name': 'Nombres',
            'last_name': 'Apellidos',
            'email': 'Correo Electrónico (Opcional)',
            'is_active': 'Usuario Activo',
        }

    def __init__(self, *args, requesting_user=None, **kwargs):
        self.requesting_user = requesting_user
        super().__init__(*args, **kwargs)
        self.fields['first_name'].required = True
        self.fields['last_name'].required = True
        self.fields['email'].required = False

        if self.instance.pk:
            grupo_actual = self.instance.groups.first()
            if grupo_actual:
                self.fields['perfil'].initial = grupo_actual

    def clean(self):
        cleaned_data = super().clean()
        is_active = cleaned_data.get('is_active')
        nuevo_perfil = cleaned_data.get('perfil')

        # 1. Proteger al propio administrador (no puede desactivarse a sí mismo)
        if self.requesting_user and self.instance.pk == self.requesting_user.pk:
            if not is_active:
                self.add_error('is_active', "No puede desactivar su propia cuenta de usuario.")
        elif es_ultimo_administrador_activo(self.instance) and not is_active:
            self.add_error('is_active', "No se puede desactivar al único administrador activo del sistema.")

        # 2. Proteger al último administrador activo de perder su rol
        if es_ultimo_administrador_activo(self.instance):
            if nuevo_perfil and nuevo_perfil.name != 'Administrador' and not self.instance.is_superuser:
                self.add_error('perfil', "No se puede retirar el perfil de Administrador al único administrador activo.")

        return cleaned_data

    def save(self, commit=True):
        user = super().save(commit=commit)
        perfil = self.cleaned_data.get('perfil')
        if perfil:
            user.groups.set([perfil])
        return user


class UsuarioCambiarPasswordForm(forms.Form):
    """
    Formulario para restablecer la contraseña de un usuario.
    """
    password = forms.CharField(
        label="Nueva Contraseña",
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Ingrese la nueva contraseña...'
        }),
        help_text="Mínimo 8 caracteres, no enteramente numérica ni común."
    )
    confirmar_password = forms.CharField(
        label="Confirmar Nueva Contraseña",
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Repita la nueva contraseña...'
        })
    )

    def __init__(self, *args, user_target=None, **kwargs):
        self.user_target = user_target
        super().__init__(*args, **kwargs)

    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get('password')
        confirmar_password = cleaned_data.get('confirmar_password')

        if password and confirmar_password:
            if password != confirmar_password:
                self.add_error('confirmar_password', "Las contraseñas no coinciden.")
            else:
                try:
                    validate_password(password, user=self.user_target)
                except ValidationError as e:
                    self.add_error('password', e)

        return cleaned_data

    def save(self):
        if self.user_target:
            self.user_target.set_password(self.cleaned_data['password'])
            self.user_target.save()
        return self.user_target
