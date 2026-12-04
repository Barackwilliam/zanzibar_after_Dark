"""Ripoti za Excel: ripoti ya gawio ya mwezi na scans ghafi."""

from io import BytesIO

from django.http import HttpResponse
from django.utils import timezone
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from apps.analytics.models import BookClick, ScanEvent
from apps.bookings.models import Booking

HEADER_FILL = PatternFill("solid", fgColor="0D1830")
HEADER_FONT = Font(bold=True, color="FFFFFF")
XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


def _sheet(wb, title, headers, rows, widths=None, first=False):
    ws = wb.active if first else wb.create_sheet()
    ws.title = title
    ws.append(headers)
    for cell in ws[1]:
        cell.fill, cell.font, cell.alignment = HEADER_FILL, HEADER_FONT, Alignment(vertical="center")
    for row in rows:
        ws.append(row)
    for i, h in enumerate(headers, start=1):
        ws.column_dimensions[get_column_letter(i)].width = (widths or {}).get(h, max(12, len(h) + 4))
    ws.freeze_panes = "A2"
    return ws


def _response(wb, filename):
    buffer = BytesIO()
    wb.save(buffer)
    response = HttpResponse(buffer.getvalue(), content_type=XLSX)
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    return response


def monthly_report(period, rows, totals):
    wb = Workbook()
    currencies = sorted({c for r in rows for c in r["money"]} | set(totals)) or ["USD"]
    headers = ["Ref", "Hotel", "Area", "Commission %", "Scans", "Unique visitors", "Book clicks", "Bookings"]
    for cur in currencies:
        headers += [f"Sales {cur}", f"Commission due {cur}"]
    data = []
    for r in rows:
        h = r["hotel"]
        line = [h.ref_code, h.name, h.area, float(h.commission_rate), r["scans"], r["visitors"], r["clicks"],
                r["bookings"]]
        for cur in currencies:
            m = r["money"].get(cur, {})
            line += [float(m.get("amount") or 0), float(m.get("commission") or 0)]
        data.append(line)
    total = ["", "TOTAL", "", "", sum(r["scans"] for r in rows), sum(r["visitors"] for r in rows),
             sum(r["clicks"] for r in rows), sum(r["bookings"] for r in rows)]
    for cur in currencies:
        t = totals.get(cur, {})
        total += [float(t.get("amount") or 0), float(t.get("commission") or 0)]
    data.append(total)
    ws = _sheet(wb, f"Summary {period.start:%Y-%m}", headers, data, {"Hotel": 30, "Area": 18}, first=True)
    for cell in ws[ws.max_row]:
        cell.font = Font(bold=True)

    bookings = (Booking.objects.filter(service_date__gte=period.start, service_date__lte=period.end)
                .select_related("hotel").order_by("service_date", "id"))
    _sheet(wb, "Bookings", ["Date", "Ref", "Hotel", "Service", "Guest", "Guests", "Status", "Currency", "Amount",
                            "Commission %", "Commission"],
           [[b.service_date, b.hotel.ref_code, b.hotel.name, b.service_label, b.guest_name, b.guests, b.status,
             b.currency, float(b.amount), float(b.commission_rate), float(b.commission_amount)] for b in bookings],
           {"Hotel": 28, "Service": 36, "Guest": 20})
    return _response(wb, f"zanzibar-after-dark-report-{period.start:%Y-%m}.xlsx")


def raw_events(period):
    wb = Workbook()
    tz_naive = lambda dt: timezone.localtime(dt).replace(tzinfo=None)  # Excel haikubali timezone
    scans = (ScanEvent.objects.filter(is_bot=False, created_at__gte=period.start_dt, created_at__lt=period.end_dt)
             .select_related("hotel").order_by("created_at"))
    _sheet(wb, "Scans", ["Date & time", "Ref", "Hotel", "Device", "Visitor (daily id)"],
           [[tz_naive(s.created_at), s.hotel.ref_code, s.hotel.name, s.device, s.visitor_hash[:10]]
            for s in scans.iterator()], {"Date & time": 20, "Hotel": 30, "Visitor (daily id)": 18}, first=True)
    clicks = (BookClick.objects.filter(is_bot=False, created_at__gte=period.start_dt, created_at__lt=period.end_dt)
              .select_related("hotel").order_by("created_at"))
    _sheet(wb, "Book clicks", ["Date & time", "Ref", "Hotel", "Service", "Device", "Visitor (daily id)"],
           [[tz_naive(c.created_at), c.hotel.ref_code if c.hotel else "WEB", c.hotel.name if c.hotel else "Direct",
             c.label, c.device, c.visitor_hash[:10]] for c in clicks.iterator()],
           {"Date & time": 20, "Hotel": 30, "Service": 40, "Visitor (daily id)": 18})
    for ws in wb.worksheets:
        for cell in ws["A"][1:]:
            cell.number_format = "yyyy-mm-dd hh:mm"
    return _response(wb, f"zanzibar-after-dark-activity-{period.start}-{period.end}.xlsx")
