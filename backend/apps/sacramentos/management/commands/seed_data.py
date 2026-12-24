import os
import re
import unicodedata
from datetime import date
from django.core.management.base import BaseCommand, CommandError
from django.core.management import call_command
from django.contrib.auth.models import Group
from apps.authentication.models import User
from apps.liturgia.adapters.secondary.repositories import ofrecer_tipos_comunes
from apps.sacramentos.models import (
    ParroquiaModel,
    CapillaModel,
    PersonaModel
)

PARROQUIA_NOMBRE = 'PARROQUIA SANTÍSIMA TRINIDAD'

# Datos entregados por la parroquia (2026-12-16).
CAPILLAS = [
    {'nombre': 'SANTÍSIMA TRINIDAD', 'telefono': '74185852', 'pais': 'BOLIVIA',
     'municipio': 'PEDRO DOMINGO MURILLO PROVINCE', 'ciudad': 'LA PAZ', 'provincia': 'LA PAZ DEPARTMENT',
     'direccion': 'GV25+HJ5, LA PAZ, BOLIVIA', 'coordenadas_gps': '-16.4986163,-68.1408758',
     'es_sede_principal': True},
    {'nombre': 'SANTUARIO "JESÚS DEL GRAN PODER"', 'telefono': '72062964', 'pais': 'BOLIVIA',
     'municipio': 'MURILLO', 'ciudad': 'LA PAZ', 'provincia': 'MURILLO',
     'direccion': 'GALLARDO, VICENTE OCHOA, ELOY SALMON', 'coordenadas_gps': '-16.4997032,-68.14259419999999',
     'es_sede_principal': False},
    {'nombre': 'SANTA RITA', 'telefono': '67107486', 'pais': 'BOLIVIA',
     'municipio': 'MURILLO', 'ciudad': 'LA PAZ', 'provincia': 'MURILLO',
     'direccion': 'AV. EDUARDO AVAROA, LA PAZ, BOLIVIA', 'coordenadas_gps': '-16.4998146,-68.1501187',
     'es_sede_principal': False},
    {'nombre': 'SEÑOR DE EXALTACIÓN', 'telefono': '74856914', 'pais': 'BOLIVIA',
     'municipio': 'MURILLO', 'ciudad': 'LA PAZ', 'provincia': 'DEPARTAMENTO DE LA PAZ',
     'direccion': '0000 0000, LA PAZ, BOLIVIA', 'coordenadas_gps': '-16.4961481,-68.1454899',
     'es_sede_principal': False},
    {'nombre': 'CAPILLA DE SANTA MÓNICA', 'telefono': None, 'pais': 'BOLIVIA',
     'municipio': 'MURILLO', 'ciudad': 'LA PAZ', 'provincia': 'DEPARTAMENTO DE LA PAZ',
     'direccion': 'FRVX+62Q, LA PAZ, BOLIVIA', 'coordenadas_gps': '-16.5069112,-68.1524014',
     'es_sede_principal': False},
]


def _clave(nombre):
    """Nombre comparable: sin tildes, comillas ni espacios extra."""
    texto = unicodedata.normalize('NFKD', nombre.upper())
    return re.sub(r'[^A-Z0-9]+', ' ', ''.join(c for c in texto if not unicodedata.combining(c))).strip()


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

        # 1. Parroquia sede (antes se llamaba PARROQUIA ESPIRITU SANTO: se renombra).
        parroquia = (
            ParroquiaModel.objects.filter(nombre__in=[PARROQUIA_NOMBRE, 'PARROQUIA ESPIRITU SANTO']).first()
            or ParroquiaModel(nombre=PARROQUIA_NOMBRE)
        )
        parroquia.nombre = PARROQUIA_NOMBRE
        parroquia.diocesis = 'ARQUIDIOCESIS DE LA PAZ'
        parroquia.telefono = '74185852'
        parroquia.direccion = 'GV25+HJ5, LA PAZ, BOLIVIA'
        parroquia.estado = 'ACTIVA'
        parroquia.save()

        # 2. Capillas de la parroquia. Se actualizan si ya existen (comparando el nombre sin tildes ni comillas).
        existentes = {_clave(c.nombre): c for c in CapillaModel.objects.filter(legacy_source__isnull=True)}
        capillas_db = {}
        for data in CAPILLAS:
            capilla = existentes.get(_clave(data['nombre'])) or CapillaModel()
            for campo, valor in data.items():
                setattr(capilla, campo, valor)
            capilla.parroquia = parroquia
            capilla.estado = 'ACTIVA'
            capilla.save()
            ofrecer_tipos_comunes(capilla)  # tipos de evento comunes (no toca los ya existentes)
            capillas_db[capilla.nombre] = capilla

        capilla_principal = capillas_db['SANTÍSIMA TRINIDAD']
        capilla_gran_poder = capillas_db['SANTUARIO "JESÚS DEL GRAN PODER"']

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

            if rol_codigo == 'SACERDOTE':
                # Pertenece a la parroquia, no a una capilla
                persona.tipo_persona = 'SACERDOTE'
                persona.save()
                persona.parroquias_sacerdote.update_or_create(
                    parroquia=capilla.parroquia, defaults={'vinculo': 'PROPIO', 'estado': 'ACTIVO'})
                user.capillas.clear()
            elif capilla:
                user.capillas.add(capilla)

            # Asignar grupo
            grupo = Group.objects.get(name=rol_codigo)
            user.groups.add(grupo)

        self.stdout.write(self.style.SUCCESS('--- POBLADO DE DATOS COMPLETADO SATISFACTORIAMENTE ---'))
