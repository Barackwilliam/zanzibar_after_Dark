"""
Ramani ya "live route" ya safari: njia ya kila siku juu ya ramani ya SVG iliyochorwa (Northern Tanzania).

Mteja anaandika njia kwenye field `Experience.route`: mstari mmoja kwa siku, maeneo yanatenganishwa na ">"
(mfano "Arusha > Tarangire > Karatu"). Siku yenye eneo moja tu (mfano "Serengeti") ni siku nzima ndani ya
eneo hilo: inachorwa kama kitanzi. Majina yasiyojulikana yanarukwa. Hakuna JS wala huduma ya nje: ramani
ni SVG ya server na animation ni CSS tu; Google Maps inafunguka tu mgeni akibonyeza kitufe chake.
"""

import math
import re
from urllib.parse import urlencode

# Eneo la ramani (lon/lat) na ukubwa wa viewBox ya SVG.
WEST, EAST, NORTH, SOUTH = 34.4, 37.0, -2.0, -4.2
WIDTH, HEIGHT = 390, 460

# jina -> (lon, lat, jina fupi kwenye ramani, utafutaji wa Google Maps). Majina mbadala yako kwenye ALIASES.
PLACES = {
    "arusha": (36.68, -3.37, "Arusha", "Arusha, Tanzania"),
    "tarangire": (35.95, -3.90, "Tarangire", "Tarangire National Park, Tanzania"),
    "karatu": (35.67, -3.34, "Karatu", "Karatu, Tanzania"),
    "ngorongoro": (35.58, -3.18, "Crater", "Ngorongoro Crater, Tanzania"),
    "serengeti": (34.82, -2.45, "Serengeti", "Seronera, Serengeti National Park, Tanzania"),
    "maasai": (35.85, -3.36, "Maasai village", "Mto wa Mbu, Tanzania"),
    "manyara": (35.82, -3.52, "Manyara", "Lake Manyara National Park, Tanzania"),
    "mto wa mbu": (35.85, -3.36, "Mto wa Mbu", "Mto wa Mbu, Tanzania"),
}
PARKS = {"tarangire": "Tarangire", "serengeti": "Serengeti", "ngorongoro": "Ngorongoro", "manyara": "Lake Manyara"}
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
    lon, lat, *_ = PLACES[key]
    x = (lon - WEST) / (EAST - WEST) * WIDTH
    y = (NORTH - lat) / (NORTH - SOUTH) * HEIGHT
    return round(x, 1), round(y, 1)


def _km(a: str, b: str) -> float:
    """Umbali wa barabara wa makadirio: mstari ulionyooka x 1.3."""
    lon1, lat1, *_ = PLACES[a]
    lon2, lat2, *_ = PLACES[b]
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


def maps_url(keys: list[str]) -> str:
    queries = [PLACES[k][3] for k in keys]
    if len(queries) == 1:
        return "https://www.google.com/maps/search/?" + urlencode({"api": 1, "query": queries[0]})
    params = {"api": 1, "origin": queries[0], "destination": queries[-1], "travelmode": "driving"}
    if len(queries) > 2:
        params["waypoints"] = "|".join(queries[1:-1])
    return "https://www.google.com/maps/dir/?" + urlencode(params)


NIGHT = re.compile(r"\s*Overnight (?:in|at) ([^.]+)\.?", re.I)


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
        title, _, text = rest.partition(". ")
        days.append({"label": label.strip() or f"Day {len(days) + 1}", "title": title.strip().rstrip("."),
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
            "places": " → ".join(PLACES[k][2] for k in keys),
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
            stops.append({"x": x, "y": y, "label": PLACES[k][2], "n": len(stops) + 1,
                          "anchor": anchor, "lx": round(lx, 1), "ly": round(ly, 1)})
    total = sum(d["km"] for d in days)
    # Ramani ndogo: mraba unaozunguka njia nzima (+ nafasi ya kitanzi cha siku nzima juu ya eneo moja).
    xs, ys = [s["x"] for s in stops], [s["y"] for s in stops]
    pad = 34
    left, right, top, bottom = min(xs) - pad, max(xs) + pad, min(ys) - pad - 20, max(ys) + pad
    side = max(right - left, bottom - top, 160)
    cx, cy = (left + right) / 2, (top + bottom) / 2
    mini_box = f"{round(cx - side / 2)} {round(cy - side / 2)} {round(side)} {round(side)}"
    # Ramani kubwa (preserveAspectRatio slice): mraba unaobaki na njia nzima kwenye simu (wima, ~0.8)
    # na kompyuta (mlalo, ~1.15); juu kuna nafasi ya kichwa kinachoelea. Haitoki nje ya picha ya ramani.
    rw, rh = max(xs) - min(xs) + 90, max(ys) - min(ys) + 150
    big = min(max(rw / 0.8, rh * 1.15, 300), 600)
    bx = min(max((min(xs) + max(xs)) / 2 - big / 2, -150), 540 - big)
    by = min(max((min(ys) + max(ys)) / 2 - 30 - big / 2, -90), 520 - big)
    view_box = f"{round(bx)} {round(by)} {round(big)} {round(big)}"
    return {
        "days": days,
        "stops": stops,
        "path": " ".join(d["path"] for d in days),
        "km": int(round(total / 50.0) * 50) if total >= 50 else total,
        "maps_url": maps_url([k for k in all_keys]),
        "mini_box": mini_box,
        "view_box": view_box,
        "nights": max(len(days) - 1, 0),
        "parks": [PARKS[k] for k in dict.fromkeys(all_keys) if k in PARKS],
    }
