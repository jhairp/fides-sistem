import os
from datetime import date
from django.core.management.base import BaseCommand, CommandError
from django.core.management import call_command
from django.contrib.auth.models import Group
from apps.authentication.models import User
from apps.sacramentos.models import (
    ParroquiaModel,
    CapillaModel,
    PersonaModel
)

class Command(BaseCommand):
    help = 'Poblar la base de datos con parroquias, capillas y usuarios para cada rol.'

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('--- INICIANDO POBLADO DE DATOS ---'))

        seed_password = os.getenv('SEED_DEFAULT_PASSWORD')
        if not seed_password:
            raise CommandError(
                "La variable de entorno 'SEED_DEFAULT_PASSWORD' no está configurada. "
                "Defina SEED_DEFAULT_PASSWORD en su archivo .env para poblar los usuarios de forma segura."
            )

        # Llamar al comando seed_roles para asegurar que existan los roles y permisos
        self.stdout.write(self.style.WARNING('Llamando a seed_roles...'))
        call_command('seed_roles')

        # 1. Crear Parroquia
        parroquia, _ = ParroquiaModel.objects.get_or_create(
            nombre='PARROQUIA ESPIRITU SANTO',
            defaults={
                'diocesis': 'ARQUIDIOCESIS DE LA PAZ',
                'telefono': '74185852',
                'direccion': 'LA PAZ, BOLIVIA',
                'estado': 'ACTIVA'
            }
        )

        # 2. Crear Capillas
        capillas_data = [
            {
                'nombre': 'SANTISIMA TRINIDAD',
                'telefono': '74856914',
                'ciudad': 'LA PAZ',
                'municipio': 'LA PAZ',
                'direccion': 'AV. NUEVA YORK',
                'capacidad_personas': 200,
                'es_sede_principal': True,
                'estado': 'ACTIVA'
            },
            {
                'nombre': 'SANTUARIO JESUS DEL GRAN PODER',
                'telefono': '74851234',
                'ciudad': 'LA PAZ',
                'municipio': 'LA PAZ',
                'direccion': 'CALLE ANTONIO GALLARDO',
                'capacidad_personas': 500,
                'es_sede_principal': False,
                'estado': 'ACTIVA'
            },
            {
                'nombre': 'CAPILLA DE SANTA MONICA',
                'telefono': '741',
                'ciudad': 'LA PAZ',
                'municipio': 'LA PAZ',
                'direccion': 'LA PAZ, BOLIVIA',
                'capacidad_personas': 200,
                'es_sede_principal': False,
                'estado': 'ACTIVA'
            }
        ]

        capillas_db = {}
        for data in capillas_data:
            capilla, _ = CapillaModel.objects.get_or_create(
                parroquia=parroquia,
                nombre=data['nombre'].upper(),
                defaults=data
            )
            capillas_db[capilla.nombre] = capilla

        capilla_principal = capillas_db['SANTISIMA TRINIDAD']
        capilla_gran_poder = capillas_db['SANTUARIO JESUS DEL GRAN PODER']
        capilla_secundaria = capillas_db['CAPILLA DE SANTA MONICA']

        # 3. Crear Usuarios por Rol (uno por rol + un secretario de capilla para probar jurisdicción).
        # Contraseña: SEED_PASSWORD_<USERNAME EN MAYÚSCULAS> si existe en .env; si no, SEED_DEFAULT_PASSWORD.
        # Correos en dominio .local (no reales).
        usuarios_base = [
            # (rol, username, nombres, apellido_paterno, sexo, fecha_nacimiento, capilla)
            ('SUPERADMIN', 'SuperAdmin', 'SUPERADMIN', 'SISTEMA', 'M', date(1980, 1, 1), None),
            ('ADMINISTRADOR', 'Administrador', 'ADMIN', 'GENERAL', 'M', date(1982, 3, 10), None),
            ('PARROCO', 'Parroco', 'PARROCO', 'TITULAR', 'M', date(1975, 5, 20), capilla_principal),
            ('RECTOR', 'Rector', 'RECTOR', 'CAPILLA', 'M', date(1978, 8, 12), capilla_gran_poder),
            ('SACERDOTE', 'Sacerdote', 'PADRE', 'CELEBRANTE', 'M', date(1983, 11, 4), capilla_principal),
            ('SECRETARIO', 'Secretario', 'SECRETARIO', 'PARROQUIAL', 'M', date(1985, 2, 18), capilla_principal),
            ('SECRETARIO', 'SecretarioGranPoder', 'SECRETARIO', 'GRAN PODER', 'F', date(1992, 6, 25), capilla_gran_poder),
            ('FELIGRES', 'Feligres', 'FELIGRES', 'COMUN', 'M', date(1995, 9, 30), None),
        ]
        roles_usuarios = [
            {
                'rol': rol,
                'username': username,
                'email': f'{username.lower()}@fidessystem.local',
                'password': os.getenv(f'SEED_PASSWORD_{username.upper()}') or seed_password,
                'nombres': nombres,
                'apellido_paterno': paterno,
                'apellido_materno': '',
                'sexo': sexo,
                'fecha_nacimiento': nacimiento,
                'capilla': capilla,
            }
            for rol, username, nombres, paterno, sexo, nacimiento, capilla in usuarios_base
        ]

        for udata in roles_usuarios:
            rol_codigo = udata['rol']
            username = udata['username']
            email = udata['email']
            password = udata['password']
            nombre = udata['nombres']
            apellido_paterno = udata['apellido_paterno']
            apellido_materno = udata.get('apellido_materno', '')
            sexo = udata.get('sexo', 'M')
            fecha_nac = udata.get('fecha_nacimiento', date(1980, 1, 1))
            capilla = udata['capilla']

            # Crear o buscar la persona asociada
            persona, _ = PersonaModel.objects.get_or_create(
                nombres=nombre.upper(),
                apellido_paterno=apellido_paterno.upper(),
                defaults={
                    'apellido_materno': apellido_materno.upper() if apellido_materno else None,
                    'fecha_nacimiento': fecha_nac,
                    'sexo': sexo,
                    'estado_civil': 'SOLTERO'
                }
            )

            # Crear o actualizar el usuario
            user, u_created = User.objects.get_or_create(
                username=username,
                defaults={
                    'email': email,
                    'is_staff': True if rol_codigo in ['SUPERADMIN', 'ADMINISTRADOR'] else False,
                    'is_superuser': True if rol_codigo == 'SUPERADMIN' else False,
                    'persona': persona,
                }
            )

            user.set_password(password)
            user.email = email
            user.persona = persona
            user.is_active = True
            user.save()

            if u_created:
                self.stdout.write(self.style.SUCCESS(f'Usuario {username} creado con rol {rol_codigo}.'))
            else:
                self.stdout.write(self.style.NOTICE(f'Usuario {username} actualizado con rol {rol_codigo}.'))

            if capilla:
                user.capillas.add(capilla)

            # Asignar grupo
            grupo = Group.objects.get(name=rol_codigo)
            user.groups.add(grupo)

        self.stdout.write(self.style.SUCCESS('--- POBLADO DE DATOS COMPLETADO SATISFACTORIAMENTE ---'))
