from django.contrib import admin
from .models import Paciente


@admin.register(Paciente)
class PacienteAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'ci',
        'primer_apellido',
        'segundo_apellido',
        'nombres',
        'fecha_nacimiento',
        'sexo',
        'celular',
        'activo',
        'created_at',
    )
    list_filter = ('activo', 'sexo', 'created_at')
    search_fields = ('ci', 'primer_apellido', 'segundo_apellido', 'nombres', 'celular')
    ordering = ('primer_apellido', 'segundo_apellido', 'nombres')
    date_hierarchy = 'fecha_nacimiento'
    readonly_fields = (
        'created_at',
        'updated_at',
        'creado_por',
        'modificado_por',
        'desactivado_el',
        'desactivado_por',
        'reactivado_el',
        'reactivado_por',
    )
    fieldsets = (
        ('Identificación y Contacto', {
            'fields': ('ci', 'celular', 'activo')
        }),
        ('Información Personal', {
            'fields': ('nombres', 'primer_apellido', 'segundo_apellido', 'fecha_nacimiento', 'sexo')
        }),
        ('Auditoría', {
            'fields': (
                'created_at',
                'updated_at',
                'creado_por',
                'modificado_por',
                'desactivado_el',
                'desactivado_por',
                'reactivado_el',
                'reactivado_por',
            ),
            'classes': ('collapse',)
        }),
    )
