from django.contrib import admin
from .models import Vacuna, DosisVacuna, GrupoPoblacional


class DosisVacunaInline(admin.TabularInline):
    model = DosisVacuna
    extra = 1
    fields = ('codigo', 'nombre', 'orden', 'activa')
    ordering = ('orden',)


@admin.register(Vacuna)
class VacunaAdmin(admin.ModelAdmin):
    list_display = ('codigo', 'nombre', 'nombre_corto', 'activa', 'orden', 'created_at')
    list_filter = ('activa',)
    search_fields = ('codigo', 'nombre', 'nombre_corto')
    ordering = ('orden', 'nombre')
    inlines = [DosisVacunaInline]
    readonly_fields = ('created_at', 'updated_at')


@admin.register(DosisVacuna)
class DosisVacunaAdmin(admin.ModelAdmin):
    list_display = ('vacuna', 'codigo', 'nombre', 'activa', 'orden', 'created_at')
    list_filter = ('activa', 'vacuna')
    search_fields = ('codigo', 'nombre', 'vacuna__nombre', 'vacuna__codigo')
    ordering = ('vacuna', 'orden')
    readonly_fields = ('created_at', 'updated_at')


@admin.register(GrupoPoblacional)
class GrupoPoblacionalAdmin(admin.ModelAdmin):
    list_display = ('codigo', 'nombre', 'activo', 'orden', 'edad_minima_meses', 'edad_maxima_meses', 'created_at')
    list_filter = ('activo',)
    search_fields = ('codigo', 'nombre')
    ordering = ('orden', 'nombre')
    readonly_fields = ('created_at', 'updated_at')
