from django.db import models
from django.conf import settings


class AccionAuditoria(models.TextChoices):
    CREAR = 'CREAR', 'Creación'
    MODIFICAR = 'MODIFICAR', 'Modificación'
    ACTIVAR = 'ACTIVAR', 'Activación'
    DESACTIVAR = 'DESACTIVAR', 'Desactivación'
    CERRAR_VIGENCIA = 'CERRAR_VIGENCIA', 'Cierre de Vigencia'
    CREAR_VERSION = 'CREAR_VERSION', 'Creación de Nueva Versión'


class RegistroAuditoriaConfiguracion(models.Model):
    """
    Registro inmutable de trazabilidad y auditoría para modificaciones
    en catálogos y esquemas programáticos del sistema.
    """
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="Usuario Responsable",
        related_name='auditorias_configuracion'
    )
    fecha_hora = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Fecha y Hora",
        db_index=True
    )
    accion = models.CharField(
        max_length=30,
        choices=AccionAuditoria.choices,
        verbose_name="Acción Realizada",
        db_index=True
    )
    entidad = models.CharField(
        max_length=50,
        verbose_name="Entidad Afectada",
        db_index=True,
        help_text="Nombre de la entidad (ej. GrupoPoblacional, Intervencion, EsquemaProgramatico)"
    )
    identificador_objeto = models.CharField(
        max_length=100,
        verbose_name="ID / Clave del Objeto",
        help_text="Identificador técnico o código del registro modificado"
    )
    datos_anteriores = models.JSONField(
        null=True,
        blank=True,
        verbose_name="Valores Anteriores",
        help_text="Snapshot JSON de los datos antes de la modificación"
    )
    datos_nuevos = models.JSONField(
        null=True,
        blank=True,
        verbose_name="Valores Nuevos",
        help_text="Snapshot JSON de los datos después de la modificación"
    )
    ip_address = models.GenericIPAddressField(
        null=True,
        blank=True,
        verbose_name="Dirección IP"
    )

    class Meta:
        verbose_name = "Auditoría de Configuración"
        verbose_name_plural = "Auditorías de Configuración"
        ordering = ['-fecha_hora']

    def __str__(self):
        usuario_str = self.usuario.username if self.usuario else "Sistema/Anónimo"
        return f"[{self.fecha_hora.strftime('%Y-%m-%d %H:%M:%S')}] {usuario_str} - {self.get_accion_display()} en {self.entidad} ({self.identificador_objeto})"
