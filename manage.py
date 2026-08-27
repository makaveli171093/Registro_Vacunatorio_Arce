#!/usr/bin/env python
"""Django's command-line utility for administrative tasks."""
import os
import sys
from pathlib import Path


def main():
    """Run administrative tasks."""
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.local')

    # Permitir importaciones directas o como apps.<app_name>
    base_dir = Path(__file__).resolve().parent
    apps_dir = base_dir / 'apps'
    if str(apps_dir) not in sys.path:
        sys.path.insert(0, str(apps_dir))

    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "No se pudo importar Django. Asegúrese de que esté instalado y "
            "el entorno virtual esté activado."
        ) from exc
    execute_from_command_line(sys.argv)


if __name__ == '__main__':
    main()
