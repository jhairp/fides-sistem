from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .adapters.primary.views import EventoLiturgicoViewSet

router = DefaultRouter()
router.register(r'eventos', EventoLiturgicoViewSet, basename='eventos')

urlpatterns = [path('', include(router.urls))]
