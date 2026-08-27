from django.db import models
from django.core.exceptions import ValidationError
from apps.core.models import TimeStampedModel


class Vacuna(TimeStampedModel):
    """
    Catálogo de vacunas e inmunobiológicos administrados en el sistema.
    """
    codigo = models.CharField(
        max_length=20,
        unique=True,
        verbose_name="Código",
        help_text="Identificador técnico único y estable (ej. PENTA, BCG, IPV)"
    )
    nombre = models.CharField(
        max_length=100,
        verbose_name="Nombre",
        help_text="Nombre completo oficial de la vacuna"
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
        help_text="Detalles clínicos o notas sobre la vacuna"
    )
    activa = models.BooleanField(
        default=True,
        verbose_name="Activa",
        help_text="Indica si la vacuna está disponible para nuevos registros"
    )
    orden = models.PositiveSmallIntegerField(
        default=1,
        verbose_name="Orden de Visualización",
        help_text="Posición en listados y planillas"
    )

    class Meta:
        verbose_name = "Vacuna"
        verbose_name_plural = "Vacunas"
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


class DosisVacuna(TimeStampedModel):
    """
    Catálogo de dosis o aplicaciones posibles para cada vacuna (1ra, 2da, 3ra, única, refuerzos).
    """
    vacuna = models.ForeignKey(
        Vacuna,
        on_delete=models.PROTECT,
        related_name='dosis',
        verbose_name="Vacuna",
        help_text="Vacuna a la que pertenece esta dosis"
    )
    codigo = models.CharField(
        max_length=20,
        verbose_name="Código de Dosis",
        help_text="Identificador técnico de la dosis (ej. 1RA, 2DA, 3RA, UNICA, REFUERZO_1)"
    )
    nombre = models.CharField(
        max_length=50,
        verbose_name="Nombre de Dosis",
        help_text="Nombre legible de la dosis (ej. 1ra Dosis, Dosis Única)"
    )
    orden = models.PositiveSmallIntegerField(
        default=1,
        verbose_name="Orden",
        help_text="Secuencia cronológica dentro del esquema de la vacuna"
    )
    activa = models.BooleanField(
        default=True,
        verbose_name="Activa",
        help_text="Indica si la dosis está activa para selección"
    )

    class Meta:
        verbose_name = "Dosis de Vacuna"
        verbose_name_plural = "Dosis de Vacunas"
        ordering = ['vacuna', 'orden', 'codigo']
        constraints = [
            models.UniqueConstraint(
                fields=['vacuna', 'codigo'],
                name='unique_dosis_por_vacuna'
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
        return f"{self.vacuna.nombre} — {self.nombre}"


class GrupoPoblacional(TimeStampedModel):
    """
    Catálogo de grupos poblacionales o programáticos para fines de clasificación y reporte.
    Puede representar rangos de edad o condiciones poblacionales especiales (ej. personal de salud).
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
    edad_minima_meses = models.PositiveIntegerField(
        null=True,
        blank=True,
        verbose_name="Edad Mínima (Meses)",
        help_text="Opcional: límite inferior de edad en meses para clasificación automática"
    )
    edad_maxima_meses = models.PositiveIntegerField(
        null=True,
        blank=True,
        verbose_name="Edad Máxima (Meses)",
        help_text="Opcional: límite superior de edad en meses para clasificación automática"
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

        if self.edad_minima_meses is not None and self.edad_maxima_meses is not None:
            if self.edad_minima_meses > self.edad_maxima_meses:
                raise ValidationError({
                    'edad_maxima_meses': "La edad máxima no puede ser menor a la edad mínima."
                })

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.nombre} ({self.codigo})"
