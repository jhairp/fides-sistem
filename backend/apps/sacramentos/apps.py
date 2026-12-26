from django.apps import AppConfig


class SacramentosConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.sacramentos'
    verbose_name = 'Gestión Sacramental'

    def ready(self):
        from apps.common.auditoria import conectar
        conectar()
