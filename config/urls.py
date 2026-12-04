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

if settings.DEBUG and not settings.USE_SUPABASE_STORAGE:
    from django.conf.urls.static import static

    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
