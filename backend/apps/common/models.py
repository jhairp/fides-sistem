import uuid

from django.db import models

from .auditoria import AuditoriaManager


class BaseModel(models.Model):
    """
    Clase base abstracta para los modelos de negocio nuevos (database-rules.md §5).
    Inyecta UUID seguro y marcas de tiempo automáticas.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    created_at = models.DateTimeField(auto_now_add=True, help_text="Fecha y hora de creación del registro")
    updated_at = models.DateTimeField(auto_now=True, help_text="Fecha y hora de última modificación")

    objects = AuditoriaManager()

    class Meta:
        abstract = True
