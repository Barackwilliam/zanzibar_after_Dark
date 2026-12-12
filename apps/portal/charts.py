"""Jiometri ya chart ya mwenendo wa kila siku (SVG inachorwa na template, hover na portal.js)."""

import math

SERIES = [
    {"key": "visitors", "label": "Unique visitors", "color": "#10AFD6"},
    {"key": "clicks", "label": "Book clicks", "color": "#D4842A"},
]

WIDTH, HEIGHT = 720, 240
PAD_L, PAD_R, PAD_T, PAD_B = 36, 12, 12, 26


def _nice_max(value: int) -> int:
    if value <= 4:
        return 4
    exp = 10 ** int(math.floor(math.log10(value)))
    for step in (1, 2, 2.5, 5, 10):
        if step * exp >= value:
            return int(step * exp)
    return value


def trend_chart(rows: list[dict]) -> dict:
    n = len(rows)
    top = _nice_max(max([r[s["key"]] for r in rows for s in SERIES] + [1]))
    plot_w, plot_h = WIDTH - PAD_L - PAD_R, HEIGHT - PAD_T - PAD_B
    step = plot_w / max(n - 1, 1)

    def x(i):
        return round(PAD_L + i * step, 1)

    def y(v):
        return round(PAD_T + plot_h - v / top * plot_h, 1)

    series = []
    for s in SERIES:
        pts = [(x(i), y(r[s["key"]])) for i, r in enumerate(rows)]
        line = "M" + " L".join(f"{a},{b}" for a, b in pts)
        area = f"{line} L{pts[-1][0]},{y(0)} L{pts[0][0]},{y(0)} Z"
        last = rows[-1][s["key"]]
        series.append({**s, "line": line, "area": area, "last": last, "last_x": pts[-1][0], "last_y": pts[-1][1]})

    ticks = [{"value": int(top * f), "y": y(top * f)} for f in (0, 0.25, 0.5, 0.75, 1)]
    label_every = max(1, math.ceil(n / 6))
    xlabels = [{"x": x(i), "text": r["day"].strftime("%d %b")} for i, r in enumerate(rows)
               if i % label_every == 0 or i == n - 1]
    if len(xlabels) > 1 and xlabels[-1]["x"] - xlabels[-2]["x"] < step * label_every * 0.6:
        xlabels.pop(-2)
    points = [{"x": x(i), "day": r["day"].strftime("%a %d %b"), "visitors": r["visitors"], "clicks": r["clicks"],
               "scans": r["scans"]} for i, r in enumerate(rows)]
    return {"width": WIDTH, "height": HEIGHT, "pad_l": PAD_L, "pad_t": PAD_T, "bottom": y(0),
            "right": WIDTH - PAD_R, "series": series, "ticks": ticks, "xlabels": xlabels, "points": points}


def bar_rows(items: list[dict], value_key: str) -> list[dict]:
    """Upana wa bar kwa asilimia ya thamani kubwa zaidi (kwa bars za mlalo)."""
    top = max([i[value_key] for i in items] + [1])
    return [{**i, "pct": round(i[value_key] * 100 / top, 1)} for i in items]


def sparkline(values: list[int], width=120, height=34) -> dict | None:
    """Mstari mdogo wa mwenendo kwa kadi za KPI (SVG ya server): line + eneo chini yake."""
    if len(values) < 2 or not any(values):
        return None
    top = max(values) or 1
    step = width / (len(values) - 1)
    pts = [(round(i * step, 1), round(height - 3 - v * (height - 6) / top, 1)) for i, v in enumerate(values)]
    line = " ".join(f"{x},{y}" for x, y in pts)
    return {"w": width, "h": height, "line": line, "area": f"0,{height} {line} {width},{height}", "last": pts[-1]}


def funnel(summary) -> list[dict]:
    """Safari ya mgeni: scans -> wageni -> Book -> booking; upana kwa asilimia ya hatua ya kwanza."""
    steps = [("QR scans", summary.scans, "Times your pages were opened"),
             ("Guests", summary.visitors, "Different people per day"),
             ("Tapped Book", summary.clicks, "Opened WhatsApp to book"),
             ("Booked", summary.bookings, "Confirmed by your team")]
    first = steps[0][1] or 1
    out, prev = [], None
    for label, n, note in steps:
        out.append({"label": label, "n": n, "note": note, "pct": max(round(n * 100 / first, 1), 2 if n else 0),
                    "rate": round(n * 100 / prev) if prev else None})
        prev = n or None
    return out
