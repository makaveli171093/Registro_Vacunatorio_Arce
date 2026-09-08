"""
Configuración para entorno de desarrollo local y ejecución de tests automatizados.
"""
from .base import *  # noqa: F403
from .base import env

DEBUG = True

ALLOWED_HOSTS = ['*']

# Base de datos local / de testing aislada (SQLite para tests y desarrollo local)
DATABASES = {
    'default': env.db(
        'DATABASE_URL_LOCAL',
        default=f'sqlite:///{BASE_DIR / "db.sqlite3"}'  # noqa: F405
    )
}

# Aplicaciones adicionales para desarrollo
INSTALLED_APPS += [  # noqa: F405
    'django_extensions',
]

# Configuración de email para desarrollo (consola)
EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'
