from rest_framework import serializers

from apps.liturgia.models import EventoLiturgicoModel, TipoEventoCapillaModel, TipoEventoModel
from apps.sacramentos.models import CapillaModel, PersonaModel


def _mayus(valor):
    return (valor or '').strip().upper()


def _no_negativo(valor):
    if valor < 0:
        raise serializers.ValidationError('El precio no puede ser negativo.')
    return valor


class TipoEventoSerializer(serializers.ModelSerializer):
    class Meta:
        model = TipoEventoModel
        fields = ['id', 'codigo', 'nombre', 'categoria', 'es_comun', 'duracion_minutos', 'admite_varias_intenciones',
                  'precio_base', 'cuenta_contable_codigo', 'estado', 'created_at', 'updated_at']

    def validate_codigo(self, valor):
        valor = _mayus(valor).replace(' ', '_')
        if self.instance and valor != self.instance.codigo:
            raise serializers.ValidationError('El código no se puede cambiar.')
        return valor

    def validate_nombre(self, valor):
        return _mayus(valor)

    def validate_precio_base(self, valor):
        return _no_negativo(valor)


class TipoEventoCapillaSerializer(serializers.ModelSerializer):
    capilla_nombre = serializers.ReadOnlyField(source='capilla.nombre')
    tipo_codigo = serializers.ReadOnlyField(source='tipo_evento.codigo')
    tipo_nombre = serializers.ReadOnlyField(source='tipo_evento.nombre')
    categoria = serializers.ReadOnlyField(source='tipo_evento.categoria')
    es_comun = serializers.ReadOnlyField(source='tipo_evento.es_comun')
    admite_varias_intenciones = serializers.ReadOnlyField(source='tipo_evento.admite_varias_intenciones')
    tipo_estado = serializers.ReadOnlyField(source='tipo_evento.estado')
    duracion_efectiva = serializers.ReadOnlyField()

    class Meta:
        model = TipoEventoCapillaModel
        fields = ['id', 'capilla', 'capilla_nombre', 'tipo_evento', 'tipo_codigo', 'tipo_nombre', 'categoria', 'es_comun',
                  'admite_varias_intenciones', 'tipo_estado', 'precio', 'duracion_minutos', 'duracion_efectiva', 'estado']

    def validate_precio(self, valor):
        return _no_negativo(valor)

    def validate(self, attrs):
        # La capilla y el tipo de una oferta no se cambian: se da de baja y se crea otra
        if self.instance:
            for campo in ('capilla', 'tipo_evento'):
                if campo in attrs and attrs[campo] != getattr(self.instance, campo):
                    raise serializers.ValidationError({campo: ['No se puede cambiar; cree otra oferta.']})
        return attrs


class EventoSerializer(serializers.ModelSerializer):
    capilla_nombre = serializers.ReadOnlyField(source='capilla.nombre')
    tipo_codigo = serializers.ReadOnlyField(source='tipo_evento_capilla.tipo_evento.codigo')
    tipo_nombre = serializers.ReadOnlyField(source='tipo_evento_capilla.tipo_evento.nombre')
    precio = serializers.DecimalField(source='tipo_evento_capilla.precio', max_digits=10, decimal_places=2, read_only=True)
    sacerdote_nombre = serializers.SerializerMethodField()
    registrado_por_username = serializers.ReadOnlyField(source='registrado_por.username')

    def get_sacerdote_nombre(self, obj):
        s = obj.sacerdote
        return ' '.join(x for x in (s.nombres, s.apellido_paterno, s.apellido_materno) if x) if s else None

    class Meta:
        model = EventoLiturgicoModel
        fields = ['id', 'capilla', 'capilla_nombre', 'tipo_evento_capilla', 'tipo_codigo', 'tipo_nombre', 'precio',
                  'titulo', 'intencion', 'solicitante', 'fecha_hora_inicio', 'fecha_hora_fin', 'duracion_minutos',
                  'sacerdote', 'sacerdote_nombre', 'estado', 'observaciones', 'registrado_por_username', 'created_at']


class EventoPublicoSerializer(EventoSerializer):
    """Para FELIGRES: solo horarios; sin intención, solicitante ni observaciones."""

    class Meta(EventoSerializer.Meta):
        fields = ['id', 'capilla', 'capilla_nombre', 'tipo_evento_capilla', 'tipo_codigo', 'tipo_nombre', 'precio',
                  'titulo', 'fecha_hora_inicio', 'fecha_hora_fin', 'duracion_minutos', 'sacerdote_nombre', 'estado']


class EventoEscrituraSerializer(serializers.Serializer):
    capilla = serializers.PrimaryKeyRelatedField(queryset=CapillaModel.objects.filter(estado='ACTIVA'))
    # Que el tipo esté activo y ofrecido en esa capilla lo valida el caso de uso
    tipo_evento_capilla = serializers.PrimaryKeyRelatedField(queryset=TipoEventoCapillaModel.objects.all())
    titulo = serializers.CharField(max_length=150, required=False, allow_blank=True)
    intencion = serializers.CharField(required=False, allow_blank=True, default='')
    solicitante = serializers.CharField(required=False, allow_blank=True, max_length=150, default='')
    fecha_hora_inicio = serializers.DateTimeField()
    duracion_minutos = serializers.IntegerField(min_value=1, max_value=720, required=False)
    sacerdote = serializers.PrimaryKeyRelatedField(
        queryset=PersonaModel.objects.filter(tipo_persona='SACERDOTE'), required=False, allow_null=True)
    estado = serializers.ChoiceField(choices=['PROGRAMADO', 'CELEBRADO'], required=False)
    observaciones = serializers.CharField(required=False, allow_blank=True, default='')

    def a_datos(self) -> dict:
        """Traduce a primitivas para el caso de uso (solo los campos enviados en PATCH)."""
        v = self.validated_data
        mapa = {
            'capilla': ('capilla_id', lambda x: str(x.pk)),
            'tipo_evento_capilla': ('tipo_evento_capilla_id', lambda x: str(x.pk)),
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
