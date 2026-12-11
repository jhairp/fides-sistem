from django.db.models import Q
from rest_framework import viewsets, filters, status
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from django.db import transaction
from apps.authentication.permissions import CanManageSacramentosPermission, capillas_en_jurisdiccion
from apps.sacramentos.domain.exceptions import NoEncontradoError, SacramentoError, SinJurisdiccionError
from apps.sacramentos.factories import (
    get_anular_bautismo_use_case,
    get_editar_bautismo_use_case,
    get_pdf_generator,
    get_registrar_bautismo_use_case,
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
    AnularPartidaSerializer,
)


class ParroquiaViewSet(viewsets.ModelViewSet):
    queryset = ParroquiaModel.objects.all().order_by('nombre')
    serializer_class = ParroquiaSerializer
    permission_classes = [IsAuthenticated]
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
    permission_classes = [IsAuthenticated]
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

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        instance.estado = 'INACTIVA'
        instance.save()
        return Response(
            {"status": "success", "message": f"Capilla {instance.nombre} dada de baja lógicamente."},
            status=status.HTTP_200_OK
        )


class PersonaViewSet(viewsets.ModelViewSet):
    queryset = PersonaModel.objects.all().order_by('apellido_paterno', 'apellido_materno', 'nombres', 'id')

    def get_queryset(self):
        qs = super().get_queryset()
        tipo = self.request.query_params.get('tipo_persona')
        return qs.filter(tipo_persona=tipo.upper()) if tipo else qs

    serializer_class = PersonaSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [filters.SearchFilter]
    search_fields = ['nombres', 'apellido_paterno', 'apellido_materno', 'ci']

    def destroy(self, request, *args, **kwargs):
        return Response(
            {"detail": "El borrado físico de personas está estrictamente prohibido."},
            status=status.HTTP_405_METHOD_NOT_ALLOWED
        )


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
        qs = LibroSacramentalModel.objects.select_related('capilla').order_by('tipo_sacramento', 'numero_libro', 'id')
        ids = capillas_en_jurisdiccion(self.request.user)
        if ids is not None:
            qs = qs.filter(capilla_id__in=ids)
        tipo = self.request.query_params.get('tipo_sacramento')
        if tipo:
            qs = qs.filter(tipo_sacramento=tipo.upper())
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


class PartidaBaseViewSet(viewsets.ModelViewSet):
    queryset = PartidaBaseModel.objects.all().order_by('fecha_sacramento', 'numero_folio', 'numero_partida', 'id')
    serializer_class = PartidaBaseSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [filters.SearchFilter]
    search_fields = ['numero_folio', 'numero_partida']

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        instance.estado_partida = 'ANULADA'
        instance.save()
        return Response(
            {"status": "success", "message": "Partida base anulada exitosamente (baja lógica)."},
            status=status.HTTP_200_OK
        )


def _error_http(exc):
    """Traduce excepciones de dominio a respuestas HTTP (backend-architecture.md §3)."""
    if isinstance(exc, SinJurisdiccionError):
        code = status.HTTP_403_FORBIDDEN
    elif isinstance(exc, NoEncontradoError):
        code = status.HTTP_404_NOT_FOUND
    else:
        code = status.HTTP_400_BAD_REQUEST
    return Response({"detail": str(exc)}, status=code)


class PartidaBautismoViewSet(viewsets.ReadOnlyModelViewSet):
    """
    Lectura filtrada por jurisdicción. Escritura vía casos de uso hexagonales:
    POST crea, PUT/PATCH editan (payload completo), POST {id}/anular/ anula con motivo.
    DELETE responde 405: nunca hay borrado físico.
    """
    serializer_class = PartidaBautismoSerializer
    permission_classes = [IsAuthenticated, CanManageSacramentosPermission]

    def __init__(self, registrar_factory=get_registrar_bautismo_use_case,
                 editar_factory=get_editar_bautismo_use_case,
                 anular_factory=get_anular_bautismo_use_case, pdf_factory=get_pdf_generator, **kwargs):
        super().__init__(**kwargs)
        self.pdf_factory = pdf_factory
        self.registrar_factory = registrar_factory
        self.editar_factory = editar_factory
        self.anular_factory = anular_factory

    def get_queryset(self):
        qs = PartidaBautismoModel.objects.select_related(
            'partida', 'partida__libro', 'bautizado', 'padre', 'madre', 'padrino', 'madrina'
        ).order_by('-partida__fecha_sacramento', 'partida__numero_folio', 'partida__numero_partida')
        ids = capillas_en_jurisdiccion(self.request.user)
        if ids is not None:
            qs = qs.filter(partida__libro__capilla_id__in=ids)
        # ?q= busca en nombre/CI del bautizado y en nombres de los padres
        for palabra in self.request.query_params.get('q', '').split():
            qs = qs.filter(
                Q(bautizado__nombres__icontains=palabra) | Q(bautizado__apellido_paterno__icontains=palabra)
                | Q(bautizado__apellido_materno__icontains=palabra) | Q(bautizado__ci__icontains=palabra)
                | Q(padre__nombres__icontains=palabra) | Q(madre__nombres__icontains=palabra)
            )
        return qs

    def _contexto(self, request):
        return {
            'usuario_id': request.user.pk,
            'capillas_permitidas': capillas_en_jurisdiccion(request.user),
            'ip_origen': request.META.get('REMOTE_ADDR'),
        }

    def _respuesta(self, partida_id, code):
        instancia = PartidaBautismoModel.objects.get(pk=partida_id)
        return Response(PartidaBautismoSerializer(instancia).data, status=code)

    def create(self, request, *args, **kwargs):
        entrada = BautismoEscrituraSerializer(data=request.data)
        entrada.is_valid(raise_exception=True)
        try:
            with transaction.atomic():
                partida_id = self.registrar_factory().execute(entrada.validated_data, **self._contexto(request))
        except SacramentoError as exc:
            return _error_http(exc)
        return self._respuesta(partida_id, status.HTTP_201_CREATED)

    def update(self, request, pk=None, *args, **kwargs):
        entrada = BautismoEscrituraSerializer(data=request.data)
        entrada.is_valid(raise_exception=True)
        try:
            with transaction.atomic():
                self.editar_factory().execute(pk, entrada.validated_data, **self._contexto(request))
        except SacramentoError as exc:
            return _error_http(exc)
        return self._respuesta(pk, status.HTTP_200_OK)

    partial_update = update

    @action(detail=True, methods=['post'])
    def anular(self, request, pk=None):
        entrada = AnularPartidaSerializer(data=request.data)
        entrada.is_valid(raise_exception=True)
        try:
            with transaction.atomic():
                self.anular_factory().execute(pk, entrada.validated_data['motivo'], **self._contexto(request))
        except SacramentoError as exc:
            return _error_http(exc)
        return self._respuesta(pk, status.HTTP_200_OK)

    @action(detail=True, methods=['get'])
    def certificado(self, request, pk=None):
        """PDF del certificado (solo cuerpo, para hoja membretada). ?presbitero=<persona_id> firma."""
        from django.http import HttpResponse
        from apps.sacramentos.adapters.secondary.certificado_pdf import fecha_larga

        b = self.get_object()  # 404 si está fuera de la jurisdicción
        p = b.partida
        n = lambda persona: str(persona) if persona else ''
        presbitero = PersonaModel.objects.filter(pk=request.query_params.get('presbitero') or None).first()
        notas = [p.observaciones] if p.observaciones else []
        notas += [f"{x.tipo_anotacion}: {x.descripcion}" for x in b.notas_marginales.all()]
        bt = b.bautizado
        datos = {
            'capilla': p.libro.capilla.nombre,
            'ciudad': (p.libro.capilla.ciudad or 'LA PAZ').title(),
            'presbitero': n(presbitero),
            'libro': p.libro.numero_libro,
            'folio': p.numero_folio,
            'partida': p.numero_partida,
            'bautizado': n(bt),
            'fecha_bautismo': fecha_larga(p.fecha_sacramento),
            'lugar_nacimiento': bt.lugar_nacimiento,
            'fecha_nacimiento': fecha_larga(bt.fecha_nacimiento),
            'padre': n(b.padre), 'madre': n(b.madre), 'padrino': n(b.padrino), 'madrina': n(b.madrina),
            'rc_oficialia': bt.reg_civil_oficialia, 'rc_libro': bt.reg_civil_libro, 'rc_partida': bt.reg_civil_partida,
            'certificador': n(p.sacerdote_certificador),
            'notas': ' / '.join(notas),
        }
        pdf = self.pdf_factory().generar_certificado_pdf(datos)
        resp = HttpResponse(pdf, content_type='application/pdf')
        resp['Content-Disposition'] = f'inline; filename="certificado_bautismo_{p.libro.numero_libro}_{p.numero_folio}_{p.numero_partida}.pdf"'
        return resp

    def destroy(self, request, *args, **kwargs):
        return Response(
            {"detail": "El borrado físico de partidas está prohibido. Use POST /anular/ con un motivo."},
            status=status.HTTP_405_METHOD_NOT_ALLOWED
        )


class PartidaMatrimonioViewSet(viewsets.ModelViewSet):
    queryset = PartidaMatrimonioModel.objects.all().order_by('partida__fecha_sacramento', 'partida__numero_folio', 'partida__numero_partida')
    serializer_class = PartidaMatrimonioSerializer
    permission_classes = [IsAuthenticated]

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        instance.partida.estado_partida = 'ANULADA'
        instance.partida.save()
        return Response(
            {"status": "success", "message": "Partida de matrimonio anulada exitosamente (baja lógica)."},
            status=status.HTTP_200_OK
        )


class NotaMarginalViewSet(viewsets.ModelViewSet):
    queryset = NotaMarginalModel.objects.all().order_by('fecha_decreto', 'id')
    serializer_class = NotaMarginalSerializer
    permission_classes = [IsAuthenticated]

    def destroy(self, request, *args, **kwargs):
        return Response(
            {"detail": "El borrado físico de notas marginales está estrictamente prohibido."},
            status=status.HTTP_405_METHOD_NOT_ALLOWED
        )


class AuditoriaPartidaViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = AuditoriaPartidaModel.objects.all().order_by('-created_at', 'id')
    serializer_class = AuditoriaPartidaSerializer
    permission_classes = [IsAuthenticated]



from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response


class SacramentoPagination(PageNumberPagination):
    page_size = 50
    page_size_query_param = 'page_size'
    max_page_size = 100

    def get_paginated_response(self, data):
        return Response({
            'count': self.page.paginator.count,
            'total_pages': self.page.paginator.num_pages,
            'current_page': self.page.number,
            'page_size': self.get_page_size(self.request),
            'next': self.get_next_link(),
            'previous': self.get_previous_link(),
            'results': data
        })


class BusquedaSacramentosViewSet(viewsets.ReadOnlyModelViewSet):
    permission_classes = [IsAuthenticated]
    pagination_class = SacramentoPagination

    def get_serializer_class(self):
        if self.action == 'retrieve':
            return BusquedaSacramentoDetalleSerializer
        return BusquedaSacramentoListSerializer

    def get_queryset(self):
        from django.db.models import Q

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

        user = self.request.user
        ids = capillas_en_jurisdiccion(self.request.user)
        if ids is not None:
            qs = qs.filter(libro__capilla_id__in=ids)

        import re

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
        nombres = self.request.query_params.get('nombres', '').strip()
        apellido_paterno = self.request.query_params.get('apellido_paterno', '').strip()
        apellido_materno = self.request.query_params.get('apellido_materno', '').strip()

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
            nombre = self.request.query_params.get('nombre', '').strip() or self.request.query_params.get('search', '').strip()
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
        padre = self.request.query_params.get('padre', '').strip()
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

        madre = self.request.query_params.get('madre', '').strip()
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
        libro = self.request.query_params.get('libro', '').strip()
        if libro:
            qs = qs.filter(libro__numero_libro__iexact=libro)

        folio = self.request.query_params.get('folio', '').strip()
        if folio:
            qs = qs.filter(numero_folio__iexact=folio)

        partida = self.request.query_params.get('partida', '').strip()
        if partida:
            qs = qs.filter(numero_partida__iexact=partida)

        # Fallback si se envía campo unificado ubicacion
        ubicacion = self.request.query_params.get('ubicacion', '').strip()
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
        tipo_sacramento = self.request.query_params.get('tipo_sacramento', '').strip().upper()
        if tipo_sacramento and tipo_sacramento != 'TODOS':
            qs = qs.filter(libro__tipo_sacramento=tipo_sacramento)

        # 5. Rango de Fechas de Nacimiento
        fecha_nac_desde = self.request.query_params.get('fecha_nac_desde', '').strip()
        if fecha_nac_desde:
            q_nac_desde = (
                Q(bautismo__bautizado__fecha_nacimiento__gte=fecha_nac_desde) |
                Q(matrimonio__novio__fecha_nacimiento__gte=fecha_nac_desde) |
                Q(matrimonio__novia__fecha_nacimiento__gte=fecha_nac_desde)
            )
            qs = qs.filter(q_nac_desde).distinct()

        fecha_nac_hasta = self.request.query_params.get('fecha_nac_hasta', '').strip()
        if fecha_nac_hasta:
            q_nac_hasta = (
                Q(bautismo__bautizado__fecha_nacimiento__lte=fecha_nac_hasta) |
                Q(matrimonio__novio__fecha_nacimiento__lte=fecha_nac_hasta) |
                Q(matrimonio__novia__fecha_nacimiento__lte=fecha_nac_hasta)
            )
            qs = qs.filter(q_nac_hasta).distinct()

        # 6. Rango de Fechas de Celebración (Fecha Sacramento)
        fecha_desde = self.request.query_params.get('fecha_desde', '').strip()
        if fecha_desde:
            qs = qs.filter(fecha_sacramento__gte=fecha_desde)

        fecha_hasta = self.request.query_params.get('fecha_hasta', '').strip()
        if fecha_hasta:
            qs = qs.filter(fecha_sacramento__lte=fecha_hasta)

        # Filtros opcionales adicionales
        capilla_id = self.request.query_params.get('capilla_id', '').strip()
        if capilla_id:
            qs = qs.filter(libro__capilla_id=capilla_id)

        estado = self.request.query_params.get('estado', '').strip().upper()
        if estado and estado != 'TODOS':
            qs = qs.filter(estado_partida=estado)

        return qs
