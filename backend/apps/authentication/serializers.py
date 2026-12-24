from rest_framework import serializers
from django.db import transaction
from django.contrib.auth.models import Group
from apps.authentication.models import User
from apps.authentication.permissions import ROLES_ADMINISTRABLES
from apps.liturgia.domain.publico import ROLES_CLERO
from apps.sacramentos.adapters.secondary.sacerdotes import existe_sacerdote
from apps.sacramentos.models import CapillaModel, ParroquiaModel, PersonaModel, SacerdoteParroquiaModel


class PersonaMinimalSerializer(serializers.ModelSerializer):
    nombre_completo = serializers.SerializerMethodField()

    class Meta:
        model = PersonaModel
        fields = [
            'id', 'nombres', 'apellido_paterno', 'apellido_materno',
            'ci', 'fecha_nacimiento', 'sexo', 'telefono',
            'nombre_completo', 'tipo_persona'
        ]

    def get_nombre_completo(self, obj):
        mat = f" {obj.apellido_materno}" if obj.apellido_materno else ""
        return f"{obj.nombres} {obj.apellido_paterno}{mat}".strip()


class UserSerializer(serializers.ModelSerializer):
    persona = PersonaMinimalSerializer(read_only=True)
    role = serializers.SerializerMethodField()
    capillas = serializers.SerializerMethodField()
    parroquia = serializers.SerializerMethodField(help_text='Solo SACERDOTE: su parroquia (no tiene capillas asignadas)')

    class Meta:
        model = User
        fields = [
            'id', 'username', 'email', 'persona',
            'role', 'capillas', 'parroquia', 'foto_url',
            'is_staff', 'is_superuser', 'is_active', 'date_joined'
        ]

    def get_role(self, obj):
        group = obj.groups.first()
        return group.name if group else None

    def get_capillas(self, obj):
        return [{"id": c.id, "nombre": c.nombre} for c in obj.capillas.all()]

    def get_parroquia(self, obj):
        p = obj.parroquia_sacerdote if self.get_role(obj) == 'SACERDOTE' else None
        return {"id": p.id, "nombre": p.nombre} if p else None


class UserCreateUpdateSerializer(serializers.ModelSerializer):
    # Persona fields
    persona_id = serializers.UUIDField(required=False, write_only=True, allow_null=True)
    nombres = serializers.CharField(required=False, write_only=True)
    apellido_paterno = serializers.CharField(required=False, write_only=True)
    apellido_materno = serializers.CharField(required=False, write_only=True, allow_blank=True, allow_null=True)
    ci = serializers.CharField(required=False, write_only=True, allow_blank=True, allow_null=True)
    fecha_nacimiento = serializers.DateField(required=False, write_only=True, allow_null=True)
    sexo = serializers.CharField(required=False, write_only=True, allow_blank=True, allow_null=True)
    telefono = serializers.CharField(required=False, write_only=True, allow_blank=True, allow_null=True)

    role = serializers.ChoiceField(
        choices=['SUPERADMIN', 'ADMINISTRADOR', 'PARROCO', 'RECTOR', 'SACERDOTE', 'SECRETARIO', 'FELIGRES'],
        write_only=True
    )
    capillas = serializers.PrimaryKeyRelatedField(
        queryset=CapillaModel.objects.all(),
        many=True,
        required=False
    )
    parroquia = serializers.PrimaryKeyRelatedField(
        queryset=ParroquiaModel.objects.filter(estado='ACTIVA'), required=False, allow_null=True, write_only=True,
        help_text='Solo SACERDOTE: parroquia a la que pertenece')
    password = serializers.CharField(write_only=True, required=False)

    class Meta:
        model = User
        fields = [
            'id', 'username', 'email', 'password', 'persona_id',
            'nombres', 'apellido_paterno', 'apellido_materno', 'ci',
            'fecha_nacimiento', 'sexo', 'telefono', 'role',
            'capillas', 'parroquia', 'foto_url', 'is_active'
        ]

    def validate(self, attrs):
        # On creation, password is required
        if not self.instance and 'password' not in attrs:
            raise serializers.ValidationError({"password": "La contraseña es requerida para nuevos usuarios."})

        # Validate unique username
        username = attrs.get('username')
        if username:
            qs = User.objects.filter(username__iexact=username)
            if self.instance:
                qs = qs.exclude(id=self.instance.id)
            if qs.exists():
                raise serializers.ValidationError({"username": "Este nombre de usuario ya está en uso por otra cuenta."})

        # Validate vertical role escalation (SEC-02)
        request = self.context.get('request')
        if request and request.user and request.user.is_authenticated:
            creator = request.user
            target_role = attrs.get('role')

            if creator.is_superuser or creator.groups.filter(name='SUPERADMIN').exists():
                creator_role = 'SUPERADMIN'
            elif creator.groups.filter(name='ADMINISTRADOR').exists():
                creator_role = 'ADMINISTRADOR'
            elif creator.groups.filter(name='PARROCO').exists():
                creator_role = 'PARROCO'
            elif creator.groups.filter(name='RECTOR').exists():
                creator_role = 'RECTOR'
            else:
                creator_role = creator.groups.first().name if creator.groups.exists() else None

            allowed_roles = ROLES_ADMINISTRABLES.get(creator_role, [])

            if target_role and target_role not in allowed_roles:
                raise serializers.ValidationError({
                    "role": f"Su rol ({creator_role or 'SIN_ROL'}) no tiene permisos para asignar el rol '{target_role}'."
                })

            if self.instance and not (creator.is_superuser or creator_role == 'SUPERADMIN'):
                target_current_role = self.instance.groups.first().name if self.instance.groups.exists() else None
                if self.instance.is_superuser or (target_current_role and target_current_role not in allowed_roles):
                    raise serializers.ValidationError({
                        "detail": "No tiene permisos para modificar un usuario de jerarquía igual o superior a la suya."
                    })

        # Validate unique email
        email = attrs.get('email')
        if email:
            qs = User.objects.filter(email__iexact=email)
            if self.instance:
                qs = qs.exclude(id=self.instance.id)
            if qs.exists():
                raise serializers.ValidationError({"email": "Este correo electrónico ya se encuentra registrado."})

        persona_id = attrs.get('persona_id')
        if not self.instance and not persona_id:
            if not attrs.get('nombres') or not attrs.get('apellido_paterno'):
                raise serializers.ValidationError({
                    "nombres": "Los nombres y el apellido paterno son requeridos si no se vincula a una persona existente."
                })

        role = attrs.get('role')
        if not role and self.instance:
            role = self.instance.groups.first().name if self.instance.groups.exists() else None
            
        capillas = attrs.get('capillas', [])
        if role == 'RECTOR' and capillas:
            for capilla in capillas:
                qs = User.objects.filter(groups__name='RECTOR', capillas=capilla)
                if self.instance:
                    qs = qs.exclude(id=self.instance.id)
                if qs.exists():
                    raise serializers.ValidationError({
                        "capillas": f"La capilla {capilla.nombre} ya tiene un Rector asignado. Solo puede haber uno por capilla."
                    })

        # El feligrés no tiene capilla asignada (role-permissions.md §6)
        if role == 'FELIGRES' and capillas:
            raise serializers.ValidationError({"capillas": "Un feligrés no tiene capilla asignada."})

        # El rector siempre pertenece a una capilla; el sacerdote, a la parroquia (decisión 2026-12-24)
        if role == 'RECTOR' and not (capillas if 'capillas' in attrs else self.instance and self.instance.capillas.exists()):
            raise serializers.ValidationError({"capillas": "Un rector debe tener una capilla asignada."})
        if role == 'SACERDOTE':
            if capillas:
                raise serializers.ValidationError({
                    "capillas": "Un sacerdote pertenece a la parroquia, no a una capilla. Si dirige una capilla, su rol es Rector."})
            self._validar_parroquia(attrs)
        else:
            attrs.pop('parroquia', None)

        # El secretario trabaja en una sola capilla; párroco y rector pueden tener varias
        if role == 'SECRETARIO' and len(capillas) > 1:
            raise serializers.ValidationError({"capillas": "Un secretario solo puede tener una capilla asignada."})

        # Nadie asigna capillas fuera de su propia jurisdicción
        request = self.context.get('request')
        if request and capillas:
            from apps.authentication.permissions import capillas_en_jurisdiccion
            ids = capillas_en_jurisdiccion(request.user)
            ajenas = [c.nombre for c in capillas if ids is not None and str(c.id) not in ids]
            if ajenas:
                raise serializers.ValidationError({"capillas": f"No tiene jurisdicción sobre: {', '.join(ajenas)}."})

        return attrs

    def _validar_parroquia(self, attrs):
        """La cuenta del sacerdote se conecta con su parroquia por el vínculo PROPIO de su persona."""
        pedida = attrs.get('parroquia')
        if attrs.get('persona_id'):
            persona = PersonaModel.objects.filter(pk=attrs['persona_id']).first()
        else:
            persona = self.instance.persona if self.instance else None
            nombre = ' '.join(filter(None, (attrs.get(c) for c in ('nombres', 'apellido_paterno', 'apellido_materno'))))
            if not persona and existe_sacerdote(nombre):
                raise serializers.ValidationError({"nombres": "Ese sacerdote ya está registrado: use «Vincular existente»."})
        actual = User(persona=persona).parroquia_sacerdote
        if actual and pedida and pedida != actual:
            raise serializers.ValidationError({
                "parroquia": f"{persona} pertenece a {actual}. Para cambiarlo, quítelo antes de esa parroquia en Sacerdotes."})
        # Una edición que no toca el rol ni la parroquia no exige asignarla
        if not actual and not pedida and (not self.instance or attrs.get('role') or 'parroquia' in attrs):
            raise serializers.ValidationError({"parroquia": "Indique la parroquia a la que pertenece el sacerdote."})
        request = self.context.get('request')
        parroquia = actual or pedida
        if request and parroquia:
            from apps.authentication.permissions import capillas_en_jurisdiccion
            ids = capillas_en_jurisdiccion(request.user)
            if ids is not None and not parroquia.capillas.filter(id__in=ids).exists():
                raise serializers.ValidationError({"parroquia": f"No tiene jurisdicción sobre {parroquia}."})

    def _conectar_clero(self, user):
        """Párroco y rector también son sacerdotes: quien no pertenece a una parroquia queda en la de su capilla."""
        capilla = user.capillas.filter(parroquia__isnull=False).order_by('nombre').first()
        if user.persona and capilla:
            self._conectar_sacerdote(user, None if user.parroquia_sacerdote else capilla.parroquia)

    def _conectar_sacerdote(self, user, parroquia):
        """Deja a la persona como sacerdote propio de `parroquia` (None = ya lo era)."""
        persona = user.persona
        if persona and persona.tipo_persona != 'SACERDOTE':
            persona.tipo_persona = 'SACERDOTE'
            persona.save(update_fields=['tipo_persona'])
        if persona and parroquia:
            request = self.context.get('request')
            SacerdoteParroquiaModel.objects.update_or_create(
                persona=persona, parroquia=parroquia,
                defaults={'vinculo': 'PROPIO', 'estado': 'ACTIVO', 'registrado_por': request.user if request else None})

    def create(self, validated_data):
        parroquia = validated_data.pop('parroquia', None)
        persona_id = validated_data.pop('persona_id', None)
        nombres = validated_data.pop('nombres', None)
        apellido_paterno = validated_data.pop('apellido_paterno', None)
        apellido_materno = validated_data.pop('apellido_materno', None)
        ci = validated_data.pop('ci', None)
        fecha_nacimiento = validated_data.pop('fecha_nacimiento', None)
        sexo = validated_data.pop('sexo', None)
        telefono = validated_data.pop('telefono', None)

        role = validated_data.pop('role')
        password = validated_data.pop('password')
        capillas = validated_data.pop('capillas', [])

        # Default profile picture location if not provided
        foto_url = validated_data.get('foto_url')
        if not foto_url:
            validated_data['foto_url'] = '/media/fotos_perfil/default.jpg'

        with transaction.atomic():
            if persona_id:
                try:
                    persona = PersonaModel.objects.get(id=persona_id)
                except PersonaModel.DoesNotExist:
                    raise serializers.ValidationError({"persona_id": "La persona especificada no existe."})
            else:
                tipo_persona = 'FIEL'
                if role == 'SACERDOTE':
                    tipo_persona = 'SACERDOTE'

                persona = PersonaModel.objects.create(
                    nombres=nombres.upper(),
                    apellido_paterno=apellido_paterno.upper(),
                    apellido_materno=apellido_materno.upper() if apellido_materno else None,
                    ci=ci,
                    fecha_nacimiento=fecha_nacimiento,
                    sexo=sexo,
                    telefono=telefono,
                    tipo_persona=tipo_persona
                )

            # Create User
            try:
                user = User.objects.create(
                    persona=persona,
                    **validated_data
                )
            except Exception as e:
                err_str = str(e).lower()
                if 'username' in err_str:
                    raise serializers.ValidationError({"username": "Este nombre de usuario ya está registrado."})
                if 'email' in err_str:
                    raise serializers.ValidationError({"email": "Este correo electrónico ya está registrado."})
                raise serializers.ValidationError({"detail": f"Error al crear el usuario: {str(e)}"})

            user.set_password(password)

            if capillas:
                user.capillas.set(capillas)

            # Set roles/groups
            group, _ = Group.objects.get_or_create(name=role)
            user.groups.add(group)

            # If role is SUPERADMIN or ADMINISTRADOR, grant staff/superuser status
            if role in ['SUPERADMIN', 'ADMINISTRADOR']:
                user.is_staff = True
                if role == 'SUPERADMIN':
                    user.is_superuser = True
            user.save()
            if role == 'SACERDOTE':
                self._conectar_sacerdote(user, parroquia)
            elif role in ROLES_CLERO:
                self._conectar_clero(user)

            return user

    def update(self, instance, validated_data):
        parroquia = validated_data.pop('parroquia', None)
        persona_id = validated_data.pop('persona_id', None)
        nombres = validated_data.pop('nombres', None)
        apellido_paterno = validated_data.pop('apellido_paterno', None)
        apellido_materno = validated_data.pop('apellido_materno', None)
        ci = validated_data.pop('ci', None)
        fecha_nacimiento = validated_data.pop('fecha_nacimiento', None)
        sexo = validated_data.pop('sexo', None)
        telefono = validated_data.pop('telefono', None)

        role = validated_data.pop('role', None)
        password = validated_data.pop('password', None)
        capillas = validated_data.pop('capillas', None)

        with transaction.atomic():
            if persona_id:
                try:
                    persona = PersonaModel.objects.get(id=persona_id)
                    instance.persona = persona
                except PersonaModel.DoesNotExist:
                    raise serializers.ValidationError({"persona_id": "La persona especificada no existe."})
            elif instance.persona:
                persona = instance.persona
                if nombres:
                    persona.nombres = nombres.upper()
                if apellido_paterno:
                    persona.apellido_paterno = apellido_paterno.upper()
                if apellido_materno is not None:
                    persona.apellido_materno = apellido_materno.upper() if apellido_materno else None
                if ci is not None:
                    persona.ci = ci
                if fecha_nacimiento is not None:
                    persona.fecha_nacimiento = fecha_nacimiento
                if sexo is not None:
                    persona.sexo = sexo
                if telefono is not None:
                    persona.telefono = telefono

                if role == 'SACERDOTE':
                    persona.tipo_persona = 'SACERDOTE'
                persona.save()

            # Update User fields
            for attr, value in validated_data.items():
                setattr(instance, attr, value)

            if capillas is not None:
                instance.capillas.set(capillas)
            # Pasar a FELIGRES quita las capillas que tuviera
            if role == 'FELIGRES':
                instance.capillas.clear()

            if password:
                instance.set_password(password)

            if role:
                instance.groups.clear()
                group, _ = Group.objects.get_or_create(name=role)
                instance.groups.add(group)
                if role in ['SUPERADMIN', 'ADMINISTRADOR']:
                    instance.is_staff = True
                    if role == 'SUPERADMIN':
                        instance.is_superuser = True
                else:
                    instance.is_staff = False
                    instance.is_superuser = False

            instance.save()
            if role == 'SACERDOTE' or parroquia:
                instance.capillas.clear()
                self._conectar_sacerdote(instance, parroquia)
            elif instance.groups.filter(name__in=ROLES_CLERO).exists():
                self._conectar_clero(instance)
            return instance


class RegistroFeligresSerializer(serializers.Serializer):
    """Registro público: crea la persona (FIEL) y su cuenta con rol FELIGRES, sin capilla."""
    username = serializers.CharField(max_length=150)
    password = serializers.CharField(write_only=True, min_length=8)
    email = serializers.EmailField(required=False, allow_blank=True, default='')
    nombres = serializers.CharField(max_length=100)
    apellido_paterno = serializers.CharField(max_length=100)
    apellido_materno = serializers.CharField(max_length=100, required=False, allow_blank=True, default='')
    telefono = serializers.CharField(max_length=30, required=False, allow_blank=True, default='')

    def validate_username(self, valor):
        valor = valor.strip()
        if User.objects.filter(username__iexact=valor).exists():
            raise serializers.ValidationError("Este nombre de usuario ya está registrado.")
        return valor

    def validate_email(self, valor):
        valor = (valor or '').strip()
        if valor and User.objects.filter(email__iexact=valor).exists():
            raise serializers.ValidationError("Este correo electrónico ya está registrado.")
        return valor

    def validate(self, attrs):
        from django.contrib.auth.password_validation import validate_password
        from django.core.exceptions import ValidationError as DjangoValidationError
        try:
            validate_password(attrs['password'], User(username=attrs['username'], email=attrs.get('email', '')))
        except DjangoValidationError as exc:
            raise serializers.ValidationError({'password': list(exc.messages)})
        return attrs

    def create(self, v):
        with transaction.atomic():
            persona = PersonaModel.objects.create(
                nombres=v['nombres'].strip().upper(), apellido_paterno=v['apellido_paterno'].strip().upper(),
                apellido_materno=v['apellido_materno'].strip().upper() or None, telefono=v['telefono'].strip() or None,
                tipo_persona='FIEL')
            user = User(username=v['username'], email=v['email'], persona=persona, foto_url='/media/fotos_perfil/default.jpg')
            user.set_password(v['password'])
            user.save()
            user.groups.add(Group.objects.get_or_create(name='FELIGRES')[0])
            return user
