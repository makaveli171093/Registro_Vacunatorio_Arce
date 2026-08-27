"""
Configuración para entorno de desarrollo local.
"""
from .base import *  # noqa: F403

DEBUG = True

ALLOWED_HOSTS = ['*']

# Aplicaciones adicionales para desarrollo
INSTALLED_APPS += [  # noqa: F405
    'django_extensions',
]

# Configuración de email para desarrollo (consola)
EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'
