from django.contrib import admin
from .models import (
    Intervencion,
    DosisIntervencion,
    GrupoPoblacional,
    GrupoPoblacionalVersion,
    EsquemaProgramatico
)


class DosisIntervencionInline(admin.TabularInline):
    model = DosisIntervencion
    extra = 1
    fields = ('codigo', 'nombre', 'orden', 'activa')
    ordering = ('orden',)


@admin.register(Intervencion)
class IntervencionAdmin(admin.ModelAdmin):
    list_display = ('codigo', 'nombre', 'nombre_corto', 'tipo', 'activa', 'orden', 'created_at')
    list_filter = ('tipo', 'activa')
    search_fields = ('codigo', 'nombre', 'nombre_corto')
    ordering = ('orden', 'nombre')
    inlines = [DosisIntervencionInline]
    readonly_fields = ('created_at', 'updated_at')


@admin.register(DosisIntervencion)
class DosisIntervencionAdmin(admin.ModelAdmin):
    list_display = ('intervencion', 'codigo', 'nombre', 'activa', 'orden', 'created_at')
    list_filter = ('activa', 'intervencion__tipo', 'intervencion')
    search_fields = ('codigo', 'nombre', 'intervencion__nombre', 'intervencion__codigo')
    ordering = ('intervencion', 'orden')
    readonly_fields = ('created_at', 'updated_at')


class GrupoPoblacionalVersionInline(admin.TabularInline):
    model = GrupoPoblacionalVersion
    extra = 1
    fields = ('nombre_version', 'edad_minima_meses', 'edad_maxima_meses', 'vigente_desde', 'vigente_hasta', 'activo')
    ordering = ('-vigente_desde',)


@admin.register(GrupoPoblacional)
class GrupoPoblacionalAdmin(admin.ModelAdmin):
    list_display = ('codigo', 'nombre', 'activo', 'orden', 'created_at')
    list_filter = ('activo',)
    search_fields = ('codigo', 'nombre')
    ordering = ('orden', 'nombre')
    inlines = [GrupoPoblacionalVersionInline]
    readonly_fields = ('created_at', 'updated_at')


@admin.register(GrupoPoblacionalVersion)
class GrupoPoblacionalVersionAdmin(admin.ModelAdmin):
    list_display = ('grupo_poblacional', 'nombre_version', 'rango_edad_str', 'vigente_desde', 'vigente_hasta', 'estado_vigencia', 'activo')
    list_filter = ('activo', 'grupo_poblacional', 'vigente_desde')
    search_fields = ('grupo_poblacional__nombre', 'grupo_poblacional__codigo', 'nombre_version')
    ordering = ('grupo_poblacional__orden', '-vigente_desde')
    readonly_fields = ('created_at', 'updated_at')


@admin.register(EsquemaProgramatico)
class EsquemaProgramaticoAdmin(admin.ModelAdmin):
    list_select_related = ('grupo_version', 'grupo_version__grupo_poblacional', 'dosis', 'dosis__intervencion')
    list_display = ('get_grupo_poblacional', 'grupo_version', 'get_intervencion', 'dosis', 'orden', 'vigente_desde', 'vigente_hasta', 'estado_vigencia', 'activo')
    list_filter = ('grupo_version__grupo_poblacional', 'dosis__intervencion__tipo', 'dosis__intervencion', 'activo', 'vigente_desde')
    search_fields = (
        'grupo_version__grupo_poblacional__nombre',
        'dosis__intervencion__nombre',
        'dosis__intervencion__codigo',
        'dosis__nombre'
    )
    ordering = ('grupo_version__grupo_poblacional__orden', 'orden')
    readonly_fields = ('created_at', 'updated_at')

    @admin.display(description="Grupo", ordering="grupo_version__grupo_poblacional__nombre")
    def get_grupo_poblacional(self, obj):
        return obj.grupo_version.grupo_poblacional.nombre

    @admin.display(description="Intervención", ordering="dosis__intervencion__nombre")
    def get_intervencion(self, obj):
        return obj.dosis.intervencion.nombre
