from django.contrib.auth.models import AbstractUser


class User(AbstractUser):
    """
    Modelo de usuario personalizado para el Sistema de Registro de Vacunación.
    Hereda de AbstractUser para permitir futura extensión de campos institucionales
    (roles, permisos, establecimiento de salud, etc.) sin romper las migraciones iniciales.
    """
    class Meta:
        verbose_name = "Usuario"
        verbose_name_plural = "Usuarios"
        ordering = ['username']

    def __str__(self):
        full_name = self.get_full_name()
        return full_name if full_name else self.username
