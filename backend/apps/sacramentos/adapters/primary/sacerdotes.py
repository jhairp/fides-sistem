"""Sacerdotes de cada parroquia: propios e invitados (módulo Parroquias) y opciones de los selectores."""
import uuid

from django.db import transaction
from django.db.models import Count, Max, Q
from django.utils import timezone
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
    # Estado del sacerdote (no del vínculo) y su actividad como celebrante
    estado = serializers.ReadOnlyField(source='persona.estado')
    parroquia_origen = serializers.SerializerMethodField()
    registros = serializers.IntegerField(read_only=True, default=0)
    ultimo_registro = serializers.DateField(read_only=True, default=None)

    class Meta:
        model = SacerdoteParroquiaModel
        fields = ['id', 'persona', 'nombre_completo', 'parroquia', 'vinculo', 'estado', 'parroquia_origen', 'registros',
                  'ultimo_registro', 'created_at']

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
        queryset=PersonaModel.objects.filter(tipo_persona='SACERDOTE'), required=False)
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


class EstadoSacerdotesSerializer(serializers.Serializer):
    parroquia = serializers.PrimaryKeyRelatedField(queryset=ParroquiaModel.objects.all())
    personas = serializers.ListField(child=serializers.UUIDField(), allow_empty=False, max_length=1000)
    estado = serializers.ChoiceField(choices=['ACTIVO', 'INACTIVO', 'FALLECIDO'])


class SacerdoteParroquiaViewSet(viewsets.GenericViewSet):
    """
    GET ?parroquia=<id>: sacerdotes propios e invitados. POST {parroquia | capilla, vinculo, persona | nueva}. DELETE = quitar (INACTIVO).
    Propios: SUPERADMIN, ADMINISTRADOR y PARROCO. Invitados: todo el personal. Cada uno solo en la parroquia de sus capillas.
    GET opciones/?capilla=<id>: los que se pueden elegir en una partida o nota de esa capilla; en un evento, solo los ACTIVO.
    POST estado/ {parroquia, personas, estado}: quién sigue celebrando. INACTIVO y FALLECIDO conservan su lugar en los
    registros pero no reciben eventos. Mismos roles que los propios.
    """
    serializer_class = SacerdoteParroquiaSerializer
    permission_classes = [IsAuthenticated, RolRequeridoPermission]
    roles_lectura = roles_escritura = CanManageSacramentosPermission.ESCRITURA_ROLES
    roles_por_accion = {'estado': {'SUPERADMIN', 'ADMINISTRADOR', 'PARROCO'}}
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
        qs = self.get_queryset().filter(parroquia_id=self._uuid(request.query_params.get('parroquia'), 'parroquia')).annotate(
            registros=Count('persona__sacramentos_celebrados'),
            ultimo_registro=Max('persona__sacramentos_celebrados__fecha_sacramento',
                                filter=Q(persona__sacramentos_celebrados__fecha_sacramento__lte=timezone.localdate())))
        return Response(self.get_serializer(qs, many=True).data)

    @action(detail=False, methods=['get'])
    def opciones(self, request):
        capilla_id = self._uuid(request.query_params.get('capilla'), 'capilla')
        ids = capillas_en_jurisdiccion(request.user)
        if ids is not None and str(capilla_id) not in ids:
            raise PermissionDenied("La capilla está fuera de su jurisdicción.")
        if not CapillaModel.objects.filter(pk=capilla_id).exists():
            raise ValidationError({'capilla': ['La capilla no existe.']})
        return Response([{'id': str(p.pk), 'nombre_completo': str(p), 'vinculo': v, 'estado': p.estado}
                         for p, v in sacerdotes_de_capilla(capilla_id)])

    @action(detail=False, methods=['post'])
    def estado(self, request):
        entrada = EstadoSacerdotesSerializer(data=request.data)
        entrada.is_valid(raise_exception=True)
        d = entrada.validated_data
        parroquia, ids = d['parroquia'], set(d['personas'])
        self._exigir(parroquia, PROPIO)
        personas = PersonaModel.objects.filter(pk__in=ids, tipo_persona='SACERDOTE', parroquias_sacerdote__parroquia=parroquia,
                                               parroquias_sacerdote__estado='ACTIVO').distinct()
        if personas.count() != len(ids):
            raise ValidationError({'personas': ['Hay sacerdotes que no están en esta parroquia.']})
        # El estado vale en todas las parroquias: el de un invitado lo decide la suya
        if capillas_en_jurisdiccion(request.user) is not None:
            ajeno = (SacerdoteParroquiaModel.objects.filter(persona__in=ids, vinculo=PROPIO, estado='ACTIVO')
                     .exclude(parroquia=parroquia).select_related('persona', 'parroquia').first())
            if ajeno:
                raise PermissionDenied(f'{ajeno.persona} pertenece a {ajeno.parroquia}: su estado lo cambia esa parroquia.')
        if d['estado'] != 'ACTIVO':
            con_eventos = personas.filter(eventos_celebrados__estado='PROGRAMADO',
                                          eventos_celebrados__fecha_hora_inicio__gte=timezone.now())
            if con_eventos.exists():
                raise ValidationError({'detail': 'Tienen eventos por celebrar; asígnelos antes a otro sacerdote: '
                                                 + ', '.join(str(p) for p in con_eventos[:5]) + '.'})
        n = PersonaModel.objects.filter(pk__in=ids).exclude(estado=d['estado']).update(estado=d['estado'], updated_at=timezone.now())
        return Response({'cambiados': n})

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
