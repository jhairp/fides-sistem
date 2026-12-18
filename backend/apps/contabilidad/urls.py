from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .adapters.primary.views import CierreMensualViewSet, CuentaContableViewSet, InformeViewSet, MovimientoViewSet

router = DefaultRouter()
router.register(r'cuentas', CuentaContableViewSet, basename='cuentas')
router.register(r'movimientos', MovimientoViewSet, basename='movimientos')
router.register(r'cierres', CierreMensualViewSet, basename='cierres')
router.register(r'informes', InformeViewSet, basename='informes')

urlpatterns = [path('', include(router.urls))]
