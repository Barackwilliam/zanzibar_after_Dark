"""
Ramani ya "live route" ya safari: njia ya kila siku juu ya ramani halisi ya miinuko (Northern Tanzania).

Mteja anaandika njia kwenye field `Experience.route`: mstari mmoja kwa siku, maeneo yanatenganishwa na ">"
(mfano "Arusha > Tarangire > Karatu"). Siku yenye eneo moja tu (mfano "Serengeti") ni siku nzima ndani ya
eneo hilo: inachorwa kama kitanzi. Majina yasiyojulikana yanarukwa. Hakuna JS wala huduma ya nje: msingi ni
picha ya WebP (static/maps/tz-relief.webp), njia ni SVG, alama na majina ni HTML (ukubwa sawa simu na kompyuta)
kwa asilimia ya fremu; animation ni CSS tu. Google Maps inafunguka tu mgeni akibonyeza kitufe chake.
"""

import math
import re
from urllib.parse import urlencode

from django.utils.translation import gettext as _, gettext_noop

# Eneo la ramani (lon/lat) na ukubwa wa viewBox ya SVG.
WEST, EAST, NORTH, SOUTH = 34.4, 37.0, -2.0, -4.2
WIDTH, HEIGHT = 390, 460

# jina -> (lon, lat, jina fupi kwenye ramani, utafutaji wa Google Maps). Majina mbadala yako kwenye ALIASES.
PLACES = {
    "arusha": (36.68, -3.37, "Arusha", "Arusha, Tanzania"),
    "tarangire": (35.95, -3.90, "Tarangire", "Tarangire National Park, Tanzania"),
    "karatu": (35.67, -3.34, "Karatu", "Karatu, Tanzania"),
    "ngorongoro": (35.58, -3.18, gettext_noop("Crater"), "Ngorongoro Crater, Tanzania"),
    "serengeti": (34.82, -2.45, "Serengeti", "Seronera, Serengeti National Park, Tanzania"),
    "maasai": (35.85, -3.36, gettext_noop("Maasai village"), "Mto wa Mbu, Tanzania"),
    "manyara": (35.82, -3.52, "Manyara", "Lake Manyara National Park, Tanzania"),
    "mto wa mbu": (35.85, -3.36, "Mto wa Mbu", "Mto wa Mbu, Tanzania"),
}
PARKS = {"tarangire": "Tarangire", "serengeti": "Serengeti", "ngorongoro": "Ngorongoro", "manyara": gettext_noop("Lake Manyara")}
# Majina ya maeneo makubwa (katikati ya maandishi, kwa vipimo vya viewBox ya msingi).
REGIONS = [("Serengeti", 62, 40), (gettext_noop("Ngorongoro highlands"), 196, 182), (gettext_noop("Lake Eyasi"), 92, 378), (gettext_noop("Lake Manyara"), 262, 318),
           (gettext_noop("Lake Natron"), 292, 50), ("Tarangire", 252, 436), ("Mt Meru", 352, 240), ("Kilimanjaro", 442, 262)]
KM_PER_UNIT_X = (EAST - WEST) * 111.32 * math.cos(math.radians(3.1)) / WIDTH
# Upana wa makadirio wa fremu ya ramani (px) simu / kompyuta: gari la SVG linapimwa kwa hizi ili libaki ~ukubwa mmoja.
FRAME_PX_PHONE, FRAME_PX_DESKTOP = 340, 800
ALIASES = {
    "ngorongoro crater": "ngorongoro",
    "crater": "ngorongoro",
    "serengeti national park": "serengeti",
    "seronera": "serengeti",
    "tarangire national park": "tarangire",
    "maasai village": "maasai",
    "masai village": "maasai",
    "lake manyara": "manyara",
}


def _key(name: str) -> str | None:
    name = " ".join(name.lower().replace("–", "-").split())
    if name in PLACES:
        return name
    return ALIASES.get(name)


def _xy(key: str) -> tuple[float, float]:
    lon, lat, *_rest = PLACES[key]
    x = (lon - WEST) / (EAST - WEST) * WIDTH
    y = (NORTH - lat) / (NORTH - SOUTH) * HEIGHT
    return round(x, 1), round(y, 1)


def _km(a: str, b: str) -> float:
    """Umbali wa barabara wa makadirio: mstari ulionyooka x 1.3."""
    lon1, lat1, *_rest = PLACES[a]
    lon2, lat2, *_rest = PLACES[b]
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 6371 * 2 * math.asin(math.sqrt(h)) * 1.3


def _segment(points: list[tuple[float, float]]) -> str:
    """Njia laini: kila kipande ni curve ndogo (control point pembeni ya katikati)."""
    if len(points) == 1:
        x, y = points[0]
        return f"M{x} {y} c-30 -26 34 -44 28 -4 c-4 22 -20 18 -28 4"
    d = f"M{points[0][0]} {points[0][1]}"
    for (x1, y1), (x2, y2) in zip(points, points[1:]):
        mx, my = (x1 + x2) / 2, (y1 + y2) / 2
        dx, dy = x2 - x1, y2 - y1
        cx, cy = mx - dy * 0.18, my + dx * 0.18
        d += f" Q{round(cx, 1)} {round(cy, 1)} {x2} {y2}"
    return d


def _deg(value: float, pos: str, neg: str) -> str:
    whole, half = divmod(round(abs(value) * 2), 2)
    return f"{whole}°{'30′' if half else ''}{pos if value >= 0 else neg}"


def maps_url(keys: list[str]) -> str:
    queries = [PLACES[k][3] for k in keys]
    if len(queries) == 1:
        return "https://www.google.com/maps/search/?" + urlencode({"api": 1, "query": queries[0]})
    params = {"api": 1, "origin": queries[0], "destination": queries[-1], "travelmode": "driving"}
    if len(queries) > 2:
        params["waypoints"] = "|".join(queries[1:-1])
    return "https://www.google.com/maps/dir/?" + urlencode(params)


# "Overnight in X." kwa kila lugha ya mgeni (ratiba zilizotafsiriwa zinatumia misemo hii)
NIGHT = re.compile(r"\s*(?:Overnight (?:in|at)|Übernachtung (?:in|im|am|bei)|Pernottamento (?:a|in|al|nel|presso)|"
                   r"Nuit (?:à|au|en|dans)|Noche en(?: el)?|Ночлег в|Ночёвка в|Ночевка в) ([^.]+)\.?", re.I)


def day_list(experience) -> list[dict]:
    """Ratiba ya siku kwa kadi: 'Day 1 | Kichwa. Maelezo. Overnight in X.' -> kichwa, maelezo, analala wapi."""
    days = []
    for line in (experience.itinerary or "").replace("\r\n", "\n").split("\n"):
        label, sep, what = line.partition("|")
        if not sep:
            label, what = "", line
        what = what.strip()
        if not what:
            continue
        night = NIGHT.search(what)
        rest = NIGHT.sub("", what).strip()
        title, _dot, text = rest.partition(". ")
        days.append({"label": label.strip() or _("Day %(n)s") % {"n": len(days) + 1}, "title": title.strip().rstrip("."),
                     "text": text.strip(), "night": night.group(1).strip() if night else ""})
    return days


def route_for(experience, plan=None) -> dict | None:
    """Data ya ramani au None (njia haijaandikwa / maeneo yasiyojulikana)."""
    text = (getattr(experience, "route", "") or "").replace("\r\n", "\n")
    plan = day_list(experience) if plan is None else plan
    days, all_keys = [], []
    for number, line in enumerate((ln for ln in text.split("\n") if ln.strip()), start=1):
        keys = []
        for part in line.split(">"):
            key = _key(part)
            if key and (not keys or keys[-1] != key):
                keys.append(key)
        if not keys:
            continue
        info = plan[number - 1] if number <= len(plan) else {"title": "", "text": "", "night": ""}
        days.append({
            "n": number,
            "keys": keys,
            "places": " → ".join(_(PLACES[k][2]) for k in keys),
            "path": _segment([_xy(k) for k in keys]),
            "km": round(sum(_km(a, b) for a, b in zip(keys, keys[1:]))),
            "maps_url": maps_url(keys),
            "title": info["title"],
            "text": info["text"],
            "night": info["night"],
        })
        for k in keys:
            if not all_keys or all_keys[-1] != k:
                all_keys.append(k)
    if not days or len(set(all_keys)) < 2:
        return None
    stops, seen = [], set()
    for day in days:
        for k in day["keys"]:
            if k in seen:
                continue
            seen.add(k)
            x, y = _xy(k)
            if k in ("maasai", "mto wa mbu"):  # iko katikati ya Karatu na Arusha: jina chini ya alama
                anchor, lx, ly = "middle", x, y + 22
            elif x > WIDTH * 0.7 or k in ("karatu", "ngorongoro"):
                anchor, lx, ly = "end", x - 12, y + 4
            else:
                anchor, lx, ly = "start", x + 12, y + 4
            stops.append({"x": x, "y": y, "label": _(PLACES[k][2]), "n": len(stops) + 1,
                          "anchor": anchor, "lx": round(lx, 1), "ly": round(ly, 1)})
    total = sum(d["km"] for d in days)
    # Ramani ndogo: mraba unaozunguka njia nzima (+ nafasi ya kitanzi cha siku nzima juu ya eneo moja).
    xs, ys = [s["x"] for s in stops], [s["y"] for s in stops]
    pad = 34
    left, right, top, bottom = min(xs) - pad, max(xs) + pad, min(ys) - pad - 20, max(ys) + pad
    side = max(right - left, bottom - top, 160)
    cx, cy = (left + right) / 2, (top + bottom) / 2
    mini_box = f"{round(cx - side / 2)} {round(cy - side / 2)} {round(side)} {round(side)}"
    # Ramani kubwa: mraba (fremu ni mraba pia, kwa hiyo hakuna kinachokatwa) unaozunguka njia nzima, ndani ya picha ya miinuko.
    big = min(max(max(xs) - min(xs) + 120, max(ys) - min(ys) + 150, 260), 600)
    bx = min(max((min(xs) + max(xs)) / 2 - big / 2, -150), 540 - big)
    by = min(max((min(ys) + max(ys)) / 2 - 22 - big / 2, -90), 520 - big)

    def pct(x, y):
        return round((x - bx) / big * 100, 2), round((y - by) / big * 100, 2)

    for st in stops:
        st["px"], st["py"] = pct(st["x"], st["y"])
        st["side"] = {"start": "r", "end": "l", "middle": "b"}[st["anchor"]]
        st["days"] = [d["n"] for d in days if any(_(PLACES[k][2]) == st["label"] for k in d["keys"])]
    regions = []
    for name, x, y in REGIONS:
        px, py = pct(x, y)
        if 8 < px < 92 and 6 < py < 94:
            regions.append({"name": _(name), "px": px, "py": py})
    # Gridi ya lon/lat kila nusu digrii (mistari kwenye SVG, namba pembeni ya fremu).
    grid = []
    lon = math.ceil((WEST + bx / WIDTH * (EAST - WEST)) * 2) / 2
    while (x := (lon - WEST) / (EAST - WEST) * WIDTH) < bx + big:
        if bx + big * 0.06 < x < bx + big * 0.94:
            grid.append({"axis": "x", "v": round(x, 1), "pct": pct(x, by)[0], "label": _deg(lon, "E", "W")})
        lon += 0.5
    lat = math.floor((NORTH - by / HEIGHT * (NORTH - SOUTH)) * 2) / 2
    while (y := (NORTH - lat) / (NORTH - SOUTH) * HEIGHT) < by + big:
        if by + big * 0.06 < y < by + big * 0.94:
            grid.append({"axis": "y", "v": round(y, 1), "pct": pct(bx, y)[1], "label": _deg(lat, "N", "S")})
        lat -= 0.5
    # Kipimo: umbali "mzuri" unaochukua ~1/4 ya upana.
    scale_km = min((25, 50, 100, 200), key=lambda km: abs(km / KM_PER_UNIT_X / big - 0.24))
    frame = {
        "box": f"{round(bx)} {round(by)} {round(big)} {round(big)}",
        "x": round(bx), "y": round(by), "x2": round(bx + big), "y2": round(by + big),
        "scale_km": scale_km, "scale_pct": round(scale_km / KM_PER_UNIT_X / big * 100, 2),
        "jeep_phone": round(big / FRAME_PX_PHONE, 3), "jeep_desktop": round(big / FRAME_PX_DESKTOP, 3),
    }
    return {
        "days": days,
        "stops": stops,
        "path": " ".join(d["path"] for d in days),
        "km": int(round(total / 50.0) * 50) if total >= 50 else total,
        "maps_url": maps_url([k for k in all_keys]),
        "mini_box": mini_box,
        "frame": frame,
        "regions": regions,
        "grid": grid,
        "nights": max(len(days) - 1, 0),
        "parks": [_(PARKS[k]) for k in dict.fromkeys(all_keys) if k in PARKS],
    }
