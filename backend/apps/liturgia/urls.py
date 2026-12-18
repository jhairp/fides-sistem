from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .adapters.primary.views import EventoLiturgicoViewSet, TipoEventoCapillaViewSet, TipoEventoViewSet

router = DefaultRouter()
router.register(r'eventos', EventoLiturgicoViewSet, basename='eventos')
router.register(r'tipos-evento', TipoEventoViewSet, basename='tipos-evento')
router.register(r'tipos-evento-capilla', TipoEventoCapillaViewSet, basename='tipos-evento-capilla')

urlpatterns = [path('', include(router.urls))]
