from django.db import models
from django.conf import settings
from django.core.exceptions import ValidationError
from django.utils import timezone
from apps.core.models import TimeStampedModel
from .validators import (
    validar_intervalo_vigencia,
    validar_rango_edades,
    validar_contencion_temporal_esquema,
    validar_fecha_atencion,
    validar_consistencia_esquema_dosis,
    validar_vigencia_esquema_para_fecha,
    validar_inmutabilidad_intervencion_utilizada,
    validar_inmutabilidad_dosis_utilizada,
    validar_inmutabilidad_grupo_poblacional_utilizado,
    validar_inmutabilidad_esquema_utilizado,
    validar_cierre_vigencia_esquema_aplicaciones,
    validar_inmutabilidad_version_grupo_utilizada,
    validar_cierre_vigencia_version_aplicaciones
)


class TipoIntervencion(models.TextChoices):
    VACUNA = 'VACUNA', 'Vacuna'
    SUPLEMENTO = 'SUPLEMENTO', 'Suplemento'
    OTRO = 'OTRO', 'Otro'


class Intervencion(TimeStampedModel):
    """
    Catálogo general de intervenciones en salud (vacunas, suplementos, biológicos, etc.).
    Permite administrar de forma unificada cualquier producto o acción sanitaria registrable.
    """
    codigo = models.CharField(
        max_length=20,
        unique=True,
        verbose_name="Código",
        help_text="Identificador técnico único y estable (ej. PENTA, BCG, IPV, VIT_A)"
    )
    nombre = models.CharField(
        max_length=100,
        verbose_name="Nombre",
        help_text="Nombre completo oficial de la intervención"
    )
    nombre_corto = models.CharField(
        max_length=50,
        blank=True,
        verbose_name="Nombre Corto",
        help_text="Nombre abreviado para visualización en tablas y reportes"
    )
    descripcion = models.TextField(
        blank=True,
        verbose_name="Descripción",
        help_text="Detalles clínicos, composición o notas sobre la intervención"
    )
    tipo = models.CharField(
        max_length=20,
        choices=TipoIntervencion.choices,
        default=TipoIntervencion.VACUNA,
        verbose_name="Tipo de Intervención",
        help_text="Clasificación programática de la intervención"
    )
    activa = models.BooleanField(
        default=True,
        verbose_name="Activa",
        help_text="Indica si la intervención está disponible para nuevos registros"
    )
    orden = models.PositiveSmallIntegerField(
        default=1,
        verbose_name="Orden de Visualización",
        help_text="Posición en listados y planillas"
    )

    class Meta:
        verbose_name = "Intervención"
        verbose_name_plural = "Intervenciones"
        ordering = ['orden', 'nombre']

    def clean(self):
        super().clean()
        if self.codigo:
            self.codigo = self.codigo.strip().upper()
        if self.nombre:
            self.nombre = self.nombre.strip()
        if self.nombre_corto:
            self.nombre_corto = self.nombre_corto.strip()
        validar_inmutabilidad_intervencion_utilizada(
            self,
            self.codigo,
            self.nombre,
            self.tipo,
            self.nombre_corto
        )

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.nombre} ({self.codigo})"


class DosisIntervencion(TimeStampedModel):
    """
    Catálogo de dosis o aplicaciones posibles para cada intervención (1ra, 2da, única, refuerzo, etc.).
    """
    intervencion = models.ForeignKey(
        Intervencion,
        on_delete=models.PROTECT,
        related_name='dosis',
        verbose_name="Intervención",
        help_text="Intervención a la que pertenece esta dosis o aplicación"
    )
    codigo = models.CharField(
        max_length=20,
        verbose_name="Código de Dosis",
        help_text="Identificador técnico de la dosis (ej. 1RA, 2DA, 3RA, UNICA, 100000_UI, REFUERZO_1)"
    )
    nombre = models.CharField(
        max_length=50,
        verbose_name="Nombre de Dosis",
        help_text="Nombre legible de la dosis (ej. 1ra Dosis, Dosis Única, 100.000 UI)"
    )
    orden = models.PositiveSmallIntegerField(
        default=1,
        verbose_name="Orden",
        help_text="Secuencia cronológica dentro del esquema de la intervención"
    )
    activa = models.BooleanField(
        default=True,
        verbose_name="Activa",
        help_text="Indica si la dosis está activa para selección"
    )

    class Meta:
        verbose_name = "Dosis de Intervención"
        verbose_name_plural = "Dosis de Intervenciones"
        ordering = ['intervencion', 'orden', 'codigo']
        constraints = [
            models.UniqueConstraint(
                fields=['intervencion', 'codigo'],
                name='unique_dosis_por_intervencion'
            )
        ]

    def clean(self):
        super().clean()
        if self.codigo:
            self.codigo = self.codigo.strip().upper()
        if self.nombre:
            self.nombre = self.nombre.strip()
        validar_inmutabilidad_dosis_utilizada(
            self,
            self.intervencion_id,
            self.codigo,
            self.nombre
        )

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.intervencion.nombre} — {self.nombre}"


class GrupoPoblacional(TimeStampedModel):
    """
    Identidad programática permanente del grupo poblacional (ej. MENOR_1, 1_ANIO, TRAB_SALUD).
    Los rangos etarios y criterios normativos se versionan temporalmente en GrupoPoblacionalVersion.
    """
    codigo = models.CharField(
        max_length=30,
        unique=True,
        verbose_name="Código",
        help_text="Identificador técnico único (ej. MENOR_1, 1_ANIO, PERSONAL_SALUD, MAYOR_60)"
    )
    nombre = models.CharField(
        max_length=100,
        verbose_name="Nombre",
        help_text="Nombre descriptivo del grupo poblacional"
    )
    descripcion = models.TextField(
        blank=True,
        verbose_name="Descripción",
        help_text="Detalles o criterios de inclusión para este grupo"
    )
    activo = models.BooleanField(
        default=True,
        verbose_name="Activo",
        help_text="Indica si el grupo poblacional está habilitado"
    )
    orden = models.PositiveSmallIntegerField(
        default=1,
        verbose_name="Orden",
        help_text="Orden de visualización en formularios y reportes"
    )

    class Meta:
        verbose_name = "Grupo Poblacional"
        verbose_name_plural = "Grupos Poblacionales"
        ordering = ['orden', 'nombre']

    def clean(self):
        super().clean()
        if self.codigo:
            self.codigo = self.codigo.strip().upper()
        if self.nombre:
            self.nombre = self.nombre.strip()
        validar_inmutabilidad_grupo_poblacional_utilizado(
            self,
            self.codigo,
            self.nombre
        )

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def version_vigente_en(self, fecha=None):
        """Retorna la versión operativa (activa y vigente) del grupo para la fecha indicada."""
        return self.versiones.operativos_en(fecha).first()

    def version_historica_en(self, fecha=None):
        """Retorna la versión normativa histórica del grupo para la fecha indicada, sin filtrar por activo."""
        return self.versiones.historicos_en(fecha).first()

    @property
    def version_actual(self):
        return self.version_vigente_en()

    def __str__(self):
        return f"{self.nombre} ({self.codigo})"


class GrupoPoblacionalVersionQuerySet(models.QuerySet):
    def operativos_en(self, fecha=None):
        """
        Filtra versiones normativas activas y operativas en una fecha (vigencia + grupo y versión activos).
        Usado para la captura normal de registros actuales.
        """
        if fecha is None:
            fecha = timezone.localdate() if hasattr(timezone, 'localdate') else timezone.now().date()
        return self.filter(
            activo=True,
            grupo_poblacional__activo=True,
            vigente_desde__lte=fecha
        ).filter(
            models.Q(vigente_hasta__gte=fecha) | models.Q(vigente_hasta__isnull=True)
        )

    def historicos_en(self, fecha=None):
        """
        Filtra versiones normativas vigentes en una fecha sin considerar el flag de habilitación administrativa 'activo'.
        Usado para reconstrucción normativa, auditoría, reportes históricos y futura captura atrasada.
        """
        if fecha is None:
            fecha = timezone.localdate() if hasattr(timezone, 'localdate') else timezone.now().date()
        return self.filter(
            vigente_desde__lte=fecha
        ).filter(
            models.Q(vigente_hasta__gte=fecha) | models.Q(vigente_hasta__isnull=True)
        )

    def vigentes_en(self, fecha=None):
        """
        [DEPRECADO] Alias compatible con versiones anteriores.
        Usar preferentemente 'operativos_en(fecha)' para captura operativa o 'historicos_en(fecha)' para reconstrucción histórica.
        """
        return self.operativos_en(fecha)


class GrupoPoblacionalVersion(TimeStampedModel):
    """
    Versión normativa de un grupo poblacional con rangos etarios y vigencia temporal.
    Permite que los rangos etarios cambien en el tiempo sin reescribir la historia.
    """
    grupo_poblacional = models.ForeignKey(
        GrupoPoblacional,
        on_delete=models.PROTECT,
        related_name='versiones',
        verbose_name="Grupo Poblacional",
        help_text="Grupo poblacional al que pertenece esta versión normativa"
    )
    nombre_version = models.CharField(
        max_length=100,
        blank=True,
        verbose_name="Nombre de Versión",
        help_text="Identificador de la norma (ej. Norma PAI 2026, Modificación 2028)"
    )
    descripcion = models.TextField(
        blank=True,
        verbose_name="Descripción Normativa",
        help_text="Criterios de inclusión o detalles de la norma técnica"
    )
    edad_minima_meses = models.PositiveIntegerField(
        null=True,
        blank=True,
        verbose_name="Edad Mínima (Meses)",
        help_text="Límite inferior de edad en meses cumplidos"
    )
    edad_maxima_meses = models.PositiveIntegerField(
        null=True,
        blank=True,
        verbose_name="Edad Máxima (Meses)",
        help_text="Límite superior de edad en meses cumplidos"
    )
    vigente_desde = models.DateField(
        verbose_name="Vigente Desde",
        help_text="Fecha obligatoria de inicio de vigencia de esta versión"
    )
    vigente_hasta = models.DateField(
        null=True,
        blank=True,
        verbose_name="Vigente Hasta",
        help_text="Fecha opcional de término de vigencia (NULL = vigente actualmente)"
    )
    activo = models.BooleanField(
        default=True,
        verbose_name="Activa",
        help_text="Indica si esta versión está habilitada"
    )

    objects = GrupoPoblacionalVersionQuerySet.as_manager()

    class Meta:
        verbose_name = "Versión de Grupo Poblacional"
        verbose_name_plural = "Versiones de Grupos Poblacionales"
        ordering = ['grupo_poblacional__orden', '-vigente_desde']
        constraints = [
            models.UniqueConstraint(
                fields=['grupo_poblacional', 'vigente_desde'],
                name='unique_grupo_version_inicio'
            )
        ]

    def clean(self):
        super().clean()
        validar_inmutabilidad_version_grupo_utilizada(
            self,
            self.grupo_poblacional_id,
            self.edad_minima_meses,
            self.edad_maxima_meses,
            self.vigente_desde
        )
        validar_cierre_vigencia_version_aplicaciones(self, self.vigente_hasta)
        validar_rango_edades(self.edad_minima_meses, self.edad_maxima_meses)
        validar_intervalo_vigencia(self.vigente_desde, self.vigente_hasta)

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    @property
    def rango_edad_str(self):
        if self.edad_minima_meses is not None and self.edad_maxima_meses is not None:
            return f"{self.edad_minima_meses} a {self.edad_maxima_meses} meses"
        elif self.edad_minima_meses is not None:
            return f"Desde {self.edad_minima_meses} meses"
        elif self.edad_maxima_meses is not None:
            return f"Hasta {self.edad_maxima_meses} meses"
        return "Sin límite de edad"

    @property
    def estado_vigencia(self):
        if not self.activo or not self.grupo_poblacional.activo:
            return "INACTIVO"
        hoy = timezone.localdate() if hasattr(timezone, 'localdate') else timezone.now().date()
        if self.vigente_desde > hoy:
            return "PROGRAMADO"
        if self.vigente_hasta is not None and self.vigente_hasta < hoy:
            return "VENCIDO"
        return "VIGENTE"

    def __str__(self):
        nombre_base = self.nombre_version or self.grupo_poblacional.nombre
        rango = self.rango_edad_str
        vigencia = f"desde {self.vigente_desde.strftime('%d/%m/%Y')}"
        if self.vigente_hasta:
            vigencia += f" hasta {self.vigente_hasta.strftime('%d/%m/%Y')}"
        else:
            vigencia += " (vigente)"
        return f"{self.grupo_poblacional.codigo} — {nombre_base} [{rango}] ({vigencia})"


class EsquemaProgramaticoQuerySet(models.QuerySet):
    def operativos_en(self, fecha: date | None = None):
        """
        Retorna esquemas válidos para registro operativo:
        1. Toda la jerarquía activa (activo=True).
        2. Vigencia temporal inclusiva: vigente_desde <= fecha <= (vigente_hasta o infinito).
        """
        if fecha is None:
            fecha = timezone.localdate() if hasattr(timezone, 'localdate') else timezone.now().date()
        return self.filter(
            activo=True,
            grupo_version__activo=True,
            grupo_version__grupo_poblacional__activo=True,
            dosis__activa=True,
            dosis__intervencion__activa=True,
            vigente_desde__lte=fecha,
            grupo_version__vigente_desde__lte=fecha
        ).filter(
            models.Q(vigente_hasta__isnull=True) | models.Q(vigente_hasta__gte=fecha)
        ).filter(
            models.Q(grupo_version__vigente_hasta__isnull=True) | models.Q(grupo_version__vigente_hasta__gte=fecha)
        )

    def historicos_en(self, fecha: date):
        """
        Retorna esquemas normativamente vigentes en una fecha histórica,
        independientemente del estado del flag 'activo' actual.
        """
        return self.filter(
            vigente_desde__lte=fecha,
            grupo_version__vigente_desde__lte=fecha
        ).filter(
            models.Q(vigente_hasta__isnull=True) | models.Q(vigente_hasta__gte=fecha)
        ).filter(
            models.Q(grupo_version__vigente_hasta__isnull=True) | models.Q(grupo_version__vigente_hasta__gte=fecha)
        )


class EsquemaProgramatico(TimeStampedModel):
    """
    Representa la inclusión oficial de una Dosis en una Versión de Grupo Poblacional.
    Es el puente normativo que determina si una intervención/dosis corresponde ser aplicada.
    """
    grupo_version = models.ForeignKey(
        GrupoPoblacionalVersion,
        on_delete=models.PROTECT,
        related_name='esquemas',
        verbose_name="Versión del Grupo Poblacional",
        help_text="Versión normativa específica a la que aplica este esquema"
    )
    dosis = models.ForeignKey(
        DosisIntervencion,
        on_delete=models.PROTECT,
        related_name='esquemas',
        verbose_name="Dosis",
        help_text="Dosis o aplicación específica correspondiente a la intervención"
    )
    orden = models.PositiveSmallIntegerField(
        default=1,
        verbose_name="Orden de Presentación",
        help_text="Posición secuencial dentro de la planilla o formulario"
    )
    activo = models.BooleanField(
        default=True,
        verbose_name="Activo",
        help_text="Indica si esta combinación está activa para el registro diario"
    )
    vigente_desde = models.DateField(
        verbose_name="Vigente Desde",
        help_text="Fecha obligatoria de inicio de vigencia de este esquema"
    )
    vigente_hasta = models.DateField(
        null=True,
        blank=True,
        verbose_name="Vigente Hasta",
        help_text="Fecha opcional de fin de vigencia (NULL = vigente actualmente)"
    )

    objects = EsquemaProgramaticoQuerySet.as_manager()

    class Meta:
        verbose_name = "Esquema Programático"
        verbose_name_plural = "Esquemas Programáticos"
        ordering = ['grupo_version__grupo_poblacional__orden', 'orden', 'dosis__intervencion__orden']
        constraints = [
            models.UniqueConstraint(
                fields=['grupo_version', 'dosis', 'vigente_desde'],
                name='unique_esquema_version_dosis_inicio'
            )
        ]
        permissions = [
            ('manage_programmatic_configuration', 'Puede administrar la configuración programática del PAI'),
        ]

    def clean(self):
        super().clean()
        validar_inmutabilidad_esquema_utilizado(
            self,
            self.grupo_version_id,
            self.dosis_id,
            self.vigente_desde
        )
        validar_cierre_vigencia_esquema_aplicaciones(self, self.vigente_hasta)
        validar_intervalo_vigencia(self.vigente_desde, self.vigente_hasta)
        if hasattr(self, 'grupo_version') and self.grupo_version and self.vigente_desde:
            validar_contencion_temporal_esquema(
                grupo_version=self.grupo_version,
                vigente_desde=self.vigente_desde,
                vigente_hasta=self.vigente_hasta
            )

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    @property
    def grupo_poblacional(self) -> GrupoPoblacional:
        return self.grupo_version.grupo_poblacional

    @property
    def intervencion(self) -> Intervencion:
        return self.dosis.intervencion

    @property
    def estado_vigencia(self):
        if not self.activo or not self.grupo_version.activo or not self.grupo_poblacional.activo:
            return "INACTIVO"
        hoy = timezone.localdate() if hasattr(timezone, 'localdate') else timezone.now().date()
        if self.vigente_desde > hoy:
            return "PROGRAMADO"
        if self.vigente_hasta and self.vigente_hasta < hoy:
            return "VENCIDO"
        return "VIGENTE"

    def __str__(self):
        return f"{self.grupo_poblacional.nombre} ➔ {self.dosis.intervencion.nombre} ({self.dosis.nombre}) [Desde {self.vigente_desde}]"


# ==============================================================================
# MODELO TRANSACCIONAL DEL REGISTRO DIARIO DE VACUNACIÓN (FASE 04A)
# ==============================================================================

class AtencionVacunacion(TimeStampedModel):
    """
    Representa la consulta o visita de atención de vacunación de un paciente en una fecha determinada.
    Regla de integridad: Un paciente tiene a lo sumo una atención por día calendario.
    Si recibe múltiples aplicaciones en el mismo día, se agregan a esta misma atención.
    """
    paciente = models.ForeignKey(
        'pacientes.Paciente',
        on_delete=models.PROTECT,
        related_name='atenciones',
        verbose_name="Paciente",
        help_text="Paciente atendido en la jornada de vacunación"
    )
    fecha_atencion = models.DateField(
        verbose_name="Fecha de Atención",
        help_text="Fecha real en que se realizó la atención (no admite default automático ni fechas futuras)"
    )
    creada_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='atenciones_creadas',
        verbose_name="Creada por",
        help_text="Usuario que abrió originalmente el registro de atención del día"
    )
    observaciones = models.TextField(
        blank=True,
        verbose_name="Observaciones",
        help_text="Notas clínicas, administrativas o antecedentes generales de la atención"
    )

    class Meta:
        verbose_name = "Atención de Vacunación"
        verbose_name_plural = "Atenciones de Vacunación"
        ordering = ['-fecha_atencion', '-created_at']
        constraints = [
            models.UniqueConstraint(
                fields=['paciente', 'fecha_atencion'],
                name='unique_atencion_paciente_fecha'
            )
        ]

    def clean(self):
        super().clean()
        fecha_nac = getattr(self.paciente, 'fecha_nacimiento', None) if hasattr(self, 'paciente') and self.paciente else None
        validar_fecha_atencion(self.fecha_atencion, fecha_nac)

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    @property
    def edad_paciente(self):
        """Calcula dinámicamente la edad cronológica exacta del paciente en la fecha de atención."""
        if hasattr(self, 'paciente') and self.paciente and self.fecha_atencion:
            return self.paciente.edad_en(self.fecha_atencion)
        return None

    def __str__(self):
        nombre_paciente = self.paciente.nombre_completo if hasattr(self, 'paciente') and self.paciente else "Sin paciente"
        fecha_str = self.fecha_atencion.strftime('%d/%m/%Y') if self.fecha_atencion else "Sin fecha"
        return f"Atención de {nombre_paciente} el {fecha_str}"


class AplicacionIntervencion(TimeStampedModel):
    """
    Representa cada vacuna, suplemento o biológico aplicado durante la atención de vacunación.
    Preserva redundancia controlada y consistente de esquema_programatico y dosis para trazabilidad y unicidad.
    """
    atencion = models.ForeignKey(
        AtencionVacunacion,
        on_delete=models.CASCADE,
        related_name='aplicaciones',
        verbose_name="Atención de Vacunación",
        help_text="Atención diaria a la que pertenece esta aplicación"
    )
    esquema_programatico = models.ForeignKey(
        EsquemaProgramatico,
        on_delete=models.PROTECT,
        related_name='aplicaciones',
        verbose_name="Esquema Programático",
        help_text="Configuración normativa utilizada para la aplicación"
    )
    dosis = models.ForeignKey(
        DosisIntervencion,
        on_delete=models.PROTECT,
        related_name='aplicaciones',
        verbose_name="Dosis de Intervención",
        help_text="Dosis específica administrada (debe coincidir con la del esquema)"
    )
    registrado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='aplicaciones_registradas',
        verbose_name="Registrado por",
        help_text="Usuario responsable que administró y registró esta aplicación específica"
    )
    observaciones = models.TextField(
        blank=True,
        verbose_name="Observaciones",
        help_text="Notas específicas de esta aplicación (reacción adversa inmediata, sitio, etc.)"
    )

    class Meta:
        verbose_name = "Aplicación de Intervención"
        verbose_name_plural = "Aplicaciones de Intervenciones"
        ordering = ['esquema_programatico__orden', 'dosis__intervencion__orden', 'dosis__orden']
        constraints = [
            models.UniqueConstraint(
                fields=['atencion', 'dosis'],
                name='unique_aplicacion_atencion_dosis'
            )
        ]

    def clean(self):
        super().clean()
        if hasattr(self, 'esquema_programatico') and self.esquema_programatico and hasattr(self, 'dosis') and self.dosis:
            validar_consistencia_esquema_dosis(self.esquema_programatico, self.dosis)

        if hasattr(self, 'atencion') and self.atencion and hasattr(self, 'esquema_programatico') and self.esquema_programatico:
            # Validar vigencia temporal en la fecha de atención
            validar_vigencia_esquema_para_fecha(
                self.esquema_programatico,
                self.atencion.fecha_atencion,
                usar_configuracion_historica=True
            )

    def save(self, *args, **kwargs):
        # Asignación automática de dosis a partir del esquema si no estuviera seteada
        if hasattr(self, 'esquema_programatico') and self.esquema_programatico and not getattr(self, 'dosis_id', None):
            self.dosis = self.esquema_programatico.dosis
        self.full_clean()
        super().save(*args, **kwargs)

    @property
    def intervencion(self) -> Intervencion:
        return self.dosis.intervencion

    @property
    def grupo_poblacional(self) -> GrupoPoblacional:
        return self.esquema_programatico.grupo_poblacional

    @property
    def paciente(self):
        return self.atencion.paciente

    def __str__(self):
        paciente_str = self.atencion.paciente.nombre_completo if hasattr(self, 'atencion') and self.atencion else "Paciente"
        fecha_str = self.atencion.fecha_atencion.strftime('%d/%m/%Y') if hasattr(self, 'atencion') and self.atencion else ""
        dosis_str = str(self.dosis) if hasattr(self, 'dosis') and self.dosis else "Dosis"
        return f"{paciente_str} ➔ {dosis_str} ({fecha_str})"


