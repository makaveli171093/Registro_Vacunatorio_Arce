from django.contrib import admin
from .models import RegistroAuditoriaConfiguracion


@admin.register(RegistroAuditoriaConfiguracion)
class RegistroAuditoriaConfiguracionAdmin(admin.ModelAdmin):
    list_display = ('fecha_hora', 'usuario', 'accion', 'entidad', 'identificador_objeto')
    list_filter = ('accion', 'entidad', 'fecha_hora')
    search_fields = ('identificador_objeto', 'usuario__username', 'entidad')
    readonly_fields = ('fecha_hora', 'usuario', 'accion', 'entidad', 'identificador_objeto', 'datos_anteriores', 'datos_nuevos', 'ip_address')
    ordering = ('-fecha_hora',)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
