from rest_framework import serializers

from apps.contabilidad.models import CierreMensualModel, CuentaContableModel, MovimientoContableModel


def _mayus(v):
    return (v or '').strip().upper()


class CuentaContableSerializer(serializers.ModelSerializer):
    class Meta:
        model = CuentaContableModel
        fields = ['id', 'codigo', 'nombre', 'tipo', 'grupo', 'estado']

    def validate_codigo(self, v):
        v = v.strip()
        if self.instance and v != self.instance.codigo:
            raise serializers.ValidationError('El código no se puede cambiar.')
        return v

    def validate_nombre(self, v):
        return _mayus(v)

    def validate(self, data):
        tipo = data.get('tipo', getattr(self.instance, 'tipo', None))
        grupo = data.get('grupo', getattr(self.instance, 'grupo', ''))
        if tipo and grupo and grupo.startswith('INGRESOS') != (tipo == 'INGRESO'):
            raise serializers.ValidationError({'grupo': ['El grupo no corresponde al tipo de cuenta.']})
        return data


class MovimientoSerializer(serializers.ModelSerializer):
    capilla_nombre = serializers.CharField(source='capilla.nombre', read_only=True)
    cuenta_codigo = serializers.CharField(source='cuenta.codigo', read_only=True)
    cuenta_nombre = serializers.CharField(source='cuenta.nombre', read_only=True)
    registrado_por_username = serializers.CharField(source='registrado_por.username', read_only=True, default=None)
    anulado_por_username = serializers.CharField(source='anulado_por.username', read_only=True, default=None)

    class Meta:
        model = MovimientoContableModel
        fields = ['id', 'capilla', 'capilla_nombre', 'cuenta', 'cuenta_codigo', 'cuenta_nombre', 'tipo', 'fecha', 'monto',
                  'detalle', 'glosa', 'nro_comprobante', 'origen', 'reserva', 'registrado_por_username', 'estado',
                  'motivo_anulacion', 'anulado_por_username', 'created_at']


class MovimientoCrearSerializer(serializers.Serializer):
    capilla = serializers.UUIDField()
    cuenta = serializers.UUIDField()
    fecha = serializers.DateField()
    monto = serializers.DecimalField(max_digits=12, decimal_places=2)
    detalle = serializers.CharField(max_length=200)
    glosa = serializers.CharField(max_length=300, required=False, allow_blank=True, default='')
    nro_comprobante = serializers.CharField(max_length=100, required=False, allow_blank=True, default='')

    def a_datos(self):
        d = self.validated_data
        return {'capilla_id': d['capilla'], 'cuenta_id': d['cuenta'], 'fecha': d['fecha'], 'monto': d['monto'],
                'detalle': _mayus(d['detalle']), 'glosa': _mayus(d['glosa']), 'nro_comprobante': _mayus(d['nro_comprobante'])}


class CierreSerializer(serializers.ModelSerializer):
    capilla_nombre = serializers.CharField(source='capilla.nombre', read_only=True)
    cerrado_por_username = serializers.CharField(source='cerrado_por.username', read_only=True, default=None)

    class Meta:
        model = CierreMensualModel
        fields = ['id', 'capilla', 'capilla_nombre', 'anio', 'mes', 'total_ingresos', 'total_egresos', 'saldo_anterior',
                  'saldo_final', 'estado', 'cerrado_por_username', 'fecha']


class CerrarMesSerializer(serializers.Serializer):
    capilla = serializers.UUIDField()
    anio = serializers.IntegerField(min_value=2000, max_value=2100)
    mes = serializers.IntegerField(min_value=1, max_value=12)
