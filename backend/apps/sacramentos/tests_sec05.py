import unittest
from unittest.mock import MagicMock
from apps.sacramentos.adapters.primary.views import (
    PersonaViewSet,
    NotaMarginalViewSet,
    CapillaViewSet,
    PartidaBautismoViewSet
)
from apps.authentication.views import UserViewSet
from apps.roles.adapters.primary.views import RolViewSet
from rest_framework import status


class SEC05SecurityTests(unittest.TestCase):
    def test_persona_destroy_returns_405(self):
        view = PersonaViewSet()
        response = view.destroy(MagicMock())
        self.assertEqual(response.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)
        self.assertIn("estrictamente prohibido", response.data['detail'])

    def test_nota_marginal_destroy_returns_405(self):
        view = NotaMarginalViewSet()
        response = view.destroy(MagicMock())
        self.assertEqual(response.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)
        self.assertIn("estrictamente prohibido", response.data['detail'])

    def test_rol_destroy_returns_405(self):
        view = RolViewSet()
        response = view.destroy(MagicMock(), pk=1)
        self.assertEqual(response.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)

    def test_user_destroy_sets_is_active_false(self):
        view = UserViewSet()
        mock_user = MagicMock()
        mock_user.is_active = True
        mock_user.username = 'testuser'
        view.get_object = MagicMock(return_value=mock_user)

        response = view.destroy(MagicMock())
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertFalse(mock_user.is_active)
        mock_user.save.assert_called_once()

    def test_partida_bautismo_destroy_sets_anulada(self):
        view = PartidaBautismoViewSet()
        mock_bautismo = MagicMock()
        mock_bautismo.partida.estado_partida = 'ACTIVA'
        view.get_object = MagicMock(return_value=mock_bautismo)

        response = view.destroy(MagicMock())
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(mock_bautismo.partida.estado_partida, 'ANULADA')
        mock_bautismo.partida.save.assert_called_once()
