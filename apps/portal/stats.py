"""
Takwimu za portal. Kila hesabu inaacha bots (is_bot=True).

"Unique visitors": visitor_hash inabadilika kila siku, kwa hiyo kuhesabu hash tofauti
ndani ya kipindi = jumla ya wageni halisi wa kila siku.
"""

from collections import defaultdict
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta
from decimal import Decimal

from django.db.models import Count, Q, Sum
from django.db.models.functions import TruncDate
from django.utils import timezone

from apps.analytics.models import BookClick, ScanEvent
from apps.bookings.models import Booking
from apps.hotels.models import Hotel

RANGES = {"7d": ("Last 7 days", 7), "30d": ("Last 30 days", 30), "90d": ("Last 90 days", 90)}


@dataclass
class Period:
    start: date
    end: date  # inajumuishwa
    key: str = "30d"
    label: str = ""

    @property
    def start_dt(self):
        return timezone.make_aware(datetime.combine(self.start, time.min))

    @property
    def end_dt(self):  # haijumuishwi
        return timezone.make_aware(datetime.combine(self.end + timedelta(days=1), time.min))

    @property
    def days(self):
        return (self.end - self.start).days + 1


def period_from_request(request, default="30d") -> Period:
    today = timezone.localdate()
    key = request.GET.get("range", default)
    if key == "custom":
        try:
            start = date.fromisoformat(request.GET["start"])
            end = date.fromisoformat(request.GET["end"])
            if start <= end and (end - start).days <= 366:
                return Period(start, end, "custom", f"{start:%d %b %Y} – {end:%d %b %Y}")
        except (KeyError, ValueError):
            pass
        key = default
    if key == "month":
        return Period(today.replace(day=1), today, "month", "This month")
    label, days = RANGES.get(key, RANGES[default])
    return Period(today - timedelta(days=days - 1), today, key if key in RANGES else default, label)


def month_period(value: str | None) -> Period:
    """'2026-11' -> mwezi mzima. Bila value: mwezi huu."""
    today = timezone.localdate()
    try:
        year, month = (int(x) for x in (value or "").split("-"))
        start = date(year, month, 1)
    except ValueError:
        start = today.replace(day=1)
    end = (start.replace(day=28) + timedelta(days=4)).replace(day=1) - timedelta(days=1)
    return Period(start, end, "month", f"{start:%B %Y}")


def _events(model, period: Period, hotel=None):
    qs = model.objects.filter(is_bot=False, created_at__gte=period.start_dt, created_at__lt=period.end_dt)
    return qs.filter(hotel=hotel) if hotel else qs


def _bookings(period: Period, hotel=None):
    qs = Booking.objects.filter(status=Booking.STATUS_CONFIRMED, service_date__gte=period.start,
                                service_date__lte=period.end)
    return qs.filter(hotel=hotel) if hotel else qs


def _money_by_currency(qs) -> dict:
    rows = qs.values("currency").annotate(amount=Sum("amount"), commission=Sum("commission_amount"), n=Count("id"))
    return {r["currency"]: r for r in rows.order_by("currency")}


@dataclass
class Summary:
    scans: int = 0
    visitors: int = 0
    clicks: int = 0
    bookings: int = 0
    money: dict = field(default_factory=dict)

    @property
    def conversion(self):
        """Asilimia ya wageni waliobonyeza Book."""
        return round(self.clicks * 100 / self.visitors, 1) if self.visitors else 0


def summary(period: Period, hotel=None) -> Summary:
    scans = _events(ScanEvent, period, hotel).aggregate(n=Count("id"), v=Count("visitor_hash", distinct=True))
    bookings = _bookings(period, hotel)
    return Summary(
        scans=scans["n"],
        visitors=scans["v"],
        clicks=_events(BookClick, period, hotel).count(),
        bookings=bookings.count(),
        money=_money_by_currency(bookings),
    )


def daily_series(period: Period, hotel=None) -> list[dict]:
    scans = {
        r["day"]: r for r in _events(ScanEvent, period, hotel).annotate(day=TruncDate("created_at"))
        .values("day").annotate(scans=Count("id"), visitors=Count("visitor_hash", distinct=True))
    }
    clicks = {
        r["day"]: r["clicks"] for r in _events(BookClick, period, hotel).annotate(day=TruncDate("created_at"))
        .values("day").annotate(clicks=Count("id"))
    }
    out = []
    for i in range(period.days):
        day = period.start + timedelta(days=i)
        row = scans.get(day, {})
        out.append({"day": day, "scans": row.get("scans", 0), "visitors": row.get("visitors", 0),
                    "clicks": clicks.get(day, 0)})
    return out


def hotel_rows(period: Period, include_inactive=True) -> list[dict]:
    """Mstari mmoja kwa kila hoteli: scans, wageni, clicks, bookings, mauzo na gawio."""
    scans = {r["hotel_id"]: r for r in _events(ScanEvent, period).values("hotel_id")
             .annotate(scans=Count("id"), visitors=Count("visitor_hash", distinct=True))}
    clicks = dict(_events(BookClick, period).exclude(hotel=None).values("hotel_id")
                  .annotate(n=Count("id")).values_list("hotel_id", "n"))
    money = defaultdict(dict)
    counts = defaultdict(int)
    for r in _bookings(period).values("hotel_id", "currency").annotate(
            amount=Sum("amount"), commission=Sum("commission_amount"), n=Count("id")):
        money[r["hotel_id"]][r["currency"]] = r
        counts[r["hotel_id"]] += r["n"]

    hotels = Hotel.objects.all() if include_inactive else Hotel.objects.filter(is_active=True)
    rows = []
    for h in hotels.order_by("ref_code"):
        s = scans.get(h.pk, {})
        visitors = s.get("visitors", 0)
        rows.append({
            "hotel": h, "scans": s.get("scans", 0), "visitors": visitors, "clicks": clicks.get(h.pk, 0),
            "conversion": round(clicks.get(h.pk, 0) * 100 / visitors, 1) if visitors else 0,
            "bookings": counts.get(h.pk, 0), "money": money.get(h.pk, {}),
        })
    return rows


def top_services(period: Period, hotel=None, limit=8) -> list[dict]:
    return list(_events(BookClick, period, hotel).values("label").annotate(n=Count("id")).order_by("-n", "label")[:limit])


def device_split(period: Period, hotel=None) -> dict:
    rows = _events(ScanEvent, period, hotel).values("device").annotate(n=Count("id"))
    return {r["device"] or "unknown": r["n"] for r in rows}


def totals_by_currency(rows) -> dict:
    total = defaultdict(lambda: {"amount": Decimal(0), "commission": Decimal(0), "n": 0})
    for row in rows:
        for cur, r in row["money"].items():
            total[cur]["amount"] += r["amount"] or 0
            total[cur]["commission"] += r["commission"] or 0
            total[cur]["n"] += r["n"]
    return dict(sorted(total.items()))


def lifetime_counts() -> dict:
    return Hotel.objects.aggregate(total=Count("id"), active=Count("id", filter=Q(is_active=True)))


def previous(period: Period) -> Period:
    """Kipindi cha urefu ule ule kilichotangulia (kwa kulinganisha ↑/↓ kwenye dashboard)."""
    end = period.start - timedelta(days=1)
    return Period(end - timedelta(days=period.days - 1), end, period.key, "Previous period")


def change(now: int, before: int) -> dict | None:
    """Mabadiliko kwa asilimia dhidi ya kipindi kilichopita; None kama hakuna cha kulinganisha."""
    if not before:
        return {"pct": None, "up": True, "new": bool(now)} if now else None
    pct = round((now - before) * 100 / before)
    return {"pct": abs(pct), "up": pct >= 0, "new": False}


def recent_activity(limit=8) -> list[dict]:
    """Matukio ya karibuni (scan, Book, booking) kwa lugha rahisi, mapya kwanza."""
    items = []
    for s in ScanEvent.objects.filter(is_bot=False).select_related("hotel").order_by("-created_at")[:limit]:
        items.append({"kind": "scan", "at": s.created_at, "hotel": s.hotel,
                      "text": f"A guest scanned the QR{f' on {s.device}' if s.device else ''}"})
    for c in BookClick.objects.filter(is_bot=False).select_related("hotel").order_by("-created_at")[:limit]:
        items.append({"kind": "click", "at": c.created_at, "hotel": c.hotel, "text": f"Tapped Book · {c.label}"})
    for b in Booking.objects.select_related("hotel").order_by("-created_at")[:limit]:
        items.append({"kind": "booking", "at": b.created_at, "hotel": b.hotel, "text": f"Booking recorded · {b.service_label}",
                      "amount": b.amount, "currency": b.currency, "status": b.status})
    return sorted(items, key=lambda i: i["at"], reverse=True)[:limit]
