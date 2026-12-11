from django.conf import settings
from django.core.cache import cache
from django.http import Http404, HttpResponse, HttpResponseRedirect
from django.shortcuts import get_object_or_404
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils.cache import patch_vary_headers
from django.views.decorators.gzip import gzip_page
from django.views.decorators.http import require_GET

from apps.analytics.tracking import device_type, record_click, record_scan
from apps.catalog.models import Category
from apps.core.models import SiteSettings
from apps.hotels.models import Hotel

from .templatetags.guest_tags import money

from .content import (DIRECT_REF, DIRECT_TOKEN, active_categories, booking_details, inline_css, price_table,
                      theme_for, whatsapp_url)
from .routes import day_list, route_for
from .stories import COMMON_FAQ, ISLAND_GUIDE, LANDING_FAQ, WHY_US, lines, story_for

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
        # Packages = huduma zenye bei (mfano safari 5). Zinakaa juu; kundi lao halirudiwi chini.
        packages = []
        for c in categories:
            for e in c.active_experiences:
                e.table = price_table(e)
                if e.table:
                    e.category_slug = c.slug
                    e.highlight_list = lines(e.highlights)[:3]
                    e.days = day_list(e)
                    e.route_map = route_for(e, e.days)
                    packages.append(e)
        package_categories = [c for c in categories if c.active_experiences
                              and all(getattr(e, "table", None) for e in c.active_experiences)]
        stories = [c for c in categories if c.active_experiences and c not in package_categories]
        html = render_to_string(
            f"guest/page_{layout}.html",
            {
                "site": site,
                "hotel": hotel,
                "theme": theme,
                "token": hotel.qr_token if hotel else DIRECT_TOKEN,
                "ref_code": hotel.ref_code if hotel else DIRECT_REF,
                "categories": categories,
                "packages": packages,
                "package_category": package_categories[0] if package_categories else None,
                "levels": packages[0].table["levels"] if packages else [],
                # Makundi yenye huduma ndogo = "stories" zinazoteleza; mengine = gridi ya picha.
                "story_categories": stories,
                "index_offset": len(stories),
                "tile_categories": [c for c in categories if not c.active_experiences],
                "cta_image": next((c for c in categories if c.image), None),
                "spotlight": next((e for c in stories for e in c.active_experiences if e.image), None),
                "spotlight_category": next((c for c in stories if any(e.image for e in c.active_experiences)), None),
                "island_guide": ISLAND_GUIDE,
                "why_us": WHY_US,
                "faq": LANDING_FAQ,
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


def _card(name, url, image, meta=""):
    return {"name": name, "url": url, "image": image, "meta": meta}


def _render_detail(hotel, category_slug, experience_slug) -> str:
    site = SiteSettings.load()
    theme = theme_for(hotel, site)
    token = hotel.qr_token if hotel else DIRECT_TOKEN
    key = ":".join(
        str(part)
        for part in (
            "guest-detail", site.content_version, hotel.pk if hotel else DIRECT_TOKEN,
            hotel.updated_at.timestamp() if hotel else 0, theme.pk,
            theme.updated_at.timestamp() if theme.pk else 0, category_slug, experience_slug or "",
        )
    )
    html = None if settings.DEBUG else cache.get(key)
    if html is not None:
        return html

    categories = list(active_categories())
    category = next((c for c in categories if c.slug == category_slug), None)
    if category is None:
        raise Http404("Huduma haipo")
    experience = None
    if experience_slug:
        experience = next((e for e in category.active_experiences if e.slug == experience_slug), None)
        if experience is None:
            raise Http404("Huduma haipo")
    item = experience or category

    def detail_url(c, e=None):
        args = [token, c.slug, e.slug] if e else [token, c.slug]
        return reverse("guest:detail-experience" if e else "guest:detail-category", args=args)

    if experience:
        book_url = reverse("guest:book-experience", args=[token, category.slug, experience.slug])
        siblings = category.active_experiences
        pos = siblings.index(experience)
        # Zinazofuata kwanza (mzunguko), ili kila ukurasa uonyeshe safari tofauti.
        ordered = siblings[pos + 1:] + siblings[:pos]
        related = [_card(e.name, detail_url(category, e), e.image_small, e.duration) for e in ordered[:4]]
        table = price_table(experience)
        experience.category_slug = category.slug
        experience.route_map = route_for(experience)
        related_title = f"More {category.name.replace('Zanzibar ', '').lower()}"
    else:
        book_url = reverse("guest:book-category", args=[token, category.slug])
        related = [
            _card(c.name, detail_url(c), c.image_small,
                  f"{len(c.active_experiences)} trips" if c.active_experiences else (c.headline or ""))
            for c in categories if c.pk != category.pk
        ][:4]
        related_title = "Explore more"
        table = None

    story = story_for(item)
    terms = None
    if table:
        # Package: misimu na masharti ya malipo yanatoka kwenye kundi lake (mteja anayahariri hapo).
        group = story_for(category)
        terms = group["facts"]
        own = [q for q in story["faq"] if q not in COMMON_FAQ]
        story["faq"] = own + [q for q in group["faq"] if q not in own]

    def trip_meta(e):
        t = price_table(e)
        parts = [e.duration] if e.duration else []
        if t:
            parts.append(f"from {money(t['from'], t['currency'])}")
        return " · ".join(parts)

    landing = reverse("guest:hotel", args=[token]) if hotel else reverse("guest:landing")
    html = render_to_string(
        "guest/detail.html",
        {
            "site": site,
            "hotel": hotel,
            "theme": theme,
            "token": token,
            "ref_code": hotel.ref_code if hotel else DIRECT_REF,
            "category": category,
            "experience": experience,
            "item": item,
            "story": story,
            "table": table,
            "terms": terms,
            "book_url": book_url,
            "back_url": f"{landing}#{category.slug}",
            "landing_url": landing,
            "trips": [_card(e.name, detail_url(category, e), e.image, trip_meta(e)) | {"summary": e.summary, "badge": e.badge}
                      for e in category.active_experiences] if not experience else [],
            "related": related,
            "related_title": related_title,
            "inline_css": inline_css("css/guest-detail.css"),
        },
        request=None,
    )
    cache.set(key, html, PAGE_CACHE_SECONDS)
    return html


def _render_route(hotel, category_slug, experience_slug) -> str:
    site = SiteSettings.load()
    token = hotel.qr_token if hotel else DIRECT_TOKEN
    key = ":".join(str(p) for p in ("guest-route", site.content_version, token, category_slug, experience_slug))
    html = None if settings.DEBUG else cache.get(key)
    if html is not None:
        return html
    category = next((c for c in active_categories() if c.slug == category_slug), None)
    experience = next((e for e in category.active_experiences if e.slug == experience_slug), None) if category else None
    route = route_for(experience) if experience else None
    if route is None:
        raise Http404("Njia haijawekwa")
    html = render_to_string(
        "guest/route.html",
        {"site": site, "hotel": hotel, "theme": theme_for(hotel, site), "token": token, "category": category,
         "experience": experience, "route": route, "inline_css": inline_css("css/guest-route.css")},
        request=None,
    )
    cache.set(key, html, PAGE_CACHE_SECONDS)
    return html


@gzip_page
@require_GET
def route(request, token, category_slug, experience_slug):
    """Ramani ya safari siku kwa siku ("live route"). Haihesabu scan."""
    response = HttpResponse(_render_route(_hotel_or_none(token), category_slug, experience_slug))
    response["Cache-Control"] = "private, no-cache"
    response["X-Robots-Tag"] = "noindex, nofollow"
    return response


@gzip_page
@require_GET
def detail(request, token, category_slug, experience_slug=None):
    """Ukurasa wa kifahari wa huduma moja (au kundi). Hauhesabu scan: scan ni kufungua QR tu."""
    hotel = _hotel_or_none(token)
    response = HttpResponse(_render_detail(hotel, category_slug, experience_slug))
    response["Cache-Control"] = "private, no-cache"
    response["X-Robots-Tag"] = "noindex, nofollow"  # /h/ ni ya wageni wa hoteli tu
    return response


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
    details = booking_details(request.GET, experience)
    response = HttpResponseRedirect(whatsapp_url(site, label, hotel, details))
    response["Cache-Control"] = "no-store"
    response["X-Robots-Tag"] = "noindex, nofollow"
    return response


@require_GET
def robots_txt(request):
    body = "User-agent: *\nDisallow: /h/\nDisallow: /go/\nDisallow: /portal/\nDisallow: /dj-admin/\n"
    return HttpResponse(body, content_type="text/plain")
