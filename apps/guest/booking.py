"""
Fomu ya booking ya mgeni (ukurasa /h/<token>/<kundi>/[<huduma>/]book/) na ujumbe wa WhatsApp wake.

Hakuna kinachohifadhiwa kwenye database: fomu (GET, bila JS) inatumwa kwenda /go/, server inathibitisha kila
thamani, kisha inajenga ujumbe wa kitaalamu wa WhatsApp (Kiingereza, kwa ajili ya timu). Kosa = mgeni anarudishwa
kwenye fomu na majibu yake yamebaki.
"""

from datetime import date, timedelta

from django.utils.translation import gettext_lazy as _

# Mataifa ya wageni wanaokuja zaidi Zanzibar/Tanzania (code -> jina la Kiingereza). "Other" = andika mwenyewe.
COUNTRIES = [
    ("DE", _("Germany")), ("IT", _("Italy")), ("FR", _("France")), ("ES", _("Spain")), ("GB", _("United Kingdom")),
    ("NL", _("Netherlands")), ("BE", _("Belgium")), ("CH", _("Switzerland")), ("AT", _("Austria")),
    ("PL", _("Poland")), ("CZ", _("Czech Republic")), ("SE", _("Sweden")), ("NO", _("Norway")), ("DK", _("Denmark")),
    ("FI", _("Finland")), ("IE", _("Ireland")), ("PT", _("Portugal")), ("RU", _("Russia")), ("UA", _("Ukraine")),
    ("US", _("United States")), ("CA", _("Canada")), ("BR", _("Brazil")), ("AU", _("Australia")),
    ("NZ", _("New Zealand")), ("ZA", _("South Africa")), ("KE", _("Kenya")), ("TZ", _("Tanzania")),
    ("UG", _("Uganda")), ("RW", _("Rwanda")), ("NG", _("Nigeria")), ("AE", _("United Arab Emirates")),
    ("SA", _("Saudi Arabia")), ("OM", _("Oman")), ("IL", _("Israel")), ("TR", _("Turkey")), ("IN", _("India")),
    ("CN", _("China")), ("JP", _("Japan")), ("KR", _("South Korea")), ("OTHER", _("Other")),
]
COUNTRY_EN = {
    "DE": "Germany", "IT": "Italy", "FR": "France", "ES": "Spain", "GB": "United Kingdom", "NL": "Netherlands",
    "BE": "Belgium", "CH": "Switzerland", "AT": "Austria", "PL": "Poland", "CZ": "Czech Republic", "SE": "Sweden",
    "NO": "Norway", "DK": "Denmark", "FI": "Finland", "IE": "Ireland", "PT": "Portugal", "RU": "Russia",
    "UA": "Ukraine", "US": "United States", "CA": "Canada", "BR": "Brazil", "AU": "Australia", "NZ": "New Zealand",
    "ZA": "South Africa", "KE": "Kenya", "TZ": "Tanzania", "UG": "Uganda", "RW": "Rwanda", "NG": "Nigeria",
    "AE": "United Arab Emirates", "SA": "Saudi Arabia", "OM": "Oman", "IL": "Israel", "TR": "Turkey", "IN": "India",
    "CN": "China", "JP": "Japan", "KR": "South Korea",
}
MAX_ADULTS, MAX_CHILDREN = 30, 10
REQUIRED = ("date", "adults", "name", "nationality")


def clean_text(value: str, limit: int = 60) -> str:
    """Maandishi ya mgeni: mstari mmoja, bila alama za WhatsApp zinazovunja muundo (* _ ~ `)."""
    text = " ".join(str(value or "").split())
    for ch in "*_~`":
        text = text.replace(ch, "")
    return text[:limit].strip()


def _int(value, low: int, high: int):
    value = str(value or "").strip()
    return int(value) if value.isdigit() and low <= int(value) <= high else None


def parse_booking(params, today: date | None = None) -> tuple[dict, list[str]]:
    """Thamani zilizothibitishwa za fomu + orodha ya sehemu za lazima zilizokosekana/mbaya."""
    today = today or date.today()
    data, errors = {}, []
    raw_date = str(params.get("date", "")).strip()[:10]
    try:
        day = date.fromisoformat(raw_date)
        if today - timedelta(days=1) <= day <= today + timedelta(days=730):
            data["date"] = day
    except ValueError:
        pass
    data["adults"] = _int(params.get("adults"), 1, MAX_ADULTS)
    data["children"] = _int(params.get("children"), 0, MAX_CHILDREN) or 0
    data["ages"] = clean_text(params.get("ages"), 30) if data["children"] else ""
    data["name"] = clean_text(params.get("name"))
    code = str(params.get("nationality", "")).strip().upper()
    if code == "OTHER":
        data["nationality"] = clean_text(params.get("nationality_other"), 40)
    else:
        data["nationality"] = COUNTRY_EN.get(code, "")
    phone = "".join(ch for ch in str(params.get("phone", "")) if ch.isdigit() or ch in "+ ")
    data["phone"] = " ".join(phone.split())[:20]
    email = clean_text(params.get("email"), 80)
    data["email"] = email if "@" in email and "." in email.split("@")[-1] and " " not in email else ""
    data["accommodation"] = clean_text(params.get("accommodation"), 60)
    data["room"] = clean_text(params.get("room"), 20)
    raw_time = str(params.get("pickup_time", "")).strip()[:5]
    data["pickup_time"] = raw_time if len(raw_time) == 5 and raw_time[2] == ":" and raw_time.replace(":", "").isdigit() else ""
    data["dietary"] = clean_text(params.get("dietary"), 80)
    data["notes"] = clean_text(params.get("notes"), 300)
    data["level"] = str(params.get("level", "")).strip()
    for field in REQUIRED:
        if not data.get(field):
            errors.append(field)
    return data, errors


def booking_lines(data: dict, experience, money) -> dict:
    """Sehemu za ujumbe wa WhatsApp (bei: jedwali la package au price_from; watoto = bei inathibitishwa)."""
    adults, children = data["adults"], data["children"]
    guests = f"{adults} adult{'s' if adults != 1 else ''}"
    if children:
        guests += f" · {children} child{'ren' if children != 1 else ''}"
        if data["ages"]:
            guests += f" (ages {data['ages']})"
    trip = [("📅", "Date", f"{data['date']:%a %d %b %Y}"), ("👥", "Guests", guests)]
    price_lines = []
    if experience is not None:
        prices = list(experience.prices.select_related("level"))
        if prices:
            level = next((p.level for p in prices if str(p.level_id) == data["level"]), None)
            if level:
                trip.append(("🏷️", "Level", f"{level.name}{f' · {level.lodge}' if level.lodge else ''}"))
                group = adults + children
                row = next((p for p in prices if p.level_id == level.id and p.people == group), None)
                if row:
                    text = f"{money(row.high, experience.currency)} pp high season"
                    if row.low:
                        text += f" · {money(row.low, experience.currency)} low season"
                    price_lines.append(("💵", "Price", text))
                    price_lines.append(("🧾", "Estimated total",
                                        f"{money(row.high * group, experience.currency)} ({group} guests, high season)"))
        elif experience.price_from:
            unit = getattr(experience, "price_unit", "") or "per person"
            price_lines.append(("💵", "Price", f"{money(experience.price_from, experience.currency)} {unit}"))
            price_lines.append(("🧾", "Estimated total",
                                f"{money(experience.price_from * adults, experience.currency)} ({guests.split(' ·')[0]})"))
            if children:
                price_lines.append(("👶", "Children", "price confirmed on WhatsApp"))
    guest = [("Name", data["name"]), ("Nationality", data["nationality"])]
    if data["phone"]:
        guest.append(("WhatsApp", data["phone"]))
    if data["email"]:
        guest.append(("Email", data["email"]))
    extras = [(label, data[key]) for label, key in (("Dietary", "dietary"), ("Notes", "notes")) if data[key]]
    return {"trip": trip, "price": price_lines, "guest": guest, "extras": extras}
