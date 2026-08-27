from django.apps import AppConfig
import sys


class CoreConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.core'
    verbose_name = 'Núcleo / Core'

    def ready(self):
        # Compatibilidad para Python 3.14+: en Python 3.14 copy(super()) retorna el proxy super,
        # lo que afecta a BaseContext.__copy__ en Django test client.
        if sys.version_info >= (3, 14):
            from django.template import context as django_context

            def _python_314_base_context_copy(self):
                duplicate = object.__new__(self.__class__)
                duplicate.__dict__.update(self.__dict__)
                duplicate.dicts = self.dicts[:]
                return duplicate

            django_context.BaseContext.__copy__ = _python_314_base_context_copy

