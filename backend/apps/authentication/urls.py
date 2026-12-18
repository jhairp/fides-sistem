from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import RegistroFeligresView, UserViewSet

router = DefaultRouter()
router.register(r'users', UserViewSet, basename='users')

urlpatterns = [
    path('registro/', RegistroFeligresView.as_view(), name='registro_feligres'),
    path('', include(router.urls)),
]
