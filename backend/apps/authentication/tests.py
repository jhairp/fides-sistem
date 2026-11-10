import unittest
from unittest.mock import MagicMock, patch
from apps.authentication.permissions import CanManageUsersPermission
from apps.authentication.serializers import UserCreateUpdateSerializer
from rest_framework.exceptions import ValidationError


class SEC02SecurityTests(unittest.TestCase):
    def test_permission_denies_unauthenticated(self):
        perm = CanManageUsersPermission()
        request = MagicMock()
        request.user.is_authenticated = False
        self.assertFalse(perm.has_permission(request, None))

    def test_permission_denies_secretario(self):
        perm = CanManageUsersPermission()
        request = MagicMock()
        request.user.is_authenticated = True
        request.user.is_superuser = False
        request.user.groups.filter.return_value.exists.return_value = False
        self.assertFalse(perm.has_permission(request, None))

    def test_permission_allows_superadmin(self):
        perm = CanManageUsersPermission()
        request = MagicMock()
        request.user.is_authenticated = True
        request.user.is_superuser = True
        self.assertTrue(perm.has_permission(request, None))

    def test_permission_allows_admin_group(self):
        perm = CanManageUsersPermission()
        request = MagicMock()
        request.user.is_authenticated = True
        request.user.is_superuser = False
        request.user.groups.filter.return_value.exists.return_value = True
        self.assertTrue(perm.has_permission(request, None))

    @patch('apps.authentication.serializers.User.objects')
    def test_admin_cannot_escalate_to_superadmin_in_serializer(self, mock_user_objects):
        mock_user_objects.filter.return_value.exists.return_value = False

        request = MagicMock()
        request.user.is_authenticated = True
        request.user.is_superuser = False
        
        def mock_filter(name=None, name__in=None):
            m = MagicMock()
            m.exists.return_value = (name == 'ADMINISTRADOR')
            return m
        request.user.groups.filter.side_effect = mock_filter

        serializer = UserCreateUpdateSerializer(context={'request': request})
        attrs = {
            'username': 'nuevo_super',
            'password': 'Password123!',
            'role': 'SUPERADMIN',
            'nombres': 'JUAN',
            'apellido_paterno': 'PEREZ'
        }
        with self.assertRaises(ValidationError) as ctx:
            serializer.validate(attrs)
        self.assertIn('role', ctx.exception.detail)
        self.assertIn("no tiene permisos para asignar el rol 'SUPERADMIN'", str(ctx.exception.detail['role']))

    @patch('apps.authentication.serializers.User.objects')
    def test_superadmin_can_assign_superadmin_in_serializer(self, mock_user_objects):
        mock_user_objects.filter.return_value.exists.return_value = False

        request = MagicMock()
        request.user.is_authenticated = True
        request.user.is_superuser = True

        serializer = UserCreateUpdateSerializer(context={'request': request})
        attrs = {
            'username': 'nuevo_super',
            'password': 'Password123!',
            'role': 'SUPERADMIN',
            'nombres': 'JUAN',
            'apellido_paterno': 'PEREZ'
        }
        validated = serializer.validate(attrs)
        self.assertEqual(validated['role'], 'SUPERADMIN')
