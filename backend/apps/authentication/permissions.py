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


ROLES_BYPASS_JURISDICCION = {'SUPERADMIN', 'ADMINISTRADOR'}


def _tiene_rol(user, roles):
    return user.groups.filter(name__in=roles).exists()


class CanManageSacramentosPermission(permissions.BasePermission):
    """
    Lectura: cualquier usuario autenticado (el queryset se filtra por jurisdicción).
    Crear/editar partidas: SUPERADMIN, ADMINISTRADOR, PARROCO, RECTOR, SACERDOTE, SECRETARIO.
    Anular (acción 'anular'): solo SUPERADMIN, ADMINISTRADOR, PARROCO, RECTOR (role-permissions.md §4).
    """
    message = "No tiene permisos para gestionar partidas sacramentales."
    ESCRITURA_ROLES = {'SUPERADMIN', 'ADMINISTRADOR', 'PARROCO', 'RECTOR', 'SACERDOTE', 'SECRETARIO'}
    ANULACION_ROLES = {'SUPERADMIN', 'ADMINISTRADOR', 'PARROCO', 'RECTOR'}

    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated:
            return False
        if request.method in permissions.SAFE_METHODS:
            return True
        if user.is_superuser:
            return True
        roles = self.ANULACION_ROLES if getattr(view, 'action', None) == 'anular' else self.ESCRITURA_ROLES
        return _tiene_rol(user, roles)


def capillas_en_jurisdiccion(user):
    """
    Devuelve None si el usuario no tiene restricción territorial (superusuario,
    SUPERADMIN o ADMINISTRADOR); en otro caso, el conjunto de ids (str) de capillas
    que puede ver y escribir. Una capilla sede principal otorga toda su parroquia.
    """
    if user.is_superuser or _tiene_rol(user, ROLES_BYPASS_JURISDICCION):
        return None
    from apps.sacramentos.models import CapillaModel

    asignadas = list(user.capillas.all())
    parroquias = [c.parroquia_id for c in asignadas if c.es_sede_principal]
    ids = {str(c.id) for c in asignadas}
    if parroquias:
        ids |= {str(i) for i in CapillaModel.objects.filter(parroquia_id__in=parroquias).values_list('id', flat=True)}
    return ids
