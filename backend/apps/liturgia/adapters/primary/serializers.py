from decimal import Decimal

from rest_framework import serializers

from apps.liturgia.domain.evento import DURACION_MISA_MIN, EventoError, validar_misa
from apps.liturgia.domain.horarios import se_solapan, validar_rango_horas
from apps.liturgia.models import (
    BloqueoCalendarioModel, EventoLiturgicoModel, HorarioAtencionModel, HorarioMisaModel, IntercambioEventoModel,
    PagoReservaModel,
    ReservaEventoModel, TipoEventoCapillaModel, TipoEventoModel,
)
from apps.liturgia.domain.reservas import METODOS_PAGO, estado_pago_evento
from apps.sacramentos.models import CapillaModel, PersonaModel


def _mayus(valor):
    return (valor or '').strip().upper()


def _no_negativo(valor):
    if valor < 0:
        raise serializers.ValidationError('El precio no puede ser negativo.')
    return valor


def _validar_duracion_misa(categoria, duracion):
    if categoria == 'MISA' and duracion not in (None, DURACION_MISA_MIN):
        raise serializers.ValidationError({'duracion_minutos': ['Las misas duran exactamente 1 hora (60 minutos).']})


class TipoEventoSerializer(serializers.ModelSerializer):
    cuenta_contable_codigo = serializers.CharField(source='cuenta_contable.codigo', read_only=True, default=None)
    cuenta_contable_nombre = serializers.CharField(source='cuenta_contable.nombre', read_only=True, default=None)

    class Meta:
        model = TipoEventoModel
        fields = ['id', 'codigo', 'nombre', 'categoria', 'es_comun', 'duracion_minutos', 'admite_varias_intenciones',
                  'precio_base', 'cuenta_contable', 'cuenta_contable_codigo', 'cuenta_contable_nombre', 'estado',
                  'created_at', 'updated_at']

    def validate_cuenta_contable(self, cuenta):
        if cuenta and (cuenta.tipo != 'INGRESO' or cuenta.estado != 'ACTIVA'):
            raise serializers.ValidationError('Elija una cuenta de ingreso activa.')
        return cuenta

    def validate_codigo(self, valor):
        valor = _mayus(valor).replace(' ', '_')
        if self.instance and valor != self.instance.codigo:
            raise serializers.ValidationError('El código no se puede cambiar.')
        return valor

    def validate_nombre(self, valor):
        return _mayus(valor)

    def validate_precio_base(self, valor):
        return _no_negativo(valor)

    def validate(self, attrs):
        # Sin categoría enviada rige la del modelo: MISA
        _validar_duracion_misa(_valor(attrs, self.instance, 'categoria') or 'MISA', _valor(attrs, self.instance, 'duracion_minutos'))
        return attrs


class CapillaActivaSerializer(serializers.Serializer):
    capilla = serializers.PrimaryKeyRelatedField(queryset=CapillaModel.objects.filter(estado='ACTIVA'))


class TipoEventoCapillaSerializer(serializers.ModelSerializer):
    capilla_nombre = serializers.ReadOnlyField(source='capilla.nombre')
    tipo_codigo = serializers.ReadOnlyField(source='tipo_evento.codigo')
    tipo_nombre = serializers.ReadOnlyField(source='tipo_evento.nombre')
    categoria = serializers.ReadOnlyField(source='tipo_evento.categoria')
    es_comun = serializers.ReadOnlyField(source='tipo_evento.es_comun')
    admite_varias_intenciones = serializers.ReadOnlyField(source='tipo_evento.admite_varias_intenciones')
    tipo_estado = serializers.ReadOnlyField(source='tipo_evento.estado')
    duracion_efectiva = serializers.ReadOnlyField()
    cuenta_contable = serializers.ReadOnlyField(source='tipo_evento.cuenta_contable_id')
    tipo_propio = serializers.SerializerMethodField()

    def get_tipo_propio(self, obj):
        """El tipo es solo de esta capilla: cambiar su nombre o categoría no afecta a otras."""
        compartido = getattr(obj, 'compartido', None)  # anotado en el listado
        return not obj.tipo_evento.es_comun and not (obj.tipo_compartido() if compartido is None else compartido)

    class Meta:
        model = TipoEventoCapillaModel
        fields = ['id', 'capilla', 'capilla_nombre', 'tipo_evento', 'tipo_codigo', 'tipo_nombre', 'categoria', 'es_comun',
                  'admite_varias_intenciones', 'tipo_estado', 'precio', 'duracion_minutos', 'duracion_efectiva', 'estado',
                  'cuenta_contable', 'tipo_propio']

    def validate_precio(self, valor):
        return _no_negativo(valor)

    def validate(self, attrs):
        # La capilla y el tipo de una oferta no se cambian: se da de baja y se crea otra
        if self.instance:
            for campo in ('capilla', 'tipo_evento'):
                if campo in attrs and attrs[campo] != getattr(self.instance, campo):
                    raise serializers.ValidationError({campo: ['No se puede cambiar; cree otra oferta.']})
        _validar_duracion_misa(_valor(attrs, self.instance, 'tipo_evento').categoria, _valor(attrs, self.instance, 'duracion_minutos'))
        return attrs


class EventoSerializer(serializers.ModelSerializer):
    capilla_nombre = serializers.ReadOnlyField(source='capilla.nombre')
    tipo_codigo = serializers.ReadOnlyField(source='tipo_evento_capilla.tipo_evento.codigo')
    tipo_nombre = serializers.ReadOnlyField(source='tipo_evento_capilla.tipo_evento.nombre')
    precio = serializers.DecimalField(source='tipo_evento_capilla.precio', max_digits=10, decimal_places=2, read_only=True)
    sacerdote_nombre = serializers.SerializerMethodField()
    registrado_por_username = serializers.ReadOnlyField(source='registrado_por.username')
    estado_pago = serializers.SerializerMethodField()
    intenciones = serializers.SerializerMethodField()
    saldo = serializers.SerializerMethodField()

    @staticmethod
    def _vivas(obj):
        return [r for r in obj.reservas.all() if r.estado != 'CANCELADA']

    def get_estado_pago(self, obj):
        return estado_pago_evento([r.estado for r in obj.reservas.all()])

    def get_intenciones(self, obj):
        return sum(r.cantidad for r in self._vivas(obj))

    def get_saldo(self, obj):
        total = sum((r.monto_total - _pagado(r) for r in self._vivas(obj)), Decimal('0'))
        return str(total.quantize(Decimal('0.01')))

    def get_sacerdote_nombre(self, obj):
        s = obj.sacerdote
        return ' '.join(x for x in (s.nombres, s.apellido_paterno, s.apellido_materno) if x) if s else None

    class Meta:
        model = EventoLiturgicoModel
        fields = ['id', 'capilla', 'capilla_nombre', 'tipo_evento_capilla', 'tipo_codigo', 'tipo_nombre', 'precio',
                  'titulo', 'fecha_hora_inicio', 'fecha_hora_fin', 'duracion_minutos', 'sacerdote', 'sacerdote_nombre',
                  'estado', 'observaciones', 'registrado_por_username', 'created_at', 'estado_pago', 'intenciones', 'saldo']


class EventoPublicoSerializer(EventoSerializer):
    """Para FELIGRES: solo horarios y si está pagado; sin intenciones, saldos ni observaciones."""

    class Meta(EventoSerializer.Meta):
        fields = ['id', 'capilla', 'capilla_nombre', 'tipo_evento_capilla', 'tipo_codigo', 'tipo_nombre', 'precio',
                  'titulo', 'fecha_hora_inicio', 'fecha_hora_fin', 'duracion_minutos', 'sacerdote_nombre', 'estado',
                  'estado_pago']


class EventoAsignadoSerializer(EventoSerializer):
    """Para el sacerdote que celebra: cuándo, dónde y por quién se ofrece; sin solicitantes, teléfonos ni montos."""
    intenciones = serializers.SerializerMethodField()
    por_confirmar = serializers.SerializerMethodField()
    capilla_direccion = serializers.ReadOnlyField(source='capilla.direccion')
    capilla_coordenadas = serializers.ReadOnlyField(source='capilla.coordenadas_gps')
    intercambio = serializers.SerializerMethodField()
    recibido_de = serializers.SerializerMethodField()

    def get_intenciones(self, obj):
        return [{'intencion': r.intencion, 'cantidad': r.cantidad, 'confirmada': r.estado != 'SOLICITADA'} for r in self._vivas(obj)]

    def get_intercambio(self, obj):
        """Pedido que hizo el sacerdote asignado y aún espera respuesta."""
        i = next((i for i in obj.intercambios.all() if i.estado == 'PENDIENTE' and i.solicitante_id == obj.sacerdote_id), None)
        return i and {'id': str(i.pk), 'sacerdote': str(i.destino), 'mensaje': i.mensaje}

    def get_recibido_de(self, obj):
        """Quién le pasó el evento, si llegó por un intercambio."""
        ultimo = next((i for i in reversed(obj.intercambios.all()) if i.estado == 'ACEPTADO'), None)
        return str(ultimo.solicitante) if ultimo and ultimo.destino_id == obj.sacerdote_id else None

    def get_por_confirmar(self, obj):
        """Solicitud sin pago: todavía no aparta el horario (misma regla que `ocupan`)."""
        vivas = self._vivas(obj)
        return any(r.creo_evento for r in vivas) and all(r.estado == 'SOLICITADA' for r in vivas)

    class Meta(EventoSerializer.Meta):
        fields = ['id', 'capilla', 'capilla_nombre', 'capilla_direccion', 'capilla_coordenadas', 'tipo_codigo',
                  'tipo_nombre', 'titulo',
                  'fecha_hora_inicio', 'fecha_hora_fin', 'duracion_minutos', 'estado', 'intenciones', 'por_confirmar',
                  'intercambio', 'recibido_de']


class PedirIntercambioSerializer(serializers.Serializer):
    sacerdote = serializers.UUIDField()
    mensaje = serializers.CharField(max_length=300, required=False, allow_blank=True, default='')

    def validate_mensaje(self, valor):
        return _mayus(valor)


class EventosVistosSerializer(serializers.Serializer):
    eventos = serializers.ListField(child=serializers.UUIDField(), allow_empty=False, max_length=500)


class IntercambioSerializer(serializers.ModelSerializer):
    """Aviso de un intercambio para cualquiera de los dos sacerdotes."""
    solicitante_nombre = serializers.StringRelatedField(source='solicitante')
    destino_nombre = serializers.StringRelatedField(source='destino')
    evento = EventoAsignadoSerializer(read_only=True)

    class Meta:
        model = IntercambioEventoModel
        fields = ['id', 'solicitante_nombre', 'destino_nombre', 'mensaje', 'estado', 'created_at', 'updated_at', 'evento']


class EventoEscrituraSerializer(serializers.Serializer):
    capilla = serializers.PrimaryKeyRelatedField(queryset=CapillaModel.objects.filter(estado='ACTIVA'))
    # Que el tipo esté activo y ofrecido en esa capilla lo valida el caso de uso
    tipo_evento_capilla = serializers.PrimaryKeyRelatedField(queryset=TipoEventoCapillaModel.objects.all())
    titulo = serializers.CharField(max_length=150, required=False, allow_blank=True)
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
            if v['tipo_evento_capilla'].tipo_evento.categoria == 'MISA':
                try:
                    validar_misa(v['hora'], v['tipo_evento_capilla'].duracion_efectiva)
                except EventoError as exc:
                    raise serializers.ValidationError({'hora': [str(exc)]})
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


def _pagado(reserva):
    """Suma de pagos válidos (usa los pagos precargados)."""
    return sum((p.monto for p in reserva.pagos.all() if p.estado == 'VALIDO'), Decimal('0'))


class PagoSerializer(serializers.ModelSerializer):
    registrado_por_username = serializers.ReadOnlyField(source='registrado_por.username', default=None)
    anulado_por_username = serializers.ReadOnlyField(source='anulado_por.username', default=None)

    class Meta:
        model = PagoReservaModel
        fields = ['id', 'reserva', 'monto', 'fecha', 'metodo', 'nro_recibo', 'registrado_por_username', 'estado',
                  'motivo_anulacion', 'anulado_por_username', 'created_at']


class ReservaSerializer(serializers.ModelSerializer):
    evento_titulo = serializers.ReadOnlyField(source='evento.titulo')
    evento_inicio = serializers.ReadOnlyField(source='evento.fecha_hora_inicio')
    evento_estado = serializers.ReadOnlyField(source='evento.estado')
    capilla = serializers.ReadOnlyField(source='evento.capilla_id')
    capilla_nombre = serializers.ReadOnlyField(source='evento.capilla.nombre')
    tipo_codigo = serializers.ReadOnlyField(source='tipo_evento_capilla.tipo_evento.codigo')
    tipo_nombre = serializers.ReadOnlyField(source='tipo_evento_capilla.tipo_evento.nombre')
    pagado = serializers.SerializerMethodField()
    saldo = serializers.SerializerMethodField()
    registrado_por_username = serializers.ReadOnlyField(source='registrado_por.username', default=None)

    def get_pagado(self, obj):
        return str(_pagado(obj).quantize(Decimal('0.01')))

    def get_saldo(self, obj):
        return str((obj.monto_total - _pagado(obj)).quantize(Decimal('0.01'))) if obj.estado != 'CANCELADA' else '0.00'

    class Meta:
        model = ReservaEventoModel
        fields = ['id', 'evento', 'evento_titulo', 'evento_inicio', 'evento_estado', 'capilla', 'capilla_nombre',
                  'tipo_evento_capilla', 'tipo_codigo', 'tipo_nombre', 'solicitante_nombre', 'solicitante_telefono',
                  'usuario', 'persona', 'intencion', 'cantidad', 'monto_total', 'pagado', 'saldo', 'estado', 'origen',
                  'observaciones', 'registrado_por_username', 'created_at']


class ReservaCrearSerializer(serializers.Serializer):
    """Sobre un evento existente (`evento`) o sobre un horario (`capilla` + `tipo_evento_capilla` + `fecha_hora_inicio`)."""
    evento = serializers.PrimaryKeyRelatedField(queryset=EventoLiturgicoModel.objects.all(), required=False)
    capilla = serializers.PrimaryKeyRelatedField(queryset=CapillaModel.objects.filter(estado='ACTIVA'), required=False)
    tipo_evento_capilla = serializers.PrimaryKeyRelatedField(queryset=TipoEventoCapillaModel.objects.all(), required=False)
    fecha_hora_inicio = serializers.DateTimeField(required=False)
    duracion_minutos = serializers.IntegerField(min_value=1, max_value=720, required=False)
    sacerdote = serializers.PrimaryKeyRelatedField(
        queryset=PersonaModel.objects.filter(tipo_persona='SACERDOTE'), required=False, allow_null=True)
    solicitante_nombre = serializers.CharField(max_length=150, required=False, allow_blank=True)
    solicitante_telefono = serializers.CharField(max_length=20, required=False, allow_blank=True, default='')
    persona = serializers.PrimaryKeyRelatedField(queryset=PersonaModel.objects.all(), required=False, allow_null=True)
    intencion = serializers.CharField(required=False, allow_blank=True, default='')
    cantidad = serializers.IntegerField(min_value=1, max_value=50, required=False, default=1)
    origen = serializers.ChoiceField(choices=['PRESENCIAL', 'WHATSAPP'], required=False, default='PRESENCIAL')
    observaciones = serializers.CharField(required=False, allow_blank=True, default='')

    def validate(self, attrs):
        if not attrs.get('evento') and not all(attrs.get(k) for k in ('capilla', 'tipo_evento_capilla', 'fecha_hora_inicio')):
            raise serializers.ValidationError({'evento': ['Indique el evento o la capilla, el tipo y la hora.']})
        if not _mayus(attrs.get('solicitante_nombre')) and not self.context.get('nombre_por_defecto'):
            raise serializers.ValidationError({'solicitante_nombre': ['El nombre del solicitante es obligatorio.']})
        return attrs

    def a_datos(self) -> dict:
        v = self.validated_data
        pk = lambda x: str(x.pk) if x else None  # noqa: E731
        return {
            'evento_id': pk(v.get('evento')), 'capilla_id': pk(v.get('capilla')),
            'tipo_evento_capilla_id': pk(v.get('tipo_evento_capilla')), 'inicio': v.get('fecha_hora_inicio'),
            'duracion_minutos': v.get('duracion_minutos'), 'sacerdote_id': pk(v.get('sacerdote')),
            'solicitante_nombre': _mayus(v.get('solicitante_nombre')) or self.context.get('nombre_por_defecto'),
            'solicitante_telefono': (v.get('solicitante_telefono') or '').strip(), 'persona_id': pk(v.get('persona')),
            'intencion': _mayus(v.get('intencion')), 'cantidad': v.get('cantidad') or 1, 'origen': v.get('origen'),
            'observaciones': _mayus(v.get('observaciones')),
        }


class ReservaEditarSerializer(serializers.ModelSerializer):
    """Solo datos del solicitante y la intención; el monto y el evento no cambian."""

    class Meta:
        model = ReservaEventoModel
        fields = ['solicitante_nombre', 'solicitante_telefono', 'persona', 'intencion', 'observaciones']

    def validate(self, attrs):
        for c in ('solicitante_nombre', 'intencion', 'observaciones'):
            if c in attrs:
                attrs[c] = _mayus(attrs[c])
        if 'solicitante_nombre' in attrs and not attrs['solicitante_nombre']:
            raise serializers.ValidationError({'solicitante_nombre': ['El nombre del solicitante es obligatorio.']})
        if self.instance and self.instance.estado == 'CANCELADA':
            raise serializers.ValidationError({'detail': 'La reserva está cancelada.'})
        return attrs


class PagoCrearSerializer(serializers.Serializer):
    monto = serializers.DecimalField(max_digits=10, decimal_places=2, min_value=Decimal('0.01'))
    metodo = serializers.ChoiceField(choices=METODOS_PAGO)
    nro_recibo = serializers.CharField(max_length=50, required=False, allow_blank=True, default='')
    fecha = serializers.DateField(required=False)


class AnularPagoSerializer(serializers.Serializer):
    motivo = serializers.CharField(max_length=200)
