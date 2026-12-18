from rest_framework import serializers

from apps.liturgia.domain.evento import EventoError
from apps.liturgia.domain.horarios import se_solapan, validar_rango_horas
from apps.liturgia.models import (
    BloqueoCalendarioModel, EventoLiturgicoModel, HorarioAtencionModel, HorarioMisaModel, TipoEventoCapillaModel,
    TipoEventoModel,
)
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


def _valor(attrs, instance, campo):
    """Valor final del campo (enviado o el actual en PATCH)."""
    return attrs[campo] if campo in attrs else getattr(instance, campo, None)


def _dentro_de_atencion(capilla, dia, inicio, fin):
    return HorarioAtencionModel.objects.filter(capilla=capilla, dia_semana=dia, clase='ATENCION', estado='ACTIVO',
                                               hora_inicio__lte=inicio, hora_fin__gte=fin).exists()


class HorarioAtencionSerializer(serializers.ModelSerializer):
    capilla_nombre = serializers.ReadOnlyField(source='capilla.nombre')

    class Meta:
        model = HorarioAtencionModel
        fields = ['id', 'capilla', 'capilla_nombre', 'dia_semana', 'hora_inicio', 'hora_fin', 'clase', 'estado']
        validators = []  # el CheckConstraint se valida aquí con un mensaje claro

    def validate(self, attrs):
        v = {c: _valor(attrs, self.instance, c) for c in ('capilla', 'dia_semana', 'hora_inicio', 'hora_fin', 'clase', 'estado')}
        try:
            validar_rango_horas(v['hora_inicio'], v['hora_fin'])
        except EventoError as exc:
            raise serializers.ValidationError({'hora_fin': [str(exc)]})
        if (v['estado'] or 'ACTIVO') == 'ACTIVO':
            otros = HorarioAtencionModel.objects.filter(capilla=v['capilla'], dia_semana=v['dia_semana'],
                                                        clase=v['clase'], estado='ACTIVO')
            if self.instance:
                otros = otros.exclude(pk=self.instance.pk)
            if any(se_solapan(v['hora_inicio'], v['hora_fin'], o.hora_inicio, o.hora_fin) for o in otros):
                raise serializers.ValidationError({'hora_inicio': ['Se solapa con otra franja de la misma clase ese día.']})
            if v['clase'] == 'DESCANSO' and not _dentro_de_atencion(v['capilla'], v['dia_semana'], v['hora_inicio'], v['hora_fin']):
                raise serializers.ValidationError({'hora_inicio': ['El descanso debe estar dentro de un horario de atención de ese día.']})
        return attrs


class HorarioMisaSerializer(serializers.ModelSerializer):
    capilla_nombre = serializers.ReadOnlyField(source='capilla.nombre')
    tipo_codigo = serializers.ReadOnlyField(source='tipo_evento_capilla.tipo_evento.codigo')
    tipo_nombre = serializers.ReadOnlyField(source='tipo_evento_capilla.tipo_evento.nombre')
    precio_tipo = serializers.DecimalField(source='tipo_evento_capilla.precio', max_digits=10, decimal_places=2, read_only=True)
    admite_varias_intenciones = serializers.ReadOnlyField(source='tipo_evento_capilla.tipo_evento.admite_varias_intenciones')
    vigente_desde = serializers.DateField(required=False)

    class Meta:
        model = HorarioMisaModel
        fields = ['id', 'capilla', 'capilla_nombre', 'dia_semana', 'hora', 'tipo_evento_capilla', 'tipo_codigo', 'tipo_nombre',
                  'precio_tipo', 'precio_intencion', 'admite_varias_intenciones', 'vigente_desde', 'vigente_hasta', 'estado']

    def validate(self, attrs):
        from django.utils import timezone
        if not self.instance and 'vigente_desde' not in attrs:
            attrs['vigente_desde'] = timezone.localdate()
        v = {c: _valor(attrs, self.instance, c) for c in ('capilla', 'dia_semana', 'hora', 'tipo_evento_capilla',
                                                          'vigente_desde', 'vigente_hasta', 'precio_intencion', 'estado')}
        if v['tipo_evento_capilla'].capilla_id != v['capilla'].id:
            raise serializers.ValidationError({'tipo_evento_capilla': ['El tipo no pertenece a la capilla.']})
        if v['vigente_hasta'] and v['vigente_hasta'] < v['vigente_desde']:
            raise serializers.ValidationError({'vigente_hasta': ['Debe ser igual o posterior a la fecha de inicio.']})
        if v['precio_intencion'] is not None and v['precio_intencion'] < 0:
            raise serializers.ValidationError({'precio_intencion': ['El precio no puede ser negativo.']})
        if (v['estado'] or 'ACTIVO') == 'ACTIVO':
            dup = HorarioMisaModel.objects.filter(capilla=v['capilla'], dia_semana=v['dia_semana'], hora=v['hora'],
                                                  tipo_evento_capilla=v['tipo_evento_capilla'], estado='ACTIVO')
            if self.instance:
                dup = dup.exclude(pk=self.instance.pk)
            if dup.exists():
                raise serializers.ValidationError({'hora': ['Esa misa ya está en la grilla ese día y hora.']})
            self._validar_en_atencion(v)
        return attrs

    @staticmethod
    def _validar_en_atencion(v):
        """Con horario de atención configurado, la misa cae dentro de la atención y fuera de los descansos."""
        from datetime import datetime, timedelta
        if not HorarioAtencionModel.objects.filter(capilla=v['capilla'], clase='ATENCION', estado='ACTIVO').exists():
            return
        fin_dt = datetime.combine(datetime.min, v['hora']) + timedelta(minutes=v['tipo_evento_capilla'].duracion_efectiva)
        if fin_dt.date() != datetime.min.date():
            raise serializers.ValidationError({'hora': ['La misa no puede pasar de la medianoche.']})
        fin = fin_dt.time()
        if not _dentro_de_atencion(v['capilla'], v['dia_semana'], v['hora'], fin):
            raise serializers.ValidationError({'hora': ['La misa debe estar dentro del horario de atención de ese día.']})
        descansos = HorarioAtencionModel.objects.filter(capilla=v['capilla'], dia_semana=v['dia_semana'],
                                                        clase='DESCANSO', estado='ACTIVO')
        if any(se_solapan(v['hora'], fin, d.hora_inicio, d.hora_fin) for d in descansos):
            raise serializers.ValidationError({'hora': ['La misa coincide con un descanso de la capilla.']})


class BloqueoSerializer(serializers.ModelSerializer):
    capilla_nombre = serializers.ReadOnlyField(source='capilla.nombre', default=None)
    registrado_por_username = serializers.ReadOnlyField(source='registrado_por.username', default=None)

    class Meta:
        model = BloqueoCalendarioModel
        fields = ['id', 'capilla', 'capilla_nombre', 'inicio', 'fin', 'motivo', 'descripcion', 'registrado_por_username',
                  'estado', 'created_at']
        validators = []

    def validate_descripcion(self, valor):
        return _mayus(valor)

    def validate(self, attrs):
        if _valor(attrs, self.instance, 'fin') <= _valor(attrs, self.instance, 'inicio'):
            raise serializers.ValidationError({'fin': ['El fin debe ser posterior al inicio.']})
        return attrs
