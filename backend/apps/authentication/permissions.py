from rest_framework import permissions
from rest_framework.exceptions import PermissionDenied


# Roles que cada quien puede asignar y administrar: siempre inferiores al suyo (role-permissions.md §5)
ROLES_ADMINISTRABLES = {
    'SUPERADMIN': ['SUPERADMIN', 'ADMINISTRADOR', 'PARROCO', 'RECTOR', 'SACERDOTE', 'SECRETARIO', 'FELIGRES'],
    'ADMINISTRADOR': ['PARROCO', 'RECTOR', 'SACERDOTE', 'SECRETARIO', 'FELIGRES'],
    'PARROCO': ['RECTOR', 'SACERDOTE', 'SECRETARIO'],
    'RECTOR': ['SECRETARIO'],
}


class CanManageUsersPermission(permissions.BasePermission):
    """
    Permite administrar usuarios (crear, editar, desactivar, listar) únicamente a roles
    administrativos: SUPERADMIN, ADMINISTRADOR, PÁRROCO y RECTOR, o superusuarios.
    Editar, activar o desactivar una cuenta exige además que su rol sea inferior al propio.
    """
    message = "No tiene permisos administrativos para gestionar usuarios."
    ADMIN_ROLES = {'SUPERADMIN', 'ADMINISTRADOR', 'PARROCO', 'RECTOR'}

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        if request.user.is_superuser:
            return True
        return request.user.groups.filter(name__in=self.ADMIN_ROLES).exists()

    def has_object_permission(self, request, view, obj):
        user = request.user
        if request.method in permissions.SAFE_METHODS or user.is_superuser:
            return True
        propios = set(user.groups.values_list('name', flat=True))
        if 'SUPERADMIN' in propios:
            return True
        administrables = {r for rol in propios for r in ROLES_ADMINISTRABLES.get(rol, [])}
        if obj.is_superuser or not set(obj.groups.values_list('name', flat=True)) <= administrables:
            self.message = "No puede modificar ni desactivar una cuenta de su mismo rango o superior."
            return False
        return True


ROLES_BYPASS_JURISDICCION = {'SUPERADMIN', 'ADMINISTRADOR'}


def _tiene_rol(user, roles):
    return user.groups.filter(name__in=roles).exists()


class CanManageSacramentosPermission(permissions.BasePermission):
    """
    Lectura: cualquier usuario autenticado (el queryset se filtra por jurisdicción).
    Crear/editar partidas: SUPERADMIN, ADMINISTRADOR, PARROCO, RECTOR, SACERDOTE, SECRETARIO.
    Acciones restringidas (por defecto 'anular'; la vista puede ampliarlas con
    `acciones_restringidas`): solo SUPERADMIN, ADMINISTRADOR, PARROCO, RECTOR (role-permissions.md §4).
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
        restringidas = getattr(view, 'acciones_restringidas', {'anular'})
        roles = self.ANULACION_ROLES if getattr(view, 'action', None) in restringidas else self.ESCRITURA_ROLES
        return _tiene_rol(user, roles)


def puede_enlazar_propios(user):
    """Enlazar sacerdotes propios de una parroquia; el resto del personal solo agrega invitados (decisión 2026-12-24)."""
    return user.is_superuser or _tiene_rol(user, {'SUPERADMIN', 'ADMINISTRADOR', 'PARROCO'})


ROLES_GOBIERNO = {'SUPERADMIN', 'ADMINISTRADOR', 'PARROCO', 'RECTOR'}


class RolRequeridoPermission(permissions.BasePermission):
    """
    Permiso por roles declarado en la vista:
      roles_lectura   -> métodos seguros (None = cualquier usuario autenticado)
      roles_escritura -> resto de métodos
      roles_por_accion -> {'accion': roles} afina una acción concreta
    """
    message = "Su rol no tiene permiso para esta acción."

    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated:
            return False
        if user.is_superuser:
            return True
        roles = getattr(view, 'roles_por_accion', {}).get(getattr(view, 'action', None))
        if roles is None:
            if request.method in permissions.SAFE_METHODS:
                roles = getattr(view, 'roles_lectura', None)
            else:
                roles = getattr(view, 'roles_escritura', set())
        return roles is None or _tiene_rol(user, roles)


def exigir_roles_de_baja(request, view, serializer):
    """
    Pasar `estado` a INACTIVO/INACTIVA por PATCH equivale a dar de baja:
    exige los mismos roles que DELETE (roles_por_accion['destroy'] de la vista).
    """
    nuevo = serializer.validated_data.get('estado')
    if nuevo in ('INACTIVO', 'INACTIVA') and serializer.instance.estado != nuevo:
        roles = getattr(view, 'roles_por_accion', {}).get('destroy')
        user = request.user
        if roles and not (user.is_superuser or _tiene_rol(user, roles)):
            raise PermissionDenied("Su rol no puede dar de baja este registro.")


def capillas_en_jurisdiccion(user):
    """
    Devuelve None si el usuario no tiene restricción territorial (superusuario,
    SUPERADMIN o ADMINISTRADOR); en otro caso, el conjunto de ids (str) de las
    capillas asignadas al usuario. Jurisdicción estricta: ser sede no otorga
    acceso a otras capillas de la parroquia (decisión del desarrollador, 2026-12-11).
    El SACERDOTE no tiene capillas asignadas: le corresponden todas las de la parroquia de la que
    es propio, solo para los registros; la información interna de cada capilla (dashboard,
    contabilidad, eventos y reservas) la cierran las vistas por rol (decisión 2026-12-24).
    """
    if user.is_superuser or _tiene_rol(user, ROLES_BYPASS_JURISDICCION):
        return None
    if _tiene_rol(user, {'SACERDOTE'}):
        parroquia = user.parroquia_sacerdote
        return {str(i) for i in parroquia.capillas.values_list('id', flat=True)} if parroquia else set()
    return {str(i) for i in user.capillas.values_list('id', flat=True)}
