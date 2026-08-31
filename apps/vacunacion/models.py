from django.db import models
from django.core.exceptions import ValidationError
from django.utils import timezone
from apps.core.models import TimeStampedModel
from .validators import (
    validar_intervalo_vigencia,
    validar_rango_edades,
    validar_contencion_temporal_esquema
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
            fecha = timezone.now().date()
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
            fecha = timezone.now().date()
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
        hoy = timezone.now().date()
        if self.vigente_desde > hoy:
            return "PROGRAMADO"
        if self.vigente_hasta and self.vigente_hasta < hoy:
            return "VENCIDO"
        return "VIGENTE"

    def __str__(self):
        nombre = self.nombre_version or f"Desde {self.vigente_desde}"
        return f"{self.grupo_poblacional.nombre} — {nombre} ({self.rango_edad_str})"


class EsquemaProgramaticoQuerySet(models.QuerySet):
    def operativos_en(self, fecha=None):
        """
        Filtra esquemas programáticos disponibles para la operación diaria en una fecha.
        Exige vigencia temporal en fecha y que toda la cadena de configuración esté activa:
        GrupoPoblacional.activo, GrupoPoblacionalVersion.activo, EsquemaProgramatico.activo,
        DosisIntervencion.activa, Intervencion.activa.
        """
        if fecha is None:
            fecha = timezone.now().date()
        return self.filter(
            activo=True,
            vigente_desde__lte=fecha,
            grupo_version__activo=True,
            grupo_version__vigente_desde__lte=fecha,
            grupo_version__grupo_poblacional__activo=True,
            dosis__activa=True,
            dosis__intervencion__activa=True
        ).filter(
            models.Q(vigente_hasta__gte=fecha) | models.Q(vigente_hasta__isnull=True)
        ).filter(
            models.Q(grupo_version__vigente_hasta__gte=fecha) | models.Q(grupo_version__vigente_hasta__isnull=True)
        )

    def historicos_en(self, fecha=None):
        """
        Filtra esquemas programáticos según la definición normativa aplicable a una fecha histórica.
        NO filtra por 'activo' de ninguna entidad; la fecha de atención es la única fuente de verdad temporal.
        Usado para reportes históricos, auditoría, trazabilidad y futura captura atrasada controlada.
        """
        if fecha is None:
            fecha = timezone.now().date()
        return self.filter(
            vigente_desde__lte=fecha,
            grupo_version__vigente_desde__lte=fecha
        ).filter(
            models.Q(vigente_hasta__gte=fecha) | models.Q(vigente_hasta__isnull=True)
        ).filter(
            models.Q(grupo_version__vigente_hasta__gte=fecha) | models.Q(grupo_version__vigente_hasta__isnull=True)
        )

    def vigentes_en(self, fecha=None):
        """
        [DEPRECADO] Alias compatible con versiones anteriores.
        Usar preferentemente 'operativos_en(fecha)' para captura operativa o 'historicos_en(fecha)' para reconstrucción histórica.
        """
        return self.operativos_en(fecha)


class EsquemaProgramatico(TimeStampedModel):
    """
    Representa la relación versionada entre una versión de Grupo Poblacional y una Dosis de Intervención.
    Incorpora vigencia temporal obligatoria para preservar la trazabilidad histórica de los registros.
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
        hoy = timezone.now().date()
        if self.vigente_desde > hoy:
            return "PROGRAMADO"
        if self.vigente_hasta and self.vigente_hasta < hoy:
            return "VENCIDO"
        return "VIGENTE"

    def __str__(self):
        return f"{self.grupo_poblacional.nombre} ➔ {self.dosis.intervencion.nombre} ({self.dosis.nombre}) [Desde {self.vigente_desde}]"

