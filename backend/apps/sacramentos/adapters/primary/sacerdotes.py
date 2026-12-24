"""Sacerdotes de cada parroquia: propios e invitados (módulo Parroquias) y opciones de los selectores."""
import uuid

from django.db import transaction
from rest_framework import serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.authentication.permissions import (
    CanManageSacramentosPermission, RolRequeridoPermission, capillas_en_jurisdiccion, puede_enlazar_propios,
)
from apps.sacramentos.adapters.secondary.sacerdotes import existe_sacerdote, sacerdotes_de_capilla
from apps.sacramentos.domain.sacerdotes import INVITADO, PROPIO
from apps.sacramentos.models import CapillaModel, ParroquiaModel, PersonaModel, SacerdoteParroquiaModel
from .serializers import PersonaNombreSerializer


class SacerdoteParroquiaSerializer(serializers.ModelSerializer):
    nombre_completo = serializers.StringRelatedField(source='persona')
    parroquia_origen = serializers.SerializerMethodField()

    class Meta:
        model = SacerdoteParroquiaModel
        fields = ['id', 'persona', 'nombre_completo', 'parroquia', 'vinculo', 'parroquia_origen', 'created_at']

    def get_parroquia_origen(self, obj):
        """Parroquia propia del invitado, si está registrada."""
        if obj.vinculo != INVITADO:
            return None
        return next((v.parroquia.nombre for v in obj.persona.parroquias_sacerdote.all()
                     if v.vinculo == PROPIO and v.estado == 'ACTIVO'), None)


class EnlazarSacerdoteSerializer(serializers.Serializer):
    parroquia = serializers.PrimaryKeyRelatedField(queryset=ParroquiaModel.objects.filter(estado='ACTIVA'), required=False)
    # Desde una partida se envía la capilla del libro: vale su parroquia
    capilla = serializers.PrimaryKeyRelatedField(queryset=CapillaModel.objects.all(), required=False)
    vinculo = serializers.ChoiceField(choices=[PROPIO, INVITADO])
    persona = serializers.PrimaryKeyRelatedField(
        queryset=PersonaModel.objects.filter(tipo_persona='SACERDOTE').exclude(estado='INACTIVO'), required=False)
    nueva = PersonaNombreSerializer(required=False)

    def validate(self, attrs):
        if not attrs.get('parroquia'):
            capilla = attrs.get('capilla')
            if not capilla or not capilla.parroquia_id:
                raise serializers.ValidationError({'parroquia': ['La capilla no tiene parroquia: asígnela en Capillas.' if capilla
                                                                 else 'Indique la parroquia.']})
            attrs['parroquia'] = capilla.parroquia
        if bool(attrs.get('persona')) == bool(attrs.get('nueva')):
            raise serializers.ValidationError({'persona': ['Elija un sacerdote registrado o escriba el nombre de uno nuevo.']})
        nueva = attrs.get('nueva')
        if nueva:
            nueva = {k: ' '.join((nueva.get(k) or '').split()).upper()
                     for k in ('nombres', 'apellido_paterno', 'apellido_materno')}
            completo = ' '.join(v for v in nueva.values() if v)
            if existe_sacerdote(completo):
                raise serializers.ValidationError({'nueva': [f'{completo} ya está registrado: elíjalo de la lista.']})
            attrs['nueva'] = nueva
        return attrs


class SacerdoteParroquiaViewSet(viewsets.GenericViewSet):
    """
    GET ?parroquia=<id>: sacerdotes propios e invitados. POST {parroquia | capilla, vinculo, persona | nueva}. DELETE = quitar (INACTIVO).
    Propios: SUPERADMIN, ADMINISTRADOR y PARROCO. Invitados: todo el personal. Cada uno solo en la parroquia de sus capillas.
    GET opciones/?capilla=<id>: los que se pueden elegir en una partida, nota o evento de esa capilla.
    """
    serializer_class = SacerdoteParroquiaSerializer
    permission_classes = [IsAuthenticated, RolRequeridoPermission]
    roles_lectura = roles_escritura = CanManageSacramentosPermission.ESCRITURA_ROLES
    pagination_class = None

    def get_queryset(self):
        qs = (SacerdoteParroquiaModel.objects.filter(estado='ACTIVO').select_related('persona')
              .prefetch_related('persona__parroquias_sacerdote__parroquia').order_by('persona__nombres', 'persona__apellido_paterno'))
        ids = capillas_en_jurisdiccion(self.request.user)
        return qs if ids is None else qs.filter(parroquia__in=ParroquiaModel.objects.filter(capillas__id__in=ids))

    def _exigir(self, parroquia, vinculo):
        user = self.request.user
        if vinculo == PROPIO and not puede_enlazar_propios(user):
            raise PermissionDenied("Solo la administración o el párroco enlazan sacerdotes propios. Puede agregar padres invitados.")
        ids = capillas_en_jurisdiccion(user)
        if ids is not None and not parroquia.capillas.filter(id__in=ids).exists():
            raise PermissionDenied("Solo puede cambiar los sacerdotes de la parroquia de sus capillas.")

    @staticmethod
    def _uuid(valor, campo):
        try:
            return uuid.UUID(valor or '')
        except ValueError:
            raise ValidationError({campo: ['Indique un identificador válido.']})

    def list(self, request):
        qs = self.get_queryset().filter(parroquia_id=self._uuid(request.query_params.get('parroquia'), 'parroquia'))
        return Response(self.get_serializer(qs, many=True).data)

    @action(detail=False, methods=['get'])
    def opciones(self, request):
        capilla_id = self._uuid(request.query_params.get('capilla'), 'capilla')
        ids = capillas_en_jurisdiccion(request.user)
        if ids is not None and str(capilla_id) not in ids:
            raise PermissionDenied("La capilla está fuera de su jurisdicción.")
        if not CapillaModel.objects.filter(pk=capilla_id).exists():
            raise ValidationError({'capilla': ['La capilla no existe.']})
        return Response([{'id': str(p.pk), 'nombre_completo': str(p), 'vinculo': v}
                         for p, v in sacerdotes_de_capilla(capilla_id)])

    def create(self, request):
        entrada = EnlazarSacerdoteSerializer(data=request.data)
        entrada.is_valid(raise_exception=True)
        d = entrada.validated_data
        parroquia, vinculo, persona = d['parroquia'], d['vinculo'], d.get('persona')
        self._exigir(parroquia, vinculo)
        with transaction.atomic():
            if persona:
                activos = SacerdoteParroquiaModel.objects.filter(persona=persona, estado='ACTIVO').select_related('parroquia')
                if any(v.parroquia_id == parroquia.pk for v in activos):
                    raise ValidationError({'persona': [f'{persona} ya está en esta parroquia.']})
                propia = next((v.parroquia for v in activos if v.vinculo == PROPIO), None)
                if vinculo == PROPIO and propia:
                    raise ValidationError({'persona': [f'{persona} pertenece a {propia}. Agréguelo como padre invitado.']})
            else:
                persona = PersonaModel.objects.create(tipo_persona='SACERDOTE', **d['nueva'])
            enlace, _ = SacerdoteParroquiaModel.objects.update_or_create(
                persona=persona, parroquia=parroquia,
                defaults={'vinculo': vinculo, 'estado': 'ACTIVO', 'registrado_por': request.user})
        return Response(self.get_serializer(enlace).data, status=status.HTTP_201_CREATED)

    def destroy(self, request, pk=None):
        enlace = self.get_object()
        self._exigir(enlace.parroquia, enlace.vinculo)
        enlace.estado = 'INACTIVO'
        enlace.save(update_fields=['estado', 'updated_at'])
        return Response(status=status.HTTP_204_NO_CONTENT)
