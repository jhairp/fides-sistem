from rest_framework import serializers

from apps.liturgia.domain.evento import TIPOS
from apps.liturgia.models import EventoLiturgicoModel
from apps.sacramentos.models import CapillaModel, PersonaModel


class EventoSerializer(serializers.ModelSerializer):
    capilla_nombre = serializers.ReadOnlyField(source='capilla.nombre')
    sacerdote_nombre = serializers.SerializerMethodField()
    registrado_por_username = serializers.ReadOnlyField(source='registrado_por.username')

    def get_sacerdote_nombre(self, obj):
        s = obj.sacerdote
        return ' '.join(x for x in (s.nombres, s.apellido_paterno, s.apellido_materno) if x) if s else None

    class Meta:
        model = EventoLiturgicoModel
        fields = ['id', 'capilla', 'capilla_nombre', 'tipo', 'titulo', 'intencion', 'solicitante',
                  'fecha_hora_inicio', 'fecha_hora_fin', 'duracion_minutos', 'sacerdote', 'sacerdote_nombre',
                  'estado', 'observaciones', 'registrado_por_username', 'created_at']


class EventoPublicoSerializer(EventoSerializer):
    """Para FELIGRES: solo horarios; sin intención, solicitante ni observaciones."""

    class Meta(EventoSerializer.Meta):
        fields = ['id', 'capilla', 'capilla_nombre', 'tipo', 'titulo', 'fecha_hora_inicio', 'fecha_hora_fin',
                  'duracion_minutos', 'sacerdote_nombre', 'estado']


def _mayus(valor):
    return (valor or '').strip().upper()


class EventoEscrituraSerializer(serializers.Serializer):
    capilla = serializers.PrimaryKeyRelatedField(queryset=CapillaModel.objects.filter(estado='ACTIVA'))
    tipo = serializers.ChoiceField(choices=TIPOS)
    titulo = serializers.CharField(max_length=150)
    intencion = serializers.CharField(required=False, allow_blank=True, default='')
    solicitante = serializers.CharField(required=False, allow_blank=True, max_length=150, default='')
    fecha_hora_inicio = serializers.DateTimeField()
    duracion_minutos = serializers.IntegerField(min_value=1, max_value=720, default=60)
    sacerdote = serializers.PrimaryKeyRelatedField(
        queryset=PersonaModel.objects.filter(tipo_persona='SACERDOTE'), required=False, allow_null=True)
    estado = serializers.ChoiceField(choices=['PROGRAMADO', 'CELEBRADO'], required=False)
    observaciones = serializers.CharField(required=False, allow_blank=True, default='')

    def a_datos(self) -> dict:
        """Traduce a primitivas para el caso de uso (solo los campos enviados en PATCH)."""
        v = self.validated_data
        mapa = {
            'capilla': ('capilla_id', lambda x: str(x.pk)),
            'tipo': ('tipo', lambda x: x),
            'titulo': ('titulo', _mayus),
            'intencion': ('intencion', _mayus),
            'solicitante': ('solicitante', _mayus),
            'fecha_hora_inicio': ('inicio', lambda x: x),
            'duracion_minutos': ('duracion_minutos', int),
            'sacerdote': ('sacerdote_id', lambda x: str(x.pk) if x else None),
            'estado': ('estado', lambda x: x),
            'observaciones': ('observaciones', _mayus),
        }
        enviados = self.initial_data.keys() if self.partial else v.keys()
        return {mapa[k][0]: mapa[k][1](v[k]) for k in enviados if k in v and k in mapa}


class CancelarEventoSerializer(serializers.Serializer):
    motivo = serializers.CharField(required=False, allow_blank=True, default='')
