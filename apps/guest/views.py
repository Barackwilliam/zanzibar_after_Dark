from django.conf import settings
from django.core.cache import cache
from django.http import Http404, HttpResponse, HttpResponseRedirect
from django.shortcuts import get_object_or_404
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils import translation
from django.utils.translation import gettext as _
from django.views.decorators.gzip import gzip_page
from django.views.decorators.http import require_GET

from apps.analytics.tracking import record_click, record_scan
from apps.catalog.models import Category
from apps.catalog.tours import FACT_LABELS, TOURS_CATEGORY
from apps.catalog.translation import localize
from apps.core.models import SiteSettings
from apps.hotels.models import Hotel

from .templatetags.guest_tags import money

from .booking import COUNTRIES, MAX_ADULTS, MAX_CHILDREN, parse_booking
from .content import (DIRECT_REF, DIRECT_TOKEN, active_categories, booking_details, inline_css, price_table,
                      theme_for, whatsapp_url)
from .i18n import finish, pick_language, switcher
from .routes import day_list, route_for
from .stories import COMMON_FAQ, story_for

TOURS_SLUG = TOURS_CATEGORY["slug"]

PAGE_CACHE_SECONDS = 600


def _hotel_or_none(token: str):
    """Hoteli hai kwa token; hoteli iliyozimwa au token ya 'direct' => None (ukurasa wa kawaida)."""
    if token == DIRECT_TOKEN:
        return None
    hotel = Hotel.objects.select_related("theme").filter(qr_token=token).first()
    if hotel is None:
        raise Http404("QR code haijulikani")
    return hotel if hotel.is_active else None


_FACT_KEYS = {key: {label.casefold() for label in labels.values()} for key, labels in FACT_LABELS.items()}


def _tour_facts(experience) -> None:
    """Kadi ya tour: mahali pa pickup na kipimo cha bei (badala ya "per person") kutoka "Quick facts"."""
    experience.pickup = experience.price_unit = ""
    for line in (experience.facts or "").splitlines():
        label, sep, value = line.partition("|")
        label, value = label.strip(), value.strip()
        if not sep or not value:
            continue
        if label.casefold() in _FACT_KEYS["pickup"] and not experience.pickup:
            experience.pickup = f"{label}: {value}"
        elif label.casefold() in _FACT_KEYS["price"] and not experience.price_unit:
            experience.price_unit = value


def _render_page(request, hotel, lang="en") -> str:
    site = localize(SiteSettings.load(), lang)
    theme = theme_for(hotel, site)
    key = ":".join(
        str(part)
        for part in (
            "guest-page",
            lang,
            site.content_version,
            hotel.pk if hotel else DIRECT_TOKEN,
            hotel.updated_at.timestamp() if hotel else 0,
            theme.pk,
            theme.updated_at.timestamp() if theme.pk else 0,
        )
    )
    html = None if settings.DEBUG else cache.get(key)
    if html is None:
        categories = active_categories(lang)
        # Packages = huduma zenye jedwali la bei (safari 5). Tours = huduma zenye bei moja (price_from) bila jedwali:
        # tours 9 za juu kwa mpangilio wa mteja (sort_order). Zote mbili hazirudiwi kwenye makundi ya chini.
        packages, tours = [], []
        for c in categories:
            for e in c.active_experiences:
                e.table = price_table(e)
                e.category_slug = c.slug
                if e.table:
                    e.days = day_list(e)
                    e.route_map = route_for(e, e.days)
                    packages.append(e)
                elif e.price_from:
                    e.is_safari = c.slug == "safari"
                    _tour_facts(e)
                    tours.append(e)
        tours.sort(key=lambda e: (e.sort_order, e.name))
        for c in categories:
            c.rest = [e for e in c.active_experiences if not e.table and not e.price_from]
        package_categories = [c for c in categories if c.active_experiences
                              and all(getattr(e, "table", None) for e in c.active_experiences)]
        tours_category = next((c for c in categories if c.slug == TOURS_SLUG), None)
        # Ukurasa wa QR = kadi tu (simu na kompyuta, template moja): tours, packages, kisha makundi mengine.
        html = render_to_string(
            "guest/scan.html",
            {
                "lang": lang,
                "langs": switcher(lang),
                "site": site,
                "hotel": hotel,
                "theme": theme,
                "token": hotel.qr_token if hotel else DIRECT_TOKEN,
                "ref_code": hotel.ref_code if hotel else DIRECT_REF,
                "tours": tours,
                "tours_category": tours_category,
                # Picha 5 zinazobadilika nyuma ya kadi ya karibu (CSS tu): tours zenye picha, kwa mpangilio wa mteja.
                "slides": [t for t in tours if t.image][:5],
                "packages": packages,
                "package_category": next((c for c in categories if c.slug == "safari"), None)
                                    or (package_categories[0] if package_categories else None),
                # Makundi yenye huduma ndogo zilizobaki = sehemu yake; yasiyo na huduma ndogo kabisa = vigae.
                "story_categories": [c for c in categories if c.rest],
                "solo_categories": [c for c in categories if not c.active_experiences],
                "inline_css": inline_css("css/guest-scan.css"),
            },
            request=None,  # hakuna data ya mgeni ndani ya HTML iliyohifadhiwa
        )
        cache.set(key, html, PAGE_CACHE_SECONDS)
    return html


def _page_response(html: str, index: bool) -> HttpResponse:
    response = HttpResponse(html)
    # Kila kufunguliwa lazima kufike server ili scan ihesabiwe.
    response["Cache-Control"] = "private, no-cache"
    if not index:
        response["X-Robots-Tag"] = "noindex, nofollow"
    return response


@gzip_page
@require_GET
def landing(request):
    """Mzizi wa domain = ukurasa wa services (ule wa QR bila hoteli, Ref WEB); hauhesabu scan.
    Management inaingia kupitia /admin (inaelekeza kwenye /portal/)."""
    lang = pick_language(request)
    with translation.override(lang):
        html = _render_page(request, None, lang)
    return finish(request, _page_response(html, index=True), lang)


@require_GET
def admin_entry(request):
    """/admin = mlango wa dashboard ya management (login inaombwa na portal)."""
    return HttpResponseRedirect(reverse("portal:dashboard"))


@gzip_page
@require_GET
def hotel_page(request, token):
    hotel = _hotel_or_none(token)
    if hotel and not request.GET.get("lang"):  # kubadilisha lugha sio scan mpya
        record_scan(request, hotel)
    lang = pick_language(request)
    with translation.override(lang):
        html = _render_page(request, hotel, lang)
    return finish(request, _page_response(html, index=False), lang)


def _card(name, url, image, meta=""):
    return {"name": name, "url": url, "image": image, "meta": meta}


def _render_detail(hotel, category_slug, experience_slug, lang="en") -> str:
    site = localize(SiteSettings.load(), lang)
    theme = theme_for(hotel, site)
    token = hotel.qr_token if hotel else DIRECT_TOKEN
    key = ":".join(
        str(part)
        for part in (
            "guest-detail", lang, site.content_version, hotel.pk if hotel else DIRECT_TOKEN,
            hotel.updated_at.timestamp() if hotel else 0, theme.pk,
            theme.updated_at.timestamp() if theme.pk else 0, category_slug, experience_slug or "",
        )
    )
    html = None if settings.DEBUG else cache.get(key)
    if html is not None:
        return html

    categories = active_categories(lang)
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
        book_url = reverse("guest:booking-form-experience", args=[token, category.slug, experience.slug])
        table = price_table(experience)
        experience.category_slug = category.slug
        experience.route_map = route_for(experience)
        if not table and experience.price_from:
            _tour_facts(experience)
    else:
        book_url = reverse("guest:booking-form-category", args=[token, category.slug])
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
            parts.append(_("from %(price)s") % {"price": money(t["from"], t["currency"])})
        return " · ".join(parts)

    landing = reverse("guest:hotel", args=[token])  # ukurasa wa packages wa QR hii (au /h/direct)
    html = render_to_string(
        "guest/detail.html",
        {
            "lang": lang,
            "langs": switcher(lang),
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
            "is_safari": category.slug == "safari",
            # Tour (bei moja, bila jedwali) inarudi kwenye sehemu ya "Top tours" ya ukurasa wa QR.
            "back_url": f"{landing}#{'tours' if experience and not table and experience.price_from else category.slug}",
            "landing_url": landing,
            "trips": [_card(e.name, detail_url(category, e), e.image_small, trip_meta(e)) | {"summary": e.summary, "badge": e.badge}
                      for e in category.active_experiences] if not experience else [],
            "inline_css": inline_css("css/guest-detail.css"),
        },
        request=None,
    )
    cache.set(key, html, PAGE_CACHE_SECONDS)
    return html


def _render_route(hotel, category_slug, experience_slug, lang="en") -> str:
    site = localize(SiteSettings.load(), lang)
    token = hotel.qr_token if hotel else DIRECT_TOKEN
    key = ":".join(str(p) for p in ("guest-route", lang, site.content_version, token, category_slug, experience_slug))
    html = None if settings.DEBUG else cache.get(key)
    if html is not None:
        return html
    category = next((c for c in active_categories(lang) if c.slug == category_slug), None)
    experience = next((e for e in category.active_experiences if e.slug == experience_slug), None) if category else None
    route = route_for(experience) if experience else None
    if route is None:
        raise Http404("Njia haijawekwa")
    html = render_to_string(
        "guest/route.html",
        {"lang": lang, "langs": switcher(lang), "site": site, "hotel": hotel, "theme": theme_for(hotel, site), "token": token, "category": category,
         "experience": experience, "route": route, "inline_css": inline_css("css/guest-route.css")},
        request=None,
    )
    cache.set(key, html, PAGE_CACHE_SECONDS)
    return html


@gzip_page
@require_GET
def route(request, token, category_slug, experience_slug):
    """Ramani ya safari siku kwa siku ("live route"). Haihesabu scan."""
    lang = pick_language(request)
    with translation.override(lang):
        response = HttpResponse(_render_route(_hotel_or_none(token), category_slug, experience_slug, lang))
    response["Cache-Control"] = "private, no-cache"
    response["X-Robots-Tag"] = "noindex, nofollow"
    return finish(request, response, lang)


@gzip_page
@require_GET
def detail(request, token, category_slug, experience_slug=None):
    """Ukurasa wa kifahari wa huduma moja (au kundi). Hauhesabu scan: scan ni kufungua QR tu."""
    hotel = _hotel_or_none(token)
    lang = pick_language(request)
    with translation.override(lang):
        response = HttpResponse(_render_detail(hotel, category_slug, experience_slug, lang))
    response["Cache-Control"] = "private, no-cache"
    response["X-Robots-Tag"] = "noindex, nofollow"  # /h/ ni ya wageni wa hoteli tu
    return finish(request, response, lang)


@require_GET
def booking_form(request, token, category_slug, experience_slug=None):
    """Fomu ya booking (bila JS): safari, wageni, mgeni, pickup, maombi. Inatumwa kwenda /go/ (WhatsApp)."""
    from datetime import date

    hotel = _hotel_or_none(token)
    lang = pick_language(request)
    with translation.override(lang):
        site = localize(SiteSettings.load(), lang)
        categories = active_categories(lang)
        category = next((c for c in categories if c.slug == category_slug), None)
        if category is None:
            raise Http404("Huduma haipo")
        experience = None
        if experience_slug:
            experience = next((e for e in category.active_experiences if e.slug == experience_slug), None)
            if experience is None:
                raise Http404("Huduma haipo")
        table = price_table(experience) if experience is not None else None
        if experience is not None and not table and experience.price_from:
            _tour_facts(experience)
        selected = f"{category.slug}/{experience.slug}" if experience else category.slug
        # Orodha ya kuchagua: tours + packages kwanza, kisha makundi mengine (optgroup kwa kundi).
        groups = []
        for c in categories:
            options = [(f"{c.slug}/{e.slug}", e.name) for e in c.active_experiences] or [(c.slug, c.name)]
            groups.append((c.name, options))
        values = request.GET
        token_value = hotel.qr_token if hotel else DIRECT_TOKEN
        html = render_to_string("guest/book.html", {
            "lang": lang, "langs": switcher(lang), "site": site, "hotel": hotel, "theme": theme_for(hotel, site),
            "token": token_value, "ref_code": hotel.ref_code if hotel else DIRECT_REF,
            "category": category, "experience": experience, "item": experience or category, "table": table,
            "is_safari": category.slug == "safari", "groups": groups, "selected": values.get("t") or selected,
            "countries": COUNTRIES, "adult_range": range(1, MAX_ADULTS + 1), "child_range": range(0, MAX_CHILDREN + 1),
            "today": date.today().isoformat(), "v": values, "errors": values.get("err", "").split(","),
            "back_url": reverse("guest:detail-experience", args=[token_value, category.slug, experience.slug])
                        if experience else reverse("guest:detail-category", args=[token_value, category.slug]),
            "action": reverse("guest:book-general", args=[token_value]),
            "inline_css": inline_css("css/guest-book.css"),
        })
    response = HttpResponse(html)
    # Majibu ya mgeni (kosa la fomu) hayawekwi cache; ukurasa mtupu unaruhusiwa ili prefetch ya browser (speculation rules) itumike.
    response["Cache-Control"] = "private, no-store" if values.get("err") else "private, max-age=0"
    response["X-Robots-Tag"] = "noindex, nofollow"
    return finish(request, response, lang)


@require_GET
def book(request, token, category_slug=None, experience_slug=None):
    """Inarekodi click ya Book kisha inampeleka mgeni WhatsApp na ujumbe uliojazwa.

    Fomu ya booking (`f=1`) inatuma huduma kwenye `t` ("kundi/huduma"); sehemu za lazima zikikosekana mgeni
    anarudishwa kwenye fomu (majibu yake yamebaki).
    """
    hotel = _hotel_or_none(token)
    site = SiteSettings.load()
    if not site.whatsapp_number:
        raise Http404("Namba ya WhatsApp haijawekwa")

    if category_slug is None and request.GET.get("t"):
        category_slug, _sep, experience_slug = request.GET["t"].partition("/")
        experience_slug = experience_slug or None
    booking = None
    if request.GET.get("f") == "1" and category_slug:
        booking, errors = parse_booking(request.GET)
        if errors:
            from urllib.parse import urlencode

            args = [token, category_slug] + ([experience_slug] if experience_slug else [])
            name = "guest:booking-form-experience" if experience_slug else "guest:booking-form-category"
            query = {k: v for k, v in request.GET.items() if k not in ("err", "f")} | {"err": ",".join(errors)}
            response = HttpResponseRedirect(f"{reverse(name, args=args)}?{urlencode(query)}#form")
            response["Cache-Control"] = "no-store"
            return response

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
    if booking is not None and experience is not None and not experience.prices.exists() and experience.price_from:
        _tour_facts(experience)  # kipimo cha bei (mfano "per 3-day course") kwa ujumbe
    response = HttpResponseRedirect(whatsapp_url(site, hotel, category, experience, details, pick_language(request),
                                                 booking=booking))
    response["Cache-Control"] = "no-store"
    response["X-Robots-Tag"] = "noindex, nofollow"
    return response


@require_GET
def robots_txt(request):
    body = "User-agent: *\nDisallow: /h/\nDisallow: /go/\nDisallow: /portal/\nDisallow: /dj-admin/\nDisallow: /admin\n"
    return HttpResponse(body, content_type="text/plain")
