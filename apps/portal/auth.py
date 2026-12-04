"""Login ya portal yenye kinga ya kubahatisha password (brute force)."""

from django.contrib.auth import views as auth_views
from django.core.cache import cache

from apps.analytics.tracking import client_ip

MAX_FAILURES = 5
LOCK_SECONDS = 15 * 60


def _key(request) -> str:
    return f"login-fail:{client_ip(request)}"


class PortalLoginView(auth_views.LoginView):
    template_name = "portal/login.html"
    redirect_authenticated_user = True

    def is_locked(self) -> bool:
        return cache.get(_key(self.request), 0) >= MAX_FAILURES

    def post(self, request, *args, **kwargs):
        if self.is_locked():
            form = self.get_form()
            form.is_valid()  # ili form iwe na cleaned_data/errors za kawaida
            form.errors.clear()
            form.add_error(None, "Too many attempts. Please try again in 15 minutes.")
            return self.render_to_response(self.get_context_data(form=form), status=429)
        return super().post(request, *args, **kwargs)

    def form_invalid(self, form):
        key = _key(self.request)
        cache.set(key, cache.get(key, 0) + 1, LOCK_SECONDS)
        return super().form_invalid(form)

    def form_valid(self, form):
        if not form.get_user().is_staff:
            form.add_error(None, "This account is not allowed to use the portal.")
            return self.form_invalid(form)
        cache.delete(_key(self.request))
        return super().form_valid(form)
