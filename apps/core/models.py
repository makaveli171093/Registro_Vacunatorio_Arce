from django.db import models


class TimeStampedModel(models.Model):
    """
    Modelo abstracto base que provee campos de auditoría temporal
    (created_at y updated_at) para modelos que lo requieran.
    """
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Fecha de creación",
        help_text="Fecha y hora en que se creó el registro"
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name="Última modificación",
        help_text="Fecha y hora de la última actualización"
    )

    class Meta:
        abstract = True
        ordering = ['-created_at']
