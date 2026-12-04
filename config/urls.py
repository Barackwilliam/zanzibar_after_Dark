from django.conf import settings
from django.contrib import admin
from django.urls import include, path

from apps.core.views import healthz

urlpatterns = [
    path("healthz", healthz, name="healthz"),
    # Django admin ni ya developer tu; mteja anatumia /portal/.
    path("dj-admin/", admin.site.urls),
    path("portal/", include("apps.portal.urls")),
    path("", include("apps.guest.urls")),
]

if not settings.USE_SUPABASE_STORAGE and (settings.DEBUG or settings.SERVE_LOCAL_MEDIA):
    # Picha za disk ya local (dev/majaribio). Production inatumia Supabase Storage.
    from django.urls import re_path
    from django.views.static import serve

    urlpatterns.insert(0, re_path(r"^media/(?P<path>.*)$", serve, {"document_root": settings.MEDIA_ROOT}))
