"""
Lugha ya mgeni: ?lang=de (kitufe cha lugha) > cookie > lugha ya simu (Accept-Language) > Kiingereza.

Link za QR hazibadiliki: lugha haiko kwenye URL. Kurasa zinachorwa ndani ya translation.override(lang)
na cache ina ufunguo wa kila lugha. Portal haiguswi (inabaki Kiingereza).
"""

from django.conf import settings
from django.utils.translation.trans_real import parse_accept_lang_header

COOKIE = "zad_lang"
CODES = [code for code, _name in settings.LANGUAGES]
NAMES = dict(settings.LANGUAGES)
DEFAULT = "en"


def _match(value: str) -> str | None:
    code = (value or "").strip().lower().replace("_", "-").split("-")[0]
    return code if code in CODES else None


def pick_language(request) -> str:
    chosen = _match(request.GET.get("lang", ""))
    if chosen:
        return chosen
    saved = _match(request.COOKIES.get(COOKIE, ""))
    if saved:
        return saved
    for value, _q in parse_accept_lang_header(request.META.get("HTTP_ACCEPT_LANGUAGE", "")):
        found = _match(value)
        if found:
            return found
    return DEFAULT


def finish(request, response, lang: str):
    """Kumbuka chaguo la kitufe cha lugha, na sema wazi jibu linategemea lugha."""
    if _match(request.GET.get("lang", "")):
        response.set_cookie(COOKIE, lang, max_age=365 * 24 * 3600, samesite="Lax",
                            secure=request.is_secure(), httponly=True)
    response["Content-Language"] = lang
    response["Vary"] = "Accept-Language, Cookie"
    return response


def switcher(lang: str) -> list[dict]:
    """Vitufe vya lugha (link za ?lang=xx kwenye ukurasa ule ule)."""
    return [{"code": code, "name": NAMES[code], "active": code == lang} for code in CODES]
