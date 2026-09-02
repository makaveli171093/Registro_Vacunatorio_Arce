from datetime import datetime
from django.core.management.base import BaseCommand, CommandError
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from apps.vacunacion.services import cargar_catalogo_programatico_inicial


class Command(BaseCommand):
    help = "Carga inicial idempotente del catálogo programático oficial (79 casillas del registro PAI)."

    def add_arguments(self, parser):
        parser.add_argument(
            "--vigente-desde",
            type=str,
            required=True,
            help="Fecha obligatoria de inicio de vigencia de la configuración (formato YYYY-MM-DD).",
        )
        parser.add_argument(
            "--usuario",
            type=str,
            required=True,
            help="Username del usuario responsable registrado en el sistema para trazabilidad y auditoría.",
        )
        parser.add_argument(
            "--nombre-version",
            type=str,
            default="Configuración programática institucional 2026",
            help="Nombre descriptivo de la versión normativa (default: 'Configuración programática institucional 2026').",
        )
        parser.add_argument(
            "--dry-run",
            action="store_true",
            default=False,
            help="Ejecuta la validación y simulación de carga completa sin persistir cambios en la base de datos.",
        )

    def handle(self, *args, **options):
        fecha_str = options.get("vigente_desde")
        username = options.get("usuario")
        nombre_version = options.get("nombre_version")
        dry_run = options.get("dry_run", False)

        # 1. Validación de fecha
        if not fecha_str:
            raise CommandError("Debe especificar obligatoriamente la fecha de vigencia inicial con --vigente-desde YYYY-MM-DD.")

        try:
            vigente_desde = datetime.strptime(fecha_str, "%Y-%m-%d").date()
        except ValueError:
            raise CommandError(f"Formato de fecha inválido '{fecha_str}'. Debe utilizar el formato YYYY-MM-DD.")

        # 2. Validación de usuario
        if not username:
            raise CommandError("Debe especificar el usuario responsable de la operación con --usuario USERNAME.")

        User = get_user_model()
        try:
            usuario = User.objects.get(username=username)
        except User.DoesNotExist:
            raise CommandError(f"El usuario con username '{username}' no existe en el sistema.")

        if not (usuario.is_superuser or usuario.has_perm("vacunacion.manage_programmatic_configuration")):
            raise CommandError(
                f"El usuario '{username}' no tiene permisos suficientes para administrar la configuración programática "
                f"(requiere 'vacunacion.manage_programmatic_configuration' o ser superusuario)."
            )

        self.stdout.write(self.style.MIGRATE_HEADING("\n=== CARGA DEL CATÁLOGO PROGRAMÁTICO INSTITUCIONAL ==="))
        self.stdout.write(f"Fecha de Vigencia : {vigente_desde.strftime('%d/%m/%Y')}")
        self.stdout.write(f"Nombre de Versión : {nombre_version}")
        self.stdout.write(f"Usuario Auditor   : {usuario.username} ({usuario.get_full_name() or 'Sin nombre'})")
        self.stdout.write(f"Modo Simulación   : {'SÍ (--dry-run activo)' if dry_run else 'NO (Persistencia real)'}\n")

        # 3. Ejecución del servicio de carga
        try:
            resumen = cargar_catalogo_programatico_inicial(
                vigente_desde=vigente_desde,
                usuario=usuario,
                nombre_version=nombre_version,
                dry_run=dry_run
            )
        except ValidationError as e:
            mensaje = " ".join(e.messages) if hasattr(e, "messages") else str(e)
            raise CommandError(f"Error de validación durante la carga del catálogo: {mensaje}")
        except Exception as e:
            raise CommandError(f"Error inesperado durante la ejecución: {e}")

        # 4. Presentación del resumen formateado
        self.stdout.write(self.style.SUCCESS("CATÁLOGO PROGRAMÁTICO PROCESADO"))
        self.stdout.write("---------------------------------------------")
        self.stdout.write(f"Grupos Poblacionales : creados={resumen['grupos_creados']}, existentes={resumen['grupos_existentes']}")
        self.stdout.write(f"Versiones de Grupos  : creadas={resumen['versiones_creadas']}, existentes={resumen['versiones_existentes']}")
        self.stdout.write(f"Intervenciones       : creadas={resumen['intervenciones_creadas']}, existentes={resumen['intervenciones_existentes']}")
        self.stdout.write(f"Dosis Intervención   : creadas={resumen['dosis_creadas']}, existentes={resumen['dosis_existentes']}")
        self.stdout.write(f"Esquemas Oficiales   : creados={resumen['esquemas_creados']}, existentes={resumen['esquemas_existentes']}")
        self.stdout.write("---------------------------------------------")
        self.stdout.write(f"Ignoradas por duplicación de origen : {', '.join(resumen['ignoradas_duplicadas'])}")
        self.stdout.write(f"Grupos sin esquema estático         : {', '.join(resumen['grupos_sin_esquema_estatico'])}")
        self.stdout.write("---------------------------------------------")

        if dry_run:
            self.stdout.write(self.style.WARNING("\nDRY RUN — NO SE PERSISTIERON CAMBIOS EN LA BASE DE DATOS (ROLLBACK COMPLETO)\n"))
        else:
            self.stdout.write(self.style.SUCCESS("\nCARGA REAL FINALIZADA SATISFACTORIAMENTE\n"))
