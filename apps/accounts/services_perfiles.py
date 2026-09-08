from django.contrib.auth.models import Group, Permission
from django.db import transaction


PERMISOS_POR_PERFIL = {
    'Administrador': [
        # Pacientes
        'pacientes.view_paciente',
        'pacientes.add_paciente',
        'pacientes.change_paciente',
        'pacientes.delete_paciente',
        # Vacunación - Atención y Aplicaciones
        'vacunacion.view_atencionvacunacion',
        'vacunacion.add_atencionvacunacion',
        'vacunacion.change_atencionvacunacion',
        'vacunacion.view_aplicacionintervencion',
        'vacunacion.add_aplicacionintervencion',
        'vacunacion.change_aplicacionintervencion',
        'vacunacion.delete_aplicacionintervencion',
        # Vacunación - Configuración Programática PAI
        'vacunacion.manage_programmatic_configuration',
        'vacunacion.view_grupopoblacional',
        'vacunacion.add_grupopoblacional',
        'vacunacion.change_grupopoblacional',
        'vacunacion.delete_grupopoblacional',
        'vacunacion.view_grupopoblacionalversion',
        'vacunacion.add_grupopoblacionalversion',
        'vacunacion.change_grupopoblacionalversion',
        'vacunacion.delete_grupopoblacionalversion',
        'vacunacion.view_intervencion',
        'vacunacion.add_intervencion',
        'vacunacion.change_intervencion',
        'vacunacion.delete_intervencion',
        'vacunacion.view_dosisintervencion',
        'vacunacion.add_dosisintervencion',
        'vacunacion.change_dosisintervencion',
        'vacunacion.delete_dosisintervencion',
        'vacunacion.view_esquemaprogramatico',
        'vacunacion.add_esquemaprogramatico',
        'vacunacion.change_esquemaprogramatico',
        'vacunacion.delete_esquemaprogramatico',
        # Gestión de Usuarios y Cuentas
        'accounts.view_user',
        'accounts.add_user',
        'accounts.change_user',
        'auth.view_group',
    ],
    'Registrador': [
        # Pacientes (ver y crear para registro rápido)
        'pacientes.view_paciente',
        'pacientes.add_paciente',
        # Vacunación transaccional
        'vacunacion.view_atencionvacunacion',
        'vacunacion.add_atencionvacunacion',
        'vacunacion.view_aplicacionintervencion',
        'vacunacion.add_aplicacionintervencion',
        'vacunacion.change_aplicacionintervencion',
        'vacunacion.delete_aplicacionintervencion',
    ],
    'Consulta y Reportes': [
        # Consulta de Pacientes, Historial y Reportes
        'pacientes.view_paciente',
        'vacunacion.view_atencionvacunacion',
        'vacunacion.view_aplicacionintervencion',
    ],
}


@transaction.atomic
def configurar_perfiles_operativos() -> dict:
    """
    Crea o actualiza de forma idempotente los tres perfiles operativos institucionales:
    1. Administrador (acceso total a registro, historial, reportes, configuración y usuarios)
    2. Registrador (registro diario, creación de pacientes, edición/eliminación del día, historial de consulta)
    3. Consulta y Reportes (consulta de historial, reportes operativos y exportaciones CSV/Excel)

    Retorna un diccionario con el estado de cada grupo y la cantidad de permisos asignados.
    """
    resultado = {}

    for nombre_grupo, lista_permisos in PERMISOS_POR_PERFIL.items():
        grupo, creado = Group.objects.get_or_create(name=nombre_grupo)
        
        permisos_a_asignar = []
        for perm_str in lista_permisos:
            app_label, codename = perm_str.split('.')
            try:
                perm = Permission.objects.get(
                    content_type__app_label=app_label,
                    codename=codename
                )
                permisos_a_asignar.append(perm)
            except Permission.DoesNotExist:
                pass

        # Asignar permisos al grupo
        grupo.permissions.set(permisos_a_asignar)

        resultado[nombre_grupo] = {
            'grupo': grupo,
            'creado': creado,
            'total_permisos': len(permisos_a_asignar)
        }

    return resultado
