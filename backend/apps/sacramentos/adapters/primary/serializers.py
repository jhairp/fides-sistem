from rest_framework import serializers
from apps.sacramentos.models import (
    ParroquiaModel,
    CapillaModel,
    PersonaModel,
    LibroSacramentalModel,
    PartidaBaseModel,
    PartidaBautismoModel,
    PartidaMatrimonioModel,
    NotaMarginalModel,
    AuditoriaPartidaModel
)


class ParroquiaSerializer(serializers.ModelSerializer):
    class Meta:
        model = ParroquiaModel
        fields = '__all__'


class CapillaSerializer(serializers.ModelSerializer):
    parroquia_nombre = serializers.ReadOnlyField(source='parroquia.nombre')
    # Qué le falta para aparecer en el calendario público de feligreses ([] = visible)
    faltantes_calendario = serializers.SerializerMethodField()

    def get_faltantes_calendario(self, obj):
        from apps.liturgia.adapters.secondary.repositories import faltantes_de
        return faltantes_de(obj)

    class Meta:
        model = CapillaModel
        fields = '__all__'

    def validate_whatsapp(self, valor):
        # Formato internacional para enlaces wa.me: solo dígitos, con código de país (ej. 591XXXXXXXX)
        valor = ''.join(ch for ch in (valor or '') if ch.isdigit())
        if valor and not 10 <= len(valor) <= 15:
            raise serializers.ValidationError('Use el formato internacional con código de país, ej. 59171234567.')
        return valor or None


class PersonaSerializer(serializers.ModelSerializer):
    nombre_completo = serializers.SerializerMethodField()

    class Meta:
        model = PersonaModel
        fields = '__all__'

    def get_nombre_completo(self, obj):
        mat = f" {obj.apellido_materno}" if obj.apellido_materno else ""
        return f"{obj.nombres} {obj.apellido_paterno}{mat}".strip()


class LibroSacramentalSerializer(serializers.ModelSerializer):
    capilla_nombre = serializers.ReadOnlyField(source='capilla.nombre')
    total_partidas = serializers.IntegerField(read_only=True, required=False)

    class Meta:
        model = LibroSacramentalModel
        fields = '__all__'


class PartidaBaseSerializer(serializers.ModelSerializer):
    sacerdote_nombre = serializers.SerializerMethodField()
    sacerdote_certificador_nombre = serializers.StringRelatedField(source='sacerdote_certificador')
    libro_numero = serializers.ReadOnlyField(source='libro.numero_libro')
    tipo_sacramento = serializers.ReadOnlyField(source='libro.tipo_sacramento')
    capilla_nombre = serializers.ReadOnlyField(source='libro.capilla.nombre')

    class Meta:
        model = PartidaBaseModel
        fields = '__all__'

    def get_sacerdote_nombre(self, obj):
        return str(obj.sacerdote_celebrante) if obj.sacerdote_celebrante else None


def _titular(obj):
    if hasattr(obj, 'bautismo') and obj.bautismo and obj.bautismo.bautizado:
        return obj.bautismo.bautizado
    if hasattr(obj, 'matrimonio') and obj.matrimonio and obj.matrimonio.novio:
        return obj.matrimonio.novio
    return None


def _fecha(valor):
    return str(valor) if valor else None


class BusquedaSacramentoRestringidoSerializer(serializers.ModelSerializer):
    """
    Búsqueda entre iglesias: lo único que ve un usuario sobre una partida de una capilla
    fuera de su jurisdicción. Sirve para localizar el registro (nombres, libro, página,
    partida, fechas e iglesia), no para leer el acta.
    """
    partida_id = serializers.UUIDField(source='id', read_only=True)
    tipo_sacramento = serializers.SerializerMethodField()
    numero_libro = serializers.ReadOnlyField(source='libro.numero_libro')
    capilla_nombre = serializers.ReadOnlyField(source='libro.capilla.nombre')
    titular_principal = serializers.SerializerMethodField()
    titular_secundario = serializers.SerializerMethodField()
    titular_fecha_nacimiento = serializers.SerializerMethodField()
    titular_secundario_fecha_nacimiento = serializers.SerializerMethodField()
    acceso_restringido = serializers.SerializerMethodField()

    class Meta:
        model = PartidaBaseModel
        fields = [
            'id',
            'partida_id',
            'tipo_sacramento',
            'numero_libro',
            'numero_folio',
            'numero_partida',
            'fecha_sacramento',
            'titular_principal',
            'titular_secundario',
            'titular_fecha_nacimiento',
            'titular_secundario_fecha_nacimiento',
            'capilla_nombre',
            'acceso_restringido',
        ]

    def get_acceso_restringido(self, obj):
        return True

    def get_titular_principal(self, obj):
        titular = _titular(obj)
        return str(titular) if titular else 'SIN TITULAR REGISTRADO'

    def get_titular_secundario(self, obj):
        if hasattr(obj, 'matrimonio') and obj.matrimonio and obj.matrimonio.novia:
            return str(obj.matrimonio.novia)
        return None

    def get_tipo_sacramento(self, obj):
        if obj.libro:
            return obj.libro.tipo_sacramento
        return 'DESCONOCIDO'

    def get_titular_fecha_nacimiento(self, obj):
        titular = _titular(obj)
        return _fecha(titular.fecha_nacimiento) if titular else None

    def get_titular_secundario_fecha_nacimiento(self, obj):
        if hasattr(obj, 'matrimonio') and obj.matrimonio and obj.matrimonio.novia:
            return _fecha(obj.matrimonio.novia.fecha_nacimiento)
        return None


class BusquedaSacramentoListSerializer(BusquedaSacramentoRestringidoSerializer):
    """
    Datos completos solo para partidas de la jurisdicción del usuario. La vista pasa en el
    contexto `capillas_jurisdiccion` (None = sin restricción); si falta, se asume la vista
    restringida para no filtrar datos por descuido.
    """
    capilla_id = serializers.ReadOnlyField(source='libro.capilla.id')
    sacerdote_nombre = serializers.SerializerMethodField()
    titular_ci = serializers.SerializerMethodField()

    class Meta:
        model = PartidaBaseModel
        fields = [
            'id',
            'partida_id',
            'tipo_sacramento',
            'numero_libro',
            'numero_folio',
            'numero_partida',
            'fecha_sacramento',
            'capilla_nombre',
            'capilla_id',
            'sacerdote_nombre',
            'titular_principal',
            'titular_ci',
            'titular_secundario',
            'titular_fecha_nacimiento',
            'titular_secundario_fecha_nacimiento',
            'estado_partida',
            'observaciones',
            'acceso_restringido',
        ]

    def _en_jurisdiccion(self, obj):
        if 'capillas_jurisdiccion' not in self.context:
            return False
        ids = self.context['capillas_jurisdiccion']
        return ids is None or str(obj.libro.capilla_id) in ids

    def to_representation(self, obj):
        if not self._en_jurisdiccion(obj):
            return BusquedaSacramentoRestringidoSerializer(obj, context=self.context).data
        return super().to_representation(obj)

    def get_acceso_restringido(self, obj):
        return False

    def get_sacerdote_nombre(self, obj):
        return str(obj.sacerdote_celebrante) if obj.sacerdote_celebrante else None

    def get_titular_ci(self, obj):
        titular = _titular(obj)
        return titular.ci if titular else None


class BusquedaSacramentoDetalleSerializer(BusquedaSacramentoListSerializer):
    detalles_adicionales = serializers.SerializerMethodField()

    class Meta(BusquedaSacramentoListSerializer.Meta):
        fields = BusquedaSacramentoListSerializer.Meta.fields + ['detalles_adicionales']

    def get_detalles_adicionales(self, obj):
        if hasattr(obj, 'bautismo') and obj.bautismo:
            b = obj.bautismo
            return {
                'padre': str(b.padre) if b.padre else None,
                'madre': str(b.madre) if b.madre else None,
                'padrino': str(b.padrino) if b.padrino else None,
                'madrina': str(b.madrina) if b.madrina else None,
                'hijo_legitimo': b.hijo_legitimo,
            }
        if hasattr(obj, 'matrimonio') and obj.matrimonio:
            m = obj.matrimonio
            return {
                'novia_ci': m.novia.ci if m.novia else None,
                'padrino': str(m.padrino) if m.padrino else None,
                'madrina': str(m.madrina) if m.madrina else None,
                'testigo_1': str(m.testigo_1) if m.testigo_1 else None,
                'testigo_2': str(m.testigo_2) if m.testigo_2 else None,
                'reg_civil_oficialia': m.reg_civil_oficialia,
                'reg_civil_libro': m.reg_civil_libro,
                'reg_civil_partida': m.reg_civil_partida,
                'reg_civil_fecha': str(m.reg_civil_fecha) if m.reg_civil_fecha else None,
            }
        return {}


# Alias for backwards compatibility
BusquedaSacramentoSerializer = BusquedaSacramentoListSerializer


class PersonaNombreLecturaSerializer(serializers.ModelSerializer):
    class Meta:
        model = PersonaModel
        fields = ['id', 'nombres', 'apellido_paterno', 'apellido_materno']


class PartidaBautismoSerializer(serializers.ModelSerializer):
    partida_detalle = PartidaBaseSerializer(source='partida', read_only=True)
    bautizado_detalle = PersonaSerializer(source='bautizado', read_only=True)
    padre_detalle = PersonaNombreLecturaSerializer(source='padre', read_only=True)
    madre_detalle = PersonaNombreLecturaSerializer(source='madre', read_only=True)
    padrino_detalle = PersonaNombreLecturaSerializer(source='padrino', read_only=True)
    madrina_detalle = PersonaNombreLecturaSerializer(source='madrina', read_only=True)
    padre_nombre = serializers.StringRelatedField(source='padre')
    madre_nombre = serializers.StringRelatedField(source='madre')
    padrino_nombre = serializers.StringRelatedField(source='padrino')
    madrina_nombre = serializers.StringRelatedField(source='madrina')

    class Meta:
        model = PartidaBautismoModel
        fields = '__all__'


class PartidaMatrimonioSerializer(serializers.ModelSerializer):
    partida_detalle = PartidaBaseSerializer(source='partida', read_only=True)
    novio_detalle = PersonaSerializer(source='novio', read_only=True)
    novia_detalle = PersonaSerializer(source='novia', read_only=True)
    padrino_detalle = PersonaNombreLecturaSerializer(source='padrino', read_only=True)
    madrina_detalle = PersonaNombreLecturaSerializer(source='madrina', read_only=True)
    testigo_1_detalle = PersonaNombreLecturaSerializer(source='testigo_1', read_only=True)
    testigo_2_detalle = PersonaNombreLecturaSerializer(source='testigo_2', read_only=True)

    class Meta:
        model = PartidaMatrimonioModel
        fields = '__all__'


class NotaMarginalSerializer(serializers.ModelSerializer):
    autorizado_por_nombre = serializers.SerializerMethodField()
    bautizado_nombre = serializers.SerializerMethodField()
    ubicacion = serializers.SerializerMethodField()

    class Meta:
        model = NotaMarginalModel
        fields = '__all__'

    def get_bautizado_nombre(self, obj):
        b = obj.partida_bautismo
        return str(b.bautizado) if b else None

    def get_ubicacion(self, obj):
        b = obj.partida_bautismo
        if not b:
            return None
        p = b.partida
        return f"LIBRO {p.libro.numero_libro} / FOLIO {p.numero_folio} / PARTIDA {p.numero_partida}"

    def get_autorizado_por_nombre(self, obj):
        return str(obj.autorizado_por) if obj.autorizado_por else None


class AuditoriaPartidaSerializer(serializers.ModelSerializer):
    usuario_username = serializers.ReadOnlyField(source='usuario.username')
    tipo_sacramento = serializers.ReadOnlyField(source='partida.libro.tipo_sacramento')
    ubicacion = serializers.SerializerMethodField()

    def get_ubicacion(self, obj):
        p = obj.partida
        return f'{p.libro.capilla.nombre} · LIBRO {p.libro.numero_libro} · FOLIO {p.numero_folio} · PARTIDA {p.numero_partida}'

    class Meta:
        model = AuditoriaPartidaModel
        fields = '__all__'


# --- Entrada de escritura de bautismos (validación HTTP; la lógica vive en los casos de uso) ---

def _texto(max_length, requerido=False):
    if requerido:
        return serializers.CharField(max_length=max_length)
    return serializers.CharField(max_length=max_length, required=False, allow_blank=True, allow_null=True)


class PersonaNombreSerializer(serializers.Serializer):
    """Padres y padrinos: se registran solo con nombre (datos incompletos permitidos)."""
    nombres = _texto(100, requerido=True)
    apellido_paterno = _texto(100)
    apellido_materno = _texto(100)


class BautizadoSerializer(PersonaNombreSerializer):
    """El bautizado exige apellido paterno y sexo; el CI es opcional."""
    apellido_paterno = _texto(100, requerido=True)
    ci = _texto(20)
    sexo = serializers.ChoiceField(choices=['M', 'F'])
    fecha_nacimiento = serializers.DateField(required=False, allow_null=True)
    lugar_nacimiento = _texto(150)
    reg_civil_oficialia = _texto(50)
    reg_civil_libro = _texto(50)
    reg_civil_partida = _texto(50)


class SacerdoteRefSerializer(serializers.Serializer):
    """Sacerdote existente (id) o nuevo explícito: evita duplicar al mismo sacerdote en cada partida."""
    id = serializers.UUIDField(required=False)
    nueva = PersonaNombreSerializer(required=False)

    def validate(self, attrs):
        if bool(attrs.get('id')) == bool(attrs.get('nueva')):
            raise serializers.ValidationError("Indique 'id' de un sacerdote existente o 'nueva' con su nombre, no ambos.")
        return attrs


class BautismoEscrituraSerializer(serializers.Serializer):
    libro = serializers.UUIDField()
    numero_folio = serializers.CharField(max_length=50)
    numero_partida = serializers.CharField(max_length=50)
    fecha_sacramento = serializers.DateField()
    sacerdote_celebrante = SacerdoteRefSerializer(required=False, allow_null=True)
    sacerdote_certificador = SacerdoteRefSerializer(required=False, allow_null=True)
    observaciones = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    nota_interna = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    hijo_legitimo = serializers.BooleanField(required=False, default=True)
    bautizado = BautizadoSerializer()
    padre = PersonaNombreSerializer(required=False, allow_null=True)
    madre = PersonaNombreSerializer(required=False, allow_null=True)
    padrino = PersonaNombreSerializer(required=False, allow_null=True)
    madrina = PersonaNombreSerializer(required=False, allow_null=True)


class ContrayenteSerializer(PersonaNombreSerializer):
    """Novio y novia: fecha de nacimiento obligatoria; el CI es opcional."""
    apellido_paterno = _texto(100, requerido=True)
    ci = _texto(20)
    fecha_nacimiento = serializers.DateField()
    lugar_nacimiento = _texto(150)


class MatrimonioEscrituraSerializer(serializers.Serializer):
    libro = serializers.UUIDField()
    numero_folio = serializers.CharField(max_length=50)
    numero_partida = serializers.CharField(max_length=50)
    fecha_sacramento = serializers.DateField()
    sacerdote_celebrante = SacerdoteRefSerializer(required=False, allow_null=True)
    sacerdote_certificador = SacerdoteRefSerializer(required=False, allow_null=True)
    observaciones = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    nota_interna = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    novio = ContrayenteSerializer()
    novia = ContrayenteSerializer()
    padrino = PersonaNombreSerializer(required=False, allow_null=True)
    madrina = PersonaNombreSerializer(required=False, allow_null=True)
    testigo_1 = PersonaNombreSerializer(required=False, allow_null=True)
    testigo_2 = PersonaNombreSerializer(required=False, allow_null=True)
    reg_civil_oficialia = _texto(50)
    reg_civil_libro = _texto(50)
    reg_civil_partida = _texto(50)
    reg_civil_fecha = serializers.DateField(required=False, allow_null=True)
    # Solo al registrar: partidas de bautismo (del sistema) donde anotar el matrimonio
    bautismo_novio = serializers.UUIDField(required=False, allow_null=True)
    bautismo_novia = serializers.UUIDField(required=False, allow_null=True)

    def validate(self, attrs):
        # El sexo de cada contrayente se deduce de su rol
        attrs['novio'] = {**attrs['novio'], 'sexo': 'M'}
        attrs['novia'] = {**attrs['novia'], 'sexo': 'F'}
        return attrs


class NotaMarginalEscrituraSerializer(serializers.Serializer):
    partida_bautismo = serializers.UUIDField()
    tipo_anotacion = serializers.ChoiceField(choices=['MATRIMONIO', 'CONFIRMACION', 'ORDEN_SACERDOTAL',
                                                      'RECTIFICACION', 'NULIDAD'])
    descripcion = serializers.CharField()
    fecha_decreto = serializers.DateField()
    autorizado_por = SacerdoteRefSerializer()


class AnularPartidaSerializer(serializers.Serializer):
    motivo = serializers.CharField()
