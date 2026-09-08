from django.core.management.base import BaseCommand
from apps.accounts.services_perfiles import configurar_perfiles_operativos


class Command(BaseCommand):
    help = "Crea y configura de forma idempotente los grupos y perfiles operativos institucionales (Administrador, Registrador, Consulta y Reportes)."

    def handle(self, *args, **options):
        self.stdout.write(self.style.NOTICE("Configurando perfiles operativos institucionales..."))
        
        resultados = configurar_perfiles_operativos()

        for nombre_grupo, data in resultados.items():
            accion = "CREADO" if data['creado'] else "ACTUALIZADO"
            total = data['total_permisos']
            self.stdout.write(
                self.style.SUCCESS(f"  [{accion}] Grupo: '{nombre_grupo}' -- {total} permisos sincronizados.")
            )

        self.stdout.write(self.style.SUCCESS("[OK] Configuracion de perfiles operativos completada exitosamente."))
