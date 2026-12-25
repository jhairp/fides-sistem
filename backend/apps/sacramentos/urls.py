from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .adapters.primary.views import (
    ParroquiaViewSet,
    CapillaViewSet,
    FotoCapillaView,
    PersonaViewSet,
    LibroSacramentalViewSet,
    PartidaBaseViewSet,
    PartidaBautismoViewSet,
    PartidaMatrimonioViewSet,
    PartidaComunionViewSet,
    PartidaConfirmacionViewSet,
    PlantillaCertificadoViewSet,
    PrecioCertificadoViewSet,
    NotaMarginalViewSet,
    AuditoriaPartidaViewSet,
    BusquedaSacramentosViewSet,
)
from .adapters.primary.estadisticas import EstadisticasViewSet
from .adapters.primary.sacerdotes import SacerdoteParroquiaViewSet

router = DefaultRouter()
router.register(r'parroquias', ParroquiaViewSet, basename='parroquias')
router.register(r'sacerdotes-parroquia', SacerdoteParroquiaViewSet, basename='sacerdotes-parroquia')
router.register(r'capillas', CapillaViewSet, basename='capillas')
router.register(r'personas', PersonaViewSet, basename='personas')
router.register(r'libros', LibroSacramentalViewSet, basename='libros')
router.register(r'partidas', PartidaBaseViewSet, basename='partidas')
router.register(r'bautismos', PartidaBautismoViewSet, basename='bautismos')
router.register(r'matrimonios', PartidaMatrimonioViewSet, basename='matrimonios')
router.register(r'comuniones', PartidaComunionViewSet, basename='comuniones')
router.register(r'confirmaciones', PartidaConfirmacionViewSet, basename='confirmaciones')
router.register(r'plantillas-certificado', PlantillaCertificadoViewSet, basename='plantillas-certificado')
router.register(r'precios-certificado', PrecioCertificadoViewSet, basename='precios-certificado')
router.register(r'notas-marginales', NotaMarginalViewSet, basename='notas-marginales')
router.register(r'auditorias', AuditoriaPartidaViewSet, basename='auditorias')
router.register(r'estadisticas', EstadisticasViewSet, basename='estadisticas')
router.register(r'busqueda-sacramentos', BusquedaSacramentosViewSet, basename='busqueda-sacramentos')

urlpatterns = [
    path('fotos-capilla/<uuid:foto_id>/', FotoCapillaView.as_view(), name='foto-capilla'),
    path('', include(router.urls)),
]
