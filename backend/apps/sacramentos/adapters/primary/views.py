import re

from django.db.models import Count, F, Func, IntegerField, Q, Value
from django.db.models.functions import Cast, Coalesce
from rest_framework import viewsets, filters, status
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from apps.common.pagination import SacramentoPagination
from django.db import transaction
from apps.authentication.permissions import (
    CanManageSacramentosPermission, RolRequeridoPermission, ROLES_GOBIERNO, capillas_en_jurisdiccion,
    exigir_roles_de_baja,
)
from apps.sacramentos.domain.exceptions import NoEncontradoError, SacramentoError, SinJurisdiccionError
from apps.sacramentos.domain.tipos_sacramento import BAUTISMO, MATRIMONIO
from apps.sacramentos.factories import (
    get_anular_partida_use_case,
    get_reactivar_partida_use_case,
    get_editar_partida_use_case,
    get_pdf_generator,
    get_registrar_nota_marginal_use_case,
    get_registrar_partida_use_case,
)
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
from .serializers import (
    ParroquiaSerializer,
    CapillaSerializer,
    PersonaSerializer,
    LibroSacramentalSerializer,
    PartidaBaseSerializer,
    PartidaBautismoSerializer,
    PartidaMatrimonioSerializer,
    NotaMarginalSerializer,
    AuditoriaPartidaSerializer,
    BusquedaSacramentoListSerializer,
    BusquedaSacramentoDetalleSerializer,
    BusquedaSacramentoSerializer,
    BautismoEscrituraSerializer,
    MatrimonioEscrituraSerializer,
    NotaMarginalEscrituraSerializer,
    AnularPartidaSerializer,
)


class ParroquiaViewSet(viewsets.ModelViewSet):
    queryset = ParroquiaModel.objects.all().order_by('nombre')
    serializer_class = ParroquiaSerializer
    # Lectura: todos. Editar: SUPERADMIN, ADMINISTRADOR y PARROCO (este solo las parroquias de sus capillas).
    # Crear y dar de baja: SUPERADMIN, ADMINISTRADOR.
    permission_classes = [IsAuthenticated, RolRequeridoPermission]
    roles_escritura = {'SUPERADMIN', 'ADMINISTRADOR', 'PARROCO'}
    roles_por_accion = {'create': {'SUPERADMIN', 'ADMINISTRADOR'}, 'destroy': {'SUPERADMIN', 'ADMINISTRADOR'}}

    def perform_update(self, serializer):
        exigir_roles_de_baja(self.request, self, serializer)
        ids = capillas_en_jurisdiccion(self.request.user)
        if ids is not None and not serializer.instance.capillas.filter(id__in=ids).exists():
            raise PermissionDenied("Solo puede editar la parroquia de sus capillas.")
        serializer.save()
    filter_backends = [filters.SearchFilter]
    search_fields = ['nombre', 'diocesis']

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        instance.estado = 'INACTIVA'
        instance.save()
        return Response(
            {"status": "success", "message": f"Parroquia {instance.nombre} dada de baja lógicamente."},
            status=status.HTTP_200_OK
        )


class CapillaViewSet(viewsets.ModelViewSet):
    serializer_class = CapillaSerializer
    # Lectura: todos (en su jurisdicción). Editar: gobierno (RECTOR solo la suya, vía queryset).
    # Crear y dar de baja: SUPERADMIN, ADMINISTRADOR, PARROCO.
    permission_classes = [IsAuthenticated, RolRequeridoPermission]
    roles_escritura = ROLES_GOBIERNO
    roles_por_accion = {
        'create': {'SUPERADMIN', 'ADMINISTRADOR', 'PARROCO'},
        'destroy': {'SUPERADMIN', 'ADMINISTRADOR', 'PARROCO'},
    }
    filter_backends = [filters.SearchFilter]
    search_fields = ['nombre', 'ciudad']

    def get_queryset(self):
        qs = CapillaModel.objects.all().order_by('nombre')
        user = self.request.user
        
        ids = capillas_en_jurisdiccion(self.request.user)
        if ids is not None:
            qs = qs.filter(id__in=ids)
        return qs

    def paginate_queryset(self, queryset):
        if self.request.query_params.get('all') == 'true':
            return None
        return super().paginate_queryset(queryset)

    def perform_create(self, serializer):
        # Import diferido: liturgia depende de sacramentos (FK a capilla), no al revés en la carga
        from apps.liturgia.adapters.secondary.repositories import ofrecer_tipos_comunes
        user = self.request.user
        ids = capillas_en_jurisdiccion(user)
        # PARROCO: solo en la parroquia de sus capillas; la nueva capilla queda asignada a él
        if ids is not None and not user.capillas.filter(parroquia=serializer.validated_data.get('parroquia')).exists():
            raise PermissionDenied("Solo puede crear capillas en su parroquia.")
        with transaction.atomic():
            capilla = serializer.save()
            ofrecer_tipos_comunes(capilla)
            if ids is not None:
                user.capillas.add(capilla)

    def perform_update(self, serializer):
        exigir_roles_de_baja(self.request, self, serializer)
        serializer.save()

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        instance.estado = 'INACTIVA'
        instance.save()
        return Response(
            {"status": "success", "message": f"Capilla {instance.nombre} dada de baja lógicamente."},
            status=status.HTTP_200_OK
        )


class PersonaViewSet(viewsets.ModelViewSet):
    """
    Fichas de personas. Ver/crear/editar: roles de escritura (role-permissions.md §4).
    DELETE = baja lógica (estado INACTIVO), solo roles de gobierno.
    FELIGRES no lista fichas ajenas (aún no hay vínculo usuario-persona: ve una lista vacía).
    ?tipo_persona=, ?estado=, ?search=.
    """
    serializer_class = PersonaSerializer
    permission_classes = [IsAuthenticated, CanManageSacramentosPermission]
    acciones_restringidas = {'destroy'}
    filter_backends = [filters.SearchFilter]
    search_fields = ['nombres', 'apellido_paterno', 'apellido_materno', 'ci']

    def get_queryset(self):
        user = self.request.user
        if not user.is_superuser and not user.groups.exclude(name='FELIGRES').exists():
            return PersonaModel.objects.none()
        qs = PersonaModel.objects.all().order_by('apellido_paterno', 'apellido_materno', 'nombres', 'id')
        for campo in ('tipo_persona', 'estado'):
            valor = self.request.query_params.get(campo)
            if valor:
                qs = qs.filter(**{campo: valor.upper()})
        return qs

    @action(detail=False, methods=['get'])
    def posibles_duplicados(self, request):
        """
        Personas que podrían ser la misma: mismo CI, o mismos nombres y apellido paterno
        con la misma fecha de nacimiento. Solo avisa; nunca fusiona.
        """
        p = request.query_params
        filtro = Q()
        if p.get('ci', '').strip():
            filtro |= Q(ci__iexact=p['ci'].strip())
        if p.get('nombres', '').strip() and p.get('apellido_paterno', '').strip() and p.get('fecha_nacimiento'):
            filtro |= Q(nombres__iexact=p['nombres'].strip(), apellido_paterno__iexact=p['apellido_paterno'].strip(),
                        fecha_nacimiento=p['fecha_nacimiento'])
        if not filtro:
            return Response([])
        qs = self.get_queryset().filter(filtro)
        if p.get('excluir'):
            qs = qs.exclude(pk=p['excluir'])
        return Response(PersonaSerializer(qs[:10], many=True).data)

    def perform_update(self, serializer):
        # Dar de baja (INACTIVO) es baja lógica: mismos roles que DELETE
        if serializer.validated_data.get('estado') == 'INACTIVO' and serializer.instance.estado != 'INACTIVO':
            permiso = CanManageSacramentosPermission()
            self.action = 'destroy'
            if not permiso.has_permission(self.request, self):
                raise PermissionDenied("Solo párroco, rector o administración pueden dar de baja a una persona.")
        serializer.save()

    def destroy(self, request, *args, **kwargs):
        persona = self.get_object()
        persona.estado = 'INACTIVO'
        persona.save(update_fields=['estado', 'updated_at'])
        return Response(PersonaSerializer(persona).data, status=status.HTTP_200_OK)


class LibroSacramentalViewSet(viewsets.ModelViewSet):
    """
    Crear libros: roles de escritura, solo en capillas de su jurisdicción.
    Editar o archivar: solo roles de gobierno (acciones_restringidas).
    """
    serializer_class = LibroSacramentalSerializer
    permission_classes = [IsAuthenticated, CanManageSacramentosPermission]
    acciones_restringidas = {'update', 'partial_update', 'destroy'}
    filter_backends = [filters.SearchFilter]
    search_fields = ['numero_libro', 'tipo_sacramento']

    def get_queryset(self):
        qs = (LibroSacramentalModel.objects.select_related('capilla')
              .annotate(total_partidas=Count('partidas'))
              .order_by('capilla__nombre', 'tipo_sacramento', 'numero_libro', 'id'))
        ids = capillas_en_jurisdiccion(self.request.user)
        if ids is not None:
            qs = qs.filter(capilla_id__in=ids)
        p = self.request.query_params
        for campo in ('tipo_sacramento', 'estado'):
            if p.get(campo):
                qs = qs.filter(**{campo: p[campo].upper()})
        if p.get('capilla'):
            qs = qs.filter(capilla_id=p['capilla'])
        return qs

    def _verificar_capilla(self, serializer):
        ids = capillas_en_jurisdiccion(self.request.user)
        capilla = serializer.validated_data.get('capilla')
        if ids is not None and capilla and str(capilla.id) not in ids:
            raise PermissionDenied("No tiene jurisdicción sobre la capilla indicada.")

    def perform_create(self, serializer):
        self._verificar_capilla(serializer)
        serializer.save()

    def perform_update(self, serializer):
        self._verificar_capilla(serializer)
        serializer.save()

    def paginate_queryset(self, queryset):
        # ?all=true devuelve la lista completa para selectores (los libros son pocos)
        if self.request.query_params.get('all') == 'true':
            return None
        return super().paginate_queryset(queryset)

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        instance.estado = 'ARCHIVADO'
        instance.save()
        return Response(
            {"status": "success", "message": f"Libro {instance.numero_libro} archivado exitosamente (baja lógica)."},
            status=status.HTTP_200_OK
        )


class PartidaBaseViewSet(viewsets.ReadOnlyModelViewSet):
    """Solo lectura: crear, editar o anular se hace en /bautismos/ y /matrimonios/ (con auditoría)."""
    serializer_class = PartidaBaseSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [filters.SearchFilter]
    search_fields = ['numero_folio', 'numero_partida']

    def get_queryset(self):
        qs = PartidaBaseModel.objects.all().order_by('fecha_sacramento', 'numero_folio', 'numero_partida', 'id')
        ids = capillas_en_jurisdiccion(self.request.user)
        return qs if ids is None else qs.filter(libro__capilla_id__in=ids)


def _numero(campo):
    """Parte numérica inicial de libros/folios/partidas alfanuméricos ("10-BIS" -> 10), para orden natural."""
    return Cast(Func(F(campo), Value(r'^[0-9]+'), function='substring'), IntegerField())


def _de_titular(titulares, campo):
    rutas = [f'{t}__{campo}' for t in titulares]
    return Coalesce(*rutas) if len(rutas) > 1 else F(rutas[0])


def campos_orden(prefijo, titulares):
    """Columnas ordenables de las tablas de partidas: clave de ?orden= -> expresiones de orden."""
    return {
        'tipo': [F(f'{prefijo}libro__tipo_sacramento')],
        'titular': [_de_titular(titulares, c) for c in ('apellido_paterno', 'apellido_materno', 'nombres')],
        'fecha_nacimiento': [_de_titular(titulares, 'fecha_nacimiento')],
        'libro': [_numero(f'{prefijo}libro__numero_libro'), F(f'{prefijo}libro__numero_libro')],
        'folio': [_numero(f'{prefijo}numero_folio'), F(f'{prefijo}numero_folio')],
        'partida': [_numero(f'{prefijo}numero_partida'), F(f'{prefijo}numero_partida')],
        'fecha': [F(f'{prefijo}fecha_sacramento')],
        'sacerdote': [F(f'{prefijo}sacerdote_celebrante__apellido_paterno'), F(f'{prefijo}sacerdote_celebrante__nombres')],
    }


def ordenar(qs, orden, campos):
    """
    ?orden=libro,-folio,partida: varias columnas a la vez, en ese orden de prioridad ('-' = descendente).
    Claves desconocidas se ignoran; sin claves válidas se conserva el orden por defecto.
    """
    expresiones = []
    for clave in filter(None, (c.strip() for c in orden.split(','))):
        desc = clave.startswith('-')
        for expr in campos.get(clave.lstrip('-'), ()):
            expresiones.append(expr.desc(nulls_last=True) if desc else expr.asc(nulls_last=True))
    return qs.order_by(*expresiones, 'pk') if expresiones else qs


def _error_http(exc):
    """Traduce excepciones de dominio a respuestas HTTP (backend-architecture.md §3)."""
    if isinstance(exc, SinJurisdiccionError):
        code = status.HTTP_403_FORBIDDEN
    elif isinstance(exc, NoEncontradoError):
        code = status.HTTP_404_NOT_FOUND
    else:
        code = status.HTTP_400_BAD_REQUEST
    return Response({"detail": str(exc)}, status=code)


class _PartidaSacramentoViewSet(viewsets.ReadOnlyModelViewSet):
    """
    Base de partidas escritas con casos de uso hexagonales. Lectura filtrada por jurisdicción;
    POST crea, PUT/PATCH editan (payload completo), POST {id}/anular/ anula con motivo,
    GET {id}/certificado/ genera el PDF. DELETE responde 405: nunca hay borrado físico.
    Las subclases definen TIPO, modelo, serializers, campos de búsqueda y datos del certificado.
    """
    permission_classes = [IsAuthenticated, CanManageSacramentosPermission]
    acciones_restringidas = {'anular', 'reactivar'}
    TIPO = None
    modelo = None
    escritura_serializer_class = None
    relacionados = ()
    campos_busqueda = ()
    titulares = ()  # persona(s) que la columna 'titular' ordena

    def __init__(self, registrar_factory=get_registrar_partida_use_case,
                 editar_factory=get_editar_partida_use_case,
                 anular_factory=get_anular_partida_use_case, pdf_factory=get_pdf_generator,
                 reactivar_factory=get_reactivar_partida_use_case, **kwargs):
        super().__init__(**kwargs)
        self.pdf_factory = pdf_factory
        self.registrar_factory = registrar_factory
        self.editar_factory = editar_factory
        self.anular_factory = anular_factory
        self.reactivar_factory = reactivar_factory

    def get_queryset(self):
        qs = self.modelo.objects.select_related(
            'partida', 'partida__libro', 'partida__libro__capilla', 'partida__sacerdote_celebrante',
            'partida__sacerdote_certificador', *self.relacionados
        ).order_by('-partida__fecha_sacramento', 'partida__numero_folio', 'partida__numero_partida')
        ids = capillas_en_jurisdiccion(self.request.user)
        if ids is not None:
            qs = qs.filter(partida__libro__capilla_id__in=ids)
        # ?q= busca cada palabra en los nombres/CI de las personas de la partida
        for palabra in self.request.query_params.get('q', '').split():
            filtro = Q()
            for campo in self.campos_busqueda:
                filtro |= Q(**{f'{campo}__icontains': palabra})
            qs = qs.filter(filtro)
        # Mismos filtros que Búsqueda de Sacramentos (nombres, padres, libro/folio/partida, fechas, estado)
        params = self.request.query_params
        if any(params.get(k, '').strip() for k in FILTROS_PARTIDA):
            qs = qs.filter(partida__in=filtrar_partidas(PartidaBaseModel.objects.all(), params).values('id'))
        return ordenar(qs, params.get('orden', ''), campos_orden('partida__', self.titulares))

    def _contexto(self, request):
        return {
            'usuario_id': request.user.pk,
            'capillas_permitidas': capillas_en_jurisdiccion(request.user),
            'ip_origen': request.META.get('REMOTE_ADDR'),
        }

    def _respuesta(self, partida_id, code):
        return Response(self.get_serializer(self.modelo.objects.get(pk=partida_id)).data, status=code)

    def _ejecutar(self, accion):
        try:
            with transaction.atomic():
                return accion(), None
        except SacramentoError as exc:
            return None, _error_http(exc)

    def create(self, request, *args, **kwargs):
        entrada = self.escritura_serializer_class(data=request.data)
        entrada.is_valid(raise_exception=True)
        partida_id, error = self._ejecutar(
            lambda: self.registrar_factory(self.TIPO).execute(entrada.validated_data, **self._contexto(request)))
        return error or self._respuesta(partida_id, status.HTTP_201_CREATED)

    def update(self, request, pk=None, *args, **kwargs):
        entrada = self.escritura_serializer_class(data=request.data)
        entrada.is_valid(raise_exception=True)
        _, error = self._ejecutar(
            lambda: self.editar_factory(self.TIPO).execute(pk, entrada.validated_data, **self._contexto(request)))
        return error or self._respuesta(pk, status.HTTP_200_OK)

    partial_update = update

    @action(detail=True, methods=['post'])
    def anular(self, request, pk=None):
        entrada = AnularPartidaSerializer(data=request.data)
        entrada.is_valid(raise_exception=True)
        _, error = self._ejecutar(
            lambda: self.anular_factory(self.TIPO).execute(pk, entrada.validated_data['motivo'], **self._contexto(request)))
        return error or self._respuesta(pk, status.HTTP_200_OK)

    @action(detail=True, methods=['post'])
    def reactivar(self, request, pk=None):
        entrada = AnularPartidaSerializer(data=request.data)
        entrada.is_valid(raise_exception=True)
        _, error = self._ejecutar(
            lambda: self.reactivar_factory(self.TIPO).execute(pk, entrada.validated_data['motivo'], **self._contexto(request)))
        return error or self._respuesta(pk, status.HTTP_200_OK)

    def datos_certificado(self, detalle):
        raise NotImplementedError

    @action(detail=True, methods=['get'])
    def certificado(self, request, pk=None):
        """PDF del certificado (solo cuerpo, para hoja membretada). ?presbitero=<persona_id> firma."""
        from django.http import HttpResponse

        detalle = self.get_object()  # 404 si está fuera de la jurisdicción
        p = detalle.partida
        presbitero = PersonaModel.objects.filter(pk=request.query_params.get('presbitero') or None).first()
        notas = [p.observaciones] if p.observaciones else []
        notas += [f"{x.tipo_anotacion}: {x.descripcion}"
                  for x in NotaMarginalModel.objects.filter(partida_bautismo__partida=p)]
        datos = {
            'capilla': p.libro.capilla.nombre,
            'ciudad': (p.libro.capilla.ciudad or 'LA PAZ').title(),
            'presbitero': _nombre(presbitero),
            'libro': p.libro.numero_libro,
            'folio': p.numero_folio,
            'partida': p.numero_partida,
            'certificador': _nombre(p.sacerdote_certificador),
            'notas': ' / '.join(notas),
            **self.datos_certificado(detalle),
        }
        pdf = self.pdf_factory().generar_certificado_pdf(datos)
        resp = HttpResponse(pdf, content_type='application/pdf')
        nombre = f'certificado_{self.TIPO.nombre}_{p.libro.numero_libro}_{p.numero_folio}_{p.numero_partida}.pdf'
        resp['Content-Disposition'] = f'inline; filename="{nombre}"'
        return resp

    def destroy(self, request, *args, **kwargs):
        return Response(
            {"detail": "El borrado físico de partidas está prohibido. Use POST /anular/ con un motivo."},
            status=status.HTTP_405_METHOD_NOT_ALLOWED
        )


def _nombre(persona):
    return str(persona) if persona else ''


class PartidaBautismoViewSet(_PartidaSacramentoViewSet):
    TIPO = BAUTISMO
    modelo = PartidaBautismoModel
    serializer_class = PartidaBautismoSerializer
    escritura_serializer_class = BautismoEscrituraSerializer
    relacionados = ('bautizado', 'padre', 'madre', 'padrino', 'madrina')
    titulares = ('bautizado',)
    campos_busqueda = ('bautizado__nombres', 'bautizado__apellido_paterno', 'bautizado__apellido_materno',
                       'bautizado__ci', 'padre__nombres', 'madre__nombres')

    def datos_certificado(self, b):
        from apps.sacramentos.adapters.secondary.certificado_pdf import fecha_larga
        bt = b.bautizado
        return {
            'titulares': [_nombre(bt)],
            'filas': [
                ('Fecha de bautismo:', fecha_larga(b.partida.fecha_sacramento)),
                ('Lugar de nacimiento:', bt.lugar_nacimiento),
                ('Fecha de nacimiento:', fecha_larga(bt.fecha_nacimiento)),
                ('Padre:', _nombre(b.padre)), ('Madre:', _nombre(b.madre)),
                ('Padrino:', _nombre(b.padrino)), ('Madrina:', _nombre(b.madrina)),
            ],
            'rc_oficialia': bt.reg_civil_oficialia, 'rc_libro': bt.reg_civil_libro, 'rc_partida': bt.reg_civil_partida,
        }


class PartidaMatrimonioViewSet(_PartidaSacramentoViewSet):
    TIPO = MATRIMONIO
    modelo = PartidaMatrimonioModel
    serializer_class = PartidaMatrimonioSerializer
    escritura_serializer_class = MatrimonioEscrituraSerializer
    relacionados = ('novio', 'novia', 'padrino', 'madrina', 'testigo_1', 'testigo_2')
    titulares = ('novio',)
    campos_busqueda = ('novio__nombres', 'novio__apellido_paterno', 'novio__apellido_materno', 'novio__ci',
                       'novia__nombres', 'novia__apellido_paterno', 'novia__apellido_materno', 'novia__ci')

    def datos_certificado(self, m):
        from apps.sacramentos.adapters.secondary.certificado_pdf import fecha_larga
        return {
            'titulo': 'CERTIFICADO OFICIAL DE MATRIMONIO',
            'libro_de': 'Matrimonios',
            'frase': 'se halla inscrita la partida matrimonial de:',
            'titulares': [_nombre(m.novio), _nombre(m.novia)],
            'filas': [
                ('Fecha de matrimonio:', fecha_larga(m.partida.fecha_sacramento)),
                ('Celebrante:', _nombre(m.partida.sacerdote_celebrante)),
                ('Padrino:', _nombre(m.padrino)), ('Madrina:', _nombre(m.madrina)),
                ('Testigos:', ' / '.join(filter(None, [_nombre(m.testigo_1), _nombre(m.testigo_2)]))),
            ],
            'rc_oficialia': m.reg_civil_oficialia, 'rc_libro': m.reg_civil_libro, 'rc_partida': m.reg_civil_partida,
            'texto_legal': '',  # Sin texto legal hasta tener el modelo oficial del certificado de matrimonio
        }


class NotaMarginalViewSet(viewsets.ReadOnlyModelViewSet):
    """
    Notas marginales sobre bautismos de la jurisdicción. POST crea vía caso de uso (auditado);
    las notas son inmutables: PUT/PATCH/DELETE responden 405 (corregir = nota RECTIFICACION).
    ?partida_bautismo=<id> filtra por partida; ?q= busca por bautizado o descripción.
    """
    serializer_class = NotaMarginalSerializer
    permission_classes = [IsAuthenticated, CanManageSacramentosPermission]

    def __init__(self, registrar_factory=get_registrar_nota_marginal_use_case, **kwargs):
        super().__init__(**kwargs)
        self.registrar_factory = registrar_factory

    def get_queryset(self):
        qs = NotaMarginalModel.objects.select_related(
            'autorizado_por', 'partida_bautismo__bautizado', 'partida_bautismo__partida__libro'
        ).order_by('-created_at', 'id')
        ids = capillas_en_jurisdiccion(self.request.user)
        if ids is not None:
            qs = qs.filter(partida_bautismo__partida__libro__capilla_id__in=ids)
        if self.request.query_params.get('partida_bautismo'):
            qs = qs.filter(partida_bautismo_id=self.request.query_params['partida_bautismo'])
        for palabra in self.request.query_params.get('q', '').split():
            qs = qs.filter(
                Q(descripcion__icontains=palabra) | Q(partida_bautismo__bautizado__nombres__icontains=palabra)
                | Q(partida_bautismo__bautizado__apellido_paterno__icontains=palabra)
                | Q(partida_bautismo__bautizado__apellido_materno__icontains=palabra)
            )
        return qs

    def create(self, request, *args, **kwargs):
        entrada = NotaMarginalEscrituraSerializer(data=request.data)
        entrada.is_valid(raise_exception=True)
        try:
            with transaction.atomic():
                nota_id = self.registrar_factory().execute(
                    entrada.validated_data,
                    usuario_id=request.user.pk,
                    capillas_permitidas=capillas_en_jurisdiccion(request.user),
                    ip_origen=request.META.get('REMOTE_ADDR'),
                )
        except SacramentoError as exc:
            return _error_http(exc)
        return Response(self.get_serializer(NotaMarginalModel.objects.get(pk=nota_id)).data,
                        status=status.HTTP_201_CREATED)

    def _inmutable(self, *args, **kwargs):
        return Response(
            {"detail": "Editar o borrar notas marginales está estrictamente prohibido. Emita una nota de RECTIFICACION."},
            status=status.HTTP_405_METHOD_NOT_ALLOWED
        )

    update = partial_update = destroy = _inmutable


class AuditoriaPartidaViewSet(viewsets.ReadOnlyModelViewSet):
    """
    Pista de auditoría (solo lectura): SUPERADMIN, ADMINISTRADOR, PARROCO y RECTOR, en su jurisdicción.
    ?accion=, ?search= (usuario, folio o partida).
    """
    serializer_class = AuditoriaPartidaSerializer
    permission_classes = [IsAuthenticated, RolRequeridoPermission]
    roles_lectura = ROLES_GOBIERNO
    filter_backends = [filters.SearchFilter]
    search_fields = ['usuario__username', 'partida__numero_folio', 'partida__numero_partida', 'motivo_justificacion']

    def get_queryset(self):
        qs = AuditoriaPartidaModel.objects.select_related('usuario', 'partida__libro__capilla').order_by('-created_at', 'id')
        ids = capillas_en_jurisdiccion(self.request.user)
        if ids is not None:
            qs = qs.filter(partida__libro__capilla_id__in=ids)
        accion = self.request.query_params.get('accion')
        return qs.filter(accion=accion.upper()) if accion else qs



FILTROS_PARTIDA = (
    'nombres', 'apellido_paterno', 'apellido_materno', 'nombre', 'search', 'padre', 'madre', 'libro', 'folio',
    'partida', 'ubicacion', 'fecha_nac_desde', 'fecha_nac_hasta', 'fecha_desde', 'fecha_hasta', 'capilla_id', 'estado',
)


def filtrar_partidas(qs, params):
    """
    Filtros de Búsqueda de Sacramentos sobre un queryset de PartidaBaseModel: nombres y apellidos
    del titular, padres, libro/folio/partida, tipo, rangos de fechas, capilla y estado.
    También los usan los listados de bautismos y matrimonios.
    """

    def _build_word_pattern(word: str) -> str:
        escaped = re.escape(word)
        vowel_map = {
            'a': '[aáàäAÁÀÄ]', 'A': '[aáàäAÁÀÄ]', 'á': '[aáàäAÁÀÄ]', 'Á': '[aáàäAÁÀÄ]',
            'e': '[eéèëEÉÈË]', 'E': '[eéèëEÉÈË]', 'é': '[eéèëEÉÈË]', 'É': '[eéèëEÉÈË]',
            'i': '[iíìïIÍÌÏ]', 'I': '[iíìïIÍÌÏ]', 'í': '[iíìïIÍÌÏ]', 'Í': '[iíìïIÍÌÏ]',
            'o': '[oóòöOÓÒÖ]', 'O': '[oóòöOÓÒÖ]', 'ó': '[oóòöOÓÒÖ]', 'Ó': '[oóòöOÓÒÖ]',
            'u': '[uúùüUÚÙÜ]', 'U': '[uúùüUÚÙÜ]', 'ú': '[uúùüUÚÙÜ]', 'Ú': '[uúùüUÚÙÜ]',
        }
        chars = [vowel_map.get(ch, ch) for ch in escaped]
        return rf'\y{"".join(chars)}\y'

    def _word_terms_q(field_name: str, text: str) -> Q:
        words = [w.strip() for w in text.strip().split() if w.strip()]
        if not words:
            return Q()
        q = Q()
        for w in words:
            q &= Q(**{f"{field_name}__iregex": _build_word_pattern(w)})
        return q

    # 1. Filtro dividido por NOMBRES, APELLIDO PATERNO y APELLIDO MATERNO del titular
    nombres = params.get('nombres', '').strip()
    apellido_paterno = params.get('apellido_paterno', '').strip()
    apellido_materno = params.get('apellido_materno', '').strip()

    if nombres or apellido_paterno or apellido_materno:
        # Para Bautismo (evaluado sobre bautizado)
        q_baut = Q()
        if nombres:
            q_baut &= _word_terms_q('bautismo__bautizado__nombres', nombres)
        if apellido_paterno:
            q_baut &= _word_terms_q('bautismo__bautizado__apellido_paterno', apellido_paterno)
        if apellido_materno:
            q_baut &= _word_terms_q('bautismo__bautizado__apellido_materno', apellido_materno)

        # Para Matrimonio (evaluado individualmente sobre el novio o sobre la novia)
        q_novio = Q()
        if nombres:
            q_novio &= _word_terms_q('matrimonio__novio__nombres', nombres)
        if apellido_paterno:
            q_novio &= _word_terms_q('matrimonio__novio__apellido_paterno', apellido_paterno)
        if apellido_materno:
            q_novio &= _word_terms_q('matrimonio__novio__apellido_materno', apellido_materno)

        q_novia = Q()
        if nombres:
            q_novia &= _word_terms_q('matrimonio__novia__nombres', nombres)
        if apellido_paterno:
            q_novia &= _word_terms_q('matrimonio__novia__apellido_paterno', apellido_paterno)
        if apellido_materno:
            q_novia &= _word_terms_q('matrimonio__novia__apellido_materno', apellido_materno)

        qs = qs.filter(q_baut | q_novio | q_novia).distinct()
    else:
        # Fallback a búsqueda unificada por nombre si se envía 'nombre' o 'search'
        nombre = params.get('nombre', '').strip() or params.get('search', '').strip()
        if nombre:
            terms = [w.strip() for w in nombre.split() if w.strip()]
            q_nom = Q()
            for term in terms:
                pattern = _build_word_pattern(term)
                q_term = (
                    Q(bautismo__bautizado__nombres__iregex=pattern) |
                    Q(bautismo__bautizado__apellido_paterno__iregex=pattern) |
                    Q(bautismo__bautizado__apellido_materno__iregex=pattern) |
                    Q(matrimonio__novio__nombres__iregex=pattern) |
                    Q(matrimonio__novio__apellido_paterno__iregex=pattern) |
                    Q(matrimonio__novio__apellido_materno__iregex=pattern) |
                    Q(matrimonio__novia__nombres__iregex=pattern) |
                    Q(matrimonio__novia__apellido_paterno__iregex=pattern) |
                    Q(matrimonio__novia__apellido_materno__iregex=pattern)
                )
                q_nom &= q_term
            qs = qs.filter(q_nom).distinct()

    # 2. Filtro por PADRES (Bautismos)
    padre = params.get('padre', '').strip()
    if padre:
        words = [w.strip() for w in padre.split() if w.strip()]
        q_padre = Q()
        for w in words:
            pattern = _build_word_pattern(w)
            q_padre &= (
                Q(bautismo__padre__nombres__iregex=pattern) |
                Q(bautismo__padre__apellido_paterno__iregex=pattern) |
                Q(bautismo__padre__apellido_materno__iregex=pattern)
            )
        qs = qs.filter(q_padre).distinct()

    madre = params.get('madre', '').strip()
    if madre:
        words = [w.strip() for w in madre.split() if w.strip()]
        q_madre = Q()
        for w in words:
            pattern = _build_word_pattern(w)
            q_madre &= (
                Q(bautismo__madre__nombres__iregex=pattern) |
                Q(bautismo__madre__apellido_paterno__iregex=pattern) |
                Q(bautismo__madre__apellido_materno__iregex=pattern)
            )
        qs = qs.filter(q_madre).distinct()

    # 3. Buscador por UBICACIÓN física exacta en 3 secciones (Libro, Folio/Página, Partida)
    libro = params.get('libro', '').strip()
    if libro:
        qs = qs.filter(libro__numero_libro__iexact=libro)

    folio = params.get('folio', '').strip()
    if folio:
        qs = qs.filter(numero_folio__iexact=folio)

    partida = params.get('partida', '').strip()
    if partida:
        qs = qs.filter(numero_partida__iexact=partida)

    # Fallback si se envía campo unificado ubicacion
    ubicacion = params.get('ubicacion', '').strip()
    if ubicacion:
        terms = ubicacion.split()
        q_ubi = Q()
        for term in terms:
            q_term = (
                Q(libro__numero_libro__iexact=term) |
                Q(numero_folio__iexact=term) |
                Q(numero_partida__iexact=term)
            )
            q_ubi &= q_term
        qs = qs.filter(q_ubi)

    # 4. Filtro por tipo de sacramento
    tipo_sacramento = params.get('tipo_sacramento', '').strip().upper()
    if tipo_sacramento and tipo_sacramento != 'TODOS':
        qs = qs.filter(libro__tipo_sacramento=tipo_sacramento)

    # 5. Rango de Fechas de Nacimiento
    fecha_nac_desde = params.get('fecha_nac_desde', '').strip()
    if fecha_nac_desde:
        q_nac_desde = (
            Q(bautismo__bautizado__fecha_nacimiento__gte=fecha_nac_desde) |
            Q(matrimonio__novio__fecha_nacimiento__gte=fecha_nac_desde) |
            Q(matrimonio__novia__fecha_nacimiento__gte=fecha_nac_desde)
        )
        qs = qs.filter(q_nac_desde).distinct()

    fecha_nac_hasta = params.get('fecha_nac_hasta', '').strip()
    if fecha_nac_hasta:
        q_nac_hasta = (
            Q(bautismo__bautizado__fecha_nacimiento__lte=fecha_nac_hasta) |
            Q(matrimonio__novio__fecha_nacimiento__lte=fecha_nac_hasta) |
            Q(matrimonio__novia__fecha_nacimiento__lte=fecha_nac_hasta)
        )
        qs = qs.filter(q_nac_hasta).distinct()

    # 6. Rango de Fechas de Celebración (Fecha Sacramento)
    fecha_desde = params.get('fecha_desde', '').strip()
    if fecha_desde:
        qs = qs.filter(fecha_sacramento__gte=fecha_desde)

    fecha_hasta = params.get('fecha_hasta', '').strip()
    if fecha_hasta:
        qs = qs.filter(fecha_sacramento__lte=fecha_hasta)

    # Filtros opcionales adicionales
    capilla_id = params.get('capilla_id', '').strip()
    if capilla_id:
        qs = qs.filter(libro__capilla_id=capilla_id)

    estado = params.get('estado', '').strip().upper()
    if estado and estado != 'TODOS':
        qs = qs.filter(estado_partida=estado)

    return qs


class BusquedaSacramentosViewSet(viewsets.ReadOnlyModelViewSet):
    """
    Búsqueda entre iglesias (solo lectura, todas las capillas). El personal parroquial
    encuentra partidas de cualquier capilla, pero de las que están fuera de su jurisdicción
    solo recibe nombres del titular, libro, página, partida, fechas de nacimiento y
    celebración, e iglesia.
    Las partidas de su jurisdicción se devuelven completas. El recorte lo hace el serializer
    con `capillas_jurisdiccion` del contexto (role-permissions.md §6).
    """
    permission_classes = [IsAuthenticated, RolRequeridoPermission]
    roles_lectura = CanManageSacramentosPermission.ESCRITURA_ROLES  # FELIGRES no accede
    pagination_class = SacramentoPagination

    def get_serializer_context(self):
        contexto = super().get_serializer_context()
        contexto['capillas_jurisdiccion'] = capillas_en_jurisdiccion(self.request.user)
        return contexto

    def get_serializer_class(self):
        if self.action == 'retrieve':
            return BusquedaSacramentoDetalleSerializer
        return BusquedaSacramentoListSerializer

    def get_queryset(self):
        if self.action == 'retrieve':
            qs = PartidaBaseModel.objects.select_related(
                'libro',
                'libro__capilla',
                'sacerdote_celebrante',
                'bautismo__bautizado',
                'bautismo__padre',
                'bautismo__madre',
                'bautismo__padrino',
                'bautismo__madrina',
                'matrimonio__novio',
                'matrimonio__novia',
                'matrimonio__padrino',
                'matrimonio__madrina',
                'matrimonio__testigo_1',
                'matrimonio__testigo_2',
            )
        else:
            qs = PartidaBaseModel.objects.select_related(
                'libro',
                'libro__capilla',
                'sacerdote_celebrante',
                'bautismo__bautizado',
                'bautismo__padre',
                'bautismo__madre',
                'matrimonio__novio',
                'matrimonio__novia',
            )

        qs = qs.order_by('-fecha_sacramento', '-numero_folio', '-numero_partida')

        # Sin filtro de jurisdicción: la búsqueda abarca todas las capillas y el
        # serializer recorta los campos de las partidas ajenas.
        qs = filtrar_partidas(qs, self.request.query_params)
        return ordenar(qs, self.request.query_params.get('orden', ''),
                       campos_orden('', ('bautismo__bautizado', 'matrimonio__novio')))


class EstadisticasViewSet(viewsets.ViewSet):
    """
    GET /estadisticas/: totales y partidas por año (últimos 12 años con registros) y por sacramento,
    siempre dentro de la jurisdicción del usuario. Solo lectura del personal parroquial (FELIGRES no tiene dashboard).
    """
    permission_classes = [IsAuthenticated, RolRequeridoPermission]
    roles_lectura = ROLES_GOBIERNO | {'SACERDOTE', 'SECRETARIO'}

    def list(self, request):
        from django.db.models.functions import ExtractYear
        from django.utils import timezone

        ids = capillas_en_jurisdiccion(request.user)
        partidas = PartidaBaseModel.objects.all()
        libros = LibroSacramentalModel.objects.all()
        notas = NotaMarginalModel.objects.all()
        if ids is not None:
            partidas = partidas.filter(libro__capilla_id__in=ids)
            libros = libros.filter(capilla_id__in=ids)
            notas = notas.filter(partida_bautismo__partida__libro__capilla_id__in=ids)
        activas = partidas.exclude(estado_partida='ANULADA')
        hoy = timezone.localdate()

        filas = (activas.annotate(anio=ExtractYear('fecha_sacramento'))
                 .values('anio', 'libro__tipo_sacramento').annotate(total=Count('id')))
        por_anio = {}
        for f in filas:
            por_anio.setdefault(f['anio'], {})[f['libro__tipo_sacramento']] = f['total']
        anios = sorted(por_anio)[-12:]

        return Response({
            'totales': {
                'bautismos': activas.filter(libro__tipo_sacramento='BAUTISMO').count(),
                'matrimonios': activas.filter(libro__tipo_sacramento='MATRIMONIO').count(),
                'anuladas': partidas.filter(estado_partida='ANULADA').count(),
                'libros_abiertos': libros.filter(estado='ABIERTO').count(),
                'notas_marginales': notas.count(),
                'registradas_mes': partidas.filter(created_at__year=hoy.year, created_at__month=hoy.month).count(),
            },
            'por_anio': [{'anio': a, **por_anio[a]} for a in anios],
        })
