import re

from django.db.models import Count, F, Func, IntegerField, Q, Value
from django.db.models.functions import Cast, Coalesce
from rest_framework import viewsets, filters, status
from rest_framework.response import Response
from rest_framework.parsers import MultiPartParser
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.views import APIView
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from apps.common.auditoria import MODULO_DE_TABLA, MODULO_PARTIDAS
from apps.common.pagination import SacramentoPagination
from django.db import transaction
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from apps.authentication.models import User
from apps.authentication.permissions import (
    CanManageSacramentosPermission, RolRequeridoPermission, ROLES_GOBIERNO, capillas_en_jurisdiccion,
    exigir_roles_de_baja, puede_enlazar_propios,
)
from apps.sacramentos.domain.exceptions import NoEncontradoError, SacramentoError, SinJurisdiccionError
from apps.sacramentos.domain.tipos_sacramento import BAUTISMO, COMUNION, CONFIRMACION, MATRIMONIO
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
    CapillaFotoModel,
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
from apps.sacramentos.adapters.secondary.fotos import MAX_FOTOS, FotoInvalida, ids_fotos, precargar_fotos, preparar_foto
from apps.sacramentos.adapters.secondary.libros import lugares_ocupados, registros_por_pagina, sugerencias_de_capacidad
from apps.sacramentos.domain.plantillas_base import elementos_base
from .certificados import (
    CAMPO_CAPILLA, _nombre, catalogo_campos, notas_de_partida, plantilla_de_capilla, valores_ejemplo, valores_partida,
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
    AuditoriaCambioSerializer, AuditoriaPartidaSerializer,
    BusquedaSacramentoListSerializer,
    BusquedaSacramentoDetalleSerializer,
    BusquedaSacramentoSerializer,
    BautismoEscrituraSerializer,
    MatrimonioEscrituraSerializer,
    NotaMarginalEscrituraSerializer,
    AnularPartidaSerializer,
    CapillaOpcionSerializer,
    CapillaRapidaSerializer,
    ComunionEscrituraSerializer,
    ConfirmacionEscrituraSerializer,
    ImpresionCertificadoSerializer,
    PartidaComunionSerializer,
    PartidaConfirmacionSerializer,
    PlantillaBorradorSerializer,
    PlantillaCertificadoSerializer,
    RegistrarImpresionSerializer,
    PrecioCertificadoSerializer,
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
        qs = CapillaModel.objects.prefetch_related(precargar_fotos()).order_by('nombre')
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

    @action(detail=True, methods=['post'], url_path='fotos', parser_classes=[MultiPartParser])
    def subir_foto(self, request, pk=None):
        """Agrega una foto (campo `imagen`). Mismos roles que editar la capilla."""
        capilla = self.get_object()
        archivo = request.FILES.get('imagen')
        if not archivo:
            return Response({'imagen': ['Elija una imagen.']}, status=status.HTTP_400_BAD_REQUEST)
        if len(ids_fotos(capilla)) >= MAX_FOTOS:
            return Response({'imagen': [f'Cada capilla puede tener hasta {MAX_FOTOS} fotos.']}, status=status.HTTP_400_BAD_REQUEST)
        try:
            imagen = preparar_foto(archivo)
        except FotoInvalida as exc:
            return Response({'imagen': [str(exc)]}, status=status.HTTP_400_BAD_REQUEST)
        foto = CapillaFotoModel.objects.create(capilla=capilla, imagen=imagen)
        return Response({'id': str(foto.id)}, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['delete'], url_path=r'fotos/(?P<foto_id>[0-9a-f-]{36})')
    def quitar_foto(self, request, pk=None, foto_id=None):
        """Baja lógica: deja de mostrarse. Repetirla no falla."""
        self.get_object().fotos.filter(id=foto_id).update(estado='INACTIVA')
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=False, methods=['get'], permission_classes=[IsAuthenticated, CanManageSacramentosPermission])
    def opciones_bautismo(self, request):
        """Lugar de bautismo en las partidas: todas las capillas activas (de cualquier parroquia), solo nombre."""
        qs = CapillaModel.objects.filter(estado='ACTIVA').order_by('nombre')
        return Response(CapillaOpcionSerializer(qs, many=True).data)

    @action(detail=False, methods=['post'], permission_classes=[IsAuthenticated, CanManageSacramentosPermission])
    def registro_rapido(self, request):
        """
        Crea una capilla solo con el nombre (lugar de bautismo que aún no existe). Queda sin parroquia
        y marcada registro_minimo para completar sus datos después. Si ya existe con ese nombre, la devuelve.
        """
        entrada = CapillaRapidaSerializer(data=request.data)
        entrada.is_valid(raise_exception=True)
        nombre = entrada.validated_data['nombre']
        existente = CapillaModel.objects.filter(nombre__iexact=nombre).first()
        if existente:
            return Response(CapillaOpcionSerializer(existente).data, status=status.HTTP_200_OK)
        capilla = CapillaModel.objects.create(nombre=nombre, registro_minimo=True)
        return Response(CapillaOpcionSerializer(capilla).data, status=status.HTTP_201_CREATED)

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        instance.estado = 'INACTIVA'
        instance.save()
        return Response(
            {"status": "success", "message": f"Capilla {instance.nombre} dada de baja lógicamente."},
            status=status.HTTP_200_OK
        )


class FotoCapillaView(APIView):
    """
    La imagen de una foto activa. Pública (excepción documentada en security-and-data.md §3): la ven los
    visitantes sin sesión y una etiqueta <img> no puede enviar el token. Solo lectura.
    """
    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request, foto_id):
        foto = get_object_or_404(CapillaFotoModel, id=foto_id, estado='ACTIVA')
        # Una foto nunca cambia de contenido: el navegador la guarda y no la vuelve a pedir
        return HttpResponse(bytes(foto.imagen), content_type='image/jpeg',
                            headers={'Cache-Control': 'public, max-age=2592000, immutable'})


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

    @staticmethod
    def _no_es_sacerdote(persona):
        if persona.tipo_persona == 'SACERDOTE':
            raise PermissionDenied("El estado de un sacerdote se cambia en el módulo Sacerdotes.")

    def perform_update(self, serializer):
        if serializer.validated_data.get('estado', serializer.instance.estado) != serializer.instance.estado:
            self._no_es_sacerdote(serializer.instance)
        # Dar de baja (INACTIVO) es baja lógica: mismos roles que DELETE
        if serializer.validated_data.get('estado') == 'INACTIVO' and serializer.instance.estado != 'INACTIVO':
            permiso = CanManageSacramentosPermission()
            self.action = 'destroy'
            if not permiso.has_permission(self.request, self):
                raise PermissionDenied("Solo párroco, rector o administración pueden dar de baja a una persona.")
        serializer.save()

    def destroy(self, request, *args, **kwargs):
        persona = self.get_object()
        self._no_es_sacerdote(persona)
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

    def get_serializer_context(self):
        contexto = super().get_serializer_context()
        # Contar los lugares vacíos recorre todas las partidas: los selectores de libros no lo piden
        if self.action == 'paginas':
            contexto['lugares_ocupados'] = lugares_ocupados([self.kwargs['pk']])
        elif self.action == 'list' and self.request.query_params.get('ocupacion') == 'true':
            contexto['lugares_ocupados'] = lugares_ocupados(list(self.get_queryset().order_by().values_list('pk', flat=True)))
        return contexto

    @action(detail=True, methods=['get'])
    def paginas(self, request, pk=None):
        """El libro página por página: qué partidas hay en cada una (sin datos personales) y cuáles no caben en el libro."""
        libro = self.get_object()
        registros, fuera = registros_por_pagina(libro)
        return Response({'libro': self.get_serializer(libro).data, 'registros': registros, 'fuera': fuera})

    @action(detail=False, methods=['get'])
    def sugerencias(self, request):
        """Libros cuyos registros indican otra capacidad que la guardada (ej. terminan en la página 200)."""
        return Response(sugerencias_de_capacidad(self.get_queryset().exclude(estado='ARCHIVADO')))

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

    def _datos(self, entrada):
        return {**entrada.validated_data, 'puede_enlazar_propios': puede_enlazar_propios(self.request.user)}

    def create(self, request, *args, **kwargs):
        entrada = self.escritura_serializer_class(data=request.data)
        entrada.is_valid(raise_exception=True)
        partida_id, error = self._ejecutar(
            lambda: self.registrar_factory(self.TIPO).execute(self._datos(entrada), **self._contexto(request)))
        return error or self._respuesta(partida_id, status.HTTP_201_CREATED)

    def update(self, request, pk=None, *args, **kwargs):
        entrada = self.escritura_serializer_class(data=request.data)
        entrada.is_valid(raise_exception=True)
        _, error = self._ejecutar(
            lambda: self.editar_factory(self.TIPO).execute(pk, self._datos(entrada), **self._contexto(request)))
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

    def _pdf_certificado(self, detalle):
        p = detalle.partida
        tipo = self.TIPO.codigo
        plantilla = plantilla_de_capilla(p.libro.capilla, tipo)
        presbitero = (plantilla.presbitero_suscrito if plantilla else '') or _nombre(p.sacerdote_certificador)
        datos = {
            'titulo': f'Certificado de {self.TIPO.nombre}',
            'elementos': plantilla.elementos if plantilla else elementos_base(tipo),
            'valores': valores_partida(tipo, detalle, presbitero, notas_de_partida(p)),
        }
        return self.pdf_factory().generar_certificado_pdf(datos), plantilla

    @action(detail=True, methods=['get'])
    def certificado(self, request, pk=None):
        """PDF del certificado (solo cuerpo, para la hoja membretada) con la plantilla de la capilla."""
        from django.http import HttpResponse

        detalle = self.get_object()  # 404 si está fuera de la jurisdicción
        p = detalle.partida
        pdf, _ = self._pdf_certificado(detalle)
        resp = HttpResponse(pdf, content_type='application/pdf')
        nombre = f'certificado_{self.TIPO.codigo.lower()}_{p.libro.numero_libro}_{p.numero_folio}_{p.numero_partida}.pdf'
        resp['Content-Disposition'] = f'inline; filename="{nombre}"'
        return resp

    def _precio(self, partida):
        return PrecioCertificadoModel.objects.filter(
            capilla_id=partida.libro.capilla_id, tipo_sacramento=self.TIPO.codigo, estado='ACTIVO').first()

    @action(detail=True, methods=['get'], url_path='precio-certificado')
    def precio_certificado(self, request, pk=None):
        """Precio vigente del certificado en la capilla de la partida (lo que se cobra al imprimir)."""
        p = self.get_object().partida
        precio = self._precio(p)
        return Response({'configurado': bool(precio), 'precio': str(precio.precio) if precio else None,
                         'capilla_nombre': p.libro.capilla.nombre, 'tipo_sacramento': self.TIPO.codigo})

    @action(detail=True, methods=['get', 'post'])
    def impresiones(self, request, pk=None):
        """
        GET: impresiones registradas de la partida.
        POST {numero_papel, numero_recibo}: registra la impresión con el Nº del papel membretado (único, inmutable)
        y el Nº de recibo; cobra el precio del certificado de la capilla, registra el ingreso en contabilidad
        y deja la impresión en la auditoría. Todo o nada.
        """
        from apps.contabilidad.domain.contabilidad import ContabilidadError
        from apps.contabilidad.factories import get_ingreso_de_certificado
        detalle = self.get_object()
        p = detalle.partida
        if request.method == 'GET':
            qs = p.impresiones.select_related('usuario', 'plantilla').order_by('-created_at')
            return Response(ImpresionCertificadoSerializer(qs, many=True).data)
        if p.estado_partida == 'ANULADA':
            return Response({'detail': 'No se puede imprimir el certificado de una partida ANULADA.'},
                            status=status.HTTP_400_BAD_REQUEST)
        entrada = RegistrarImpresionSerializer(data=request.data)
        entrada.is_valid(raise_exception=True)
        datos = entrada.validated_data
        precio = self._precio(p)
        if not precio:
            return Response({'detail': f'La capilla {p.libro.capilla.nombre} no tiene precio para el certificado de '
                                       f'{self.TIPO.codigo}. Regístrelo en Precios de Certificados.'},
                            status=status.HTTP_400_BAD_REQUEST)
        if precio.precio > 0 and not datos['numero_recibo']:
            return Response({'numero_recibo': ['Indique el número de recibo del cobro.']}, status=status.HTTP_400_BAD_REQUEST)
        try:
            with transaction.atomic():
                impresion = ImpresionCertificadoModel.objects.create(
                    partida=p, numero_papel=datos['numero_papel'], numero_recibo=datos['numero_recibo'],
                    monto=precio.precio, plantilla=plantilla_de_capilla(p.libro.capilla, self.TIPO.codigo),
                    usuario=request.user,
                )
                movimiento_id = get_ingreso_de_certificado().registrar(impresion.id)
                AuditoriaPartidaModel.objects.create(
                    partida=p, usuario=request.user, accion='IMPRESION', ip_origen=request.META.get('REMOTE_ADDR'),
                    motivo_justificacion=(f'CERTIFICADO IMPRESO · HOJA Nº {impresion.numero_papel}'
                                          f' · RECIBO Nº {impresion.numero_recibo or "—"} · {impresion.monto} Bs'),
                    datos_nuevos={
                        'numero_papel': impresion.numero_papel, 'numero_recibo': impresion.numero_recibo,
                        'monto_bs': str(impresion.monto), 'plantilla': impresion.plantilla.nombre if impresion.plantilla else None,
                        'ingreso_contable': str(movimiento_id) if movimiento_id else None,
                    },
                )
        except ContabilidadError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(ImpresionCertificadoSerializer(impresion).data, status=status.HTTP_201_CREATED)

    def destroy(self, request, *args, **kwargs):
        return Response(
            {"detail": "El borrado físico de partidas está prohibido. Use POST /anular/ con un motivo."},
            status=status.HTTP_405_METHOD_NOT_ALLOWED
        )


class PartidaBautismoViewSet(_PartidaSacramentoViewSet):
    TIPO = BAUTISMO
    modelo = PartidaBautismoModel
    serializer_class = PartidaBautismoSerializer
    escritura_serializer_class = BautismoEscrituraSerializer
    relacionados = ('bautizado', 'padre', 'madre', 'padrino', 'madrina')
    titulares = ('bautizado',)
    campos_busqueda = ('bautizado__nombres', 'bautizado__apellido_paterno', 'bautizado__apellido_materno',
                       'bautizado__ci', 'padre__nombres', 'madre__nombres')



class PartidaMatrimonioViewSet(_PartidaSacramentoViewSet):
    TIPO = MATRIMONIO
    modelo = PartidaMatrimonioModel
    serializer_class = PartidaMatrimonioSerializer
    escritura_serializer_class = MatrimonioEscrituraSerializer
    relacionados = ('novio', 'novia', 'padrino', 'madrina', 'testigo_1', 'testigo_2', 'padre_novio', 'madre_novio',
                    'padre_novia', 'madre_novia', 'capilla_bautismo_novio', 'capilla_bautismo_novia')
    titulares = ('novio',)
    campos_busqueda = ('novio__nombres', 'novio__apellido_paterno', 'novio__apellido_materno', 'novio__ci',
                       'novia__nombres', 'novia__apellido_paterno', 'novia__apellido_materno', 'novia__ci')



class PartidaComunionViewSet(_PartidaSacramentoViewSet):
    TIPO = COMUNION
    modelo = PartidaComunionModel
    serializer_class = PartidaComunionSerializer
    escritura_serializer_class = ComunionEscrituraSerializer
    relacionados = ('comulgante', 'padre', 'madre', 'padrino', 'madrina', 'capilla_bautismo')
    titulares = ('comulgante',)
    campos_busqueda = ('comulgante__nombres', 'comulgante__apellido_paterno', 'comulgante__apellido_materno',
                       'comulgante__ci', 'padre__nombres', 'madre__nombres')



class PartidaConfirmacionViewSet(_PartidaSacramentoViewSet):
    TIPO = CONFIRMACION
    modelo = PartidaConfirmacionModel
    serializer_class = PartidaConfirmacionSerializer
    escritura_serializer_class = ConfirmacionEscrituraSerializer
    relacionados = ('confirmado', 'padre', 'madre', 'padrino', 'madrina', 'capilla_bautismo')
    titulares = ('confirmado',)
    campos_busqueda = ('confirmado__nombres', 'confirmado__apellido_paterno', 'confirmado__apellido_materno',
                       'confirmado__ci', 'padre__nombres', 'madre__nombres')



class PlantillaCertificadoViewSet(viewsets.ModelViewSet):
    """
    Plantillas de impresión de certificados, una por sacramento, diseñadas como lienzo.
    Lectura: personal parroquial. Crear/editar: gobierno. Las bases (una por sacramento) no se
    editan ni se dan de baja: se duplican. Al guardar una plantilla con `capillas_ids`, esas
    capillas pasan a usarla para su sacramento (y dejan la base u otra plantilla).
    DELETE = baja lógica (INACTIVA); las capillas que la usaban vuelven a la base.
    GET campos/: campos disponibles por sacramento, con un valor de ejemplo.
    GET {id}/vista_previa/?guias=1: PDF con la partida de ejemplo.
    POST vista_previa_borrador/ {tipo_sacramento, elementos, presbitero_suscrito}: PDF sin guardar.
    """
    serializer_class = PlantillaCertificadoSerializer
    permission_classes = [IsAuthenticated, RolRequeridoPermission]
    roles_lectura = CanManageSacramentosPermission.ESCRITURA_ROLES
    roles_escritura = ROLES_GOBIERNO
    queryset = PlantillaCertificadoModel.objects.prefetch_related(
        'capillas_bautismo', 'capillas_matrimonio', 'capillas_comunion', 'capillas_confirmacion',
    ).order_by('tipo_sacramento', '-es_base', 'nombre')

    roles_por_accion = {'vista_previa_borrador': CanManageSacramentosPermission.ESCRITURA_ROLES}  # no guarda nada

    def paginate_queryset(self, queryset):
        return None  # son pocas

    def _no_base(self, plantilla):
        if plantilla.es_base:
            raise PermissionDenied("La plantilla base no se modifica. Duplíquela para crear una propia.")

    def _asignar(self, plantilla, capillas_ids):
        """Las capillas indicadas usan esta plantilla; las que se quitaron vuelven a la base."""
        if capillas_ids is None:
            return
        campo = CAMPO_CAPILLA[plantilla.tipo_sacramento]
        jurisdiccion = capillas_en_jurisdiccion(self.request.user)
        pedidas = {str(i) for i in capillas_ids}
        fuera = pedidas - set(jurisdiccion) if jurisdiccion is not None else set()
        if fuera:
            raise PermissionDenied("No tiene jurisdicción sobre alguna de las capillas indicadas.")
        actuales = CapillaModel.objects.filter(**{campo: plantilla})
        if jurisdiccion is not None:
            actuales = actuales.filter(id__in=jurisdiccion)
        actuales.exclude(id__in=pedidas).update(**{campo: None})
        if pedidas:
            CapillaModel.objects.filter(id__in=pedidas).update(**{campo: plantilla})

    def perform_create(self, serializer):
        with transaction.atomic():
            plantilla = serializer.save()
            self._asignar(plantilla, serializer.validated_data.get('capillas_ids'))

    def perform_update(self, serializer):
        self._no_base(serializer.instance)
        with transaction.atomic():
            plantilla = serializer.save()
            self._asignar(plantilla, serializer.validated_data.get('capillas_ids'))

    def destroy(self, request, *args, **kwargs):
        plantilla = self.get_object()
        self._no_base(plantilla)
        with transaction.atomic():
            CapillaModel.objects.filter(**{CAMPO_CAPILLA[plantilla.tipo_sacramento]: plantilla}).update(
                **{CAMPO_CAPILLA[plantilla.tipo_sacramento]: None})
            plantilla.estado = 'INACTIVA'
            plantilla.save(update_fields=['estado', 'updated_at'])
        return Response(self.get_serializer(plantilla).data, status=status.HTTP_200_OK)

    @action(detail=False, methods=['get'])
    def campos(self, request):
        return Response(catalogo_campos())

    def _pdf(self, tipo, elementos, presbitero, guias):
        from django.http import HttpResponse
        pdf = get_pdf_generator().generar_certificado_pdf({
            'titulo': 'Vista previa', 'elementos': elementos, 'valores': valores_ejemplo(tipo, presbitero),
            'guias': guias,
        })
        resp = HttpResponse(pdf, content_type='application/pdf')
        resp['Content-Disposition'] = 'inline; filename="vista_previa.pdf"'
        return resp

    @action(detail=True, methods=['get'])
    def vista_previa(self, request, pk=None):
        plantilla = self.get_object()
        guias = request.query_params.get('guias') in ('1', 'true')
        return self._pdf(plantilla.tipo_sacramento, plantilla.elementos, plantilla.presbitero_suscrito, guias)

    @action(detail=False, methods=['post'])
    def vista_previa_borrador(self, request):
        entrada = PlantillaBorradorSerializer(data=request.data)
        entrada.is_valid(raise_exception=True)
        d = entrada.validated_data
        return self._pdf(d['tipo_sacramento'], d['elementos'], d.get('presbitero_suscrito'), d.get('guias', False))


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
                    {**entrada.validated_data, 'puede_enlazar_propios': puede_enlazar_propios(request.user)},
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


CUENTA_DE_CERTIFICADO = {'BAUTISMO': '1.1.11', 'MATRIMONIO': '1.1.12'}


class PrecioCertificadoViewSet(viewsets.ModelViewSet):
    """
    Precios de los certificados por capilla y sacramento. ?capilla=, ?tipo_sacramento=, ?estado=.
    Lectura: personal en su jurisdicción. Crear/editar/dar de baja: gobierno, solo en sus capillas.
    DELETE = INACTIVO (sin precio activo no se puede imprimir ese certificado en la capilla).
    """
    serializer_class = PrecioCertificadoSerializer
    permission_classes = [IsAuthenticated, RolRequeridoPermission]
    roles_lectura = CanManageSacramentosPermission.ESCRITURA_ROLES
    roles_escritura = ROLES_GOBIERNO
    http_method_names = ['get', 'post', 'patch', 'delete']
    pagination_class = None

    def get_queryset(self):
        qs = PrecioCertificadoModel.objects.select_related('capilla', 'cuenta_contable')
        ids = capillas_en_jurisdiccion(self.request.user)
        if ids is not None:
            qs = qs.filter(capilla_id__in=ids)
        p = self.request.query_params
        if p.get('capilla'):
            qs = qs.filter(capilla_id=p['capilla'])
        if p.get('tipo_sacramento'):
            qs = qs.filter(tipo_sacramento=p['tipo_sacramento'].upper())
        if p.get('estado'):
            qs = qs.filter(estado=p['estado'].upper())
        return qs.order_by('capilla__nombre', 'tipo_sacramento')

    def perform_create(self, serializer):
        ids = capillas_en_jurisdiccion(self.request.user)
        if ids is not None and str(serializer.validated_data['capilla'].id) not in ids:
            raise PermissionDenied('La capilla está fuera de su jurisdicción.')
        extra = {}
        if 'cuenta_contable' not in serializer.validated_data:
            # Cuenta propia del certificado en el plan del libro diario, si la tiene (si no, 1.1.14 al cobrar)
            from apps.contabilidad.models import CuentaContableModel
            codigo = CUENTA_DE_CERTIFICADO.get(serializer.validated_data['tipo_sacramento'])
            extra['cuenta_contable'] = CuentaContableModel.objects.filter(codigo=codigo, estado='ACTIVA').first() if codigo else None
        serializer.save(**extra)

    def destroy(self, request, *args, **kwargs):
        precio = self.get_object()
        precio.estado = 'INACTIVO'
        precio.save(update_fields=['estado', 'updated_at'])
        return Response(status=status.HTTP_204_NO_CONTENT)


class AuditoriaPartidaViewSet(viewsets.ReadOnlyModelViewSet):
    """
    Pista de auditoría de todo el sistema (solo lectura): SUPERADMIN, ADMINISTRADOR, PARROCO y RECTOR, en su
    jurisdicción. Une las partidas (auditoria_partidas) y lo demás (auditoria_cambios) en una lista por fecha.
    ?modulo=, ?accion=, ?capilla=, ?search= (usuario, registro, folio, partida o motivo).
    """
    permission_classes = [IsAuthenticated, RolRequeridoPermission]
    roles_lectura = ROLES_GOBIERNO

    def _partidas(self, ids):
        qs = AuditoriaPartidaModel.objects.select_related('usuario', 'partida__libro__capilla')
        return qs if ids is None else qs.filter(partida__libro__capilla_id__in=ids)

    def _cambios(self, ids):
        qs = AuditoriaCambioModel.objects.select_related('usuario', 'capilla')
        if ids is None:
            return qs
        # Lo que no pertenece a una capilla (personas, cuentas...) lo ve el gobierno de quien hizo el cambio
        ajenas = CapillaModel.objects.exclude(id__in=ids)
        autores = User.objects.filter(capillas__in=ids).exclude(capillas__in=ajenas)
        return qs.filter(Q(capilla_id__in=ids) | Q(capilla__isnull=True)
                         & (Q(usuario=self.request.user) | Q(usuario__in=autores)))

    def list(self, request, *args, **kwargs):
        ids, p = capillas_en_jurisdiccion(request.user), request.query_params
        partidas, cambios = self._partidas(ids), self._cambios(ids)
        if p.get('modulo'):
            modulo = p['modulo'].upper()
            cambios = cambios.filter(tabla__in=[t for t, m in MODULO_DE_TABLA.items() if m == modulo])
            if modulo != MODULO_PARTIDAS:
                partidas = partidas.none()
        if p.get('accion'):
            partidas, cambios = partidas.filter(accion=p['accion'].upper()), cambios.filter(accion=p['accion'].upper())
        if p.get('capilla'):
            partidas = partidas.filter(partida__libro__capilla_id=p['capilla'])
            cambios = cambios.filter(capilla_id=p['capilla'])
        for palabra in p.get('search', '').split():
            partidas = partidas.filter(
                Q(usuario__username__icontains=palabra) | Q(partida__numero_folio__icontains=palabra)
                | Q(partida__numero_partida__icontains=palabra) | Q(motivo_justificacion__icontains=palabra))
            cambios = cambios.filter(
                Q(usuario__username__icontains=palabra) | Q(registro__icontains=palabra)
                | Q(capilla__nombre__icontains=palabra) | Q(datos_nuevos__motivo_anulacion__icontains=palabra))
        # Se pagina sobre las claves de las dos tablas y solo se cargan las filas de la página
        claves = [q.order_by().annotate(fuente=Value(f)).values('created_at', 'id', 'fuente')
                  for q, f in ((partidas, 'P'), (cambios, 'C'))]
        pagina = self.paginate_queryset(claves[0].union(claves[1], all=True).order_by('-created_at', 'id'))
        filas = {}
        for fuente, qs, serializador in (('P', partidas, AuditoriaPartidaSerializer), ('C', cambios, AuditoriaCambioSerializer)):
            de_la_pagina = qs.filter(pk__in=[c['id'] for c in pagina if c['fuente'] == fuente])
            filas.update({fila['id']: fila for fila in serializador(de_la_pagina, many=True).data})
        return self.get_paginated_response([filas[str(c['id'])] for c in pagina])

    def retrieve(self, request, pk=None):
        ids = capillas_en_jurisdiccion(request.user)
        partida = self._partidas(ids).filter(pk=pk).first()
        if partida:
            return Response(AuditoriaPartidaSerializer(partida).data)
        return Response(AuditoriaCambioSerializer(get_object_or_404(self._cambios(ids), pk=pk)).data)



# Personas por las que se filtra en Búsqueda de Sacramentos (desde PartidaBaseModel)
RUTAS_TITULAR = ('bautismo__bautizado', 'matrimonio__novio', 'matrimonio__novia',
                 'comunion__comulgante', 'confirmacion__confirmado')
RUTAS_PADRE = ('bautismo__padre', 'comunion__padre', 'confirmacion__padre', 'matrimonio__padre_novio',
               'matrimonio__padre_novia')
RUTAS_MADRE = ('bautismo__madre', 'comunion__madre', 'confirmacion__madre', 'matrimonio__madre_novio',
               'matrimonio__madre_novia')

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
    # (cada titular se evalúa por separado: bautizado, novio, novia, comulgante, confirmado)
    nombres = params.get('nombres', '').strip()
    apellido_paterno = params.get('apellido_paterno', '').strip()
    apellido_materno = params.get('apellido_materno', '').strip()

    if nombres or apellido_paterno or apellido_materno:
        q_titulares = Q()
        for ruta in RUTAS_TITULAR:
            q = Q()
            if nombres:
                q &= _word_terms_q(f'{ruta}__nombres', nombres)
            if apellido_paterno:
                q &= _word_terms_q(f'{ruta}__apellido_paterno', apellido_paterno)
            if apellido_materno:
                q &= _word_terms_q(f'{ruta}__apellido_materno', apellido_materno)
            q_titulares |= q
        qs = qs.filter(q_titulares).distinct()
    else:
        # Fallback a búsqueda unificada por nombre si se envía 'nombre' o 'search'
        nombre = params.get('nombre', '').strip() or params.get('search', '').strip()
        if nombre:
            q_nom = Q()
            for term in (w.strip() for w in nombre.split() if w.strip()):
                pattern = _build_word_pattern(term)
                q_term = Q()
                for ruta in RUTAS_TITULAR:
                    for campo in ('nombres', 'apellido_paterno', 'apellido_materno'):
                        q_term |= Q(**{f'{ruta}__{campo}__iregex': pattern})
                q_nom &= q_term
            qs = qs.filter(q_nom).distinct()

    # 2. Filtro por PADRES (bautismo, primera comunión, confirmación y padres de los contrayentes)
    for param, rutas in (('padre', RUTAS_PADRE), ('madre', RUTAS_MADRE)):
        texto = params.get(param, '').strip()
        if not texto:
            continue
        q_padres = Q()
        for w in (w.strip() for w in texto.split() if w.strip()):
            pattern = _build_word_pattern(w)
            q_w = Q()
            for ruta in rutas:
                for campo in ('nombres', 'apellido_paterno', 'apellido_materno'):
                    q_w |= Q(**{f'{ruta}__{campo}__iregex': pattern})
            q_padres &= q_w
        qs = qs.filter(q_padres).distinct()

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
    for param, lookup in (('fecha_nac_desde', 'gte'), ('fecha_nac_hasta', 'lte')):
        valor = params.get(param, '').strip()
        if valor:
            q_nac = Q()
            for ruta in RUTAS_TITULAR:
                q_nac |= Q(**{f'{ruta}__fecha_nacimiento__{lookup}': valor})
            qs = qs.filter(q_nac).distinct()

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
                'comunion__comulgante',
                'comunion__padre',
                'comunion__madre',
                'comunion__padrino',
                'comunion__madrina',
                'comunion__capilla_bautismo',
                'confirmacion__confirmado',
                'confirmacion__padre',
                'confirmacion__madre',
                'confirmacion__padrino',
                'confirmacion__madrina',
                'confirmacion__capilla_bautismo',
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
                'comunion__comulgante',
                'confirmacion__confirmado',
            )

        qs = qs.order_by('-fecha_sacramento', '-numero_folio', '-numero_partida')

        # Sin filtro de jurisdicción: la búsqueda abarca todas las capillas y el
        # serializer recorta los campos de las partidas ajenas.
        qs = filtrar_partidas(qs, self.request.query_params)
        return ordenar(qs, self.request.query_params.get('orden', ''),
                       campos_orden('', ('bautismo__bautizado', 'matrimonio__novio',
                                            'comunion__comulgante', 'confirmacion__confirmado')))
