"""
Pista de auditoría de todo el sistema. Cada registro que se crea, edita, da de baja o borra durante una petición
queda en `auditoria_cambios` con su usuario, sin que cada vista tenga que acordarse:

- `save()` y `delete()` se capturan con señales;
- `update()`, `bulk_update()` y `bulk_create()`, que no emiten señales, con `AuditoriaManager`;
- las relaciones de muchos a muchos (rol y capillas de una cuenta, permisos de un rol), con `m2m_changed`.

Las partidas, sus notas y las impresiones de certificados ya se registran con su motivo en `auditoria_partidas`.
Lo que hacen comandos, migraciones e importaciones (sin petición) no se registra.
"""
from contextvars import ContextVar
from datetime import date, datetime, time
from decimal import Decimal

from django.apps import apps
from django.db import models, transaction
from django.db.models.signals import m2m_changed, post_delete, post_save, pre_save
from django.utils import timezone

# Módulo con que se muestra y se filtra cada tabla. Una tabla nueva debe entrar aquí o en SIN_AUDITAR
# (lo exige apps/sacramentos/tests/test_auditoria_sistema.py).
MODULO_DE_TABLA = {
    'parroquias': 'CAPILLAS', 'capillas': 'CAPILLAS', 'fotos_capilla': 'CAPILLAS',
    'personas': 'PERSONAS', 'sacerdotes_parroquia': 'SACERDOTES', 'libros_sacramentales': 'LIBROS',
    'plantillas_certificado': 'CERTIFICADOS', 'precios_certificado': 'CERTIFICADOS',
    'eventos_liturgicos': 'EVENTOS Y RESERVAS', 'reservas_evento': 'EVENTOS Y RESERVAS',
    'pagos_reserva': 'EVENTOS Y RESERVAS', 'intercambios_evento': 'EVENTOS Y RESERVAS',
    'horarios_atencion': 'HORARIOS Y BLOQUEOS', 'horarios_misa': 'HORARIOS Y BLOQUEOS',
    'bloqueos_calendario': 'HORARIOS Y BLOQUEOS',
    'tipos_evento': 'TIPOS DE EVENTO Y PRECIOS', 'tipos_evento_capilla': 'TIPOS DE EVENTO Y PRECIOS',
    'cuentas_contables': 'CONTABILIDAD', 'movimientos_contables': 'CONTABILIDAD', 'cierres_mensuales': 'CONTABILIDAD',
    'usuarios': 'USUARIOS Y ROLES', 'roles': 'USUARIOS Y ROLES',
}
# Los casos de uso ya las registran en auditoria_partidas; desde /admin/ no pasan por ellos y se registran aquí
TABLAS_DE_PARTIDAS = {'partidas_base', 'partidas_bautismo', 'partidas_matrimonio', 'partidas_comunion',
                      'partidas_confirmacion', 'notas_marginales', 'impresiones_certificado'}
MODULO_PARTIDAS = 'PARTIDAS'
MODULO_DE_TABLA.update({t: MODULO_PARTIDAS for t in TABLAS_DE_PARTIDAS})
SIN_AUDITAR = {'auditoria_partidas', 'auditoria_cambios', 'eventos_vistos'}

IGNORADOS = {'created_at', 'updated_at', 'last_login', 'date_joined', 'visto', 'imagen'}
ETIQUETAS = {'password': 'contraseña', 'is_active': 'cuenta_activa', 'groups': 'rol', 'is_staff': 'acceso_administracion',
             'is_superuser': 'superusuario', 'user_permissions': 'permisos'}
# Camino hasta la capilla en las tablas que no la tienen como campo propio
CAMINO_CAPILLA = {
    'capillas': 'pk', 'reservas_evento': 'evento__capilla', 'pagos_reserva': 'reserva__evento__capilla',
    'intercambios_evento': 'evento__capilla', 'partidas_base': 'libro__capilla',
    'notas_marginales': 'partida_bautismo__partida__libro__capilla', 'impresiones_certificado': 'partida__libro__capilla',
    **{t: 'partida__libro__capilla' for t in ('partidas_bautismo', 'partidas_matrimonio', 'partidas_comunion',
                                              'partidas_confirmacion')},
}
DE_BAJA = {'INACTIVO', 'INACTIVA'}
ANULADOS = {'ANULADO', 'ANULADA', 'CANCELADO', 'CANCELADA', 'RETIRADO', 'ARCHIVADO'}

_peticion = ContextVar('auditoria_peticion', default=None)


class AuditoriaMiddleware:
    """Deja la petición a mano para saber quién hace cada cambio. El usuario se lee al registrar: DRF lo pone después."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        request._auditoria = {}  # (tabla, pk) -> fila ya escrita en esta petición
        ficha = _peticion.set(request)
        try:
            return self.get_response(request)
        finally:
            _peticion.reset(ficha)


def _se_audita(modelo):
    peticion, tabla = _peticion.get(), modelo._meta.db_table
    if peticion is None or tabla not in MODULO_DE_TABLA:
        return False
    return tabla not in TABLAS_DE_PARTIDAS or peticion.path.startswith('/admin/')


def _campos(modelo):
    return [f for f in modelo._meta.concrete_fields if not f.primary_key and f.name not in IGNORADOS]


def _fotos(modelo, pks):
    """Valores guardados de cada registro: {pk: {columna: valor}}."""
    columnas = [f.attname for f in _campos(modelo)]
    return {fila.pop('pk'): fila for fila in modelo._base_manager.filter(pk__in=pks).values('pk', *columnas)}


def _foto(modelo, pk):
    return next(iter(_fotos(modelo, [pk]).values()), None)


def _nombre(obj):
    return obj.get_username() if hasattr(obj, 'get_username') else str(getattr(obj, 'name', obj))


def _legible(campo, valor):
    """El valor como lo entiende quien lee la auditoría: nombres en lugar de identificadores."""
    if valor is None or valor == '':
        return None
    if campo.remote_field:
        obj = campo.related_model._base_manager.filter(pk=valor).first()
        return _nombre(obj) if obj else str(valor)
    if isinstance(valor, datetime):
        return timezone.localtime(valor).strftime('%Y-%m-%d %H:%M')
    if isinstance(valor, (date, time)):
        return valor.isoformat()
    return str(valor) if isinstance(valor, Decimal) else valor


def _diferencias(modelo, antes, despues):
    """(anteriores, nuevos) legibles, solo de los campos que cambiaron. antes=None: recién creado."""
    viejos, nuevos = {}, {}
    for campo in _campos(modelo):
        a, d = (antes or {}).get(campo.attname), (despues or {}).get(campo.attname)
        if a == d:
            continue
        clave = ETIQUETAS.get(campo.name, campo.name)
        if campo.name == 'password':  # nunca se guarda, ni cifrada
            if antes and despues:
                viejos[clave], nuevos[clave] = '••••••', 'CAMBIADA'
            continue
        viejos[clave], nuevos[clave] = _legible(campo, a), _legible(campo, d)
    return viejos, nuevos


def _accion(viejos, nuevos):
    estado = nuevos.get('estado') or nuevos.get('estado_partida')
    if estado in ANULADOS:
        return 'ANULACION'
    if estado in DE_BAJA or nuevos.get('cuenta_activa') is False:
        return 'DESACTIVACION'
    if (estado in ('ACTIVO', 'ACTIVA') and viejos.get('estado') in DE_BAJA) or nuevos.get('cuenta_activa') is True:
        return 'ACTIVACION'
    return 'MODIFICACION'


def _registrar(modelo, pk, viejos, nuevos, creado=False, borrado=None):
    """Una sola fila por registro y petición: los guardados sucesivos se suman a la primera."""
    Cambio = apps.get_model('sacramentos', 'AuditoriaCambioModel')
    peticion, tabla = _peticion.get(), modelo._meta.db_table
    clave = (tabla, str(pk))
    # Se busca en la base: si la transacción que la escribió se revirtió, ya no está
    previa = Cambio.objects.filter(pk=peticion._auditoria.get(clave)).first() if clave in peticion._auditoria else None
    if previa and not borrado:
        creado = previa.accion == 'CREACION'
        viejos = {**viejos, **(previa.datos_anteriores or {})}
        nuevos = {**(previa.datos_nuevos or {}), **nuevos}
    if creado:
        viejos, nuevos = None, {c: v for c, v in nuevos.items() if v not in (None, '', [])}
    elif borrado:
        viejos, nuevos = {c: v for c, v in viejos.items() if v not in (None, '', [])}, None
    else:
        distintos = [c for c in nuevos if viejos.get(c) != nuevos[c]]
        viejos, nuevos = {c: viejos.get(c) for c in distintos}, {c: nuevos[c] for c in distintos}
        if not distintos:
            if previa:
                previa.delete()
            return

    obj = borrado or modelo._base_manager.get(pk=pk)
    camino = CAMINO_CAPILLA.get(tabla, 'capilla' if any(f.name == 'capilla' for f in modelo._meta.fields) else None)
    capilla = None
    if camino and not (borrado and tabla == 'capillas'):
        capilla = (getattr(obj, 'capilla_id', None)
                   or modelo._base_manager.filter(pk=pk).values_list(camino, flat=True).first())
    usuario = getattr(peticion, 'user', None)
    fila = previa if previa and not borrado else Cambio(tabla=tabla, registro_id=str(pk), ip_origen=peticion.META.get('REMOTE_ADDR'))
    fila.registro = _nombre(obj)[:250]
    fila.capilla_id = capilla
    fila.usuario_id = usuario.pk if usuario and usuario.is_authenticated else None
    fila.accion = 'CREACION' if creado else 'ELIMINACION' if borrado else _accion(viejos, nuevos)
    fila.datos_anteriores, fila.datos_nuevos = viejos, nuevos
    fila.save()
    peticion._auditoria[clave] = fila.pk


class AuditoriaQuerySet(models.QuerySet):
    def update(self, **valores):
        if not _se_audita(self.model):
            return super().update(**valores)
        with transaction.atomic(using=self.db):
            antes = _fotos(self.model, list(self.values_list('pk', flat=True)))
            n = super().update(**valores)
            for pk, despues in _fotos(self.model, list(antes)).items():
                _registrar(self.model, pk, *_diferencias(self.model, antes[pk], despues))
        return n
    update.alters_data = True

    def bulk_create(self, objs, *args, **kwargs):
        if not _se_audita(self.model):
            return super().bulk_create(objs, *args, **kwargs)
        with transaction.atomic(using=self.db):
            creados = super().bulk_create(objs, *args, **kwargs)
            # Con ignore_conflicts, los que ya existían no están en la base con esta clave y no se registran
            for pk, despues in _fotos(self.model, [o.pk for o in creados if o.pk]).items():
                _registrar(self.model, pk, *_diferencias(self.model, None, despues), creado=True)
        return creados
    bulk_create.alters_data = True


AuditoriaManager = models.Manager.from_queryset(AuditoriaQuerySet)


def _antes_de_guardar(sender, instance, **kwargs):
    if _se_audita(sender):
        instance._auditoria_antes = _foto(sender, instance.pk) if instance.pk else None


def _al_guardar(sender, instance, **kwargs):
    if _se_audita(sender):
        antes = instance.__dict__.pop('_auditoria_antes', None)
        _registrar(sender, instance.pk, *_diferencias(sender, antes, _foto(sender, instance.pk)), creado=antes is None)


def _al_borrar(sender, instance, **kwargs):
    if _se_audita(sender):
        antes = {f.attname: getattr(instance, f.attname) for f in _campos(sender)}
        _registrar(sender, instance.pk, *_diferencias(sender, antes, None), borrado=instance)


def _al_cambiar_relacion(sender, instance, action, reverse, **kwargs):
    # ponytail: solo desde el lado que declara la relación (user.capillas), el único que usa el sistema
    if reverse or not _se_audita(type(instance)):
        return
    campo = next(f for f in instance._meta.many_to_many if f.remote_field.through is sender)
    # order_by obliga a consultar la base aunque la relación esté precargada
    actuales = [_nombre(o) for o in getattr(instance, campo.name).order_by('pk')]
    if action.startswith('pre_'):
        instance._auditoria_relacion = actuales
    else:
        clave = ETIQUETAS.get(campo.name, campo.name)
        _registrar(type(instance), instance.pk, {clave: instance.__dict__.pop('_auditoria_relacion', [])}, {clave: actuales})


def conectar():
    """Desde SacramentosConfig.ready()."""
    for senal, receptor in ((pre_save, _antes_de_guardar), (post_save, _al_guardar), (post_delete, _al_borrar),
                            (m2m_changed, _al_cambiar_relacion)):
        senal.connect(receptor, dispatch_uid=f'auditoria{receptor.__name__}')
