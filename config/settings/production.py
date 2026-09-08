"""
Configuración endurecida para entorno de producción / servidor institucional en red local (LAN).
Valida de forma estricta que no se ejecuten configuraciones inseguras.
"""
from django.core.exceptions import ImproperlyConfigured
from .base import *  # noqa: F403
from .base import env

# 1. Depuración estrictamente desactivada
DEBUG = False

# 2. Clave secreta obligatoria y segura
SECRET_KEY = env('DJANGO_SECRET_KEY', default='') or env('SECRET_KEY', default='')
if not SECRET_KEY or 'django-insecure' in SECRET_KEY:
    raise ImproperlyConfigured(
        "La variable de entorno DJANGO_SECRET_KEY es obligatoria y debe contener una clave secreta segura en producción."
    )

# 3. Hosts permitidos obligatorios y no comodín
raw_hosts = env('DJANGO_ALLOWED_HOSTS', default='') or env('ALLOWED_HOSTS', default='')
if not raw_hosts:
    raise ImproperlyConfigured(
        "La variable DJANGO_ALLOWED_HOSTS es obligatoria en producción (ej. 'localhost,127.0.0.1,192.168.1.50')."
    )

if isinstance(raw_hosts, str):
    ALLOWED_HOSTS = [h.strip() for h in raw_hosts.split(',') if h.strip()]
else:
    ALLOWED_HOSTS = list(raw_hosts)

if '*' in ALLOWED_HOSTS:
    raise ImproperlyConfigured(
        "ALLOWED_HOSTS no puede contener '*' en entorno de producción."
    )

# 4. Orígenes confiables para protección CSRF
CSRF_TRUSTED_ORIGINS = env.list('CSRF_TRUSTED_ORIGINS', default=[])

# 5. Base de datos PostgreSQL obligatoria en producción
database_url_str = env('DATABASE_URL', default='')
if not database_url_str:
    raise ImproperlyConfigured(
        "La variable de entorno DATABASE_URL es obligatoria en producción (ej. 'postgresql://usuario:password@localhost:5432/vacunatorio_db')."
    )

allow_sqlite = env.bool('ALLOW_SQLITE_IN_PRODUCTION', default=False)
if database_url_str.startswith('sqlite') and not allow_sqlite:
    raise ImproperlyConfigured(
        "No se permite SQLite en producción sin la variable explícita ALLOW_SQLITE_IN_PRODUCTION=True. Configure PostgreSQL para operación concurrente multiusuario."
    )

DATABASES = {
    'default': env.db('DATABASE_URL')
}

# 6. Servir archivos estáticos optimizados con WhiteNoise
if 'whitenoise.middleware.WhiteNoiseMiddleware' not in MIDDLEWARE:  # noqa: F405
    MIDDLEWARE.insert(1, 'whitenoise.middleware.WhiteNoiseMiddleware')  # noqa: F405

WHITENOISE_MANIFEST_STRICT = False

STORAGES = {
    'default': {
        'BACKEND': 'django.core.files.storage.FileSystemStorage',
    },
    'staticfiles': {
        'BACKEND': 'whitenoise.storage.CompressedStaticFilesStorage',
    },
}

# 7. Seguridad HTTPS condicional (para evitar romper despliegues en red local HTTP)
SECURE_SSL_REDIRECT = env.bool('SECURE_SSL_REDIRECT', default=False)
if SECURE_SSL_REDIRECT:
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_HSTS_SECONDS = 31536000
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_HSTS_PRELOAD = True
    SECURE_BROWSER_XSS_FILTER = True
    SECURE_CONTENT_TYPE_NOSNIFF = True

# 8. Logging en producción con rotación y separación de archivos
LOGS_DIR = BASE_DIR / 'logs'
LOGS_DIR.mkdir(exist_ok=True)

LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'verbose': {
            'format': '[{asctime}] [{levelname}] [{name}:{lineno}] {message}',
            'style': '{',
            'datefmt': '%Y-%m-%d %H:%M:%S',
        },
        'simple': {
            'format': '[{asctime}] [{levelname}] {message}',
            'style': '{',
            'datefmt': '%Y-%m-%d %H:%M:%S',
        },
    },
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
            'formatter': 'simple',
            'level': 'INFO',
        },
        'django_file': {
            'class': 'logging.handlers.RotatingFileHandler',
            'filename': str(LOGS_DIR / 'django.log'),
            'maxBytes': 5 * 1024 * 1024,  # 5 MB por archivo
            'backupCount': 5,
            'formatter': 'verbose',
            'encoding': 'utf-8',
            'level': 'INFO',
        },
        'error_file': {
            'class': 'logging.handlers.RotatingFileHandler',
            'filename': str(LOGS_DIR / 'django_error.log'),
            'maxBytes': 5 * 1024 * 1024,  # 5 MB por archivo
            'backupCount': 5,
            'formatter': 'verbose',
            'encoding': 'utf-8',
            'level': 'WARNING',
        },
    },
    'loggers': {
        'django': {
            'handlers': ['console', 'django_file', 'error_file'],
            'level': 'INFO',
            'propagate': False,
        },
        'django.request': {
            'handlers': ['console', 'error_file'],
            'level': 'ERROR',
            'propagate': False,
        },
        'django.security': {
            'handlers': ['console', 'error_file'],
            'level': 'WARNING',
            'propagate': False,
        },
        'apps': {
            'handlers': ['console', 'django_file', 'error_file'],
            'level': 'INFO',
            'propagate': False,
        },
    },
    'root': {
        'handlers': ['console', 'django_file', 'error_file'],
        'level': 'INFO',
    },
}
