from django.contrib import admin
from .models import (
    Intervencion,
    DosisIntervencion,
    GrupoPoblacional,
    GrupoPoblacionalVersion,
    EsquemaProgramatico,
    AtencionVacunacion,
    AplicacionIntervencion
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


class AplicacionIntervencionInline(admin.TabularInline):
    model = AplicacionIntervencion
    extra = 0
    fields = ('esquema_programatico', 'dosis', 'registrado_por', 'observaciones', 'created_at')
    readonly_fields = ('esquema_programatico', 'dosis', 'registrado_por', 'observaciones', 'created_at')
    ordering = ('esquema_programatico__orden',)

    def has_add_permission(self, request, obj=None):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(AtencionVacunacion)
class AtencionVacunacionAdmin(admin.ModelAdmin):
    list_select_related = ('paciente', 'creada_por')
    list_display = ('paciente', 'fecha_atencion', 'get_edad_paciente', 'get_cantidad_aplicaciones', 'creada_por', 'created_at')
    list_filter = ('fecha_atencion', 'creada_por')
    search_fields = (
        'paciente__nombres',
        'paciente__primer_apellido',
        'paciente__segundo_apellido',
        'paciente__ci'
    )
    ordering = ('-fecha_atencion', '-created_at')
    inlines = [AplicacionIntervencionInline]
    readonly_fields = ('paciente', 'fecha_atencion', 'observaciones', 'creada_por', 'created_at', 'updated_at')

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    @admin.display(description="Edad en Atención")
    def get_edad_paciente(self, obj):
        edad = obj.edad_paciente
        return f"{edad.total_meses}m ({edad})" if edad else "-"

    @admin.display(description="N° Aplicaciones")
    def get_cantidad_aplicaciones(self, obj):
        return obj.aplicaciones.count()


@admin.register(AplicacionIntervencion)
class AplicacionIntervencionAdmin(admin.ModelAdmin):
    list_select_related = (
        'atencion__paciente',
        'esquema_programatico__grupo_version__grupo_poblacional',
        'dosis__intervencion',
        'registrado_por'
    )
    list_display = ('get_paciente', 'get_fecha_atencion', 'get_intervencion', 'dosis', 'registrado_por', 'created_at')
    list_filter = ('atencion__fecha_atencion', 'dosis__intervencion', 'registrado_por')
    search_fields = (
        'atencion__paciente__nombres',
        'atencion__paciente__primer_apellido',
        'atencion__paciente__ci',
        'dosis__nombre',
        'dosis__intervencion__nombre'
    )
    ordering = ('-atencion__fecha_atencion', 'esquema_programatico__orden')
    readonly_fields = ('atencion', 'esquema_programatico', 'dosis', 'registrado_por', 'observaciones', 'created_at', 'updated_at')

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    @admin.display(description="Paciente", ordering="atencion__paciente__primer_apellido")
    def get_paciente(self, obj):
        return obj.atencion.paciente.nombre_completo

    @admin.display(description="Fecha Atención", ordering="atencion__fecha_atencion")
    def get_fecha_atencion(self, obj):
        return obj.atencion.fecha_atencion.strftime('%d/%m/%Y')

    @admin.display(description="Intervención", ordering="dosis__intervencion__nombre")
    def get_intervencion(self, obj):
        return obj.dosis.intervencion.nombre

