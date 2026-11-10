import unittest
from unittest.mock import MagicMock
from apps.sacramentos.adapters.primary.views import (
    PersonaViewSet,
    CapillaViewSet,
    LibroSacramentalViewSet,
    PartidaBautismoViewSet,
    PartidaMatrimonioViewSet,
    BusquedaSacramentosViewSet
)
from apps.roles.adapters.primary.views import RolViewSet
from rest_framework.permissions import IsAuthenticated
from rest_framework_simplejwt.views import TokenObtainPairView


class SEC03SEC04SecurityTests(unittest.TestCase):
    def test_sacramentos_viewsets_require_is_authenticated(self):
        viewsets_to_check = [
            PersonaViewSet,
            CapillaViewSet,
            LibroSacramentalViewSet,
            PartidaBautismoViewSet,
            PartidaMatrimonioViewSet,
            BusquedaSacramentosViewSet,
            RolViewSet,
        ]
        for vs in viewsets_to_check:
            self.assertIn(
                IsAuthenticated,
                vs.permission_classes,
                f"{vs.__name__} no tiene IsAuthenticated en permission_classes"
            )

    def test_jwt_login_endpoint_remains_public(self):
        # En SimpleJWT TokenObtainPairView permission_classes es () o contiene AllowAny
        # lo que permite solicitudes públicas sin autenticación
        self.assertEqual(TokenObtainPairView.permission_classes, ())

    def test_unauthenticated_request_fails_is_authenticated_check(self):
        perm = IsAuthenticated()
        request = MagicMock()
        request.user = None
        self.assertFalse(perm.has_permission(request, None))

        request.user = MagicMock()
        request.user.is_authenticated = False
        self.assertFalse(perm.has_permission(request, None))

    def test_authenticated_user_passes_is_authenticated_check(self):
        perm = IsAuthenticated()
        request = MagicMock()
        request.user = MagicMock()
        request.user.is_authenticated = True
        self.assertTrue(perm.has_permission(request, None))
