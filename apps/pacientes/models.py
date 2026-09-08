from datetime import date
from django.db import models
from django.conf import settings
from django.core.exceptions import ValidationError
from django.utils import timezone
from apps.core.models import TimeStampedModel
from .services import calcular_edad_en, EdadPaciente


class SexoChoices(models.TextChoices):
    FEMENINO = 'F', 'Femenino'
    MASCULINO = 'M', 'Masculino'


class Paciente(TimeStampedModel):
    """
    Modelo representativo de un paciente registrado en el sistema.
    Permite identificar a la persona, registrar antecedentes básicos y calcular
    su edad dinámicamente en cualquier fecha de consulta o vacunación.
    """
    ci = models.CharField(
        max_length=20,
        null=True,
        blank=True,
        unique=True,
        verbose_name="C.I.",
        help_text="Cédula de identidad (opcional, único si está informado)"
    )
    celular = models.CharField(
        max_length=20,
        null=True,
        blank=True,
        verbose_name="Celular",
        help_text="Teléfono de contacto (opcional, no único; puede ser compartido por miembros de la familia)"
    )
    nombres = models.CharField(
        max_length=100,
        verbose_name="Nombres"
    )
    primer_apellido = models.CharField(
        max_length=100,
        verbose_name="Primer Apellido"
    )
    segundo_apellido = models.CharField(
        max_length=100,
        null=True,
        blank=True,
        verbose_name="Segundo Apellido"
    )
    fecha_nacimiento = models.DateField(
        verbose_name="Fecha de Nacimiento",
        help_text="Fuente de verdad para el cálculo dinámico de edad"
    )
    sexo = models.CharField(
        max_length=1,
        choices=SexoChoices.choices,
        verbose_name="Sexo"
    )
    activo = models.BooleanField(
        default=True,
        db_index=True,
        verbose_name="Activo",
        help_text="Indica si el paciente está habilitado para registrar nuevas atenciones de vacunación"
    )

    # Auditoría de autoría y ciclo de vida del paciente
    creado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='pacientes_creados',
        verbose_name="Creado por"
    )
    modificado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='pacientes_modificados',
        verbose_name="Modificado por"
    )
    desactivado_el = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="Fecha y hora de desactivación"
    )
    desactivado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='pacientes_desactivados',
        verbose_name="Desactivado por"
    )
    reactivado_el = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="Fecha y hora de reactivación"
    )
    reactivado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='pacientes_reactivados',
        verbose_name="Reactivado por"
    )

    class Meta:
        verbose_name = "Paciente"
        verbose_name_plural = "Pacientes"
        ordering = ['primer_apellido', 'segundo_apellido', 'nombres']
        indexes = [
            models.Index(fields=['primer_apellido', 'segundo_apellido', 'nombres'], name='idx_paciente_apellidos_nom'),
            models.Index(fields=['nombres'], name='idx_paciente_nombres'),
            models.Index(fields=['activo'], name='idx_paciente_activo'),
        ]

    def clean(self):
        super().clean()
        # Normalizar CI: espacios en blanco o cadenas vacías se convierten a None (NULL en BD)
        if self.ci is not None:
            ci_limpio = self.ci.strip()
            self.ci = ci_limpio if ci_limpio else None

        # Normalizar Celular
        if self.celular is not None:
            cel_limpio = self.celular.strip()
            self.celular = cel_limpio if cel_limpio else None

        # Normalizar Nombres y Apellidos
        if self.nombres:
            self.nombres = self.nombres.strip()
        if self.primer_apellido:
            self.primer_apellido = self.primer_apellido.strip()
        if self.segundo_apellido:
            seg_limpio = self.segundo_apellido.strip()
            self.segundo_apellido = seg_limpio if seg_limpio else None

        # Validar fecha de nacimiento contra el futuro
        hoy = timezone.localdate() if hasattr(timezone, 'localdate') else timezone.now().date()
        if self.fecha_nacimiento and self.fecha_nacimiento > hoy:
            raise ValidationError({
                'fecha_nacimiento': "La fecha de nacimiento no puede estar en el futuro."
            })

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    @property
    def nombre_completo(self) -> str:
        """Construye el nombre completo del paciente manejando la opcionalidad del segundo apellido."""
        if self.segundo_apellido:
            return f"{self.nombres} {self.primer_apellido} {self.segundo_apellido}"
        return f"{self.nombres} {self.primer_apellido}"

    def edad_en(self, fecha: date = None) -> EdadPaciente:
        """
        Calcula la edad cronológica exacta del paciente en una fecha dada.
        Si no se pasa fecha, se calcula a la fecha actual del sistema.
        """
        return calcular_edad_en(self.fecha_nacimiento, fecha)

    @property
    def tiene_historial(self) -> bool:
        """Determina si el paciente tiene atenciones de vacunación o historial registrado."""
        return self.atenciones.exists()

    @property
    def total_atenciones(self) -> int:
        """Retorna la cantidad total de atenciones registradas para el paciente."""
        return self.atenciones.count()

    @property
    def total_aplicaciones(self) -> int:
        """Retorna la cantidad total de dosis/aplicaciones registradas para el paciente."""
        from apps.vacunacion.models import AplicacionIntervencion
        return AplicacionIntervencion.objects.filter(atencion__paciente=self).count()

    def __str__(self):
        ci_texto = f" [CI: {self.ci}]" if self.ci else " [Sin CI]"
        estado_texto = "" if self.activo else " (INACTIVO)"
        return f"{self.nombre_completo}{ci_texto}{estado_texto}"
