"""Kurekodi scan na clicks bila kuhifadhi data binafsi (IP haihifadhiwi)."""

import hashlib
import re

from django.conf import settings
from django.utils import timezone

from .models import BookClick, ScanEvent

BOT_PATTERN = re.compile(
    r"bot|crawl|spider|slurp|preview|facebookexternalhit|whatsapp|telegram|skype|slack|discord|"
    r"curl|wget|python-requests|httpx|go-http|java/|okhttp|headless|lighthouse|pingdom|uptime|monitor",
    re.IGNORECASE,
)


def client_ip(request) -> str:
    """IP halisi ya mgeni. Nyuma ya proxy (nginx), NUM_PROXIES inasema tuamini hops ngapi."""
    if settings.CLIENT_IP_HEADER:
        meta_key = "HTTP_" + settings.CLIENT_IP_HEADER.upper().replace("-", "_")
        value = request.META.get(meta_key, "").strip()
        if value:
            return value
    hops = settings.NUM_PROXIES
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR", "")
    if hops and forwarded:
        parts = [p.strip() for p in forwarded.split(",") if p.strip()]
        if len(parts) >= hops:
            return parts[-hops]
    return request.META.get("REMOTE_ADDR", "")


def user_agent(request) -> str:
    return request.META.get("HTTP_USER_AGENT", "")[:400]


def is_bot(request) -> bool:
    ua = user_agent(request)
    return not ua or bool(BOT_PATTERN.search(ua))


def is_prefetch(request) -> bool:
    purpose = request.META.get("HTTP_SEC_PURPOSE", "") or request.META.get("HTTP_PURPOSE", "")
    return "prefetch" in purpose.lower() or "prerender" in purpose.lower()


def device_type(request) -> str:
    ua = user_agent(request)
    if re.search(r"ipad|tablet|kindle|silk|playbook|(android(?!.*mobile))", ua, re.IGNORECASE):
        return "tablet"
    if re.search(r"mobi|iphone|ipod|android|blackberry|opera mini|iemobile", ua, re.IGNORECASE):
        return "mobile"
    return "desktop"


def visitor_hash(request) -> str:
    """Kitambulisho cha mgeni kinachobadilika kila siku: hakiwezi kurudishwa kuwa IP."""
    day = timezone.localdate().isoformat()
    raw = f"{settings.SECRET_KEY}|{day}|{client_ip(request)}|{user_agent(request)}"
    return hashlib.sha256(raw.encode()).hexdigest()


def _base(request) -> dict:
    return {"visitor_hash": visitor_hash(request), "device": device_type(request), "is_bot": is_bot(request)}


def record_scan(request, hotel) -> None:
    if request.method != "GET" or is_prefetch(request):
        return
    ScanEvent.objects.create(hotel=hotel, **_base(request))


def record_click(request, hotel, category, experience, label: str) -> None:
    if is_prefetch(request):
        return
    BookClick.objects.create(
        hotel=hotel, category=category, experience=experience, label=label[:200], **_base(request)
    )
