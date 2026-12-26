from django.db import models

from apps.common.auditoria import AuditoriaManager

class RolModel(models.Model):
    id = models.AutoField(primary_key=True)
    codigo = models.CharField(max_length=30, unique=True)
    nombre = models.CharField(max_length=50)
    descripcion = models.TextField(blank=True, null=True)
    permisos = models.ManyToManyField('auth.Permission', blank=True, related_name='roles_asociados')

    objects = AuditoriaManager()

    class Meta:
        db_table = 'roles'
        verbose_name = 'Rol'
        verbose_name_plural = 'Roles'

    def __str__(self):
        return f"{self.codigo} - {self.nombre}"
