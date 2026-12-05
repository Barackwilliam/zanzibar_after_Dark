from django.conf import settings
from django.core.cache import cache
from django.http import Http404, HttpResponse, HttpResponseRedirect
from django.shortcuts import get_object_or_404
from django.template.loader import render_to_string
from django.utils.cache import patch_vary_headers
from django.views.decorators.gzip import gzip_page
from django.views.decorators.http import require_GET

from apps.analytics.tracking import device_type, record_click, record_scan
from apps.catalog.models import Category
from apps.core.models import SiteSettings
from apps.hotels.models import Hotel

from .content import DIRECT_REF, DIRECT_TOKEN, active_categories, inline_css, theme_for, whatsapp_url

PAGE_CACHE_SECONDS = 600


def _hotel_or_none(token: str):
    """Hoteli hai kwa token; hoteli iliyozimwa au token ya 'direct' => None (ukurasa wa kawaida)."""
    if token == DIRECT_TOKEN:
        return None
    hotel = Hotel.objects.select_related("theme").filter(qr_token=token).first()
    if hotel is None:
        raise Http404("QR code haijulikani")
    return hotel if hotel.is_active else None


def _layout(request) -> str:
    """Simu/tablet = "app" (Safari App); kompyuta = "desktop" (picha kubwa ya skrini nzima)."""
    return "app" if device_type(request) in ("mobile", "tablet") else "desktop"


def _render_page(request, hotel) -> str:
    layout = _layout(request)
    site = SiteSettings.load()
    theme = theme_for(hotel, site)
    key = ":".join(
        str(part)
        for part in (
            "guest-page",
            layout,
            site.content_version,
            hotel.pk if hotel else DIRECT_TOKEN,
            hotel.updated_at.timestamp() if hotel else 0,
            theme.pk,
            theme.updated_at.timestamp() if theme.pk else 0,
        )
    )
    html = None if settings.DEBUG else cache.get(key)
    if html is None:
        categories = list(active_categories())
        stories = [c for c in categories if c.active_experiences]
        html = render_to_string(
            f"guest/page_{layout}.html",
            {
                "site": site,
                "hotel": hotel,
                "theme": theme,
                "token": hotel.qr_token if hotel else DIRECT_TOKEN,
                "ref_code": hotel.ref_code if hotel else DIRECT_REF,
                "categories": categories,
                # Makundi yenye huduma ndogo = "stories" zinazoteleza; mengine = gridi ya picha.
                "story_categories": stories,
                "index_offset": len(stories),
                "tile_categories": [c for c in categories if not c.active_experiences],
                "cta_image": next((c for c in categories if c.image), None),
                "inline_css": inline_css(f"css/guest-{layout}.css"),
            },
            request=None,  # hakuna data ya mgeni ndani ya HTML iliyohifadhiwa
        )
        cache.set(key, html, PAGE_CACHE_SECONDS)
    return html


def _page_response(html: str, index: bool) -> HttpResponse:
    response = HttpResponse(html)
    # Kila kufunguliwa lazima kufike server ili scan ihesabiwe.
    response["Cache-Control"] = "private, no-cache"
    patch_vary_headers(response, ["User-Agent"])  # simu na kompyuta zinapata layout tofauti
    if not index:
        response["X-Robots-Tag"] = "noindex, nofollow"
    return response


@gzip_page
@require_GET
def landing(request):
    return _page_response(_render_page(request, None), index=True)


@gzip_page
@require_GET
def hotel_page(request, token):
    hotel = _hotel_or_none(token)
    if hotel:
        record_scan(request, hotel)
    return _page_response(_render_page(request, hotel), index=False)


@require_GET
def book(request, token, category_slug=None, experience_slug=None):
    """Inarekodi click ya Book kisha inampeleka mgeni WhatsApp na ujumbe uliojazwa."""
    hotel = _hotel_or_none(token)
    site = SiteSettings.load()
    if not site.whatsapp_number:
        raise Http404("Namba ya WhatsApp haijawekwa")

    category = experience = None
    label = None
    if category_slug:
        category = get_object_or_404(Category, slug=category_slug, is_active=True)
        label = category.name
        if experience_slug:
            experience = get_object_or_404(category.experiences, slug=experience_slug, is_active=True)
            label = f"{experience.name} ({category.name})"

    record_click(request, hotel, category, experience, label or "General enquiry")
    response = HttpResponseRedirect(whatsapp_url(site, label, hotel))
    response["Cache-Control"] = "no-store"
    response["X-Robots-Tag"] = "noindex, nofollow"
    return response


@require_GET
def robots_txt(request):
    body = "User-agent: *\nDisallow: /h/\nDisallow: /go/\nDisallow: /portal/\nDisallow: /dj-admin/\n"
    return HttpResponse(body, content_type="text/plain")
