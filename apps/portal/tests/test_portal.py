import shutil
import tempfile
import zipfile
from datetime import timedelta
from decimal import Decimal
from io import BytesIO

from django.contrib.auth.models import User
from django.core.cache import cache
from django.test import TestCase, override_settings
from django.utils import timezone
from openpyxl import load_workbook

from apps.analytics.models import BookClick, ScanEvent
from apps.bookings.models import Booking
from apps.catalog.models import Category, Experience, Price, PriceLevel
from apps.hotels.models import Hotel
from apps.portal import stats


class PortalTestCase(TestCase):
    def setUp(self):
        cache.clear()
        media = tempfile.mkdtemp()  # files za QR zinazohifadhiwa zisiingie kwenye media/ halisi
        self.addCleanup(shutil.rmtree, media, ignore_errors=True)
        override = override_settings(MEDIA_ROOT=media)
        override.enable()
        self.addCleanup(override.disable)
        self.admin = User.objects.create_user("boss", password="Strong-Pass-123", is_staff=True)
        self.client.force_login(self.admin)
        self.hotel = Hotel.objects.create(name="Coral Bay", commission_rate=Decimal("10"))
        self.safari = Category.objects.create(name="Safari")


class AccessTests(TestCase):
    def setUp(self):
        cache.clear()

    def test_anonymous_is_redirected_to_login(self):
        response = self.client.get("/portal/")
        self.assertRedirects(response, "/portal/login/?next=/portal/")

    def test_non_staff_cannot_log_in(self):
        User.objects.create_user("guest", password="Strong-Pass-123")
        response = self.client.post("/portal/login/", {"username": "guest", "password": "Strong-Pass-123"})
        self.assertContains(response, "not allowed")
        self.assertEqual(self.client.get("/portal/").status_code, 302)

    def test_login_is_locked_after_repeated_failures(self):
        User.objects.create_user("boss", password="Strong-Pass-123", is_staff=True)
        for _ in range(5):
            self.client.post("/portal/login/", {"username": "boss", "password": "wrong"})
        response = self.client.post("/portal/login/", {"username": "boss", "password": "Strong-Pass-123"})
        self.assertEqual(response.status_code, 429)
        self.assertEqual(self.client.get("/portal/").status_code, 302)

    def test_staff_login_works(self):
        User.objects.create_user("boss", password="Strong-Pass-123", is_staff=True)
        response = self.client.post("/portal/login/", {"username": "boss", "password": "Strong-Pass-123"})
        self.assertRedirects(response, "/portal/")


class PageTests(PortalTestCase):
    def test_all_pages_render(self):
        Booking.objects.create(hotel=self.hotel, service_label="Safari", amount=Decimal("100"))
        for url in ["/portal/", "/portal/?range=7d", "/portal/?range=custom&start=2026-01-01&end=2026-01-31",
                    "/portal/hotels/", f"/portal/hotels/{self.hotel.pk}/", "/portal/hotels/new/",
                    f"/portal/hotels/{self.hotel.pk}/edit/", "/portal/services/", "/portal/appearance/",
                    "/portal/appearance/settings/", "/portal/appearance/themes/new/", "/portal/bookings/",
                    "/portal/bookings/new/", "/portal/reports/", "/portal/reports/?month=2026-02", "/portal/password/"]:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 200)

    def test_create_hotel_generates_codes_and_qr(self):
        response = self.client.post("/portal/hotels/new/", {"name": "Sunset Villas", "area": "Paje",
                                                            "commission_rate": "12.5", "is_active": "on"})
        hotel = Hotel.objects.get(name="Sunset Villas")
        self.assertRedirects(response, f"/portal/hotels/{hotel.pk}/")
        self.assertEqual(hotel.ref_code, "ZAD-H002")
        for kind, ctype in [("svg", "image/svg+xml"), ("png", "image/png"), ("card", "image/png"),
                            ("pdf", "application/pdf"), ("poster", "application/pdf"),
                            ("poster-preview", "image/webp")]:
            r = self.client.get(f"/portal/hotels/{hotel.pk}/qr/{kind}/")
            self.assertEqual((r.status_code, r["Content-Type"]), (200, ctype))
        self.assertEqual(self.client.get(f"/portal/hotels/{hotel.pk}/qr/exe/").status_code, 404)

    @override_settings(PUBLIC_BASE_URL="https://zanzibarafterdark.com")
    def test_qr_svg_encodes_permanent_url(self):
        from apps.portal.qr import hotel_url

        self.assertEqual(hotel_url(self.hotel), f"https://zanzibarafterdark.com/h/{self.hotel.qr_token}")

    def test_poster_is_a4_at_300dpi_and_qr_has_quiet_zone(self):
        from apps.core.models import SiteSettings
        from apps.portal import qr

        image = qr.poster(self.hotel, SiteSettings.load())
        self.assertEqual(image.size, qr.A4)
        code = qr.qr_image(self.hotel, size=600).convert("L")
        # ukingo mweupe (quiet zone) lazima ubaki ili kamera ziweze kuipata QR
        self.assertEqual(min(code.crop((0, 0, 600, 40)).getdata()), 255)

    def test_qr_pack_contains_active_hotels_only(self):
        Hotel.objects.create(name="Paused Inn", is_active=False)
        r = self.client.get("/portal/hotels/qr-pack.zip")
        names = zipfile.ZipFile(BytesIO(r.content)).namelist()
        self.assertIn("cards-A6/ZAD-H001-coral-bay-card.pdf", names)
        self.assertIn("posters-A4/ZAD-H001-coral-bay-poster-A4.pdf", names)
        self.assertFalse(any("paused" in n for n in names))

    def test_qr_pack_is_prepared_hotel_by_hotel_then_served_from_storage(self):
        from apps.core.models import SiteSettings
        from apps.portal import qr

        page = self.client.get("/portal/hotels/qr-pack/")
        self.assertContains(page, f'data-warm="/portal/hotels/{self.hotel.pk}/qr-warm/"')
        self.assertEqual(self.client.get(f"/portal/hotels/{self.hotel.pk}/qr-warm/").status_code, 405)
        self.assertEqual(self.client.post(f"/portal/hotels/{self.hotel.pk}/qr-warm/").json()["ref"], "ZAD-H001")
        self.assertContains(self.client.get("/portal/hotels/qr-pack/"), "All files are ready.")
        site = SiteSettings.load()
        self.assertTrue(qr.is_cached(self.hotel, site, "poster", "pdf"))
        # Jina likibadilika poster inatengenezwa upya (alama mpya), na ya zamani inafutwa
        old = qr.fingerprint(self.hotel, site)
        self.hotel.name = "Coral Bay Resort"
        self.hotel.save()
        self.assertNotEqual(qr.fingerprint(self.hotel, site), old)
        self.assertFalse(qr.is_cached(self.hotel, site, "poster", "pdf"))
        qr.get_file(self.hotel, site, "poster")
        self.assertFalse(qr.is_cached(self.hotel, site, "poster", "pdf", fp=old))

    def test_service_detail_page_is_edited_in_the_portal(self):
        form = self.client.get(f"/portal/services/categories/{self.safari.pk}/")
        self.assertContains(form, "Guest detail page")
        data = {"name": "Safari", "currency": "USD", "sort_order": 0, "is_active": "on",
                "tagline": "Into the wild", "highlights": "Big five\nPrivate guide", "faq": "How long? | One day"}
        r = self.client.post(f"/portal/services/categories/{self.safari.pk}/", data)
        self.assertRedirects(r, "/portal/services/")
        page = self.client.get(f"/h/direct/{self.safari.slug}/")
        for text in ["Into the wild"]:
            self.assertContains(page, text)

    def test_package_prices_are_edited_in_a_grid(self):
        pkg = Experience.objects.create(category=self.safari, name="Serengeti")
        lv = PriceLevel.objects.get(name="Budget")  # imewekwa na migration 0005
        url = f"/portal/services/experiences/{pkg.pk}/prices/"
        page = self.client.get(url)
        self.assertContains(page, "Budget")
        self.assertContains(page, f'name="high_6_{lv.pk}"')  # safu za mwanzo: watu 2-6
        r = self.client.post(url, {f"high_2_{lv.pk}": "1290", f"low_2_{lv.pk}": "1030", f"high_3_{lv.pk}": "1060"})
        self.assertRedirects(r, "/portal/services/")
        self.assertEqual(Price.objects.get(people=2).low, Decimal("1030"))
        self.assertIsNone(Price.objects.get(people=3).low)
        # kisanduku kitupu kinafuta bei; safu mpya inaongezwa
        r = self.client.post(url, {f"high_2_{lv.pk}": "1300", "add_people": "8"})
        self.assertRedirects(r, url)
        self.assertEqual(list(Price.objects.values_list("people", "high")), [(2, Decimal("1300.00"))])
        self.assertContains(self.client.get(url), f'name="high_2_{lv.pk}"')
        # low bila high = kosa
        r = self.client.post(url, {f"low_2_{lv.pk}": "900"})
        self.assertContains(r, "Add the high season price too.")
        self.assertContains(self.client.get("/portal/services/"), "Accommodation levels")
        self.assertEqual(self.client.get("/portal/services/levels/new/").status_code, 200)

    def test_hotel_with_bookings_cannot_be_deleted(self):
        Booking.objects.create(hotel=self.hotel, service_label="Safari", amount=Decimal("100"))
        self.client.post(f"/portal/hotels/{self.hotel.pk}/delete/")
        self.assertTrue(Hotel.objects.filter(pk=self.hotel.pk).exists())

    def test_booking_form_fills_label_and_commission(self):
        r = self.client.post("/portal/bookings/new/", {
            "hotel": self.hotel.pk, "category": self.safari.pk, "guests": 2, "service_date": "2026-11-20",
            "amount": "250", "currency": "USD", "status": "confirmed"})
        self.assertRedirects(r, "/portal/bookings/")
        booking = Booking.objects.get()
        self.assertEqual((booking.service_label, booking.commission_amount, booking.created_by),
                         ("Safari", Decimal("25.00"), self.admin))

    def test_booking_form_requires_some_service(self):
        r = self.client.post("/portal/bookings/new/", {"hotel": self.hotel.pk, "guests": 1, "service_date": "2026-11-20",
                                                       "amount": "10", "currency": "USD", "status": "confirmed"})
        self.assertContains(r, "Choose a service")
        self.assertFalse(Booking.objects.exists())


class StatsAndExportTests(PortalTestCase):
    def setUp(self):
        super().setUp()
        other = Hotel.objects.create(name="Other", commission_rate=Decimal("20"))
        for visitor in ["a", "a", "b"]:
            ScanEvent.objects.create(hotel=self.hotel, visitor_hash=visitor, device="mobile")
        ScanEvent.objects.create(hotel=self.hotel, visitor_hash="bot", is_bot=True)
        old = ScanEvent.objects.create(hotel=self.hotel, visitor_hash="old")
        ScanEvent.objects.filter(pk=old.pk).update(created_at=timezone.now() - timedelta(days=60))
        BookClick.objects.create(hotel=self.hotel, category=self.safari, label="Safari", visitor_hash="a")
        today = timezone.localdate()
        Booking.objects.create(hotel=self.hotel, service_label="Safari", amount=Decimal("100"), service_date=today)
        Booking.objects.create(hotel=other, service_label="Safari", amount=Decimal("50"), service_date=today)
        Booking.objects.create(hotel=other, service_label="Safari", amount=Decimal("999"), service_date=today,
                               status=Booking.STATUS_CANCELLED)
        self.period = stats.Period(today - timedelta(days=29), today)

    def test_summary_excludes_bots_old_events_and_cancelled(self):
        s = stats.summary(self.period)
        self.assertEqual((s.scans, s.visitors, s.clicks, s.bookings), (3, 2, 1, 2))
        self.assertEqual(s.conversion, 50.0)
        self.assertEqual(s.money["USD"]["amount"], Decimal("150"))

    def test_hotel_rows_and_commission_totals(self):
        rows = {r["hotel"].name: r for r in stats.hotel_rows(self.period)}
        self.assertEqual(rows["Coral Bay"]["money"]["USD"]["commission"], Decimal("10.00"))
        self.assertEqual(rows["Other"]["money"]["USD"]["commission"], Decimal("10.00"))
        totals = stats.totals_by_currency(rows.values())
        self.assertEqual(totals["USD"]["commission"], Decimal("20.00"))

    def test_daily_series_has_every_day(self):
        series = stats.daily_series(self.period)
        self.assertEqual(len(series), 30)
        self.assertEqual(series[-1]["scans"], 3)

    def test_monthly_pdf_report_and_hotel_statement(self):
        month = f"{timezone.localdate():%Y-%m}"
        r = self.client.get(f"/portal/reports/report.pdf?month={month}")
        self.assertEqual(r["Content-Type"], "application/pdf")
        self.assertTrue(r.content.startswith(b"%PDF-1.4") and r.content.rstrip().endswith(b"%%EOF"))
        self.assertIn(b"Coral Bay", r.content)  # maandishi ni ya kweli (vector), si picha
        self.assertIn(b"$15", r.content)  # gawio lote: 10 + 10 ... + jumla
        r = self.client.get(f"/portal/reports/report.pdf?month={month}&hotel={self.hotel.pk}")
        self.assertIn(f"{self.hotel.ref_code}-statement-{month}.pdf", r["Content-Disposition"])
        self.assertNotIn(b"(Other)", r.content)
        self.assertEqual(self.client.get("/portal/reports/report.pdf?hotel=99999").status_code, 404)

    def test_monthly_excel_report(self):
        r = self.client.get(f"/portal/reports/export.xlsx?month={timezone.localdate():%Y-%m}")
        wb = load_workbook(BytesIO(r.content))
        summary = wb.worksheets[0]
        header = [c.value for c in summary[1]]
        self.assertIn("Commission due USD", header)
        last = [c.value for c in summary[summary.max_row]]
        self.assertEqual(last[1], "TOTAL")
        self.assertEqual(last[header.index("Commission due USD")], 20.0)
        self.assertEqual(wb["Bookings"].max_row, 4)  # header + 3 (pamoja na iliyofutwa, ina status yake)

    def test_activity_excel_export(self):
        r = self.client.get("/portal/activity.xlsx?range=30d")
        wb = load_workbook(BytesIO(r.content))
        self.assertEqual(wb["Scans"].max_row, 4)  # header + scans 3 za binadamu
        self.assertEqual(wb["Book clicks"].max_row, 2)
