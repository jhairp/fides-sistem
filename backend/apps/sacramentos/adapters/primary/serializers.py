from django.apps import apps
from rest_framework import serializers
from apps.authentication.permissions import capillas_en_jurisdiccion
from apps.common.auditoria import MODULO_DE_TABLA, MODULO_PARTIDAS
from apps.sacramentos.models import (
    ParroquiaModel,
    CapillaModel,
    PersonaModel,
    LibroSacramentalModel,
    PartidaBaseModel,
    PartidaBautismoModel,
    PartidaMatrimonioModel,
    PartidaComunionModel,
    PartidaConfirmacionModel,
    PlantillaCertificadoModel,
    ImpresionCertificadoModel,
    PrecioCertificadoModel,
    NotaMarginalModel,
    AuditoriaCambioModel, AuditoriaPartidaModel
)
from apps.sacramentos.domain.plantillas_base import ALINEACIONES, CAMPOS_CERTIFICADO, FUENTES
from apps.sacramentos.domain.tipos_sacramento import MOTIVOS_EDICION
from apps.sacramentos.adapters.secondary.fotos import ids_fotos


class ParroquiaSerializer(serializers.ModelSerializer):
    en_jurisdiccion = serializers.SerializerMethodField(help_text='El usuario trabaja en alguna de sus capillas')

    class Meta:
        model = ParroquiaModel
        fields = '__all__'

    def get_en_jurisdiccion(self, obj):
        request = self.context.get('request')
        if not request:
            return False
        ids = capillas_en_jurisdiccion(request.user)
        return ids is None or obj.capillas.filter(id__in=ids).exists()


class CapillaSerializer(serializers.ModelSerializer):
    parroquia_nombre = serializers.ReadOnlyField(source='parroquia.nombre')
    # Qué le falta para aparecer en el calendario público de feligreses ([] = visible)
    faltantes_calendario = serializers.SerializerMethodField()
    # Ids de sus fotos activas; cada una se ve en /api/sacramentos/fotos-capilla/{id}/
    fotos = serializers.SerializerMethodField()

    def get_fotos(self, obj):
        return ids_fotos(obj)

    def get_faltantes_calendario(self, obj):
        from apps.liturgia.adapters.secondary.repositories import faltantes_de
        return faltantes_de(obj)

    class Meta:
        model = CapillaModel
        fields = '__all__'
        # Las plantillas se asignan desde el módulo de plantillas
        read_only_fields = ['plantilla_bautismo', 'plantilla_matrimonio', 'plantilla_comunion', 'plantilla_confirmacion']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance is None and 'parroquia' in self.fields:
            self.fields['parroquia'].required = True  # al crear por el formulario siempre lleva parroquia
            self.fields['parroquia'].allow_null = False

    def validate(self, attrs):
        # Solo las capillas registradas con el nombre desde una partida pueden quedar sin parroquia
        parroquia = attrs.get('parroquia', getattr(self.instance, 'parroquia', None))
        if not parroquia and not getattr(self.instance, 'registro_minimo', False):
            raise serializers.ValidationError({'parroquia': 'Seleccione la parroquia de la capilla.'})
        if parroquia and getattr(self.instance, 'registro_minimo', False):
            attrs['registro_minimo'] = False  # al completar sus datos deja de ser registro mínimo
        return attrs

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
    # Lugares sin partida; solo si la vista los contó (?ocupacion=true), si no null
    lugares_vacios = serializers.SerializerMethodField()

    class Meta:
        model = LibroSacramentalModel
        fields = '__all__'
        validators = []  # el duplicado se valida abajo con un mensaje claro

    def get_lugares_vacios(self, libro):
        ocupados = self.context.get('lugares_ocupados')
        if ocupados is None:
            return None
        return libro.paginas * libro.partidas_por_pagina - ocupados.get(libro.pk, 0)

    def validate(self, attrs):
        capilla = attrs.get('capilla') or getattr(self.instance, 'capilla', None)
        tipo = attrs.get('tipo_sacramento') or getattr(self.instance, 'tipo_sacramento', None)
        numero = (attrs.get('numero_libro') or getattr(self.instance, 'numero_libro', '') or '').strip().upper()
        if 'numero_libro' in attrs:
            attrs['numero_libro'] = numero
        qs = LibroSacramentalModel.objects.filter(capilla=capilla, tipo_sacramento=tipo, numero_libro__iexact=numero)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError({'numero_libro': f'Ya existe el libro {numero} de este sacramento en la capilla.'})
        return attrs


class CapillaOpcionSerializer(serializers.ModelSerializer):
    """Lugar de bautismo: cualquier capilla (también de otras parroquias), solo id y nombre."""
    class Meta:
        model = CapillaModel
        fields = ['id', 'nombre', 'registro_minimo']


class CapillaRapidaSerializer(serializers.Serializer):
    nombre = serializers.CharField(max_length=150)

    def validate_nombre(self, valor):
        valor = ' '.join(valor.split()).upper()
        if not valor:
            raise serializers.ValidationError('Escriba el nombre de la capilla o parroquia.')
        return valor


def validar_elementos(elementos):
    """Normaliza los elementos del lienzo (ver domain/plantillas_base.py) y rechaza los inválidos."""
    if not isinstance(elementos, list):
        raise serializers.ValidationError('Los elementos deben ser una lista.')
    if len(elementos) > 300:
        raise serializers.ValidationError('La plantilla tiene demasiados elementos.')
    limpios = []
    for i, e in enumerate(elementos, start=1):
        if not isinstance(e, dict) or e.get('tipo') not in ('texto', 'campo', 'linea'):
            raise serializers.ValidationError(f'Elemento {i}: tipo inválido.')
        try:
            x, y = float(e.get('x', 0)), float(e.get('y', 0))
            ancho = float(e.get('ancho') or 0)
            tamano = float(e.get('tamano') or 11)
            grosor = float(e.get('grosor') or 0.5)
        except (TypeError, ValueError):
            raise serializers.ValidationError(f'Elemento {i}: posición o tamaño inválidos.')
        if not (-20 <= x <= 230 and -20 <= y <= 317 and 0 <= ancho <= 230 and 4 <= tamano <= 72 and 0 < grosor <= 5):
            raise serializers.ValidationError(f'Elemento {i}: está fuera de la hoja o tiene un tamaño inválido.')
        limpio = {'id': str(e.get('id') or f'e{i}')[:20], 'tipo': e['tipo'], 'x': round(x, 1), 'y': round(y, 1),
                  'ancho': round(ancho, 1), 'imprimir': e.get('imprimir', True) is not False}
        if e['tipo'] == 'linea':
            limpio.update(grosor=round(grosor, 2), punteada=bool(e.get('punteada')))
        else:
            limpio.update(
                tamano=round(tamano, 1), fuente=e.get('fuente') if e.get('fuente') in FUENTES else 'Helvetica',
                negrita=bool(e.get('negrita')), cursiva=bool(e.get('cursiva')),
                alineacion=e.get('alineacion') if e.get('alineacion') in ALINEACIONES else 'izquierda',
            )
            if e['tipo'] == 'texto':
                limpio['texto'] = str(e.get('texto') or '')[:2000]
            else:
                limpio.update(campo=str(e.get('campo') or '')[:60], etiqueta=str(e.get('etiqueta') or '')[:200],
                              etiqueta_negrita=e.get('etiqueta_negrita', True) is not False,
                              ajustar=bool(e.get('ajustar')), crece=bool(e.get('crece')))
        limpios.append(limpio)
    return limpios


def _validar_campos_de_tipo(elementos, tipo):
    claves = {c for c, _ in CAMPOS_CERTIFICADO.get(tipo, [])}
    malos = sorted({e['campo'] for e in elementos if e['tipo'] == 'campo' and e['campo'] not in claves})
    if malos:
        raise serializers.ValidationError({'elementos': f'Campos que no existen para este sacramento: {", ".join(malos)}.'})


class PlantillaCertificadoSerializer(serializers.ModelSerializer):
    """`capillas`: las que usan la plantilla (en la base, las que no tienen una propia). `capillas_ids`: al guardar."""
    capillas = serializers.SerializerMethodField()
    capillas_ids = serializers.ListField(child=serializers.UUIDField(), write_only=True, required=False)

    class Meta:
        model = PlantillaCertificadoModel
        fields = ['id', 'nombre', 'descripcion', 'tipo_sacramento', 'es_base', 'elementos', 'presbitero_suscrito',
                  'estado', 'capillas', 'capillas_ids', 'created_at', 'updated_at']
        read_only_fields = ['es_base']

    def validate_elementos(self, valor):
        return validar_elementos(valor)

    def validate(self, attrs):
        tipo = attrs.get('tipo_sacramento') or getattr(self.instance, 'tipo_sacramento', 'BAUTISMO')
        if self.instance and 'tipo_sacramento' in attrs and attrs['tipo_sacramento'] != self.instance.tipo_sacramento:
            raise serializers.ValidationError({'tipo_sacramento': 'El sacramento de una plantilla no se cambia.'})
        _validar_campos_de_tipo(attrs.get('elementos', getattr(self.instance, 'elementos', [])), tipo)
        if attrs.get('capillas_ids') and (attrs.get('estado') or getattr(self.instance, 'estado', 'ACTIVA')) != 'ACTIVA':
            raise serializers.ValidationError({'capillas_ids': 'Una plantilla inactiva no se asigna a capillas.'})
        return attrs

    def create(self, validated_data):
        validated_data.pop('capillas_ids', None)
        return super().create(validated_data)

    def update(self, instance, validated_data):
        validated_data.pop('capillas_ids', None)
        return super().update(instance, validated_data)

    def get_capillas(self, obj):
        from apps.sacramentos.adapters.primary.certificados import CAMPO_CAPILLA
        campo = CAMPO_CAPILLA[obj.tipo_sacramento]
        if obj.es_base:
            qs = CapillaModel.objects.filter(**{f'{campo}__isnull': True}, estado='ACTIVA', registro_minimo=False)
        else:
            qs = getattr(obj, f'capillas_{obj.tipo_sacramento.lower()}').all()
        return [{'id': str(c.id), 'nombre': c.nombre} for c in sorted(qs, key=lambda c: c.nombre)]


class PlantillaBorradorSerializer(serializers.Serializer):
    tipo_sacramento = serializers.ChoiceField(choices=[t for t, _ in PlantillaCertificadoModel.TIPOS])
    elementos = serializers.JSONField()
    presbitero_suscrito = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    guias = serializers.BooleanField(required=False, default=False)

    def validate(self, attrs):
        attrs['elementos'] = validar_elementos(attrs['elementos'])
        _validar_campos_de_tipo(attrs['elementos'], attrs['tipo_sacramento'])
        return attrs


class ImpresionCertificadoSerializer(serializers.ModelSerializer):
    usuario_username = serializers.ReadOnlyField(source='usuario.username')
    plantilla_nombre = serializers.ReadOnlyField(source='plantilla.nombre')

    class Meta:
        model = ImpresionCertificadoModel
        fields = ['id', 'partida', 'numero_papel', 'numero_recibo', 'monto', 'plantilla', 'plantilla_nombre',
                  'usuario_username', 'created_at']


class RegistrarImpresionSerializer(serializers.Serializer):
    numero_papel = serializers.CharField(max_length=30)
    numero_recibo = serializers.CharField(max_length=30, required=False, allow_blank=True, default='')

    def validate_numero_recibo(self, valor):
        return ''.join((valor or '').split()).upper()

    def validate_numero_papel(self, valor):
        valor = ''.join(valor.split()).upper()
        if not valor:
            raise serializers.ValidationError('Indique el número del papel membretado.')
        if ImpresionCertificadoModel.objects.filter(numero_papel__iexact=valor).exists():
            raise serializers.ValidationError(f'El papel membretado Nº {valor} ya fue registrado en otra impresión.')
        return valor


class PrecioCertificadoSerializer(serializers.ModelSerializer):
    capilla_nombre = serializers.ReadOnlyField(source='capilla.nombre')
    cuenta_codigo = serializers.ReadOnlyField(source='cuenta_contable.codigo')
    cuenta_nombre = serializers.ReadOnlyField(source='cuenta_contable.nombre')

    class Meta:
        model = PrecioCertificadoModel
        fields = ['id', 'capilla', 'capilla_nombre', 'tipo_sacramento', 'precio', 'cuenta_contable', 'cuenta_codigo',
                  'cuenta_nombre', 'estado', 'created_at', 'updated_at']
        read_only_fields = ['created_at', 'updated_at']
        validators = []  # el duplicado capilla + sacramento se responde con un mensaje propio en validate()

    def validate_precio(self, valor):
        if valor < 0:
            raise serializers.ValidationError('El precio no puede ser negativo.')
        return valor

    def validate_cuenta_contable(self, cuenta):
        if cuenta and (cuenta.tipo != 'INGRESO' or cuenta.estado != 'ACTIVA'):
            raise serializers.ValidationError('Elija una cuenta de ingreso activa.')
        return cuenta

    def validate(self, attrs):
        if self.instance:
            # La capilla y el sacramento no cambian: se crea otro precio
            for campo in ('capilla', 'tipo_sacramento'):
                if campo in attrs and attrs[campo] != getattr(self.instance, campo):
                    raise serializers.ValidationError({campo: ['No se puede cambiar; registre otro precio.']})
            return attrs
        dup = PrecioCertificadoModel.objects.filter(capilla=attrs.get('capilla'), tipo_sacramento=attrs.get('tipo_sacramento'))
        if dup.exists():
            raise serializers.ValidationError({'tipo_sacramento': ['Esta capilla ya tiene precio para ese certificado; edítelo.']})
        return attrs


class PartidaBaseSerializer(serializers.ModelSerializer):
    sacerdote_nombre = serializers.SerializerMethodField()
    sacerdote_certificador_nombre = serializers.StringRelatedField(source='sacerdote_certificador')
    libro_numero = serializers.ReadOnlyField(source='libro.numero_libro')
    tipo_sacramento = serializers.ReadOnlyField(source='libro.tipo_sacramento')
    capilla = serializers.ReadOnlyField(source='libro.capilla_id')
    capilla_nombre = serializers.ReadOnlyField(source='libro.capilla.nombre')

    class Meta:
        model = PartidaBaseModel
        fields = '__all__'

    def get_sacerdote_nombre(self, obj):
        return str(obj.sacerdote_celebrante) if obj.sacerdote_celebrante else None


# Relación de detalle -> campo del titular, por tipo de partida
TITULARES = (('bautismo', 'bautizado'), ('matrimonio', 'novio'), ('comunion', 'comulgante'),
             ('confirmacion', 'confirmado'))


def _detalle(obj, relacion):
    try:
        return getattr(obj, relacion)
    except Exception:  # RelatedObjectDoesNotExist
        return None


def _titular(obj):
    for relacion, campo in TITULARES:
        detalle = _detalle(obj, relacion)
        if detalle and getattr(detalle, campo, None):
            return getattr(detalle, campo)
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
        for relacion in ('comunion', 'confirmacion'):
            d = _detalle(obj, relacion)
            if d:
                return {
                    'padre': str(d.padre) if d.padre else None,
                    'madre': str(d.madre) if d.madre else None,
                    'padrino': str(d.padrino) if d.padrino else None,
                    'madrina': str(d.madrina) if d.madrina else None,
                    'parroquia_bautismo': d.capilla_bautismo.nombre if d.capilla_bautismo else None,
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
    padre_novio_detalle = PersonaNombreLecturaSerializer(source='padre_novio', read_only=True)
    madre_novio_detalle = PersonaNombreLecturaSerializer(source='madre_novio', read_only=True)
    padre_novia_detalle = PersonaNombreLecturaSerializer(source='padre_novia', read_only=True)
    madre_novia_detalle = PersonaNombreLecturaSerializer(source='madre_novia', read_only=True)
    capilla_bautismo_novio_nombre = serializers.ReadOnlyField(source='capilla_bautismo_novio.nombre')
    capilla_bautismo_novia_nombre = serializers.ReadOnlyField(source='capilla_bautismo_novia.nombre')
    padrino_detalle = PersonaNombreLecturaSerializer(source='padrino', read_only=True)
    madrina_detalle = PersonaNombreLecturaSerializer(source='madrina', read_only=True)
    testigo_1_detalle = PersonaNombreLecturaSerializer(source='testigo_1', read_only=True)
    testigo_2_detalle = PersonaNombreLecturaSerializer(source='testigo_2', read_only=True)

    class Meta:
        model = PartidaMatrimonioModel
        fields = '__all__'


class _PartidaSimpleSerializer(serializers.ModelSerializer):
    """Primera comunión y confirmación: titular (en la subclase), padres, padrinos y parroquia de bautismo."""
    partida_detalle = PartidaBaseSerializer(source='partida', read_only=True)
    padre_detalle = PersonaNombreLecturaSerializer(source='padre', read_only=True)
    madre_detalle = PersonaNombreLecturaSerializer(source='madre', read_only=True)
    padrino_detalle = PersonaNombreLecturaSerializer(source='padrino', read_only=True)
    madrina_detalle = PersonaNombreLecturaSerializer(source='madrina', read_only=True)
    capilla_bautismo_nombre = serializers.ReadOnlyField(source='capilla_bautismo.nombre')


class PartidaComunionSerializer(_PartidaSimpleSerializer):
    comulgante_detalle = PersonaSerializer(source='comulgante', read_only=True)

    class Meta:
        model = PartidaComunionModel
        fields = '__all__'


class PartidaConfirmacionSerializer(_PartidaSimpleSerializer):
    confirmado_detalle = PersonaSerializer(source='confirmado', read_only=True)

    class Meta:
        model = PartidaConfirmacionModel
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

    modulo = serializers.ReadOnlyField(default=MODULO_PARTIDAS)
    elemento = serializers.SerializerMethodField()

    def get_elemento(self, obj):
        return f'PARTIDA DE {obj.partida.libro.get_tipo_sacramento_display()}'.upper()

    class Meta:
        model = AuditoriaPartidaModel
        fields = '__all__'


class AuditoriaCambioSerializer(serializers.ModelSerializer):
    """Mismas claves que AuditoriaPartidaSerializer: la vista muestra las dos en una sola lista."""
    usuario_username = serializers.SerializerMethodField()
    modulo = serializers.SerializerMethodField()
    elemento = serializers.SerializerMethodField()
    ubicacion = serializers.SerializerMethodField()
    motivo_justificacion = serializers.SerializerMethodField()
    tipo_sacramento = serializers.ReadOnlyField(default=None)

    def get_usuario_username(self, obj):
        return obj.usuario.username if obj.usuario else 'REGISTRO PÚBLICO'

    def get_modulo(self, obj):
        return MODULO_DE_TABLA.get(obj.tabla, obj.tabla.upper())

    def get_elemento(self, obj):
        return next((m._meta.verbose_name.upper() for m in apps.get_models() if m._meta.db_table == obj.tabla), obj.tabla.upper())

    def get_ubicacion(self, obj):
        if obj.capilla and obj.capilla.nombre not in obj.registro:
            return f'{obj.capilla.nombre} · {obj.registro}'
        return obj.registro

    def get_motivo_justificacion(self, obj):
        return (obj.datos_nuevos or {}).get('motivo_anulacion')

    class Meta:
        model = AuditoriaCambioModel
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


class MotivoEdicionSerializer(serializers.Serializer):
    """Obligatorio al editar (lo exige el caso de uso): por qué se cambia la partida."""
    tipo = serializers.ChoiceField(choices=list(MOTIVOS_EDICION))
    detalle = serializers.CharField()


class _PartidaEscrituraSerializer(serializers.Serializer):
    motivo_edicion = MotivoEdicionSerializer(required=False, allow_null=True)


class BautismoEscrituraSerializer(_PartidaEscrituraSerializer):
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


class MatrimonioEscrituraSerializer(_PartidaEscrituraSerializer):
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
    reg_civil_lugar = _texto(150)
    padre_novio = PersonaNombreSerializer(required=False, allow_null=True)
    madre_novio = PersonaNombreSerializer(required=False, allow_null=True)
    padre_novia = PersonaNombreSerializer(required=False, allow_null=True)
    madre_novia = PersonaNombreSerializer(required=False, allow_null=True)
    capilla_bautismo_novio = serializers.UUIDField(required=False, allow_null=True)
    capilla_bautismo_novia = serializers.UUIDField(required=False, allow_null=True)
    # Solo al registrar: partidas de bautismo (del sistema) donde anotar el matrimonio
    bautismo_novio = serializers.UUIDField(required=False, allow_null=True)
    bautismo_novia = serializers.UUIDField(required=False, allow_null=True)

    def validate(self, attrs):
        # El sexo de cada contrayente se deduce de su rol
        attrs['novio'] = {**attrs['novio'], 'sexo': 'M'}
        attrs['novia'] = {**attrs['novia'], 'sexo': 'F'}
        return attrs


class TitularSimpleSerializer(PersonaNombreSerializer):
    """Comulgante / confirmado: apellido paterno y sexo obligatorios; el CI es opcional."""
    apellido_paterno = _texto(100, requerido=True)
    ci = _texto(20)
    sexo = serializers.ChoiceField(choices=['M', 'F'])
    fecha_nacimiento = serializers.DateField(required=False, allow_null=True)
    lugar_nacimiento = _texto(150)


class _PartidaSimpleEscrituraSerializer(_PartidaEscrituraSerializer):
    libro = serializers.UUIDField()
    numero_folio = serializers.CharField(max_length=50)
    numero_partida = serializers.CharField(max_length=50)
    fecha_sacramento = serializers.DateField()
    sacerdote_celebrante = SacerdoteRefSerializer(required=False, allow_null=True)
    sacerdote_certificador = SacerdoteRefSerializer(required=False, allow_null=True)
    observaciones = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    nota_interna = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    padre = PersonaNombreSerializer(required=False, allow_null=True)
    madre = PersonaNombreSerializer(required=False, allow_null=True)
    padrino = PersonaNombreSerializer(required=False, allow_null=True)
    madrina = PersonaNombreSerializer(required=False, allow_null=True)
    capilla_bautismo = serializers.UUIDField(required=False, allow_null=True)


class ComunionEscrituraSerializer(_PartidaSimpleEscrituraSerializer):
    comulgante = TitularSimpleSerializer()


class ConfirmacionEscrituraSerializer(_PartidaSimpleEscrituraSerializer):
    confirmado = TitularSimpleSerializer()


class NotaMarginalEscrituraSerializer(serializers.Serializer):
    partida_bautismo = serializers.UUIDField()
    tipo_anotacion = serializers.ChoiceField(choices=['MATRIMONIO', 'CONFIRMACION', 'ORDEN_SACERDOTAL',
                                                      'RECTIFICACION', 'NULIDAD'])
    descripcion = serializers.CharField()
    fecha_decreto = serializers.DateField()
    autorizado_por = SacerdoteRefSerializer()


class AnularPartidaSerializer(serializers.Serializer):
    motivo = serializers.CharField()
