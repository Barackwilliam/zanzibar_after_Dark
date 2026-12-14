"""
Tafsiri za maudhui ya mgeni (database). Kiingereza kinakaa kwenye fields za kawaida; lugha nyingine ziko
kwenye `translations` = {"de": {"name": "...", "story": "..."}, ...}. Sehemu isiyotafsiriwa = Kiingereza.

`localize` inabadilisha object kwa ajili ya kuchora ukurasa tu: object iliyowekwa tafsiri HAIHIFADHIWI kamwe.
"""

import json
from pathlib import Path

from django.conf import settings

# Lugha za tafsiri (Kiingereza ni chanzo, hakiko hapa)
LANGS = [(code, name) for code, name in settings.LANGUAGES if code != "en"]

DETAIL = ["tagline", "story", "itinerary", "included", "bring", "facts", "faq"]
FIELDS = {
    "category": ["name", "headline", "description", *DETAIL],
    "experience": ["name", "summary", "badge", "duration", *DETAIL],
    "pricelevel": ["name", "lodge", "description"],
    "sitesettings": ["intro", "footer_note"],
}


def fields_for(obj) -> list[str]:
    return FIELDS.get(obj._meta.model_name, [])


def localize(obj, lang: str):
    if obj is None or lang == "en":
        return obj
    data = (getattr(obj, "translations", None) or {}).get(lang) or {}
    for field in fields_for(obj):
        value = data.get(field)
        if isinstance(value, str) and value.strip():
            setattr(obj, field, value)
    obj._localized = lang  # alama: usiihifadhi
    return obj


SEED_DIR = Path(__file__).resolve().parent / "content_i18n"


def _seed(name: str) -> dict:
    return json.loads((SEED_DIR / f"{name}.json").read_text(encoding="utf-8"))


def install_seed_translations(Category, Experience, PriceLevel, SiteSettings) -> int:
    """Tafsiri za mwanzo (content_i18n/*.json) kwenye DB. Inafanya kazi na models halisi na za migration.

    Sehemu inajazwa tu kama Kiingereza chake bado ni cha seed (mteja hajakibadilisha) na tafsiri yake
    ni tupu, ili maandishi ya mteja yasiguswe kamwe. Inarudisha idadi ya objects zilizobadilishwa.
    """
    en = _seed("en")
    langs = {code: _seed(code) for code, _name in LANGS if (SEED_DIR / f"{code}.json").exists()}
    targets = []
    for c in Category.objects.all():
        targets.append((c, "category", c.slug))
    for e in Experience.objects.select_related("category"):
        targets.append((e, "experience", f"{e.category.slug}/{e.slug}"))
    for lv in PriceLevel.objects.all():
        targets.append((lv, "pricelevel", lv.name))
    site = SiteSettings.objects.filter(pk=1).first()
    if site:
        targets.append((site, "sitesettings", None))

    changed = 0
    for obj, kind, key in targets:
        source = en[kind] if key is None else en[kind].get(key)
        if not source:
            continue
        data = {code: dict(values) for code, values in (obj.translations or {}).items()}
        before = json.dumps(data, sort_keys=True)
        for code, seed in langs.items():
            texts = seed[kind] if key is None else seed[kind].get(key, {})
            for field, english in source.items():
                text = texts.get(field)
                if text and getattr(obj, field, None) == english and not data.get(code, {}).get(field):
                    data.setdefault(code, {})[field] = text
        if json.dumps(data, sort_keys=True) != before:
            type(obj).objects.filter(pk=obj.pk).update(translations=data)
            changed += 1
    return changed
