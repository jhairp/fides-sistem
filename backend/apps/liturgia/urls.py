from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .adapters.primary.publico import CalendarioPublicoViewSet
from .adapters.primary.views import (
    BloqueoCalendarioViewSet, DisponibilidadViewSet, EventoLiturgicoViewSet, EventosAsignadosViewSet, HorarioAtencionViewSet,
    HorarioMisaViewSet, IntercambiosViewSet,
    PagoReservaViewSet, ReservaViewSet, TipoEventoCapillaViewSet, TipoEventoViewSet,
)

router = DefaultRouter()
router.register(r'eventos', EventoLiturgicoViewSet, basename='eventos')
router.register(r'eventos-asignados', EventosAsignadosViewSet, basename='eventos-asignados')
router.register(r'intercambios', IntercambiosViewSet, basename='intercambios')
router.register(r'tipos-evento', TipoEventoViewSet, basename='tipos-evento')
router.register(r'tipos-evento-capilla', TipoEventoCapillaViewSet, basename='tipos-evento-capilla')
router.register(r'horarios-atencion', HorarioAtencionViewSet, basename='horarios-atencion')
router.register(r'horarios-misa', HorarioMisaViewSet, basename='horarios-misa')
router.register(r'bloqueos', BloqueoCalendarioViewSet, basename='bloqueos')
router.register(r'disponibilidad', DisponibilidadViewSet, basename='disponibilidad')
router.register(r'reservas', ReservaViewSet, basename='reservas')
router.register(r'pagos', PagoReservaViewSet, basename='pagos')
router.register(r'publico/capillas', CalendarioPublicoViewSet, basename='publico-capillas')

urlpatterns = [path('', include(router.urls))]
