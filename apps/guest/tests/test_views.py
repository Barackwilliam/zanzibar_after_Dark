from urllib.parse import parse_qs, urlparse

from django.core.cache import cache
from django.test import TestCase, override_settings

from apps.analytics.models import BookClick, ScanEvent
from decimal import Decimal

from apps.catalog.models import Category, Experience, Price, PriceLevel
from apps.core.models import SiteSettings
from apps.guest.stories import editorial_fields
from apps.hotels.models import Hotel

PHONE_UA = "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 Mobile/15E148 Safari/604.1"
BOT_UA = "WhatsApp/2.23.20.0"
DESKTOP_UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36"


class GuestViewTests(TestCase):
    def setUp(self):
        cache.clear()
        site = SiteSettings.load()
        site.whatsapp_number = "255700000000"
        site.save()
        self.hotel = Hotel.objects.create(name="Coral Bay")
        self.excursions = Category.objects.create(name="Zanzibar Excursions")
        self.safari_blue = Experience.objects.create(category=self.excursions, name="Safari Blue Paradise",
                                                     **editorial_fields("safari-blue-paradise"))
        self.transfers = Category.objects.create(name="Transfers")

    def get(self, url, ua=PHONE_UA, **extra):
        return self.client.get(url, HTTP_USER_AGENT=ua, **extra)

    def test_hotel_page_shows_hotel_and_records_scan(self):
        response = self.get(f"/h/{self.hotel.qr_token}")
        self.assertContains(response, "Coral Bay")
        self.assertContains(response, "Safari Blue Paradise")
        self.assertEqual(response["Cache-Control"], "private, no-cache")
        self.assertEqual(response["X-Robots-Tag"], "noindex, nofollow")
        scan = ScanEvent.objects.get()
        self.assertEqual((scan.hotel, scan.device, scan.is_bot), (self.hotel, "mobile", False))

    @override_settings(DEBUG=False)
    def test_scan_page_is_cards_only_on_phone_and_desktop(self):
        url = f"/h/{self.hotel.qr_token}"
        for ua in (PHONE_UA, DESKTOP_UA):
            r = self.get(url, ua=ua)
            self.assertContains(r, 'class="pkg svc"')  # kadi za huduma
            self.assertContains(r, "Safari Blue Paradise")
            self.assertContains(r, "More services")
            for marketing in ("Know the island", 'class="hero"', "Signature experience"):
                self.assertNotContains(r, marketing)  # hakuna sehemu za matangazo
        self.assertContains(self.get(url), f'href="/h/{self.hotel.qr_token}/zanzibar-excursions/safari-blue-paradise/book/"')

    def test_landing_cards_open_detail_pages(self):
        token = self.hotel.qr_token
        for ua in (PHONE_UA, DESKTOP_UA):
            response = self.get(f"/h/{token}", ua=ua)
            self.assertContains(response, f'href="/h/{token}/zanzibar-excursions/safari-blue-paradise/"')
            self.assertContains(response, f'href="/h/{token}/transfers/"')
            self.assertContains(response, 'id="transfers"')  # kitufe cha kundi kinaruka kwenye kadi yake

    @override_settings(DEBUG=False)
    def test_experience_detail_page_is_rich_and_books_with_hotel_ref(self):
        token = self.hotel.qr_token
        response = self.get(f"/h/{token}/zanzibar-excursions/safari-blue-paradise/")
        self.assertContains(response, "<h1 class=\"ptitle\">Safari Blue Paradise</h1>", html=False)
        self.assertContains(response, "Menai Bay")  # maelezo ya editorial
        self.assertContains(response, f'href="/h/{token}/zanzibar-excursions/safari-blue-paradise/book/"')
        self.assertContains(response, "Ref " + self.hotel.ref_code)
        self.assertEqual(response["X-Robots-Tag"], "noindex, nofollow")
        self.assertEqual(ScanEvent.objects.count(), 0)  # ukurasa wa maelezo si scan
        # cache: ombi la pili linarudisha ukurasa ule ule
        self.assertContains(self.get(f"/h/{token}/zanzibar-excursions/safari-blue-paradise/"), "Menai Bay")

    def test_category_detail_lists_trips_and_service_detail_has_fallback(self):
        token = self.hotel.qr_token
        group = self.get(f"/h/{token}/zanzibar-excursions/")
        self.assertContains(group, f'href="/h/{token}/zanzibar-excursions/safari-blue-paradise/"')
        self.assertContains(self.get(f"/h/{token}/transfers/"), f'href="/h/{token}/transfers/book/"')
        Category.objects.create(name="Yoga Retreats", description="Sunrise yoga on the beach.")
        custom = self.get(f"/h/{token}/yoga-retreats/")  # huduma mpya bila maelezo ya editorial
        self.assertContains(custom, "Sunrise yoga on the beach.")
        self.assertContains(self.get("/h/direct/transfers/"), 'href="/h/direct/transfers/book/"')

    def test_detail_page_shows_what_the_client_wrote(self):
        Experience.objects.filter(pk=self.safari_blue.pk).update(
            tagline="Our own words", story="First paragraph.\r\n\r\nSecond paragraph.",
            highlights="- Private dhow\nFresh fish", itinerary="Morning | Leave\nJust a note",
            facts="Duration | Full day\nbroken line", faq="Kids? | Yes, welcome", included="", bring="")
        r = self.get(f"/h/{self.hotel.qr_token}/zanzibar-excursions/safari-blue-paradise/")
        for text in ["Our own words", "<p>First paragraph.</p>", "Second paragraph.",
                     "<b>Morning</b>", "Just a note", "<dd>Full day</dd>"]:
            self.assertContains(r, text, html=False)
        self.assertNotContains(r, "Menai Bay")
        self.assertNotContains(r, "broken line")
        self.assertNotContains(r, "Usually included")  # sehemu tupu inafichwa

    def make_package(self):
        safari = Category.objects.create(name="Safari", headline="Northern Circuit Safaris",
                                         facts="High season | 1 Jun – 31 Oct", faq="What if I cancel? | 90% refund 60+ days before.")
        pkg = Experience.objects.create(category=safari, name="Serengeti & Ngorongoro", duration="3 days",
                                        badge="Best seller", highlights="Great Migration\nUNESCO crater")
        explorer = PriceLevel.objects.get(name="Budget")  # ngazi 3 zinawekwa na migration 0005
        royal = PriceLevel.objects.get(name="Luxury")
        Price.objects.create(experience=pkg, level=explorer, people=2, high=Decimal("1290"), low=Decimal("1030"))
        Price.objects.create(experience=pkg, level=royal, people=2, high=Decimal("2210"), low=Decimal("1770"))
        Price.objects.create(experience=pkg, level=explorer, people=6, high=Decimal("830"), low=Decimal("665"))
        return safari, pkg, royal

    def test_packages_are_listed_first_with_prices_and_book_links(self):
        safari, pkg, _ = self.make_package()
        token = self.hotel.qr_token
        for ua in (PHONE_UA, DESKTOP_UA):
            r = self.get(f"/h/{token}", ua=ua)
            self.assertContains(r, "Northern Circuit Safaris")
            self.assertContains(r, "$665")  # bei ya chini kabisa
            self.assertContains(r, "Best seller")
            self.assertContains(r, f'href="/h/{token}/safari/serengeti-ngorongoro/"')
            html = r.content.decode()
            self.assertLess(html.index("Northern Circuit Safaris"), html.index("Safari Blue Paradise"))  # packages juu
        # kadi ya package inafungua ukurasa wake (bei + fomu ya WhatsApp), kama kwenye design ya mteja
        self.assertContains(self.get(f"/h/{token}/safari/serengeti-ngorongoro/"), f'href="/h/{token}/safari/serengeti-ngorongoro/book/"')

    def test_package_page_has_price_tables_terms_and_booking_form(self):
        safari, pkg, royal = self.make_package()
        r = self.get(f"/h/{self.hotel.qr_token}/safari/serengeti-ngorongoro/")
        for text in ["High season", "Low season", "$1,290", "$1,770", "Luxury", "1 Jun – 31 Oct",
                     "What if I cancel?", f'href="/h/{self.hotel.qr_token}/safari/serengeti-ngorongoro/book/"']:
            self.assertContains(r, text, html=False)
        # ngazi zinachaguliwa kwenye fomu ya booking ya package
        form = self.get(f"/h/{self.hotel.qr_token}/safari/serengeti-ngorongoro/book/")
        self.assertContains(form, f'<option value="{royal.pk}"')
        self.assertContains(form, 'name="nationality"')

    def test_live_route_map_card_and_page(self):
        safari, pkg, _ = self.make_package()
        pkg.itinerary = ("Day 1 | Arusha to Serengeti. Game drive on the way. Overnight in Serengeti.\n"
                         "Day 2 | Serengeti full day. Lions and cheetahs. Overnight in Serengeti.\n"
                         "Day 3 | Ngorongoro to Arusha. Crater game drive.")
        pkg.route = "Arusha > Karatu > Serengeti\nSerengeti\nSerengeti > Ngorongoro Crater > Nowhere > Arusha"
        pkg.save()
        token = self.hotel.qr_token
        route_url = f"/h/{token}/safari/serengeti-ngorongoro/route/"
        for ua in (PHONE_UA, DESKTOP_UA):
            r = self.get(f"/h/{token}", ua=ua)
            self.assertContains(r, f'href="{route_url}"')
            self.assertContains(r, "class=\"rmap-btn\"")
            self.assertContains(r, 'maps/tz-relief.webp')  # ramani halisi ya miinuko
            self.assertContains(r, "Night: Serengeti")
        self.assertContains(self.get(f"/h/{token}/safari/serengeti-ngorongoro/"), f'href="{route_url}"')
        r = self.get(route_url)
        self.assertEqual(r["X-Robots-Tag"], "noindex, nofollow")
        for text in ['id="d1" checked', 'for="d3"', "Day 3 in Google Maps", "Serengeti full day", "animateMotion",
                     "Arusha → Karatu → Serengeti", "Night: Serengeti", "https://www.google.com/maps/dir/?api=1",
                     f'href="/h/{token}/safari/serengeti-ngorongoro/#book"']:
            self.assertContains(r, text)
        self.assertNotContains(r, "Nowhere")  # eneo lisilojulikana linarukwa
        # package bila route: hakuna kitufe, ukurasa wa ramani ni 404
        pkg.route = ""
        pkg.save()
        self.assertNotContains(self.get(f"/h/{token}"), "class=\"rmap-btn\"")
        self.assertEqual(self.get(route_url).status_code, 404)

    def test_booking_form_fills_whatsapp_message(self):
        safari, pkg, royal = self.make_package()
        url = f"/go/{self.hotel.qr_token}/safari/serengeti-ngorongoro/"
        r = self.get(url, data={"level": royal.pk, "people": "2", "date": "2027-07-12", "name": " Anna *Smith* ", "room": "214"})
        target = urlparse(r["Location"])
        self.assertEqual((target.netloc, target.path), ("api.whatsapp.com", "/send"))
        text = parse_qs(target.query)["text"][0]
        self.assertIn("I'd like to book:\n*Serengeti & Ngorongoro*\n_Safari_", text)  # & haukati ujumbe
        self.assertIn("👤 Name: Anna Smith\n🏷️ Level: Luxury", text)  # alama za formatting zinaondolewa
        self.assertIn("👥 People: 2 people\n📅 Start date: Mon 12 Jul 2027", text)
        self.assertIn("💵 Price per person: $2,210 high season · $1,770 low season", text)  # bei halisi (Luxury, watu 2)
        self.assertIn(f"🏨 Staying at: {self.hotel.name} · Room 214\n🔖 Ref: {self.hotel.ref_code}", text)
        self.assertTrue(text.endswith("Please confirm availability and the total price. Thank you!"))
        # thamani mbaya zinapuuzwa, hazivunji ujumbe
        r = self.get(url, data={"level": "999", "people": "abc", "date": "<script>"})
        text = parse_qs(urlparse(r["Location"]).query)["text"][0]
        self.assertNotIn("Level:", text)
        self.assertNotIn("People:", text)
        self.assertNotIn("script", text)

    def test_unknown_or_inactive_detail_is_404(self):
        token = self.hotel.qr_token
        self.assertEqual(self.get(f"/h/{token}/nothing/").status_code, 404)
        self.assertEqual(self.get(f"/h/{token}/zanzibar-excursions/nothing/").status_code, 404)
        self.assertEqual(self.get(f"/h/nope1234/transfers/").status_code, 404)
        self.transfers.is_active = False
        self.transfers.save()
        self.assertEqual(self.get(f"/h/{token}/transfers/").status_code, 404)

    def test_same_visitor_same_day_has_same_hash(self):
        self.get(f"/h/{self.hotel.qr_token}")
        self.get(f"/h/{self.hotel.qr_token}")
        self.assertEqual(ScanEvent.objects.count(), 2)
        self.assertEqual(ScanEvent.objects.values("visitor_hash").distinct().count(), 1)

    def test_bots_and_prefetch_are_flagged_or_ignored(self):
        self.get(f"/h/{self.hotel.qr_token}", ua=BOT_UA)
        self.assertTrue(ScanEvent.objects.get().is_bot)
        self.get(f"/h/{self.hotel.qr_token}", HTTP_SEC_PURPOSE="prefetch")
        self.assertEqual(ScanEvent.objects.count(), 1)

    def test_unknown_token_is_404(self):
        self.assertEqual(self.get("/h/nope1234").status_code, 404)

    def test_inactive_hotel_shows_generic_page_without_scan(self):
        self.hotel.is_active = False
        self.hotel.save()
        response = self.get(f"/h/{self.hotel.qr_token}")
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "Coral Bay")
        self.assertFalse(ScanEvent.objects.exists())

    def test_book_experience_redirects_to_whatsapp_with_hotel_ref(self):
        url = f"/go/{self.hotel.qr_token}/{self.excursions.slug}/{self.safari_blue.slug}/"
        response = self.get(url)
        self.assertEqual(response.status_code, 302)
        target = urlparse(response["Location"])
        self.assertEqual((target.netloc, target.path), ("api.whatsapp.com", "/send"))
        self.assertEqual(parse_qs(target.query)["phone"], ["255700000000"])
        text = parse_qs(target.query)["text"][0]
        self.assertIn("*Safari Blue Paradise*\n_Zanzibar Excursions_", text)
        self.assertIn("🏨 Staying at: Coral Bay", text)
        self.assertNotIn("My booking details", text)  # hakuna fomu = hakuna sehemu tupu
        self.assertIn(f"Ref: {self.hotel.ref_code}", text)
        click = BookClick.objects.get()
        self.assertEqual((click.hotel, click.category, click.experience), (self.hotel, self.excursions, self.safari_blue))

    def test_book_category_and_general_and_direct(self):
        self.get(f"/go/{self.hotel.qr_token}/{self.transfers.slug}/")
        self.get(f"/go/{self.hotel.qr_token}/")
        response = self.get("/go/direct/transfers/")
        self.assertIn("Ref: WEB", parse_qs(urlparse(response["Location"]).query)["text"][0])
        labels = list(BookClick.objects.order_by("id").values_list("label", "hotel_id"))
        self.assertEqual(labels, [("Transfers", self.hotel.pk), ("General enquiry", self.hotel.pk), ("Transfers", None)])

    def test_book_unknown_category_is_404(self):
        self.assertEqual(self.get(f"/go/{self.hotel.qr_token}/nothing/").status_code, 404)

    def test_landing_page_and_robots(self):
        root = self.get("/")  # mzizi = ukurasa wa services (bila hoteli), hauhesabu scan
        self.assertContains(root, "Zanzibar After Dark")
        self.assertContains(root, 'href="/h/direct/')
        for url in ("/admin", "/admin/"):  # mlango wa dashboard ya management
            self.assertRedirects(self.get(url), "/portal/", fetch_redirect_response=False)
        self.assertRedirects(self.client.get("/portal/"), "/portal/login/?next=/portal/", fetch_redirect_response=False)
        self.assertContains(self.get("/h/direct"), "Zanzibar After Dark")  # ukurasa wa packages bila hoteli
        self.assertFalse(ScanEvent.objects.exists())
        self.assertContains(self.client.get("/robots.txt"), "Disallow: /h/")

    @override_settings(DEBUG=False)
    def test_page_is_cached_and_invalidated_on_content_change(self):
        url = f"/h/{self.hotel.qr_token}"
        self.get(url)
        Category.objects.filter(pk=self.transfers.pk).update(name="Airport Rides")  # bila save(): cache ibaki
        self.assertNotContains(self.get(url), "Airport Rides")
        self.transfers.refresh_from_db()
        self.transfers.save()  # save() inaongeza content_version
        self.assertContains(self.get(url), "Airport Rides")
        self.assertEqual(ScanEvent.objects.count(), 3)

    @override_settings(NUM_PROXIES=1)
    def test_forwarded_ip_is_used_behind_proxy(self):
        self.get(f"/h/{self.hotel.qr_token}", HTTP_X_FORWARDED_FOR="1.1.1.1", REMOTE_ADDR="10.0.0.1")
        self.get(f"/h/{self.hotel.qr_token}", HTTP_X_FORWARDED_FOR="2.2.2.2", REMOTE_ADDR="10.0.0.1")
        self.assertEqual(ScanEvent.objects.values("visitor_hash").distinct().count(), 2)

    @override_settings(NUM_PROXIES=1, CLIENT_IP_HEADER="True-Client-IP")
    def test_client_ip_header_beats_spoofed_forwarded_for(self):
        # Mgeni yule yule (True-Client-IP moja) akighushi X-Forwarded-For bado ni mgeni mmoja.
        for fake in ("9.9.9.9", "8.8.8.8"):
            self.get(f"/h/{self.hotel.qr_token}", HTTP_TRUE_CLIENT_IP="3.3.3.3",
                     HTTP_X_FORWARDED_FOR=fake, REMOTE_ADDR="10.0.0.1")
        self.assertEqual(ScanEvent.objects.values("visitor_hash").distinct().count(), 1)
