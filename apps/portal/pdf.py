"""Ripoti ya mwezi kwa PDF, bila library ya ziada.

PDF ya vector (A4 mlalo) inayotumia fonts za ndani za PDF (Helvetica), kwa hiyo ni ndogo,
maandishi yanaweza kunakiliwa na inachapishika vizuri. Logo inawekwa kama JPEG.
"""

from io import BytesIO

from django.contrib.staticfiles import finders
from django.http import HttpResponse
from django.utils import timezone
from PIL import Image

from apps.bookings.models import Booking
from apps.guest.templatetags.guest_tags import money

from .pdf_metrics import HELVETICA, HELVETICA_BOLD

W, H = 842, 595  # A4 mlalo (points)
M = 36  # pambizo
NAVY, INK, MUTE, LINE = (0.043, 0.078, 0.149), (0.07, 0.09, 0.13), (0.42, 0.47, 0.55), (0.86, 0.88, 0.91)
CYAN, ZEBRA, WHITE = (0.11, 0.78, 0.94), (0.965, 0.973, 0.984), (1, 1, 1)


def _enc(text) -> bytes:
    return str(text).encode("cp1252", "replace")


def text_width(text, size, bold=False) -> float:
    table = HELVETICA_BOLD if bold else HELVETICA
    return sum(table[c - 32] if 32 <= c < 256 else 556 for c in _enc(text)) * size / 1000


def fit(text, size, width, bold=False) -> str:
    text = str(text)
    if text_width(text, size, bold) <= width:
        return text
    while text and text_width(text + "…", size, bold) > width:
        text = text[:-1]
    return text.rstrip() + "…"


class Canvas:
    """Kurasa za PDF; y inahesabiwa kutoka JUU ya ukurasa ili kurahisisha mpangilio."""

    def __init__(self):
        self.pages: list[list[str]] = []
        self.logo = self._logo()

    @staticmethod
    def _logo():
        path = finders.find("brand/logo-128.webp")
        if not path:
            return None
        image = Image.open(path).convert("RGBA")
        bg = Image.new("RGB", image.size, tuple(int(c * 255) for c in NAVY))
        bg.paste(image, mask=image.split()[3])
        buffer = BytesIO()
        bg.save(buffer, "JPEG", quality=90)
        return bg.size, buffer.getvalue()

    def new_page(self):
        self.pages.append([])

    def _op(self, op: str):
        self.pages[-1].append(op)

    def rect(self, x, y, w, h, fill):
        self._op(f"{fill[0]:.3f} {fill[1]:.3f} {fill[2]:.3f} rg {x:.2f} {H - y - h:.2f} {w:.2f} {h:.2f} re f")

    def line(self, x1, y1, x2, y2, color=LINE, width=0.6):
        self._op(f"{color[0]:.3f} {color[1]:.3f} {color[2]:.3f} RG {width} w {x1:.2f} {H - y1:.2f} m {x2:.2f} {H - y2:.2f} l S")

    def text(self, x, y, value, size=9, bold=False, color=INK, align="left", width=None):
        value = fit(value, size, width, bold) if width else str(value)
        if align == "right":
            x -= text_width(value, size, bold)
        elif align == "center":
            x -= text_width(value, size, bold) / 2
        raw = _enc(value).replace(b"\\", b"\\\\").replace(b"(", b"\\(").replace(b")", b"\\)").decode("latin-1")
        font = "F2" if bold else "F1"
        self._op(f"BT {color[0]:.3f} {color[1]:.3f} {color[2]:.3f} rg /{font} {size} Tf {x:.2f} {H - y:.2f} Td ({raw}) Tj ET")

    def image(self, x, y, w, h):
        if self.logo:
            self._op(f"q {w:.2f} 0 0 {h:.2f} {x:.2f} {H - y - h:.2f} cm /Logo Do Q")

    def render(self) -> bytes:
        objects: list[bytes] = []

        def add(body: bytes) -> int:
            objects.append(body)
            return len(objects)

        catalog = add(b"")  # inajazwa mwisho
        pages_id = add(b"")
        f1 = add(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>")
        f2 = add(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>")
        xobj = ""
        if self.logo:
            (lw, lh), data = self.logo
            logo = add(b"<< /Type /XObject /Subtype /Image /Width %d /Height %d /ColorSpace /DeviceRGB "
                       b"/BitsPerComponent 8 /Filter /DCTDecode /Length %d >>\nstream\n" % (lw, lh, len(data))
                       + data + b"\nendstream")
            xobj = f" /XObject << /Logo {logo} 0 R >>"
        kids = []
        for ops in self.pages:
            stream = "\n".join(ops).encode("latin-1")
            content = add(b"<< /Length %d >>\nstream\n" % len(stream) + stream + b"\nendstream")
            kids.append(add(
                f"<< /Type /Page /Parent {pages_id} 0 R /MediaBox [0 0 {W} {H}] /Contents {content} 0 R "
                f"/Resources << /Font << /F1 {f1} 0 R /F2 {f2} 0 R >>{xobj} >> >>".encode()))
        objects[catalog - 1] = f"<< /Type /Catalog /Pages {pages_id} 0 R >>".encode()
        objects[pages_id - 1] = (f"<< /Type /Pages /Count {len(kids)} /Kids ["
                                 + " ".join(f"{k} 0 R" for k in kids) + "] >>").encode()

        out = BytesIO()
        out.write(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
        offsets = []
        for number, body in enumerate(objects, start=1):
            offsets.append(out.tell())
            out.write(b"%d 0 obj\n" % number + body + b"\nendobj\n")
        xref = out.tell()
        out.write(b"xref\n0 %d\n0000000000 65535 f \n" % (len(objects) + 1))
        for offset in offsets:
            out.write(b"%010d 00000 n \n" % offset)
        out.write(b"trailer\n<< /Size %d /Root %d 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objects) + 1, catalog, xref))
        return out.getvalue()


class Report:
    """Mpangilio wa ripoti: kichwa, KPI, majedwali yanayoendelea kurasa mpya yenyewe."""

    def __init__(self, title, subtitle):
        self.c = Canvas()
        self.title, self.subtitle = title, subtitle
        self.y = 0
        self._page()

    def _page(self):
        c = self.c
        c.new_page()
        c.rect(0, 0, W, 70, NAVY)
        c.rect(0, 70, W, 2.5, CYAN)
        c.image(M, 15, 40, 40)
        c.text(M + 52, 32, "ZANZIBAR AFTER DARK", 8, True, CYAN)
        c.text(M + 52, 50, self.title, 16, True, WHITE)
        c.text(W - M, 32, self.subtitle, 10, True, WHITE, "right")
        c.text(W - M, 50, f"Generated {timezone.localtime():%d %b %Y, %H:%M}", 8, False, (0.7, 0.76, 0.84), "right")
        self.y = 98

    def ensure(self, height):
        if self.y + height > H - 40:
            self._page()
            return True
        return False

    def kpis(self, items):
        """items = [(lebo, thamani, maelezo)]"""
        if not items:
            return
        gap = 10
        width = (W - 2 * M - gap * (len(items) - 1)) / len(items)
        for i, (label, value, note) in enumerate(items):
            x = M + i * (width + gap)
            self.c.rect(x, self.y, width, 54, ZEBRA)
            self.c.rect(x, self.y, 3, 54, CYAN)
            self.c.text(x + 12, self.y + 16, label.upper(), 7, True, MUTE, width=width - 20)
            self.c.text(x + 12, self.y + 35, value, 15, True, INK, width=width - 20)
            self.c.text(x + 12, self.y + 47, note, 7, False, MUTE, width=width - 20)
        self.y += 72

    def heading(self, text, note=""):
        self.ensure(60)
        self.c.text(M, self.y + 4, text, 12, True)
        if note:
            self.c.text(W - M, self.y + 4, note, 8, False, MUTE, "right")
        self.y += 14

    def table(self, columns, rows, total=None, empty="Nothing to show."):
        """columns = [(kichwa, upana, 'left'|'right')]; kila seli inaweza kuwa na mistari kadhaa (list)."""
        def header():
            self.c.rect(M, self.y, W - 2 * M, 20, NAVY)
            x = M
            for title, width, align in columns:
                tx = x + width - 6 if align == "right" else x + 6
                self.c.text(tx, self.y + 13.5, title.upper(), 7, True, WHITE, align)
                x += width
            self.y += 20

        def line(cells, bold=False, shade=False):
            lines = max(len(cell) if isinstance(cell, list) else 1 for cell in cells)
            height = 8 + 11 * lines
            if self.ensure(height + 20):
                header()
            if shade:
                self.c.rect(M, self.y, W - 2 * M, height, ZEBRA)
            x = M
            for (title, width, align), cell in zip(columns, cells):
                values = cell if isinstance(cell, list) else [cell]
                for i, value in enumerate(values):
                    tx = x + width - 6 if align == "right" else x + 6
                    self.c.text(tx, self.y + 13 + 11 * i, value, 8.5, bold, INK, align, width - 12)
                x += width
            self.y += height
            self.c.line(M, self.y, W - M, self.y)

        header()
        if not rows:
            self.c.text(W / 2, self.y + 18, empty, 9, False, MUTE, "center")
            self.y += 30
        for i, cells in enumerate(rows):
            line(cells, shade=i % 2 == 1)
        if total:
            line(total, bold=True)
            self.c.line(M, self.y, W - M, self.y, INK, 1)
        self.y += 22

    def note(self, text):
        self.ensure(20)
        self.c.text(M, self.y, text, 7.5, False, MUTE)
        self.y += 14

    def response(self, filename):
        pages = self.c.pages
        for number, ops in enumerate(pages, start=1):
            self.c.pages = [ops]
            self.c.text(M, H - 18, "Zanzibar After Dark · Confidential partner report", 7, False, MUTE)
            self.c.text(W - M, H - 18, f"Page {number} of {len(pages)}", 7, False, MUTE, "right")
        self.c.pages = pages
        response = HttpResponse(self.c.render(), content_type="application/pdf")
        response["Content-Disposition"] = f'attachment; filename="{filename}"'
        return response


def _rate(value) -> str:
    return f"{float(value):g}%"


def _money_lines(money_map, key):
    return [money(m[key], cur) for cur, m in sorted(money_map.items())] or ["–"]


def _kpis(rows, totals):
    items = [("Bookings", str(sum(r["bookings"] for r in rows)), "Confirmed this month"),
             ("Unique visitors", str(sum(r["visitors"] for r in rows)), f"{sum(r['scans'] for r in rows)} QR scans")]
    for cur, t in totals.items():
        items += [(f"Sales {cur}", money(t["amount"], cur), f"{t['n']} booking{'s' if t['n'] != 1 else ''}"),
                  (f"Commission {cur}", money(t["commission"], cur), "Owed to partner hotels")]
    return items[:6]


def _bookings_table(report, period, hotel=None):
    qs = Booking.objects.filter(service_date__gte=period.start, service_date__lte=period.end).select_related("hotel")
    if hotel:
        qs = qs.filter(hotel=hotel)
    bookings = list(qs.order_by("service_date", "id"))
    report.heading("Booking details", f"{len(bookings)} record{'s' if len(bookings) != 1 else ''}")
    columns = [("Date", 62, "left"), ("Ref", 68, "left"), ("Hotel", 140, "left"), ("Service", 196, "left"),
               ("Guest", 104, "left"), ("Status", 64, "left"), ("Amount", 72, "right"), ("Commission", 64, "right")]
    report.table(columns, [
        [f"{b.service_date:%d %b}", b.hotel.ref_code, b.hotel.name, b.service_label,
         (b.guest_name or "–") + (f" ({b.guests})" if b.guests > 1 else ""), b.get_status_display(),
         money(b.amount, b.currency),
         money(b.commission_amount, b.currency) if b.status == Booking.STATUS_CONFIRMED else "–"]
        for b in bookings
    ], empty="No bookings recorded this month.")


def monthly_report(period, rows, totals):
    report = Report("Monthly commission report", period.label)
    report.kpis(_kpis(rows, totals))
    report.heading("Partner hotels", f"{len(rows)} hotel{'s' if len(rows) != 1 else ''}")
    columns = [("Ref", 66, "left"), ("Hotel", 170, "left"), ("Area", 96, "left"), ("Scans", 52, "right"),
               ("Visitors", 58, "right"), ("Clicks", 52, "right"), ("Bookings", 60, "right"),
               ("Sales", 80, "right"), ("Rate", 46, "right"), ("Commission due", 90, "right")]
    data = [[r["hotel"].ref_code, r["hotel"].name, r["hotel"].area or "–", r["scans"], r["visitors"], r["clicks"],
             r["bookings"], _money_lines(r["money"], "amount"), _rate(r["hotel"].commission_rate),
             _money_lines(r["money"], "commission")] for r in rows]
    total = ["", "TOTAL", "", sum(r["scans"] for r in rows), sum(r["visitors"] for r in rows),
             sum(r["clicks"] for r in rows), sum(r["bookings"] for r in rows), _money_lines(totals, "amount"), "",
             _money_lines(totals, "commission")]
    report.table(columns, data, total, empty="No hotels yet.")
    report.note("Commission uses the rate saved on each booking, so changing a hotel's rate never changes past reports.")
    _bookings_table(report, period)
    return report.response(f"zanzibar-after-dark-report-{period.start:%Y-%m}.pdf")


def hotel_statement(period, row):
    """Taarifa ya hoteli moja (ya kumtumia mshirika)."""
    hotel = row["hotel"]
    report = Report(f"Partner statement · {hotel.name}", f"{period.label} · {hotel.ref_code}")
    report.kpis(_kpis([row], {cur: {**m, "n": m["n"]} for cur, m in sorted(row["money"].items())}))
    report.heading("Summary")
    report.table([("Hotel", 220, "left"), ("Area", 130, "left"), ("Commission rate", 110, "right"),
                  ("Scans", 80, "right"), ("Visitors", 80, "right"), ("Book clicks", 150, "right")],
                 [[hotel.name, hotel.area or "–", _rate(hotel.commission_rate), row["scans"], row["visitors"],
                   row["clicks"]]])
    _bookings_table(report, period, hotel)
    return report.response(f"{hotel.ref_code}-statement-{period.start:%Y-%m}.pdf")
