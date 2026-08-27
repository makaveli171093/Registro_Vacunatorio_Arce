"""
WSGI config for Sistema de Registro de Vacunación.
"""
import os
import sys
from pathlib import Path

from django.core.wsgi import get_wsgi_application

# Permitir importar módulos desde apps/
base_dir = Path(__file__).resolve().parent.parent
apps_dir = base_dir / 'apps'
if str(apps_dir) not in sys.path:
    sys.path.insert(0, str(apps_dir))

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.local')

application = get_wsgi_application()
