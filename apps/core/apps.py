from django.apps import AppConfig
from django.db.models.signals import post_migrate


class CoreConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.core"

    def ready(self):
        from .supabase import lock_down_public_schema

        post_migrate.connect(lock_down_public_schema, sender=self, dispatch_uid="core-lockdown")
