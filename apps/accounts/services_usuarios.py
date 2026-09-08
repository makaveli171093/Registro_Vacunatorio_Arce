from django.contrib.auth import get_user_model
from django.db.models import Q

User = get_user_model()


def es_ultimo_administrador_activo(usuario) -> bool:
    """
    Determina si el usuario especificado es el único administrador activo en el sistema
    (sea por ser superusuario o por pertenecer al grupo 'Administrador').
    """
    if not usuario.is_active:
        return False

    es_admin = usuario.is_superuser or usuario.groups.filter(name='Administrador').exists()
    if not es_admin:
        return False

    # Contar cuántos administradores activos existen actualmente
    total_admins_activos = User.objects.filter(
        is_active=True
    ).filter(
        Q(is_superuser=True) | Q(groups__name='Administrador')
    ).distinct().count()

    return total_admins_activos <= 1
