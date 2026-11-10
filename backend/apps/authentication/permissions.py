from rest_framework import permissions


class CanManageUsersPermission(permissions.BasePermission):
    """
    Permite administrar usuarios (crear, editar, desactivar, listar) únicamente a roles
    administrativos: SUPERADMIN, ADMINISTRADOR, PÁRROCO y RECTOR, o superusuarios.
    """
    message = "No tiene permisos administrativos para gestionar usuarios."
    ADMIN_ROLES = {'SUPERADMIN', 'ADMINISTRADOR', 'PARROCO', 'RECTOR'}

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        if request.user.is_superuser:
            return True
        return request.user.groups.filter(name__in=self.ADMIN_ROLES).exists()
